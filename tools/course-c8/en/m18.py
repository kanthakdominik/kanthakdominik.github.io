M = dict(
n=18, t="Operate: incidents, modification, migration and suspension", short="Operate", track="Operations and quality",
intro="Everyday work with running instances: what Operate shows, how to find instances, resolve incidents, modify and migrate instances, suspend them, and run batch operations.",
lessons=[
("What Operate shows", r"""
<p><strong>Operate</strong> is the window onto running and completed process instances. It reads from secondary storage, so it shows the state with a small delay, but without putting load on the engine.</p>
<p>The view of a single instance has three parts:</p>
<ul>
<li>the <strong>diagram</strong> with tokens on active elements, counters of executed elements and incident markers,</li>
<li>the <strong>instance history</strong>: a tree of element instances, including every multi-instance iteration and every sub-process,</li>
<li>the <strong>variables</strong> in the selected scope, which you can edit, and the incidents with their messages.</li>
</ul>
<p>8.10 added: a list of <strong>wait states</strong> (exactly what the instance is waiting for: a message with which key, a timer due when, a user task), search by Business ID, suspending and resuming instances, and visibility of AI agents. In 8.10 Operate, Tasklist and Admin are a single frontend application.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>Cockpit</b></div><p>Operate plays the role of Cockpit. The difference: Cockpit read directly from the engine's database, while Operate reads from a separate store. That is why Operate does not slow the engine down even with heavy queries, but shows changes after a moment.</p></aside>
"""),
("Finding instances and incidents", r"""
<p>The instance list has filters worth knowing by heart:</p>
<table>
<thead><tr><th>Filter</th><th>Useful when</th></tr></thead>
<tbody>
<tr><td>process and version</td><td>you check how many instances are still on an old version</td></tr>
<tr><td>element (flow node)</td><td>you want to see all instances waiting at a given step</td></tr>
<tr><td>state: active, with incidents, completed, cancelled</td><td>you are looking for problems or history</td></tr>
<tr><td>variable with a value</td><td>a customer calls with an order number</td></tr>
<tr><td>Business ID</td><td>the same, more simply, since 8.10</td></tr>
<tr><td>incident error type</td><td>you are cleaning up incidents after an outage</td></tr>
</tbody>
</table>
<p>The incident view groups incidents by process and error message, so after an outage you can see straight away that 800 incidents are really one problem.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A bookmark with a filter</b></div><p>Filters are stored in the page address. A browser bookmark with the filter "incidents in the order process" is the simplest on-call dashboard.</p></aside>
"""),
("Modifying and migrating instances", r"""
<p>When a retry is not enough, because the instance is in the wrong place or the model itself is at fault, Operate has three tools:</p>
<table>
<thead><tr><th>Operation</th><th>What it does</th><th>Watch out for</th></tr></thead>
<tbody>
<tr><td><strong>Modification</strong></td><td>cancels the token on one element and activates another, or adds a token</td><td>skipped steps do not run; you have to set their variables yourself</td></tr>
<tr><td><strong>Migration</strong></td><td>moves instances to another process version with an explicit element mapping</td><td>not every change can be migrated; unmapped instances stay behind and are reported</td></tr>
<tr><td><strong>Suspension</strong> (8.10)</td><td>stops the instance; no element progresses until it is resumed</td><td>overdue timers fire right after resuming; a message published during the suspension arrives only if its TTL outlasts the pause</td></tr>
</tbody>
</table>
<p>Migration step by step:</p>
<ol>
<li>deploy a corrected version that keeps the elements with waiting instances, or has counterparts for them,</li>
<li>filter the instances of the old version,</li>
<li>map the elements; Operate proposes a mapping by matching ids,</li>
<li>run it and check a few migrated instances on the new diagram.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Cancel and restart is usually the worse choice</b></div><p>The history splits into two instances, completed steps may run again, and deadlines start from zero. Repairing in place keeps the history in one place and shows the auditor what was changed.</p></aside>
"""),
("Batch operations", r"""
<p>Each of the operations, such as retrying an incident, cancelling, migrating, modifying, suspending or deleting completed instances, can be run on many instances at once, selected by a filter. Operate then starts a <strong>batch operation</strong> that runs in the background and reports progress and the items that failed.</p>
<p>The same feature is in the REST API: for example <code>POST /v2/process-instances/cancellation</code> or <code>POST /v2/process-instances/migration</code> accept a filter instead of a single key, and the progress can be followed by searching batch operations. This is handy in scripts and runbooks.</p>
<p>Good practice for a batch operation:</p>
<ul>
<li>first narrow the filter and check the number of instances,</li>
<li>run the operation on one instance and look at the result,</li>
<li>only then run it on the whole set,</li>
<li>when it finishes, review the failed items.</li>
</ul>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Suspension instead of a thousand incidents</b></div><p>When a logistics partner announced a two-day API outage, the team suspended all instances waiting before the "Book a courier" step. After the outage they resumed them with one operation. Without suspension every instance would have used up its retries and ended in an incident.</p></aside>
"""),
("Permissions and auditing in Operate", r"""
<p>Operate lets you change running processes, so access to it has to be planned like access to a production database. Authorizations in Admin (module 21) decide who can read instances of which processes, and who can modify, migrate or cancel them.</p>
<table>
<thead><tr><th>Role</th><th>Typical permissions</th></tr></thead>
<tbody>
<tr><td>The team's on-call person</td><td>read and retry incidents in the team's processes</td></tr>
<tr><td>Process owner</td><td>read, edit variables, modify, migrate</td></tr>
<tr><td>Business support</td><td>read only, often limited to selected processes</td></tr>
</tbody>
</table>
<p>Since 8.9 the cluster keeps an <strong>audit log</strong> that records user operations, including those done in Operate. It answers the question of who changed a variable or moved a token and when, which for regulated processes is a requirement, not an extra.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Sensitive variables</b></div><p>Everything in variables is visible to people with access to Operate. That is one more reason to keep sensitive data outside the process and only references in variables.</p></aside>
"""),
],
quiz=[
("Where does Operate read its data from?", ["From the Zeebe log", "From secondary storage", "From the application database", "From Optimize"], 1, "That is why it does not load the engine but shows changes with a delay."),
("What is new in Operate in 8.10?", ["CMMN diagrams", "Wait states, Business ID and agent visibility", "Worker code", "Kubernetes logs"], 1, "Version 8.10 added, among other things, wait states, search by Business ID, suspension and the agent view."),
("What should you watch out for in a modification that skips a step?", ["Nothing", "Skipped steps do not set their variables; you have to set them yourself", "Modification deletes the history", "The instance changes version"], 1, "A skipped step does not run, so its results are not produced."),
("When should you use instance migration?", ["When you want to move instances to a corrected process version", "When a worker is slow", "When the licence is missing", "When the instance has completed"], 0, "Migration moves running instances with an explicit element mapping."),
("What happens to the timers of a suspended instance?", ["They are deleted", "They are handled after resuming", "They run normally despite the suspension", "They turn into incidents"], 1, "A suspended instance does not progress; events from the suspension period are handled after resuming."),
("What answers the question of who changed a variable in an instance?", ["Optimize", "The audit log (since 8.9)", "The worker logs", "Tasklist"], 1, "The audit log records user operations."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm18_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
