import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm14_code.py'))
code = C['code']

M = dict(
n=14, t="Nexus", short="Nexus", track="Advanced",
intro="When several teams use Temporal, each one usually gets its own namespace. The child workflows from module 9 do not cross that boundary, and signals between namespaces need a client, permissions and knowledge of someone else's ids. Nexus solves this with a contract: the payments team publishes a service with operations, and the shop calls them from a workflow as if they were activities, without knowing which namespace and task queue the code runs in. We built both sides on server 1.32.3 and checked synchronous calls, workflow-backed operations, a worker outage, errors and cancellation.",
lessons=[
("Why Nexus", r"""
<p>A namespace in Temporal is a unit of isolation: separate histories, separate limits, separate permissions, and in Temporal Cloud also separate certificates and billing. That is why one namespace per team or domain is the natural layout in a larger company. The problem appears when the shop's workflow needs a process that belongs to the payments team. Without Nexus there are three bad options: a shared namespace where teams get in each other's way, an activity that calls the other team's API over HTTP and polls by hand for the result of a long process, or a Temporal client inside an activity that starts the other team's workflow and has to know its type, task queue and namespace.</p>
<p>Nexus introduces three concepts that separate the caller from the handler:</p>
<table>
<thead><tr><th>Concept</th><th>Who defines it</th><th>What it is</th></tr></thead>
<tbody>
<tr><td>Service and operations</td><td>The handler team, together with callers</td><td>The contract: operation names, input and output types. In Java an interface annotated with <code>@Service</code></td></tr>
<tr><td>Endpoint</td><td>The cluster operator</td><td>A named address in the server's registry that routes calls to the handler's namespace and task queue</td></tr>
<tr><td>Handler</td><td>The handler team</td><td>Operation code registered on a worker; it can answer at once or start a workflow</td></tr>
</tbody>
</table>
<p>Nexus has been generally available since 6 March 2025, in both open source and Temporal Cloud, first for the Go and Java SDKs. Python joined at Replay 2026, and TypeScript and .NET are in preview. The 1.32 dev server supports it with no configuration at all.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>A call activity across team boundaries</b></div><p>In Camunda, calling another team's process is a call activity if both processes live in the same engine, or a message with correlation if they live in different clusters. The first ties the teams together through a shared deployment; the second means building the contract, addresses and reply handling by hand. Nexus sits in between: the call looks like a call activity, with waiting for the result and cancellation, but it crosses the isolation boundary like a message, through a named endpoint instead of a process address.</p></aside>
"""),
("Endpoint and namespaces", r"""
<p>We start with infrastructure. The payments team gets its own namespace <code>payments</code>, and the server registry gets an endpoint <code>payments-endpoint</code> that routes calls to the <code>payments-nexus</code> task queue in that namespace:</p>
""" + code('text', C['SETUP']) + r"""
<ol>
<li>An endpoint is a resource of the whole cluster, not of one namespace. The operator creates it, and in Temporal Cloud also grants which namespaces may call through it.</li>
<li>The caller knows only the endpoint name. If the payments team moves the handler to another task queue or namespace, the operator changes the endpoint's target and the shop's code stays the same.</li>
<li>The endpoint description is documentation for callers. List the operations, their meaning and the team's contact there, because it is the first place people look.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>An endpoint with no worker</b></div><p>Creating an endpoint does not check whether anyone polls the target queue. As with activities, a missing worker shows up only at the first call, and lesson 5 shows what you see then.</p></aside>
"""),
("Contract and handler", r"""
<p>The contract is an ordinary Java interface with annotations from the <code>io.nexusrpc</code> library, which SDK 1.42 brings in as a dependency. Both sides must know it, so in practice it goes into a small shared module with the input and output records:</p>
""" + code('java', C['CONTRACT']) + r"""
<p>The payments team's handler implements each operation in one of two ways. A synchronous operation computes the result immediately, during the call. A workflow-backed operation starts an ordinary workflow in the <code>payments</code> namespace, and the operation's result is that workflow's result:</p>
""" + code('java', C['HANDLER']) + r"""
<table>
<thead><tr><th></th><th><code>OperationHandler.sync</code></th><th><code>WorkflowRunOperation.fromWorkflowMethod</code></th></tr></thead>
<tbody>
<tr><td>Duration</td><td>Short; the call waits for the answer</td><td>Any: minutes, days, months</td></tr>
<tr><td>Durability on the handler side</td><td>None; the code runs in the worker like an HTTP handler</td><td>Full: history, retries, timers in the handler's workflow</td></tr>
<tr><td>Result for the caller</td><td>Straight in the response</td><td>First an operation token, then the result via a callback</td></tr>
<tr><td>Typical use</td><td>Reads, validation, sending a signal or update to a workflow</td><td>A business process: payment, shipping, verification</td></tr>
</tbody>
</table>
<p>The handler is registered on a worker for the endpoint's target queue, next to the workflows and activities it uses:</p>
""" + code('java', C['HANDLER_WORKER']) + r"""
<p>In a Spring Boot application from module 13 the same is done by the <code>@NexusServiceImpl</code> annotation on the handler bean and the <code>register-nexus-service-beans</code> property of auto-discovery.</p>
"""),
("Calling from a workflow", r"""
<p>The shop's workflow creates a service stub with the endpoint name and an operation timeout. An operation can be called directly, like an activity, or started with <code>Workflow.startNexusOperation</code> to get a handle and wait separately for the start and for the result:</p>
""" + code('java', C['CALLER']) + r"""
<p>We ran the shop worker in the <code>default</code> namespace, the payments worker in the <code>payments</code> namespace, and three orders:</p>
""" + code('text', C['RUNS']) + r"""
<p>Order 4001 went through both operations and took about 5 seconds, 3 of which were the sleep in the payments workflow. Order 4002 got a high risk score from the synchronous operation and never reached payment. Order 4003 ended with a bank error, more on that in the next lesson. The shop's history contains new kinds of events:</p>
""" + code('text', C['HIST']) + r"""
<p>A synchronous operation has only two events, scheduled and completed. A workflow-backed operation also has <code>NexusOperationStarted</code> with an operation token. The token is an encoded description of what the handler started, namely the namespace and the workflow id. The shop should not take it apart, because its format belongs to the handler, but decoding it once helps to understand the mechanism. On the other side of the boundary the payments workflow has a registered callback with a link to event 10 in the shop's history:</p>
""" + code('text', C['CALLBACK']) + r"""
<p>When the payments workflow finished, the server ran the callback itself, with the trigger <code>WorkflowClosed</code>, and wrote <code>NexusOperationCompleted</code> with the result into the shop's history. The address <code>temporal://system</code> means both sides are in the same cluster and the call never leaves the server. The link in the opposite direction lets you jump in the Web UI with one click from the payments workflow to the order that called it.</p>
"""),
("Errors and outages", r"""
<p>First an infrastructure failure. We stopped the payments worker and started order 4006. After about 20 seconds the workflow description showed the operation in progress:</p>
""" + code('text', C['DOWN']) + r"""
<p>The server tried to deliver the call, did not get an answer from the handler, and marked the attempt with <code>UPSTREAM_TIMEOUT</code>. Such a handler error is retried automatically up to <code>ScheduleToCloseTimeout</code>, in our case for 10 minutes. Once the payments worker was started again the next attempt succeeded and the order finished with no intervention, just like an activity waiting for a worker.</p>
<p>Business errors are different. Order 4003 hit a blocked card, which the bank activity reports with a non-retryable error. Order 4005 had a negative amount, which the synchronous risk check already rejected with <code>OperationException.failed</code>. The cause chains in the shop's history look like this:</p>
""" + code('text', C['CHAINS']) + r"""
<ol>
<li>Every operation error reaches the workflow as a <code>NexusOperationFailure</code> with the handler's cause inside. The caller can therefore tell errors apart by <code>ApplicationFailure</code> type, as with activities in module 6.</li>
<li>An operation error is not retried by Nexus. Retrying belongs to the handler: the payments workflow decides whether the bank activity gets more attempts.</li>
<li>In order 4005 the exception was not caught, because the <code>fraudScore</code> call was outside the <code>try</code> block. <code>NexusOperationFailure</code> is a Temporal failure, so the workflow ended <code>Failed</code> instead of retrying the task, following the rules from module 10.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Errors are part of the contract</b></div><p>Describe business error types such as <code>CardBlocked</code> in the service contract next to the input and output types. Callers react to them in their code, so renaming an error type on the handler side is a breaking change, just like changing a field in a record.</p></aside>
"""),
("Cancellation and good practice", r"""
<p>The last experiment: the payments workflow sleeps for 60 seconds, and meanwhile the client cancels order 4007. The cancellation crossed the namespace boundary within a second:</p>
""" + code('text', C['CANCEL']) + r"""
<p>Cancelling the order interrupted the wait for the operation result, and the SDK sent a cancellation request to the handler. A workflow-backed handler deals with it on its own: the server cancelled the payments workflow, the timer was cancelled, and both workflows ended <code>Canceled</code>. By default the caller waits until cancellation on the handler side has finished, which you can see in the order of events: <code>NexusOperationCanceled</code> came before <code>WorkflowExecutionCanceled</code>. The <code>setCancellationType</code> option in <code>NexusOperationOptions</code> changes this: <code>WAIT_REQUESTED</code> waits only until the request is accepted, <code>TRY_CANCEL</code> sends the request and does not wait, and <code>ABANDON</code> does not notify the handler at all.</p>
<table>
<thead><tr><th>Practice</th><th>Why</th></tr></thead>
<tbody>
<tr><td>Handler workflow id from a business key, e.g. <code>charge-</code> plus the order number</td><td>A redelivered call does not start a second payment</td></tr>
<tr><td>Synchronous operations only for short things</td><td>A synchronous handler has no durability, and a long call ends in a timeout and a retry</td></tr>
<tr><td>Change contract records only by adding fields</td><td>Caller and handler deploy independently and run different versions for a while</td></tr>
<tr><td>A sensible <code>ScheduleToCloseTimeout</code> on every operation</td><td>It bounds retrying when the handler is down; without it the shop would wait a very long time</td></tr>
<tr><td>Nexus inside a single namespace too</td><td>A service contract separates modules as well as it separates teams and makes a later split easier</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>Two classes with the same name</b></div><p>SDK 1.42 has two <code>NexusOperationHandle</code> interfaces: one in <code>io.temporal.workflow</code>, used in workflow code, and another in <code>io.temporal.client</code>, for operations started outside a workflow through <code>NexusClient</code>. With wildcard imports from both packages the compiler reports an ambiguity, so import the right class explicitly.</p></aside>
"""),
],
quiz=[
("What problem does Nexus solve?", ["Faster timers", "Calling other teams' processes across the namespace boundary, through a contract and an endpoint", "Data encryption", "Database scaling"], 1, "The caller does not know the handler's namespace or task queue."),
("What does the calling workflow know?", ["The handler's namespace and task queue", "Only the endpoint name and the service contract", "The handler's workflow type", "The handler's database address"], 1, "The endpoint's target can change without touching the shop's code."),
("How does a synchronous operation differ from a workflow-backed one?", ["It does not", "Synchronous answers at once without durability; workflow-backed starts a durable workflow and returns the result via a callback", "Synchronous is slower", "Workflow-backed returns no result"], 1, "In the history this shows as the NexusOperationStarted event."),
("What did the operation token contain when decoded?", ["A password", "The handler's namespace and workflow id", "The payment result", "The worker's IP address"], 1, "The format belongs to the handler; the caller should not parse it."),
("What happened while the payments worker was stopped?", ["The order failed at once", "The server retried with UPSTREAM_TIMEOUT and the order finished after the worker started", "The endpoint was deleted", "The shop workflow hung forever"], 1, "Retrying lasts until ScheduleToCloseTimeout."),
("Does Nexus retry a business error thrown with OperationException.failed?", ["Yes, forever", "No, retrying belongs to the handler", "Yes, three times", "Only in Cloud"], 1, "The error arrives as NexusOperationFailure with a cause."),
("What happened after order 4007 was cancelled?", ["The payments workflow kept running", "The cancellation reached the payments namespace and both workflows ended Canceled", "The server reported an error", "The order completed"], 1, "By default the caller waits for cancellation to finish on the handler side."),
],
)
