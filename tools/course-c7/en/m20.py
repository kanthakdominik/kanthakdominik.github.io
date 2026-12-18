M = dict(
n=20, t="Review: cheat sheet, glossary and final exam", short="Review and exam", track="Review",
intro="One page with the most important things for a quick refresher, a glossary of C7 terms and a final exam covering the whole course.",
lessons=[
("Cheat sheet: 25 things you need to know", r"""
<ol>
<li>C7 = a Java <strong>library</strong> + a relational database; stateless nodes, a cluster through a shared database.</li>
<li>Execution is <strong>synchronous up to a wait state</strong>, in one transaction; an exception = rollback to the last save point.</li>
<li><strong>Wait states</strong>: user/receive task, catch events, event-based gateway, external task, async continuation.</li>
<li><strong><code>asyncBefore</code></strong> before integrations, <strong><code>asyncAfter</code></strong> after non-idempotent operations; <code>exclusive=true</code> serialises an instance's jobs.</li>
<li><strong>A shared transaction with Spring</strong>: a delegate can save an entity and move the process forward atomically.</li>
<li><strong>Optimistic locking</strong> (<code>REV_</code>) → <code>OptimisticLockingException</code> on parallel joins and correlations; async on the join.</li>
<li><strong>Job Executor</strong>: acquisition from <code>ACT_RU_JOB</code>, a 5-minute lock, pool 3/10/3; deployment-aware in heterogeneous clusters.</li>
<li><strong>Retry</strong>: 3 attempts by default, <code>failedJobRetryTimeCycle</code> (<code>R5/PT10M</code> or <code>PT1M,PT5M</code>), then an <strong>incident</strong>.</li>
<li><strong>External task</strong>: fetchAndLock, lockDuration, long polling, retries set by the worker, at-least-once; <code>complete</code> runs the rest of the process synchronously.</li>
<li><strong>Delegates</strong>: <code>class</code> (a new instance per execution), <code>delegateExpression</code> (a bean, a singleton, stateless), <code>expression</code>, <code>external</code>.</li>
<li><strong>Listeners</strong>: execution (start/end/take), task (create/assignment/update/complete/delete/timeout).</li>
<li><strong>Variables</strong>: scope and propagation, <code>setVariableLocal</code>, input/output isolates the scope, transient variables.</li>
<li><strong>Serialisation</strong>: JSON through Spin; Java serialisation off since 7.9 (the block applies to REST; the Java API still stores the JAVA format, module 5); watch out for class changes and size; a ~4,000-character limit for strings.</li>
<li><strong>JUEL</strong> in the model (<code>${}</code>), with access to beans; DMN with FEEL (feel-scala since 7.13).</li>
<li><strong>Correlation</strong>: <code>correlate()</code> = exactly one match; <strong>no buffering</strong>; the send/receive race; <code>correlateAll()</code> loses messages silently.</li>
<li><strong>BpmnError</strong> = business, no rollback; an exception = technical, rollback/retry/incident; an uncaught BpmnError quietly ends the path.</li>
<li><strong>Compensation</strong> undoes completed steps that have a handler in reverse order, one after another (in C8 in parallel): SAGA in BPMN; transaction subprocess + cancel only in C7.</li>
<li><strong>Versioning</strong>: instances stay on their version; side-by-side vs <strong>migration</strong> (MigrationPlan); a new deployment removes the old version's timer start jobs.</li>
<li><strong>Instance modification</strong> to move tokens; <strong>restart</strong> from history; <strong>suspension</strong>.</li>
<li><strong>History</strong>: none/activity/audit/full (starter: full); <strong>TTL required since 7.20</strong>; removal-time-based cleanup in a time window.</li>
<li><strong>Database</strong>: READ COMMITTED; MSSQL <code>READ_COMMITTED_SNAPSHOT ON</code>; upgrades with scripts, minor after minor; Liquibase since 7.16.</li>
<li><strong>REST <code>/engine-rest</code> has no authentication by default</strong>; authorizations off by default; the webapps use an HTTP session (sticky sessions).</li>
<li><strong>Tests</strong>: an in-memory engine, <code>@Deployment</code>, camunda-bpm-assert (<code>isWaitingAt</code>, <code>execute(job())</code>, <code>complete(task())</code>), mocks, coverage.</li>
<li><strong>Extensions</strong>: <code>ProcessEnginePlugin</code>, <code>BpmnParseListener</code>, <code>IncidentHandler</code>, <code>HistoryEventHandler</code>, Spring's eventing bridge.</li>
<li><strong>Lifecycle</strong>: last minor 7.24 (Oct 2025), CE end of life, EE until Apr 2030 → migration to C8 (drain out, Data Migrator, OpenRewrite).</li>
</ol>
"""),
("Glossary", r"""
<table>
<thead>
<tr>
<th>Term</th>
<th>Meaning</th>
</tr>
</thead>
<tbody>
<tr>
<td><strong>Process engine</strong></td>
<td>the C7 process engine (<code>ProcessEngine</code>)</td>
</tr>
<tr>
<td><strong>Process definition</strong></td>
<td>a deployed, versioned process definition (<code>key:version:id</code>)</td>
</tr>
<tr>
<td><strong>Deployment</strong></td>
<td>a bundle of resources (BPMN/DMN/forms) deployed together</td>
</tr>
<tr>
<td><strong>Process instance</strong></td>
<td>an execution of a definition; the root of the execution tree</td>
</tr>
<tr>
<td><strong>Execution</strong></td>
<td>a "path of execution" in the tree (concurrent, scope)</td>
</tr>
<tr>
<td><strong>Activity instance</strong></td>
<td>a logical instance of an activity (the tree used for modification/Cockpit)</td>
</tr>
<tr>
<td><strong>Wait state</strong></td>
<td>a point where the engine saves state and ends the transaction</td>
</tr>
<tr>
<td><strong>Async continuation</strong></td>
<td>an artificial wait state (<code>asyncBefore/After</code>) implemented with a job</td>
</tr>
<tr>
<td><strong>Job / Job definition</strong></td>
<td>background work (<code>ACT_RU_JOB</code>) / its definition per element</td>
</tr>
<tr>
<td><strong>Job Executor</strong></td>
<td>the thread pool that acquires and executes jobs</td>
</tr>
<tr>
<td><strong>Incident</strong></td>
<td>"a problem that needs a human" (e.g. a job with no retries left)</td>
</tr>
<tr>
<td><strong>External task</strong></td>
<td>a task to be fetched by an external worker (topic)</td>
</tr>
<tr>
<td><strong>Event subscription</strong></td>
<td>a message/signal/conditional/compensate subscription</td>
</tr>
<tr>
<td><strong>Business key</strong></td>
<td>the domain identifier of an instance</td>
</tr>
<tr>
<td><strong>Process application</strong></td>
<td>an application with processes (<code>@ProcessApplication</code>, <code>processes.xml</code>)</td>
</tr>
<tr>
<td><strong>Embedded / shared / remote engine</strong></td>
<td>an engine inside the application / on a server / reached over REST</td>
</tr>
<tr>
<td><strong>Camunda Run</strong></td>
<td>a ready-made distribution: engine + REST + webapps (its image left Docker Hub in 2026, module 16)</td>
</tr>
<tr>
<td><strong>Spin</strong></td>
<td>a library for JSON/XML (serialisation, expressions)</td>
</tr>
<tr>
<td><strong>JUEL / FEEL</strong></td>
<td>expression languages: the C7 BPMN model / DMN (and all of C8)</td>
</tr>
<tr>
<td><strong>History level / TTL / removal time</strong></td>
<td>how much history, for how long, when to delete it</td>
</tr>
<tr>
<td><strong>Batch</strong></td>
<td>a bulk operation (seed, execution, monitor jobs)</td>
</tr>
<tr>
<td><strong>Migration plan</strong></td>
<td>the activity mapping for migrating instances</td>
</tr>
<tr>
<td><strong>Tenant</strong></td>
<td>data isolation within one engine</td>
</tr>
<tr>
<td><strong>Cockpit / Tasklist / Admin / Optimize</strong></td>
<td>monitoring / tasks / users and permissions / analytics</td>
</tr>
</tbody>
</table>
"""),
],
quiz=[
("A REST client starts a process with three synchronous service tasks before a user task, and the response takes 20 s. What do you change in the model?", ["historyLevel=none", "asyncBefore on the start event or the first service task, so the start returns once the instance is saved", "Replace the user task with a receive task", "Turn on authorizations"], 1, "An async continuation separates the API call from the heavy steps, which the Job Executor then runs."),
("Which set consists of wait states in C7?", ["A service task with a JavaDelegate, a script task, XOR", "User task, receive task, timer catch event, external task", "Business rule task, send task, manual task", "Parallel gateway fork, call activity, script task"], 1, "JavaDelegates, scripts, DMN, send and manual tasks run synchronously without saving state."),
("A singleton bean used through delegateExpression keeps state in a field. What is the problem?", ["Races between threads (Job Executor, HTTP requests): the singleton is shared", "The bean is serialised into a variable", "The engine creates a copy of the bean per instance", "No problem"], 0, "delegateExpression uses the bean from the Spring context, usually a singleton. State in fields is a concurrency bug."),
("What does RETRIES_ = 0 in ACT_RU_JOB mean?", ["The job ran successfully", "The job has used up its attempts: there is an incident and the instance is waiting for intervention", "The job is suspended", "The job is waiting for a timer"], 1, "A failedJob incident is created when retries drop to 0. The fix: set retries after removing the cause."),
("Instances of versions 5 and 6 are running in parallel. You remove a bean used only in version 5. What happens?", ["Version 5 instances automatically move to 6", "Version 5 instances get incidents (the expression cannot be resolved) when they reach that step", "Nothing", "The deployment of version 6 fails"], 1, "Side-by-side requires backward-compatible code until the old instances die out or are migrated."),
("A response message arrives before the process has committed the transaction with the subscription. Which solution will NOT help?", ["Retrying correlation on the consumer side", "Sending the request after the commit (outbox / afterCommit)", "Replacing correlate() with correlateAll()", "A boundary timer that checks the status again"], 2, "correlateAll simply does not throw an exception, so the message is lost silently."),
("Two external tasks in parallel branches are completed at the same time. How do you limit OLEs on the workers' side?", ["Set exclusive=false", "asyncBefore on the joining gateway (the join runs in a job with automatic retry)", "Turn history off", "Increase lockDuration"], 1, "A save point on the join means that complete ends with saving a job, and the conflict is resolved by the Job Executor's retry."),
("How many attempts does the Job Executor make by default for a failed job?", ["1", "3", "5", "infinitely many"], 1, "3 by default, then an incident. failedJobRetryTimeCycle changes the strategy."),
("Which operation creates new instances based on historical data?", ["Modification", "Migration", "Restart", "Suspension"], 2, "A restart recreates completed/cancelled instances from history, with new IDs."),
("Which expression language is the default in DMN tables since 7.13?", ["JUEL", "FEEL (feel-scala)", "Groovy", "JavaScript"], 1, "The same FEEL library is used in C8."),
("Where is every change of a variable stored with historyLevel=full?", ["ACT_RU_VARIABLE", "ACT_HI_VARINST", "ACT_HI_DETAIL", "ACT_GE_PROPERTY"], 2, "ACT_HI_DETAIL grows quickly with frequent changes to large variables."),
("What is required on SQL Server so that C7 does not produce deadlocks?", ["Partitioning", "READ_COMMITTED_SNAPSHOT ON", "SERIALIZABLE", "Disabling indexes"], 1, "A requirement from the supported environments documentation."),
("On the first failure, an external task worker sees task.getRetries() equal to…", ["null: the worker decides the number of attempts itself", "3", "0", "1"], 0, "In C7 an external task's retries are set by the worker on the first handleFailure."),
("Where does JUEL appear in C7, and what is its counterpart in C8?", ["FEEL everywhere", "JUEL in flow conditions, assignee, delegateExpression and mappings; in C8, FEEL with the = prefix", "JUEL only in DMN", "C8 uses JUEL"], 1, "JUEL is the language of the BPMN model in C7; FEEL is used in C7's DMN and all of C8."),
("Which mechanism adds listeners \"globally\" to all processes?", ["camunda:properties", "A BpmnParseListener in a ProcessEnginePlugin (or the eventing bridge in Spring Boot)", "IncidentHandler", "TenantIdProvider"], 1, "A parse listener modifies the model at deployment; the eventing bridge publishes engine events as Spring events."),
("After upgrading to 7.20, new deployments are rejected. What do you add to the models?", ["camunda:historyTimeToLive", "camunda:versionTag", "camunda:asyncBefore", "camunda:candidateStarterGroups"], 0, "Since 7.20 enforceHistoryTimeToLive is on by default."),
("Which C7 deployment model is closest to C8?", ["Shared engine", "A central engine (e.g. Run) + external task workers", "Embedded with JavaDelegate", "An engine with H2"], 1, "Logic outside the engine, communication through an API, workers on topics: like job workers in C8."),
("What does an uncaught BpmnError do in C8?", ["Quietly ends the path", "Creates an incident", "Rolls back the transaction", "Restarts the instance"], 1, "This is one of the behavioural differences: C7 ends the path by default, C8 creates an incident."),
("When does support for Camunda 7 Enterprise Edition end?", ["Oct 2025", "Apr 2027", "Apr 2030", "Never"], 2, "CE: end of life October 2025 (7.24). EE: patches and support until April 2030."),
("Which migration tool rewrites Java code (delegates, API calls) for C8?", ["Data Migrator", "Diagram Converter", "OpenRewrite recipes (code conversion)", "Optimize"], 2, "The Diagram Converter deals with models, the Data Migrator with instance and history data, and OpenRewrite with code."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm20_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
