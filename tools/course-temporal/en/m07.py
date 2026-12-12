import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm07_code.py'))
code = C['code']

M = dict(
n=7, t="Signals, queries and updates", short="Signals and updates", track="Programming model",
intro="A workflow that only runs activities uses half of what Temporal offers. This module shows how to talk to a running execution: signals bring in events from outside, queries read state, and updates change state and return a result. At the end we build a human task with escalation and a cart started by update-with-start.",
lessons=[
("Three kinds of messages", r"""
<p>A Temporal workflow is not a closed program that gets data at the start and returns a result at the end. While it runs, it can accept messages from outside. There are three kinds, and each is declared as a method of the workflow interface with its own annotation:</p>
""" + code('java', C['IFACE']) + r"""
<table>
<thead><tr><th></th><th>Signal</th><th>Query</th><th>Update</th></tr></thead>
<tbody>
<tr><td>Annotation</td><td><code>@SignalMethod</code></td><td><code>@QueryMethod</code></td><td><code>@UpdateMethod</code></td></tr>
<tr><td>Changes workflow state</td><td>Yes</td><td>No, read only</td><td>Yes</td></tr>
<tr><td>Returns a result</td><td>No, the method is <code>void</code></td><td>Yes</td><td>Yes</td></tr>
<tr><td>Client waits for the worker</td><td>No, only for the history write</td><td>Yes</td><td>Yes</td></tr>
<tr><td>Trace in the history</td><td><code>WorkflowExecutionSignaled</code></td><td>None</td><td><code>UpdateAccepted</code> and <code>UpdateCompleted</code></td></tr>
<tr><td>Validation before acceptance</td><td>No</td><td>Not applicable</td><td>Yes, <code>@UpdateValidatorMethod</code></td></tr>
<tr><td>Can call activities or wait</td><td>Yes</td><td>No</td><td>Yes</td></tr>
</tbody>
</table>
"""),
("Signals", r"""
<p>A signal is an event from outside that the workflow must take into account: a manager's decision, a payment, an order cancellation. A signal method usually just stores data in a workflow field, and the main method waits for that field to change with <code>Workflow.await</code>:</p>
""" + code('java', C['IMPL']) + r"""
<p><code>Workflow.await(Duration, condition)</code> is one of the most important tools in Temporal. It waits until the condition becomes true or the time runs out, and returns which of the two happened. Under the hood it creates a durable timer and checks the condition after every event that wakes the workflow, such as a signal.</p>
""" + code('text', C['SIGNAL_RUN']) + r"""
<p>The client gets its answer as soon as the server records the signal in the history, without waiting for a worker. That means a signal can be sent even when no worker is running. We checked: workflow <code>expense-19</code> received a signal before any worker had run its first task.</p>
""" + code('text', C['BUFFERED']) + r"""
<p>When the worker started 40 seconds later, its first workflow task saw both the start and the signal at once. The signal handler set the decision before the main method reached <code>Workflow.await</code>, so the condition was true from the beginning and there is not even a timer in the history.</p>
<p>Often you do not know whether the workflow you want to signal exists yet. That is what signal-with-start is for: one call that starts the workflow if it is not running and delivers the signal in either case.</p>
""" + code('java', C['SWS']) + code('text', C['SWS_CLI']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>A signal is message correlation without a correlation key</b></div><p>In Camunda a message has to reach a process waiting at the matching event. If it arrives too early, correlation fails in Camunda 7, and in Camunda 8 the message waits only if it has a time to live. In Temporal a signal is addressed by workflow id and goes into the history no matter where the code is. The workflow can handle it right away or only when it reaches the relevant step.</p></aside>
"""),
("Queries", r"""
<p>A query reads the state of a running (or completed) workflow. The query method has access to the workflow's fields and returns any object, here the <code>Status</code> record:</p>
""" + code('text', C['QUERY_RUN']) + r"""
<p>A query works differently from a signal. The server does not record it in the history; it passes it to a worker, which runs the query method on the current workflow state (replaying it from the history first if needed) and sends back the result. Three consequences follow:</p>
<ol>
<li>A query needs a running worker. For <code>expense-19</code>, with no worker running, the CLI waited 30 seconds and returned <code>query timed out before a worker could process it</code>.</li>
<li>A query also works on a completed workflow, as long as retention lasts: the worker replays the history and runs the method on the final state. That is how the second result for <code>expense-17</code>, with state <code>PAID</code>, came about.</li>
<li>A query method must not change state, call activities or wait. It runs outside the normal flow of the workflow, and nothing it did would reach the history.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Queries for detail views, search for lists</b></div><p>A query is a good fit for showing the details of one execution, for example on a request page. For lists and filters such as "all requests waiting longer than a day", use search attributes (module 16), because a query would have to be sent to every workflow separately.</p></aside>
"""),
("Updates", r"""
<p>An update combines features of a signal and a query: it changes workflow state and returns a result. It has two advantages over a signal. The client immediately knows whether the change succeeded and what the new state is, and the workflow can reject the change in a validator before anything reaches the history.</p>
""" + code('java', C['UPDATE']) + code('text', C['UPDATE_RUN']) + r"""
<p>For the amount <code>-5</code> the validator threw an exception, so the update was rejected and the client got an error carrying the exception message. The update to 450 went through and returned the new amount. The most interesting part is what the history does not show:</p>
""" + code('text', C['UPDATE_HIST']) + r"""
<p>The rejected update left no trace. The validator runs in a workflow task that the server does not persist if the update is rejected, so the history does not swell with failed attempts. An accepted update has two events: <code>UpdateAccepted</code> after validation and <code>UpdateCompleted</code> with the result. In between, the handler may run activities and wait, while the client waits for the result.</p>
<table>
<thead><tr><th>Stage (<code>WorkflowUpdateStage</code>)</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td><code>ADMITTED</code></td><td>The server accepted the request; the workflow has not seen it yet</td></tr>
<tr><td><code>ACCEPTED</code></td><td>The validator passed and the handler is running; <code>startUpdate</code> and the CLI's <code>update start</code> return here</td></tr>
<tr><td><code>COMPLETED</code></td><td>The handler finished with a result or an error; <code>executeUpdate</code> and <code>update execute</code> return here</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>The validator must be deterministic and read only</b></div><p>A validator may not change state or call activities. It may only check the arguments and the current workflow state, and reject the update by throwing an exception. An update sent to a completed workflow always gets the error <code>workflow execution already completed</code>.</p></aside>
"""),
("Update-with-start", r"""
<p>A typical case is a shopping cart: adding the first product should create the cart workflow, and later additions should go to the existing one. Every addition should also return the number of products right away. A plain update cannot do this, because it needs an existing workflow. Signal-with-start returns no result. The answer is update-with-start.</p>
""" + code('java', C['CART']) + code('java', C['CART_CLIENT']) + code('text', C['CART_RUN']) + r"""
<ol>
<li>The first call found no workflow <code>cart-anna</code>, so it started one, and the update <code>addItem("book")</code> ran in the very first workflow task, together with the start.</li>
<li>The second call found the workflow running. The <code>USE_EXISTING</code> policy made the update go to the existing execution instead of failing.</li>
<li>Both calls returned a result, and the execution list shows a single execution that handled both products.</li>
</ol>
<p>The id conflict policy is mandatory here: without <code>USE_EXISTING</code> the second call would fail, because a workflow with that id is already running.</p>
<p>In the <code>run</code> method, note <code>Workflow.await(Workflow::isEveryHandlerFinished)</code>. If the workflow completes while an update or signal handler is still running, for example waiting for an activity, the client of that update gets an error. This line waits for all handlers to finish before the main method returns.</p>
"""),
("A task for a human", r"""
<p>Temporal has no built-in user tasks and no task list like Camunda's Tasklist. A human task is built from the pieces we already know: the workflow waits for a signal or update carrying the decision, a query shows the state, and a timer watches the deadline. Our <code>ExpenseWorkflow</code> is a complete example with escalation. Request <code>expense-20</code> had a 5 second deadline:</p>
""" + code('text', C['ESCALATE']) + r"""
<ol>
<li><code>Workflow.await</code> with a 5 second limit created a timer. Nobody decided, so the timer fired and <code>await</code> returned <code>false</code>.</li>
<li>The workflow switched to <code>ESCALATED</code>, wrote this to its log and called the reminder activity for the manager. A query showed the new state right away.</li>
<li>The second <code>Workflow.await</code> waited without a limit. A <code>reject</code> signal from the CFO ended the request.</li>
</ol>
<table>
<thead><tr><th>Part of the task</th><th>In Temporal</th></tr></thead>
<tbody>
<tr><td>Creating the task</td><td>An activity that stores the task in your application or sends a notification</td></tr>
<tr><td>Task list</td><td>Your application, or search by attributes (module 16)</td></tr>
<tr><td>Task details</td><td>A query</td></tr>
<tr><td>Decision</td><td>A signal, or an update with a validator if the user must see a validation error immediately</td></tr>
<tr><td>Deadline and escalation</td><td><code>Workflow.await</code> with a timeout, or a separate timer</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>A user task with a boundary timer</b></div><p>In BPMN the same process is a user task with a non-interrupting timer boundary event that triggers a reminder. The engine provides a ready task list, assignments and forms. In Temporal you write all of that yourself, but the escalation logic is ordinary code that is easy to test and extend, for example to several reminder levels in a loop.</p></aside>
"""),
],
quiz=[
("Which kind of message leaves no trace in the history?", ["Signal", "Query", "Accepted update", "None"], 1, "A query only reads state and is not recorded."),
("What does a client sending a signal wait for?", ["The handler's result", "Only for the signal to be recorded in the history", "The workflow to complete", "A worker"], 1, "That is why a signal can be sent even with no worker running."),
("What happened to a signal sent to a workflow while no worker was running?", ["It was lost", "It was recorded in the history and handled once a worker started", "The server returned an error", "The workflow ended"], 1, "The condition was true at once, so not even a timer was created."),
("What does Workflow.await(Duration, condition) return?", ["Nothing", "true if the condition was met, false if the time ran out", "The number of condition checks", "An exception on timeout"], 1, "Under the hood it creates a durable timer."),
("What happened to a query when no worker was running?", ["The server answered itself", "After 30 seconds it failed with query timed out", "It returned null", "It was recorded in the history"], 1, "Queries are executed by a worker."),
("What remains in the history after an update rejected by the validator?", ["UpdateRejected", "Nothing", "UpdateAccepted and UpdateFailed", "WorkflowTaskFailed"], 1, "The workflow task with a rejected update is not persisted."),
("Why does update-with-start need the USE_EXISTING policy?", ["To create a new execution on every call", "So later calls go to the running workflow instead of failing", "To disable the validator", "So the workflow never ends"], 1, "Without it, adding the second product would fail."),
("How is a deadline for a human task built in Temporal?", ["With a special task type", "With Workflow.await with a timeout, or a timer", "With a query", "With a local activity"], 1, "When the time runs out the workflow can escalate."),
],
)
