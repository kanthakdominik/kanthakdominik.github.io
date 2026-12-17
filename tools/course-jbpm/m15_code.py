import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


RUN = """
$ docker run -d --name kmc -p 8280:8080 \\
    apache/incubator-kie-kogito-management-console:10.2.0

$ curl -s localhost:8280/env.json
{
  "RUNTIME_TOOLS_MANAGEMENT_CONSOLE_APP_NAME": "Apache KIE™ Management Console",
  "RUNTIME_TOOLS_MANAGEMENT_CONSOLE_OIDC_CLIENT_CLIENT_ID": "management-console-dev-webapp",
  "RUNTIME_TOOLS_MANAGEMENT_CONSOLE_OIDC_CLIENT_DEFAULT_SCOPES": "openid email profile"
}
"""

CORS = """
# usługa z modułu 14, uruchomiona z CORS dla adresu konsoli
$ java -Dquarkus.http.cors.enabled=true \\
       -Dquarkus.http.cors.origins=http://localhost:8280 \\
       -jar target/quarkus-app/quarkus-run.jar

$ curl -s -i -X OPTIONS -H 'Origin: http://localhost:8280' \\
       -H 'Access-Control-Request-Method: POST' localhost:8080/graphql
HTTP/1.1 200 OK
access-control-allow-credentials: true
access-control-allow-origin: http://localhost:8280
access-control-allow-methods: POST
"""
CORS_EN = CORS.replace('# usługa z modułu 14, uruchomiona z CORS dla adresu konsoli', '# the service from module 14, started with CORS for the console address')

CONNECT = """
GET  http://localhost:8080/q/oidc/.well-known/openid-configuration   → 404
GET  http://localhost:8080/                                          → 404
POST http://localhost:8080/graphql                                   → 200
"""

VARS = """
POST http://localhost:8080/graphql
{"operationName":"handleProcessVariableUpdate",
 "variables":{"processId":"285397df-...",
   "processInstanceVariables":"{\\n  \\"amount\\": 250,\\n  \\"status\\": \\"registered\\",\\n  \\"orderId\\": \\"S-4\\",\\n  \\"customer\\": \\"ewa nowak\\"\\n}"},
 "query":"mutation handleProcessVariableUpdate(...) { ProcessInstanceUpdateVariables(id: ...) }"}

$ curl -s localhost:8080/shop/285397df-...
{"id":"285397df-...","amount":250.0,"orderId":"S-4","customer":"ewa nowak","status":"registered"}
"""

SVG_DIR = """
src/main/resources/META-INF/processSVG/
├── shop.svg
└── parcel.svg
"""

SVG_RUN = """
# bez plików SVG
GET /svg/processes/shop                          → 404

# SVG wyeksportowany z bpmn.io, z nagłówkiem DOCTYPE
GET /svg/processes/shop/instances/285397df-...   → 500
[Fatal Error] :3:10: DOCTYPE is disallowed when the feature
  "http://apache.org/xml/features/disallow-doctype-decl" set to true.

# ten sam SVG bez DOCTYPE
GET /svg/processes/shop                          → 200
GET /svg/processes/shop/instances/285397df-...   → 500
Caused by: org.kie.kogito.svg.ProcessSVGException: Failed to annotated SVG for process instance
"""
SVG_RUN_EN = SVG_RUN.replace('# bez plików SVG', '# without SVG files').replace('# SVG wyeksportowany z bpmn.io, z nagłówkiem DOCTYPE', '# SVG exported from bpmn.io, with a DOCTYPE header').replace('# ten sam SVG bez DOCTYPE', '# the same SVG without DOCTYPE')

PARCEL = """
<bpmn2:userTask id="pack" name="Pack parcel">
  <!-- wejścia: TaskName = PackParcel, GroupId = warehouse, orderId ← orderId -->
  <!-- wyjścia: tracking → tracking, fragile → fragile -->
</bpmn2:userTask>
"""
PARCEL_EN = PARCEL.replace('wejścia', 'inputs').replace('wyjścia', 'outputs')

TASK_REQ = """
# otwarcie zadania jako piotr z grupy warehouse
GET  /parcel/PackParcel/schema                                          → 200
GET  /usertasks/instance/1b3f97e3-.../transition?user=piotr&group=warehouse → 200
     przyciski: Claim

# Claim
POST /usertasks/instance/1b3f97e3-.../transition?user=piotr&group=warehouse
     {"transitionId":"claim","data":{}}                                 → 200

# ponowne otwarcie zadania: przyciski Complete, Release, Skip
POST /usertasks/instance/1b3f97e3-.../transition?user=piotr&group=warehouse
     {"transitionId":"complete","data":{"fragile":true,"tracking":"PL123456789"}}  → 200

{ ProcessInstances(where: {processId: {equal: "parcel"}}) { state variables } }
→ [{"state":"COMPLETED","variables":{"fragile":true,"orderId":"S-4","tracking":"PL123456789"}}]
"""
TASK_REQ_EN = TASK_REQ.replace('# otwarcie zadania jako piotr z grupy warehouse', '# opening the task as piotr from group warehouse').replace('przyciski: Claim', 'buttons: Claim').replace('# ponowne otwarcie zadania: przyciski Complete, Release, Skip', '# reopening the task: buttons Complete, Release, Skip')

NOFORM = """
Ship
Ready
Cannot show task form
Task Ship (0f5d7) doesn't have a form to show. This usually means that it
doesn't require data to be filled by the user.
"""

OPS = """
# Node Trigger na instancji S-4, wybrany węzeł Remind
POST /graphql  mutation handleNodeTrigger { NodeInstanceTrigger(id: "285397df-...", nodeId: "remind") }
$ grep remind kdi.log
remind S-4

# Abort selected na liście, zaznaczona instancja S-5
POST /graphql  mutation abortProcessInstance { ProcessInstanceAbort(id: "d2f01064-...") }
okno po fakcie:  Abort operation / Aborted processes: Shop order S-5 / [OK]
"""
OPS_EN = OPS.replace('# Node Trigger na instancji S-4, wybrany węzeł Remind', '# Node Trigger on instance S-4, node Remind selected').replace('# Abort selected na liście, zaznaczona instancja S-5', '# Abort selected on the list, instance S-5 ticked').replace('okno po fakcie:', 'dialog afterwards:')
