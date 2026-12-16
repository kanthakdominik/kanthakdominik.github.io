import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm02_code.py'))
code = C['code']

M = dict(
n=2, t="Architecture", short="Architecture", track="Foundations",
intro="Apache KIE has no process server to deploy models to. The engine is a library compiled into each service, and everything production needs, such as persistence, events, timers and an overview of instances, is added as add-ons or separate supporting services. This module takes the service from the previous module apart: it shows what is created at build time, what is lost on restart, which add-ons are available and how to assemble the whole in two ways, distributed and compact. We checked both on a running service with PostgreSQL.",
lessons=[
("An engine without a server", r"""
<p>In the previous module the orders service started as a plain Quarkus application. Everything runs inside its Java process at once: the jBPM engine, the definitions of three processes, Drools rules, the generated REST API and user task handling. There is no separate server the service connects to, and there is no database until we add one ourselves.</p>
<p>The simplest way to see what this layout means is to start a process and restart the service. The order enters a subprocess with the user task "Verify order" and waits there:</p>
""" + code('text', C['RESTART']) + r"""
<p>After the restart there is neither an instance nor a task. By default jBPM in Apache KIE keeps everything in memory, and the startup log says so plainly: <code>Initializing InMemoryUsertaskInstances</code>. For learning and tests this is convenient, because the service starts in a second and needs nothing beside it. In production you have to add persistence, which module 13 covers.</p>
<table>
<thead><tr><th></th><th>Camunda 7</th><th>Camunda 8</th><th>jBPM in Apache KIE</th></tr></thead>
<tbody>
<tr><td>Where the engine runs</td><td>In the application or on a shared server</td><td>In a separate Zeebe cluster</td><td>In each service, as a library</td></tr>
<tr><td>How the engine knows a process</td><td>A BPMN file deployed to the database</td><td>A BPMN file deployed to the cluster</td><td>A class generated at build time</td></tr>
<tr><td>Where instance state lives</td><td>The engine's relational database</td><td>Zeebe partitions on broker disks</td><td>Memory by default, a database once an add-on is added</td></tr>
<tr><td>How many processes per service</td><td>Any number</td><td>Not applicable, the cluster is shared</td><td>As many as the service has in its sources</td></tr>
</tbody>
</table>
<p>The last row matters most for design. In Apache KIE a process belongs to a service just like its classes do. If a company has ten processes, there are usually several services, each with its own engine, its own processes and its own database. There is no single place where all instances are visible, and that gap is exactly what the supporting services in lesson 4 fill.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>The closest thing is Camunda 7 embedded in Spring Boot</b></div><p>Camunda 7 run as a Spring Boot starter also works inside the application process. The difference is that Camunda 7 always has a database and reads BPMN files at startup, whereas Kogito turns them into code at build time and stores nothing without an add-on.</p></aside>
"""),
("What is created at build time", r"""
<p>The key to the Apache KIE architecture is the code generator that runs during the Maven build. It reads the BPMN, DMN and DRL files in <code>src/main/resources</code> and turns them into Java sources in <code>target/generated-sources/kogito</code>. In the example service 58 files were created. The most important is the process class:</p>
""" + code('java', C['PROCESS_CLASS']) + r"""
<p>This excerpt shows that a process is no longer an interpreted XML document. Each node becomes a factory call, and the script task "Dump order" becomes an ordinary Java lambda that casts variables to their types. Likewise the service task gets its own handler class:</p>
""" + code('java', C['HANDLER']) + r"""
<ol>
<li><strong>Errors surface at compile time.</strong> A typo in a script, a wrong method name in a service task or a variable of the wrong type stops the build, because the generated code does not compile. In engines that read BPMN at runtime such errors only appear during execution.</li>
<li><strong>CDI injects services.</strong> The handler class receives <code>CalculationService</code> through <code>@Inject</code>, so a service task calls an ordinary application bean, without registering delegates or workers.</li>
<li><strong>The process is a bean.</strong> <code>OrdersProcess</code> is annotated <code>@Named("demo.orders")</code> and can be injected into your own code to start instances without REST.</li>
<li><strong>Fast startup.</strong> Because all model analysis happened at build time, starting the service does not parse XML. This is also a precondition for compiling to a GraalVM native image.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Do not edit generated code</b></div><p>The files in <code>target/generated-sources</code> are recreated on every build. They are worth reading when something behaves differently from what you expect, but changes go into the BPMN model, the configuration or your own classes that the generated code calls.</p></aside>
"""),
("Add-ons", r"""
<p>Everything beyond executing processes in memory is added as add-ons. An add-on is a Maven dependency that changes the generated code at build time or registers extra beans, and it is configured in <code>application.properties</code>. The list of Quarkus add-ons in <code>kogito-bom</code> 10.2.0 is long; the main groups look like this:</p>
<table>
<thead><tr><th>Group</th><th>Example artifacts</th><th>What it provides</th><th>Module</th></tr></thead>
<tbody>
<tr><td>Persistence</td><td><code>kie-addons-quarkus-persistence-jdbc</code>, <code>-postgresql</code>, <code>-mongodb</code>, <code>-infinispan</code>, <code>-filesystem</code></td><td>Instance state stored outside memory</td><td>13</td></tr>
<tr><td>Events</td><td><code>kie-addons-quarkus-events-process</code>, <code>-messaging</code></td><td>Publishing process events, BPMN messages over Kafka</td><td>10, 14</td></tr>
<tr><td>Timers</td><td><code>kogito-addons-quarkus-jobs-management</code>, <code>-embedded-jobs</code></td><td>Durable timers in Jobs Service or in the service itself</td><td>8, 14</td></tr>
<tr><td>Overview</td><td><code>kogito-addons-quarkus-data-index-postgresql</code> and related</td><td>Data Index built into the service</td><td>14</td></tr>
<tr><td>Management</td><td><code>kie-addons-quarkus-process-management</code>, <code>-process-svg</code>, <code>-source-files</code>, <code>-process-instance-migration</code></td><td>Administration REST, process image, instance migration</td><td>15, 16</td></tr>
<tr><td>Tasks</td><td><code>jbpm-addons-quarkus-usertask-storage-jpa</code>, <code>-task-notification</code>, <code>-mail</code></td><td>Durable user tasks, notifications</td><td>7</td></tr>
<tr><td>Monitoring</td><td><code>kie-addons-quarkus-monitoring-prometheus</code></td><td>Process and decision metrics</td><td>18</td></tr>
</tbody>
</table>
<p>Our service already has one add-on, <code>kie-addons-quarkus-process-management</code>. We wrote not a single line of code, and the service got a REST API for looking into definitions and instances:</p>
""" + code('text', C['MANAGEMENT']) + r"""
<p>The last call shows the subprocess instance stopped at the "Verify order" task: the node is active, the <code>Human Task</code> handler serves it and <code>john</code> is the owner. Management Console uses the same API, and in module 15 we will use it to retrigger and skip nodes.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>An add-on may need configuration before the service even starts</b></div><p>Some add-ons pull in further Quarkus extensions. After adding Data Index the service stopped at startup with <code>'quarkus.oidc.auth-server-url' property must be configured</code>, because the OIDC extension came with it. Setting <code>quarkus.oidc.enabled=false</code> helped; security is covered in module 19. After every new add-on it is worth reviewing the "Installed features" list in the startup log.</p></aside>
"""),
("Supporting services", r"""
<p>Since every service has its own engine and its own state, you need places that collect information from all services. Apache KIE has three supporting services for this, released as container images with the same version as the libraries:</p>
<table>
<thead><tr><th>Service</th><th>Role</th><th>Image 10.2.0</th></tr></thead>
<tbody>
<tr><td>Data Index</td><td>Read model: builds a database of instances, nodes, variables and tasks of all services from events and exposes it through GraphQL</td><td><code>apache/incubator-kie-kogito-data-index-postgresql</code></td></tr>
<tr><td>Jobs Service</td><td>Durable timers: a service registers a job for a given time, and Jobs Service calls it back when the time comes</td><td><code>apache/incubator-kie-kogito-jobs-service-postgresql</code></td></tr>
<tr><td>Management Console</td><td>Browser interface for browsing and repairing instances; reads from Data Index and acts through the services' management REST</td><td><code>apache/incubator-kie-kogito-management-console</code></td></tr>
</tbody>
</table>
<p>In the distributed layout process services publish events and Data Index consumes them. The example we started with has ready channels to Kafka in its configuration:</p>
""" + code('properties', C['TOPICS']) + r"""
<p>Every change in the state of an instance, task or variable becomes an event in CloudEvents format on one of these topics. Data Index builds its view from them, so it always lags slightly behind the engine. The process service remains the only source of truth: Data Index is for searching and browsing, not for making decisions inside a process.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>The same split as in Camunda 8</b></div><p>Data Index plays a role similar to Operate and Tasklist reading from Elasticsearch or from a database filled by the Zeebe exporter: the engine stores its state, and a separate read model serves people and queries. Camunda 7 had no such split, because Cockpit read straight from the engine's database.</p></aside>
"""),
("The compact layout", r"""
<p>Kafka and three separate services is a lot of infrastructure for one or two process services. That is why Apache KIE also has a compact layout (compact architecture): Data Index and Jobs Service run as add-ons inside the process service, and everything uses a single PostgreSQL database, without events between services. We converted the orders service to it by adding to <code>pom.xml</code>:</p>
""" + code('xml', C['COMPACT_POM']) + r"""
<p>and a configuration in which the Jobs Service and Data Index addresses point to the service itself:</p>
""" + code('properties', C['COMPACT_PROPS']) + r"""
<p>On first start Flyway created the schema, and the service immediately answered GraphQL queries about the instances we had just started through REST:</p>
""" + code('text', C['COMPACT_RUN']) + r"""
<p>The database got 31 tables in two groups. The engine stores instance state as a binary blob in the <code>payload</code> column of the <code>process_instances</code> table, which cannot be queried meaningfully with SQL. Data Index keeps the same information spread over columns in tables such as <code>processes</code>, <code>nodes</code> and <code>tasks</code>, and GraphQL reads from those.</p>
<p>Restarting the service showed that persistence works, but not for everything:</p>
""" + code('text', C['COMPACT_RESTART']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>The instance came back, the task in the new API did not</b></div><p>The process instance survived the restart, because the JDBC add-on stores it. User tasks in the new <code>/usertasks</code> API, however, have a separate store, in memory by default, so after the restart the list was empty, although Data Index still showed the task as reserved by <code>john</code>. Durable tasks need a separate add-on, <code>jbpm-addons-quarkus-usertask-storage-jpa</code>; we will come back to this in modules 7 and 13.</p></aside>
<table>
<thead><tr><th></th><th>Distributed layout</th><th>Compact layout</th></tr></thead>
<tbody>
<tr><td>Data Index and Jobs Service</td><td>Separate services with their own databases</td><td>Add-ons inside the process service</td></tr>
<tr><td>Communication</td><td>Events over Kafka or HTTP</td><td>Calls within the same process, one database</td></tr>
<tr><td>View across services</td><td>One Data Index for all</td><td>Each service sees only itself</td></tr>
<tr><td>When to choose it</td><td>Many process services, a shared console, Kafka already in place</td><td>One or a few services, simplicity, a small team</td></tr>
</tbody>
</table>
"""),
],
quiz=[
("What happened to instances after restarting a service without a persistence add-on?", ["They came back from a file on disk", "They disappeared, because everything is in memory by default", "They were moved to Data Index", "The service refused to start"], 1, "Without a persistence add-on jBPM in Apache KIE keeps state in memory."),
("What does a script task become after the build?", ["Text interpreted at runtime", "A Java lambda in the generated process class", "A separate JavaScript file", "A Drools rule"], 1, "The script goes into code as a lambda, so an error in it stops compilation."),
("How do you add persistence, events or management REST to a service?", ["By installing a plugin on a server", "By adding a Maven dependency (an add-on) and configuration", "By editing generated code", "Through Business Central"], 1, "Add-ons are dependencies that change the generated code and register beans."),
("What is Data Index for?", ["Executing processes", "Browsing and searching instances and tasks, through GraphQL", "Storing BPMN files", "Firing timers"], 1, "It is a read model built from events; the service remains the source of truth."),
("What characterises the compact layout?", ["No database", "Data Index and Jobs Service as add-ons in the service, one database, no events between services", "It requires Kafka", "It only works on Spring Boot"], 1, "Everything runs in one service and one PostgreSQL."),
("Where does the engine store instance state with the JDBC add-on?", ["In the tasks table", "As a binary blob in the payload column of process_instances", "In a JSON file", "In Kafka"], 1, "The column-by-column view lives in the Data Index tables, not the engine's table."),
("What did the JDBC add-on alone not restore after the restart?", ["The process instance", "Tasks in the new /usertasks API", "Process definitions", "Configuration"], 1, "Tasks have a separate store, in memory by default."),
],
)
