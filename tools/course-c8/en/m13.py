M = dict(
n=13, t="Human tasks, forms and Tasklist", short="Human tasks", track="People, decisions and integrations",
intro="Camunda user tasks: their life cycle, assignment to groups and people, due dates and priorities, Camunda Forms, Tasklist, Slack and Teams, your own interface on the REST API, and task listeners.",
lessons=[
("The Camunda user task", r"""
<p>A user task is the place where the process waits for a person. In Camunda 8.10 it should be a <strong>Camunda user task</strong>, marked in XML with the <code>zeebe:userTask</code> extension and chosen by default in the modeler. The engine itself manages the task: it creates it, keeps track of the assignment and completes it.</p>
<p>Before version 8.5, human tasks were implemented as jobs of a special type that Tasklist activated like a worker. That approach is deprecated: it does not support task listeners, it looks different in the API, and search for such tasks was removed in 8.10. If you come across it in an older model, switch the task to a Camunda user task and migrate the running instances.</p>
<p>The life cycle of a task:</p>
<ol>
<li><strong>Creation</strong>: the engine evaluates the assignment, dates and priority; the task appears for the people entitled to it.</li>
<li><strong>Claiming</strong>: someone assigns it to themselves, or a manager or a listener assigns it; the assignment can be changed and released.</li>
<li><strong>Work</strong>: the person reads the data, fills in the form and can save a draft.</li>
<li><strong>Completion</strong>: the form values become variables, and output mappings decide what reaches the process.</li>
<li><strong>Cancellation</strong>, if a boundary event or instance cancellation interrupts it.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>TaskService</b></div><p>In C7 tasks were handled through <code>TaskService</code> in the same database as the engine. In C8 you use the <code>/v2/user-tasks</code> endpoints of the REST API, and search reads from secondary storage, so a freshly created task appears in the list after a moment.</p></aside>
"""),
("Who sees the task", r"""
<p>Every task has several attributes that decide who sees it and in what order. All of them can be FEEL expressions.</p>
<table>
<thead><tr><th>Attribute</th><th>Meaning</th><th>Example expression</th></tr></thead>
<tbody>
<tr><td>assignee</td><td>the person currently working on the task</td><td><code>= case.owner</code></td></tr>
<tr><td>candidateGroups</td><td>groups whose members can claim the task</td><td><code>= ["claims-" + region]</code></td></tr>
<tr><td>candidateUsers</td><td>specific people who can claim the task</td><td><code>= reviewers</code></td></tr>
<tr><td>dueDate</td><td>the deadline</td><td><code>= now() + duration("P3D")</code></td></tr>
<tr><td>followUpDate</td><td>when someone should come back to the task</td><td><code>= now() + duration("P1D")</code></td></tr>
<tr><td>priority</td><td>order in the list, 0–100, 50 by default</td><td><code>= if amount &gt; 10000 then 80 else 50</code></td></tr>
</tbody>
</table>
<p><strong>The principle to remember:</strong> route tasks to groups, and leave choosing the person to people or to listeners. A name written into the model means one person's holiday stops the process. A group with a clear name, filled by the identity provider, survives changes in the team.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Candidates are not permissions</b></div><p>Candidate groups decide to whom a task is offered in Tasklist. Who may read and complete tasks at all is controlled by authorizations in Admin (module 21). Your own task interface must respect both mechanisms.</p></aside>
"""),
("Camunda Forms", r"""
<p><strong>Camunda Forms</strong> are JSON forms designed in Desktop Modeler or in Hub and rendered by the open-source form-js library. A form is linked to a user task or a start event by its ID and deployed together with the process, so the right form version goes together with the right process version.</p>
<ul>
<li>Fields are bound to process variables by key; for example, the field <code>approved</code> writes the variable <code>approved</code>.</li>
<li>Hide conditions, computed values and validation use FEEL, evaluated in the browser by feelin, without Camunda's extensions.</li>
<li>Forms support dynamic lists, tables, document uploads and column layouts.</li>
</ul>
<p>In 8.10 forms embedded in the BPMN XML are deprecated for start events; the recommended approach everywhere is forms linked by ID. When a form is not enough, the task can carry a reference to an external form, and your application decides how to display it.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Show only what the decision needs</b></div><p>A form with thirty read-only fields slows the work down. It is better to show the five fields that really decide and a link to the source system where the rest is.</p></aside>
"""),
("Tasklist, chat tools and your own interface", r"""
<p>People can work on tasks in several places:</p>
<table>
<thead><tr><th>Place</th><th>When it fits</th></tr></thead>
<tbody>
<tr><td><strong>Tasklist</strong></td><td>back-office work in which the task list is the main tool of the day; nothing to build</td></tr>
<tr><td><strong>Slack and Microsoft Teams</strong> (8.10)</td><td>simple actions such as claiming and completing a task without switching applications</td></tr>
<tr><td><strong>Your own interface</strong> on the REST API</td><td>tasks for customers, portals, very domain-specific screens</td></tr>
</tbody>
</table>
<p>Your own interface uses a few endpoints:</p>
<pre><code class="language-http">POST /v2/user-tasks/search                    # task list with filters
POST /v2/user-tasks/{userTaskKey}/assignment   # assignment
POST /v2/user-tasks/{userTaskKey}/completion   # completion with variables
GET  /v2/user-tasks/{userTaskKey}/form         # the linked form
</code></pre>
<p>Since 8.10 Tasklist can filter by Business ID, which makes life much easier for teams who think in case numbers rather than instance keys.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>A custom task list nobody needed</b></div><p>A team spent three months building its own task list because "Tasklist looks different from our portal". The back-office users worked in one window all day anyway. A custom interface pays off for external customers and specialised screens; for internal work, try Tasklist with good forms first.</p></aside>
"""),
("Task listeners", r"""
<p>A <strong>user task listener</strong> is a job created at specific moments in a task's life: on creation, assignment, update, completion and cancellation. An ordinary worker handles it, and the task waits until the listener finishes.</p>
<p>A listener can:</p>
<ul>
<li>correct the task's attributes, for example work out the assignee from the team's workload, or the due date from a business-day calendar,</li>
<li>deny an assignment, update or completion, for example when a person may not approve their own requests,</li>
<li>send a notification or record an audit event.</li>
</ul>
<p>A listener cannot set process variables. Since 8.9 there are also global task listeners, configured for the whole cluster rather than in each model, which is useful for shared rules such as auditing.</p>
<p>The listener's worker receives the task data and the process variables, and when completing the job it can pass corrections to the task attributes or a denial. For the worker it is an ordinary job, so the usual rules apply: idempotency, retries, and incidents when the listener fails.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The four-eyes principle without code in the UI</b></div><p>A completion listener that denies completion when the person completing the task is the one who submitted the request enforces the four-eyes principle in every interface: in Tasklist, in Slack and in your own application.</p></aside>
"""),
],
quiz=[
("How should a user task be implemented in 8.10?", ["As a job of a special type handled by Tasklist", "As a Camunda user task (zeebe:userTask)", "As a service task with a form", "As a message"], 1, "Job-based tasks are deprecated; search for them was removed in 8.10."),
("Why is it better to route tasks to groups rather than to specific people in the model?", ["Because the engine does not support people", "Because changes in the team then require no changes to the model or the process data", "Because groups are faster", "Because Tasklist does not show people"], 1, "Groups filled by the identity provider survive holidays and staff turnover."),
("What is the default priority of a user task?", ["0", "10", "50", "100"], 2, "Priority ranges from 0 to 100, with 50 as the default."),
("How is a Camunda Form linked to a task in 8.10?", ["By embedding the JSON in the BPMN XML (recommended)", "By the ID of a form deployed together with the process", "Through a URL in a header", "It cannot be; forms exist only in Tasklist"], 1, "Forms linked by ID are recommended everywhere."),
("What can a user task listener not do?", ["Change the due date", "Deny completion", "Set process variables", "Change the assignee"], 2, "A listener can correct task attributes and deny operations, but it does not set process variables."),
("Which endpoint completes a task from your own interface?", ["POST /v2/user-tasks/{userTaskKey}/completion", "POST /v2/jobs/{jobKey}/completion", "PUT /v2/process-instances/{key}", "POST /v2/tasks/complete"], 0, "Camunda user tasks have their own endpoints under /v2/user-tasks."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm13_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
