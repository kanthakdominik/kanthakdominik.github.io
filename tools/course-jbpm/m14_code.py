import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


POM = """
<dependencyManagement><dependencies>
  <!-- obok quarkus-bom i kogito-bom -->
  <dependency>
    <groupId>org.kie.kogito</groupId>
    <artifactId>kogito-apps-bom</artifactId>
    <version>10.2.0</version>
    <type>pom</type>
    <scope>import</scope>
  </dependency>
</dependencies></dependencyManagement>

<dependency>
  <groupId>org.kie</groupId>
  <artifactId>kogito-addons-quarkus-data-index-postgresql</artifactId>
</dependency>
<!-- plus trwałość, zadania i timery z modułu 13 -->
"""
POM_EN = POM.replace('obok quarkus-bom i kogito-bom', 'next to quarkus-bom and kogito-bom').replace('plus trwałość, zadania i timery z modułu 13', 'plus persistence, tasks and timers from module 13')

PROPS = """
kogito.persistence.type=jdbc
kie.flyway.enabled=true
quarkus.datasource.db-kind=postgresql
quarkus.datasource.jdbc.url=jdbc:postgresql://localhost:5432/di
quarkus.datasource.reactive.url=postgresql://localhost:5432/di
quarkus.datasource.username=kogito
quarkus.datasource.password=kogito

kogito.service.url=http://localhost:8080
kogito.jobs-service.url=http://localhost:8080
kogito.dataindex.http.url=http://localhost:8080
quarkus.oidc.enabled=false
"""

TABLES = """
di=# select count(*) from information_schema.tables where table_schema = 'public';
46

kie_flyway_history_runtime_persistence   process_instances, event_types, business_key_mapping, ...
kie_flyway_history_jbpm_user_task_storage jbpm_user_tasks, jbpm_user_tasks_inputs, ... (16)
kie_flyway_history_jobs_service           job_details, job_details_v1, job_service_management
kie_flyway_history_data_index             processes, nodes, tasks, jobs, definitions, comments, ...
"""

ALL = """
$ curl -s -H 'Content-Type: application/json' localhost:8080/graphql -d '{"query":
  "{ ProcessInstances { id processId businessKey state variables nodes { name type exit } } }"}'
{"data":{"ProcessInstances":[
 {"id":"cd93dfa7-...","processId":"shop","businessKey":"S-1","state":"ACTIVE",
  "variables":{"amount":120.0,"status":"registered","orderId":"S-1","customer":"anna"},
  "nodes":[{"name":"Register","type":"ActionNode","exit":"2026-12-17T04:51:07.155Z"},
           {"name":"Start","type":"StartNode","exit":"2026-12-17T04:51:07.155Z"},
           {"name":"Ship","type":"HumanTaskNode","exit":null},
           {"name":"Paid","type":"EventNode","exit":"2026-12-17T04:51:07.627Z"}]},
 {"id":"ddfbeffe-...","processId":"shop","businessKey":"S-2","state":"ACTIVE",
  "variables":{"amount":900.0,"status":"registered","orderId":"S-2","customer":"jan"},
  "nodes":[{"name":"Register",...},{"name":"Paid","type":"EventNode","exit":null},{"name":"Start",...}]},
 {"id":"64a9b862-...","processId":"shop","businessKey":"S-3","state":"ACTIVE", ...}]}}
"""

FILTERS = """
{ ProcessInstances(where: {businessKey: {equal: "S-2"}}) { id businessKey state } }
→ [{"id":"ddfbeffe-...","businessKey":"S-2","state":"ACTIVE"}]

{ ProcessInstances(where: {variables: {customer: {equal: "anna"}}}) { businessKey variables } }
→ [{"businessKey":"S-1","variables":{"amount":120.0,...,"customer":"anna"}},
   {"businessKey":"S-3","variables":{"amount":40.0,...,"customer":"anna"}}]

{ ProcessInstances(where: {variables: {amount: {greaterThan: 100}}},
                   orderBy: {start: DESC}, pagination: {limit: 1, offset: 0}) { businessKey start } }
→ [{"businessKey":"S-2","start":"2026-12-17T04:51:07.284Z"}]

{ CountProcessInstances(where: {state: {equal: ACTIVE}}) }
→ 1
"""

TASKS = """
{ UserTaskInstances { id name state potentialGroups actualOwner processInstanceId started } }
→ [{"id":"e7b98827-...","name":"Ship","state":"Ready","potentialGroups":["warehouse"],
    "actualOwner":null,"processInstanceId":"cd93dfa7-...","started":"2026-12-17T04:51:07.563Z"},
   {"id":"d1e4eef9-...","name":"Ship","state":"Ready","potentialGroups":["warehouse"],
    "actualOwner":null,"processInstanceId":"64a9b862-...","started":"2026-12-17T04:51:07.705Z"}]
"""

HISTORY = """
# S-1: claim + complete przez /usertasks jako piotr z grupy warehouse
# S-3: DELETE /shop/64a9b862-...

{ ProcessInstances(orderBy: {businessKey: ASC}) { businessKey state start end } }
→ [{"businessKey":"S-1","state":"COMPLETED","start":"...04:51:07.129Z","end":"...04:51:23.633Z"},
   {"businessKey":"S-2","state":"ACTIVE","start":"...04:51:07.284Z","end":null},
   {"businessKey":"S-3","state":"ABORTED","start":"...04:51:07.351Z","end":"...04:51:23.725Z"}]

{ UserTaskInstances { name state actualOwner completed } }
→ [{"name":"Ship","state":"Completed","actualOwner":"piotr","completed":"...04:51:23.636Z"},
   {"name":"Ship","state":"Obsolete","actualOwner":null,"completed":null}]

{ Jobs { processInstanceId status } }
→ [{"processInstanceId":"cd93dfa7-...","status":"CANCELED"},
   {"processInstanceId":"64a9b862-...","status":"CANCELED"}]

di=# select process_id, count(*) from process_instances group by 1;
shop|1
"""
HISTORY_EN = HISTORY.replace('# S-1: claim + complete przez /usertasks jako piotr z grupy warehouse', '# S-1: claim + complete through /usertasks as piotr from group warehouse')

ROLLBACK = """
$ curl -s ... -d '{"orderId":"S-2x"}' 'localhost:8080/shop?businessKey=S-2'     # HTTP 500 (duplikat klucza)
{ ProcessInstances(orderBy: {start: ASC}) { businessKey state } }
→ [{"businessKey":"S-1","state":"COMPLETED"},
   {"businessKey":"S-2","state":"ACTIVE"},
   {"businessKey":"S-3","state":"ABORTED"}]
"""
ROLLBACK_EN = ROLLBACK.replace('duplikat klucza', 'duplicate key')

JOBS = """
# sygnał paid do S-2 tworzy zadanie Ship i timer przypomnienia za godzinę
{ Jobs(where: {processInstanceId: {equal: "ddfbeffe-..."}}) { id status expirationTime } }
→ [{"id":"49808532-...","status":"SCHEDULED","expirationTime":"2026-12-17T05:51:42.954Z"}]

# godzina teraz: 04:51:43, nowy termin za 5 sekund
mutation { JobReschedule(id: "49808532-...",
           data: "{\\"expirationTime\\": \\"2026-12-17T04:51:48.000Z\\"}") }
→ "{\\"id\\":\\"49808532-...\\",\\"expirationTime\\":\\"2026-12-17T05:51:42.954Z\\",...,\\"status\\":\\"SCHEDULED\\",...}"

$ grep remind kdi.log          # po 9 sekundach
remind S-2

{ Jobs(where: {processInstanceId: {equal: "ddfbeffe-..."}}) { status expirationTime executionCounter } }
→ [{"status":"EXECUTED","expirationTime":"2026-12-17T04:51:48Z","executionCounter":1}]
"""
JOBS_EN = JOBS.replace('# sygnał paid do S-2 tworzy zadanie Ship i timer przypomnienia za godzinę', '# the paid signal to S-2 creates the Ship task and a reminder timer one hour ahead').replace('# godzina teraz: 04:51:43, nowy termin za 5 sekund', '# time now: 04:51:43, new due time 5 seconds ahead').replace('# po 9 sekundach', '# after 9 seconds')

MUTATIONS = """
{ __schema { mutationType { fields { name } } } }
ProcessInstanceAbort  ProcessInstanceRetry  ProcessInstanceSkip  ProcessInstanceUpdateVariables
ProcessInstanceRescheduleSlaTimer  NodeInstanceRescheduleSlaTimer
NodeInstanceTrigger  NodeInstanceRetrigger  NodeInstanceCancel
JobCancel  JobReschedule
UserTaskInstanceUpdate  UserTaskInstanceCommentCreate  UserTaskInstanceAttachmentCreate  ...
"""

UPDATE = """
mutation { ProcessInstanceUpdateVariables(id: "ddfbeffe-...",
           variables: "{\\"customer\\":\\"jan kowalski\\"}") }
→ "{\\"customer\\":\\"jan kowalski\\"}"

$ curl -s localhost:8080/shop/ddfbeffe-...
{"id":"ddfbeffe-...","amount":null,"orderId":null,"customer":"jan kowalski","status":null}

{ ProcessInstances(where: {businessKey: {equal: "S-2"}}) { variables } }
→ [{"variables":{"amount":900.0,"status":"registered","orderId":"S-2","customer":"jan kowalski"}}]
"""
