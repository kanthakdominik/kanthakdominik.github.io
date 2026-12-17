import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm13_code.py'))
code = C['code']

M = dict(
n=13, t="Persistence in PostgreSQL", short="Persistence in PostgreSQL", track="Data and operations",
intro="Until now most services kept instances in memory, so a restart wiped everything. In this module we connect PostgreSQL through the JDBC add-on and look at exactly what ends up in the database: one table with the binary state of each instance and a few helper tables. We check what survives a restart, what disappears when an instance ends, and what happens when two nodes of the service change the same instance at the same moment. That last experiment shows a setting worth turning on in every service with more than one replica.",
lessons=[
("The JDBC add-on and migrations", r"""
<p>Persistence is one add-on from the KIE family, plus the database driver and the connection pool from Quarkus:</p>
""" + code('xml', C['POM']) + r"""
<p>The configuration names the persistence type, turns on schema migrations and gives an ordinary Quarkus data source. The <code>pers</code> database was empty:</p>
""" + code('properties', C['PROPS']) + r"""
""" + code('text', C['FLYWAY']) + r"""
<p>The add-on has its own Flyway migrations and its own history table, so it does not mix with the application's migrations. After startup the database holds four working tables:</p>
""" + code('text', C['TABLES']) + r"""
<table>
<thead><tr><th>Table</th><th>What it stores</th></tr></thead>
<tbody>
<tr><td><code>process_instances</code></td><td>The state of each active instance as one binary block</td></tr>
<tr><td><code>event_types</code></td><td>Which events an instance is waiting for, for example the <code>paid</code> signal</td></tr>
<tr><td><code>business_key_mapping</code></td><td>The business key given at start and the instance id</td></tr>
<tr><td><code>correlation_instances</code></td><td>Message correlations from module 10</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>Five tables instead of dozens</b></div><p>The Camunda 7 schema has dozens of <code>ACT_RU_*</code> and <code>ACT_HI_*</code> tables with separate rows for executions, variables and tasks. Apache KIE writes the whole instance into one row, and there is no history in this database at all. History and search are the job of the separate Data Index from module 14.</p></aside>
"""),
("What is in an instance row", r"""
<p>The <code>shop</code> process registers an order, waits for the <code>paid</code> signal and then creates a <em>Ship</em> task for the user <code>clerk</code>. After two instances were created the table looks like this:</p>
""" + code('text', C['ROWS']) + r"""
<p>The columns other than <code>payload</code> only help find the row. The whole state, that is variables, active nodes and their data, sits in the <code>payload</code> column in Protocol Buffers format:</p>
""" + code('text', C['DDL']) + r"""
""" + code('text', C['PAYLOAD']) + r"""
<p>In the block you can see the process name, the business key, the variable values wrapped in <code>StringValue</code>, and the <code>wait</code> node where the token stands. It can be read, but you cannot sensibly search it with plain SQL. The next steps of the instance show how the row changes:</p>
""" + code('text', C['LIFE_EN']) + r"""
<ol>
<li><strong>A restart changes nothing.</strong> The instance list after the restart is the same as before it.</li>
<li><strong>The state grows with the instance.</strong> After the signal the block grew from 528 to 1029 bytes, because an active user task with its parameters was added, and the entry about waiting for the signal disappeared from <code>event_types</code>.</li>
<li><strong>A finished instance disappears.</strong> The row was deleted and <code>GET</code> returns 404. This database keeps only what is still running.</li>
<li><strong>The <code>version</code> column stays at 0.</strong> With default settings nobody increments it. Lesson 4 shows what it is for.</li>
</ol>
<div class="call warn"><div class="call-h"><span class="tag">Trap</span><b>The business key is stored, but not used for reading</b></div><p>The <code>businessKey</code> parameter goes into the <code>business_key_mapping</code> table with a unique constraint. The generated endpoint accepts only a UUID, though, so reading by key ends in a 400, and a second start with the same key ends in a 500 and a rolled-back transaction.</p></div>
""" + code('text', C['BKEY']) + r"""
<p>Key uniqueness can therefore be useful as a guard against a double start, but the client then gets a 500 instead of a 409 and has to work out the cause itself. Searching by key is the job of the Data Index.</p>
"""),
("Tasks and timers have their own storage", r"""
<p>The JDBC add-on stores the process state, but not everything that belongs to an instance. In modules 7 and 8 we checked what happens to user tasks and timers when it is the only add-on:</p>
<table>
<thead><tr><th>What</th><th>JDBC add-on only</th><th>With extra storage</th></tr></thead>
<tbody>
<tr><td>Process instance and variables</td><td>Survives a restart</td><td>Survives a restart</td></tr>
<tr><td>User task in <code>/usertasks</code></td><td>List empty after a restart, the old process API still sees the work item</td><td><code>usertask-storage-jpa</code>: task, owner, results and comments come back after a restart</td></tr>
<tr><td>Timer</td><td>Lost on restart, the instance waits forever</td><td><code>embedded-jobs-jpa</code>: <code>job_details</code> table, an overdue timer fires right after startup</td></tr>
</tbody>
</table>
""" + code('xml', C['ADDONS_EN']) + r"""
<p>The task add-on adds 16 <code>jbpm_user_tasks*</code> tables, and the jobs add-on the <code>job_details</code> and <code>job_service_management</code> tables. They all use the same data source and their own migrations, so in practice you add them together with process persistence.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Persistence is three add-ons, not one</b></div><p>If a process has user tasks or timers, the JDBC add-on alone gives a false sense of safety: the instance survives a restart but gets stuck, because its task or timer is gone. Add the storage right away, before the first instance reaches production, because old instances without stored timers will not get them back later.</p></aside>
"""),
("Two nodes, one instance", r"""
<p>A service with persistence in a database can run as several replicas, because each one reads the instance state from the database on every request. I started two copies of the same program on ports 8080 and 8081 and sent them two changes to different fields of the same instance at the same time:</p>
""" + code('text', C['RACE_EN']) + r"""
<p>Each node loaded the whole state block, changed one field in it and wrote everything back. When both did so at the same time, the second write won and the first change disappeared, even though both got status 200. Some conflicts surfaced only by accident, because both nodes tried to insert the same row into <code>event_types</code> at once.</p>
<p>Optimistic locking exists for exactly this. It is turned on with a runtime property, no rebuild needed:</p>
""" + code('text', C['LOCK_EN']) + r"""
<ol>
<li><strong>No change was lost silently.</strong> Every request ended either in a write or in an error.</li>
<li><strong>The <code>version</code> column started to grow.</strong> A write checks that the version in the database is the one the node loaded, and if not, it throws <code>ProcessInstanceOptimisticLockingException</code>.</li>
<li><strong>A conflict is a 500 for the client.</strong> Retrying is up to the client. Generated methods carry <code>@Retry</code> unless you turn fault tolerance off, but it did not help in my test: the retry hit an aborted transaction and the log showed <code>current transaction is aborted</code>.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>More than one replica means the lock is on</b></div><p>Set <code>kogito.persistence.optimistic.lock=true</code> in every service that has more than one replica or accepts parallel requests to the same instance, for example a signal and a task completion. Clients, including your own message consumers, must then be able to retry after an error.</p></aside>
"""),
("When the database goes away", r"""
<p>The last experiment: I stopped the PostgreSQL container while the service was running, and then started it again.</p>
""" + code('text', C['DOWN_EN']) + r"""
<ol>
<li><strong>The failure is quick.</strong> The start request ended with a 500 after 0.13 seconds, without a long wait for a connection.</li>
<li><strong>The health check sees it.</strong> Readiness went to <code>DOWN</code> with status 503, and the reason was the database connection check. In Kubernetes such a pod drops out of traffic by itself.</li>
<li><strong>Recovery needs no service restart.</strong> A few seconds after the database started, new instances were created again and readiness went back to <code>UP</code>.</li>
</ol>
<p>Each generated request runs in one transaction, so a failed write leaves no half-written state. We saw the same mechanism in module 9: an exception in a script at start rolled back the transaction and the instance was never created.</p>
<table>
<thead><tr><th>Setting</th><th>What for</th></tr></thead>
<tbody>
<tr><td><code>kogito.persistence.type=jdbc</code> and <code>kie.flyway.enabled=true</code></td><td>Persistence and automatic schema migrations</td></tr>
<tr><td><code>usertask-storage-jpa</code> and <code>embedded-jobs-jpa</code></td><td>Tasks and timers that survive a restart</td></tr>
<tr><td><code>kogito.persistence.optimistic.lock=true</code></td><td>A conflict instead of a silently lost change</td></tr>
<tr><td>Readiness probe on <code>/q/health/ready</code></td><td>A node without a database leaves traffic</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>The lock is always on there</b></div><p>Camunda 7 always uses optimistic locking on its tables and reports an <code>OptimisticLockingException</code>, and Camunda 8 does not have this problem, because each instance is handled by a single partition leader. In Apache KIE you have to turn the lock on yourself, and without it parallel writes silently overwrite each other.</p></aside>
"""),
],
quiz=[
("Where does the JDBC add-on keep instance variables?", ["In a separate variables table", "In the binary payload block in process_instances", "In event_types", "In the Data Index"], 1, "Protocol Buffers format, one row per instance."),
("What happened to an instance row after the instance ended?", ["It got a COMPLETED status", "It was deleted", "It moved to a history table", "Nothing"], 1, "GET returned 404, and there is no history in this database."),
("What did GET /shop/S-2 return when S-2 was a business key?", ["The instance", "400 Invalid UUID string", "404", "A list of instances"], 1, "The key is stored, but the endpoint accepts only a UUID."),
("What does the JDBC add-on alone give a process with a timer after a restart?", ["The timer fires at once", "The instance comes back, but the timer is lost", "The instance disappears", "Each missed cycle is replayed"], 1, "You need embedded-jobs-jpa."),
("What happened with parallel PATCH requests from two nodes without optimistic locking?", ["Always an error", "Some changes were lost despite status 200", "The nodes queued the changes", "The second change waited for the first"], 1, "In 10 of 14 200/200 pairs one change disappeared."),
("How do you turn on optimistic locking?", ["Rebuild with another add-on", "kogito.persistence.optimistic.lock=true, also at startup", "Add a version column", "You cannot"], 1, "The version column started to grow and a conflict raised an exception."),
("What did the health check show while the database was stopped?", ["UP", "503 DOWN because of database connections", "No answer", "A service restart"], 1, "After the database started the service recovered by itself."),
],
)
