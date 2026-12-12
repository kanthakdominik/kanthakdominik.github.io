import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm08_code.py'))
code = C['code']

M = dict(
n=8, t="Time", short="Time", track="Programming model",
intro="Time in Temporal works in two ways: inside a workflow through durable timers that can wait for months without occupying a worker, and from outside through schedules that start workflows periodically. We show an activity racing a deadline and being cancelled, timeouts for a whole workflow, and a schedule that skips overlapping runs, gets paused, triggered by hand and backfilled.",
lessons=[
("Durable timers", r"""
<p>A timer in a workflow is not a thread sleeping in worker memory. It is a <code>TimerStarted</code> event in the history and an entry on the server, which at the right moment records <code>TimerFired</code> and schedules a workflow task. Until then the workflow uses no worker resources: it may be evicted from the cache, the worker may be restarted or redeployed, and the timer still fires. We saw this in module 3, where a waiting workflow survived a restart of the whole server.</p>
""" + code('java', C['TIMERS']) + r"""
<table>
<thead><tr><th>Method</th><th>Behaviour</th><th>When</th></tr></thead>
<tbody>
<tr><td><code>Workflow.sleep(d)</code></td><td>Blocks the current workflow thread until the timer fires</td><td>A simple pause, such as "send a reminder in 3 days"</td></tr>
<tr><td><code>Workflow.newTimer(d)</code></td><td>Returns a <code>Promise</code>; the code moves on</td><td>A race with something else, several deadlines at once</td></tr>
<tr><td><code>Workflow.await(d, condition)</code></td><td>Waits for the condition or the end of the time</td><td>A deadline for a signal or decision (module 7)</td></tr>
</tbody>
</table>
<p>Timers have no practical upper limit. A workflow waiting 30 days for a subscription renewal is an ordinary case, and the cost of the wait is a few events in the history. A million waiting workflows are a million rows in the server's database, not a million threads.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>A timer is an intermediate timer event</b></div><p><code>Workflow.sleep</code> corresponds to an intermediate timer event, and <code>Workflow.await</code> with a limit is a timer boundary event on a task waiting for a message. The time is a <code>Duration</code> in code instead of an ISO 8601 expression in the model, so it can depend on the input or an activity result without any extra syntax.</p></aside>
"""),
("Racing a deadline, and cancellation", r"""
<p>A common pattern is "wait for the result, but no longer than". The workflow asks an external system for a quote, and if it does not arrive within 4 seconds, carries on without it and cancels the activity it no longer needs. Three pieces make this work: <code>Async.function</code>, which starts an activity without waiting, <code>Promise.anyOf</code>, which waits for the first of several results, and <code>CancellationScope</code>, which can cancel everything started inside it.</p>
""" + code('java', C['RACE']) + code('text', C['RACE_RUN']) + r"""
<p>For an activity taking 2 seconds, the activity won. For 8 seconds, the timer won, and the history shows exactly what happened:</p>
<ol>
<li>In the first task the workflow scheduled the activity and the timer (events 5 and 6).</li>
<li>After 4 seconds the timer fired. In the next task the workflow called <code>scope.cancel()</code>, which recorded <code>ActivityTaskCancelRequested</code>.</li>
<li>The activity learned about the cancellation at the next heartbeat that reached the server, in our log after the fifth second, cleaned up and threw.</li>
<li>The server recorded <code>ActivityTaskCanceled</code>, and the workflow got an <code>ActivityFailure</code> caused by <code>CanceledFailure</code>.</li>
</ol>
<p>Event 12 is a curiosity. <code>ActivityTaskStarted</code> appeared in the history only after the cancel request, even though it carries the time 13:06:32. The server records an activity's start only when the activity finishes, so retried attempts do not produce events; we saw the same with retries in module 6.</p>
<table>
<thead><tr><th><code>ActivityCancellationType</code></th><th>What the workflow does after <code>cancel()</code></th></tr></thead>
<tbody>
<tr><td><code>TRY_CANCEL</code> (default)</td><td>Sends the cancel request and immediately gets <code>CanceledFailure</code>, without waiting for the activity</td></tr>
<tr><td><code>WAIT_CANCELLATION_COMPLETED</code></td><td>Waits until the activity confirms the cancellation or finishes; we used it to see the cleanup</td></tr>
<tr><td><code>ABANDON</code></td><td>Sends no request and simply stops waiting for the result</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>Cancellation needs heartbeats</b></div><p>An activity learns about cancellation only from a heartbeat response. An activity without heartbeats runs to the end, and its result is ignored. Long activities that should be interruptible must therefore heartbeat and have a <code>heartbeatTimeout</code>.</p></aside>
"""),
("Workflow timeouts", r"""
<p>A whole workflow execution can have timeouts too, set in <code>WorkflowOptions</code> or with CLI options at start:</p>
<table>
<thead><tr><th>Timeout</th><th>What it measures</th><th>Default</th></tr></thead>
<tbody>
<tr><td><code>workflowExecutionTimeout</code></td><td>The whole execution, including workflow retries and continue-as-new (module 9)</td><td>Unlimited</td></tr>
<tr><td><code>workflowRunTimeout</code></td><td>A single run, from start to continue-as-new or the end</td><td>Unlimited</td></tr>
<tr><td><code>workflowTaskTimeout</code></td><td>A single workflow task on a worker</td><td>10 s</td></tr>
</tbody>
</table>
""" + code('text', C['WF_TIMEOUT']) + r"""
<p>After 5 seconds the server ended the workflow with <code>WorkflowExecutionTimedOut</code>, even though its timer had 15 seconds left. <em>TimedOut</em> is a final state, separate from <em>Failed</em> and <em>Completed</em>, and the workflow code gets no chance to react.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Express business deadlines with timers, not workflow timeouts</b></div><p>A workflow timeout cuts the execution off with no cleanup: no compensation, no notification, no record of why. If the process has a deadline, for example a request expires after 14 days, program it as a timer in code that performs the right steps when the time is up. Keep workflow timeouts as a safety net against executions that, because of a bug, would run forever.</p></aside>
"""),
("Schedules", r"""
<p>Timers work inside one execution. To start workflows periodically, such as a report every night, you use schedules. A schedule is a separate object on the server that starts new executions of a given workflow according to a time specification.</p>
""" + code('text', C['SCHED_CLI']) + r"""
<p>Each execution's id is built from the id given in the schedule plus the scheduled time, for example <code>report-2026-12-12T13:07:30Z</code>. So two runs never collide, and the id tells you which slot it belongs to. The executions also automatically get the search attribute <code>TemporalScheduledById</code>, which we used to find them in the list.</p>
<p>The same schedule in Java, this time with a cron expression in a time zone:</p>
""" + code('java', C['SCHED_JAVA']) + code('text', C['SCHED_JAVA_OUT']) + r"""
<p>We ran the code on Saturday 12 December, so the first run falls on Monday 14 December at 2:30 Warsaw time, which is 1:30 UTC. The time zone in the schedule means that after the switch to summer time the report still runs at 2:30 local time.</p>
<table>
<thead><tr><th>Specification</th><th>Example</th><th>Notes</th></tr></thead>
<tbody>
<tr><td>Interval</td><td><code>--interval 10s</code>, <code>--interval 1h/15m</code></td><td>A fixed gap; after the slash, an offset</td></tr>
<tr><td>Cron</td><td><code>--cron "30 2 * * MON-FRI"</code></td><td>Classic five-field syntax</td></tr>
<tr><td>Calendar</td><td><code>--calendar '{"dayOfWeek":"Fri","hour":"17"}'</code></td><td>A more readable form for complex rules</td></tr>
<tr><td>Time zone and jitter</td><td><code>--time-zone Europe/Warsaw</code>, <code>--jitter 5m</code></td><td>Jitter shifts the start randomly so thousands of schedules do not fire in the same second</td></tr>
</tbody>
</table>
"""),
("Overlap and catch-up", r"""
<p>What should happen when the next run is due while the previous one is still going? The overlap policy answers that. In our experiment a schedule every 10 seconds started a workflow lasting 25 seconds, with the <code>Skip</code> policy:</p>
<table>
<thead><tr><th>Policy</th><th>When the previous execution is still running</th></tr></thead>
<tbody>
<tr><td><code>Skip</code> (default)</td><td>The new run is skipped</td></tr>
<tr><td><code>BufferOne</code></td><td>One run waits and starts after the previous one ends; further ones are skipped</td></tr>
<tr><td><code>BufferAll</code></td><td>All of them queue up and start one after another</td></tr>
<tr><td><code>CancelOther</code></td><td>The previous one gets a cancel request; the new one starts after it ends</td></tr>
<tr><td><code>TerminateOther</code></td><td>The previous one is terminated at once and the new one starts immediately</td></tr>
<tr><td><code>AllowAll</code></td><td>All of them run in parallel</td></tr>
</tbody>
</table>
<p>The second important policy is the catch-up window (<code>catchupWindow</code>). If the server was unavailable or the schedule could not start a workflow, after recovery it catches up only the slots that fall within the window. The default window on our server was 365 days, which for a report every minute would mean, after a longer outage, an avalanche of overdue runs limited only by the overlap policy. For jobs where only the latest run matters, set a short window, for example an hour.</p>
<p>The <code>--pause-on-failure</code> option pauses the schedule when an execution fails, so further runs do not repeat the same error before someone investigates.</p>
"""),
("Operating schedules", r"""
<p>A schedule can be paused, triggered by hand, backfilled or deleted at any time. We tried all of these on the same schedule:</p>
""" + code('text', C['SCHED_OPS']) + r"""
<ol>
<li><code>toggle --pause</code> paused the schedule and stored the reason in its notes, visible afterwards in the description and in the Web UI.</li>
<li><code>trigger</code> started the workflow at once, despite the pause, with the <code>AllowAll</code> policy, because the previous execution was still running.</li>
<li><code>backfill</code> ran every slot in the given range as if the schedule had been running normally then: seven runs from 13:04:00 to 13:05:00 inclusive, each with an id containing its slot.</li>
<li><code>delete</code> removed the schedule. Executions that had already started keep running, because they are ordinary workflows.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>Cron in workflow options is the older mechanism</b></div><p><code>WorkflowOptions.setCronSchedule</code> still works, but it is the older way: the whole cycle is a single execution that starts over after every run, with no way to pause, trigger by hand or backfill. Use schedules in new code.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>A schedule is a timer start event</b></div><p>In BPMN, starting a process periodically is a timer start event with a cycle in the model. A Temporal schedule is separate from the model: the same workflow can have several schedules with different arguments, and each one can be paused and backfilled without deploying a new version.</p></aside>
"""),
],
quiz=[
("What does a workflow waiting 30 days on a timer occupy?", ["A worker thread for 30 days", "A few events in the history and an entry on the server, no worker resources", "A gRPC connection", "A slot in the worker cache"], 1, "The worker may restart meanwhile."),
("Which method does not block the workflow thread?", ["Workflow.sleep", "Workflow.newTimer", "Thread.sleep", "Promise.get"], 1, "It returns a Promise that can be combined with others."),
("How does an activity learn that the workflow cancelled it?", ["Its thread is interrupted", "From a heartbeat response", "From a query", "It does not"], 1, "Without heartbeats it runs to the end."),
("Why did ActivityTaskStarted appear in the history after ActivityTaskCancelRequested?", ["A server bug", "The server records an activity's start only when it finishes", "The activity started after the cancellation", "The clock was off"], 1, "That way retries produce no events."),
("What happened when workflowExecutionTimeout was exceeded?", ["The workflow got an exception and could clean up", "The server ended it as TimedOut without involving the code", "The workflow restarted", "Nothing"], 1, "That is why business deadlines are expressed with timers."),
("How is the id of an execution started by a schedule built?", ["Randomly", "From the id in the schedule plus the scheduled time", "From the schedule name", "From a sequence number"], 1, "For example report-2026-12-12T13:07:30Z."),
("What does the Skip policy do?", ["Runs everything in parallel", "Skips a run when the previous one is still going", "Terminates the previous one", "Queues everything"], 1, "In the experiment the description showed SkippedOverlap: 2."),
("What does backfill do?", ["Deletes old executions", "Runs the slots of a past range as if the schedule had been running then", "Pauses the schedule", "Changes the time zone"], 1, "Seven runs were created from a one-minute range."),
],
)
