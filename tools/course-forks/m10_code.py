# Real outputs from the module 10 lab (19.12.2026): Camunda 7.24.0, Operaton 2.2.3, CIB seven 2.2.0 / 3.0.0

REST_KEYS = """
# keys.py: 25 common REST calls on each engine, HTTP status and the JSON keys of the (first) result
/version                                     200  ['version']
/process-definition/key/order                200  ['category', 'deploymentId', 'description', 'diagram', 'historyTimeToLive', ...]
/process-instance?businessKey=W-201          200  ['businessKey', 'caseInstanceId', 'definitionId', 'definitionKey', 'ended', ...]
/task?processInstanceBusinessKey=W-201       200  ['assignee', 'camundaFormRef', 'caseDefinitionId', ...]
/task/{id}/form                              200  ['camundaFormRef', 'contextPath', 'key']
/history/process-instance?...                200  ['businessKey', 'caseInstanceId', 'deleteReason', 'durationInMillis', ...]
/schema/log                                  200  ['id', 'timestamp', 'version']
... 25 calls in total

$ diff keys_camunda7.txt keys_cibseven.txt
$ diff keys_camunda7.txt keys_operaton.txt
< /task?processInstanceBusinessKey=W-201       200  ['assignee', 'camundaFormRef', 'caseDefinitionId', ...]
< /task/{id}/form                              200  ['camundaFormRef', 'contextPath', 'key']
---
> /task?processInstanceBusinessKey=W-201       200  ['assignee', 'caseDefinitionId', ..., 'operatonFormRef', ...]
> /task/{id}/form                              200  ['contextPath', 'key', 'operatonFormRef']
"""

REST_DTO = """
# fields with the engine's name in the REST DTOs (engine-rest/src/main/java)
Operaton:   private OperatonFormRef operatonFormRef      (TaskDto, FormDto, start form of a process definition)
            protected Set<String> operatonIntegration    (telemetry data)
CIB seven:  private CamundaFormRef camundaFormRef        (unchanged)
            protected Set<String> camundaIntegration
"""

AUTH = """
{"version":"7.24.0"} anonymous GET /engine-rest/task: 200, anonymous POST /engine-rest/deployment/create: 200
{"version":"2.2.3"}  anonymous GET /engine-rest/task: 200, anonymous POST /engine-rest/deployment/create: 200
{"version":"3.0.0"}  anonymous GET /engine-rest/task: 200, anonymous POST /engine-rest/deployment/create: 200

# user "anna" created by Camunda 7.24, password checked by Operaton 2.2.3
POST /engine-rest/identity/verify {"username":"anna","password":"Secret-123"}
{"authenticatedUser":"anna","groups":null,"tenants":null,"authenticated":true}
"""

JAVA_CLIENT = """
// OldWorker.java: the external task client from Camunda 7.24 (org.camunda.bpm:camunda-external-task-client)
ExternalTaskClient client = ExternalTaskClient.create()
    .baseUrl(args[0]).workerId("old-c7-client").asyncResponseTimeout(5000).build();
client.subscribe("ship").lockDuration(10000).handler((task, service) -> {
  Object order = task.getVariable("order");
  System.out.println("shipped " + task.getBusinessKey() + " order=" + order.getClass().getName());
  service.complete(task, Map.of("trackingNo", "TR-" + task.getBusinessKey()));
}).open();
"""

JAVA_RUN = """
{"version":"2.2.3"}
shipped W-203 order=shop.Order
shipped W-200 order=shop.Order
shipped W-201 order=shop.Order
shipped op-1 order=shop.Order
shipped op-2 order=shop.Order
5 instances completed with trackingNo
0 external tasks left

{"version":"3.0.0"}
shipped W-203 order=shop.Order
... the same five orders, 5 instances completed with trackingNo, 0 external tasks left
"""

JS_CLIENT = """
// w.mjs, camunda-external-task-client-js 3.1.0 (the last release, April 2024)
import { Client, Variables } from "camunda-external-task-client-js";
const client = new Client({ baseUrl: "http://localhost:8080/engine-rest", workerId: "js-c7-client" });
client.subscribe("ship", async ({ task, taskService }) => {
  console.log("js shipped", task.businessKey, "order type:", task.variables.getTyped("order").type);
  await taskService.complete(task, new Variables().set("trackingNo", "JS-" + task.businessKey));
});

$ node w.mjs        # against Operaton 2.2.3
js shipped W-203 order type: object
$ node w.mjs        # against CIB seven 3.0.0
js shipped W-203 order type: object
"""

NEO = """
# Operaton 2.2.3 with operaton-bpm-spring-boot-starter-webapp-neo added next to the classic webapp starter
== operaton.bpm.webapp.neo.enabled=false
/                                    302
/operaton/app/cockpit/default/       200  <title>Operaton Cockpit
/operaton/app/tasklist/default/      200  <title>Operaton Tasklist
/camunda/app/cockpit/default/        404
== operaton.bpm.webapp.neo.enabled=true
/                                    200  <title>Operaton            <- the new interface at the root
/operaton/app/cockpit/default/       200  <title>Operaton Cockpit
/operaton/app/tasklist/default/      200  <title>Operaton Tasklist
/camunda/app/cockpit/default/        200  <title>Operaton            <- any other path also returns the new interface
"""

CIB_WEB = """
== {"version":"2.2.0"}
/webapp/                             200
/camunda/app/cockpit/default/        200  <title>CIB seven Cockpit
/camunda/app/tasklist/default/       200  <title>CIB seven Tasklist
/camunda/app/admin/default/          200  <title>CIB seven Admin
== {"version":"3.0.0"}
/webapp/                             200
/camunda/app/cockpit/default/        404
/camunda/app/tasklist/default/       404
/camunda/app/admin/default/          404
"""
