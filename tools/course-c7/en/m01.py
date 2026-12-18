M = dict(
n=1, t="Camunda 7 in a nutshell", short="Camunda 7 in a nutshell", track="Foundation",
intro="Where Camunda 7 came from, what it is made of, how you run it and where it keeps its state. This is the map that every later module comes back to.",
lessons=[
("History, editions and lifecycle", r"""
<p><strong>Camunda 7</strong> (formerly <em>Camunda BPM</em>, later <em>Camunda Platform 7</em>) is a BPMN 2.0, DMN 1.3 and CMMN 1.1 process engine written in Java. It appeared in 2013 as a <strong>fork of Activiti</strong>: the Camunda team had co-developed Activiti and, once its vision drifted apart from Alfresco's, went its own way. That is why many names (for example the <code>ACT_*</code> tables and the notion of an <em>execution</em>) are shared with Activiti and Flowable. If you know Flowable you will find your way around C7 quickly, and the other way round.</p>
<p>The key facts worth keeping in mind:</p>
<table>
<thead>
<tr>
<th>Topic</th>
<th>Camunda 7</th>
</tr>
</thead>
<tbody>
<tr>
<td>Core</td>
<td>a Java library (<code>camunda-engine</code>) plus a relational database</td>
</tr>
<tr>
<td>CE licence</td>
<td>Apache 2.0 (Community Edition)</td>
</tr>
<tr>
<td>EE</td>
<td>Enterprise Edition: paid, extra Cockpit features, Optimize, support, patches</td>
</tr>
<tr>
<td>Release cycle</td>
<td>a minor every six months (April / October), e.g. 7.18, 7.19, 7.20…</td>
</tr>
<tr>
<td>Last minor</td>
<td><strong>7.24</strong> (14 October 2025), an LTS release</td>
</tr>
<tr>
<td>End of CE</td>
<td>October 2025: no further releases or security fixes for CE</td>
</tr>
<tr>
<td>End of EE</td>
<td>support and patches (April/October) until <strong>April 2030</strong></td>
</tr>
<tr>
<td>Spring Boot</td>
<td>up to 7.19 Spring Boot 2.x (javax); from 7.20 Spring Boot 3 (Jakarta EE)</td>
</tr>
</tbody>
</table>
<p>What this means in practice: most companies running C7 today are in one of three states. They are (1) on EE and planning a migration, (2) on CE without support (a security risk) or moving to community forks (for example Operaton or CIB seven), or (3) already migrating to C8.</p>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>Why C8 exists at all</b></div><p>C7 scales up mainly through the database: all engine nodes share one relational database, and that database is the bottleneck. Zeebe (C8) gave up the relational database as the source of truth. State lives in a replicated event log (event sourcing, Raft, partitions), so it scales horizontally. The price is that there is no shared transaction with business code, and the model is "everything through remote workers".</p></aside>
"""),
("Architecture: the engine as a library", r"""
<p>The most important thing to understand: <strong>the C7 engine is not a server, it is a Java library</strong>. It runs in the thread of whoever called it and saves its state in a relational database through MyBatis.</p>
<pre><code class="language-text"> ┌───────────────── Your application (JVM) ────────────────┐
 │  REST controller / Kafka listener / Scheduler            │
 │          │ runtimeService.startProcessInstanceByKey(...)  │
 │          ▼                                               │
 │  ┌──────────── Process Engine ───────────────┐           │
 │  │ Services API  →  Command Executor         │           │
 │  │ BPMN parser   →  PVM (Process Virtual M.) │           │
 │  │ Job Executor (background threads)         │           │
 │  │ Persistence (MyBatis)  ───────────────────┼──► RDBMS  │
 │  └───────────────────────────────────────────┘           │
 │  JavaDelegate / listeners run in the SAME thread         │
 └──────────────────────────────────────────────────────────┘
</code></pre>
<p>The consequences of this model (we will come back to them many times):</p>
<ul>
<li><strong>Engine nodes are stateless</strong>: all state is in the database. A cluster is simply N application instances connected to the same database, with no communication between them.</li>
<li>Business code (JavaDelegate) runs <strong>in the same transaction</strong> as the process state update, so you can save a business entity and move the process forward atomically.</li>
<li>The engine proceeds synchronously until it reaches a <strong>wait state</strong> (user task, timer, message, async continuation). Only then does it commit.</li>
<li>"Background" work (timers, async) is done by the <strong>Job Executor</strong>: a thread pool in every instance that polls the database for jobs (the <code>ACT_RU_JOB</code> table).</li>
<li>Concurrency is handled by <strong>optimistic locking</strong> (the <code>REV_</code> column), hence the famous <code>OptimisticLockingException</code>.</li>
</ul>
<p>Internally, BPMN is translated into the <strong>PVM</strong> model (Process Virtual Machine): a set of activities, transitions and <em>executions</em>. You do not need to know the PVM, but its names leak into the API (for example <code>ActivityExecution</code>, <em>activity instance</em>).</p>
"""),
("Deployment models and distributions", r"""
<p>C7 can be run in several ways. The deployment model you choose affects transactions, testing, upgrades and how you integrate with the rest of the system.</p>
<p><strong>1. Embedded engine (Spring Boot)</strong>, the most popular option today. The engine is a Maven dependency of the application (<code>camunda-bpm-spring-boot-starter</code>), and the application is engine plus processes plus delegates. Optionally, the same JARs expose the webapps (Cockpit, Tasklist, Admin) and the REST API.
- Pros: simple deployment (one JAR/image), shared Spring transactions, JUnit tests, no classloader problems.
- Cons: every microservice with processes has its own engine and its own database (or schema); an engine upgrade means redeploying the application.</p>
<p><strong>2. Shared engine (application server)</strong>, the classic option from the Java EE era. The engine is installed on Tomcat/WildFly/JBoss (a pre-packaged distribution), and processes are deployed as <strong>process applications</strong> (a WAR with <code>@ProcessApplication</code> and <code>META-INF/processes.xml</code>). One engine serves many applications.
- Cons: classloader problems (variable deserialisation, delegate classes), a shared lifecycle, harder testing. Mostly legacy today.</p>
<p><strong>3. Camunda Run</strong>, a ready-made, slimmed-down distribution (Spring Boot underneath) started as a standalone process or Docker image: engine plus REST plus webapps, configured in <code>configuration/default.yml</code> / <code>production.yml</code>. There is no custom Java code inside (apart from plugins in <code>userlib</code>), so the logic goes through <strong>external tasks</strong>.</p>
<p><strong>4. Remote engine + external tasks</strong>, an architectural pattern rather than a distribution: the engine (usually Camunda Run or a separate Spring Boot application) is central, and microservices talk to it only through the REST API (<code>/engine-rest</code>) and external task workers. This is the closest to the C8 model.</p>
<p><strong>5. Quarkus extension</strong>, available since 7.16; a niche option.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Typical setups in practice</b></div><p>The most common setup today is an embedded engine in Spring Boot, where each service has its own database schema and Cockpit is exposed from one application. A shared engine on WildFly/Tomcat usually means older, corporate systems (classloaders, <code>processes.xml</code>, JNDI). Camunda Run with external task workers in Node or Python is the newer approach, the closest to the C8 model.</p></aside>
"""),
("Components and web applications", r"""
<table>
<thead>
<tr>
<th>Component</th>
<th>What it is for</th>
<th>CE/EE</th>
</tr>
</thead>
<tbody>
<tr>
<td><strong>Camunda Modeler</strong> (desktop)</td>
<td>modelling BPMN/DMN/Forms, deploying to the engine over REST</td>
<td>CE</td>
</tr>
<tr>
<td><strong>Cockpit</strong></td>
<td>monitoring and operations: instances, incidents, variables, job retries, instance modification</td>
<td>CE + EE extensions</td>
</tr>
<tr>
<td><strong>Tasklist</strong></td>
<td>user task list, forms, filters</td>
<td>CE</td>
</tr>
<tr>
<td><strong>Admin</strong></td>
<td>users, groups, tenants, authorizations, system configuration</td>
<td>CE</td>
</tr>
<tr>
<td><strong>Welcome</strong></td>
<td>start page with the user profile</td>
<td>CE</td>
</tr>
<tr>
<td><strong>REST API</strong></td>
<td><code>/engine-rest</code>: every engine operation over HTTP</td>
<td>CE</td>
</tr>
<tr>
<td><strong>Optimize</strong></td>
<td>process reports and analytics (imports data from history)</td>
<td>EE</td>
</tr>
</tbody>
</table>
<p>The EE version of Cockpit adds, among other things, a historical view of completed instances, heatmaps, reports, richer batch operations and more convenient instance modification and migration from the UI. In CE many of these operations are possible, but through the API.</p>
<p>The C7 webapps are written in AngularJS (Tasklist and embedded forms, which is why "embedded forms" are HTML with <code>cam-variable-name</code> attributes). The webapps rely on an <strong>HTTP session</strong>, so behind a load balancer you need sticky sessions.</p>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>Counterparts</b></div><p>Cockpit → <strong>Operate</strong>, Tasklist → <strong>Tasklist</strong> (a new one), Admin → <strong>Identity</strong> / Admin in the Orchestration Cluster (8.8+), Optimize → Optimize, REST API (<code>/engine-rest</code>) → <strong>Orchestration Cluster REST API (v2)</strong>.</p></aside>
"""),
("Data model: the ACT_* tables", r"""
<p>In C7 the database <strong>is</strong> the process state. Knowing the key tables makes diagnosing production problems much easier. The prefixes:</p>
<table>
<thead>
<tr>
<th>Prefix</th>
<th>Meaning</th>
<th>Examples</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>ACT_RE_</code></td>
<td><strong>RE</strong>pository: definitions and deployments</td>
<td><code>ACT_RE_DEPLOYMENT</code>, <code>ACT_RE_PROCDEF</code>, <code>ACT_RE_DECISION_DEF</code></td>
</tr>
<tr>
<td><code>ACT_RU_</code></td>
<td><strong>RU</strong>ntime: current state (deleted when the instance ends)</td>
<td><code>ACT_RU_EXECUTION</code>, <code>ACT_RU_TASK</code>, <code>ACT_RU_VARIABLE</code>, <code>ACT_RU_JOB</code>, <code>ACT_RU_INCIDENT</code>, <code>ACT_RU_EXT_TASK</code>, <code>ACT_RU_EVENT_SUBSCR</code>, <code>ACT_RU_BATCH</code></td>
</tr>
<tr>
<td><code>ACT_HI_</code></td>
<td><strong>HI</strong>story: audit, kept after the instance ends</td>
<td><code>ACT_HI_PROCINST</code>, <code>ACT_HI_ACTINST</code>, <code>ACT_HI_TASKINST</code>, <code>ACT_HI_VARINST</code>, <code>ACT_HI_DETAIL</code>, <code>ACT_HI_INCIDENT</code>, <code>ACT_HI_JOB_LOG</code></td>
</tr>
<tr>
<td><code>ACT_GE_</code></td>
<td><strong>GE</strong>neral: binary data, properties</td>
<td><code>ACT_GE_BYTEARRAY</code> (BPMN XML, serialised variables, stack traces), <code>ACT_GE_PROPERTY</code> (schema version)</td>
</tr>
<tr>
<td><code>ACT_ID_</code></td>
<td><strong>ID</strong>entity: users/groups</td>
<td><code>ACT_ID_USER</code>, <code>ACT_ID_GROUP</code>, <code>ACT_ID_MEMBERSHIP</code>, <code>ACT_ID_TENANT</code></td>
</tr>
<tr>
<td><code>ACT_RU_AUTHORIZATION</code></td>
<td>authorizations</td>
<td>–</td>
</tr>
</tbody>
</table>
<p>Important columns and effects:</p>
<ul>
<li><strong><code>REV_</code></strong>: the row revision number; every update is <code>UPDATE ... WHERE ID_ = ? AND REV_ = ?</code>. If 0 rows were updated → <code>OptimisticLockingException</code>.</li>
<li><strong><code>ACT_RU_EXECUTION</code></strong>: the execution tree. A process instance is the row whose <code>ID_ = PROC_INST_ID_</code>; parallel branches and scopes are child rows (<code>PARENT_ID_</code>).</li>
<li><strong><code>ACT_RU_EVENT_SUBSCR</code></strong>: "what the process is waiting for": message/signal/conditional/compensate subscriptions. Correlating a message is in practice a query against this table.</li>
<li><strong><code>ACT_RU_JOB</code></strong>: the Job Executor's work queue: async continuations, timers, batch jobs, history cleanup. Columns <code>LOCK_OWNER_</code>, <code>LOCK_EXP_TIME_</code>, <code>RETRIES_</code>, <code>DUEDATE_</code>, <code>EXCEPTION_MSG_</code>.</li>
<li><strong><code>ACT_GE_BYTEARRAY</code></strong>: grows in the least obvious way (serialised objects, incident stack traces, variable history).</li>
</ul>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>From practice</b></div><p>The classic "why is the process stuck" diagnosis: <code>select * from ACT_RU_JOB where PROCESS_INSTANCE_ID_ = ?</code>, then look at <code>RETRIES_</code> (0 = incident), <code>DUEDATE_</code> (in the future = waiting), <code>LOCK_OWNER_</code>/<code>LOCK_EXP_TIME_</code> (locked by a node that died; it is released once the lock expires) and <code>SUSPENSION_STATE_</code>.</p></aside>
"""),
],
quiz=[
("What is the Camunda 7 engine from the point of view of application architecture?", ["A separate server that communicates only over gRPC", "A Java library that runs in the caller's thread and saves state in a relational database", "A broker with a replicated event log (Raft)", "A SaaS service available only in Camunda's cloud"], 1, "C7 is a library (embedded). Even Camunda Run or a shared engine are only wrappers around the same library. The broker model with an event log is Zeebe (C8)."),
("How do the nodes of a C7 cluster coordinate work among themselves?", ["Through a gossip protocol and leader election", "Through Hazelcast", "They do not talk to each other directly: they share the database and use optimistic locking", "Through Kafka"], 2, "C7 nodes are stateless and know nothing about each other. The only shared point is the database; conflicts are detected by the REV_ column (optimistic locking), and jobs are \"reserved\" through LOCK_OWNER_."),
("Which table do you look in to find which message a process instance is waiting for?", ["ACT_RU_JOB", "ACT_HI_ACTINST", "ACT_RU_EVENT_SUBSCR", "ACT_RE_PROCDEF"], 2, "Event subscriptions (message, signal, conditional, compensate) are in ACT_RU_EVENT_SUBSCR. Message correlation looks for a matching subscription exactly there."),
("Until when does Camunda 7 Enterprise Edition get support and patches?", ["Until October 2025", "Until April 2027", "Until April 2030", "Indefinitely"], 2, "CE reached its end with 7.24 (October 2025). EE gets Environment Update Releases (April/October) until April 2030."),
("Which C7 deployment model is conceptually closest to Camunda 8?", ["A shared engine on WildFly", "An embedded engine with JavaDelegate", "A central engine (e.g. Camunda Run) + external task workers over REST", "An in-memory engine with H2"], 2, "In C8 all the logic lives in remote job workers. In C7 the equivalent is a central engine with external tasks: the code does not run inside the engine's process."),
("Why do the C7 webapps in a cluster behind a load balancer usually need sticky sessions?", ["Because Cockpit/Tasklist authentication is held in the HTTP session of a given instance", "Because the engine keeps process state in memory", "Because the REST API is stateful", "They do not: C7 uses JWT"], 0, "Process state is in the database, but the webapp login session is a classic HTTP session. Without sticky sessions (or a shared session) users are logged out at random."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm01_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
