import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm07_code.py'))
code = C['code']

M = dict(
n=7, t="User tasks", short="User tasks", track="BPMN in Flowable",
intro="The task life cycle and TaskService, assignment and candidates with IDM groups, delegation and subtasks, forms without the Form engine, and task queries. Every engine response shown in the lessons comes from tests on Flowable 8.0.0 and from the flowable-rest image.",
lessons=[
("The task life cycle", r"""
<p>A user task is the place where a process waits for a person. The engine creates a row in the <code>ACT_RU_TASK</code> table, writes the state of the instance to the database and ends the transaction. Nothing happens until the application calls one of the <code>TaskService</code> methods. That is why a user task is always a save point: everything the process did before it is already safely in the database.</p>
<p>We will use a simple order process. The first task is approved by someone from the managers group or by Eva, and the second one, shipping, goes automatically to the person who started the process:</p>
""" + code('xml', C['APPROVE_XML']) + r"""
<p>A task passes through several states. There is no single "status" column in the database; the state follows from what is stored in the <code>ASSIGNEE_</code>, <code>OWNER_</code> and <code>DELEGATION_</code> fields and in the link table <code>ACT_RU_IDENTITYLINK</code>:</p>
<table>
<thead><tr><th>State</th><th>How to recognise it</th><th>What changes it</th></tr></thead>
<tbody>
<tr><td>Waiting for candidates</td><td>No <code>assignee</code>, links of type <code>candidate</code></td><td><code>claim</code> or <code>setAssignee</code></td></tr>
<tr><td>Assigned</td><td><code>assignee</code> set</td><td><code>unclaim</code>, <code>delegateTask</code>, <code>complete</code></td></tr>
<tr><td>Delegated</td><td><code>delegationState = PENDING</code>, <code>owner</code> is the person who delegated</td><td><code>resolveTask</code></td></tr>
<tr><td>Resolved</td><td><code>delegationState = RESOLVED</code>, the task is back with its owner</td><td><code>complete</code></td></tr>
<tr><td>Completed</td><td>The row leaves <code>ACT_RU_TASK</code> and stays in <code>ACT_HI_TASKINST</code></td><td>End of the cycle</td></tr>
</tbody>
</table>
<p>The most common path in an application looks like this:</p>
""" + code('java', C['LIFECYCLE']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>Almost the same API</b></div><p>The methods <code>claim</code>, <code>unclaim</code>, <code>delegateTask</code>, <code>resolveTask</code> and <code>complete</code> have the same names and meaning in Camunda 7, because both libraries grew out of Activiti. The packages differ (<code>org.flowable.task.api.Task</code>), as do a few query methods covered in lesson 5.</p></aside>
"""),
("Assignment, candidates and groups", r"""
<p>A model can name the person who must do a task straight away, or describe who is allowed to take it. Flowable has three attributes for this, and all of them accept expressions:</p>
<ol>
<li><strong><code>flowable:assignee</code></strong> names one person. In our process shipping goes to <code>${initiator}</code>, the person who started the process.</li>
<li><strong><code>flowable:candidateUsers</code></strong> is a list of people, each of whom can take the task.</li>
<li><strong><code>flowable:candidateGroups</code></strong> is a list of groups. Every member of a group sees the task.</li>
</ol>
<p>The <code>initiator</code> variable does not appear by itself. The start event needs the attribute <code>flowable:initiator="initiator"</code>, and the code that starts the process must set the authenticated user. In an application with Spring Security this is usually done in a filter or an aspect; in a test this is enough:</p>
""" + code('java', C['INITIATOR']) + r"""
<p>In the test the shipping task got <code>assignee=tom</code>, and the <code>initiator</code> variable held <code>tom</code>.</p>
<h4>How the engine knows who is in a group</h4>
<p>The Spring Boot starter runs the IDM engine together with the process engine. It keeps users, groups and memberships in the <code>ACT_ID_*</code> tables, and you reach it through <code>IdentityService</code>:</p>
""" + code('java', C['IDM']) + r"""
<p>In the test this query returned the approval task even though Anna is not listed in <code>candidateUsers</code>. The engine looked up in IDM that she belongs to the <code>managers</code> group. If users and groups live elsewhere, for example in LDAP or Keycloak, you do not have to copy them into IDM. You can pass the groups directly with <code>taskCandidateGroupIn(List.of(...))</code>, or replace IDM with your own implementation, which module 14 shows.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The engine does not check permissions</b></div><p>Candidates are for finding tasks, not for access control. In the test a <code>claim</code> for the user <code>zed</code>, who was not a candidate and did not exist in IDM, succeeded. Likewise, <code>complete</code> worked for a task assigned to someone else. Checking whether the logged-in person may take or complete a task is the application's job, before it calls <code>TaskService</code>.</p></aside>
<h4>When two people click at the same time</h4>
<p><code>claim</code> rejects a task that already has an assignee. The <code>setAssignee</code> method has no such guard and simply overwrites the value, so it suits a manager handing a task over, but not a "Take it" button:</p>
""" + code('java', C['ALREADY']) + r"""
<p>The REST server turns this exception into a <code>409</code> response with the text <code>Task was already claimed</code>, which I checked on the <code>flowable-rest:8.0.0</code> image. The user interface should then refresh the list and show that someone else has taken the task.</p>
"""),
("Delegation, hand-over and subtasks", r"""
<p>Flowable has two ways of giving a task to another person, and they are worth understanding well because they end differently:</p>
<table>
<thead><tr><th></th><th>Hand-over (<code>setAssignee</code>)</th><th>Delegation (<code>delegateTask</code>)</th></tr></thead>
<tbody>
<tr><td>Who has the task afterwards</td><td>The new person</td><td>The new person, but the first one stays the owner</td></tr>
<tr><td>Who completes it</td><td>The new person, with <code>complete</code></td><td>The helper gives it back with <code>resolveTask</code>, and the owner completes it</td></tr>
<tr><td>Typical use</td><td>A change of responsibility, cover during a holiday</td><td>A request to check something or fill in data</td></tr>
</tbody>
</table>
<p>This is how delegation went in the test, with the values read after each step:</p>
""" + code('java', C['DELEGATE']) + r"""
<p>Calling <code>complete</code> on a delegated task throws an exception, so the owner cannot be skipped by accident. Variables passed to <code>resolveTask</code> reach the process just as they do on completion: the <code>comment</code> variable from the example was visible among the instance variables afterwards.</p>
<h4>Subtasks</h4>
<p>Sometimes a person wants to split their task into several steps, or to ask someone for a small thing that is not in the model. Subtasks are made for this: ordinary tasks created in code with a parent task set:</p>
""" + code('java', C['SUBTASK']) + r"""
<p>A subtask does not belong to the process instance: its <code>processInstanceId</code> is empty, so it does not show up in a query for the instance's tasks. The engine does not wait for subtasks either. In the test the parent task completed even though a subtask was still open, and the subtask was completed together with it, with no reason recorded in history. If subtasks should block completion, the application must check <code>getSubTasks</code> itself before calling <code>complete</code>.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Comments and attachments</b></div><p><code>TaskService</code> also has <code>addComment</code> and <code>createAttachment</code>. Comments go to <code>ACT_HI_COMMENT</code> and stay after the process ends, which makes them a good place for the reasons behind a decision that an auditor will want to see years later.</p></aside>
"""),
("Forms without the Form engine", r"""
<p>Flowable 7.0 removed the form engine from the open source edition, together with the Task app that displayed the forms. In Flowable 8.0 open source, forms are therefore always drawn by your application. The model can only tell it which form to show and which fields to expect. There are two mechanisms for this.</p>
<h4>The form key</h4>
<p>The <code>flowable:formKey</code> attribute is a plain string that the engine copies onto the task. The application reads it from <code>task.getFormKey()</code> or from the <code>formKey</code> field of the REST response and picks a screen based on it. A start event can have a key too, read with <code>formService.getStartFormKey(definitionId)</code>. This is the simplest and most common solution: the model knows nothing about fields, and all validation lives in the application.</p>
<h4>Form properties</h4>
<p>An older mechanism from the Activiti days still works. You describe fields in the model, and the engine can return them and check them on submission:</p>
""" + code('xml', C['FORMPROP']) + code('java', C['FORMAPI']) + r"""
<p>The built-in types are <code>string</code>, <code>long</code>, <code>double</code>, <code>boolean</code>, <code>date</code> and <code>enum</code>. The engine only checks whether a required field is filled in and whether the value fits the type. Rules such as "amount greater than zero" or "date in the future" have to be written in the application anyway.</p>
<table>
<thead><tr><th></th><th><code>formKey</code></th><th><code>formProperty</code></th></tr></thead>
<tbody>
<tr><td>Where the fields are</td><td>In the application</td><td>In the BPMN model</td></tr>
<tr><td>Validation</td><td>All in the application</td><td>Required and type in the engine, the rest in the application</td></tr>
<tr><td>Changing a form</td><td>An application release</td><td>A new process version</td></tr>
<tr><td>When to choose it</td><td>Almost always</td><td>Simple forms generated automatically from the model</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>The same split</b></div><p>Camunda 7 has both <code>camunda:formKey</code> and form fields in the model. Tasklist forms and Camunda Forms have no counterpart in Flowable open source. A ready-made form editor and form engine come only with the commercial Flowable Forms (module 19).</p></aside>
"""),
("Task queries", r"""
<p>The task list is the most visited screen of any process application, and usually also the first place that slows down as the database grows. <code>TaskQuery</code> builds a SQL query from successive conditions, and you fetch its result with <code>list</code>, <code>listPage</code>, <code>singleResult</code> or <code>count</code>.</p>
""" + code('java', C['QUERY']) + r"""
<p>Some conditions come in handy particularly often:</p>
<table>
<thead><tr><th>Method</th><th>What it finds</th></tr></thead>
<tbody>
<tr><td><code>taskAssignee</code></td><td>Tasks assigned to a person</td></tr>
<tr><td><code>taskCandidateUser</code></td><td>Tasks a person can take, also through their IDM groups; skips tasks that are already assigned</td></tr>
<tr><td><code>taskCandidateGroupIn</code></td><td>Tasks for the given groups, when groups come from outside IDM</td></tr>
<tr><td><code>taskCandidateOrAssigned</code></td><td>A "mine and up for grabs" inbox in one query</td></tr>
<tr><td><code>taskInvolvedUser</code></td><td>Tasks the person has any link to in <code>ACT_RU_IDENTITYLINK</code></td></tr>
<tr><td><code>processVariableValueEquals</code></td><td>Tasks from instances in which a variable has the given value</td></tr>
<tr><td><code>includeProcessVariables</code></td><td>Adds the process variables to the result, without a separate query per task</td></tr>
</tbody>
</table>
<p>Conditions are joined with "and" by default. When you need "or", wrap a group of conditions in <code>or()</code> and <code>endOr()</code>:</p>
""" + code('java', C['ORQUERY']) + r"""
<p>Completed tasks are found in history, with <code>HistoricTaskInstanceQuery</code>. History remembers who had the task, who owned it and when it was claimed:</p>
""" + code('java', C['HISTQUERY']) + r"""
<p>The same queries are available over REST, as parameters of the <code>/runtime/tasks</code> address. Actions on a task are sent with POST and the action name in the body:</p>
""" + code('bash', C['RESTQUERY']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>includeProcessVariables on a long list</b></div><p>Including variables turns the query into a join with the variable table, and paging then works on the rows of the join. For lists of a few dozen tasks this is no problem, but inboxes with thousands of tasks are better shown without variables, loading the details only when a task is opened. The task's own fields serve sorting and filtering well too: category, priority and due date.</p></aside>
"""),
("Due date, priority and task variables", r"""
<p>A task has several fields that do not change how the process runs, but help the people who work with it a great deal. All of them can be set in the model, also with an expression, and changed later in code with <code>saveTask</code>:</p>
<table>
<thead><tr><th>Attribute</th><th>Example</th><th>Result in the test</th></tr></thead>
<tbody>
<tr><td><code>name</code></td><td><code>Approve order ${orderId}</code></td><td>Approve order ORD-7</td></tr>
<tr><td><code>flowable:dueDate</code></td><td><code>P2D</code>, an ISO 8601 date, or a date variable</td><td>Due two days after creation</td></tr>
<tr><td><code>flowable:priority</code></td><td><code>70</code></td><td>70 (50 by default)</td></tr>
<tr><td><code>flowable:category</code></td><td><code>orders</code></td><td>orders</td></tr>
</tbody>
</table>
<p>A name with an expression is evaluated once, when the task is created. If the <code>orderId</code> variable changes later, the task keeps the old name.</p>
<h4>Task variables and process variables</h4>
<p>Variables passed to <code>complete</code> go to the process instance by default and are visible to every later step. Sometimes, though, a form collects working data that should not stay in the process. The task's local scope helps here:</p>
""" + code('java', C['LOCALVARS']) + r"""
<p>The variable written with <code>setVariableLocal</code> on the task and the variables passed to <code>complete</code> with a third argument of <code>true</code> did not reach the process. They lived only until the task ended, and then stayed in history, attached to that task.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>A due date is not a reminder</b></div><p>The <code>dueDate</code> field is only information for sorting and display. The engine does nothing when it passes. If a reminder should go out after two days, or the task should move to a manager, you need a boundary timer event, shown in module 8. A good practice is to set the due date and the timer from the same variable, so they do not drift apart over time.</p></aside>
"""),
],
quiz=[
("Where does a user task go when the engine reaches it?", ["To an in-memory queue", "To the ACT_RU_TASK table, and the transaction ends", "To a log file", "To the Event Registry"], 1, "A user task is a save point: the engine stores the state and ends the transaction."),
("What did taskCandidateUser(\"anna\") return in the test when Anna was only in the managers group?", ["Nothing, because Anna was not in candidateUsers", "The approval task, because the engine checked her groups in IDM", "An exception", "Every task in the database"], 1, "The query adds the user's groups from IDM."),
("What happens when you call claim on a task that already has another assignee?", ["The task moves to the new person", "FlowableTaskAlreadyClaimedException, and over REST a 409 response", "Nothing, the call is ignored", "The task is duplicated"], 1, "claim guards against taking a task at the same time; setAssignee has no such guard."),
("Does the engine check that the person calling claim is a candidate?", ["Yes, always", "Only for groups", "No, the application must check permissions", "Only over REST"], 2, "In the test a claim for the unknown user zed succeeded."),
("How do you finish a task delegated with delegateTask?", ["The helper calls complete", "The helper calls resolveTask, then the owner calls complete", "The owner calls unclaim", "The task finishes by itself"], 1, "complete on a task in the PENDING state throws an exception."),
("What happened to an open subtask when its parent task was completed?", ["It blocked completion", "It was completed together with the parent", "It moved to the next task in the process", "It became a separate process instance"], 1, "The engine does not wait for subtasks; if they should block, the application checks it."),
("What does the engine do when the date set in flowable:dueDate passes?", ["Sends an email", "Hands the task to a manager", "Nothing, the date is for sorting and display", "Completes the task"], 2, "Reacting to time passing is modelled with a boundary timer event."),
],
)
