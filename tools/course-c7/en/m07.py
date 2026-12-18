M = dict(
n=7, t="Job Executor, timers and batches", short="Job Executor and timers", track="Java Developer",
intro="How C7 does background work: job acquisition, pool configuration, running in a cluster, retries and incidents, ISO 8601 timers and batch operations.",
lessons=[
("What a job and the Job Executor are", r"""
<p>A <strong>job</strong> is a row in <code>ACT_RU_JOB</code> that means "work to be done in the background". The kinds:</p>
<table>
<thead>
<tr>
<th>Type (<code>TYPE_</code>/handler)</th>
<th>Where it comes from</th>
</tr>
</thead>
<tbody>
<tr>
<td>async continuation (<code>message</code>)</td>
<td><code>asyncBefore</code>/<code>asyncAfter</code></td>
</tr>
<tr>
<td>timer (<code>timer</code>)</td>
<td>timer start/boundary/intermediate event, task listener timeout</td>
</tr>
<tr>
<td>asynchronous events</td>
<td>e.g. asynchronous triggering of signals, compensation</td>
</tr>
<tr>
<td>batch seed / execution / monitor</td>
<td>batch operations (lesson below)</td>
</tr>
<tr>
<td>history cleanup</td>
<td>cleaning up history</td>
</tr>
</tbody>
</table>
<p>Each job has its <strong>job definition</strong> (<code>ACT_RU_JOBDEF</code>), one per model element and type. Through the job definition you can suspend all jobs of a given element (<code>managementService.suspendJobDefinitionById</code>) or override their priority, which is useful operationally ("pause calls to system X, it is down").</p>
<p>The <strong>Job Executor</strong> is a component running in <strong>every</strong> engine instance (if enabled):</p>
<pre><code class="language-text"> ┌──────────── Job Executor (node A) ─────────────┐
 │ Acquisition thread                              │
 │   1. SELECT jobs: DUEDATE_ &lt;= now (or null),    │
 │      not locked or the lock has expired,        │
 │      RETRIES_ &gt; 0, not suspended                │
 │   2. UPDATE LOCK_OWNER_ = 'A', LOCK_EXP_TIME_ =  │
 │      now + lockTime (checked against REV_)      │
 │   3. hand the IDs to the thread pool            │
 │ Thread pool ── execute job ── commit / failure  │
 └─────────────────────────────────────────────────┘
</code></pre>
<p>When acquisition finds nothing, it sleeps (<code>waitTimeInMillis</code>, with a growing interval up to <code>maxWait</code>). When it gets an OLE while locking jobs (another node was faster), it can apply <strong>backoff</strong>.</p>
"""),
("Configuration (Spring Boot)", r"""
<pre><code class="language-yaml">camunda:
  bpm:
    job-execution:
      enabled: true              # false e.g. in tests or on "API only" nodes
      core-pool-size: 3          # 3 by default
      max-pool-size: 10          # 10 by default
      queue-capacity: 3          # 3 by default
      max-jobs-per-acquisition: 3
      wait-time-in-millis: 5000  # pause when there are no jobs
      lock-time-in-millis: 300000  # 5-minute job lock
      backoff-time-in-millis: 0  # &gt;0 enables backoff on acquisition conflicts
      deployment-aware: false
    generic-properties:
      properties:
        jobExecutorAcquireByPriority: true
        jobExecutorPreferTimerJobs: false
        failedJobRetryTimeCycle: R3/PT5M
</code></pre>
<p>Things you need to understand:</p>
<ul>
<li><strong>Throughput = threads × job duration.</strong> A delegate that synchronously waits 30 s for an external API blocks a pool thread. 10 threads → 20 such jobs per minute. That is why long operations are better done as an external task or asynchronously (send + receive).</li>
<li><strong>Lock time</strong>: if a job takes <strong>longer than <code>lockTimeInMillis</code></strong>, the lock expires and another node can pick up the same job → <strong>double execution</strong>. For long jobs, increase the lock time (or shorten the jobs).</li>
<li>The <strong>DB connection pool</strong> needs headroom for the Job Executor threads plus HTTP requests. Too small a pool means jobs wait for a connection and transactions get longer.</li>
<li><strong>Order</strong>: by default there is no guarantee. Use priorities (<code>camunda:jobPriority</code> on an element/process + <code>jobExecutorAcquireByPriority</code>) or <code>jobExecutorAcquireByDueDate</code>.</li>
<li><strong>Turning the Job Executor off on one node</strong> (e.g. <code>enabled: false</code>) is the standard way to separate "API/Tasklist" nodes from "worker" nodes.</li>
</ul>
"""),
("The Job Executor in a cluster", r"""
<p>Because every node has its own Job Executor and coordination happens only through the database:</p>
<ul>
<li><strong>Homogeneous cluster</strong>: all nodes have the same processes and classes. Any node can execute any job. The simplest and most common option.</li>
<li><strong>Heterogeneous cluster</strong>: different nodes have different process applications (e.g. a shared engine). A node must then not take jobs for which it has no classes → the <strong>deployment-aware Job Executor</strong> (<code>jobExecutorDeploymentAware=true</code>): a node takes only jobs from deployments registered locally.</li>
</ul>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The deployment-aware trap</b></div><p>With deployment-aware, a node registers deployments when the application starts. If the new version of the application does not "resume" the old deployments (e.g. no <code>isResumePreviousVersions</code> in <code>processes.xml</code>, or a different deployment <code>name</code>), the jobs of old-version instances <strong>are picked up by nobody</strong>. The process "hangs" without an incident. Diagnosis: jobs with <code>RETRIES_ &gt; 0</code>, <code>DUEDATE_</code> in the past, no <code>LOCK_OWNER_</code>. Manual fix: <code>managementService.registerDeploymentForJobExecutor(deploymentId)</code>.</p></aside>
<p>Other cluster effects:</p>
<ul>
<li>More nodes ≠ linearly more throughput: acquisitions compete for the same rows (OLEs while locking), and the database becomes the bottleneck. Backoff and a sensible <code>max-jobs-per-acquisition</code> help.</li>
<li>A node that died holding locked jobs "keeps" them until the lock expires (by default up to 5 minutes).</li>
</ul>
"""),
("Retries, incidents and operations", r"""
<p>A reminder from module 06: an exception in a job → rollback → <code>RETRIES_ - 1</code> + the exception is stored → when retries run out, an <strong>incident</strong>.</p>
<pre><code class="language-xml">&lt;bpmn:serviceTask id=&quot;CallErp&quot; camunda:asyncBefore=&quot;true&quot; camunda:delegateExpression=&quot;${erpDelegate}&quot;&gt;
  &lt;bpmn:extensionElements&gt;
    &lt;!-- 3 attempts: after 1 min, after 5 min and after 30 min --&gt;
    &lt;camunda:failedJobRetryTimeCycle&gt;PT1M,PT5M,PT30M&lt;/camunda:failedJobRetryTimeCycle&gt;
  &lt;/bpmn:extensionElements&gt;
&lt;/bpmn:serviceTask&gt;
</code></pre>
<p><code>failedJobRetryTimeCycle</code> accepts an ISO 8601 cycle (<code>R5/PT10M</code>) or a comma-separated list of intervals (<code>PT1M,PT5M,PT30M</code>). For an async continuation you set it on the element the job belongs to (for <code>asyncAfter</code>, also on that element).</p>
<p>Operations on incidents (Cockpit or API):</p>
<pre><code class="language-java">managementService.setJobRetries(jobId, 1);                // retry (the incident disappears on the next attempt)
managementService.setJobRetriesAsync(jobIds, 3);          // in bulk, as a batch
managementService.executeJob(jobId);                      // execute now, in the current thread
managementService.setJobDuedate(jobId, newDate);          // move a timer
runtimeService.createIncidentQuery().incidentType(&quot;failedJob&quot;).list();
runtimeService.setAnnotationForIncidentById(incidentId, &quot;Waiting for the ERP fix&quot;);   // since 7.15
</code></pre>
<p>Incident types: <code>failedJob</code>, <code>failedExternalTask</code>, custom ones (<code>execution.createIncident(...)</code>). You can register your own <strong><code>IncidentHandler</code></strong> for incidents (e.g. a notification to Slack/Teams or a ticketing system), a common part of a "production" C7 setup.</p>
<p>An incident in a call activity: Cockpit shows it in the subprocess and propagates it "upwards" (the parent instance has an incident marker in the tree).</p>
"""),
("Timers", r"""
<p>Three kinds of definition (ISO 8601):</p>
<table>
<thead>
<tr>
<th>Definition</th>
<th>Example</th>
<th>Meaning</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>timeDate</code></td>
<td><code>2026-12-24T18:00:00</code></td>
<td>a specific moment</td>
</tr>
<tr>
<td><code>timeDuration</code></td>
<td><code>PT15M</code>, <code>P2D</code>, <code>${slaDuration}</code></td>
<td>time since entering the event</td>
</tr>
<tr>
<td><code>timeCycle</code></td>
<td><code>R3/PT10H</code>, <code>R/P1D</code>, <code>0 0 9 * * ?</code></td>
<td>an ISO cycle (repetitions) or <strong>cron</strong> (Quartz format, with seconds)</td>
</tr>
</tbody>
</table>
<p>Where they are used:</p>
<ul>
<li><strong>Timer start event</strong>: starting a process on a schedule (one job per definition; removed when a new version is deployed, see module 02).</li>
<li><strong>Boundary timer</strong>: interrupting (SLA → escalation, cancel the task) or non-interrupting (a daily reminder: <code>R/P1D</code>).</li>
<li><strong>Intermediate timer</strong>: "wait 3 days".</li>
<li><strong>Task listener timeout</strong>: a reminder without drawing a boundary event.</li>
</ul>
<pre><code class="language-xml">&lt;bpmn:boundaryEvent id=&quot;Reminder&quot; attachedToRef=&quot;Approve&quot; cancelActivity=&quot;false&quot;&gt;
  &lt;bpmn:timerEventDefinition&gt;
    &lt;bpmn:timeCycle&gt;R3/P1D&lt;/bpmn:timeCycle&gt;
  &lt;/bpmn:timerEventDefinition&gt;
&lt;/bpmn:boundaryEvent&gt;
</code></pre>
<p>In practice:</p>
<ul>
<li>A timer is a job with a <code>DUEDATE_</code>. It fires <strong>no earlier</strong> than the due date, and in reality with a delay that depends on acquisition and load.</li>
<li>Expressions in timers are evaluated when the job is created. Changing the variable later does <strong>not</strong> recalculate the timer; you need <code>managementService.setJobDuedate</code> (or, in newer versions, <code>recalculateJobDuedate</code>).</li>
<li>Time zone: the JVM default. Containers in UTC vs a business in Europe/Warsaw → "9:00" timers fire at 10:00 or 11:00. A classic.</li>
<li>Mass timers (e.g. 100,000 instances with a timer at 00:00) mean a Job Executor load peak at midnight.</li>
</ul>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>Timers work similarly (ISO 8601 and cron), but the broker handles them, with no Job Executor and no database polling. There is no counterpart of "job definitions" for suspending; in Operate you work on instances and incidents.</p></aside>
"""),
("Batches: bulk operations", r"""
<p>Operations on many instances (migration, modification, deletion, setting retries, variables, removal time) are run as a <strong>batch</strong>, so as not to do them in one gigantic transaction.</p>
<pre><code class="language-java">Batch batch = runtimeService.deleteProcessInstancesAsync(
    processInstanceIds, null, &quot;Cancelled by an operator&quot;, false, true);
</code></pre>
<p>How a batch is built (<code>ACT_RU_BATCH</code>, <code>ACT_HI_BATCH</code>):</p>
<ol>
<li>The <strong>seed job</strong> creates execution jobs in portions (<code>batchJobsPerSeed</code>, 100 by default).</li>
<li>Each <strong>execution job</strong> processes <code>invocationsPerBatchJob</code> items (1 by default).</li>
<li>The <strong>monitor job</strong> checks for completion and cleans up.</li>
</ol>
<p>A batch is run by the Job Executor, so you can see it in Cockpit (the Batches tab), suspend it, and failed batch jobs become incidents. Typical batches in the life of a project: mass cancellation of instances after a faulty deployment, migrating instances to a new version, setting removal time for old history, mass retries after an external system outage.</p>
"""),
],
quiz=[
("A job runs for 7 minutes, lock-time-in-millis = 300000 (5 min), and the cluster has 3 nodes. What is the risk?", ["No risk: the job is exclusive", "Once the lock expires, another node can pick up the same job and run it in parallel", "The job is cancelled automatically", "The job gets an incident after 5 minutes"], 1, "A job's lock expires after the lock time. The next acquisition treats it as free. The result: double execution, and usually an OLE when one of the attempts commits."),
("A process is stuck without an incident. The job has RETRIES_=3, DUEDATE_ in the past, an empty LOCK_OWNER_, and the Job Executor is deployment-aware. The most likely cause?", ["The database is overloaded", "This process version's deployment is not registered with any Job Executor (e.g. the new application version did not resume the old deployments)", "The timer has the wrong time zone", "The job is exclusive"], 1, "A deployment-aware Job Executor takes only jobs from registered deployments. If old versions are not registered, nobody is interested in their jobs."),
("How do you write \"3 attempts: after 1, 5 and 30 minutes\" for a job?", ["R3/PT1M", "PT1M,PT5M,PT30M in camunda:failedJobRetryTimeCycle", "retries=\"1,5,30\"", "You cannot: C7 only supports a fixed interval"], 1, "failedJobRetryTimeCycle accepts an ISO 8601 cycle or a comma-separated list of intervals."),
("What happens to the expression ${slaDuration} in a timer when you change the slaDuration variable after the timer has been created?", ["The timer recalculates automatically", "Nothing: the due date was computed when the job was created; you have to change it through the API (setJobDuedate / recalculate)", "The timer is removed", "The instance gets an incident"], 1, "The expression is evaluated once, when the timer job is created."),
("Why is a batch made of seed, execution and monitor jobs?", ["It is an EE licence requirement", "To split the operation into many small transactions run by the Job Executor and to track progress", "To run the operation synchronously", "To bypass authorizations"], 1, "The seed creates execution jobs in portions, each processes a few items, and the monitor detects the end. This way bulk operations do not block the database with one transaction."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm07_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
