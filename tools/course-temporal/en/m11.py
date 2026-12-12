import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm11_code.py'))
code = C['code']

M = dict(
n=11, t="Versioning", short="Versioning", track="Change and testing",
intro="How to change workflow code while executions started with the old version are still running. Two roads: patches in code with Workflow.getVersion, which let one codebase serve old and new executions, and Worker Versioning, where the server routes each execution to workers of the version it started on. We tried both on the server with two code versions running at once.",
lessons=[
("The problem and three solutions", r"""
<p>Module 5 showed what happens when you deploy code that produces different commands on replay than the ones in the history: a <code>NonDeterministicException</code> and a workflow stuck on a failed task. In a system where workflows run for days or months, almost every deployment meets running executions, so you need to know how to change code safely.</p>
<table>
<thead><tr><th>Solution</th><th>How it works</th><th>When</th></tr></thead>
<tbody>
<tr><td>A <code>Workflow.getVersion</code> patch</td><td>One codebase with two paths; a marker in the history says which to take</td><td>Long-lived workflows, individual changes, no infrastructure for multiple versions</td></tr>
<tr><td>Worker Versioning</td><td>Several worker versions at once; the server routes each execution to its version</td><td>Frequent deployments, short and medium workflows, changes without patches</td></tr>
<tr><td>A new workflow type</td><td>A new class under a new name; old executions finish on the old one</td><td>A change so large that it is effectively a different process</td></tr>
</tbody>
</table>
<p>There is also a fourth, simplest option: wait until all old executions finish and only then deploy the change. For workflows that last seconds it can be enough, but with continuous deployment and processes that last weeks it is practically impossible.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>A definition version instead of a code version</b></div><p>In Camunda every model deployment creates a new definition version, and running instances stay on their version until you migrate them. That corresponds to Worker Versioning with pinning. <code>getVersion</code> patches have no BPMN equivalent, because the engine does not replay code; it reads the token position.</p></aside>
"""),
("Patching with Workflow.getVersion", r"""
<p>The change: a fraud check is added after the payment. Version one is already deployed and has running executions:</p>
""" + code('java', C['V1']) + code('java', C['V2']) + r"""
<p><code>Workflow.getVersion(changeId, minSupported, maxSupported)</code> behaves differently on first execution and on replay.</p>
<ol>
<li>When the code reaches this point for the first time, the method records a marker in the history with the change id and version <code>maxSupported</code>, here 1, and returns 1.</li>
<li>When replaying an execution that has this marker, it returns the recorded value.</li>
<li>When replaying an execution that passed this point before the patch was deployed and has no marker, it returns <code>DEFAULT_VERSION</code>, that is -1, and the code takes the old path.</li>
</ol>
""" + code('text', C['PATCH_RUN']) + r"""
<p>Execution <code>o-old</code> took the payment on version one and woke up after its timer on version two. On replay <code>getVersion</code> found no marker and returned -1, so the code did not schedule the fraud check and the commands matched the history. Execution <code>o-new</code> started on version two, got a marker with version 1 and ran the check. One codebase handled both cases without any <code>NonDeterministicException</code>.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Every change to workflow commands is a patch</b></div><p>Always wrap adding, removing or reordering an activity, timer or child workflow in <code>getVersion</code> with a new, descriptive change id, unless you use Worker Versioning with pinning. Later changes in the same place can reuse the id with a growing version: <code>getVersion("fraud", DEFAULT_VERSION, 2)</code> and three branches.</p></aside>
"""),
("The lifecycle of a patch", r"""
<p>Patches left in forever turn workflow code into a thicket of conditions. So each patch is removed in three phases, and moving to the next phase depends on whether any executions still need the old path.</p>
""" + code('java', C['PHASES']) + r"""
<table>
<thead><tr><th>Phase</th><th>Code</th><th>Condition to move on</th></tr></thead>
<tbody>
<tr><td>1. Both paths</td><td><code>getVersion(id, DEFAULT_VERSION, 1)</code> with a condition</td><td>No running executions passed this point without the marker</td></tr>
<tr><td>2. New path only</td><td><code>getVersion(id, 1, 1)</code> without a condition</td><td>No running executions from before phase 1 at all; the call stays so that an old execution without the marker fails clearly instead of silently diverging</td></tr>
<tr><td>3. No patch</td><td>Just the new path's code</td><td>Done</td></tr>
</tbody>
</table>
<p>To check whether executions with a given version remain, use the <code>TemporalChangeVersion</code> search attribute. In Java SDK 1.42 it is not set by default; you enable it when registering the workflow:</p>
""" + code('text', C['SA']) + r"""
<p>Once enabled, every version marker is followed by an <code>UpsertWorkflowSearchAttributes</code> event, and executions can be found with a query. Executions without the marker, that is from before the patch, are found with a query on workflow type, the <em>Running</em> status and a start time earlier than the deployment.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>Replay tests instead of hope</b></div><p>The surest way to know a patch works is to replay real histories recorded from the old version against the new code in a test. Module 12 shows how to do it with <code>WorkflowReplayer</code>.</p></aside>
"""),
("Worker Versioning: deployments and versions", r"""
<p>Worker Versioning, generally available since 2026, solves the same problem from the infrastructure side. Instead of writing code that serves old and new executions, you run workers of the old and new version side by side, and the server makes sure each execution reaches the right ones.</p>
<table>
<thead><tr><th>Concept</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td>Worker Deployment</td><td>A logical service name, such as <code>shop</code>, grouping successive worker versions</td></tr>
<tr><td>Deployment Version</td><td>The deployment plus a build id, such as <code>shop:1.0</code>; one version is one specific codebase</td></tr>
<tr><td>Current version</td><td>The one new executions start on</td></tr>
<tr><td>Ramping version</td><td>Gets a set percentage of new executions, for gradual rollout</td></tr>
<tr><td><code>PINNED</code></td><td>An execution stays on the version it started on until the end</td></tr>
<tr><td><code>AUTO_UPGRADE</code></td><td>An execution moves to the new current version at its next task; code changes must then be compatible or patched</td></tr>
</tbody>
</table>
<p>The worker declares its version in its options. The task queue name does not change, so clients need to know nothing about versions:</p>
""" + code('java', C['DEP_WORKER']) + r"""
<p>The deployment appears on the server by itself when the first worker with a given version starts polling the queue. For the version to start receiving new executions it still has to be made current, which is usually done by a deployment script or a Kubernetes controller.</p>
"""),
("Pinning in practice", r"""
<p>The experiment: version 1.0 with the first code, then version 2.0, where the fraud check was added before the timer without any patch. Without Worker Versioning such a change would cause a <code>NonDeterministicException</code> for every waiting execution.</p>
""" + code('text', C['DEP_RUN']) + r"""
<ol>
<li>Execution <code>o-pin-1</code> started while 1.0 was current and was pinned to it.</li>
<li>After 2.0 was made current, version 1.0 went into the <code>draining</code> state: it gets no new executions but serves the pinned ones.</li>
<li><code>o-pin-1</code> finished on the 1.0 worker after its timer, without the fraud check, while <code>o-pin-2</code> ran on 2.0 from the start.</li>
<li>The pinning information is in the execution description and in search attributes, so it is easy to find everything still holding the old version.</li>
</ol>
<p>Once the last pinned execution ends, the server changes the version's state to <code>drained</code> after a while. Then its workers can be shut down safely. For workflows lasting minutes or hours this means each deployment keeps two versions for a short time, and no code patches are needed at all.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>Pinned for months means old workers for months</b></div><p>A workflow that lasts half a year and is pinned to a version needs that version's workers to run for half a year. For long-lived workflows, <code>AUTO_UPGRADE</code> combined with <code>getVersion</code> patches and regular continue-as-new, after which the new run starts on the current version, works better.</p></aside>
"""),
("Ramping and choosing a strategy", r"""
<p>A new version does not have to become current straight away. You can ramp it first: it then gets a set percentage of new executions, and the rest go to the current version. When all is well, you raise the percentage or make the version current. A single execution can also be moved to another version by hand:</p>
""" + code('text', C['RAMP']) + r"""
<table>
<thead><tr><th></th><th><code>getVersion</code></th><th>Worker Versioning with <code>PINNED</code></th></tr></thead>
<tbody>
<tr><td>Changes to workflow code</td><td>Every command change wrapped in a patch</td><td>Any, without patches</td></tr>
<tr><td>Infrastructure</td><td>One worker version</td><td>Several versions at once, control over the current version</td></tr>
<tr><td>Long-lived workflows</td><td>Good, with a patch lifecycle</td><td>Poor, old workers live long</td></tr>
<tr><td>Rolling back</td><td>A new deployment of the old code</td><td>Making the previous version current again</td></tr>
<tr><td>Gradual rollout</td><td>None</td><td>Percentage ramping</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Pin the short ones, patch the long ones</b></div><p>Workflows lasting up to a few days are simplest to pin with Worker Versioning, forgetting about patches. Set entity workflows and other long-lived processes to <code>AUTO_UPGRADE</code>, wrap changes in <code>getVersion</code> and continue-as-new regularly. In both cases the replay tests from module 12 are the safety net.</p></aside>
"""),
],
quiz=[
("What does Workflow.getVersion return when replaying an execution that passed this point before the patch was deployed?", ["maxSupported", "DEFAULT_VERSION, that is -1", "0", "It throws"], 1, "That is why o-old took the old path."),
("What does getVersion record in the history on first execution?", ["Nothing", "A MarkerRecorded marker with the change id and version", "A new start event", "A signal"], 1, "On replay it reads the version from this marker."),
("When can you move from getVersion(id, DEFAULT_VERSION, 1) to getVersion(id, 1, 1)?", ["Right away", "When no running executions passed this point without the marker", "After a server restart", "Never"], 1, "Phase 2 removes the old path."),
("How do you enable the TemporalChangeVersion attribute in Java SDK 1.42?", ["It is always on", "setEnableUpsertVersionSearchAttributes(true) in WorkflowImplementationOptions", "In the server configuration", "You cannot"], 1, "It is off by default."),
("What does the PINNED behavior do in Worker Versioning?", ["Moves the execution to the new version", "Keeps the execution on the version it started on until the end", "Blocks signals", "Disables retries"], 1, "o-pin-1 finished on 1.0."),
("What state is the old version in after the new one becomes current, while it still has pinned executions?", ["drained", "draining", "deleted", "current"], 1, "Once pinned executions finish it becomes drained."),
("What does ramping a version do?", ["Deletes the old version", "Sends a set percentage of new executions to the new version", "Speeds up workers", "Moves running executions"], 1, "It is for gradual rollout."),
],
)
