M = dict(
n=14, t="Operations on instances: modification, migration, versions", short="Operations on instances", track="Operations",
intro="The \"surgical\" tools you reach for in production: instance modification, migration to a new version, restart, suspension, deletion, and a versioning strategy for long-running processes.",
lessons=[
("Process instance modification", r"""
<p>It lets you <strong>move tokens</strong> in a running instance against the model: cancel an activity, start another one, repeat a step.</p>
<pre><code class="language-java">runtimeService.createProcessInstanceModification(processInstanceId)
    .cancelAllForActivity(&quot;CallErp&quot;)                 // remove the token from the step that got stuck
    .startBeforeActivity(&quot;ManualErpBooking&quot;)          // and place it before a manual step
    .setVariable(&quot;erpSkipped&quot;, true)                  // a variable in the new token
    .execute(/* skipCustomListeners */ false, /* skipIoMappings */ false);
</code></pre>
<p>Instructions: <code>startBeforeActivity</code>, <code>startAfterActivity</code>, <code>startTransition</code> (start on a flow), <code>cancelActivityInstance(activityInstanceId)</code> (a specific instance from the tree, module 03), <code>cancelAllForActivity</code>, <code>cancelTransitionInstance</code>. Batch version: <code>createModification(processDefinitionId)...executeAsync()</code>.</p>
<p>Typical cases:</p>
<ul>
<li>an instance is stuck on an incident in a step that cannot be fixed (the system was retired) → move it past that step,</li>
<li>you need to <strong>repeat</strong> a step that "went through" but with a wrong result,</li>
<li>"rescuing" instances after a model bug (e.g. a wrong gateway),</li>
<li>a workaround that keeps the history (the modification is visible in history and in the user operation log).</li>
</ul>
<p>Traps: <code>skipCustomListeners</code>/<code>skipIoMappings</code> decide whether listeners and mappings run; starting in the middle of a subprocess creates the missing scopes (with their variables and event subscriptions); cancelling the last token ends the instance. In Cockpit EE a modification is done by clicking; in CE through the API/REST (<code>POST /process-instance/{id}/modification</code>).</p>
"""),
("Process instance migration", r"""
<p>Moving running instances <strong>from an old definition version to a new one</strong> (or to an entirely different definition).</p>
<pre><code class="language-java">MigrationPlan plan = runtimeService
    .createMigrationPlan(&quot;order-process:7:abc&quot;, &quot;order-process:8:def&quot;)
    .mapEqualActivities()                              // activities with the same IDs
    .mapActivities(&quot;ApproveOld&quot;, &quot;Approve&quot;)            // changed IDs
    .updateEventTriggers()                             // recompute timers/messages from the new version
    .build();

runtimeService.newMigration(plan)
    .processInstanceQuery(runtimeService.createProcessInstanceQuery()
        .processDefinitionId(&quot;order-process:7:abc&quot;))
    .skipCustomListeners()
    .executeAsync();                                   // batch
</code></pre>
<p>Rules and limitations:</p>
<ul>
<li>You map the <strong>activities that hold tokens</strong> (wait states, active scopes). If the old version has a token in an activity with no mapping → the plan is invalid (validated at <code>build()</code>).</li>
<li>Not every change can be migrated (e.g. changing the type to an incompatible one). The validator returns a report. Wrapping an activity in a new subprocess migrated without trouble in the lab (result below).</li>
<li>Variables stay; new variables required by the new version have to be set (in newer versions the plan can set variables: <code>setVariables</code>).</li>
<li>Cockpit EE has a migration wizard with a preview of the mapping.</li>
</ul>
"""),
("Restart, suspension, deletion", r"""
<p><strong>Restarting</strong> completed/cancelled instances (based on history):</p>
<pre><code class="language-java">runtimeService.restartProcessInstances(processDefinitionId)
    .startBeforeActivity(&quot;ReserveStock&quot;)
    .processInstanceIds(ids)
    .initialSetOfVariables()      // the variables from the start, not from the end
    .executeAsync();
</code></pre>
<p>Useful when instances were cancelled by mistake. It requires history (<code>historyLevel</code> at least activity + variables). It creates <strong>new</strong> instances (new IDs).</p>
<p><strong>Suspension</strong>:</p>
<pre><code class="language-java">runtimeService.suspendProcessInstanceById(id);                       // the instance does not move on
repositoryService.suspendProcessDefinitionByKey(&quot;order-process&quot;, true, null); // + its instances
managementService.suspendJobDefinitionByProcessDefinitionKey(&quot;order-process&quot;, true);
</code></pre>
<p>A suspended instance: jobs are not executed, tasks cannot be completed, messages do not correlate (<code>SuspendedEntityInteractionException</code>). Uses: an external system outage, pausing a process during a migration, "freezing" suspicious instances.</p>
<p><strong>Deletion:</strong></p>
<pre><code class="language-java">runtimeService.deleteProcessInstance(id, &quot;Duplicate order&quot;, skipCustomListeners, externallyTerminated);
runtimeService.deleteProcessInstancesAsync(ids, query, reason, skipCustomListeners, skipSubprocesses);
</code></pre>
<p>Deletion runs the <code>end</code> listeners and the <code>delete</code> task listeners (unless <code>skipCustomListeners</code>); when cleaning up you usually do <strong>not</strong> want that (notifications, compensations in listeners).</p>
"""),
("A versioning strategy for long-running processes", r"""
<p>Instances stay on their version, and processes in C7 often live for weeks (loans, leasing, complaints). The strategies:</p>
<ol>
<li><strong>Side-by-side</strong> (the most common): old instances finish on the old version, new ones start on the new version. This requires the code (delegates, beans, variable classes) to be <strong>backward compatible</strong>: the old model version still refers to <code>${oldBean}</code>. Delegates are not removed while instances of old versions are running.</li>
<li><strong>Migrating</strong> all instances with every deployment: clean, but laborious (a migration plan per release, migration tests).</li>
<li><strong>Hybrid</strong>: migrate only for significant changes (e.g. a bug fix in the model), side-by-side for cosmetic ones.</li>
</ol>
<p>Helpful practices:</p>
<ul>
<li><code>versionTag</code> = the application/release version, which makes it easy to tie a model version to the code.</li>
<li>A call activity with <code>calledElementBinding="deployment"</code>: the parent process calls the subprocess from the same deployment (consistent versions).</li>
<li>Monitoring "how many instances are on old versions" (Cockpit shows versions; query by <code>processDefinitionVersion</code>).</li>
<li>Compatibility tests: deploy the old model version in a test against the current code.</li>
</ul>
"""),
("An incident playbook", r"""
<p>A typical incident handling procedure in C7:</p>
<ol>
<li><strong>Cockpit → Incidents</strong> (or a query): type, activity, message, count.</li>
<li>The stack trace (Cockpit: a link next to the incident; API: <code>managementService.getJobExceptionStacktrace(jobId)</code> / <code>externalTaskService.getExternalTaskErrorDetails</code>).</li>
<li>Classification: an external system is down → wait and <strong>retry in bulk</strong> (<code>setJobRetriesAsync</code>); a data error → fix the variable (Cockpit → Variables) and retry; a code bug → hotfix, deploy, retry; a step to skip → <strong>modify</strong> the instance.</li>
<li>With mass incidents, consider <strong>suspending the job definition</strong> of that step so that no further incidents are generated.</li>
<li>An annotation on the incident (since 7.15): who is dealing with it.</li>
</ol>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>Operate offers incident retry, variable editing, instance modification (adding/cancelling/moving tokens), instance migration (since around 8.4, in the API and Operate) and batch operations. Since 8.10 an instance can be suspended and resumed (state SUSPENDED, also in batches), but there is no suspension of job definitions in the C7 sense and no restart from history. Versioning works the same way: instances stay on their version.</p></aside>
"""),
],
quiz=[
("An instance is stuck on an incident in the CallLegacyErp step, and the ERP system has been switched off for good. What do you do to let the instance move on?", ["Set retries to 100", "Modify the instance: cancel the token in CallLegacyErp and start before the next step (or a manual step)", "Delete the instance and start a new one", "Migrate it to the same version"], 1, "Process instance modification is for moving tokens when the model does not foresee a situation."),
("A migration plan fails validation. The most common reason?", ["There is an activity with a token in the old version that has no mapping to an activity in the new one", "The new version has more user tasks", "The instances have variables", "The plan has to run synchronously"], 0, "Migration requires a mapping for every activity that can hold tokens (wait states, scopes)."),
("What does the side-by-side strategy mean?", ["Two engines running in parallel", "Old instances finish on the old model version and new ones start on the new version; the code has to be backward compatible", "Migrating all instances on deployment", "Deploying BPMN and DMN together"], 1, "This is C7's default behaviour. The trap: removing a bean used by an old model version."),
("Why is skipCustomListeners=true often set when deleting instances in bulk?", ["Because it speeds up the SQL queries", "Because otherwise the end/delete listeners run, for example sending notifications or calling external systems", "Because listeners block deletion", "Because EE requires it"], 1, "Deleting an instance runs the end listeners. When cleaning up, that is rarely what you want."),
("How does restarting an instance differ from modifying one?", ["It does not", "A restart creates new instances based on the history of completed/cancelled ones; a modification changes a running instance", "Restart only works in EE", "A modification creates a new instance ID"], 1, "A restart works on historical data and gives a new ID; a modification works in place."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm14_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
