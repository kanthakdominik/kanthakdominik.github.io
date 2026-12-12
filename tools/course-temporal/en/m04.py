import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm04_code.py'))
code = C['code']

M = dict(
n=4, t="First workflow", short="First workflow", track="Foundations",
intro="We build a complete order workflow in Java: the workflow interface and implementation, two activities, a worker, starting it from code and from the CLI, and finally we read the event history and look at the first typical mistake. Every output in this module comes from a run on server 1.32.3 with Java SDK 1.42.0.",
lessons=[
("Workflow interface and implementation", r"""
<p>A workflow in the Java SDK has two parts: an interface that describes what the workflow looks like from the outside, and a class that implements it. The client knows only the interface; the worker knows the implementation. This way the application that starts orders does not need the process code on its classpath, only its contract.</p>
<p>Input and result are most conveniently described with Java records. A single record parameter is better than several separate arguments, because you can later add a field to it without changing the method signature, and that matters for versioning (module 11).</p>
""" + code('java', C['RECORDS']) + code('java', C['WF_IFACE']) + r"""
<table>
<thead><tr><th>Element</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td><code>@WorkflowInterface</code></td><td>Marks the interface as a workflow contract. The SDK uses it both to build the client-side stub and to register the implementation in the worker.</td></tr>
<tr><td><code>@WorkflowMethod</code></td><td>The method whose call starts an execution. The interface has exactly one such method, and its return ends the workflow.</td></tr>
<tr><td>Workflow type</td><td>The name under which the server knows the workflow. By default it is the simple name of the interface, here <code>CheckoutWorkflow</code>; the annotation's <code>name</code> attribute changes it.</td></tr>
</tbody>
</table>
""" + code('java', C['WF_IMPL']) + r"""
<p>The implementation looks like ordinary sequential code: take the payment, send the receipt, return the result. The <code>payments</code> field, however, is not a real object with payment logic but a stub. Calling <code>payments.charge(...)</code> does nothing locally: it records the command "schedule activity Charge" in the history and waits until the server hands back its result.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>The workflow interface plays the role of the process definition key</b></div><p>The workflow type plays the role of <code>processDefinitionKey</code>, and the <code>@WorkflowMethod</code> is the start event with its input data. The difference is that you deploy no file to the server: the definition is a class registered in a worker, and the server learns that it exists only when someone starts a workflow of that type.</p></aside>
"""),
("Activities", r"""
<p>Everything that touches the outside world, such as an API call, a database write or sending an email, belongs in an activity. Like a workflow, an activity has an interface and an implementation, but the implementation is plain Java with no restrictions: it may use threads, the clock, randomness and any library.</p>
""" + code('java', C['ACT']) + r"""
<p>Every method of the interface is a separate activity type. The SDK derives the name from the method name with the first letter capitalized, so <code>charge</code> becomes the type <code>Charge</code> on the server. The <code>@ActivityMethod(name = ...)</code> annotation changes the name; here the Java method is called <code>sendReceiptEmail</code> and the activity type is <code>SendReceipt</code>. The type name goes into the history, so renaming a method without this annotation also renames the type, which matters for executions already in flight.</p>
<p>Implementations are registered in the worker. A workflow is registered as a class, because the worker creates a new instance for every execution. Activities are registered as a ready object, shared by all concurrent invocations, so it has to be thread-safe.</p>
""" + code('java', C['WORKER']) + r"""
<p>The options passed to <code>newActivityStub</code> go into the history together with the scheduling command. This is what the two <code>ActivityTaskScheduled</code> events from our run look like:</p>
""" + code('text', C['SCHEDULED']) + r"""
<p>Three things are visible here. The arguments are stored in the history as JSON. Our <code>startToCloseTimeout</code> is 10 seconds. A retry policy appeared even though we never set one: by default an activity is retried after 1 s, doubling up to 100 s, with no limit on attempts. Module 6 covers timeouts and retries in depth.</p>
"""),
("Input and result", r"""
<p>Everything that moves between the client, the server, the workflow and the activities is serialized into a payload. The Java SDK's default data converter uses Jackson and writes objects as JSON marked with the encoding <code>json/plain</code>. Java records work with no extra configuration.</p>
<ol>
<li>The client serializes <code>OrderRequest</code> to JSON and sends it in the start request. That JSON is stored in the <code>WorkflowExecutionStarted</code> event.</li>
<li>The worker reads the JSON from the history and deserializes it back into the record before calling <code>checkout</code>.</li>
<li>The arguments and result of every activity travel the same way and stay in the history in the <code>ActivityTaskScheduled</code> and <code>ActivityTaskCompleted</code> events.</li>
<li>The workflow result lands in the <code>WorkflowExecutionCompleted</code> event, from where the client reads it and deserializes it into <code>OrderResult</code>.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>The history stores data in the clear</b></div><p>Anyone with access to the namespace will see the customer name and the amount in the Web UI. Sensitive data is encrypted with a codec on the client and worker side, so the server sees only encrypted bytes (module 16). Also keep size limits in mind: a single payload and the whole history have upper bounds, so large files are passed by reference, not inline.</p></aside>
<p>Because the data is JSON, a workflow written in Java can be started by a client in Go, Python or the CLI, as long as it sends fields with the same names. Lesson 5 shows this.</p>
"""),
("Starting from client code", r"""
<p>The client starts a workflow through a stub created from the interface. Two options are practically mandatory: the task queue, which must match the worker's queue, and the workflow id. Build the id from a business key, such as the order number, because the server makes sure that two executions with the same id never run at the same time in one namespace.</p>
""" + code('java', C['CLIENT_SYNC']) + code('text', C['CLIENT_SYNC_OUT']) + r"""
<p>Calling the method on the stub is synchronous: the client sends the start request and waits for the result. That is handy in tests and short processes, but a workflow may run for days, so applications usually start it asynchronously and come back for the result later.</p>
""" + code('java', C['CLIENT_ASYNC']) + code('text', C['CLIENT_ASYNC_OUT']) + r"""
<table>
<thead><tr><th>Approach</th><th>Returns</th><th>When</th></tr></thead>
<tbody>
<tr><td><code>wf.checkout(req)</code></td><td>The workflow result, once it finishes</td><td>Tests, scripts, processes that take seconds</td></tr>
<tr><td><code>WorkflowClient.start(wf::checkout, req)</code></td><td>A <code>WorkflowExecution</code> with id and runId, immediately</td><td>A normal application, HTTP handlers, starting during application startup</td></tr>
<tr><td><code>newUntypedWorkflowStub(id).getResult(...)</code></td><td>The result of the execution with that id</td><td>Collecting the result somewhere else or in another process</td></tr>
</tbody>
</table>
<p>The pair of id and runId identifies one specific execution. You choose the id; the server generates the runId. If you try to start a workflow whose id is currently running, the Java SDK throws <code>WorkflowExecutionAlreadyStarted</code>. If the previous execution has already finished, the default policy allows the id to be reused and a new execution with a new runId is created. That is what happened on the second run of our program:</p>
""" + code('text', C['REUSE']) + r"""
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>The workflow id is a business key, not a random UUID</b></div><p>If the id is the order number, a retried HTTP request will not start a second process for the same order, and any part of the system can find the workflow knowing only the number. A random UUID throws away both benefits.</p></aside>
"""),
("Starting from the CLI and the history", r"""
<p>A workflow does not have to be started from Java. The CLI takes the workflow type, the task queue and the input as JSON. The worker from the previous lessons picked up the task and completed the order, even though it never saw a Java object on the caller's side:</p>
""" + code('text', C['CLI_START']) + r"""
<p>The most important tool for understanding what a workflow did is its history. For our order it has 17 events:</p>
""" + code('text', C['HISTORY']) + r"""
<p>The history has a repeating rhythm. Every step of progress is a workflow task, the triple <em>Scheduled, Started, Completed</em>, during which the worker runs the code up to the point where it has to wait for something and sends back commands. Every activity is another triple. When an activity completes, the server schedules a new workflow task so the code can move on.</p>
<table>
<thead><tr><th>Events</th><th>What happened</th></tr></thead>
<tbody>
<tr><td>1</td><td>The client started the workflow; the event holds the input, type and queue</td></tr>
<tr><td>2–4</td><td>First workflow task: the code reached <code>charge</code> and returned the command to schedule the activity</td></tr>
<tr><td>5–7</td><td>Activity <code>Charge</code>: scheduled, picked up by the worker, completed with result <code>pay-anna-12900</code></td></tr>
<tr><td>8–10</td><td>Second workflow task: the code got the result and reached <code>SendReceipt</code></td></tr>
<tr><td>11–13</td><td>Activity <code>SendReceipt</code></td></tr>
<tr><td>14–16</td><td>Third workflow task: the <code>checkout</code> method returned its result</td></tr>
<tr><td>17</td><td>Workflow completed; the event holds <code>OrderResult</code> as JSON</td></tr>
</tbody>
</table>
<p>The same history is visible in the Web UI at <code>http://localhost:8233</code>, where clicking an event shows its payload. Module 5 shows how a worker replays the code from the same events after a restart.</p>
"""),
("First mistake: no timeout", r"""
<p>The most common beginner mistake is an activity stub without options. The code compiles and the worker starts fine; the error shows up only when the workflow tries to schedule the activity:</p>
""" + code('java', C['NT_CODE']) + code('text', C['NT_LOG']) + r"""
<p>The behaviour is instructive, because it shows the difference between two kinds of failure in Temporal. The exception did not happen in an activity but in workflow code, during a workflow task. So the server recorded <code>WorkflowTaskFailed</code>, and the workflow stayed <em>Running</em>. The worker retries the task, visible in the log as <code>Attempt=2</code>, and will keep retrying it.</p>
<table>
<thead><tr><th>Where the exception was thrown</th><th>What Temporal does</th></tr></thead>
<tbody>
<tr><td>In an activity</td><td>Retries the activity according to the retry policy; once attempts run out, hands the error to the workflow code</td></tr>
<tr><td>In workflow code (a plain Java exception)</td><td>Marks the workflow task as failed and retries it; the workflow waits until you deploy fixed code</td></tr>
<tr><td>In workflow code (<code>ApplicationFailure</code>)</td><td>Ends the workflow in the <em>Failed</em> state (module 10)</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>The workflow does not fail, it waits</b></div><p>A workflow with a failed task does not show up among failed workflows. Its status is <em>Running</em>, and only the Web UI or the history shows that it is stuck on <code>WorkflowTaskFailed</code>. This is deliberate: a bug in workflow code is treated as a deployment bug that you fix and redeploy, and the workflow simply carries on. It does require monitoring, which is the subject of module 19.</p></aside>
<p>The fix is simple: every activity stub gets at least a <code>startToCloseTimeout</code>. Defaults for all activities can also be set once, through <code>WorkflowImplementationOptions</code> when registering the workflow.</p>
"""),
],
quiz=[
("How many @WorkflowMethod methods does a workflow interface have?", ["Any number", "Exactly one", "None, an annotation on the class is enough", "One per activity"], 1, "Calling it starts an execution and its return ends it."),
("Which activity type does the method charge get without an extra annotation?", ["charge", "Charge", "PaymentActivities.charge", "chargeActivity"], 1, "The SDK capitalizes the first letter of the method name."),
("Why are activities registered as an object but workflows as a class?", ["No reason", "The activity object is shared by invocations, while every workflow execution gets a new instance", "Activity classes are abstract", "Spring requires it"], 1, "That is why an activity implementation must be thread-safe."),
("In what form do arguments and results go into the history by default?", ["Java binary serialization", "JSON with encoding json/plain", "Encrypted", "They do not go into the history"], 1, "That is why a Java workflow can be started from the CLI or another SDK."),
("What happens when you start a workflow with an id whose previous execution has already finished?", ["WorkflowExecutionAlreadyStarted", "By default a new execution with a new runId is created", "The server returns the old result", "The old execution resumes"], 1, "The error applies only to an execution that is still running."),
("How many events did the history of the order with two activities have?", ["5", "17", "3", "34"], 1, "Three workflow tasks and two activities of three events each, plus start and completion."),
("What happens when an activity stub has no timeout at all?", ["The workflow ends as Failed", "The workflow task fails and is retried while the workflow stays Running", "The activity runs without a limit", "The worker does not start"], 1, "An exception in workflow code is treated as a deployment bug."),
],
)
