import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm21_code.py'))
code = C['code']

M = dict(
n=21, t="Lessons from practice", short="Lessons from practice", track="Production and wrap-up",
intro="Every module of this course was built on a running engine, and almost every one brought a behaviour that was not in the documentation or that worked differently from what its name suggests. This module collects them in one place, grouped by stage of work: modelling, data and execution, time and communication, changes and production. Finally we assemble them into a starter configuration for a service and a checklist, and the last lesson sums up the whole course.",
lessons=[
("Modelling traps", r"""
<p>These problems show up at build time or on the first run of a model. Most of them give a readable error, but a few pass silently:</p>
<table>
<thead><tr><th>What we did</th><th>What happened</th><th>Module</th></tr></thead>
<tbody>
<tr><td>XOR gateway without a default flow, no condition matches</td><td>400 "XOR split could not find at least one valid outgoing connection", the instance stays on the list</td><td>6</td></tr>
<tr><td>Complex gateway</td><td>The build fails with "Split has no type"</td><td>6</td></tr>
<tr><td>Task description with <code>#{employee}</code> inside the text</td><td>The generator turns the whole thing into a variable reference, the text is lost</td><td>7</td></tr>
<tr><td><code>skip</code> on a task without <code>Skippable</code></td><td>It works, the process continues with empty results</td><td>7</td></tr>
<tr><td><code>timeDuration</code> set to "3 seconds"</td><td>500 "Error parsing time string"; an empty variable fires the timer at once</td><td>8</td></tr>
<tr><td>Message event target variable marked internal</td><td>Compilation error in the generated code</td><td>10</td></tr>
<tr><td>Three tasks with the same name</td><td>Generated REST paths collide, the build fails</td><td>20</td></tr>
<tr><td>A variable used in a mapping without a declaration</td><td>The build fails with <code>ClassNotFoundException: Double</code></td><td>20</td></tr>
<tr><td><code>camunda:</code> attributes in the model</td><td><code>camunda:class</code> breaks the build, <code>camunda:assignee</code> is silently ignored</td><td>20</td></tr>
</tbody>
</table>
<p>The common conclusion: the code generator checks the structure of the model, but not the content of expressions or the meaning of assignments. A JUEL condition passed compilation in module 20, and an empty task assignment did not even produce a warning. That is why every model needs a test that goes through every branch, as in module 17.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>The model builds, so nothing is known yet</b></div><p>Compiling BPMN to Java catches typos in scripts and missing variables, which is a big advantage over engines that interpret the model. It does not catch expressions in foreign languages, assignments, or variables that somebody else used to fill in. The first run of every branch has to happen in a test, not at a customer's.</p></aside>
"""),
("Data and execution traps", r"""
<p>This group is about what happens to instances and their variables at run time. Some of these behaviours are intentional, but they are easy to miss:</p>
<table>
<thead><tr><th>Situation</th><th>Behaviour</th><th>Module</th></tr></thead>
<tbody>
<tr><td>Exception in a script at start, default configuration</td><td>@Retry on the generated endpoint: one request, four instances in error</td><td>4</td></tr>
<tr><td>PATCH of an output variable</td><td>Ignored; PUT replaces the whole model and nulls the omitted fields</td><td>4</td></tr>
<tr><td>Changing a variable after a task is activated</td><td>The task keeps the parameters and assignment from the moment of activation</td><td>4</td></tr>
<tr><td><code>businessKey</code> at start</td><td>Stored, but GET by key does not work; a duplicate key gives 500</td><td>4, 13</td></tr>
<tr><td>Two replicas change the same instance</td><td>Without optimistic locking changes are silently lost</td><td>13</td></tr>
<tr><td>A completed instance</td><td>Disappears from the state table and the endpoints, history only in Data Index</td><td>13, 14</td></tr>
<tr><td><code>ProcessInstanceUpdateVariables</code> mutation with one variable</td><td>Replaces all variables, while Data Index keeps showing the old values</td><td>14</td></tr>
<tr><td>A Drools rule changes the field it tests</td><td>A loop: 26 seconds and an integer overflow</td><td>12</td></tr>
<tr><td>Missing DMN input or wrong type</td><td>A missing input gives 500, a wrong type silently gives null</td><td>11</td></tr>
</tbody>
</table>
<div class="call warn"><div class="call-h"><span class="tag">Note</span><b>Silent behaviours are more dangerous than errors</b></div><p>A 500 with <code>failedNodeId</code> is visible at once in the log and in the metrics. A lost update, a null from DMN or a mismatch between an instance and Data Index give no signal at all. For those you need tests with assertions on variables and comparisons between instance state and history.</p></div>
"""),
("Time, communication and operations traps", r"""
<p>The most expensive problems show up only after a restart, during an outage or on a version change. In the course we triggered them on purpose:</p>
<table>
<thead><tr><th>Situation</th><th>Behaviour</th><th>Module</th></tr></thead>
<tbody>
<tr><td>Restart with only <code>persistence-jdbc</code></td><td>Instances come back, timers are lost and the instance waits forever; tasks disappear from the new API</td><td>7, 8</td></tr>
<tr><td>Business calendar with a cyclic start timer</td><td>A loop: 37 thousand instances in 8 seconds</td><td>8</td></tr>
<tr><td>Task error after a timer with embedded jobs</td><td>One retry, then an instance in error whose retrigger gives an NPE</td><td>9</td></tr>
<tr><td>Plain JSON instead of a CloudEvent in Kafka</td><td>The channel stops and later messages wait; a dead letter queue helps</td><td>10</td></tr>
<tr><td>A message without correlation</td><td>Reaches all waiting instances</td><td>10</td></tr>
<tr><td>Raising <code>drools:version</code></td><td>Old instances vanish from the API, although they are in the database</td><td>16</td></tr>
<tr><td>Migration within the same id</td><td>A success response without any change</td><td>16</td></tr>
<tr><td>Metrics addon in a service with Quarkus REST</td><td>A clash with classic RESTEasy, the build fails</td><td>18</td></tr>
<tr><td>A service behind OIDC without <code>kogito.security.auth.enabled</code></td><td>A logged-in user acts in tasks as anybody</td><td>19</td></tr>
</tbody>
</table>
<p>These problems have one thing in common: each depends on a combination of addons. Persistence without the jobs addon, jobs without Data Index, OIDC without the Kogito property. Apache KIE is made of building blocks and does not warn you when the second half of a pair is missing. So it is worth checking the configuration with failure scenarios: a restart during a timer, a stopped database, two replicas, a message in the wrong format.</p>
"""),
("Starter configuration and checklist", r"""
<p>From the settings that turned out to be necessary in this course you can assemble a starting point for a new service with processes. Every line has a specific experiment behind it:</p>
""" + code('properties', C['PROPS']) + r"""
<p>Add to that the set of addons that together form a consistent whole: JDBC persistence, JPA task storage (module 7), embedded jobs with JPA (module 8), Data Index in the compact architecture or as a separate service (module 14), process management and the REST exception handler (module 4). The checklist before the first deployment:</p>
<ol>
<li><strong>Every branch of every process has a test.</strong> Compilation does not check expressions or assignments.</li>
<li><strong>Task and node names are stable.</strong> Changing a node id breaks waiting instances, and the task name is part of the REST API.</li>
<li><strong>Persistence covers state, tasks and timers.</strong> Checked by restarting the service during a timer and with an open task.</li>
<li><strong>Optimistic locking is on if more than one replica runs.</strong></li>
<li><strong>Identity comes from the token.</strong> Checked with the token of a user without the role.</li>
<li><strong>Administrative operations have a separate role</strong>, and every permission with methods has a partner for the other methods.</li>
<li><strong>Error metrics have an alert</strong>, and exceptions carry no variable data in their message.</li>
<li><strong>A model change plan is ready before the first change.</strong> You know what happens to waiting instances and whether a migration plan is needed.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>More decisions on your side</b></div><p>In Camunda 8 the platform takes care of most of these points: versions run side by side, Operate shows incidents, Identity guards access. In Apache KIE you get an engine inside your service and you are responsible for each of these points yourself. That is the price of lightness, the Apache 2.0 licence and processes compiled together with your code.</p></aside>
"""),
("Course summary", r"""
<p>The course started with the question of what jBPM is today, and with the answer that it is no longer a server with Business Central but an engine compiled into Quarkus and Spring Boot services in the Apache KIE project. Along the way we went through the whole life of a process:</p>
<table>
<thead><tr><th>Track</th><th>Modules</th><th>The most important things we learned</th></tr></thead>
<tbody>
<tr><td>Basics</td><td>1–4</td><td>A process becomes a Java class and a REST API, variables are a typed model</td></tr>
<tr><td>Modelling and execution</td><td>5–10</td><td>Beans as tasks, the new task API, timers, errors, compensation, CloudEvents in Kafka</td></tr>
<tr><td>Rules and decisions</td><td>11–12</td><td>DMN and Drools in the same service as the process</td></tr>
<tr><td>Data and operations</td><td>13–15</td><td>State in PostgreSQL, history in Data Index, operations in the console</td></tr>
<tr><td>Change and testing</td><td>16–17</td><td>One definition per id, migration with a plan, JUnit tests</td></tr>
<tr><td>Production and wrap-up</td><td>18–21</td><td>Image, metrics, logs, OIDC with identity in tasks, comparison and migrations</td></tr>
</tbody>
</table>
<p>All results in the lessons come from runs on Apache KIE 10.2.0 with Quarkus 3.27.2. The project moves fast: version 10.3.0 is meant to remove the last dependencies incompatible with the Apache licensing policy, which matters for the project leaving the incubator. With later versions it is worth coming back to the trap tables and checking which of them have been fixed.</p>
<p>The best source for further learning is the examples in the <code>incubator-kie-kogito-examples</code> repository on the branch matching your version. Each example is a working project with tests, and their code tells you more about the engine's behaviour than the documentation.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Check it on the engine</b></div><p>This course was built on the principle that every claim about the engine has to be checked by running it. Almost every module showed that this was necessary. Take this principle to your own project: before you trust a description of how Apache KIE behaves, build a small process that checks it.</p></aside>
"""),
],
quiz=[
("What does compiling BPMN to Java not check?", ["Typos in Java scripts", "Expressions in foreign languages and the meaning of assignments", "Missing variables in scripts", "Gateway structure"], 1, "A JUEL condition and camunda:assignee passed compilation."),
("What did @Retry on the generated endpoint do on an exception in a script?", ["Nothing", "Created four instances in error from one request", "Fixed the error", "Returned 400"], 1, "kogito.faultToleranceEnabled=false removes it."),
("What happens to timers after a restart with only persistence-jdbc?", ["They come back", "They are lost and the instance waits forever", "They fire at once", "They move to Data Index"], 1, "You need the embedded jobs addon with JPA."),
("What does the ProcessInstanceUpdateVariables mutation with one variable do?", ["Changes one variable", "Replaces all variables", "Nothing", "Creates a new instance"], 1, "Data Index keeps showing the old values."),
("What do the operations traps in module 21 have in common?", ["Quarkus bugs", "They depend on combinations of addons, and the engine does not warn about a missing partner", "They only concern Kafka", "They only happen in dev mode"], 1, "Persistence without jobs, OIDC without the Kogito property."),
("Why should task names be stable?", ["For aesthetic reasons", "The task name is part of the generated REST API, and the node id holds waiting instances", "Data Index requires it", "They should not"], 1, "Changing a node id gave 400 Unknown node id."),
("What is the best source of knowledge about the behaviour of a specific Apache KIE version?", ["Old articles about jBPM 7", "The incubator-kie-kogito-examples examples on that version's branch and your own experiments", "Camunda documentation", "The Flowable forum"], 1, "Working code tells you more than a description."),
],
)
