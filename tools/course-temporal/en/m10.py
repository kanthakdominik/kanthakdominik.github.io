import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm10_code.py'))
code = C['code']

M = dict(
n=10, t="Errors and the saga", short="Errors and saga", track="Programming model",
intro="The last module of the programming model track gathers everything about errors: the kinds of failures and how they reach the client, when a workflow ends as Failed and when it only retries its task, a saga with compensations in reverse order, cleanup after cancellation, and resetting an execution after a code fix. We ran every scenario on a trip booking.",
lessons=[
("Kinds of failures", r"""
<p>Every error that passes through Temporal is a subclass of <code>TemporalFailure</code>. This way an error raised in a Java activity can reach the workflow, and from there a Python client, with its message, type and chain of causes intact.</p>
<table>
<thead><tr><th>Class</th><th>Where it comes from</th></tr></thead>
<tbody>
<tr><td><code>ApplicationFailure</code></td><td>A business error thrown by your code, with a type and an optional non-retryable flag; plain exceptions from activities are converted into it too</td></tr>
<tr><td><code>ActivityFailure</code></td><td>Wraps an activity's final error in the workflow; the cause is in <code>getCause()</code></td></tr>
<tr><td><code>ChildWorkflowFailure</code></td><td>Wraps a child workflow's error</td></tr>
<tr><td><code>TimeoutFailure</code></td><td>An exceeded timeout, with its type (<code>START_TO_CLOSE</code>, <code>HEARTBEAT</code> and others)</td></tr>
<tr><td><code>CanceledFailure</code></td><td>Cancellation: of an activity, a timer, a child workflow or the whole workflow</td></tr>
<tr><td><code>TerminatedFailure</code></td><td>The execution was terminated from outside</td></tr>
</tbody>
</table>
<p>On the client side a failed workflow shows up as a <code>WorkflowFailedException</code>, carrying the cause that ended the workflow:</p>
""" + code('java', C['APP_FAIL']) + code('text', C['APP_FAIL_OUT']) + r"""
<p>The metadata tells you which event closed the execution and why there were no retries: <code>RETRY_STATE_RETRY_POLICY_NOT_SET</code>, because a workflow, unlike an activity, has no retry policy by default. You can set one in <code>WorkflowOptions</code>, but that is rare, because retrying a workflow means running everything from the start.</p>
"""),
("When a workflow fails", r"""
<p>Modules 4 and 5 showed that an exception in workflow code usually does not end the execution but causes the task to be retried. The full rule is:</p>
<table>
<thead><tr><th>What workflow code throws</th><th>Effect</th></tr></thead>
<tbody>
<tr><td><code>ApplicationFailure</code> or another <code>TemporalFailure</code>, such as an uncaught <code>ActivityFailure</code></td><td>The workflow ends as <em>Failed</em></td></tr>
<tr><td>Any other exception (<code>NullPointerException</code>, <code>IllegalStateException</code>, <code>NonDeterministicException</code>)</td><td>The workflow task fails and is retried; the workflow stays <em>Running</em></td></tr>
<tr><td>An exception listed in <code>setFailWorkflowExceptionTypes</code></td><td>The workflow ends as <em>Failed</em></td></tr>
</tbody>
</table>
""" + code('text', C['NPE']) + r"""
<p>The default comes from the assumption that a plain exception in a workflow is a bug in the code, not in the data. Retrying gives you time to deploy a fix, after which the execution moves on without losing state. If you would rather end the workflow straight away for some exception type, for example validation errors from libraries, add it to <code>setFailWorkflowExceptionTypes</code> at registration, as we did with <code>NullPointerException</code> for <code>npe-2</code>.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Signal business failures with <code>ApplicationFailure</code></b></div><p>When a workflow should fail for business reasons, such as an invalid invoice or a customer's refusal, throw an <code>ApplicationFailure</code> with a readable type. The type goes into the history and to the client, and in the Web UI and in search it separates business failures from technical ones.</p></aside>
"""),
("The saga", r"""
<p>A trip booking has three steps in three systems: flight, hotel, car. They cannot be wrapped in a single transaction, so if the third step fails, the first two have to be undone with separate operations. That is a saga: every successful step registers its compensation, and on failure the compensations run in reverse order. The Java SDK has a ready <code>Saga</code> class for this:</p>
""" + code('java', C['SAGA']) + code('text', C['SAGA_RUN']) + r"""
<ol>
<li>The flight and hotel were booked, and after each booking the saga remembered the matching compensation.</li>
<li>The car failed with the non-retryable error <code>NoCarAvailable</code>, so the workflow got an <code>ActivityFailure</code>.</li>
<li><code>saga.compensate()</code> called <code>cancelHotel</code> and then <code>cancelFlight</code>, the reverse of the booking order.</li>
<li>The workflow threw its own <code>TripFailed</code> error with the original cause in the chain, so the client knows the trip was not booked and why.</li>
</ol>
<table>
<thead><tr><th><code>Saga.Options</code> option</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td><code>setParallelCompensation(true)</code></td><td>Compensations start in parallel instead of one after another</td></tr>
<tr><td><code>setContinueWithError(true)</code></td><td>The failure of one compensation does not stop the rest</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>Compensations must be idempotent and retryable too</b></div><p>Compensations are ordinary activities, so they may run more than once and they may fail. Give them a generous retry policy, because a compensation that gives up leaves the system inconsistent. Register a compensation after a successful step; if the step may have partly succeeded, for example the booking went through but the response was lost, register it before the call.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>Compensation without compensation events</b></div><p>In BPMN a saga is modelled with tasks carrying compensation boundary events and a compensation throw event. The engine remembers which tasks completed and runs their handlers. In Temporal the same memory is a plain list inside the <code>Saga</code> object, and the order and conditions of compensation are simply code.</p></aside>
"""),
("Cancellation and cleanup", r"""
<p>A workflow can be stopped from outside in two ways. Cancellation (<code>cancel</code>) is a request: the workflow gets a <code>CanceledFailure</code> wherever it happens to be waiting and can react. Termination (<code>terminate</code>) ends the execution at once, without involving the code.</p>
""" + code('text', C['CANCEL_RUN']) + r"""
<p>The workflow was waiting on a timer before booking the car when the cancel request arrived. The timer was cancelled, <code>Workflow.sleep</code> threw <code>CanceledFailure</code>, and the <code>catch</code> block ran the compensations. The key point is that the compensations ran in <code>Workflow.newDetachedCancellationScope</code>. After a workflow is cancelled, ordinary code is cancelled along with it, so <code>cancelHotel</code> and <code>cancelFlight</code> started without a detached scope would have been cancelled immediately as well.</p>
<table>
<thead><tr><th></th><th><code>cancel</code></th><th><code>terminate</code></th></tr></thead>
<tbody>
<tr><td>Workflow code finds out</td><td>Yes, through <code>CanceledFailure</code></td><td>No</td></tr>
<tr><td>Can clean up</td><td>Yes, in a detached scope</td><td>No</td></tr>
<tr><td>Final state</td><td><em>Canceled</em> (or another, if the workflow decides so)</td><td><em>Terminated</em></td></tr>
<tr><td>When</td><td>A normal withdrawal of the process by a user or system</td><td>Last resort: a stuck workflow, a bad deployment, cleanup</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Cancel by default, terminate only as a last resort</b></div><p>Termination leaves external systems as it found them: with bookings, locks and open tasks. Cancellation gives the workflow a chance to clean them up. Operational tools and scripts should use cancellation by default.</p></aside>
"""),
("Reset after a fix", r"""
<p>Sometimes a workflow fails because of a defect that can be fixed: overly strict validation, bad configuration, a bug in an activity. After deploying the fix there is no need to start the process again with hand-reconstructed data. A reset is enough: the server creates a new run with the history copied up to a chosen point and continues from there with the current code.</p>
""" + code('text', C['RESET_RUN']) + r"""
<ol>
<li>The first run failed because the hotel activity accepted at most 14 nights. The saga cancelled the flight.</li>
<li>After fixing the activity we reset to the first workflow task, giving a reason.</li>
<li>The server created a new run. It copied the history up to event 3, and in place of event 4 it recorded a failed task with the cause <code>RESET_WORKFLOW</code> and a reference to the old run.</li>
<li>The new run did everything from the start with the fixed code and succeeded. The old run stayed in the history as <em>Failed</em>.</li>
</ol>
<table>
<thead><tr><th><code>--type</code></th><th>Where it goes back to</th></tr></thead>
<tbody>
<tr><td><code>FirstWorkflowTask</code></td><td>The first workflow task, almost the beginning, with the same input</td></tr>
<tr><td><code>LastWorkflowTask</code></td><td>The last completed workflow task</td></tr>
<tr><td><code>LastContinuedAsNew</code></td><td>The start of the latest run after continue-as-new</td></tr>
<tr><td><code>--event-id N</code></td><td>A specific workflow task completion event</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>A reset repeats side effects</b></div><p>Activities after the reset point run again. In our example the flight was booked a second time, which was correct, because the saga had cancelled the first booking. In general, before a reset check which activities will repeat and whether they are idempotent. Reset also works for many executions at once: instead of <code>-w</code>, <code>temporal workflow reset</code> accepts a <code>--query</code>.</p></aside>
"""),
("Error handling strategies", r"""
<p>To close the track, here is a summary of the possible reactions to an error, from closest to the source to furthest away. Good error handling usually combines several of them.</p>
<table>
<thead><tr><th>Strategy</th><th>Where</th><th>When</th></tr></thead>
<tbody>
<tr><td>Activity retry</td><td>The activity retry policy (module 6)</td><td>Transient errors: network, overload, brief unavailability</td></tr>
<tr><td>Non-retryable error and another path</td><td><code>catch (ActivityFailure)</code> in the workflow</td><td>A business refusal with an alternative: another card, another provider</td></tr>
<tr><td>Compensation</td><td>A saga in the workflow</td><td>An operation partly done across several systems</td></tr>
<tr><td>Waiting for a human</td><td>A signal or update with a decision (module 7)</td><td>The error needs judgement: retry, skip, cancel</td></tr>
<tr><td>Failing</td><td><code>ApplicationFailure</code></td><td>The process cannot succeed and that is its proper outcome</td></tr>
<tr><td>Fix and continue</td><td>Workflow task retried until a fix is deployed, reset</td><td>A bug in the code</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>Incident, BPMN error and escalation in one language</b></div><p>In Camunda these strategies have different mechanisms: job retries and incidents, BPMN error events, compensation, operator tasks in Cockpit or Operate. In Temporal they are all expressed in the same code: a loop, an exception, a list of compensations, a signal. On the other hand there is no ready incident view; the Web UI, search by status and metrics play that role (module 19).</p></aside>
"""),
],
quiz=[
("Which exception does the client get when a workflow fails?", ["ActivityFailure", "WorkflowFailedException with the cause in the chain", "RuntimeException", "TimeoutException"], 1, "The cause was an ApplicationFailure of type InvalidInvoice."),
("What happens when workflow code throws NullPointerException with the default configuration?", ["The workflow ends as Failed", "The workflow task is retried and the workflow stays Running", "The workflow is cancelled", "The server terminates it"], 1, "Unless NPE is listed in setFailWorkflowExceptionTypes."),
("In what order did the saga run its compensations?", ["In booking order", "In reverse: hotel first, then flight", "Randomly", "In parallel"], 1, "setParallelCompensation(true) enables parallelism."),
("Why are compensations run in newDetachedCancellationScope?", ["For performance", "Because after the workflow is cancelled, ordinary code is cancelled with it", "Because Saga requires it", "So they run on another worker"], 1, "Without a detached scope the compensations would be cancelled immediately."),
("How does cancel differ from terminate?", ["It does not", "Cancel lets the workflow react, terminate ends it without the code", "Terminate is slower", "Cancel deletes the history"], 1, "Cancel by default."),
("What does a workflow reset do?", ["Deletes the workflow", "Creates a new run with history up to a chosen point and continues with the current code", "Restarts the server", "Undoes changes in external systems"], 1, "The old run stays as Failed."),
("What should you watch out for with a reset?", ["Nothing", "Activities after the reset point run again", "A reset loses the input", "Reset only works on completed workflows"], 1, "So they must be idempotent."),
],
)
