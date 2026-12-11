import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm08_code.py'))
code = C['code']

M = dict(
n=8, t="Time, events and transactions", short="Time and transactions", track="BPMN in Flowable",
intro="Timers, messages and signals, errors and compensation, and then what happens underneath: jobs, the async executor, transaction boundaries, retries and exclusivity. The logs and exceptions in the lessons come from tests on Flowable 8.0.0 with the async executor switched on.",
lessons=[
("Timers", r"""
<p>Every timer in Flowable is a row in the <code>ACT_RU_TIMER_JOB</code> table with a due date. The engine keeps no clock in memory: from time to time the async executor asks the database which timers are due and runs them. This is why a timer survives an application restart, and why in a cluster exactly one node runs it.</p>
<p>A timer definition takes one of three forms:</p>
<table>
<thead><tr><th>Element</th><th>Example</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td><code>timeDate</code></td><td><code>2026-12-24T18:00:00</code></td><td>A specific moment in ISO 8601 format</td></tr>
<tr><td><code>timeDuration</code></td><td><code>PT2H</code>, <code>P3D</code></td><td>Time from the moment the token reaches the event</td></tr>
<tr><td><code>timeCycle</code></td><td><code>R2/PT1H</code> or <code>0 0 2 * * ?</code></td><td>Repetition: a number of repeats and an interval, or a cron expression</td></tr>
</tbody>
</table>
<p>Each of these values can be an expression, such as <code>${approvalTimeout}</code>. This is good practice, because waiting times tend to change, and changing a variable needs no new process version.</p>
<h4>Reminder and escalation</h4>
<p>The most common pattern is a user task with two boundary timers. A non-interrupting timer (<code>cancelActivity="false"</code>) sends a reminder and the task stays. An interrupting timer ends the task and sends the token elsewhere:</p>
""" + code('xml', C['TIMER_XML']) + r"""
<p>In the test, starting an instance created two timers, and firing the reminder early gave exactly what we expect:</p>
""" + code('java', C['TIMER_TEST']) + r"""
<p>After the reminder the "Approve" task was still waiting, and the engine immediately created another reminder timer for the next hour, because the <code>R2</code> cycle allows two repeats. Firing the escalation timer closed the task and at the same time removed every timer attached to it: after the escalation the instance had no timers left, and the task had moved to the head of sales.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Start timer</b></div><p>A process can also start from a timer, for example every night. The timer then belongs to the process definition, not to an instance. When a new version is deployed, the engine removes the previous version's start timer and creates a new one, so the nightly job does not run twice.</p></aside>
""" + code('xml', C['START_TIMER']) + r"""
<p>Flowable accepts cron expressions in <code>timeCycle</code> in the format with a seconds field first, as in the Quartz library. In the test <code>0 0 2 * * ?</code> gave a timer for two o'clock the next night, while the five-field <code>0 2 * * *</code> familiar from Linux was rejected at deployment with <code>Failed to parse cron expression</code>. After deploying a second version of the process there was one timer left, belonging to the new version.</p>
"""),
("Messages and signals", r"""
<p>A message and a signal are two ways the outside world can wake a process. They differ in who receives them:</p>
<table>
<thead><tr><th></th><th>Message</th><th>Signal</th></tr></thead>
<tbody>
<tr><td>Receiver</td><td>One specific execution</td><td>Every instance that is waiting for the signal right now</td></tr>
<tr><td>Call</td><td><code>messageEventReceived(name, executionId)</code></td><td><code>signalEventReceived(name)</code></td></tr>
<tr><td>Process start</td><td><code>startProcessInstanceByMessage</code></td><td>A signal start event starts a new instance</td></tr>
<tr><td>Typical use</td><td>The payment for order ORD-1</td><td>A price list update for every open order</td></tr>
</tbody>
</table>
""" + code('xml', C['MSG_XML']) + r"""
<h4>Correlation is your job</h4>
<p>Flowable open source has no method that finds an instance by business key and delivers a message to it. You first find the execution that has a subscription for the message, then deliver the message to that execution:</p>
""" + code('java', C['MSG_JAVA']) + r"""
<p>Subscriptions are visible in the <code>ACT_RU_EVENT_SUBSCR</code> table and through <code>createEventSubscriptionQuery()</code>. In the test the instance waiting for payment had one subscription: <code>message paymentReceived</code> on the <code>payment</code> event.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The business key is on the instance, the subscription on a child execution</b></div><p>The first attempt to correlate by business key returned zero results in the test. The execution query compares the key only with the instance's own execution by default, while the intermediate event waits on a child execution. The variant with a second argument of <code>true</code>, which includes child executions, works:</p></aside>
""" + code('java', C['BK_QUERY']) + r"""
<h4>Nothing waits in a queue</h4>
<p>Neither a message nor a signal is stored anywhere. If nobody is waiting for it at the moment of the call, it is lost or ends in an exception:</p>
""" + code('text', C['MSG_ERRORS']) + r"""
<p>A signal reports no error at all. In the test the second instance was still waiting for payment, so the <code>stockUpdated</code> signal sent at that time did not concern it, and when it later reached the signal event it waited for the next one. If an event can arrive before the process is ready for it, you need buffering in the application, or the Event Registry from module 12.</p>
""" + code('java', C['SIGNAL']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>createMessageCorrelation</b></div><p>Camunda 7 has <code>runtimeService.createMessageCorrelation(name).processInstanceBusinessKey(...)</code>, which finds the receiver by itself. In Flowable you write that step yourself, but in return the Event Registry gives you correlation described in the model, with no code in the application.</p></aside>
"""),
("Errors and compensation", r"""
<p>Module 6 showed a <code>BpmnError</code> thrown from code. The same business error can also come from the model itself: a sub-process ends with an error end event, and a boundary event on the sub-process catches it.</p>
""" + code('xml', C['ERROR_XML']) + r"""
<p>The <code>flowable:errorVariableName</code> attribute stores the error code in a variable. In the test the instance with <code>stock = 0</code> reached the "Backorder" task, and the <code>errCode</code> variable held <code>NO_STOCK</code>.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>An unhandled error aborts the call</b></div><p>According to the BPMN specification an unhandled error should end the process. Flowable instead throws an exception to the code that called the engine, and the transaction rolls back:</p></aside>
""" + code('java', C['UNCAUGHT']) + r"""
<p>Note that the message gives the id of the <code>error</code> element (<code>noStock</code>), not its code. Every error end event should therefore have a matching boundary event or event sub-process that catches it.</p>
<h4>Compensation</h4>
<p>Compensation undoes the effects of steps that have already finished, for example cancelling a hotel booking when buying a ticket failed. Every step that can be undone gets a compensation boundary event and a task marked <code>isForCompensation="true"</code>, connected by an association. A compensation throw event runs all the registered undo handlers:</p>
""" + code('xml', C['COMP_XML']) + r"""
<p>Each step appended its name to the <code>log</code> variable. When the instance ended it held <code>bookHotel;bookFlight;cancelFlight;cancelHotel;</code>. Flowable ran the undo handlers in the reverse order of the steps, as the specification describes.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>The same rules</b></div><p>Camunda 7 also throws an exception for an unhandled error and runs compensation in reverse order. Camunda 8 handles an unhandled error differently, by creating an incident; more on this in module 20.</p></aside>
"""),
("Async and the async executor", r"""
<p>So far a process ran on the thread that called it, up to the nearest save point. The <code>flowable:async="true"</code> marker changes this: before entering the element the engine writes a job to the <code>ACT_RU_JOB</code> table, ends the transaction and returns. The async executor runs the rest on its own thread.</p>
""" + code('xml', C['ASYNC_XML']) + r"""
<p>In the test <code>startProcessInstanceByKey</code> returned after 19 milliseconds, with the <code>prepared</code> variable already stored. The payment service ran later, on the thread <code>task-1</code>.</p>
<h4>Four job tables</h4>
<p>At any moment a job sits in one of four tables, and each has its own query in <code>ManagementService</code>:</p>
""" + code('java', C['JOB_TABLES']) + r"""
<p>The async executor has two independent cycles. The first fetches ready jobs from <code>ACT_RU_JOB</code>, locks them for its node and hands them to the threads of the pool. The second moves due timers from <code>ACT_RU_TIMER_JOB</code> to <code>ACT_RU_JOB</code> every so often. A new async job does not wait for the first cycle: once the transaction commits, the engine passes it straight to the executor, which is why the first attempt in the test happened at once.</p>
<h4>Settings in Spring Boot</h4>
""" + code('yaml', C['PROPS']) + r"""
<p>In a Spring Boot application jobs run in Spring's thread pool: in the test the threads were called <code>task-1</code>, <code>task-2</code> and so on, so they belonged to the application's shared executor. If the same pool also serves <code>@Async</code> methods in your code, long process steps and the rest of the application will compete for it. Module 18 sets up a separate pool for Flowable.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Nodes without an executor</b></div><p><code>flowable.async-executor-activate: false</code> switches off job execution on a node. The node still creates jobs, but other nodes run them. This is how you separate nodes that serve REST and the user interface from nodes that process background work.</p></aside>
"""),
("Transaction boundaries and retries", r"""
<p>A transaction boundary decides how much work is lost on an error. The engine rolls back everything since the last save point, and save points appear in three places:</p>
<ol>
<li><strong>On elements that wait.</strong> A user task, an intermediate timer, message or signal event, and a receive task end the transaction, because the process has to wait anyway.</li>
<li><strong>On elements marked <code>flowable:async</code>.</strong> The transaction ends before the element, and the element runs in the job's new transaction.</li>
<li><strong>At the end of the instance.</strong> When a process reaches its end without waiting, all the work since the last save point goes to the database at once.</li>
</ol>
<p>In module 6 a technical error in the first transaction rolled back the start of the instance. Here there is an async marker before the payment service, so the same situation looks different: the instance exists, the <code>prepared</code> variable is stored, and the failed payment is a job waiting to be retried.</p>
<h4>Retries</h4>
<p>Every job has a <code>retries</code> counter, 3 by default. On each failure the engine decreases the counter, stores the exception message and moves the job to the timer table with a delay. When the counter reaches zero, the job goes to <code>ACT_RU_DEADLETTER_JOB</code> and waits for a person. The <code>failedJobRetryTimeCycle</code> element changes the number of attempts and the interval. In our model <code>R2/PT1S</code> means two attempts a second apart:</p>
""" + code('text', C['RETRY_LOG']) + r"""
<p>The second attempt came after nine seconds, though, not one. A failed job waits as a timer, and the async executor looks for due timers every 10 seconds by default. In practice the retry interval is rounded up to the next timer acquisition cycle.</p>
<h4>Dead letter jobs</h4>
""" + code('java', C['DEADLETTER']) + r"""
<p>After the cause was removed and the job moved back to the queue, the instance finished within a second in the test, and the <code>charged</code> variable was <code>true</code>. Flowable open source has no Cockpit, so you have to provide the list of dead jobs and a "retry" button yourself, for example over REST (<code>/management/deadletter-jobs</code>) or on your own admin screen.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Async before every service call</b></div><p>A simple rule works in most projects: an async marker before every call to an external system. A service failure then becomes a retry in the background instead of an error on the user's screen, and when the attempts run out there is a dead letter job that monitoring can see. The cost is an extra row in the job table and a short delay on each such step.</p></aside>
"""),
("Exclusivity and optimistic locking", r"""
<p>Async jobs are exclusive by default (<code>flowable:exclusive="true"</code>). The async executor will not run two exclusive jobs of the same process instance at the same time. It sounds like a limitation, but it protects against write conflicts. Let us check it on a process with two parallel branches, in which each task takes one second:</p>
""" + code('xml', C['EXCL_XML']) + r"""
<p>With exclusive jobs the branches ran one after the other, and task <code>b</code> waited for the executor's next cycle. Without exclusivity both branches started in the same millisecond, but at the joining gateway both transactions tried to change the same instance and one of them lost:</p>
<p>The engine treated <code>FlowableOptimisticLockingException</code> like any other job failure: it rolled back the losing branch's transaction, decreased the retry counter and repeated task <code>qa</code> some twenty seconds later. The process finished, but <code>qa</code> ran twice. Had it called a payment, the customer would have paid twice.</p>
<table>
<thead><tr><th></th><th>Exclusive (default)</th><th>Non-exclusive</th></tr></thead>
<tbody>
<tr><td>Parallelism within one instance</td><td>None, branches one by one</td><td>Full</td></tr>
<tr><td>Conflict at the join</td><td>Does not occur</td><td>Optimistic locking and a retry of the whole step</td></tr>
<tr><td>When to choose it</td><td>Almost always</td><td>Idempotent, long, independent steps, when time matters</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Exclusivity works within an instance</b></div><p>Different process instances run in parallel regardless of this setting. Exclusivity therefore does not protect against two instances changing the same record in your database. That has to be solved in the application, for example with record versioning.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>The same mechanism</b></div><p>Camunda 7 has the same markers and the same default. In Camunda 8 the problem disappears, because Zeebe processes each instance on one partition as a single stream of records, with no database locks.</p></aside>
"""),
],
quiz=[
("Where does Flowable store the boundary timer of a waiting task?", ["In the node's memory", "In the ACT_RU_TIMER_JOB table", "In ACT_RU_TASK", "In a schedule file"], 1, "A timer is a job with a due date, which is why it survives a restart."),
("What happened to the timers in the test after the interrupting timer fired?", ["All of them stayed", "They were removed together with the task", "They moved to the new task", "They became dead letter jobs"], 1, "After the escalation the instance had no timers left."),
("How do you deliver a message to the instance with a given business key in Flowable open source?", ["createMessageCorrelation", "Find the execution with the subscription and call messageEventReceived", "signalEventReceived with the key", "The message finds the instance by itself"], 1, "The application writes the correlation; the key must be searched with includeChildExecutions = true."),
("What happens to a signal sent when no instance is waiting for it?", ["It is stored and delivered later", "It is lost without an error", "The engine throws an exception", "It creates a new instance of every process"], 1, "Signals and messages are not buffered."),
("In what order did Flowable run the compensation handlers for bookHotel and bookFlight in the test?", ["cancelHotel, cancelFlight", "cancelFlight, cancelHotel", "In parallel, in no order", "Only the last one"], 1, "Compensation runs in the reverse order of the steps."),
("Why did the second attempt of a job with R2/PT1S happen after about 10 seconds?", ["Because R2 means 10 seconds", "Because a failed job waits as a timer, and the executor looks for timers every 10 seconds by default", "Because H2 is slow", "Because the job was exclusive"], 1, "The retry interval is rounded to the timer acquisition cycle."),
("What happened in the test to the non-exclusive branches at the joining gateway?", ["Nothing, both finished correctly the first time", "FlowableOptimisticLockingException and a retry of one step", "The instance hung", "Two instances were created"], 1, "That is why jobs are exclusive by default."),
],
)
