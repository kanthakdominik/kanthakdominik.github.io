M = dict(
n=2, t="The architecture of the engines", short="Engine architecture", track="Foundations",
intro="Which engines make up Flowable, how they fit together, which services they share, where they keep their data, and how an engine embedded in an application differs from a REST server. After this module you will know where to look for everything the following lessons talk about.",
lessons=[
("A family of engines", r"""
<p>When people say “the Flowable engine”, they usually mean the BPMN process engine. In fact Flowable is a <strong>family of engines</strong>, each handling one kind of model or one responsibility. You can use one of them, several or all at once, and each is a separate Maven artifact.</p>
<table>
<thead><tr><th>Engine</th><th>What it runs</th><th>Main object</th></tr></thead>
<tbody>
<tr><td>Process (BPMN)</td><td>BPMN 2.0 processes: flows, tasks, events, gateways</td><td><code>ProcessEngine</code></td></tr>
<tr><td>Case (CMMN)</td><td>CMMN 1.1 cases: plans, stages, sentries, milestones</td><td><code>CmmnEngine</code></td></tr>
<tr><td>Decision (DMN)</td><td>DMN decision tables and decision services</td><td><code>DmnEngine</code></td></tr>
<tr><td>Event Registry</td><td>Event and channel definitions, receiving and sending over Kafka, JMS or RabbitMQ</td><td><code>EventRegistryEngine</code></td></tr>
<tr><td>Identity (IDM)</td><td>Users, groups, privileges and tokens</td><td><code>IdmEngine</code></td></tr>
<tr><td>App</td><td>App definitions, packages that bundle models of different kinds</td><td><code>AppEngine</code></td></tr>
</tbody>
</table>
<p>These engines are not independent programs talking over the network. They all run in one Java application, use the same database and the same transaction manager, and one of them acts as the <strong>lead engine</strong>. The others are attached to it through so-called <em>configurators</em>, which build a child engine on start-up with the same data source. Thanks to that, a BPMN process can start a CMMN case, call a DMN decision and send an event in one transaction, and a failure in any step rolls everything back together.</p>
<p>In a Spring Boot application you do not have to put this together by hand. The <code>flowable-spring-boot-starter</code> brings in all the engines, and the auto-configuration picks the lead one by itself: if the app engine is on the classpath it becomes the lead, and the process, case, decision and event engines attach to it. Narrower starters, such as <code>flowable-spring-boot-starter-process</code>, bring in only the chosen engine, and each engine can also be switched off with a property, for example <code>flowable.cmmn.enabled=false</code>.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>One engine versus a family</b></div><p>In Camunda 7 a single <code>ProcessEngine</code> handled BPMN, DMN and (formerly) CMMN, and the services for all three standards were available from the same object. In Flowable each standard has its own engine with its own set of services and its own tables. It looks more complicated at first, but it lets you use, for example, the DMN engine alone without BPMN.</p></aside>
"""),
("ProcessEngine and its services", r"""
<p>Each engine exposes its capabilities through a set of <strong>services</strong>, Java interfaces grouped by responsibility. Application code almost never reaches into the engine's internals; everything it does goes through these services. The most important ones are the services of the process engine:</p>
<table>
<thead><tr><th>Service</th><th>Responsible for</th></tr></thead>
<tbody>
<tr><td><code>RepositoryService</code></td><td>Deployments and process definitions: deploying BPMN files, finding definitions, suspending definitions</td></tr>
<tr><td><code>RuntimeService</code></td><td>Running instances: start, variables, messages, signals, querying executions</td></tr>
<tr><td><code>TaskService</code></td><td>User tasks: querying, assigning, completing, comments</td></tr>
<tr><td><code>HistoryService</code></td><td>Historic data of finished and running instances</td></tr>
<tr><td><code>ManagementService</code></td><td>Jobs, timers, database metadata, executing engine commands</td></tr>
<tr><td><code>IdentityService</code></td><td>Users and groups, delegated to the IDM engine</td></tr>
<tr><td><code>FormService</code></td><td>Simple form properties stored in the BPMN model</td></tr>
<tr><td><code>DynamicBpmnService</code></td><td>Changing selected properties of a definition without redeploying</td></tr>
<tr><td><code>ProcessMigrationService</code></td><td>Moving running instances to a new version of the definition</td></tr>
</tbody>
</table>
<p>The other engines have similar sets with a prefix: <code>CmmnRuntimeService</code>, <code>CmmnTaskService</code>, <code>CmmnHistoryService</code>, <code>DmnDecisionService</code>, <code>DmnRepositoryService</code>, <code>EventRepositoryService</code>, <code>IdmIdentityService</code> and so on. Once you understand the layout of the BPMN services, you will find your way around the others without much trouble.</p>
<p>The simplest way to see the engine at work is to build it in a plain <code>main</code> method, with an in-memory H2 database:</p>
<pre><code class="language-java">ProcessEngine engine = ProcessEngineConfiguration
        .createStandaloneInMemProcessEngineConfiguration()
        .buildProcessEngine();

engine.getRepositoryService().createDeployment()
        .addClasspathResource("processes/order.bpmn20.xml")
        .deploy();

ProcessInstance pi = engine.getRuntimeService()
        .startProcessInstanceByKey("order", Map.of("amount", 120));

long open = engine.getTaskService().createTaskQuery()
        .processInstanceId(pi.getId()).count();</code></pre>
<p>This snippet shows the usual rhythm of working with the engine: <code>RepositoryService</code> deploys the model, <code>RuntimeService</code> starts an instance, and <code>TaskService</code> shows where the process has stopped. In Spring Boot the services are ordinary beans, so instead of taking them from the engine object you simply inject them.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Queries share one style</b></div><p>Almost every service offers queries built by chaining methods: <code>createTaskQuery()</code>, <code>createProcessInstanceQuery()</code>, <code>createHistoricProcessInstanceQuery()</code>. You finish them with <code>list()</code>, <code>singleResult()</code>, <code>count()</code> or <code>listPage(from, size)</code>. This one pattern covers most everyday needs.</p></aside>
"""),
("Shared services", r"""
<p>The process and case engines have many needs in common: both create tasks for people, both store variables, both schedule timers and asynchronous work. Instead of writing that twice, Flowable moved these mechanisms into <strong>shared services</strong> that every engine uses.</p>
<table>
<thead><tr><th>Service</th><th>What it does</th><th>Tables</th></tr></thead>
<tbody>
<tr><td>Tasks</td><td>User tasks from BPMN and human tasks from CMMN</td><td><code>ACT_RU_TASK</code>, <code>ACT_HI_TASKINST</code></td></tr>
<tr><td>Variables</td><td>Variables of instances, executions and tasks</td><td><code>ACT_RU_VARIABLE</code>, <code>ACT_HI_VARINST</code></td></tr>
<tr><td>Jobs</td><td>Asynchronous work, timers, suspended and dead jobs, external workers</td><td><code>ACT_RU_JOB</code>, <code>ACT_RU_TIMER_JOB</code>, <code>ACT_RU_DEADLETTER_JOB</code>, <code>ACT_RU_EXTERNAL_JOB</code></td></tr>
<tr><td>Identity links</td><td>Who is a candidate, owner or participant</td><td><code>ACT_RU_IDENTITYLINK</code></td></tr>
<tr><td>Entity links</td><td>Relations between instances, for example a process started from a case</td><td><code>ACT_RU_ENTITYLINK</code></td></tr>
<tr><td>Event subscriptions</td><td>Instances waiting for a message, a signal or an event</td><td><code>ACT_RU_EVENT_SUBSCR</code></td></tr>
<tr><td>Batch</td><td>Operations on many instances at once, for example migration</td><td><code>FLW_RU_BATCH</code>, <code>FLW_RU_BATCH_PART</code></td></tr>
</tbody>
</table>
<p>The most interesting part is how these tables tell the owner of a row apart. A task from a BPMN process has the columns <code>PROC_INST_ID_</code> and <code>EXECUTION_ID_</code> filled in, while a task from a CMMN case leaves them empty and fills <code>SCOPE_ID_</code>, <code>SUB_SCOPE_ID_</code> and <code>SCOPE_TYPE_</code> with the value <code>cmmn</code> instead. That way one task table serves both engines, and a task list in an application can show tasks from processes and cases with a single query.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>The scope columns are new</b></div><p>Tables such as <code>ACT_RU_TASK</code> or <code>ACT_RU_VARIABLE</code> look familiar, but the <code>SCOPE_*</code> columns have no counterpart in Camunda 7. If you write your own SQL reports, remember that a task without <code>PROC_INST_ID_</code> is not an error: it is simply a task from a CMMN case.</p></aside>
"""),
("The database and its tables", r"""
<p>All of Flowable's state lives in a relational database. The engine artifacts contain table creation scripts for PostgreSQL, MySQL, Oracle, Microsoft SQL Server, DB2, CockroachDB and the in-memory databases H2 and HSQL, so the choice of database is rarely a limitation. Table names tell you who owns them and what kind of data they hold.</p>
<table>
<thead><tr><th>Prefix</th><th>Owner</th><th>Examples</th></tr></thead>
<tbody>
<tr><td><code>ACT_RE_</code></td><td>BPMN repository: deployments and definitions</td><td><code>ACT_RE_DEPLOYMENT</code>, <code>ACT_RE_PROCDEF</code></td></tr>
<tr><td><code>ACT_RU_</code></td><td>Runtime data; the row disappears when the instance ends</td><td><code>ACT_RU_EXECUTION</code>, <code>ACT_RU_TASK</code>, <code>ACT_RU_JOB</code></td></tr>
<tr><td><code>ACT_HI_</code></td><td>History; stays after the instance ends</td><td><code>ACT_HI_PROCINST</code>, <code>ACT_HI_ACTINST</code></td></tr>
<tr><td><code>ACT_GE_</code></td><td>General data: engine properties, binary files</td><td><code>ACT_GE_PROPERTY</code>, <code>ACT_GE_BYTEARRAY</code></td></tr>
<tr><td><code>ACT_ID_</code></td><td>IDM engine</td><td><code>ACT_ID_USER</code>, <code>ACT_ID_GROUP</code></td></tr>
<tr><td><code>ACT_CMMN_</code></td><td>Case engine</td><td><code>ACT_CMMN_RU_CASE_INST</code>, <code>ACT_CMMN_RU_PLAN_ITEM_INST</code></td></tr>
<tr><td><code>ACT_DMN_</code></td><td>Decision engine</td><td><code>ACT_DMN_DECISION</code>, <code>ACT_DMN_HI_DECISION_EXECUTION</code></td></tr>
<tr><td><code>FLW_EVENT_</code>, <code>FLW_CHANNEL_</code></td><td>Event Registry</td><td><code>FLW_EVENT_DEFINITION</code>, <code>FLW_CHANNEL_DEFINITION</code></td></tr>
<tr><td><code>ACT_APP_</code></td><td>App engine</td><td><code>ACT_APP_DEPLOYMENT</code>, <code>ACT_APP_APPDEF</code></td></tr>
</tbody>
</table>
<p>On start-up the engine checks the schema version stored in the database and acts according to <code>flowable.database-schema-update</code>. The Spring Boot default, <code>true</code>, creates missing tables and upgrades existing ones to the engine's version. The value <code>false</code> only checks compatibility and aborts the start if the schema differs. The values <code>create-drop</code> and <code>drop-create</code> are useful in tests.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Automatic schema upgrades in production</b></div><p>The <code>true</code> setting is convenient locally, but in production it means the first application instance with a new Flowable version changes the database schema while starting. Many teams prefer to set <code>false</code> there and run the upgrade scripts from the Flowable artifacts deliberately, as part of the deployment, for example through Flyway or Liquibase. We will come back to this in module 18.</p></aside>
<p>It is also worth remembering a simple rule: you do not write to the engine's tables. Reading them when diagnosing problems is fine, but every change should go through the services, because the engine keeps revision counters for optimistic locking and relations in those tables, which a manual change can easily miss.</p>
"""),
("Embedded engine or REST server", r"""
<p>Flowable can be run in two basic ways, and that choice shapes the rest of the architecture.</p>
<p><strong>An embedded engine</strong> runs inside your application, most often Spring Boot. Business code calls the services directly, Java delegates run in the same process, and the engine and the application share a database transaction. This is the most common and most natural way to use Flowable.</p>
<p><strong>A REST server</strong> is the ready-made <code>flowable-rest</code> application, also available as the Docker image <code>flowable/flowable-rest</code>. The engine runs in it on its own, and your services talk to it over HTTP: they deploy models, start instances, complete tasks. Code cannot then run inside the engine as a delegate, so the work in processes is done by external workers that fetch tasks over REST, much like job workers in Camunda 8.</p>
<table>
<thead><tr><th>Question</th><th>Embedded engine</th><th>REST server</th></tr></thead>
<tbody>
<tr><td>Where does the process code run?</td><td>In the engine, as delegates and listeners</td><td>In external workers</td></tr>
<tr><td>Transaction with business code</td><td>Shared</td><td>Separate, idempotency matters</td></tr>
<tr><td>Languages of the services</td><td>Java or another JVM language</td><td>Any, over HTTP</td></tr>
<tr><td>Deploying a new version of the code</td><td>Together with the application</td><td>Engine and services deployed separately</td></tr>
</tbody>
</table>
<p>In both variants you can run several nodes on one database. The nodes do not talk to each other directly; they coordinate through the database, where they lock the jobs they are about to run, and optimistic locking protects against concurrent changes to the same instance. It is a simple cluster model that works well under moderate load, but it has the same ceiling as Camunda 7: throughput is ultimately limited by a single database.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>A mixed model is normal</b></div><p>In practice many systems combine both approaches: the main application embeds the engine and runs simple steps as delegates, while long-running operations, or ones that need another language, are handed to external workers. The course shows both variants: in module 3 you will run the REST server in Docker, and from module 4 on you will mostly work with an engine embedded in Spring Boot.</p></aside>
"""),
],
quiz=[
("Which object is the entry point to the CMMN case engine?", ["ProcessEngine", "CmmnEngine", "CaseService", "AppEngine"], 1, "Each engine has its own main object and its own services; for CMMN it is CmmnEngine with services such as CmmnRuntimeService."),
("What ties together the Flowable engines running in one application?", ["Communication over REST", "The same data source and transaction manager, attached through configurators to the lead engine", "A shared Kafka queue", "Nothing, each engine has its own database"], 1, "Child engines are built by configurators with the same data source, so they can work in one transaction."),
("Which service deploys a BPMN file?", ["RuntimeService", "ManagementService", "RepositoryService", "DynamicBpmnService"], 2, "RepositoryService manages deployments and process definitions."),
("How do you recognise a task from a CMMN case in the ACT_RU_TASK table?", ["PROC_INST_ID_ is filled in", "SCOPE_TYPE_ = cmmn and SCOPE_ID_ is filled in, while PROC_INST_ID_ is empty", "It is in a separate ACT_CMMN_TASK table", "Its id has a CMMN_ prefix"], 1, "The shared task table serves both engines; CMMN tasks are described by the SCOPE_* columns."),
("What does flowable.database-schema-update=false do?", ["Drops the schema on shutdown", "Creates and upgrades the tables on start-up", "Only checks schema compatibility and aborts the start if it does not match", "Turns off history"], 2, "The value false does not change the database; if the schema version does not match the engine, the start fails."),
("How do Flowable nodes running on one database coordinate?", ["Through the Raft protocol", "Through the database: job locks and optimistic locking", "Through Hazelcast", "Several nodes cannot be run"], 1, "Nodes do not talk to each other directly; they lock jobs in the database, and row revisions protect against concurrent changes."),
("Where does process code run when the engine runs as a flowable-rest server?", ["In Java delegates deployed together with the model", "In external workers that fetch work over REST", "In the user's browser", "In the database as stored procedures"], 1, "The REST server does not know your code, so external workers do the work."),
],
)
