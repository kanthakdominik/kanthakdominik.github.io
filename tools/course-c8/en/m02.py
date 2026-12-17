M = dict(
n=2, t="Architecture: the cluster, Zeebe and data storage", short="Architecture", track="Foundations",
intro="How the Orchestration Cluster is built, how Zeebe writes and replicates state, where Operate and Tasklist get their data from, and what all this means for your applications.",
lessons=[
("The Orchestration Cluster at a glance", r"""
<p>Since version 8.8 the core of Camunda 8 ships as a single application, the <strong>Orchestration Cluster</strong>, in one Docker image, <code>camunda/camunda</code>. Inside it run the Zeebe engine, the web applications Operate, Tasklist and Admin, and the Orchestration Cluster REST API. Before that these were separate applications with separate images and separate APIs, which made installation considerably more complicated.</p>
<p>Each node of the cluster can play two roles:</p>
<ul>
<li>a <strong>broker</strong> stores partitions and executes processes,</li>
<li>a <strong>gateway</strong> accepts client requests (REST or gRPC) and passes them to the broker responsible for the right partition.</li>
</ul>
<p>In a small installation both roles run in the same process. In a large one they can be separated, but for your application it makes no difference: the client always talks to the cluster address and does not need to know which broker does the rest.</p>
<p>Next to the engine there is a second world: <strong>secondary storage</strong>. This is the database that Operate, Tasklist, Admin and the search queries of the REST API read from. The engine does not look into it while executing processes; it only feeds it.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>One database for everything</b></div><p>In C7 the same relational database was used for executing processes, for application queries and for history. In C8 writing (the Zeebe log) and reading (secondary storage) are two separate stores. This split is known as CQRS and it is the key to scaling, but it also means that freshly written state appears in search results with a short delay.</p></aside>
"""),
("Partitions and the event log", r"""
<p>Zeebe divides its state into <strong>partitions</strong>. Each partition is an independent append-only log: every command, for example "create an instance" or "complete a job", is first written to the log and only then processed. Processing produces further records, events, which describe what happened. From the log each broker builds the current state in a local RocksDB key-value store.</p>
<p>A process instance lives on one partition for its entire life. New instances are spread across partitions in turn, so with many partitions the work is distributed evenly. The number of partitions is the basic scaling parameter: more partitions mean more parallel processing, provided there are enough brokers to host them.</p>
<p>Processing a single command goes like this:</p>
<ol>
<li>The gateway accepts the request and determines the target partition.</li>
<li>The leader broker of that partition appends the command to the log.</li>
<li>Once it is replicated to a majority of brokers, the command is processed and the resulting events go into the log.</li>
<li>The client gets a response, and the exporter passes the records on to secondary storage.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The partition count is not changed lightly</b></div><p>The number of partitions is set when the cluster is created. When planning production, choose it with room for growth; changing it later requires a careful procedure, and in some scenarios, such as migrating history from C7, the partitions must match the target configuration.</p></aside>
"""),
("Replication and fault tolerance", r"""
<p>Each partition has several copies on different brokers. Their number is set by the <strong>replication factor</strong>, usually 3. One of the copies is the leader, which accepts commands, and the others are followers that keep up with the log. Agreeing which write is final and who the leader is follows the <strong>Raft</strong> protocol.</p>
<p>A command counts as committed once a majority of copies has written it. With a factor of 3, two are enough. If the leader broker stops working, the remaining copies elect a new leader and processing continues, usually after a pause of a few seconds. During that time the client may get an error and has to retry the request.</p>
<table>
<thead><tr><th>Brokers</th><th>Replication</th><th>Failures a partition survives</th></tr></thead>
<tbody>
<tr><td>1</td><td>1</td><td>none (for learning only)</td></tr>
<tr><td>3</td><td>3</td><td>one</td></tr>
<tr><td>5</td><td>3</td><td>one per partition, and the load is spread over more nodes</td></tr>
</tbody>
</table>
<p>Because a majority has to agree, the number of copies is always odd, and adding a fourth does not increase resilience. Larger installations tend to increase the number of brokers and partitions rather than the replication factor.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The client must always be able to retry</b></div><p>A leader change, a cluster upgrade or a short overload causes brief errors on the client side. Camunda's libraries have built-in retries for many cases, but your own REST calls should have them too.</p></aside>
"""),
("Exporters and secondary storage", r"""
<p>Records in the log are not suitable for searching: they are ordered by event, not by instance or task. That is why each broker has <strong>exporters</strong>, which read the log and write the data to secondary storage in a form that is convenient to query.</p>
<p>In version 8.10 secondary storage can be:</p>
<ul>
<li><strong>Elasticsearch</strong> or <strong>OpenSearch</strong>, the traditional choice and also required by Optimize,</li>
<li>a <strong>relational database</strong>, supported since 8.9: PostgreSQL, MySQL, MariaDB, Microsoft SQL Server or Oracle; H2 for development only.</li>
</ul>
<p>The cluster can also run without secondary storage. Processes are then executed, but there is no Operate, Tasklist, Admin, search through the API or inbound connectors. This mode is for very specific uses, such as purely technical orchestration with your own monitoring.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Optimize does not run on a relational database</b></div><p>If the organisation wants to use Optimize, it needs Elasticsearch or OpenSearch. Choosing a relational database as secondary storage makes operations simpler but closes that door, so the decision has to be made together with the business, not only within the platform team.</p></aside>
<p>The export delay is usually small, but it exists. If an application creates an instance and searches for it immediately, it may not find it yet. The result of a command such as creating an instance does, however, contain the instance key, so you rarely need to search for what you have just done.</p>
"""),
("Backpressure and throughput", r"""
<p>Each partition processes commands one after another. When more arrive than the partition can keep up with, the queue grows and response times get longer. Instead of letting the cluster choke, Zeebe applies <strong>backpressure</strong>: it rejects some new requests with an error that signals overload until the latency goes down.</p>
<p>A rejection does not mean data loss. The request was not accepted, so the client can safely retry it after a moment. The trouble starts when all clients retry immediately and without pause: the load grows instead of falling.</p>
<ul>
<li>Retry with an increasing interval, not in a tight loop.</li>
<li>Limit the number of parallel jobs in workers instead of raising it without end.</li>
<li>Watch the metric of rejected requests; occasional rejections are normal, constant ones mean the cluster is too small.</li>
</ul>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>A one-off import of a million instances</b></div><p>A typical situation: a data migration starts a million instances from one script. After a few minutes the cluster rejects most requests and the script reports errors. The solution is not a bigger cluster for one day, but a script that limits its pace and retries with an interval. The cluster then processes as much as it can, and the import finishes without losing a single record.</p></aside>
"""),
("What the architecture means for your applications", r"""
<p>The previous lessons lead to a few principles worth keeping in mind on every Camunda 8 project.</p>
<table>
<thead><tr><th>Architectural trait</th><th>Consequence for the application</th></tr></thead>
<tbody>
<tr><td>The engine is remote</td><td>Any call can fail; clients retry and workers are idempotent.</td></tr>
<tr><td>Writing and reading are separated</td><td>Search results are eventually consistent; keys returned by commands are immediate.</td></tr>
<tr><td>An instance lives on one partition</td><td>A single huge instance will not benefit from many partitions; scale comes from many instances.</td></tr>
<tr><td>State is in the log</td><td>The size of variables affects the performance of the whole partition; keep large data outside the engine.</td></tr>
<tr><td>Backpressure protects the cluster</td><td>Handle overload errors as a normal situation, not an exception.</td></tr>
</tbody>
</table>
<p>These principles are not a burden if you know them from the start. Most problems in Camunda 8 projects come from carrying over habits from a relational database: expecting everything to be visible immediately, expecting a transaction to cover everything, and expecting variables to be any size.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Variable size limit</b></div><p>The data of one process instance can total up to about 4 MB. That is a lot for a few business fields and very little for a PDF document. Keep documents in a file store and only a reference to them in the process.</p></aside>
"""),
],
quiz=[
("What does the single camunda/camunda image contain since version 8.8?", ["Only the Zeebe engine", "The Orchestration Cluster: Zeebe, Operate, Tasklist, Admin and the REST API", "Hub, Optimize and connectors", "Elasticsearch and Zeebe"], 1, "The core of the platform is a single application; Hub, Optimize and connectors run next to the cluster."),
("What is the gateway in a Zeebe cluster for?", ["It stores partitions", "It accepts client requests and routes them to the broker of the right partition", "It exports data to Elasticsearch", "It draws BPMN diagrams"], 1, "The gateway is the entry point; brokers store partitions and execute processes."),
("When is a command in Zeebe considered committed with a replication factor of 3?", ["When the leader writes it", "When all three copies write it", "When a majority, that is two copies, write it", "When it reaches Elasticsearch"], 2, "Raft requires agreement of a majority, so with three copies two are enough."),
("Where do Operate and Tasklist read data from?", ["Directly from the partition log", "From RocksDB on the brokers", "From secondary storage fed by the exporters", "From the client application's database"], 2, "The web applications and search queries read from secondary storage."),
("Which secondary storage option rules out using Optimize?", ["Elasticsearch", "OpenSearch", "A relational database", "None"], 2, "Optimize requires Elasticsearch or OpenSearch."),
("What should a client do when it receives an overload (backpressure) error?", ["Retry immediately in a loop", "Consider the data lost", "Retry after a moment, with an increasing interval", "Restart the cluster"], 2, "The rejected request was not accepted, so it is safe to retry, but with an interval so as not to deepen the overload."),
("Why might an application not find an instance it has just created?", ["Because the instance only starts after a minute", "Because search reads from secondary storage, which receives data with a delay", "Because search requires administrator rights", "Because instances are only visible in Operate"], 1, "Writing and reading are separated; the instance key, however, is in the command response straight away."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm02_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
