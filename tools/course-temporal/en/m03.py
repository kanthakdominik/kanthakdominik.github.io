import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm03_code.py'))
code = C['code']

M = dict(
n=3, t="Running Temporal", short="Running Temporal", track="Foundations",
intro="How to run Temporal locally: the development server from the CLI, a server with PostgreSQL in Docker Compose, the Web UI, a first project in plain Java and the same project in Spring Boot 4. All files and commands were checked on server 1.32.3.",
lessons=[
("Ways to run it", r"""
<p>The Temporal server can be run in several ways, from a single command on a laptop to a cluster on Kubernetes. The workflow and worker code is the same each time; only the server address and data durability change.</p>
<table>
<thead><tr><th>Way</th><th>What for</th><th>Data</th></tr></thead>
<tbody>
<tr><td><code>temporal server start-dev</code></td><td>Local work, manual testing, learning</td><td>In memory or in an SQLite file</td></tr>
<tr><td>Docker Compose with PostgreSQL</td><td>An environment close to production on one machine</td><td>PostgreSQL in a volume</td></tr>
<tr><td>Helm on Kubernetes</td><td>Production on your own infrastructure (module 18)</td><td>An external database</td></tr>
<tr><td>Temporal Cloud</td><td>Production without running a server (module 20)</td><td>With the vendor</td></tr>
</tbody>
</table>
<p>In this course most examples run on the development server, because it starts in a second and needs no configuration. Compose is useful when you want to see a real database, check behaviour after a restart or practise a schema upgrade.</p>
"""),
("The development server", r"""
<p>The <code>temporal</code> CLI is a single executable that contains the command-line tool, a complete server and the Web UI. The <code>start-dev</code> command runs all server services in one process with an SQLite database:</p>
""" + code('text', C['DEV']) + r"""
<table>
<thead><tr><th>Option</th><th>What it does</th></tr></thead>
<tbody>
<tr><td><code>--db-filename</code></td><td>Stores data in an SQLite file, so it survives a restart; without it everything is in memory</td></tr>
<tr><td><code>--namespace</code></td><td>Creates extra namespaces at startup (can be repeated)</td></tr>
<tr><td><code>--port</code>, <code>--ui-port</code></td><td>Changes the gRPC port (7233 by default) and the Web UI port (8233 by default)</td></tr>
<tr><td><code>--search-attribute</code></td><td>Registers custom search attributes (module 16)</td></tr>
<tr><td><code>--headless</code></td><td>Runs the server without the Web UI</td></tr>
<tr><td><code>--ip</code></td><td>The address the server listens on; in Docker it must be <code>0.0.0.0</code></td></tr>
</tbody>
</table>
<p>The same CLI talks to any server, not just the development one. By default it connects to <code>localhost:7233</code>; another address is given with the <code>--address</code> option or the <code>TEMPORAL_ADDRESS</code> variable.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>The development server is not for production</b></div><p>One process, one shard and SQLite are enough on a laptop, but give neither performance nor fault tolerance. Even with <code>--db-filename</code> it is still a tool for learning and testing.</p></aside>
"""),
("Docker Compose with PostgreSQL", r"""
<p>Temporal's official repository of Compose examples was still using the <code>auto-setup</code> image in version 1.29.1 at the time of writing, and there is no such image for server 1.32. The file below builds an environment from 1.32.3 images: PostgreSQL, a one-off container that creates the schemas, the server, a one-off container that registers the namespace, and the Web UI.</p>
""" + code('yaml', C['COMPOSE']) + r"""
<p>The server needs a dynamic configuration file, that is settings it reads again while running. Without it, it exits with the error <code>stat /etc/temporal/config/dynamicconfig/docker.yaml: no such file or directory</code>. A short file is enough to start with:</p>
""" + code('yaml', C['DYNCFG']) + r"""
<ol>
<li><b>Two databases.</b> <code>temporal-sql-tool</code> creates the <code>temporal</code> database for execution state and <code>temporal_visibility</code> for search, then brings them to the latest schema version with scripts from the admin-tools image.</li>
<li><b>Configuration through variables.</b> The 1.32 server image has a built-in configuration template that reads environment variables such as <code>DB</code>, <code>POSTGRES_SEEDS</code> and <code>NUM_HISTORY_SHARDS</code> (4 by default).</li>
<li><b>Order.</b> The <code>depends_on</code> conditions make the server start only after the schemas, and the namespace and UI only after the server is healthy.</li>
</ol>
""" + code('text', C['COMPOSE_RUN']) + r"""
<p>The Web UI of this environment runs on port 8080. The order waiting on the three-day timer survived the server restart, because its state lives in PostgreSQL, not in process memory.</p>
"""),
("The Web UI", r"""
<p>The Web UI is the main tool for looking into executions. On the development server it is at <code>http://localhost:8233</code>, in Compose at <code>http://localhost:8080</code>. The most used views:</p>
<table>
<thead><tr><th>View</th><th>What it shows</th><th>When it helps</th></tr></thead>
<tbody>
<tr><td>Execution list</td><td>Executions in the namespace, filtered by status, type, time and attributes</td><td>"Which of today's orders failed?"</td></tr>
<tr><td>Execution history</td><td>All events as a timeline, a table or raw JSON, with arguments and results</td><td>Understanding what happened and when</td></tr>
<tr><td>Pending activities</td><td>Activities in progress with the attempt number and the last error</td><td>Finding out why an execution is stuck</td></tr>
<tr><td>Call stack</td><td>The place in the workflow code where the execution is waiting now</td><td>Debugging long-waiting executions</td></tr>
<tr><td>Workers</td><td>Who reads the task queue and when they last asked</td><td>Checking whether any worker is running at all</td></tr>
</tbody>
</table>
<p>From the Web UI you can also send a signal, cancel or terminate an execution, and reset it to an earlier point in its history. The CLI has the same operations and is better suited to scripts and to operations on many executions at once (module 20).</p>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>Cockpit and Operate without a diagram</b></div><p>The Web UI plays the role of Cockpit in Camunda 7 or Operate in Camunda 8, but instead of a token on a diagram it shows the event history and the code call stack. For a developer that is often more information, for an analyst less.</p></aside>
"""),
("A first Java project", r"""
<p>To work with Temporal in Java you need one dependency: <code>temporal-sdk</code>. The second one, <code>temporal-testing</code>, will come in handy in module 12. The SDK logs through SLF4J, so it is worth adding an implementation to see the worker's messages:</p>
""" + code('xml', C['POM']) + r"""
<p>The simplest program combines a worker and a client. In a real system these are usually separate processes, but one file is more convenient for learning:</p>
""" + code('java', C['MAIN']) + r"""
<ol>
<li><code>WorkflowServiceStubs</code> is the gRPC connection to the server. <code>newLocalServiceStubs()</code> connects to <code>localhost:7233</code>.</li>
<li><code>WorkflowClient</code> is the entry point for all client operations in one namespace.</li>
<li><code>WorkerFactory</code> creates workers and manages their shared resources, such as the execution cache. Only <code>factory.start()</code> begins polling for tasks.</li>
<li>We set the workflow id ourselves. That way <code>order-1001</code> can be found in the Web UI and CLI, and a second start with the same id while it runs ends with a <code>WorkflowExecutionAlreadyStarted</code> exception.</li>
</ol>
"""),
("Spring Boot", r"""
<p>Temporal has an official Spring Boot starter. We tested version 1.42.0 with Spring Boot 4.0.10: the application started and the workers registered themselves.</p>
""" + code('xml', C['BOOT_POM']) + code('yaml', C['BOOT_YAML']) + r"""
<p>Instead of registering classes by hand, you mark them with annotations. An activity implementation is an ordinary Spring bean, so it can use repositories, HTTP clients and application configuration. A workflow implementation is not a bean, because the SDK creates a new instance of it for each execution.</p>
""" + code('java', C['BOOT_CODE']) + code('text', C['BOOT_LOG']) + r"""
<p>On the first attempt we hit a trap worth remembering. A <code>CommandLineRunner</code> started a workflow and immediately waited for its result. The application hung, and the execution sat at the second history event with no worker on the queue. The starter starts workers only after the application has finished starting, that is after all runners, so the runner was waiting for a worker that was waiting for the runner.</p>
""" + code('java', C['BOOT_TRAP']) + r"""
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Do not wait for a workflow result during application startup</b></div><p>Starting a workflow in a runner, a <code>@PostConstruct</code> method or a bean constructor should always be asynchronous, with <code>WorkflowClient.start</code>. Wait for the result later, for example while handling an HTTP request.</p></aside>
<p>Module 13 returns to the starter in detail: several queues and workers, worker options in configuration, tests in a Spring context and metrics.</p>
"""),
],
quiz=[
("What does the temporal server start-dev command do?", ["Installs Temporal on Kubernetes", "Runs the whole server with the Web UI in one process with an SQLite database", "Connects to Temporal Cloud", "Creates a Java project"], 1, "It is a tool for local work, not for production."),
("How do you make the development server's data survive a restart?", ["You cannot", "With the --db-filename option", "With the --headless option", "With the TEMPORAL_ADDRESS variable"], 1, "Without it the data is in memory."),
("What is the temporal-schema container for in Compose?", ["It runs the Web UI", "It creates the temporal and temporal_visibility databases, upgrades their schemas, then exits", "It registers workers", "It makes a backup"], 1, "The server only starts after it has finished successfully."),
("What happened after restarting the server in Compose?", ["The waiting order disappeared", "The order survived with the same 17-event history", "The history started over", "The server did not start"], 1, "The state lives in PostgreSQL."),
("When does a worker start polling for tasks in plain Java?", ["After newWorker", "After factory.start()", "After registerWorkflowImplementationTypes", "Right after the client is created"], 1, "Before that we only configure the worker."),
("Why did the Spring Boot application hang at startup?", ["Wrong starter version", "The runner waited for the workflow result, and the starter starts workers only after the runners", "No namespace", "Wrong port"], 1, "The fix is WorkflowClient.start, which returns at once."),
("What is an activity implementation in the Spring Boot starter?", ["A static class", "An ordinary Spring bean marked with @ActivityImpl", "A thread", "A YAML file"], 1, "A workflow implementation is not a bean, because a new one is created for each execution."),
],
)
