import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


APIS = """
http://localhost:8080/flowable-rest
├── service/               processes: repository, runtime, history, query, management, identity
├── cmmn-api/              cases
├── dmn-api/               decisions
├── event-registry-api/    event and channel definitions
├── app-api/               app definitions
├── idm-api/               users, groups, privileges
├── external-job-api/      external worker jobs
├── actuator/              Spring Boot Actuator
└── docs/                  Swagger UI with all of the above
"""

PAGE = """
GET /service/runtime/process-instances?processDefinitionKey=m13order&size=2&sort=startTime&order=desc

{
  "data": [ { "businessKey": "P-B", ... }, { "businessKey": "W-B", ... } ],
  "total": 8,
  "start": 0,
  "size": 2,
  "sort": "startTime",
  "order": "desc"
}
"""

ERR = """
POST /service/runtime/process-instances   {"processDefinitionKey":"nope"}

400 {"message":"Bad request","exception":"No process definition found for key 'nope'"}
"""

START = """
POST /service/runtime/process-instances
{
  "processDefinitionKey": "m13order",
  "businessKey": "R-1",
  "returnVariables": true,
  "variables": [
    { "name": "sku", "value": "A-1" },
    { "name": "due", "type": "date", "value": "2026-12-24T00:00:00Z" }
  ]
}
"""

QUERY = """
POST /service/query/process-instances
{
  "processDefinitionKey": "m13order",
  "variables": [
    { "name": "sku", "value": "B-2", "operation": "equals", "type": "string" }
  ]
}

POST /service/query/tasks
{ "processInstanceBusinessKey": "P-B", "includeProcessVariables": true }
"""

COMPLETE = """
POST /service/runtime/tasks/{taskId}
{
  "action": "complete",
  "variables": [ { "name": "approved", "type": "boolean", "value": true } ]
}
"""

BPMN = """
<serviceTask id="checkStock" name="Check stock"
             flowable:type="external-worker" flowable:topic="stock"/>
<boundaryEvent id="noStock" attachedToRef="checkStock">
  <errorEventDefinition errorRef="NO_STOCK"/>
</boundaryEvent>
"""

ACQUIRE = """
POST /external-job-api/acquire/jobs
{ "topic": "stock", "lockDuration": "PT30S", "numberOfTasks": 5, "workerId": "py-worker-1" }

[ {
    "id": "7cc05896-...",
    "elementId": "checkStock",
    "lockOwner": "py-worker-1",
    "lockExpirationTime": "2026-12-11T12:22:42.338Z",
    "retries": 3,
    "variables": [ { "name": "qty", "type": "integer", "value": 3 },
                   { "name": "sku", "type": "string", "value": "A-1" } ]
} ]
"""

RESULTS = """
POST /external-job-api/acquire/jobs/{id}/complete
{ "workerId": "py-worker-1", "variables": [ { "name": "reserved", "type": "boolean", "value": true } ] }

POST /external-job-api/acquire/jobs/{id}/bpmnError
{ "workerId": "py-worker-1", "errorCode": "NO_STOCK" }

POST /external-job-api/acquire/jobs/{id}/fail
{ "workerId": "py-worker-1", "errorMessage": "warehouse down", "errorDetails": "...",
  "retries": 1, "retryTimeout": "PT5S" }
"""

WRONG = """
POST /external-job-api/acquire/jobs/{id}/complete   {"workerId":"w2", ...}

403 {"message":"Forbidden","exception":"w2 does not hold a lock on the requested job"}
"""

POM = """
<dependency>
  <groupId>org.flowable.client.spring</groupId>
  <artifactId>flowable-external-worker-spring-boot-starter</artifactId>
  <version>2.0.0</version>
</dependency>
"""

YAML = """
flowable:
  external:
    worker:
      worker-id: stock-worker-1
      rest:
        base-url: http://localhost:8080/flowable-rest   # /external-job-api is added
        authentication:
          basic:
            username: stock-worker
            password: ${WORKER_PASSWORD}
"""

JAVA = """
@Component
public class StockWorker {

    private final StockService stock;

    public StockWorker(StockService stock) {
        this.stock = stock;
    }

    @FlowableWorker(topic = "stock", lockDuration = "PT1M")
    public WorkerResult checkStock(AcquiredExternalWorkerJob job, WorkerResultBuilder result) {
        String sku = (String) job.getVariables().get("sku");
        if (stock.isApiDown()) {
            return result.failure()
                    .message("warehouse API timeout")
                    .retryTimeout(Duration.ofSeconds(30));
        }
        int available = stock.available(sku);
        if (available == 0) {
            return result.bpmnError("NO_STOCK").variable("missingSku", sku);
        }
        return result.success().variable("reserved", true).variable("available", available);
    }
}
"""

JAVA_LOG = """
WK got d885d8de sku=A-1      → success          W-A at [Approve], reserved = true, available = 10
WK got d88a1eaa sku=B-2      → bpmnError        W-B at [Backorder], missingSku = B-2
WK got 957a4d97 sku=null     → NullPointerException, 3 attempts, then dead letter job
WK got d88d7a16 sku=C-3      → failure().retries(2)   ... again ... again ... (retries stays 2)
"""

PY = """
import base64, json, time, urllib.request

BASE = "http://localhost:8080/flowable-rest/external-job-api"
AUTH = "Basic " + base64.b64encode(b"stock-worker:secret").decode()
WORKER = "py-worker-1"


def call(path, body):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": AUTH})
    with urllib.request.urlopen(req) as resp:
        text = resp.read()
        return json.loads(text) if text else None


def handle(job):
    variables = {v["name"]: v["value"] for v in job["variables"]}
    sku = variables.get("sku")
    if sku == "B-2":
        call(f"/acquire/jobs/{job['id']}/bpmnError", {"workerId": WORKER, "errorCode": "NO_STOCK"})
    else:
        call(f"/acquire/jobs/{job['id']}/complete", {"workerId": WORKER, "variables": [
            {"name": "reserved", "type": "boolean", "value": True}]})


while True:
    jobs = call("/acquire/jobs", {"topic": "stock", "lockDuration": "PT1M",
                                  "numberOfTasks": 10, "workerId": WORKER})
    for job in jobs:
        try:
            handle(job)
        except Exception as e:
            call(f"/acquire/jobs/{job['id']}/fail", {"workerId": WORKER, "errorMessage": str(e)})
    if not jobs:
        time.sleep(2)
"""

DEAD = """
GET  /service/management/deadletter-jobs
     [ { "id": "8ba5f9dc-...", "exceptionMessage": "warehouse down again" } ]

POST /service/management/deadletter-jobs/8ba5f9dc-...   { "action": "move" }
     204, the job is back in external-job-api/jobs with retries = 3
"""

DEFAULTS = """
# flowable-default.properties inside flowable/flowable-rest:8.0.0
flowable.rest.app.admin.user-id=rest-admin
flowable.rest.app.admin.password=test
flowable.rest.app.authentication-mode=verify-privilege
flowable.rest.app.create-demo-definitions=true
rest.variables.allow.serializable=true
management.endpoints.web.exposure.include=*
"""

COMPOSE_SEC = """
  flowable-rest:
    image: flowable/flowable-rest:8.0.0
    environment:
      FLOWABLE_REST_APP_ADMIN_USER_ID: ops-admin
      FLOWABLE_REST_APP_ADMIN_PASSWORD: ${FLOWABLE_ADMIN_PASSWORD}
      FLOWABLE_REST_APP_CREATE_DEMO_DEFINITIONS: "false"
      REST_VARIABLES_ALLOW_SERIALIZABLE: "false"
      MANAGEMENT_ENDPOINTS_WEB_EXPOSURE_INCLUDE: health,info,metrics
"""

PRIV = """
POST /service/identity/users                         {"id":"bob","firstName":"Bob","password":"bob"}
GET  /service/runtime/tasks          as bob          403
POST /idm-api/privileges/{access-rest-api}/users     {"userId":"bob"}
GET  /service/runtime/tasks          as bob          200
GET  /service/repository/deployments as bob          200
GET  /idm-api/privileges             as bob          200
POST /service/runtime/tasks/{id}     as bob          200  (complete a task with no assignee)
GET  /actuator                       as bob          403  (needs access-admin)
"""
