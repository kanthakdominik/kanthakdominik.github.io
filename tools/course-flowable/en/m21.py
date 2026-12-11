M = dict(
n=21, t="Lessons from practice", short="Lessons from practice", track="Wrapping up",
intro="The course summed up from a project's point of view: the most common mistakes and their effects, patterns that work in systems built on Flowable, a checklist before the first production deployment, and self-check questions covering the whole course with pointers to the modules.",
lessons=[
("Typical mistakes", r"""
<p>Most problems in Flowable projects do not come from engine bugs but from decisions made at the start, when everything ran on a laptop. The table collects mistakes whose effects we saw in the course on working examples.</p>
<table>
<thead><tr><th>Mistake</th><th>What happens</th><th>How to avoid it</th></tr></thead>
<tbody>
<tr><td>Calling an external service without an asynchronous boundary</td><td>A service error rolls back the whole transaction, all the way to the user who clicked "complete task"</td><td>An asynchronous boundary before the call, or an external worker (modules 8 and 13)</td></tr>
<tr><td>Whole documents and lists of objects in variables</td><td>Lists and maps are stored as serialised blobs that cannot be searched, and every class change risks a read error</td><td>Identifiers and simple values in variables, documents in the application's database (module 5)</td></tr>
<tr><td>Removing a delegate "the new version no longer uses"</td><td>Old instances fail on their first call</td><td>The code stays until old instances finish, or migration (module 17)</td></tr>
<tr><td>No business key</td><td>An instance cannot be found by order number without queries on variables</td><td>A business key on every start (module 3)</td></tr>
<tr><td>History at the <code>full</code> level without cleanup</td><td>History tables grow faster than the application's data</td><td>A deliberate level and cleanup from day one (module 16)</td></tr>
<tr><td>A REST server with the image's default settings</td><td>A well-known admin password, open Actuator endpoints, accepting serialised objects</td><td>Change all three before exposing it to the network (module 13)</td></tr>
<tr><td>An XOR gateway without a default flow</td><td>When no condition matches, the engine throws <code>No outgoing sequence flow of the exclusive gateway ... could be selected</code></td><td>A default flow or an explicit path for unexpected values</td></tr>
<tr><td>A BPMN process full of loops and workarounds for cases without a fixed order</td><td>A model nobody understands, and constant changes</td><td>A CMMN case, with BPMN only for the fixed parts (modules 9 and 10)</td></tr>
<tr><td>A DMN table copied from Camunda with FEEL</td><td>Ranges, lists and <code>not()</code> do not work</td><td>Rewrite the cells as JUEL expressions and test the table (module 11)</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>An architecture mistake shows up months later</b></div><p>Almost every mistake in the table is invisible in the first week and expensive a year later, when the database holds thousands of instances. That is why it pays to spend a day reviewing the data model and transaction boundaries before the tenth process is built.</p></aside>
"""),
("Patterns that work", r"""
<p>On the other side are decisions that made the work simpler again and again in the course. None of them is specific to Flowable, but Flowable has a ready mechanism for each.</p>
<ol>
<li><b>Idempotent delegates and workers.</b> A job can run again after an error or after a node loses its lock. A call that does no harm the second time, for example thanks to an idempotency key on a payment, removes a whole class of problems.</li>
<li><b>Small processes joined by calls.</b> The main process describes the stages, and the details live in called processes. Each has its own versions, tests and migration, and changing one does not touch the rest.</li>
<li><b>Process and case together.</b> A CMMN case holds the context and the free steps, and the repeatable parts are BPMN processes started from its plan. This split also carries over to the agents from module 19.</li>
<li><b>Integration through events described in the model.</b> The Event Registry moves correlation from code to the channel and event definitions. Changing a Kafka topic or a key field is a model change, not a code change.</li>
<li><b>A test for every path.</b> A test that reaches the end of the process, with the executor off and jobs run by hand, catches expression errors, missing variables and changed ids before deployment.</li>
<li><b>A migration document next to the model.</b> Every change of active element ids comes with a migration document in the same code review.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">Comparison</span><b>The same in every engine</b></div><p>These patterns work the same way in Camunda 7 and 8. Only the mechanism differs: in Camunda 8 worker idempotency matters even more, because every service task is a worker connecting over the network.</p></aside>
"""),
("Pre-production checklist", r"""
<p>The list collects the settings and decisions from modules 13 to 18. Go through it before the first deployment and after every larger architecture change. Each item is one question that should have a concrete answer, not "the default".</p>
<table>
<thead><tr><th>Area</th><th>What to check</th><th>Module</th></tr></thead>
<tbody>
<tr><td>Database</td><td>Schema created with scripts by the DBA, <code>database-schema-update=false</code>, connection pool sized for the executor threads</td><td>18</td></tr>
<tr><td>Job executor</td><td>Its own thread pool, wait and lock times, split into API and worker nodes</td><td>18</td></tr>
<tr><td>Deployment</td><td>Deployment mode chosen deliberately; process versions change only when the model changes</td><td>14</td></tr>
<tr><td>REST security</td><td>Admin password changed, the <code>access-rest-api</code> privilege only for technical accounts, Actuator restricted, serialised objects off</td><td>13</td></tr>
<tr><td>Identity</td><td>Candidate groups come from the right source; task queries return what users expect</td><td>14</td></tr>
<tr><td>History</td><td>History level chosen for every process, cleanup on, retention agreed with the legal department</td><td>16</td></tr>
<tr><td>Monitoring</td><td>Alerts on dead letter jobs and overdue timers, a procedure for handling a dead letter job</td><td>18</td></tr>
<tr><td>Tests</td><td>Every path of every process in a test, DMN table tests, tests of processes waiting for events</td><td>15</td></tr>
<tr><td>Model changes</td><td>A plan for old instances with every version, migration documents in the repository</td><td>17</td></tr>
<tr><td>Upgrades</td><td>A Flowable upgrade procedure: scripts on a database copy, timing, order of steps</td><td>18</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>A list does not replace a rehearsal</b></div><p>The most valuable test before production is a rehearsal on a copy of the environment: switching off one node while it works, stopping the database for a minute, deploying a new process version while instances are running. Each of these shows something that is on no list.</p></aside>
"""),
("Self-check questions", r"""
<p>The questions cover the whole course. Try to answer in your own words before you look at the short answer. If the answer is not obvious, go back to the module shown.</p>
<table>
<thead><tr><th>Question</th><th>Short answer</th><th>Module</th></tr></thead>
<tbody>
<tr><td>When does the engine write an instance's state to the database?</td><td>At a wait state or asynchronous boundary, at the end of the transaction</td><td>3, 8</td></tr>
<tr><td>What happens when an expression refers to a variable that does not exist?</td><td>An exception, not an empty value</td><td>5</td></tr>
<tr><td>How does an entry criterion differ from an exit criterion in CMMN?</td><td>Entry activates a plan item, exit ends it</td><td>9</td></tr>
<tr><td>How does the First hit policy work in a DMN table?</td><td>It returns the result of the first matching rule in table order</td><td>11</td></tr>
<tr><td>How does the Event Registry find the instance an event belongs to?</td><td>Through correlation parameters defined in the event model</td><td>12</td></tr>
<tr><td>What does an external worker do when it cannot finish its work?</td><td>Reports a BPMN error or a failure that lowers the retry count</td><td>13</td></tr>
<tr><td>Why did changing one file bump the versions of all processes?</td><td>The default mode deploys all resources in one deployment</td><td>14</td></tr>
<tr><td>How do you test a timer without waiting two days?</td><td>Move the timer job to executable, or change the engine clock</td><td>15</td></tr>
<tr><td>How do the <code>audit</code> and <code>full</code> history levels differ?</td><td><code>full</code> also records the details of every variable change</td><td>16</td></tr>
<tr><td>What does the <code>completed</code> status of a migration batch mean?</td><td>The work is done, not that it succeeded; check the failed parts</td><td>17</td></tr>
<tr><td>Why have a node with the job executor switched off?</td><td>It serves users without slowdowns from timers and jobs</td><td>18</td></tr>
<tr><td>What in a Camunda 7 model will not work in Flowable unchanged?</td><td><code>camunda:inputOutput</code>, connectors and FEEL in DMN</td><td>20</td></tr>
</tbody>
</table>
<p>This is the end of the course. The best next step is a small but real process from your own work, built from the model through tests to a deployment on a copy of production, with the checklist from the previous lesson. The Flowable open source documentation, the community forum and the source code on GitHub will answer the remaining questions, and the comparison with other engines is in the other courses on this site.</p>
"""),
],
quiz=[
("Why separate an external service call with an asynchronous boundary?", ["It is faster", "Without it a service error rolls back the whole transaction, all the way to the user", "Otherwise it does not work", "REST requires it"], 1, "The boundary splits the transaction and gives retries."),
("Why should delegates and workers be idempotent?", ["Spring requires it", "A job can run again after an error or a lost lock", "It speeds up the engine", "Otherwise they cannot be tested"], 1, "A second run must do no harm."),
("What should process variables hold?", ["Whole documents", "Identifiers and simple values", "Lists of objects", "Files"], 1, "Lists and maps are stored as blobs that cannot be searched."),
("Which flowable-rest image setting must change before exposing it to the network?", ["The port", "The rest-admin admin password", "The time zone", "The database name"], 1, "Also the Actuator exposure and accepting serialised objects."),
("What is a CMMN case best suited for?", ["A fixed sequence of steps", "Work without a fixed order, with steps added along the way", "Decision tables", "Kafka integration"], 1, "The fixed parts stay BPMN processes."),
("According to this lesson, what is the most valuable test before production?", ["Going through the checklist", "A rehearsal on a copy of the environment with a node failure, a database stop and a deployment during running instances", "The number of unit tests", "A code review"], 1, "Such a rehearsal shows what is on no list."),
("What in a Camunda 7 model will not work in Flowable unchanged?", ["Task assignment", "camunda:inputOutput, connectors and FEEL in DMN", "Asynchronous boundaries", "Listeners"], 1, "Module 20 showed it with a test."),
],
)
