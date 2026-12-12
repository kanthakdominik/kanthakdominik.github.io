import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm02_code.py'))
code = C['code']

M = dict(
n=2, t="Architecture", short="Architecture", track="Foundations",
intro="What a system with Temporal consists of: a server with four services and a database, workers in your application, namespaces, task queues and the two kinds of tasks the server uses to talk to workers. All outputs come from server 1.32.3.",
lessons=[
("Server and workers", r"""
<p>Every system with Temporal has two halves. The <strong>Temporal server</strong> (often called the "Temporal Service" in the documentation) stores execution histories, task queues and timers, but runs none of your code. <strong>Workers</strong> are processes of your application that connect to the server, fetch tasks, run workflow and activity code and send the results back. The third participant is the <strong>client</strong>: any code that starts a workflow, sends it signals or asks for its result.</p>
<p>All connections go one way: the worker and the client connect to the server over gRPC, on port 7233 by default. The server never connects to a worker. A worker asks for work with a long poll, which the server keeps open until a task appears or a timeout passes.</p>
<ol>
<li>Workers can sit behind a firewall and in any network, because all they need is a way out to the server.</li>
<li>Scaling workers simply means starting another instance of the application. The server spreads tasks among everyone who asks.</li>
<li>When no worker is running, nothing is lost. Tasks wait in the queue, and timers keep counting.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>Like a job worker in Camunda 8</b></div><p>Anyone who has written job workers for Zeebe or external workers in Camunda 7 and Flowable knows this layout: the engine holds the state, the worker comes for work. The difference is that in Temporal the code of the process itself also comes for work, not just the code of the tasks.</p></aside>
"""),
("The four server services", r"""
<p>The Temporal server is really four services, which in production can be run and scaled separately. On the development server they run together in one process:</p>
""" + code('text', C['PS']) + r"""
<table>
<thead><tr><th>Service</th><th>What it is responsible for</th></tr></thead>
<tbody>
<tr><td>Frontend</td><td>The API gateway: accepts all gRPC calls from clients and workers, checks permissions and limits, routes them on</td></tr>
<tr><td>History</td><td>The heart of the system: stores and changes the state of each execution, appends events to the history, keeps track of timers</td></tr>
<tr><td>Matching</td><td>Task queues: takes tasks from History and hands them to workers that ask for them</td></tr>
<tr><td>Worker (internal)</td><td>The server's own system tasks, such as schedules and batch operations; this is not your worker</td></tr>
</tbody>
</table>
<p>The History service splits all executions into <strong>shards</strong>. Each execution belongs permanently to one shard, and shards are spread over the History instances. The number of shards is set when the cluster is created and cannot be changed later, so it is one of the few decisions that must be made up front. The development server has one shard:</p>
""" + code('text', C['CLUSTER']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>"Worker" means two things</b></div><p>The server's internal Worker service and your worker in the application are completely different things. In this course "worker" always means your process, and the server service is called by its full name.</p></aside>
"""),
("Database and visibility", r"""
<p>The server writes data to two stores. The <strong>persistence store</strong> holds execution state, histories, queues and timers; it decides durability. The <strong>visibility store</strong> holds a simplified description of executions for searching: lists in the Web UI, queries such as "all failed orders from the last hour", and the search attributes from module 16.</p>
<table>
<thead><tr><th>Store</th><th>Possible databases</th><th>Notes</th></tr></thead>
<tbody>
<tr><td>Persistence</td><td>PostgreSQL, MySQL, Cassandra, SQLite</td><td>SQLite for local work only</td></tr>
<tr><td>Visibility</td><td>PostgreSQL, MySQL, SQLite, Elasticsearch, OpenSearch</td><td>Usually the same SQL database, or a separate search cluster under heavy traffic</td></tr>
</tbody>
</table>
<p>The development server uses SQLite for both stores and keeps the data in memory by default, so everything is gone after a restart. In module 3 we will run a server with PostgreSQL in Docker Compose, which keeps its data.</p>
<p>The history of a finished execution does not live forever. Each namespace has a <strong>retention period</strong>: after an execution finishes, the server keeps its history for that long and then deletes it. Running executions are not subject to retention; they can run for years.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>Runtime and history</b></div><p>You know a similar split from Camunda 7 and Flowable: runtime tables for running instances and history tables for queries. In Camunda 8 it matches the split between state in Zeebe and data in Elasticsearch or an SQL database for Operate.</p></aside>
"""),
("Namespaces", r"""
<p>A namespace is the unit of isolation on the server. Executions, task queues, schedules and search attributes belong to one namespace and do not see each other. A workflow id only has to be unique within its namespace. Each client and worker connects to one namespace; without a setting it is <code>default</code>.</p>
""" + code('text', C['NAMESPACES']) + r"""
<p>The <code>temporal-system</code> namespace belongs to the server itself and holds its internal executions. Your own namespaces are usually split by team or domain and environment, for example <code>shop-prod</code> and <code>shop-test</code>. In Temporal Cloud a namespace is also the unit of billing and permissions.</p>
<table>
<thead><tr><th>Namespace setting</th><th>What it does</th></tr></thead>
<tbody>
<tr><td>Retention</td><td>How long to keep the history of finished executions</td></tr>
<tr><td>Archival</td><td>Optionally moves history to cheaper storage after retention</td></tr>
<tr><td>Search attributes</td><td>Your own fields for searching executions (module 16)</td></tr>
<tr><td>Replication</td><td>A copy of the namespace in another cluster or region</td></tr>
</tbody>
</table>
"""),
("Task queues", r"""
<p>A task queue is a named channel between the server and workers. You do not create it: it comes into being the moment someone sends something to it or starts reading from it. A workflow always starts on a specific queue, and a worker declares at startup which queues it reads and which workflow and activity types it can run.</p>
<p>This is easiest to see when no worker is running. The workflow started, but its history stopped at the second event, and one task waits in the queue. When the worker came up, it took the task and the execution moved on, up to the timer:</p>
""" + code('text', C['NO_WORKER']) + r"""
<p>The queue description also shows who reads it. Each worker asks separately for workflow tasks and for activity tasks, so it appears twice:</p>
""" + code('text', C['POLLERS']) + r"""
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>The queue name is a contract</b></div><p>A typo in a queue name gives no error. The workflow starts and waits in a queue that nobody reads. Keep queue names in one constant shared by the client and the worker, and in monitoring watch the age of the oldest task in the queue.</p></aside>
"""),
("Workflow tasks and activity tasks", r"""
<p>Two kinds of tasks flow through the queue, matching the two kinds of code from module 1.</p>
<table>
<thead><tr><th>Property</th><th>Workflow task</th><th>Activity task</th></tr></thead>
<tbody>
<tr><td>What it asks for</td><td>"Move the workflow on": run the code up to the next point where it has to wait</td><td>"Run this one activity with these arguments"</td></tr>
<tr><td>What the worker sends back</td><td>A list of commands: schedule an activity, start a timer, complete the workflow</td><td>A result or an error</td></tr>
<tr><td>Duration</td><td>Milliseconds; workflow code does nothing slow</td><td>Anything from milliseconds to hours</td></tr>
<tr><td>Retries</td><td>Automatic, until it succeeds</td><td>According to the retry policy (module 6)</td></tr>
</tbody>
</table>
<p>The server turns the commands sent back by the worker into history events. The command "schedule an activity" becomes an <code>ActivityTaskScheduled</code> event, and the server puts an activity task in the queue. The activity result becomes an <code>ActivityTaskCompleted</code> event, after which the server schedules the next workflow task. That is how the 17 events from module 1 came about.</p>
<p>If the worker replayed the whole code from the start for every workflow task, long processes would be slow. So the worker keeps recently used executions in a cache (600 by default in the Java SDK) and receives further tasks of the same execution through a separate "sticky" queue. A full replay from history only happens when an execution drops out of the cache or the worker restarts.</p>
"""),
],
quiz=[
("Who runs workflow and activity code?", ["The History service", "Workers in your application", "The Matching service", "The database"], 1, "The server stores state and queues but never runs your code."),
("Which way do connections between a worker and the server go?", ["The server connects to the worker", "The worker connects to the server and asks for tasks with a long poll", "Through a Kafka queue", "Through a shared database"], 1, "That is why workers can sit behind a firewall."),
("Which server service stores and changes the state of executions?", ["Frontend", "History", "Matching", "Worker"], 1, "Frontend is the API gateway, Matching handles queues."),
("What do you need to know about the number of history shards?", ["It can be changed at any time", "It is set when the cluster is created and cannot be changed later", "It is always 1", "It depends on the number of workers"], 1, "The development server has one shard."),
("What happens to the history of a finished execution?", ["It is kept forever", "It is deleted after the namespace retention period", "It is deleted at once", "It goes to the worker"], 1, "Running executions are not subject to retention."),
("What happened when a workflow started and no worker was running?", ["The start failed", "The task waited in the queue, and once a worker started the execution moved on", "The server ran the code itself", "The workflow failed"], 1, "The history had 2 events and the queue one task in its backlog."),
("What does a worker send back after running a workflow task?", ["An activity result", "A list of commands that the server turns into history events", "Its whole memory state", "Nothing"], 1, "For example schedule an activity or start a timer."),
],
)
