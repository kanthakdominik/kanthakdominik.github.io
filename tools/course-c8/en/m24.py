M = dict(
n=24, t="Zeebe performance and scaling", short="Performance", track="Operations and quality",
intro="Where Zeebe's throughput comes from and what limits it: partitions, brokers and replication, how instances and messages are spread across partitions, backpressure, variable size, workers and secondary storage, and finally how to measure instead of guessing.",
lessons=[
("Partitions, brokers and replication", r"""
<p>Zeebe divides the work into partitions. Each partition is a separate, ordered event log with its own state, processed single-threaded by that partition's leader. Partitions are spread across brokers, and each has copies on several brokers according to the replication factor. The leader commits a record only once a majority of replicas have written it (the Raft protocol).</p>
<table>
<thead><tr><th>Parameter</th><th>What it gives</th><th>Typical starting value</th></tr></thead>
<tbody>
<tr><td>Number of partitions</td><td>parallel processing</td><td>a few, for example 3 to 6</td></tr>
<tr><td>Number of brokers</td><td>where the partitions physically live</td><td>3</td></tr>
<tr><td>Replication factor</td><td>resilience to a broker failure</td><td>3 (survives losing one)</td></tr>
</tbody>
</table>
<p>Throughput grows roughly with the number of partitions, provided the brokers have enough CPU and fast disks. Adding brokers without adding partitions does little, because a single partition is still processed by one leader.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>Scaling through the database</b></div><p>In C7 you added application nodes, but they all wrote to one relational database, which usually became the bottleneck. Zeebe has no shared database: each partition has its own log and state, so you scale by adding partitions.</p></aside>
"""),
("How instances and messages land on partitions", r"""
<p>A new process instance lands on a partition chosen by the gateway, which spreads the traffic across partitions in turn. From then on the whole instance, with its variables, tasks and timers, lives on that one partition. An instance started by a call activity may land on a different partition from its parent.</p>
<p>Messages work differently. The partition for a message is chosen from a hash of the correlation key, so all messages with the same key land on the same partition, and the instance's subscription is recorded there. This way correlation does not need to ask every partition.</p>
<p>Practical conclusions:</p>
<ul>
<li>A single instance is never faster than one partition, so a process with a huge multi-instance (tens of thousands of items in one instance) loads one partition. It is better to split the work into many instances.</li>
<li>A very popular correlation key (for example a constant value for all instances) concentrates all messages on one partition.</li>
</ul>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Plan the partition count ahead</b></div><p>For years the partition count could not be changed without a new cluster. Newer versions introduce cluster scaling operations, but check their capabilities and limits in the documentation for your version before relying on them. It is safer to start with spare partitions than to count on scaling later.</p></aside>
"""),
("Backpressure", r"""
<p>When a partition receives more commands than it can process, the broker starts rejecting them instead of building an ever longer queue. The client then gets a <code>RESOURCE_EXHAUSTED</code> error. This is intended behaviour: it is better to reject a request quickly than to accept it and answer a minute later.</p>
<p>On the application side this error has to be handled with a retry with an increasing delay. The starter does this for worker commands, but for your own calls, such as creating instances from a message queue, you are responsible yourself. It is important that the retry is not immediate, because then it only adds load.</p>
<pre><code class="language-java">try {
    client.newCreateInstanceCommand()
        .bpmnProcessId("order").latestVersion()
        .variables(vars)
        .send().join();
} catch (ClientStatusException e) {
    if (e.getStatusCode() == Status.Code.RESOURCE_EXHAUSTED) {
        // return the message to the queue with a delay; do not retry immediately
        throw new RetryLaterException(e);
    }
    throw e;
}
</code></pre>
<p>For calls through REST API v2 the equivalent is HTTP status 503. The exception type depends on the client's protocol, so check which one you use.</p>
"""),
("Data size", r"""
<p>Every change of a variable is a record in the log that has to be replicated, processed and exported to secondary storage. Large variables therefore slow down everything along the way. There is also a hard limit: the default maximum message size is 4 MB, and a command that exceeds it is rejected, and at runtime it can end in a <code>MESSAGE_SIZE_EXCEEDED</code> incident.</p>
<p>Principles that protect you from problems:</p>
<ul>
<li>Keep identifiers and the data the model needs for decisions in the process, and large documents in an external store (or in Camunda's document handling), with a reference in a variable.</li>
<li>In workers, fetch only the variables you need (<code>fetchVariables</code>), because otherwise every job activation transfers all the instance's variables.</li>
<li>Filter connector results with output mappings instead of storing the whole HTTP response.</li>
<li>Watch out for lists that grow in a loop, for example a change history appended at every step.</li>
</ul>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>An API response in a variable</b></div><p>A REST connector stored the whole response of a catalogue system, about 600 KB, in the variable <code>response</code>. After a few steps the instance carried several megabytes, and the export to Elasticsearch started lagging. An output mapping that picked three fields reduced the traffic several hundred times.</p></aside>
"""),
("Where the bottleneck really is", r"""
<p>When there are performance problems, the engine itself is rarely to blame. More often it is one of these places:</p>
<table>
<thead><tr><th>Symptom</th><th>Most common cause</th><th>What to do</th></tr></thead>
<tbody>
<tr><td>Jobs wait a long time for activation</td><td>too few worker instances or too low <code>max-jobs-active</code></td><td>scale the workers, consider job streaming</td></tr>
<tr><td>Jobs activated but completed slowly</td><td>a slow external system called by the worker</td><td>measure the call time, limit concurrency, cache</td></tr>
<tr><td>Operate shows stale data</td><td>secondary storage cannot keep up with the export</td><td>more resources for Elasticsearch or the database, smaller variables</td></tr>
<tr><td>Backpressure at constant traffic</td><td>too few partitions or broker CPU, slow disks</td><td>more partitions, faster disks, fewer records per instance</td></tr>
<tr><td>One partition loaded more than others</td><td>huge instances or one hot correlation key</td><td>split the work, change the key</td></tr>
</tbody>
</table>
<p>The most important principle: measure before you change anything. Run a load test in an environment close to production, with your own models and realistic variables, and look at the metrics from the previous module. Numbers from other people's benchmarks say little, because throughput depends on how many elements a process has and how much data it carries.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Count records, not instances</b></div><p>A process with twenty steps generates many times more records than a process with three. When estimating the resources you need, convert the traffic into elements executed per second, not into the number of instances.</p></aside>
"""),
],
quiz=[
("What mainly increases the throughput of a Zeebe cluster?", ["More brokers without changing partitions", "More partitions with sufficient resources", "A bigger relational database", "More Operate"], 1, "A partition is processed by one leader."),
("On which partition does a process instance live?", ["On all of them", "On one, chosen when it is created", "On partition 1", "It changes with every step"], 1, "The whole instance stays on one partition."),
("How is the partition for a message chosen?", ["At random", "From a hash of the correlation key", "Always partition 1", "By process name"], 1, "The same key always lands on the same partition."),
("What does RESOURCE_EXHAUSTED mean?", ["No licence", "Backpressure: the broker rejects commands because it cannot keep up", "No disk space on your laptop", "A model error"], 1, "You should retry with a delay."),
("What is the default maximum message size?", ["64 KB", "4 MB", "100 MB", "No limit"], 1, "Exceeding it ends in a rejection or an incident."),
("Operate shows data from a few minutes ago, while the engine works normally. Where should you look?", ["In the BPMN model", "In secondary storage and the export", "In the workers", "In the licence"], 1, "Export lag affects the views, not the execution."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm24_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
