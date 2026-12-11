import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm20_code.py'))
code = C['code']

M = dict(
n=20, t="Flowable and Camunda", short="Flowable and Camunda", track="Wrapping up",
intro="The comparison from the \"In Camunda 7\" frames of the whole course in one place: shared roots and API differences, a concept map from Camunda 7 to Flowable, what happens to a Camunda 7 model deployed in Flowable, a migration plan, differences from Camunda 8, and an engine selection table.",
lessons=[
("Shared roots", r"""
<p>Camunda 7 and Flowable both grew out of Activiti. Camunda split off in 2013, and the team that later founded Flowable in October 2016. That is why so much in the course looked familiar to someone coming from Camunda 7: the same engine services, the same method names, tables prefixed with <code>ACT_</code>, Java delegates and expressions in the model. Over the following years, however, the two projects developed separately and the differences grew.</p>
<table>
<thead><tr><th>Area</th><th>Camunda 7</th><th>Flowable 8</th></tr></thead>
<tbody>
<tr><td>Engine services</td><td><code>RuntimeService</code>, <code>TaskService</code>, <code>RepositoryService</code>, <code>HistoryService</code>, <code>ManagementService</code></td><td>The same names in the <code>org.flowable.engine</code> package</td></tr>
<tr><td>Engines</td><td>BPMN, DMN, CMMN on the sidelines</td><td>Separate BPMN, CMMN, DMN, Event Registry and app engines</td></tr>
<tr><td>XML extensions</td><td><code>camunda:</code></td><td><code>flowable:</code> (and, as lesson 3 shows, largely <code>camunda:</code> too)</td></tr>
<tr><td>Expressions in DMN</td><td>FEEL</td><td>JUEL, the same expressions as in the BPMN model</td></tr>
<tr><td>User interface in the free edition</td><td>Cockpit, Tasklist, Admin in a basic form</td><td>None since version 7</td></tr>
<tr><td>Project status</td><td>Community edition ended with 7.24 in October 2025, Enterprise supported until April 2030</td><td>Actively developed, newest open source version 8.0.0</td></tr>
</tbody>
</table>
<p>That last row is why many teams look at Flowable today. Anyone running a system on the Camunda 7 community edition has to choose: paid Enterprise, moving to Camunda 8, one of the Camunda 7 forks, or another engine. Flowable is a natural candidate because it has the same programming model.</p>
"""),
("Concept map", r"""
<p>The table collects the equivalents from the comparison frames of all modules. The "Module" column shows where the details were demonstrated on a working example.</p>
<table>
<thead><tr><th>Camunda 7</th><th>Flowable 8</th><th>Module</th></tr></thead>
<tbody>
<tr><td><code>camunda:asyncBefore</code>, <code>asyncAfter</code></td><td><code>flowable:async</code>, and <code>camunda:</code> works too</td><td>8</td></tr>
<tr><td>Job executor</td><td>Async executor, separate for processes and cases</td><td>8, 18</td></tr>
<tr><td>External tasks (<code>camunda:type="external"</code>)</td><td>External workers (<code>flowable:type="external-worker"</code>)</td><td>13</td></tr>
<tr><td><code>createMessageCorrelation</code></td><td><code>messageEventReceived</code> after finding the execution, or correlation in the Event Registry</td><td>8, 12</td></tr>
<tr><td>HTTP and SOAP connectors</td><td>The HTTP task (<code>flowable-http</code>)</td><td>4</td></tr>
<tr><td><code>camunda:inputOutput</code></td><td>None; mapping in expressions, delegates or <code>flowable:in/out</code> on calls</td><td>5</td></tr>
<tr><td>CMMN in Camunda 7</td><td>A full CMMN engine with sentries, stages and reactivation</td><td>9, 10</td></tr>
<tr><td>DMN with FEEL</td><td>DMN with JUEL; ranges, lists and <code>not()</code> must be rewritten</td><td>11</td></tr>
<tr><td>Embedded forms and Camunda Forms</td><td>None in open source; your own interface on REST</td><td>13</td></tr>
<tr><td>Cockpit</td><td>None in open source; the management REST API, metrics, Hub in the commercial edition</td><td>18, 19</td></tr>
<tr><td>History cleanup via <code>historyTimeToLive</code></td><td>Batch cleanup by the age of finished instances</td><td>16</td></tr>
<tr><td>Instance migration</td><td>Instance migration, for cases too, with a JSON document and batches</td><td>17</td></tr>
<tr><td><code>camunda-bpm-assert</code></td><td><code>@FlowableTest</code>, <code>@Deployment</code>, job helpers</td><td>15</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Same concepts, different details</b></div><p>Knowing Camunda 7 halves the time to learn Flowable, but it does not replace tests. Most mistakes when moving come from things that look the same and behave slightly differently: the default deployment versioning from module 14, the exception for a missing variable from module 5, the expressions in DMN from module 11.</p></aside>
"""),
("A Camunda 7 model in Flowable", r"""
<p>We checked what happens when a model saved in Camunda Modeler with <code>camunda:</code> extensions reaches Flowable 8. The result was surprising: the Flowable parser knows the Camunda namespace (a constant in <code>BpmnXMLConstants</code>) and reads many of its attributes the same way as its own. A model like this deployed unchanged:</p>
""" + code('xml', C['C7_MODEL']) + r"""
<p>The results of the individual test cases:</p>
""" + code('text', C['C7_RESULTS']) + r"""
<ol>
<li>Attributes that mean the same in both engines work: the class and expression of a service task, asynchronous boundaries, assignment, candidate groups, form key, due date and listeners.</li>
<li><code>camunda:inputOutput</code> is silently skipped. The model deploys, but the local variable is never created and the error only shows at execution. This is the most dangerous case, because it is invisible at deployment.</li>
<li>A Camunda connector has no equivalent, so the service task is left without an implementation and validation rejects the whole model. This is the good case: the error shows at once.</li>
<li>Attributes in any other namespace are ignored. So this is not general tolerance but deliberate compatibility with Camunda.</li>
</ol>
<p>Java code does not move as easily. Delegates implement interfaces from other packages, and the Flowable version does not declare <code>throws Exception</code>, so checked exceptions must be wrapped:</p>
""" + code('java', C['DELEGATE']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>Deployed does not mean working</b></div><p>Compatibility with the Camunda namespace is not described as a supported feature, and nothing guarantees it covers every attribute. When moving models, change the prefixes to <code>flowable:</code> and run every model through a test from module 15 that reaches the end of the process. Passing validation alone proves nothing.</p></aside>
"""),
("Migrating from Camunda 7", r"""
<p>Migrating from Camunda 7 to Flowable means moving four things, each with a different cost. Models and code move fairly easily. Data and the interface are expensive.</p>
<table>
<thead><tr><th>What</th><th>How to move it</th><th>Cost</th></tr></thead>
<tbody>
<tr><td>BPMN models</td><td>Change <code>camunda:</code> to <code>flowable:</code>, rewrite <code>inputOutput</code> and connectors, test every path</td><td>Low</td></tr>
<tr><td>DMN tables</td><td>Rewrite FEEL cells that are not simple comparisons</td><td>Low to medium</td></tr>
<tr><td>Java code</td><td>Change imports and interfaces, queries, Spring Boot configuration, tests</td><td>Medium</td></tr>
<tr><td>Running instances and history</td><td>Table schemas differ despite the shared prefixes; Flowable cannot be pointed at a Camunda database</td><td>High</td></tr>
<tr><td>User interface</td><td>Camunda's Tasklist and forms must be replaced with your own interface or Flowable Work</td><td>High</td></tr>
</tbody>
</table>
<p>Running instances are usually not moved. The most common plan is to run both side by side: new instances start in Flowable, old ones finish in Camunda 7, and after the last old instance Camunda is switched off and its history archived. With processes that last months this period is long, so plan it from the start.</p>
<ol>
<li>Take an inventory of the models: number of processes, extensions used, connectors, scripts, DMN tables with FEEL.</li>
<li>Move the simplest process together with its tests and interface, to measure the real cost on one example.</li>
<li>Run both engines side by side and route new instances to Flowable process by process.</li>
<li>Switch Camunda 7 off only when it has no active instance left, and keep a copy of its history for audits.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">Comparison</span><b>Camunda 7 forks</b></div><p>If the only reason to migrate is the end of the Camunda 7 community edition, a fork such as Operaton or CIB seven is often the cheaper path. They use the same tables and have OpenRewrite recipes to change imports. Flowable makes sense when the team wants more than continuity: CMMN, the Event Registry, or a commercial platform with agents.</p></aside>
"""),
("Flowable and Camunda 8", r"""
<p>Camunda 8 is not the next version of Camunda 7 but a different product. Comparing it with Flowable is comparing two architectures, not two APIs.</p>
<table>
<thead><tr><th>Area</th><th>Flowable 8</th><th>Camunda 8</th></tr></thead>
<tbody>
<tr><td>Instance state</td><td>A relational database, in one transaction with the application's data</td><td>Zeebe's event log on replicated partitions; a separate store for queries</td></tr>
<tr><td>Task code</td><td>Delegates in the same application or external workers</td><td>Only job workers connecting over the network</td></tr>
<tr><td>Embedding in the application</td><td>Yes, the engine is a library</td><td>No, the engine is a separate cluster</td></tr>
<tr><td>CMMN</td><td>A full engine</td><td>None; the ad-hoc sub-process takes its place</td></tr>
<tr><td>DMN</td><td>JUEL</td><td>FEEL</td></tr>
<tr><td>Scaling</td><td>More nodes on the same database; the database is the limit</td><td>More partitions and brokers</td></tr>
<tr><td>Production licence</td><td>Apache 2.0, free</td><td>A production Self-Managed deployment requires a licence</td></tr>
</tbody>
</table>
<p>In module 8 we promised to come back to the unhandled BPMN error. Flowable and Camunda 7 treat it as an exception: if no event catches it, the exception goes back to the caller and the transaction rolls back. A test with an error thrown right after the start:</p>
""" + code('text', C['UNHANDLED']) + r"""
<p>Camunda 8 has no transaction to roll back, because every step is already written to the log. So an unhandled error creates an incident: the instance stops where the error happened, and an operator sees it in Operate and can fix it. The same situation in a model thus has two different outcomes, which you must know when moving models in either direction.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>A choice of architecture, not syntax</b></div><p>Between Flowable and Camunda 7 you move models and code. Between either of them and Camunda 8 you move only models; the code and the way of thinking about transactions have to be designed again.</p></aside>
"""),
("Choosing an engine", r"""
<p>There is no best engine in general. There is an engine that fits the team, the processes and the budget. The table collects situations in which each option from this course has the edge.</p>
<table>
<thead><tr><th>Situation</th><th>Good choice</th><th>Why</th></tr></thead>
<tbody>
<tr><td>A Java application with processes as part of its logic, transactions together with data</td><td>Flowable open source</td><td>Embedded engine, shared transaction, Apache licence</td></tr>
<tr><td>Cases with a lot of freedom: complaints, investigations, customer service</td><td>Flowable</td><td>Full CMMN next to BPMN</td></tr>
<tr><td>Event-driven integration with Kafka and queues</td><td>Flowable</td><td>The Event Registry with correlation in the model</td></tr>
<tr><td>A ready platform for business users and AI agents in regulated processes</td><td>Commercial Flowable or Camunda 8</td><td>Ready interface, tools, support</td></tr>
<tr><td>Very high volume, many teams, a microservice architecture</td><td>Camunda 8</td><td>Scaling with partitions, workers in any language</td></tr>
<tr><td>An existing Camunda 7 system that simply has to keep running</td><td>Camunda 7 Enterprise or a fork</td><td>The fewest changes</td></tr>
</tbody>
</table>
<ol>
<li>Start by asking whether the engine should be a library in the application or a separate service. That one answer usually narrows the choice to two options.</li>
<li>Count the human tasks. The more there are, the higher the cost of an interface in open source, and the stronger the case for a commercial platform.</li>
<li>Build the same small process in two candidates and measure the team's time, not the number of features on the vendor's site.</li>
</ol>
"""),
],
quiz=[
("Which project do Camunda 7 and Flowable come from?", ["jBPM", "Activiti", "Zeebe", "Bonita"], 1, "Camunda split off in 2013, Flowable in 2016."),
("What happened to a model with camunda: attributes deployed in Flowable 8?", ["Rejected entirely", "It deployed; many camunda: attributes work because the parser knows that namespace", "It deployed, but all attributes were skipped", "Flowable rewrote it to flowable:"], 1, "The exceptions were inputOutput (skipped) and the connector (rejected)."),
("Why is skipping camunda:inputOutput more dangerous than rejecting the connector?", ["It is more common", "The model deploys, and the error only shows at execution", "It cannot be rewritten", "It breaks history"], 1, "A rejection at deployment is visible at once."),
("How does Flowable's JavaDelegate differ from Camunda 7's, apart from the package?", ["A different method name", "The execute method does not declare throws Exception", "It takes a DelegateTask", "It must be a Spring bean"], 1, "Checked exceptions must be wrapped."),
("How are running instances usually handled when migrating from Camunda 7 to Flowable?", ["Copy the ACT_ tables", "They finish in Camunda 7 while new ones start in Flowable", "Migrate them with Flowable's migration API", "Delete them"], 1, "The table schemas differ, so running side by side is simplest."),
("What does Camunda 8 do with an unhandled BPMN error?", ["Throws an exception to the client and rolls back", "Creates an incident and stops the instance where the error happened", "Ignores the error", "Ends the instance"], 1, "Flowable and Camunda 7 throw an exception and roll back."),
("Which question narrows the engine choice the fastest?", ["The colour of the interface", "Whether the engine should be a library in the application or a separate service", "How many stars the repository has", "What the latest version is"], 1, "A library means Flowable or Camunda 7; a service means Camunda 8 or a REST server."),
],
)
