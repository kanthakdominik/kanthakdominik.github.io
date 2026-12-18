M = dict(
n=18, t="From production: typical problems and their fixes", short="Typical problems", track="Operations",
intro="A set of realistic \"symptom → diagnosis → cause → fix\" stories. Each case shows how the mechanisms from the earlier modules behave in a running system.",
lessons=[
("What a typical C7 project looked like", r"""
<p>Before we get to the failures, here is what a project built on C7 usually looks like:</p>
<ul>
<li><strong>Stack</strong>: Spring Boot + embedded C7 (7.15–7.22), PostgreSQL/Oracle/MSSQL, Cockpit exposed from one application, a custom task frontend (React/Angular) over REST, sometimes Tasklist for the back office.</li>
<li><strong>Team</strong>: an analyst/BA models in the Modeler, a developer "brings the model to life" (element IDs, delegates, variables), and the model is reviewed in PRs like code (an XML diff can be painful, hence agreed element IDs such as <code>Task_ApproveInvoice</code> rather than <code>Activity_0x8f3</code>).</li>
<li><strong>Conventions</strong>: names of variables, element IDs and messages, delegates as beans with <code>delegateExpression</code>, <code>asyncBefore</code> before integrations, <code>historyTimeToLive</code> in every model, model tests with camunda-bpm-assert in CI, a coverage report.</li>
<li><strong>Releases</strong>: the new BPMN version ships together with the application; a "side-by-side or migration" decision for every release that changes a model; a backward compatibility checklist (we do not remove beans used by old versions).</li>
<li><strong>Operations</strong>: the on-call person watches Cockpit (incidents), Grafana (overdue jobs, incidents) and alerts from an <code>IncidentHandler</code>; typical actions are bulk retries, fixing a variable, instance modification.</li>
<li><strong>Upgrades</strong>: once or twice a year, minor after minor, with the scripts tested on a copy of production.</li>
</ul>
"""),
("Case 1: OptimisticLockingException after parallel integrations", r"""
<p><strong>Symptom:</strong> after adding a parallel call to three systems (parallel gateway → 3 × external task → join), workers now and then get an HTTP 500 on <code>complete</code>, and <code>OptimisticLockingException</code> appears in the logs. Some instances have incidents, some "hang" on one of the tasks.</p>
<p><strong>Diagnosis:</strong> two or three workers finish their tasks almost at the same time. Each <code>complete</code> synchronously performs the move to the parallel join, which updates the same parent execution. The losing transaction gets an OLE; the worker does not retry <code>complete</code>, so the task returns to the pool only after the lock duration expires and is executed <strong>again</strong> (a double call to the external system).</p>
<p><strong>Fix:</strong> <code>asyncBefore</code> on the joining gateway (the Job Executor performs the join with automatic retry; <code>complete</code> ends with saving a job) + retrying <code>complete</code> in the client on OLE + idempotent calls.</p>
<p><strong>Lesson:</strong> every join after parallel branches that are completed from outside needs a save point.</p>
"""),
("Case 2: \"The process is stuck and there are no incidents\"", r"""
<p><strong>Symptom:</strong> instances do not move on from a step with <code>asyncBefore</code>, Cockpit shows no incidents, and the jobs exist.</p>
<p><strong>Diagnosis (a query on <code>ACT_RU_JOB</code>):</strong></p>
<table>
<thead>
<tr>
<th>What you see</th>
<th>What it means</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>RETRIES_ &gt; 0</code>, <code>DUEDATE_</code> in the future</td>
<td>the job is waiting for its time (a retry with backoff, or a timer)</td>
</tr>
<tr>
<td><code>LOCK_OWNER_</code> set, <code>LOCK_EXP_TIME_</code> in the future</td>
<td>someone is executing it, or the node died and the lock will expire</td>
</tr>
<tr>
<td><code>SUSPENSION_STATE_ = 2</code></td>
<td>the job/definition/instance is suspended</td>
</tr>
<tr>
<td>everything OK, no lock</td>
<td>the Job Executor is not picking it up: it is off (<code>enabled: false</code> on all pods!), deployment-aware without the deployment registered, or the pool is exhausted/its threads are stuck</td>
</tr>
</tbody>
</table>
<p><strong>The most common causes in practice:</strong> a configuration with the Job Executor turned off copied to every environment; deployment-aware plus a new application version without <code>isResumePreviousVersions</code>; all pool threads blocked by delegates waiting on an unresponsive API (no HTTP timeouts!).</p>
<p><strong>Lesson:</strong> monitor the number of overdue jobs and the age of the oldest one, not just incidents. Set timeouts in the delegates' HTTP clients.</p>
"""),
("Case 3: incidents after deploying a new version", r"""
<p><strong>Symptom:</strong> after a deployment, hundreds of incidents in Cockpit: <code>Unknown property used in expression: ${legacyScoringDelegate}. Cause: Cannot resolve identifier 'legacyScoringDelegate'</code>.</p>
<p><strong>Cause:</strong> the new application version removed a bean because "the new process version does not use it". But thousands of instances of previous versions are still running and reach the step that calls it.</p>
<p><strong>Fix:</strong> restore the bean (hotfix) and retry the incidents in bulk. Long term: migrate the old instances, or keep the beans until the old versions die out; a CI test of "old model versions against the current code".</p>
<p>A variant: a rolling update on Kubernetes, where the <strong>old</strong> pods do not know the beans of the <strong>new</strong> model version (module 16).</p>
"""),
("Case 4: lost messages and races", r"""
<p><strong>Symptom:</strong> about 0.5% of orders "hang" at <em>Waiting for payment confirmation</em>, even though the payment system confirmed the payment (the event is in its logs).</p>
<p><strong>Diagnosis:</strong> the Kafka consumer used <code>correlateAll()</code> (no exception with 0 matches). The payment system answered within tens of milliseconds, before the process transaction that sent the request and created the subscription had committed. The message hit a void and was silently lost.</p>
<p><strong>Fix:</strong> <code>correlate()</code> with handling of <code>MismatchingMessageCorrelationException</code> (retry with backoff, then a DLQ), sending the request after the commit (outbox), and a boundary timer on the wait that asks for the status again (a safety net).</p>
<p><strong>Lesson:</strong> in C7 messages are not buffered, so every asynchronous integration needs the race and duplicates thought through.</p>
"""),
("Case 5: the database grows and everything slows down", r"""
<p><strong>Symptom:</strong> after two years the database is several hundred GB, Tasklist takes several seconds to load, nightly backups no longer fit in their window, and a schema upgrade takes hours.</p>
<p><strong>Diagnosis:</strong> <code>historyLevel=full</code> (the starter default), no <code>historyTimeToLive</code> (not required before 7.20), large JSON objects in variables modified in many steps (every change in <code>ACT_HI_DETAIL</code> + <code>ACT_GE_BYTEARRAY</code>), incident stack traces.</p>
<p><strong>Fix (in several stages):</strong> TTLs in the models and history cleanup enabled in a nightly window; a <code>setRemovalTimeToHistoricProcessInstances</code> batch for the old data; dropping to <code>audit</code> (or a custom level); refactoring variables into references; only then <code>VACUUM</code>/table rebuilds on the DBA side.</p>
<p><strong>Lesson:</strong> history is part of the architecture, not a default setting. A TTL from day one.</p>
"""),
("Case 6: transactions, deadlocks and timeouts", r"""
<p><strong>Symptom A (MSSQL):</strong> occasional deadlocks in the engine logs under heavy traffic (<code>Transaction (Process ID ...) was deadlocked</code>).
<strong>Cause:</strong> the database without <code>READ_COMMITTED_SNAPSHOT ON</code>. <strong>Fix:</strong> enable snapshot isolation (required by Camunda for MSSQL).</p>
<p><strong>Symptom B:</strong> users click "Complete task" and wait 40 seconds, sometimes they get an error and the task "refuses to close".
<strong>Cause:</strong> three synchronous integrations after the user task without async; <code>complete</code> runs them in the request thread, and an error in any of them rolls the complete back.
<strong>Fix:</strong> <code>asyncAfter</code> on the user task (or <code>asyncBefore</code> on the first integration).</p>
<p><strong>Symptom C:</strong> an <code>UnexpectedRollbackException</code> in a service that "catches all exceptions".
<strong>Cause:</strong> an exception from an engine command marked the Spring transaction as rollback-only (module 06). <strong>Fix:</strong> correlate in a separate transaction (<code>REQUIRES_NEW</code>) or check the condition before the call.</p>
<p><strong>Symptom D:</strong> a parallel multi-instance over 10,000 items ends in a transaction timeout and huge memory use.
<strong>Fix:</strong> <code>asyncBefore</code> on the inner activity, splitting into chunks (batching in the model), and asking whether this is work for a process at all rather than for a batch job in the application.</p>
"""),
("Case 7: variables, classes and time zones", r"""
<p><strong>Serialisation:</strong> after a package refactoring of the <code>CreditApplication</code> class, old instances throw <code>ClassNotFoundException</code>/Jackson errors on every variable read; Cockpit shows raw JSON and the delegates fail. Fix: restore the class under its old name (an adapter) or migrate the variable data; long term, keep IDs in the process instead of objects.</p>
<p><strong>String too long:</strong> after an API response format change, the <code>responseBody</code> variable exceeded the column limit, giving a <code>ProcessEngineException</code> on save and incidents. Fix: a transient variable or <code>objectValue</code>/<code>json</code>, and ideally not keeping the whole response at all.</p>
<p><strong>Time zone:</strong> after moving to Kubernetes (containers in UTC), "9:00" reminders arrive at 10:00/11:00. The timer <code>0 0 9 * * ?</code> is computed in the JVM's zone. Fix: <code>-Duser.timezone=Europe/Warsaw</code> or explicit dates in expressions.</p>
<p><strong>Instances ending quietly:</strong> a delegate threw a <code>BpmnError</code> with a code that no event caught, and instances ended without a trace of the error (an uncaught BpmnError ends the path). Fix: <code>enableExceptionsAfterUnhandledBpmnError=true</code> and a review of error codes in the models.</p>
"""),
("Case 8: security and access", r"""
<ul>
<li><strong>An open <code>/engine-rest</code></strong> on a test environment exposed to the internet: someone deployed a process with a script task. Fix: REST authentication, authorizations, restricted scripts, network controls.</li>
<li><strong>Random logouts from Cockpit</strong> after moving to 3 replicas: no sticky sessions. Fix: session affinity in the Ingress.</li>
<li><strong>Tasks nobody can see</strong>: the candidate group <code>Accounting</code> in the model vs <code>accounting</code> in LDAP/Keycloak (letter case), or no <code>READ</code> authorization on the filter. Fix: a naming convention for groups and a model test that checks candidates.</li>
<li><strong>SSO with Entra ID</strong>: moving from Keycloak to Entra required a new source of groups (Entra does not hand out groups the way LDAP does): a custom identity provider, or mapping groups from the token into the <code>setAuthentication</code> context.</li>
</ul>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The common pattern</b></div><p>In all these cases the diagnosis goes the same way: the symptom (Cockpit, logs, a user report) → the state in the database and logs (<code>ACT_RU_JOB</code>, incidents, stack trace) → the C7 mechanism behind it → a change to the model, the configuration or the code.</p></aside>
"""),
],
quiz=[
("Cockpit shows no incidents, but instances do not leave a step with asyncBefore. What do you check first?", ["The frontend logs", "The rows in ACT_RU_JOB: RETRIES_, DUEDATE_, LOCK_OWNER_/LOCK_EXP_TIME_, SUSPENSION_STATE_, and whether the Job Executor is on and acquiring jobs", "The ACT_RE_PROCDEF table", "User permissions"], 1, "The job's state tells you whether it is waiting for its time, locked, suspended, or simply not being picked up by anyone."),
("After a deployment, \"Cannot resolve identifier 'legacyScoringDelegate'\" incidents appeared. What is most likely?", ["A bean used by old model versions, which still have active instances, was removed", "The database has no indexes", "The Job Executor is off", "The message was not buffered"], 0, "Side-by-side requires backward-compatible code. Removing beans is a typical mistake."),
("0.5% of Kafka messages \"disappear\", and the consumer uses correlateAll(). Why is it the wrong tool?", ["Because it is slow", "Because with no subscription (a race) it throws no exception, so the message is silently lost", "Because it does not pass variables", "Because it only works with signals"], 1, "correlateAll accepts 0 matches. When you expect exactly one instance, use correlate() and handle the exception."),
("Users wait tens of seconds for a task to close. The simplest fix in the model?", ["Change the assignee to a group", "asyncAfter on the user task (or asyncBefore on the first integration after it)", "historyLevel=none", "Suspend the definition"], 1, "complete runs the following steps synchronously. A save point separates the user's click from the integrations."),
("A cron timer 0 0 9 * * ? fires at 10:00 after the application moved into containers. Why?", ["A mistake in the cron", "The timer is computed in the JVM's time zone, and the container runs in UTC", "The Job Executor has an hour's delay", "The database is in another zone"], 1, "The engine uses the JVM's default zone. You have to set it explicitly or use dates with a zone."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm18_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
