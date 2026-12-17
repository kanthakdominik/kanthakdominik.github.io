import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm09_code.py'))
code = C['code']

M = dict(
n=9, t="Errors and compensation", short="Errors and compensation", track="Modelling and execution",
intro="This module splits errors into two groups. Errors foreseen in the model, meaning BPMN error events, Java exceptions turned into errors and compensation, work precisely and predictably in Apache KIE 10.2. Errors the model does not handle behave differently depending on where they happen and what persistence the service has. The repair tools in the management API turned out to be unreliable for them. We checked everything on a trip booking process with a payment that can fail in two ways.",
lessons=[
("A business error in the model", r"""
<p>The simplest error is one the process raises itself because data breaks a rule. The <code>verify</code> process checks the amount in an embedded subprocess. When the amount is invalid, the subprocess ends with an error end event with the code <code>INVALID</code>. A boundary event on the subprocess catches that code:</p>
""" + code('xml', C['VERIFY_XML']) + r"""
""" + code('text', C['VERIFY_RUN']) + r"""
<ol>
<li><strong>The error is linked through <code>errorRef</code>.</strong> The end event and the boundary event point to the same <code>bpmn2:error</code> element, and its <code>errorCode</code> decides the match.</li>
<li><strong>An error end event interrupts the subprocess.</strong> The normal path after the subprocess did not run; the process took the “Reject” branch.</li>
<li><strong>It is an ordinary process path.</strong> The response came with 201, the instance completed normally, and only the result tells you about the error.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>BpmnError without an exception class</b></div><p>In Camunda the same effect comes from an error end event or a <code>BpmnError</code> thrown from a delegate or job worker. The semantics of BPMN error events are the same in both engines; only the way code raises an error differs, as the next lesson shows.</p></aside>
"""),
("A Java exception as a BPMN error", r"""
<p>The <code>trip</code> process books a hotel and a flight, then charges a card through a Java bean. The bean has two ways to fail:</p>
""" + code('java', C['PAYMENTS']) + r"""
<p>A declined card is a business situation the process has an answer for. Apache KIE needs no special exception class for this: it is enough for the error event's <code>errorCode</code> to be the full class name of the thrown exception:</p>
""" + code('xml', C['EXC_XML']) + r"""
<p>For an amount of 2000 the boundary event caught the exception, and the process took the rejection path described in the next lesson. The log keeps a trace of the caught exception, at INFO level, with the full stack trace:</p>
""" + code('text', C['EXC_LOG']) + r"""
<table>
<thead><tr><th>Exception from the bean</th><th>Event with a matching <code>errorCode</code></th><th>Result</th></tr></thead>
<tbody>
<tr><td><code>IllegalStateException</code></td><td>Yes</td><td>A path from the model, 201</td></tr>
<tr><td><code>RuntimeException</code></td><td>No</td><td>A technical failure, lessons 4 and 5</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>A class of its own for every business error</b></div><p>Since matching goes by class name, business exceptions should have their own classes, such as <code>CardDeclinedException</code>. Many libraries also throw a plain <code>IllegalStateException</code>, so the error event would catch technical faults by accident.</p></aside>
"""),
("Compensation and the saga", r"""
<p>When the payment fails, the hotel and the flight are already booked. They have to be cancelled, and that is the job of compensation. Every task that can be undone gets a compensation boundary event linked by an association to the task that undoes it:</p>
""" + code('xml', C['COMP_XML']) + r"""
""" + code('text', C['COMP_RUN']) + r"""
<ol>
<li><strong>A compensation task lies on no path.</strong> <code>isForCompensation="true"</code> means it runs only when compensation is requested.</li>
<li><strong>Only completed tasks are compensated.</strong> With a successful payment, no undo task ran.</li>
<li><strong>The order is reversed.</strong> The flight was cancelled first, then the hotel, as when a saga's steps are rolled back.</li>
<li><strong>A throw event without <code>activityRef</code> compensates everything.</strong> To undo just one task, name it in the <code>activityRef</code> attribute.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>The same saga, no change to the model</b></div><p>Compensation works as in Camunda 7 and 8 and in Flowable, so a saga model moves between engines without reworking its logic. Only the calls need rewriting: Java scripts in jBPM, delegates in Camunda 7, job workers in Camunda 8.</p></aside>
"""),
("An unhandled exception at start", r"""
<p>An amount of 13 with the payment gateway down gives a <code>RuntimeException</code> that no event in the model catches. The hotel and the flight were booked in the same request, and then the payment failed:</p>
""" + code('text', C['START_ERR']) + r"""
<p>This series of calls shows three problems at once.</p>
<table>
<thead><tr><th>Step</th><th>What happened</th><th>Why it matters</th></tr></thead>
<tbody>
<tr><td>Reading the error</td><td>The management API names the <code>start</code> node, although the start response pointed to <code>charge</code></td><td>The error was recorded on the node where the transaction began</td></tr>
<tr><td><code>retrigger</code></td><td>400: the start node does not accept incoming connections</td><td>An instance that failed in the start request cannot be retried</td></tr>
<tr><td><code>skip</code></td><td>The process ran again from the start: a second hotel, a second flight, then the payment</td><td>Double bookings with suppliers, had these been real calls</td></tr>
</tbody>
</table>
<p>With the persistence add-on, the same request ends differently:</p>
""" + code('text', C['START_ERR_DB']) + r"""
<p>The start transaction was rolled back and the instance does not exist at all. What remains are the side effects that had already run: in our example only console output, in a real system bookings with external suppliers that the process no longer knows about.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>Without a wait state, everything happens in one transaction</b></div><p>From the start to the first wait state, the process runs inside the client's HTTP request. An exception in that stretch either leaves an instance that cannot be repaired or rolls it back entirely. Separate steps with external effects from the start with a wait state or an asynchronous task, and catch their errors with events in the model.</p></aside>
"""),
("An error after a wait state", r"""
<p>The <code>pay</code> process prepares the payment, waits one second on a timer and only then charges the card. The error therefore happens on the scheduler's thread, not in the client's request. We start with a service without persistence:</p>
""" + code('text', C['ASYNC_MEM']) + r"""
<p>The instance is not in an error state, although the log shows an error and the payment node hangs as active. Retrying that one node with <code>POST .../nodeInstances/{id}</code> worked: the payment went through and the process completed. With persistence and the scheduler from module 8 the picture changes:</p>
""" + code('text', C['ASYNC_JOBS']) + r"""
<table>
<thead><tr><th>Configuration</th><th>State after the error</th><th>Repair through the management API</th></tr></thead>
<tbody>
<tr><td>In memory</td><td>Not in an error state, the node active</td><td>Retrying the node works</td></tr>
<tr><td><code>persistence-jdbc</code> without a scheduler</td><td>State rolled back to the timer, the timer gone</td><td>None: the instance hangs without an error</td></tr>
<tr><td><code>persistence-jdbc</code> + <code>embedded-jobs-jpa</code></td><td>One retry of the timed job, then an error on the timer node</td><td><code>retrigger</code> ends with an exception in the engine</td></tr>
</tbody>
</table>
<p>Triggering the payment node itself with <code>POST .../nodes/charge</code> called the bean, but the instance still stayed in an error state. In version 10.2 the repair tools are not something to build error handling on.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Handle errors in the model and in code, not in a console</b></div><p>Catch business errors with error events, and retry transient technical faults in the calling code, for example with MicroProfile Fault Tolerance's <code>@Retry</code> on the client method. When the process should wait for a person to fix things, model that: an error event leading to a “check payment” user task is more reliable than retrying instances through the API.</p></aside>
"""),
],
quiz=[
("How does a boundary event catch an error end event from a subprocess?", ["By task name", "Both point to the same bpmn2:error, and errorCode decides", "By order in the XML", "It cannot"], 1, "The INVALID code took the process down the Reject branch."),
("How do you catch an exception thrown by a Java bean in the model?", ["You cannot", "The error event's errorCode is the full exception class name", "You must throw BpmnError", "Through the Data Index"], 1, "java.lang.IllegalStateException went to the rejection path."),
("In which order did compensation of the hotel and flight run?", ["Hotel, then flight", "Flight, then hotel", "At the same time", "Only the flight"], 1, "The reverse of the order of execution."),
("What did retrigger do for an instance that failed in the start request?", ["Retried the payment", "400: StartNode does not accept incoming connections", "Completed the instance", "404"], 1, "The error was recorded on the start node."),
("What did skip do on such an instance?", ["Skipped the payment", "Ran the process again from the start, booking a second time", "Nothing", "Deleted the instance"], 1, "Hotel and flight appeared twice in the log."),
("What happened to the instance after an error in the start request with persistence-jdbc?", ["It stayed in an error state", "The transaction was rolled back and there is no instance", "It retried", "It moved to the Data Index"], 1, "The side effects remained, the instance did not."),
("What worked for an error after a timer in a service without persistence?", ["retrigger", "Retrying the node with POST .../nodeInstances/{id}", "skip", "Restarting the service"], 1, "The instance was not in an error state, but the node could be retried."),
],
)
