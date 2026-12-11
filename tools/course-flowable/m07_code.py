import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


APPROVE_XML = """
<startEvent id="start" flowable:initiator="initiator"/>
<sequenceFlow id="f1" sourceRef="start" targetRef="approve"/>
<userTask id="approve" name="Approve order ${orderId}"
          flowable:candidateGroups="managers"
          flowable:candidateUsers="eva"
          flowable:dueDate="P2D"
          flowable:priority="70"
          flowable:category="orders"
          flowable:formKey="approve-order"/>
<sequenceFlow id="f2" sourceRef="approve" targetRef="ship"/>
<userTask id="ship" name="Ship order" flowable:assignee="${initiator}"/>
"""

LIFECYCLE = """
Task task = taskService.createTaskQuery()
        .processInstanceId(pi.getId())
        .singleResult();

taskService.claim(task.getId(), "anna");          // anna takes the task
taskService.unclaim(task.getId());                // back to the candidates
taskService.claim(task.getId(), "anna");
taskService.complete(task.getId(), Map.of("decision", "yes"));
"""

IDM = """
Group managers = identityService.newGroup("managers");
managers.setName("Managers");
identityService.saveGroup(managers);

identityService.saveUser(identityService.newUser("anna"));
identityService.createMembership("anna", "managers");

// finds tasks for anna directly and through her groups
long forAnna = taskService.createTaskQuery()
        .taskCandidateUser("anna")
        .count();
"""

INITIATOR = """
Authentication.setAuthenticatedUserId("tom");
try {
    runtimeService.startProcessInstanceByKey("review", "ORD-7",
            Map.of("orderId", "ORD-7"));
} finally {
    Authentication.setAuthenticatedUserId(null);
}
"""

ALREADY = """
taskService.claim(taskId, "anna");
taskService.claim(taskId, "eva");
// FlowableTaskAlreadyClaimedException:
//   Task '8d51…' is already claimed by someone else.

taskService.setAssignee(taskId, "eva");   // no check, simply overwrites
"""

DELEGATE = """
taskService.delegateTask(taskId, "eva");
// owner = anna, assignee = eva, delegationState = PENDING

taskService.complete(taskId);
// FlowableException: A delegated Task[...] cannot be completed,
//   but should be resolved instead.

taskService.resolveTask(taskId, Map.of("comment", "checked stock"));
// owner = anna, assignee = anna, delegationState = RESOLVED

taskService.complete(taskId, Map.of("decision", "yes"));
"""

SUBTASK = """
Task sub = taskService.newTask();
sub.setName("Call customer");
sub.setParentTaskId(parentId);
sub.setAssignee("eva");
taskService.saveTask(sub);

taskService.getSubTasks(parentId);                    // [Call customer]
taskService.addComment(parentId, processInstanceId, "looks fine");
"""

FORMPROP = """
<userTask id="approve" name="Approve order" flowable:formKey="approve-order">
  <extensionElements>
    <flowable:formProperty id="decision" type="enum" required="true">
      <flowable:value id="yes" name="Approve"/>
      <flowable:value id="no" name="Reject"/>
    </flowable:formProperty>
    <flowable:formProperty id="comment" type="string"/>
  </extensionElements>
</userTask>
"""

FORMAPI = """
String key = taskService.createTaskQuery().taskId(taskId).singleResult()
        .getFormKey();                                  // "approve-order"

TaskFormData data = formService.getTaskFormData(taskId);
for (FormProperty p : data.getFormProperties()) {
    // decision  enum    required  {yes=Approve, no=Reject}
    // comment   string  optional
}

formService.submitTaskFormData(taskId, Map.of("comment", "x"));
// FlowableException: form property 'decision' is required
formService.submitTaskFormData(taskId, Map.of("decision", "maybe"));
// FlowableIllegalArgumentException: Invalid value for enum form property: maybe
"""

QUERY = """
List<Task> inbox = taskService.createTaskQuery()
        .taskCandidateOrAssigned("anna")
        .taskCategory("orders")
        .processVariableValueEquals("country", "PL")
        .includeProcessVariables()
        .orderByTaskPriority().desc()
        .orderByTaskDueDate().asc()
        .listPage(0, 20);
"""

ORQUERY = """
long count = taskService.createTaskQuery()
        .or()
            .taskAssignee("tom")
            .taskCandidateGroup("managers")
        .endOr()
        .taskDueBefore(tomorrow)
        .count();
"""

HISTQUERY = """
historyService.createHistoricTaskInstanceQuery()
        .processInstanceId(pi.getId())
        .orderByHistoricTaskInstanceStartTime().asc()
        .list();
// Approve order ORD-7  assignee=anna  owner=anna  claimTime set
// Ship order           assignee=tom   owner=null  claimTime null
"""

RESTQUERY = """
$ curl -s -u rest-admin:test \\
    "http://localhost:8080/flowable-rest/service/runtime/tasks?candidateUser=anna&sort=priority&order=desc"

$ curl -s -u rest-admin:test -X POST -H "Content-Type: application/json" \\
    -d '{"action":"claim","assignee":"anna"}' \\
    http://localhost:8080/flowable-rest/service/runtime/tasks/{taskId}
"""

LOCALVARS = """
taskService.setVariableLocal(taskId, "note", "only for this task");
taskService.complete(taskId, Map.of("draft", true), true);   // localScope = true

runtimeService.hasVariable(processInstanceId, "note");    // false
runtimeService.hasVariable(processInstanceId, "draft");   // false
"""
