import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm21_code.py'))
code = C['code']

M = dict(
n=21, t="Temporal and BPMN", short="Temporal and BPMN", track="Wrapping up",
intro="If you know Camunda or Flowable, the \"In BPMN\" frames throughout the course compared individual mechanisms. This module gathers those comparisons into one concept map and then tests it in practice: we wrote a typical order process, with a gateway, a user task with a boundary timer, parallel execution and compensation, as a Temporal workflow and ran it in three variants. Finally we connected the two worlds: a BPMN process running on Flowable 8.0.0 hands one step to a Temporal workflow through an external worker task.",
lessons=[
("Concept map", r"""
<p>A BPMN engine executes a model: the diagram is the program, and application code plugs into selected elements. Temporal executes code: the program is the workflow, and the engine makes sure it survives failures. Despite this difference almost every BPMN element has a counterpart, often in the form of an ordinary language construct:</p>
<table>
<thead><tr><th>BPMN (Camunda, Flowable)</th><th>Temporal</th><th>Module</th></tr></thead>
<tbody>
<tr><td>Process definition, deployment version</td><td>Workflow type, a class in the worker's code; versions via <code>getVersion</code> or Worker Versioning</td><td>4, 11</td></tr>
<tr><td>Process instance, business key</td><td>Workflow execution, workflow ID</td><td>4</td></tr>
<tr><td>Process variables</td><td>Fields of the workflow object; exposed through queries and search attributes</td><td>7, 16</td></tr>
<tr><td>Service task, job worker, external task</td><td>Activity</td><td>6</td></tr>
<tr><td>Exclusive gateway</td><td><code>if</code>, <code>switch</code></td><td>4</td></tr>
<tr><td>Parallel gateway</td><td><code>Async.function</code> and <code>Promise.allOf</code></td><td>6</td></tr>
<tr><td>Event-based gateway</td><td><code>Workflow.await</code> with a condition and timeout, <code>Promise.anyOf</code></td><td>7, 8</td></tr>
<tr><td>Timer event, boundary timer</td><td><code>Workflow.sleep</code>, <code>Workflow.await(Duration, ...)</code></td><td>8</td></tr>
<tr><td>Message event</td><td>Signal or update</td><td>7</td></tr>
<tr><td>User task</td><td>Waiting for an update with a validator; task list through search attributes</td><td>7, 21</td></tr>
<tr><td>Sub-process, call activity</td><td>A method in code or a child workflow</td><td>9</td></tr>
<tr><td>Error boundary event</td><td><code>try</code>/<code>catch</code> on <code>ActivityFailure</code> or <code>ApplicationFailure</code></td><td>10</td></tr>
<tr><td>Compensation</td><td><code>Saga</code></td><td>10</td></tr>
<tr><td>Incident, job retries</td><td>Activity retry policy; a failing workflow task retried until the code is fixed</td><td>6, 10</td></tr>
<tr><td>Instance modification, migration</td><td>Reset to a chosen event; no migration of running instances</td><td>10, 11</td></tr>
<tr><td>Cockpit, Operate</td><td>Web UI and CLI</td><td>3</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>A concept map is not a translator</b></div><p>The table helps carry intuitions over, but a workflow should not imitate a diagram element by element. Code makes it easy to express things that are hard in BPMN: loops with conditions, computations over collections, a dynamic number of parallel branches. On the other hand, things that are obvious in BPMN, such as a business-visible flow or a task list, have to be built yourself in Temporal.</p></aside>
"""),
("The order process in code", r"""
<p>As an example we took a process found in many companies and easy to draw in BPMN: reserve stock, a gateway checking the amount, manager approval with a boundary timer and escalation, shipping and invoicing in parallel, and compensating the reservation on rejection. We shortened the timers to 30 seconds so that all paths could be walked in one experiment:</p>
""" + code('java', C['ORDER']) + r"""
<p>Each fragment of code corresponds to one diagram element, and the comments are the names of those elements. We ran three orders: a small one that skips approval, a large one approved by the manager, and a large one nobody answered:</p>
""" + code('text', C['RUNS']) + code('text', C['HIST_C']) + r"""
<ol>
<li><strong>A gateway is an ordinary condition.</strong> The order for 300 went straight from reservation to shipping, and the history has no trace of the gateway, because the decision is made in code on replay.</li>
<li><strong>A boundary timer is a wait with a timeout.</strong> After 30 seconds without a decision, <code>TimerFired</code> triggered the escalation, and after another 30 the workflow rejected the order.</li>
<li><strong>Compensation works as in BPMN.</strong> The rejection called <code>Release</code> for the reservation recorded earlier in the saga. With more compensable steps they would run in reverse order.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>The same process as a model</b></div><p>In Camunda or Flowable this process is about twelve elements on a diagram and a few classes with task code. An analyst can read the diagram without knowing Java, and Operate or Flowable Hub shows where each instance stands. In Temporal the whole process is 30 lines that can be unit-tested with the time skipping from module 12, but the analyst has to read code or the event history.</p></aside>
"""),
("User tasks", r"""
<p>Temporal has no task list and no forms. A user task is built from three pieces we know from earlier modules: a wait in the workflow, an update through which a person delivers the decision, and a search attribute by which the application finds open tasks. The update validator takes over the role of assignment rules and permissions:</p>
""" + code('java', C['TASK_API']) + code('text', C['TASK_CLI']) + r"""
<p>The task list is a query for workflows with the attribute <code>OrderStatus='AWAITING_APPROVAL'</code>. An application with a UI for managers runs the same query through the visibility API and shows the result. The decision of Ola, a clerk, was rejected by the validator before anything reached the history, while the decision of Marta, a manager, was recorded:</p>
""" + code('text', C['HIST_B']) + r"""
<p>Accepting the update cancelled the boundary timer, exactly as an interrupting boundary event in BPMN ends the wait. The last variant is a rejection by the manager, which triggers compensation:</p>
""" + code('text', C['REJECT']) + r"""
<table>
<thead><tr><th>Task list feature in BPMN</th><th>How to build it in Temporal</th></tr></thead>
<tbody>
<tr><td>Task list and filters</td><td>Search attributes (status, assignee, due date) and visibility queries</td></tr>
<tr><td>Assignment and candidate groups</td><td>Data in attributes and an update validator that checks the role</td></tr>
<tr><td>Form</td><td>Your own UI; input data through a query, the result through an update</td></tr>
<tr><td>Due date and escalation</td><td><code>Workflow.await</code> with a timeout and further code</td></tr>
<tr><td>History, who approved</td><td>The <code>WorkflowExecutionUpdateAccepted</code> event with its arguments in the history</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>A validator is not authentication</b></div><p>The <code>role</code> field in our example is supplied by the caller, so anyone can type "manager". In a real application the role is established by the layer that authenticates the user, and only a call from a trusted backend reaches Temporal. The validator checks business rules; the server authorization from module 20 checks who may send an update at all.</p></aside>
"""),
("What Temporal does not have", r"""
<p>After what we built, it is tempting to conclude that Temporal replaces a BPMN engine. It does not: the two tools are good at different things. The comparison below is based on what we verified in the three courses on this site:</p>
<table>
<thead><tr><th>Need</th><th>BPMN engine</th><th>Temporal</th></tr></thead>
<tbody>
<tr><td>A process readable by the business</td><td>The diagram is documentation and program at once</td><td>Code and event history; a diagram must be maintained separately</td></tr>
<tr><td>Decision rules</td><td>DMN, tables edited without a code deployment</td><td>Code, or an external rules engine called from an activity</td></tr>
<tr><td>Human tasks</td><td>Tasklist, forms, assignments</td><td>To be built from updates and attributes</td></tr>
<tr><td>Complex logic and loops</td><td>Possible, but the diagram quickly becomes unreadable</td><td>Natural, it is ordinary code</td></tr>
<tr><td>Testing</td><td>Process tests with an in-memory engine</td><td>Unit tests with time skipping and replay of production histories</td></tr>
<tr><td>Changing running instances</td><td>Instance migration to a new version, token modification</td><td>Versioning in code, reset; no migration</td></tr>
<tr><td>Scale and latency</td><td>Engine-dependent; Zeebe scales with partitions</td><td>Scaling through history shards and the number of workers</td></tr>
<tr><td>Languages</td><td>Mostly Java, others through REST or clients</td><td>Seven SDKs with the same model</td></tr>
</tbody>
</table>
<p>Two typical choices follow from this table. A process where business visibility, human tasks and frequently changing rules are key fits a BPMN engine better. A technical, long-running process with many service calls, complex logic and high reliability requirements fits Temporal better. Many companies have both kinds and do not have to pick one tool for everything.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>Code exists in BPMN too</b></div><p>Camunda 7 and Flowable let a service task call any Java code, and Camunda 8 calls job workers in any language. The line therefore does not run between "model" and "code" but between who drives the flow. In BPMN the diagram drives the flow and code executes the steps. In Temporal the code drives the flow and the engine makes it durable.</p></aside>
"""),
("Coexistence and migration", r"""
<p>The simplest way to connect the two worlds is to hand one step of a BPMN process to Temporal. A process in Flowable 8.0.0 has an external worker task with the topic <code>temporal-order</code>, which we know from the Flowable course. A Java bridge fetches such jobs over REST, starts the workflow from the previous lessons for each one, waits for the result and completes the job with the result as a process variable:</p>
""" + code('xml', C['BPMN_XML']) + code('java', C['BRIDGE']) + code('text', C['BRIDGE_OUT']) + r"""
<p>Both processes moved on to the user task in Flowable, and the workflow result, including the approver's name, landed in the process variables. The workflow ID comes from the process instance ID, and the <code>USE_EXISTING</code> policy ensures that fetching the same job again, for example after a bridge restart and lock expiry, does not start a second workflow. We checked this separately by starting the same ID from two clients:</p>
""" + code('text', C['ATTACH']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>A job lock shorter than the workflow</b></div><p>Our bridge waits for the result within a job lock of 10 minutes. A workflow that waits two days for a person will exceed any reasonable lock, and Flowable will hand out the job again. For long workflows an asynchronous pattern is better: the bridge starts the workflow and completes the job at once, the BPMN process waits on a message receive event, and the workflow's last activity correlates that message through the BPMN engine's REST API.</p></aside>
<p>A full migration of a process from BPMN to Temporal usually goes in a few steps:</p>
<ol>
<li><strong>Pick a process, not a platform.</strong> Start with a technical process with few human tasks, whose diagram only developers read anyway.</li>
<li><strong>Move the steps as activities.</strong> The code of delegates and job workers can usually be reused almost unchanged as activity implementations; only the way it is called changes.</li>
<li><strong>Write the flow in code.</strong> Follow the concept map from the first lesson, but without copying every element; simplify what in BPMN was a workaround for the notation's limits.</li>
<li><strong>New instances in Temporal, old ones finish in BPMN.</strong> Running instances cannot be moved, so both systems run side by side until the old instances finish.</li>
<li><strong>Rebuild visibility.</strong> Search attributes, metrics and any custom business view must be ready before you switch off Operate or Cockpit for that process.</li>
</ol>
"""),
],
quiz=[
("What is an exclusive gateway in Temporal?", ["A separate event in the history", "An ordinary condition in the workflow code", "An activity", "A signal"], 1, "The history of the order for 300 had no trace of the gateway."),
("How did we write the boundary timer on the approval task?", ["Workflow.sleep", "Workflow.await with a timeout and a condition", "A schedule", "An activity with heartbeats"], 1, "After 30 s without a decision, TimerFired triggered the escalation."),
("What happened to the timer when the manager approved the order?", ["It fired anyway", "It was cancelled (TimerCanceled)", "It was postponed", "Nothing"], 1, "Just like an interrupting boundary event in BPMN."),
("What did a decision rejected by the validator leave in the history?", ["UpdateRejected", "Nothing", "WorkflowTaskFailed", "A signal"], 1, "The validator runs before anything is written to the history."),
("How did we build the task list?", ["With a built-in Tasklist", "A query for workflows with OrderStatus='AWAITING_APPROVAL'", "A table in Temporal's database", "A task queue"], 1, "The application runs the same query through the visibility API."),
("Why does the bridge use WorkflowIdConflictPolicy USE_EXISTING?", ["To start faster", "So that fetching the same job again does not start a second workflow", "To bypass limits", "To delete the old workflow"], 1, "Two clients with the same ID got the result of one execution."),
("What happens to running instances when migrating a process from BPMN to Temporal?", ["A tool moves them", "They finish in the BPMN engine while new ones start in Temporal", "They are lost", "Temporal imports them"], 1, "Both systems run side by side until the old instances finish."),
],
)
