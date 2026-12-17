import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm20_code.py'))
code = C['code']

M = dict(
n=20, t="jBPM, Camunda and Flowable", short="Comparison", track="Production and wrap-up",
intro="After nineteen modules you know Apache KIE from the inside, so you can compare it fairly with the engines you know from other courses. In this module we map jBPM concepts to Camunda 7, Camunda 8 and Flowable, and then test two migrations on a running engine: a jBPM 7 process taken from the official examples repository and a process drawn in the Camunda Modeler style. Both needed fixes, and some errors showed up only at run time. Finally we sum up when each engine makes sense.",
lessons=[
("Concept map", r"""
<p>All four engines execute BPMN, but they name and solve the same things differently. The table maps the concepts we tested in Apache KIE in this course to their counterparts:</p>
<table>
<thead><tr><th>Concept</th><th>Apache KIE 10.2</th><th>Camunda 7</th><th>Camunda 8</th><th>Flowable 8</th></tr></thead>
<tbody>
<tr><td>Deploying a model</td><td>Compiled together with the service</td><td>Deployment to the engine</td><td>Deployment to the Zeebe cluster</td><td>Deployment to the engine</td></tr>
<tr><td>Process versions</td><td>One definition per id in a service (module 16)</td><td>Many versions side by side</td><td>Many versions side by side</td><td>Many versions side by side</td></tr>
<tr><td>Variables</td><td>Declared, typed data model (module 4)</td><td>Dynamic</td><td>Dynamic JSON document</td><td>Dynamic</td></tr>
<tr><td>Expressions</td><td>Java, MVEL</td><td>JUEL</td><td>FEEL</td><td>JUEL</td></tr>
<tr><td>Service task</td><td>CDI bean or work item handler</td><td>JavaDelegate, external task</td><td>Job worker</td><td>JavaDelegate, external worker</td></tr>
<tr><td>REST API</td><td>Generated from the model for each process</td><td>Fixed, generic</td><td>Fixed, generic</td><td>Fixed, generic</td></tr>
<tr><td>History</td><td>Data Index, separate from state (module 14)</td><td>History tables in the same database</td><td>Separate read data store fed by an exporter</td><td>History tables in the same database</td></tr>
<tr><td>Console</td><td>Management Console (module 15)</td><td>Cockpit</td><td>Operate</td><td>Commercial products</td></tr>
<tr><td>Licence</td><td>Apache 2.0</td><td>Community ended with 7.24, forks Apache 2.0</td><td>Enterprise licence for production</td><td>Apache 2.0, commercial platform</td></tr>
</tbody>
</table>
<p>Two differences from the table affect daily work most. The first is versions: in Camunda and Flowable a new process version goes in next to the old one, and old instances finish on the old definition. In Apache KIE a service has one definition with a given id, so every model change also touches waiting instances. The second is variables: where other engines accept any variable name at run time, Apache KIE requires a declaration, because it generates the model class and the REST schema from it.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>The closest match is Camunda 7 embedded in an application</b></div><p>Camunda 7 embedded in Spring Boot also runs the engine inside the application process and keeps state in a relational database. The difference is that the Camunda engine loads BPMN at run time and interprets it, while Apache KIE translates BPMN into Java code at build time. That is why you get compile errors instead of deployment errors, and a REST API that changes together with the model.</p></aside>
"""),
("Four deployment shapes", r"""
<p>A comparison of architectures is best started with the question of where the engine physically runs and what you have to operate next to it:</p>
<table>
<thead><tr><th>Engine</th><th>Where the engine runs</th><th>What you operate next to it</th></tr></thead>
<tbody>
<tr><td>jBPM 7</td><td>KIE Server, to which kjar packages are deployed as containers</td><td>Business Central for modelling and management, a database</td></tr>
<tr><td>Apache KIE 10</td><td>Inside every service with processes</td><td>A database, optionally Data Index, Jobs Service and the console, or the compact architecture</td></tr>
<tr><td>Camunda 7, Flowable</td><td>Inside the application as a library, or as a separate server</td><td>A database that also holds the history tables</td></tr>
<tr><td>Camunda 8</td><td>In a Zeebe cluster with partitions and replication</td><td>Operate, Tasklist, a read data store, Identity</td></tr>
</tbody>
</table>
<p>Apache KIE is therefore closer to Camunda 7 embedded in an application than to its own predecessor. jBPM 7 was more like a process server with a central console, while today's jBPM spreads processes across services, each with its own database or one shared with others. A common view over all services comes only from Data Index.</p>
<ol>
<li><strong>Scaling.</strong> In Apache KIE you scale the service together with the engine. In Camunda 8 you scale the cluster independently of the workers.</li>
<li><strong>Isolation.</strong> An error or restart of one service with processes does not touch processes in other services. In a process server everything shares one engine.</li>
<li><strong>Changes.</strong> A new process version in Apache KIE is a new service image and its deployment, that is the usual application release cycle.</li>
</ol>
"""),
("From jBPM 7 to Apache KIE", r"""
<p>The BPMN format is shared, because Apache KIE uses the same <code>drools:</code> extensions as jBPM 7. To check how much that helps in practice, we took the <code>evaluation.bpmn2</code> process from the official <code>kiegroup/jbpm-playground</code> repository: an employee self-evaluation followed by parallel evaluations by the project manager and HR. The file went unchanged into the project from module 17. The first build failed:</p>
""" + code('text', C['J7_COLLISION']) + r"""
<p>All three tasks have the same name <code>PerformanceEvaluation</code> in the model. In jBPM 7 nobody minded, because tasks were handled by the generic KIE Server REST API. In Apache KIE the task name becomes part of the generated REST path, so three tasks produced three identical endpoints. After renaming them to <code>SelfEvaluation</code>, <code>PMEvaluation</code> and <code>HREvaluation</code> the project built:</p>
""" + code('text', C['J7_RUN']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Trap</span><b>Variables that KIE Server used to fill in</b></div><p>The first start ended with a 500 "Unable to execute Assignment". The model uses the <code>initiator</code> variable in notification texts, and in jBPM 7 KIE Server filled it in with the name of the user who started the process. In Apache KIE nobody sets it, so you have to pass it at start or set it in a script. Compilation will not catch implicit assumptions like this.</p></div>
<p>The assignments in the model worked unchanged: the self-evaluation went to the employee from <code>#{employee}</code>, and the evaluations to the <code>PM</code> and <code>HR</code> groups. The model also has notifications for tasks nobody picks up. HR waited in the Ready state for over a minute and no trace of a notification appeared in the log, so that part needs checking separately before a migration.</p>
<p>The biggest change is not the model but everything around it. Clients that talked to KIE Server have to move to new URLs:</p>
""" + code('text', C['KIE_SERVER']) + r"""
<table>
<thead><tr><th>jBPM 7</th><th>Apache KIE 10</th></tr></thead>
<tbody>
<tr><td>A kjar package deployed to KIE Server</td><td>A Quarkus or Spring Boot project with BPMN in its resources</td></tr>
<tr><td>Handler registration in the deployment descriptor</td><td>CDI beans or handler configuration in code (module 5)</td></tr>
<tr><td>Business Central: modelling, forms, tasks</td><td>BPMN editor, Management Console, your own task frontend</td></tr>
<tr><td>Queries and reports on jBPM tables</td><td>Data Index GraphQL (module 14)</td></tr>
<tr><td>Running instances in the jBPM 7 database</td><td>No tool to move them: old instances are finished on the old system</td></tr>
</tbody>
</table>
"""),
("From Camunda 7 to Apache KIE", r"""
<p>The second experiment starts from a process as Camunda Modeler saves it: a Java delegate in <code>camunda:class</code>, an assignment in <code>camunda:assignee</code>, a form in <code>camunda:formKey</code> and a condition in JUEL. We leave out the diagram and keep only the logic:</p>
""" + code('xml', C['C7_BPMN']) + r"""
<p>Successive builds stopped at successive errors. We fixed each one and built again:</p>
""" + code('text', C['C7_ERRORS']) + r"""
<ol>
<li><strong>The gateway direction is required.</strong> Camunda Modeler does not write <code>gatewayDirection</code>, and the Apache KIE parser needs it.</li>
<li><strong>An end event takes one incoming flow.</strong> Camunda lets two flows meet at an end event. Here you need a merging gateway.</li>
<li><strong>The Java delegate does not exist.</strong> The <code>camunda:</code> attributes are a foreign extension to the engine. The service task has to be described with an interface and operation as in module 5.</li>
<li><strong>Variables must be declared.</strong> Without a <code>&lt;property&gt;</code> for <code>amount</code> the build ends with a cryptic <code>ClassNotFoundException: Double</code>.</li>
</ol>
<p>The fifth build passed. The JUEL condition did not stop compilation, but every start ended in an error:</p>
""" + code('text', C['C7_JUEL']) + r"""
<p>After the fixes the model looks like this, and the process works for both amounts:</p>
""" + code('xml', C['C7_FIXES']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Trap</span><b>The Camunda assignment vanishes silently</b></div><p>The <code>camunda:assignee</code> attribute produced neither an error nor a warning. The task was created without an assignment, the new task API showed it to nobody, and the old API showed it to everyone, even the user bob:</p></div>
""" + code('text', C['C7_ASSIGNEE']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>Migration means rewriting the integration</b></div><p>The diagram itself can be moved in an hour. The real work is delegates that have to become beans, JUEL expressions rewritten in Java, assignments and forms expressed differently, and clients switched from the Camunda REST API to the REST API generated from the model. For moving from Camunda 7 to 8 Camunda provides the Data Migrator for running instances. Apache KIE has no tool that moves instances from another engine, so old instances are finished on the old system.</p></aside>
"""),
("Which engine when", r"""
<p>None of these engines is the best at everything. Based on what we tested in this course and in the Camunda, Flowable and Temporal courses, a few rules emerge:</p>
<table>
<thead><tr><th>Situation</th><th>Good choice</th><th>Why</th></tr></thead>
<tbody>
<tr><td>Quarkus services, processes close to code, DMN decisions and rules in the same application</td><td>Apache KIE</td><td>Process, DMN and Drools in one service, REST generated from the model, Apache 2.0 licence</td></tr>
<tr><td>An existing system on jBPM 7</td><td>Apache KIE or IBM BAMOE</td><td>The same BPMN format and extensions, although everything around the model has to be rebuilt</td></tr>
<tr><td>Large scale, many teams, ready operational tools</td><td>Camunda 8</td><td>A cluster with Operate and Tasklist out of the box, at the cost of an enterprise licence in production</td></tr>
<tr><td>Spring Boot, many process versions side by side, CMMN</td><td>Flowable</td><td>A classic engine with history tables and full CMMN under Apache 2.0</td></tr>
<tr><td>An existing system on Camunda 7 without a budget for Camunda 8</td><td>Camunda 7 forks</td><td>The same engine and API, migration without rewriting</td></tr>
<tr><td>Long flows written in code, without BPMN</td><td>Temporal</td><td>Model in code, deterministic replay, SDKs in many languages</td></tr>
</tbody>
</table>
<p>Apache KIE also has weaker sides that this course showed directly. The project is in the Apache incubator, the documentation lags behind the code, some addons have traps such as the RESTEasy clash in module 18, and many behaviours have to be checked by experiment. The ecosystem of ready connectors is smaller than Camunda's, and the BPMN editor and console are less polished than Modeler and Operate.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Choose after a pilot, not from a table</b></div><p>Take one real process with a user task, a service call, a timer and error handling. Build it in the two engines left after ruling out the rest, run it with persistence and rehearse a model change while instances are waiting. After a week of that, the differences in this table become concrete rather than theoretical.</p></aside>
"""),
],
quiz=[
("How does process versioning in Apache KIE differ most from Camunda and Flowable?", ["It does not", "A service has one definition per id, so a model change touches waiting instances", "Apache KIE has no versions", "Versions live in Data Index"], 1, "In Camunda and Flowable versions run side by side."),
("Why did the jBPM 7 process with three PerformanceEvaluation tasks fail to build?", ["Missing drools extensions", "The task name is part of the generated REST path, so three identical endpoints were created", "Wrong namespace", "No Business Central"], 1, "After renaming the tasks the project built."),
("Where did the Unable to execute Assignment error at the start of the jBPM 7 process come from?", ["Wrong group", "Nobody set the initiator variable, which KIE Server used to fill in", "No database", "A DMN error"], 1, "You have to pass it at start or set it in a script."),
("What happened to the camunda:class attribute on the service task?", ["It worked", "The build stopped with No interfaces found", "It was silently ignored", "It became a handler"], 1, "The task has to be described with an interface and operation."),
("When did the error in the JUEL condition ${amount > 1000} appear?", ["At build time", "Only when an instance started, as a 500 on the gateway", "Never", "In the editor"], 1, "Compilation did not check the expression."),
("How did the camunda:assignee attribute behave?", ["The task went to anna", "It was silently ignored and the task had no assignment", "Build error", "The task went to admin"], 1, "The old API showed the task to everyone."),
("What about running instances when migrating from jBPM 7 or Camunda 7?", ["They migrate by themselves", "They are finished on the old system", "Data Index moves them", "The migration addon moves them"], 1, "The migration addon only works within Apache KIE."),
],
)
