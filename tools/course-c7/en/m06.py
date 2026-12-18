M = dict(
n=6, t="Transactions, wait states and async continuations", short="Transactions and async", track="Java Developer",
intro="The most important module of the course. How the engine sets transaction boundaries, what is rolled back on an exception, when to use asyncBefore/asyncAfter, how C7 integrates with Spring transactions and where OptimisticLockingException comes from.",
lessons=[
("The execution model: up to the next wait state", r"""
<p>The C7 engine executes a process <strong>synchronously, in the thread that called it</strong>, until it reaches a <strong>wait state</strong>. Then it ends the command: it flushes the changes to the database and commits the transaction.</p>
<pre><code class="language-text">REST /start ──► [start] ─► [Service A] ─► [Service B] ─► [User Task] ── commit ──► HTTP response
                └──────────────── one transaction, one thread ─────────────────┘
</code></pre>
<p><strong>Wait states</strong> in C7:</p>
<ul>
<li>user task, receive task,</li>
<li>intermediate catch events: message, timer, signal, conditional,</li>
<li>event-based gateway,</li>
<li>a service task of type <strong>external</strong> (it waits for a worker),</li>
<li>an <strong>async continuation</strong> (<code>asyncBefore</code>/<code>asyncAfter</code>), an artificial wait state,</li>
<li>a call activity only indirectly (if the subprocess reaches a wait state).</li>
</ul>
<p>These are <strong>not</strong> wait states: a service task with a JavaDelegate, a script task, a business rule task (DMN), a send task, XOR/AND/OR gateways (apart from a join waiting for missing tokens), a manual task.</p>
<p>The consequence: if Service B throws an exception, <strong>the whole transaction rolls back</strong>. The process instance never comes into existence (there was no commit), and the caller gets an exception (in REST: HTTP 500). The result of Service A (writes to the Camunda database) also disappears. If Service A called an external API, the engine cannot undo that.</p>
<p>The same happens after a user task is completed (<code>taskService.complete</code>): the engine runs the next steps in the request thread up to the next wait state. The user who clicked waits, and an error in the next service task means that <strong>the task cannot be completed</strong> (the complete is rolled back and the user sees an error in Tasklist).</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>In short</b></div><p>The C7 engine moves from wait state to wait state in one transaction. An exception rolls back to the last saved state. If an integration error should not reach the user or undo what has already succeeded, you put a save point there with an async continuation.</p></aside>
"""),
("asyncBefore and asyncAfter", r"""
<p>An async continuation splits execution into <strong>two transactions</strong>: the current one ends by saving a <strong>job</strong> (<code>ACT_RU_JOB</code>), and the Job Executor picks up the rest in a separate thread and a separate transaction.</p>
<pre><code class="language-text">                       asyncBefore on B
[A] ─► ‖ job ‖ ─► [B] ─► [C] ─► [User Task]
└ tx1 (request thread) ┘  └──── tx2 (Job Executor thread) ────┘
</code></pre>
<ul>
<li><strong><code>asyncBefore</code></strong>: a save point <strong>before</strong> entering the activity. On retry the job runs the activity again (together with the start listeners).</li>
<li><strong><code>asyncAfter</code></strong>: a save point <strong>after</strong> the activity completes. If the next part fails, the retry starts from leaving this activity, so <strong>the activity is not repeated</strong>.</li>
<li><strong><code>exclusive</code></strong> (<code>true</code> by default): jobs of the same process instance are not executed concurrently (the Job Executor runs them one after another). Turning <code>exclusive</code> off on parallel branches is asking for OptimisticLockingException.</li>
<li>Async can be set on almost any element: activities, gateways, events, the start event (an <strong>asynchronous start</strong>: <code>startProcessInstance</code> returns right after the instance is created), the multi-instance body.</li>
</ul>
<p>What happens when a job throws an exception:</p>
<ol>
<li>The job's transaction is rolled back, so the process state returns to the moment before the job.</li>
<li>In a separate transaction the engine decrements the job's <code>RETRIES_</code>, stores the message and stack trace (<code>EXCEPTION_MSG_</code>, <code>EXCEPTION_STACK_ID_</code>) and releases the lock.</li>
<li>By default there are 3 attempts; the strategy is changed with <code>camunda:failedJobRetryTimeCycle</code> (e.g. <code>R5/PT10M</code>: 5 attempts every 10 minutes) or the global <code>failedJobRetryTimeCycle</code> in the engine configuration.</li>
<li>When the attempts run out (<code>RETRIES_ = 0</code>) an <strong>incident</strong> (<code>failedJob</code>) is created and shown in Cockpit. The instance stays put until someone sets the retries (Cockpit "Retry", <code>managementService.setJobRetries</code>).</li>
</ol>
"""),
("Where to put save points", r"""
<p>This is one of the most important design decisions in C7. The rules Camunda gives in its <em>best practices</em>, and that teams apply:</p>
<ol>
<li><strong>Before calling an external system</strong> (<code>asyncBefore</code> on a service task doing HTTP/SOAP/queueing): an integration error does not reach the user or the API caller, it becomes a retry/incident.</li>
<li><strong>After a non-idempotent operation</strong> (<code>asyncAfter</code>), for example after sending an email or a payment; if the next step fails, the retry does not send the email again.</li>
<li><strong>Before joining parallel branches</strong> or after a split: it separates the branches into separate jobs (concurrency plus error isolation).</li>
<li><strong>On the start event</strong> or the first activity, when the process is started from an API/queue: a quick response and no "hanging" call.</li>
<li><strong>On the inner activity of a multi-instance</strong> with large collections.</li>
<li><strong>After a user task</strong> (<code>asyncAfter</code>), if the following steps are heavy: the user in Tasklist does not wait and does not see technical errors.</li>
<li><strong>On a timer/event that ends a long wait</strong>: usually not needed, since catch events are wait states anyway.</li>
</ol>
<p>The cost of async: every save point means an extra job write, its pickup by the Job Executor and an extra transaction, which adds a delay of milliseconds to seconds (depending on the acquisition <code>waitTimeInMillis</code>) and database load. "Async everywhere" slows the system down and clogs <code>ACT_RU_JOB</code>.</p>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>There is no asyncBefore/asyncAfter. <strong>Every service task is a wait state</strong>: the broker writes a job, the worker executes it and sends back a complete. So C8 behaves as if every service task had async: you cannot "glue" several steps into one transaction, and you cannot save a business entity atomically with moving the process forward. Hence the emphasis in C8 on <strong>idempotent workers</strong>.</p></aside>
"""),
("Integration with Spring transactions", r"""
<p>In an embedded engine with Spring (<code>SpringProcessEngineConfiguration</code>, which the starter configures automatically), the engine uses <strong>the same <code>PlatformTransactionManager</code> and <code>DataSource</code></strong> as the application.</p>
<pre><code class="language-java">@Service
@RequiredArgsConstructor
class OrderService {
  private final OrderRepository orders;
  private final RuntimeService runtimeService;

  @Transactional
  public void placeOrder(Order o) {
    orders.save(o);                                       // JPA
    runtimeService.startProcessInstanceByKey(&quot;order-process&quot;, o.getId());
    // both writes in ONE transaction: either both or neither
  }
}
</code></pre>
<p>What follows from this:</p>
<ul>
<li>Engine commands <strong>join</strong> an existing transaction (REQUIRED propagation). If there is none, the engine opens its own.</li>
<li>A delegate that saves an entity through JPA (same database and DataSource) does so <strong>atomically</strong> with moving the process forward. This is a unique feature of C7; C8 does not have it.</li>
<li>The condition: the Camunda database and the domain database are the same database (different schemas are fine; different databases require JTA/XA).</li>
<li>A shared engine on an application server uses JTA (<code>JtaProcessEngineConfiguration</code>).</li>
</ul>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Rollback-only and UnexpectedRollbackException</b></div><p>If an exception escapes from an engine command called inside your <code>@Transactional</code> method, Spring marks the transaction as <em>rollback-only</em>. Catching the exception and "carrying on" ends with an <code>UnexpectedRollbackException</code> on commit. A typical case: <code>try { runtimeService.correlateMessage(...) } catch (MismatchingMessageCorrelationException e) { log... }</code> in the same transaction as an entity save; the entity is not saved anyway.</p></aside>
"""),
("Optimistic locking and OptimisticLockingException", r"""
<p>C7 does not use pessimistic locks on process data. Every row has <code>REV_</code>, and an update looks like this:</p>
<pre><code class="language-sql">UPDATE ACT_RU_EXECUTION SET REV_ = 6, ... WHERE ID_ = ? AND REV_ = 5
</code></pre>
<p>If another transaction has bumped <code>REV_</code> in the meantime, the update changes 0 rows and the engine throws an <strong><code>OptimisticLockingException</code></strong>; the whole transaction is rolled back.</p>
<p>Typical scenarios:</p>
<ol>
<li><strong>Joining parallel branches</strong>: two branches finish at the same time in different transactions (e.g. two external tasks completed in parallel over REST, two non-exclusive jobs, two message correlations). Both try to update the parent execution at the parallel gateway, and one gets an OLE.</li>
<li><strong>Concurrent message correlation</strong> to the same instance.</li>
<li><strong>A user completes a task just as a timer boundary event fires</strong> (both transactions touch the same scope).</li>
<li><strong>Writing the same variable</strong> from two threads.</li>
</ol>
<p>How to deal with it:</p>
<ul>
<li><strong>For jobs</strong>, an OLE is normal and harmless: the job is rolled back and executed again. Camunda's recommendation: <code>asyncBefore</code> on the joining gateway (or <code>asyncAfter</code> on the branches) plus exclusive jobs, so that the join happens in a job and not in the worker's/client's thread.</li>
<li><strong>For API calls from outside</strong> (completing an external task, correlation), the client gets an error (REST 500 with type <code>OptimisticLockingException</code>) and <strong>has to retry</strong>. That is why, for joins after external tasks, you put async on the gateway: completing the task ends with saving a job, and the Job Executor performs the join.</li>
<li>Do not turn off <code>exclusive</code> without a reason.</li>
<li>OLEs from the Job Executor in the logs are noise; what matters is whether incidents are created.</li>
</ul>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Pessimistic vs optimistic</b></div><p>In the database context, it is worth telling the two apart: optimistic locking (a row version, conflict detected on write, retry) vs pessimistic (<code>SELECT ... FOR UPDATE</code>, a lock from the moment of reading). C7 uses optimistic locking for process data, and job acquisition uses an update of <code>LOCK_OWNER_</code>/<code>LOCK_EXP_TIME_</code> checked against <code>REV_</code>.</p></aside>
"""),
],
quiz=[
("Process: start → Service A (writes to the domain database through JPA, same DataSource) → Service B (exception) → user task. No async. The client started it over REST. What is left in the database?", ["A process instance stuck at Service B with an incident", "The write from Service A, without a process instance", "Nothing: everything is rolled back and the client gets an error", "An instance at the user task"], 2, "Everything happened in one transaction (a shared transaction manager). The exception rolls back both the instance and the JPA write from A."),
("A service task sends an email (non-idempotent), and the next step often fails. Where do you put async so that a retry does not send the email again?", ["asyncBefore on the email task", "asyncAfter on the email task", "asyncBefore on the start event", "Nowhere: a retry never repeats anything"], 1, "asyncAfter saves the state after the activity completes. A retry of the next step starts from that point without sending again."),
("What does camunda:exclusive=\"true\" (the default) mean on an async continuation?", ["Only one cluster node in history may execute the job", "Jobs of the same process instance are not executed concurrently", "The job has the highest priority", "The job has no retries"], 1, "Exclusive jobs of the same instance are executed sequentially; this is the main mechanism for avoiding OLEs between jobs of one instance."),
("Two external tasks in parallel branches are completed by workers in the same millisecond, followed by a parallel join without async. What can happen?", ["Nothing, the engine synchronises the branches in memory", "One of the complete calls gets an OptimisticLockingException and has to be retried", "Both tasks are completed twice", "An incident is created"], 1, "Both transactions try to update the parent execution at the join. Async on the gateway moves the join into a job (with automatic retry), and the complete ends with saving the job."),
("Which C7 feature has no counterpart in C8?", ["Job retries", "Incidents", "Saving a business entity and moving the process forward atomically in one database transaction", "Timers"], 2, "In C7 a delegate runs in the engine's transaction (a shared DataSource). In C8 the worker and the broker are separate systems, so you need idempotency or an outbox."),
("A @Transactional method catches a MismatchingMessageCorrelationException from runtimeService.correlateMessage and goes on to save an entity. What do you see?", ["The entity is saved correctly", "An UnexpectedRollbackException on commit: the transaction was marked rollback-only", "A deadlock", "The engine ignores the exception"], 1, "An exception from an engine command marks the Spring transaction as rollback-only. Catching it does not undo that mark."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm06_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
