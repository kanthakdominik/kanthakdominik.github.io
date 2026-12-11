import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm18_code.py'))
code = C['code']

M = dict(
n=18, t="Production", short="Production", track="Operations and quality",
intro="What to set up before Flowable goes to production: the job executor and its thread pool, a cluster of nodes on a shared database, a database schema managed by the DBA, monitoring with Micrometer, moving to version 8.0, and a table of typical problems with their causes.",
lessons=[
("The job executor: threads and pools", r"""
<p>Everything Flowable does in the background is run by the job executor (async executor): asynchronous continuations, timers, retries after errors, the batch parts from module 17 and the history cleanup from module 16. The full starter runs two independent executors, one for processes and one for CMMN cases. How they are set up decides the pace of the whole system.</p>
<p>In module 8 we promised to check which threads Flowable runs jobs on. A Spring Boot application with no extra settings hands them to Spring's shared pool, the same one used by <code>@Async</code> methods and other application tasks. A dedicated pool for processes is given as a bean marked with the <code>@ProcessAsync</code> qualifier:</p>
""" + code('java', C['POOL']) + code('text', C['POOL_LOG']) + r"""
<p>A dedicated pool separates the engine's work from the rest of the application. When an external service slows down and jobs wait for its answer, they only hold Flowable's threads, not the threads that, say, report sending needs. Size the pool for what your service tasks do: tasks that wait on the network can have more threads than cores, computations cannot.</p>
<p>The executor asks the database for jobs ready to run at intervals. The most important settings:</p>
""" + code('yaml', C['EXEC_YAML']) + r"""
<table>
<thead><tr><th>Setting</th><th>What it changes</th><th>When to change it</th></tr></thead>
<tbody>
<tr><td><code>default-async-job-acquire-wait-time</code></td><td>The pause between queries for new jobs when the previous one returned nothing</td><td>Shorten it when the delay of asynchronous steps is noticeable to users</td></tr>
<tr><td><code>default-timer-job-acquire-wait-time</code></td><td>The same for timers</td><td>In tests (module 15 showed 9.9 s instead of 0.2 s); usually leave it in production</td></tr>
<tr><td><code>max-async-jobs-due-per-acquisition</code></td><td>The number of jobs fetched by one query</td><td>Lower it when one node takes work away from the others</td></tr>
<tr><td><code>async-job-lock-time</code></td><td>The time after which a locked job counts as abandoned and is given to others</td><td>Raise it when single jobs really take long</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>A long job holds a thread and a transaction</b></div><p>A job runs in a database transaction that lasts until the next wait state. A service call that takes a minute holds a pool thread and a database connection for a minute. Long operations are better handed to an external worker from module 13 or split with asynchronous boundaries.</p></aside>
"""),
("Cluster and database", r"""
<p>Flowable has no separate cluster server. Several application instances pointing at the same database already form a cluster: they all see the same processes and share jobs through locks in the tables. The node that acquired a job writes its name and the lock time into it. If the node dies, the job returns to the pool once the lock time passes, and someone else runs it.</p>
<p>A common split of roles: some nodes serve users and REST, others run jobs. One setting tells them apart:</p>
""" + code('properties', C['NODES']) + r"""
<p>This way a sudden wave of timers does not slow down responses to users, and worker nodes can scale independently. A node without an executor still creates jobs, for example when it starts a process with an asynchronous boundary; it just does not run them.</p>
<ol>
<li><b>Database connection pool.</b> Each executor thread needs a connection for the duration of a job. The connection pool must fit the process and case executor threads, user queries and the rest of the application. A pool that is too small shows up as threads waiting for a connection, not as an error in Flowable.</li>
<li><b>Conflicts when acquiring jobs.</b> When many nodes ask for the same jobs at once, some attempts end in an optimistic locking conflict. That is normal and harmless, but with many nodes it wears on the database. The <code>global-acquire-lock-enabled</code> setting makes only one node acquire jobs at a time, while all of them run them.</li>
<li><b>The clock.</b> Timers compare the time in the database with the node's time. Nodes with a drifting clock fire timers too early or too late, so time synchronisation on the servers is mandatory.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>The same model</b></div><p>Camunda 7 works the same way: a shared database, job locks in a table, the executor switched off on API nodes. Camunda 8 is a different world: Zeebe has its own cluster with partitions and replication, and a relational database is not the shared point.</p></aside>
"""),
("The database schema in production", r"""
<p>In earlier modules the engine created its tables at startup. In production usually only the DBA may change the schema, and the application connects with an account that has no right to <code>CREATE TABLE</code>. Then automatic updates are switched off and the engine only checks that the schema matches the library. We tested both cases that happen then:</p>
""" + code('text', C['SCHEMA_ERR']) + r"""
<p>Both errors appear at application startup, not during work, and that is a good thing: an application with a mismatched schema will not start at all. The scripts for the DBA are inside the engine jar, separately for each database, in a version that creates the schema from scratch and one that updates it from version to version:</p>
""" + code('text', C['SCRIPTS']) + r"""
<table>
<thead><tr><th><code>database-schema-update</code> setting</th><th>Effect</th><th>Where to use it</th></tr></thead>
<tbody>
<tr><td><code>true</code></td><td>Creates missing tables and updates the schema to the library version</td><td>Development, tests, small deployments with a fully privileged account</td></tr>
<tr><td><code>false</code></td><td>Only checks the version; does not start on a mismatch</td><td>Production with a schema managed by the DBA</td></tr>
<tr><td><code>create-drop</code></td><td>Creates at startup, drops at shutdown</td><td>Tests only</td></tr>
</tbody>
</table>
<p>If you keep automatic updates on a cluster, several nodes starting at once may try to change the schema at the same time. The <code>use-lock-for-database-schema-update</code> setting (off by default) makes only one of them do it, while the others wait for the lock up to the time given in <code>schema-lock-wait-time</code>.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>The schema update is a separate deployment step</b></div><p>When moving to a new Flowable version, the DBA first runs the update scripts on a copy of the database and measures the time, then on production, and only then does the new application version start. History scripts can take long on large tables, because they add columns to tables with millions of rows.</p></aside>
"""),
("Monitoring", r"""
<p>In module 14 we saw the <code>/actuator/flowable</code> endpoint with information about the engine. Alerts, however, need numbers that the monitoring system reads regularly. Flowable does not publish Micrometer metrics on its own, but everything that matters can be counted with a <code>ManagementService</code> query. We promised this in module 14; here are the two most important metrics:</p>
""" + code('java', C['METRICS']) + r"""
<p>A test with a service task that always throws, after three attempts, showed the job in the dead letter table and the metric at 1:</p>
""" + code('text', C['METRICS_LOG']) + r"""
<table>
<thead><tr><th>What to measure</th><th>Where from</th><th>What a rise means</th></tr></thead>
<tbody>
<tr><td>Dead letter jobs</td><td><code>createDeadLetterJobQuery().count()</code></td><td>Instances are stuck waiting for a person; alert from the first one</td></tr>
<tr><td>Overdue timers</td><td><code>createTimerJobQuery().executable().count()</code></td><td>The executor cannot keep up or runs on no node at all</td></tr>
<tr><td>Jobs waiting to run</td><td><code>createJobQuery().executable().count()</code></td><td>Too few threads or a slow external service</td></tr>
<tr><td>Unassigned user tasks</td><td><code>taskService.createTaskQuery().taskUnassigned().count()</code></td><td>An organisational problem, not a technical one</td></tr>
</tbody>
</table>
<p>Every metric read is a database query. A few metrics read every 30 seconds are nothing, but it is not worth counting dozens of combinations filtered by variables this way. Business figures, for example the number of orders in a given step, are better counted from history every few minutes or in a data warehouse.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>An empty queue does not mean everything works</b></div><p>When the executor is switched off on all nodes, for example because an API node's configuration was copied, no new dead letter jobs appear; timers simply do not fire. That is why it pays to measure overdue timers next to dead letter jobs: they grow exactly when nobody is working.</p></aside>
"""),
("Moving to version 8.0", r"""
<p>The course has used Flowable 8.0.0 from the start. Projects on version 7 go through several changes at once, because version 8 follows Spring Boot 4. The list of things we ran into in the modules:</p>
<table>
<thead><tr><th>Change</th><th>What to do</th><th>Where in the course</th></tr></thead>
<tbody>
<tr><td>Spring Boot 4 and Spring 7</td><td>Move the application to Spring Boot 4 first, then Flowable</td><td>Module 14</td></tr>
<tr><td>Jackson 3 instead of Jackson 2</td><td>JSON variables are now <code>tools.jackson</code>; there is a switch for the transition</td><td>Module 5</td></tr>
<tr><td>No Jackson starter among transitive dependencies</td><td>Add <code>spring-boot-starter-jackson</code></td><td>Module 12</td></tr>
<tr><td>JUnit 3 and 4 support removed</td><td>Rewrite tests to JUnit 5 and <code>@FlowableTest</code></td><td>Module 15</td></tr>
<tr><td><code>@MockBean</code> replaced by <code>@MockitoBean</code></td><td>Change the annotations in tests</td><td>Module 15</td></tr>
<tr><td>External worker client in version 2.0.0</td><td>Upgrade together with the engine</td><td>Module 13</td></tr>
<tr><td>Database schema 7.2.0.2 → 8.0.0.0</td><td>Run the update scripts</td><td>Lesson 3 of this module</td></tr>
</tbody>
</table>
""" + code('xml', C['UPGRADE']) + r"""
<p>Jackson usually takes the most work. Code that puts <code>com.fasterxml.jackson.databind.JsonNode</code> objects into variables stops working after the move, because the engine now expects types from the <code>tools.jackson</code> package. Before rewriting all the code, you can keep the old format:</p>
""" + code('properties', C['JACKSON2']) + r"""
<ol>
<li>Move to Java 17 or later and Spring Boot 4 without changing Flowable if possible, or together with it in one branch.</li>
<li>Upgrade Flowable to 8.0.0, turn on the Jackson 2 switch and get the tests green.</li>
<li>Run the update scripts on a copy of the production database and measure the time.</li>
<li>Deploy, then gradually rewrite the code to Jackson 3 and remove the switch.</li>
</ol>
"""),
("Typical problems", r"""
<p>Most production reports come down to a handful of recurring causes. The table collects the symptoms that came up in the course, with the place where we explained them:</p>
<table>
<thead><tr><th>Symptom</th><th>Most common cause</th><th>What to do</th></tr></thead>
<tbody>
<tr><td>An instance is stuck, nothing happens</td><td>A job in the dead letter jobs after three failed attempts</td><td>Fix the cause, move the job back (module 8, module 13)</td></tr>
<tr><td>Timers do not fire</td><td>The executor is switched off on all nodes</td><td>Check <code>async-executor-activate</code> on worker nodes</td></tr>
<tr><td>Asynchronous steps start a few seconds late</td><td>The default pause between job acquisitions</td><td>Shorten the executor's wait time</td></tr>
<tr><td>Changing one file bumped the versions of all processes</td><td>The default auto-deployment mode</td><td>The <code>single-resource</code> mode (module 14)</td></tr>
<tr><td>Old instances fail after a deployment</td><td>A delegate or bean used by the old version was removed</td><td>Keep the code until old instances finish, or migrate them (module 17)</td></tr>
<tr><td>A task does not show on a candidate's list</td><td>IDM switched off; a query by user returns zero without an error</td><td>Query by groups or plug in your own groups (module 14)</td></tr>
<tr><td>The database grows forever</td><td>History without cleanup</td><td>Turn on cleanup and pick the history level (module 16)</td></tr>
<tr><td>The application does not start after an upgrade</td><td>The schema is on the old version with updates switched off</td><td>Update scripts before deployment (lesson 3)</td></tr>
<tr><td>An expression does not see a variable</td><td>A missing variable throws an exception instead of giving an empty value</td><td>Check whether the variable exists (module 5)</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Dead letter jobs first, logs second</b></div><p>When someone reports that "the process got stuck", the first question is: does the instance have a dead letter job? The exception message stored with the job usually tells you right away what happened, while searching the logs of several nodes takes much longer.</p></aside>
"""),
],
quiz=[
("Which thread pool did a Spring Boot application with no extra settings run Flowable jobs on?", ["Flowable's own pool named flowable-async", "Spring's shared pool (thread task-1)", "The HTTP request thread", "Virtual threads"], 1, "A dedicated pool comes from an AsyncTaskExecutor bean with the @ProcessAsync qualifier."),
("What distinguishes an API node from a worker node in a Flowable cluster?", ["A different database", "The job executor switched off (async-executor-activate=false)", "A different Flowable version", "No CMMN engine"], 1, "Nodes share the database; only those with the executor on run jobs."),
("What happens to a job when the node that acquired it dies?", ["The job is lost", "Once the lock time passes it returns to the pool and another node runs it", "The instance is cancelled", "The job goes straight to the dead letter jobs"], 1, "The lock time is set by async-job-lock-time."),
("What does the engine do with database-schema-update=false and a 7.2 schema?", ["Updates the schema", "Does not start and reports a version mismatch", "Runs in compatibility mode", "Drops the tables"], 1, "In the test: FlowableWrongDbException, version mismatch."),
("Where are the SQL scripts for updating the schema?", ["They must be downloaded from Flowable Enterprise", "In the engine jar, under org/flowable/db/upgrade", "Hibernate generates them", "In the Docker image"], 1, "Separately for each supported database."),
("Why measure overdue timers next to dead letter jobs?", ["Because dead letter jobs cannot be counted", "Because with the executor off no dead letter jobs appear, but overdue timers grow", "Because timers are more expensive", "Because Micrometer requires it"], 1, "An empty dead letter queue does not mean anyone is working."),
("How do you temporarily keep the old JSON variable format after moving to Flowable 8?", ["Stay on Spring Boot 3", "flowable.variable-json-mapper=jackson2", "Switch off JSON variables", "You cannot"], 1, "It is a switch for the move from Jackson 2 to Jackson 3."),
],
)
