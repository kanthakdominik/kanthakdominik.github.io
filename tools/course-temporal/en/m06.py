import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm06_code.py'))
code = C['code']

M = dict(
n=6, t="Activities", short="Activities", track="Programming model",
intro="Activities are where the real work happens and where real failures occur. This module covers the four timeouts, the retry policy, non-retryable errors, heartbeats with resumable work, idempotency, asynchronous completion and local activities. We checked every behaviour on the server, including killing a worker in the middle of an activity.",
lessons=[
("Four timeouts", r"""
<p>The server cannot see what a worker is doing. It only knows when it scheduled an activity, when a worker picked it up and whether a result arrived. Timeouts are the only way for the server to notice that something went wrong: the worker died, the network dropped, or an external system hung the call.</p>
<table>
<thead><tr><th>Timeout</th><th>What it measures</th><th>When exceeded</th></tr></thead>
<tbody>
<tr><td><code>startToCloseTimeout</code></td><td>The duration of one attempt, from pickup by a worker to the result</td><td>The attempt fails and is retried</td></tr>
<tr><td><code>scheduleToCloseTimeout</code></td><td>The whole time from scheduling to result, with all attempts and backoffs</td><td>The activity fails with no further attempts</td></tr>
<tr><td><code>scheduleToStartTimeout</code></td><td>Time spent waiting in the queue before some worker picks the task up</td><td>The activity fails without retries</td></tr>
<tr><td><code>heartbeatTimeout</code></td><td>The longest gap between two heartbeats during an attempt</td><td>The attempt fails and is retried</td></tr>
</tbody>
</table>
<p>As module 4 showed, you must set at least <code>startToCloseTimeout</code> or <code>scheduleToCloseTimeout</code>. In practice you almost always set <code>startToCloseTimeout</code> slightly longer than the longest reasonable run, because it is what detects a dead worker. Without it the only limit would be <code>scheduleToCloseTimeout</code>, and a hung attempt would last until then.</p>
""" + code('java', C['OPTS']) + r"""
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Limit the attempt, not the business</b></div><p>Set <code>startToCloseTimeout</code> from the technical duration of the call, for example 30 seconds for an API call. If the business process has a deadline, say a payment must go through within an hour, express it with <code>scheduleToCloseTimeout</code> or a timer in the workflow, not with a long limit on a single attempt.</p></aside>
<p><code>scheduleToStartTimeout</code> is rarely used. It helps when a task goes to the queue of one specific machine and after a while it is better to route it elsewhere (module 15). On an ordinary queue, a long wait simply means too few workers, and a retry would not help, because it would land in the same queue.</p>
"""),
("Retries", r"""
<p>Every activity has a retry policy, even if you do not set one. The default retries forever, starting with a 1 second backoff and doubling it up to 100 seconds. For our experiment we set a 2 second backoff, a coefficient of 2 and at most three attempts, and the <code>reserve</code> activity pretends to be a payment gateway that answers 503 twice:</p>
""" + code('java', C['FLAKY']) + code('text', C['RETRY_LOG']) + r"""
<table>
<thead><tr><th>Option</th><th>Default</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td><code>initialInterval</code></td><td>1 s</td><td>Backoff before the first retry</td></tr>
<tr><td><code>backoffCoefficient</code></td><td>2.0</td><td>Multiplier applied to the backoff on every further attempt</td></tr>
<tr><td><code>maximumInterval</code></td><td>100 × initialInterval</td><td>Upper bound of the backoff</td></tr>
<tr><td><code>maximumAttempts</code></td><td>0, meaning unlimited</td><td>Total number of attempts, including the first</td></tr>
<tr><td><code>doNotRetry</code></td><td>empty list</td><td>Error types that are not retried</td></tr>
</tbody>
</table>
<p>Activity retries are handled by the server, not by workflow code. The workflow does not know anything failed until the attempts run out. While it waits, the activity's state is visible in the execution description, including the attempt number, the time of the next one and the last failure:</p>
""" + code('text', C['PENDING']) + r"""
<p>Interestingly, failed attempts do not go into the history. Six seconds passed between scheduling at 12:53:23 and the start at 12:53:29, that is backoffs of 2 and 4 seconds, yet the history holds only one start event, carrying the attempt number and the last failure:</p>
""" + code('text', C['RETRY_HIST']) + r"""
<p>This way an activity retried every few minutes for a week does not bloat the history with thousands of events. The price is that once it completes the history has no full list of errors; if you need them, log them in the activity itself.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>Retries instead of an incident</b></div><p>In Camunda 7 a job tries three times by default and then raises an incident that someone has to resolve by hand. In Temporal there is no attempt limit by default, so the equivalent of an incident is an activity that has been waiting for its next attempt for an hour with a visible <code>LastFailure</code>. Once the external system is fixed, the next attempt simply succeeds, with no operator action.</p></aside>
"""),
("Non-retryable errors", r"""
<p>Not every error is worth retrying. A declined card, a missing customer or invalid data will not fix themselves in a few seconds. Such errors are marked non-retryable in one of two ways:</p>
""" + code('java', C['NONRETRY']) + r"""
<p>The error type is the second argument of <code>ApplicationFailure</code>, and for plain Java exceptions it is the fully qualified class name. On the workflow side every final activity error arrives as an <code>ActivityFailure</code>, with the actual reason in <code>getCause()</code>:</p>
""" + code('java', C['CATCH']) + code('text', C['CATCH_OUT']) + r"""
<p>The output shows two roads to the same exception in the workflow. The <code>charge</code> activity ran once, because the error was non-retryable, and the history recorded <code>RETRY_STATE_NON_RETRYABLE_FAILURE</code>. The <code>refundLegacy</code> activity used all three attempts and ended with <code>RETRY_STATE_MAXIMUM_ATTEMPTS_REACHED</code>. The <code>retryState</code> field tells the workflow why the activity gave up.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>A caught activity error does not end the workflow</b></div><p>If the workflow catches <code>ActivityFailure</code>, it decides what happens next: it can compensate earlier steps, try another path or rethrow. An uncaught <code>ActivityFailure</code> ends the workflow as <em>Failed</em>. Module 10 covers error handling patterns, including the saga.</p></aside>
"""),
("Heartbeats and resuming work", r"""
<p>A long activity, such as importing thousands of rows, has a problem with <code>startToCloseTimeout</code>. If you set it to an hour, a dead worker is detected only after an hour. Heartbeats solve this: the activity reports every now and then that it is alive, and the server ends the attempt when reports stop arriving for longer than <code>heartbeatTimeout</code>. A heartbeat can carry details that the next attempt reads, so it can continue instead of starting from zero.</p>
""" + code('java', C['HB']) + r"""
<p>The experiment: import ten rows at a second per row, kill the worker after about three seconds, then start a second worker.</p>
""" + code('text', C['HB_RUN']) + r"""
<ol>
<li>The first worker imported rows 1, 2 and 3, calling heartbeat after each, and then died.</li>
<li>After 3 seconds without a heartbeat the server failed the attempt with <code>TIMEOUT_TYPE_HEARTBEAT</code> and scheduled a second one. The last recorded details were <code>[1]</code>, not <code>[3]</code>.</li>
<li>The second worker read 1 and started from row 2. So rows 2 and 3 were imported twice.</li>
</ol>
<p>Why did the server know only about row 1? The SDK does not send every <code>heartbeat</code> call right away. It sends the first immediately and then collects the rest and sends them at most every so often, at an interval derived from <code>heartbeatTimeout</code> (the bounds are set with the worker options <code>setDefaultHeartbeatThrottleInterval</code> and <code>setMaxHeartbeatThrottleInterval</code>). Rows 2 and 3 were waiting in the buffer when the process died.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>Heartbeat details are a hint, not exact state</b></div><p>The next attempt gets the last details that reached the server, not the last ones sent from code. Work past that point may be repeated, so every step has to be idempotent, giving the same effect when repeated. Heartbeats shorten the repetition, but they do not eliminate it.</p></aside>
<p>Heartbeats have a second job: they are the channel through which a worker learns that the activity was cancelled. When the workflow cancels an activity, the next <code>heartbeat</code> call throws <code>ActivityCanceledException</code>. An activity without heartbeats never learns about the cancellation and keeps working to the end.</p>
"""),
("Idempotency", r"""
<p>Temporal guarantees that, from the workflow's point of view, an activity succeeds at most once, but not that its code runs only once. A worker may make the call to the payment gateway and die before sending the result to the server. After the timeout the server retries the attempt and the gateway gets a second request. This is at-least-once semantics, and it applies to every system of this kind, BPMN engines included.</p>
<p>The answer is an idempotency key that the external system recognizes on a repeat. A good key is the pair of workflow id and activity id, because it stays the same for all attempts of the same activity. You can see it in the log from lesson 2:</p>
""" + code('text', C['RETRY_LOG']) + r"""
<table>
<thead><tr><th>Value from <code>ActivityInfo</code></th><th>Stable across attempts?</th><th>Use</th></tr></thead>
<tbody>
<tr><td><code>getWorkflowId()</code> + <code>getActivityId()</code></td><td>Yes</td><td>Idempotency key for external APIs (an <code>Idempotency-Key</code> header, a unique key in a database)</td></tr>
<tr><td><code>getAttempt()</code></td><td>No, it grows with each attempt</td><td>Logging, a different strategy on later attempts</td></tr>
<tr><td><code>getTaskToken()</code></td><td>No, but it points to a specific activity</td><td>Asynchronous completion (lesson 6)</td></tr>
</tbody>
</table>
<p>When the external system has no idempotency keys, the activity can check on its own whether the operation already happened, for example by looking up a payment by order number before creating a new one. Splitting work into smaller activities also helps: the smaller the step, the less has to be repeated.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Every activity with a side effect must tolerate a repeat</b></div><p>Assume every activity runs more than once and design it so the second run does no harm. This is not a rare edge case but the everyday reality of deployments and worker restarts.</p></aside>
"""),
("Asynchronous completion", r"""
<p>Sometimes an activity's result is not produced in the worker but somewhere else: in another system that will answer with a callback, or by a person who approves a request. The activity can then return from its method without completing the activity itself, and someone else delivers the result later.</p>
""" + code('java', C['ASYNC']) + code('text', C['ASYNC_RUN']) + r"""
<p>After the method returns, the activity is still <em>Started</em>. The task token, 149 bytes in our case, uniquely identifies this activity and is enough to complete it from any process connected to the server. Instead of the token you can use the pair of workflow id and activity id, as the CLI call shows.</p>
<table>
<thead><tr><th>For</th><th>Asynchronous completion</th><th>Signal to the workflow (module 7)</th></tr></thead>
<tbody>
<tr><td>Who waits</td><td>An activity with timeouts and retries</td><td>Workflow code, for example <code>Workflow.await</code></td></tr>
<tr><td>Time limit</td><td>The activity's <code>startToCloseTimeout</code>, optionally heartbeats</td><td>Any timer in the workflow</td></tr>
<tr><td>Typical case</td><td>Integration with a system that answers with a callback</td><td>A human decision, a business event, several possible answers</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>The timeout still applies</b></div><p>An activity waiting to be completed from outside is subject to <code>startToCloseTimeout</code>. In the example we set 3 days. If nobody completes it in that time, the attempt fails, and the retry calls the method again and produces a new token, so the old one stops working. For human tasks a signal is usually a better fit.</p></aside>
"""),
("Local activities", r"""
<p>Every regular activity costs three events in the history and at least two round trips to the server: the task goes to a queue, a worker picks it up, the result comes back. For very short operations, such as reading a price from a local cache, that overhead exceeds the work itself. A local activity runs in the same worker as the workflow, without a queue, and its result goes into the history as a single marker.</p>
""" + code('java', C['LOCAL']) + code('text', C['LOCAL_HIST']) + r"""
<p>The whole workflow fit into six events, and the activity's result was stored in a <code>MarkerRecorded</code> event named <code>LocalActivity</code>, together with its arguments and type. On replay the worker reads the result from the marker and does not run the activity again.</p>
<table>
<thead><tr><th></th><th>Regular activity</th><th>Local activity</th></tr></thead>
<tbody>
<tr><td>Where it runs</td><td>On any worker polling the activity queue</td><td>In the same process as the workflow task</td></tr>
<tr><td>History</td><td>Three events</td><td>One marker</td></tr>
<tr><td>Heartbeats, asynchronous completion, routing to other queues</td><td>Yes</td><td>No</td></tr>
<tr><td>Reasonable duration</td><td>Any</td><td>Seconds, retries included</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>A local activity is an optimization, not the default</b></div><p>A local activity keeps the workflow task open until it finishes, and its result reaches the server only together with the task's result. If the worker dies along the way, all the work since the start of the task is repeated. Use it only for short, cheap and idempotent operations, and when in doubt pick a regular activity.</p></aside>
"""),
],
quiz=[
("Which timeout detects a dead worker during a single attempt?", ["scheduleToStartTimeout", "startToCloseTimeout (or heartbeatTimeout)", "None", "workflowRunTimeout"], 1, "That is why startToCloseTimeout is almost always set."),
("What is the default number of activity attempts?", ["3", "Unlimited", "1", "10"], 1, "maximumAttempts = 0 means retrying forever."),
("How many ActivityTaskStarted events did the history record for an activity that succeeded on the third try?", ["Three", "One, with attempt=3 and the last failure", "Zero", "Six"], 1, "Failed attempts do not go into the history."),
("How do you mark an error non-retryable without changing the activity code?", ["You cannot", "Put its type in RetryOptions.setDoNotRetry on the workflow side", "Set scheduleToStartTimeout", "Catch it in the worker"], 1, "The other way is ApplicationFailure.newNonRetryableFailure in the activity."),
("Which exception does the workflow get when an activity finally fails?", ["ApplicationFailure", "ActivityFailure with the cause in getCause()", "RuntimeException", "TimeoutException"], 1, "The retryState field says why the activity gave up."),
("Why did the second import attempt start from row 2 rather than 4?", ["An SDK bug", "Only the first heartbeat reached the server, because the SDK collects later ones and sends them periodically", "Heartbeats work only every other row", "The worker saved the wrong number"], 1, "That is why work after the last checkpoint must be idempotent."),
("What makes a good idempotency key for an activity?", ["The attempt number", "The workflow id and activity id", "The current time", "A random UUID inside the activity"], 1, "They stay the same for all attempts of the same activity."),
("What does ctx.doNotCompleteOnReturn() do?", ["Cancels the activity", "Makes returning from the method not complete the activity, so someone else delivers the result later", "Disables retries", "Turns the activity into a local one"], 1, "The result arrives through ActivityCompletionClient or the CLI."),
("What does a local activity's result look like in the history?", ["Three events as usual", "A single MarkerRecorded event", "It is not recorded", "A separate workflow"], 1, "On replay the worker reads the result from the marker."),
],
)
