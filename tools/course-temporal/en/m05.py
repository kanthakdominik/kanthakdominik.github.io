import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm05_code.py'))
code = C['code']

M = dict(
n=5, t="Determinism and replay", short="Determinism", track="Programming model",
intro="Temporal's most important rule from the inside: the worker replays workflow code from the history, so that code must make the same decisions every time. On a live server we kill a worker halfway through an execution and watch the replay, a silent bug caused by a random UUID, a NonDeterministicException after a code change, and the deadlock detector.",
lessons=[
("Commands and events", r"""
<p>In module 4 we saw that workflow code does not run activities itself. It sends commands to the server, and the server records their effects as events in the history. This pair, commands sent by the code and events recorded by the server, is the key to the whole programming model.</p>
<table>
<thead><tr><th>Workflow code calls</th><th>Worker sends the command</th><th>The history gets</th></tr></thead>
<tbody>
<tr><td><code>activities.fetch(...)</code></td><td><code>ScheduleActivityTask</code></td><td><code>ActivityTaskScheduled</code>, then <code>ActivityTaskCompleted</code> with the result</td></tr>
<tr><td><code>Workflow.sleep(...)</code></td><td><code>StartTimer</code></td><td><code>TimerStarted</code>, then <code>TimerFired</code></td></tr>
<tr><td>Starting a child workflow</td><td><code>StartChildWorkflowExecution</code></td><td><code>StartChildWorkflowExecutionInitiated</code> and the rest</td></tr>
<tr><td><code>Workflow.sideEffect(...)</code></td><td><code>RecordMarker</code></td><td><code>MarkerRecorded</code> with the value</td></tr>
<tr><td><code>return</code> from the workflow method</td><td><code>CompleteWorkflowExecution</code></td><td><code>WorkflowExecutionCompleted</code></td></tr>
</tbody>
</table>
<p>When the worker has the execution in its cache, it simply continues the code from where it was waiting. When it does not, because the worker restarted, the execution was evicted from the cache or it landed on another machine, the worker runs the workflow method from the beginning and walks through the history. It compares every command the code produces with the next event. If they match, it does not send the command again; it hands the code the result recorded in the history. Only when the history runs out does the code start sending new commands for real.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>The same code with the same history must produce the same commands in the same order</b></div><p>That is the whole definition of determinism in Temporal. The code may compute whatever it likes and keep any variables, but every decision that affects commands must depend only on the input and on results recorded in the history.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>A BPMN engine stores the token position, Temporal stores the history</b></div><p>After a restart, Camunda or Flowable read from the database which element the token is on and what the variables are, and they do not re-run anything that already happened. Temporal does not store a position in the code, because Java code has nothing like an element id. Instead it replays the path to that point. The price of this difference is the determinism requirement, which BPMN does not have.</p></aside>
"""),
("Replay live", r"""
<p>To see replay, we need a workflow that starts on one worker and finishes on another. The workflow below calls the activity <code>fetch</code>, sleeps for 8 seconds and calls <code>render</code>. Along the way it prints whether it is replaying, plus two random ids that we come back to in the next lesson.</p>
""" + code('java', C['V1']) + r"""
<p>The experiment has three steps.</p>
<ol>
<li>We start the workflow and the first worker. The worker runs <code>fetch</code>, reaches <code>Workflow.sleep</code> and sends the timer command.</li>
<li>Before the timer fires, we kill the worker process. On the server the workflow waits for its timer and knows nothing about the worker being gone.</li>
<li>We start a second worker, a new process with an empty cache. When the timer fires, the server gives it a workflow task together with the whole history.</li>
</ol>
""" + code('text', C['RUN1']) + code('text', C['RUN2']) + r"""
<p>The second worker ran the <code>build</code> method from its first line, as the <code>WF start</code> message with <code>replaying=true</code> shows. It did not run the <code>fetch</code> activity again, though: its log has no <code>ACT fetch</code> line, because the command matched the event in the history and the result came from there. Once it reached the end of the history, the code stopped replaying (<code>replaying=false</code>) and only then actually scheduled <code>render</code>.</p>
<p>The history shows one more detail. The first worker registered its own "sticky" queue for this execution, so that later tasks would go to it while it had the execution in memory. So the server sent the task after the timer there:</p>
""" + code('text', C['STICKY']) + r"""
<p>Nobody picked up the task from the dead worker's queue, so after 5 seconds the server recorded a <code>WorkflowTaskTimedOut</code> of type <code>SCHEDULE_TO_START</code> and moved the task to the normal <code>reports</code> queue, where the second worker was waiting. This is a normal mechanism and needs no action, but it explains where such events and delays of a few seconds come from after worker restarts.</p>
"""),
("A silent bug: randomness and time", r"""
<p>Back to the two ids from the previous lesson. <code>token</code> came from <code>UUID.randomUUID()</code>, and <code>safe</code> from <code>Workflow.randomUUID()</code>. Let us compare their values in both processes:</p>
<table>
<thead><tr><th></th><th>Worker 1</th><th>Worker 2 (replay)</th></tr></thead>
<tbody>
<tr><td><code>token</code> from <code>UUID.randomUUID()</code></td><td><code>4f2b3eca</code></td><td><code>f905e93a</code></td></tr>
<tr><td><code>safe</code> from <code>Workflow.randomUUID()</code></td><td><code>43631bec</code></td><td><code>43631bec</code></td></tr>
</tbody>
</table>
<p>The plain <code>UUID.randomUUID()</code> gave a different value on replay, and the <code>render</code> activity received a token that never existed during the first run. No error appeared, because activity arguments are not checked during replay; the execution simply completed successfully with different data than the author intended. The version with <code>Workflow.randomUUID()</code> is deterministic: the generator is seeded so that it yields the same values on every replay.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>Non-determinism does not always end in an exception</b></div><p>The SDK detects only mismatched commands: a different activity type, a different order, a timer instead of an activity. When only values change, the code carries on with wrong data. Such bugs show up rarely, because they need a replay, and they are very hard to track down later.</p></aside>
<p>That is why workflow code uses the counterparts from the <code>Workflow</code> class instead of the usual Java tools:</p>
<table>
<thead><tr><th>Do not use in a workflow</th><th>Use instead</th><th>Why</th></tr></thead>
<tbody>
<tr><td><code>System.currentTimeMillis()</code>, <code>Instant.now()</code></td><td><code>Workflow.currentTimeMillis()</code></td><td>Returns the workflow task time recorded in the history, the same on replay</td></tr>
<tr><td><code>UUID.randomUUID()</code>, <code>new Random()</code></td><td><code>Workflow.randomUUID()</code>, <code>Workflow.newRandom()</code></td><td>Deterministically seeded generators</td></tr>
<tr><td><code>Thread.sleep()</code></td><td><code>Workflow.sleep()</code></td><td>A durable timer on the server instead of blocking a thread</td></tr>
<tr><td><code>new Thread()</code>, <code>ExecutorService</code>, <code>CompletableFuture</code></td><td><code>Async.function()</code>, <code>Promise</code></td><td>Workflow threads are switched by the SDK in a fixed order</td></tr>
<tr><td>HTTP, database, files, environment variables</td><td>An activity or <code>Workflow.sideEffect()</code></td><td>The result goes into the history and is read from it on replay</td></tr>
<tr><td>Mutable static fields, singletons holding configuration</td><td>Workflow input or an activity</td><td>They may have a different value in another process or after a deployment</td></tr>
</tbody>
</table>
"""),
("Changing code: NonDeterministicException", r"""
<p>The second, more common source of non-determinism is changing the code while executions started with the old version are in flight. Suppose someone added an audit activity at the start of the workflow and deployed the new version while our workflow was sleeping on its timer:</p>
""" + code('java', C['V2']) + code('text', C['NDE']) + r"""
<p>At its first command the new code wants to schedule the <code>Audit</code> activity, while position 5 in the history holds a scheduled <code>Fetch</code> activity. The SDK cannot reconcile these two realities: it does not know whether the audit should run now, or what to do with the <code>Fetch</code> result. So it raises <code>NonDeterministicException</code>, and the server records <code>WorkflowTaskFailed</code>.</p>
""" + code('text', C['NDE_HIST']) + r"""
<p>Just as with the missing timeout in module 4, the workflow does not fail. It stays <em>Running</em> and the worker retries the task. Rolling back to the old code is enough for the execution to move on. This is deliberate: a bad deployment does not destroy running processes.</p>
<table>
<thead><tr><th>Change to workflow code</th><th>Safe for running executions?</th></tr></thead>
<tbody>
<tr><td>Adding, removing or reordering an activity, timer or child workflow before the point where the execution is waiting</td><td>No, it causes <code>NonDeterministicException</code></td></tr>
<tr><td>Changing an activity type (for example renaming a method without <code>@ActivityMethod</code>)</td><td>No</td></tr>
<tr><td>Changing activity arguments or options</td><td>No exception, but old executions compute something different on replay than on their first run</td></tr>
<tr><td>Changing an activity implementation</td><td>Yes, activities are not replayed</td></tr>
<tr><td>Changing logic past the point where every running execution is waiting</td><td>Yes, but that is hard to guarantee</td></tr>
</tbody>
</table>
<p>The proper ways to make such changes, <code>Workflow.getVersion</code> and Worker Versioning, are the subject of module 11, and catching the problem automatically by replaying recorded histories in a test is part of module 12.</p>
"""),
("Workflow threads and the deadlock detector", r"""
<p>Workflow code runs in special threads managed by the SDK. Within one execution only one of them runs at any moment, and switching happens only when the code yields, that is when it waits for an activity result, a timer, a <code>Promise</code> or <code>Workflow.await</code>. Thanks to this, even code with several parallel branches runs in the same order on every replay.</p>
<p>The consequence is that you must not block a workflow thread. The SDK enforces this with a deadlock detector: if a workflow thread does not yield for more than a second, the workflow task fails.</p>
""" + code('java', C['BLOCK']) + code('text', C['BLOCK_LOG']) + r"""
<p>Long computations, synchronous HTTP calls or waiting on a lock from <code>java.util.concurrent</code> have the same effect. During local work the debugger often triggers it too: stopping at a breakpoint in workflow code for more than a second produces the same error. That is why, when debugging, you set the environment variable <code>TEMPORAL_DEBUG=true</code>, which turns the detector off; the limit can also be changed with the worker option <code>setDefaultDeadlockDetectionTimeout</code>.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Workflow code only decides, activities do the work</b></div><p>Move everything that takes time, blocks or touches the outside world into activities. Workflow code should finish each task in milliseconds: read the results, make a decision and hand back commands.</p></aside>
"""),
("Logs and side effects", r"""
<p>Replay means that every line of workflow code may run many times. We saw this for <code>System.out.println</code> in lesson 2: the second worker printed the <code>WF start</code> message again. In a real application this leads to duplicated log entries after every restart or cache eviction.</p>
<p>The logger from <code>Workflow.getLogger</code> is replay-aware. In our experiment the first worker wrote the line <code>WF logger: start q4</code>, and the second one, which went through the same code in replay mode, did not write it at all. So in workflow code you always log with this logger.</p>
<p>When workflow code needs a single value from outside the history and writing a separate activity for it would be overkill, there are two methods for that:</p>
""" + code('java', C['SIDE']) + r"""
<table>
<thead><tr><th>Method</th><th>How it works</th><th>When</th></tr></thead>
<tbody>
<tr><td><code>Workflow.sideEffect</code></td><td>On the first run computes the value and stores it in a <code>MarkerRecorded</code> event; on replay only reads it from the history</td><td>A short, local operation that cannot fail, such as reading an environment variable</td></tr>
<tr><td><code>Workflow.mutableSideEffect</code></td><td>Computes the value on every pass but records a marker only when the value has changed</td><td>A value that may change during the workflow's lifetime, such as a limit from configuration</td></tr>
<tr><td>Activity</td><td>Full retries, timeouts, a separate worker</td><td>Anything that can fail or takes longer</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b><code>sideEffect</code> is not a cheaper activity</b></div><p>The function in <code>sideEffect</code> runs in the workflow thread, so it is subject to the deadlock detector and has no retries. An exception in it fails the workflow task. Always use an activity for network calls.</p></aside>
"""),
],
quiz=[
("What does a worker do with an execution that is not in its cache?", ["Starts the workflow over with a new history", "Runs the workflow method from the beginning and replays it from the history", "Downloads the stored variable state from the server", "Raises an error"], 1, "Activity results then come from the history."),
("Why did the second worker not run the fetch activity again?", ["Because the activity was cached", "Because the command matched the event in the history and the result was read from it", "Because fetch has no timeout", "Because the server blocked the repetition"], 1, "New commands are sent only after the history runs out."),
("Where does a WorkflowTaskTimedOut of type SCHEDULE_TO_START come from after a worker restart?", ["A bug in the code", "The task went to the dead worker's sticky queue and after a few seconds the server moved it to the normal queue", "A missing activity timeout", "A server crash"], 1, "It is a normal mechanism that needs no intervention."),
("What happened to the value of UUID.randomUUID() on replay?", ["It stayed the same", "It changed, and the execution completed without an error but with different data", "A NonDeterministicException was raised", "The worker hung"], 1, "Activity arguments are not compared with the history."),
("Which method returns the current time in workflow code?", ["System.currentTimeMillis()", "Workflow.currentTimeMillis()", "Instant.now()", "new Date()"], 1, "It returns the time recorded in the history."),
("What happened to the workflow after deploying code with a new activity at the start?", ["It ended as Failed", "The workflow task failed with NonDeterministicException and the workflow stayed Running", "It ran the new activity and moved on", "It started over"], 1, "Rolling back lets it move on."),
("After how long without yielding does the SDK consider a workflow thread deadlocked?", ["100 ms", "More than 1 second", "10 seconds", "Never"], 1, "It then raises PotentialDeadlockException."),
("Why should workflow code use the logger from Workflow.getLogger?", ["It is faster", "It does not log during replay, so entries are not duplicated", "It stores logs in the history", "The server requires it"], 1, "System.out printed the message again on the second worker."),
],
)
