import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm07_code.py'))
code = C['code']

M = dict(
n=7, t="User tasks", short="User tasks", track="Modelling and execution",
intro="User tasks in Apache KIE 10 have a subsystem of their own: a separate API under /usertasks, a life cycle with transitions, comments, attachments and a separate data store. In this module we build a leave request process with a task for a group of managers and a task for two people in HR. We check who sees a task and who may work on it, how transitions behave, what happens when a task is skipped, and what is left of tasks after the service restarts.",
lessons=[
("Two APIs for one task", r"""
<p>The <code>leave</code> process has two user tasks. A manager approves the request, and then one of two HR people records it. Permissions and the task description are set as task inputs with reserved names:</p>
""" + code('xml', C['TASK_XML']) + r"""
<p>After the build, the service has two sets of paths for working with tasks. One is generated per process, the other is shared by all processes in the service:</p>
""" + code('text', C['APIS']) + r"""
<table>
<thead><tr><th></th><th>Process API <code>/leave/{id}/...</code></th><th>Task API <code>/usertasks/instance</code></th></tr></thead>
<tbody>
<tr><td>Scope</td><td>Tasks of one instance of one process</td><td>All tasks in the service, filtered by user and group</td></tr>
<tr><td>Identifier</td><td>The work item id in the process engine</td><td>The task id in the task subsystem</td></tr>
<tr><td>Data types</td><td>Generated input and output classes, a JSON schema per task</td><td>The <code>inputs</code> and <code>outputs</code> maps</td></tr>
<tr><td>For</td><td>Code that knows the process and its model</td><td>A task list, an inbox, a console</td></tr>
</tbody>
</table>
<p>The key difference is the identifiers. The same task has a different id in each API, and the <code>externalReferenceId</code> field links them:</p>
""" + code('text', C['TWO_IDS']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>An id from one API does not work in the other</b></div><p>An id from <code>/leave/{id}/tasks</code> sent to <code>/usertasks/instance</code> gives 404, not an error about the wrong kind of id. If an application uses both APIs, it should store the task id and the work item id separately or move between them through <code>externalReferenceId</code>.</p></aside>
<p>In this module we work mostly with the task API, because a task list for people is built on it. The process API comes back in the last lesson, where it turns out to be a lifeline.</p>
"""),
("Who sees a task and who may work on it", r"""
<p>The manager task is assigned to the <code>managers</code> group, excluding the person who filed the request. The task list takes the user and groups as query parameters:</p>
""" + code('text', C['LIST']) + r"""
<p>Mark with the <code>managers</code> group sees the task in the <code>Ready</code> state, and without the group he sees nothing. It gets more interesting at the edges of the permissions:</p>
""" + code('text', C['WHO']) + r"""
<table>
<thead><tr><th>Task input</th><th>Field in the API</th><th>What we checked</th></tr></thead>
<tbody>
<tr><td><code>GroupId</code></td><td><code>potentialGroups</code></td><td>Every group member sees the task and may claim it</td></tr>
<tr><td><code>ActorId</code> with one person</td><td><code>potentialUsers</code>, <code>actualOwner</code></td><td>The task is <code>Reserved</code> with an owner straight away (module 4)</td></tr>
<tr><td><code>ActorId</code> “hr1,hr2”</td><td><code>potentialUsers</code></td><td>State <code>Ready</code>; either of the two may claim it</td></tr>
<tr><td><code>ExcludedOwnerId</code></td><td><code>excludedUsers</code></td><td>Anna sees the task in her list, but every transition ends with 403</td></tr>
<tr><td><code>BusinessAdministratorId</code></td><td><code>adminUsers</code></td><td>The administrator acts only on tasks where they are named</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>A user in a parameter is not authentication</b></div><p>Without security the service believes whatever arrives in <code>?user=</code> and <code>?group=</code>. Anyone can type any name and group there, and a single task can be read even by someone outside the group. That is handy while learning, but in production the identity must come from a token. Module 19 shows how to set that up.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>Candidates, but no exclusions</b></div><p><code>GroupId</code> and <code>ActorId</code> match candidate groups and candidate users in Camunda and Flowable, and a single <code>ActorId</code> is an assignee. Camunda has no exclusions in the model: a rule such as “the requester does not approve their own request” has to be coded in the task list or in the process logic.</p></aside>
"""),
("Life cycle and transitions", r"""
<p>A task in Apache KIE moves between states through named transitions. The default life cycle, marked in the metadata as <code>"Lifecycle":"kogito"</code>, has the states <code>Ready</code>, <code>Reserved</code>, <code>Completed</code>, <code>Obsolete</code> and <code>Error</code>. A <code>GET .../transition</code> request returns the transitions allowed right now for the given user:</p>
""" + code('text', C['TRANSITIONS']) + r"""
<ol>
<li><strong>First <code>claim</code>, then <code>complete</code>.</strong> A task in the <code>Ready</code> state cannot be completed. The engine reports an invalid transition, and the service answers with 500, not 400 or 409.</li>
<li><strong>A claimed task belongs to one person.</strong> Lucy from the same group still sees it in her list, but can neither complete nor claim it.</li>
<li><strong><code>release</code> hands the task back to the group.</strong> The state returns to <code>Ready</code> and the owner is cleared.</li>
<li><strong><code>reassign</code> runs assignment again.</strong> The task goes back to <code>Ready</code> and the engine applies the assignment strategy from the model again. It does not change the list of people; that comes from the model and from the time-based rules covered in module 8.</li>
</ol>
<p>The <code>skip</code> and <code>fail</code> transitions end a task without a result. We checked how the process reacts:</p>
""" + code('text', C['SKIP']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b><code>Skippable</code> does not block skipping, and the process moves on</b></div><p>The manager task had no <code>Skippable</code> input, yet <code>skip</code> was among the allowed transitions and worked. After both <code>skip</code> and <code>fail</code> the process did not stop in an error state; it carried on with an empty result and took the default flow to rejection. If skipping a task has a business meaning, the gateway after the task must handle the missing result explicitly.</p></aside>
<p>The life cycle can be replaced with your own. The <code>process-usertasks-custom-lifecycle-quarkus</code> example in the Apache KIE examples repository adds a <code>Started</code> state through a class that implements <code>UserTaskLifeCycle</code> and is marked <code>@Singleton</code>. Consider it only when the business process really needs other states, because a custom life cycle has to be maintained through every upgrade.</p>
"""),
("Task data: results, comments, attachments", r"""
<p>A task has data of its own, separate from process variables. Inputs are captured when the task is activated, and results can be saved as you go, before the task is completed:</p>
""" + code('text', C['DATA']) + r"""
<ol>
<li><strong><code>PUT .../outputs</code> is a draft.</strong> The results were stored in the task, but the process variables did not change yet. This is the place for a form with a “Save” button that does not finish the work.</li>
<li><strong>Completion takes the saved results.</strong> <code>complete</code> with empty <code>data</code> moved the draft into the process. Values in <code>data</code> would be added to it.</li>
<li><strong>A comment records its author and time.</strong> The <code>updatedBy</code> field comes from the <code>user</code> parameter, so without authentication it does not prove who wrote it.</li>
</ol>
<p>An attachment is not an uploaded file. The task stores an address and a name, and the file itself has to live elsewhere:</p>
""" + code('text', C['ATTACH']) + r"""
<p>The task description in the list is worth building from the request data. The first attempt, with text and two expressions, gave a surprising result:</p>
""" + code('text', C['DESC']) + r"""
<p>The generator treated the whole value as a reference to the first variable, and the text was lost. When the variable inside <code>#{...}</code> was empty, the task description became the variable's name. What does work is preparing the text earlier, in a script task:</p>
""" + code('xml', C['DESC_FIX']) + r"""
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Task inputs with an expression: one variable, no text around it</b></div><p>In user task inputs, <code>#{variable}</code> works as a reference to a whole variable, not as a text template. Anything that needs joining or calculating should be prepared in a variable before the task.</p></aside>
"""),
("Tasks after a service restart", r"""
<p>Without any persistence add-on everything lives in memory, so a restart clears both instances and tasks. The in-between state is more interesting: only process persistence, <code>kie-addons-quarkus-persistence-jdbc</code>, has been added:</p>
""" + code('text', C['RESTART_NO']) + r"""
<p>The instances came back from the database, but the task list is empty. The task subsystem has a store of its own, in memory by default. The process API from the first lesson came to the rescue: the work item still exists in the saved instance state, so it can be seen and completed. For people using the task list, though, the task has vanished.</p>
<p>The missing piece is the add-on that keeps tasks in the database through JPA:</p>
""" + code('xml', C['STORAGE_POM']) + r"""
""" + code('properties', C['STORAGE_PROPS']) + r"""
""" + code('text', C['STORAGE_RUN']) + r"""
<table>
<thead><tr><th>Configuration</th><th>Instances after restart</th><th>Tasks in <code>/usertasks</code></th><th>Startup</th></tr></thead>
<tbody>
<tr><td>No persistence</td><td>Gone</td><td>Gone</td><td>1.1 s</td></tr>
<tr><td><code>persistence-jdbc</code> only</td><td>Back</td><td>Gone; the process API remains</td><td>1.7 s</td></tr>
<tr><td><code>persistence-jdbc</code> + <code>usertask-storage-jpa</code></td><td>Back</td><td>Back with owner, results and comments</td><td>3.1 s</td></tr>
</tbody>
</table>
<p>The add-on pulls in Hibernate ORM and adds six Flyway migrations with sixteen <code>jbpm_user_tasks*</code> tables. A completed task is deleted from them, so the task store holds only work still to be done. Task history, who did what and when, is collected by the Data Index, covered in module 14.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>There is no ready-made task inbox in 10.2</b></div><p>The task console image <code>apache/incubator-kie-kogito-task-console</code> has a 10.0.0 tag but no 10.2.0, and the Management Console from module 15 is for administrators, not for people doing the tasks. In practice, a task list for people is your own interface built on <code>/usertasks/instance</code>, with the identity taken from a token.</p></aside>
"""),
],
quiz=[
("How does the task id from /leave/{id}/tasks differ from the id in /usertasks/instance?", ["It does not", "The first is the work item id, the second the task id; externalReferenceId links them", "The first is shorter", "The second changes after every transition"], 1, "A work item id sent to the task API gave 404."),
("What did Anna see after ExcludedOwnerId excluded her from the task?", ["Nothing", "The task in her list, but 403 when trying to claim it", "She could complete it", "A 500 error on the list"], 1, "Exclusion blocks actions, not visibility in the list."),
("What happened on complete for a task in the Ready state?", ["The task completed", "500 with an invalid transition message", "The task was claimed and completed", "409 Conflict"], 1, "You have to claim first."),
("How did the process behave after skip on a task without a Skippable input?", ["Skip was refused", "The process moved on with an empty result", "The instance went into an error state", "The task went back to Ready"], 1, "The default flow led to rejection."),
("What does PUT /usertasks/instance/{id}/outputs do?", ["Completes the task", "Saves results in the task without changing process variables", "Changes inputs", "Assigns the task"], 1, "The results reach the process only on complete."),
("What did the description \"Leave for #{employee}: #{days} days\" produce?", ["A full sentence with values", "Only the value of the employee variable", "A build error", "An empty description"], 1, "Prepare the text in a variable before the task."),
("What is needed for tasks in /usertasks to survive a restart?", ["persistence-jdbc alone", "jbpm-addons-quarkus-usertask-storage-jpa next to process persistence", "The Data Index", "Nothing, tasks are always in the database"], 1, "Process persistence alone leaves tasks in memory."),
],
)
