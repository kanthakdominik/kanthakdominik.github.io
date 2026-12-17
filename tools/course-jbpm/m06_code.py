import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


XOR = """
<bpmn2:exclusiveGateway id="x1" name="Express?" gatewayDirection="Diverging" default="x1_std">
  <bpmn2:incoming>f1</bpmn2:incoming>
  <bpmn2:outgoing>x1_exp</bpmn2:outgoing>
  <bpmn2:outgoing>x1_std</bpmn2:outgoing>
</bpmn2:exclusiveGateway>

<bpmn2:sequenceFlow id="x1_exp" sourceRef="x1" targetRef="exp">
  <bpmn2:conditionExpression xsi:type="bpmn2:tFormalExpression"
      language="http://www.java.com/java">return express != null &amp;&amp; express;</bpmn2:conditionExpression>
</bpmn2:sequenceFlow>
<bpmn2:sequenceFlow id="x1_std" sourceRef="x1" targetRef="std"/>   <!-- default flow: no condition -->
"""

NOMATCH = """
# process nomatch: XOR "Size?" with conditions amount > 1000 and amount < 100, no default flow
$ curl -s -i -X POST localhost:8080/nomatch -H 'Content-Type: application/json' -d '{"amount":500}'
HTTP/1.1 400 Bad Request
{"message":"XOR split could not find at least one valid outgoing connection for split Size?",
 "failedNodeId":"x","id":"6c2a08c2-4506-4368-96c5-f02495a47291"}

$ curl -s localhost:8080/nomatch
[{"id":"6c2a08c2-4506-4368-96c5-f02495a47291"}]

$ curl -s -X POST localhost:8080/nomatch -H 'Content-Type: application/json' -d '{"amount":50}'
{"id":"e3048e57-5a87-42cb-adb6-84fbf44ce096"}
"""

PARALLEL = """
<bpmn2:parallelGateway id="p1" gatewayDirection="Diverging">...</bpmn2:parallelGateway>
<bpmn2:parallelGateway id="p2" gatewayDirection="Converging">...</bpmn2:parallelGateway>

<bpmn2:inclusiveGateway id="i1" name="Extras" gatewayDirection="Diverging" default="i1_none">...</bpmn2:inclusiveGateway>
<!-- i1_ins:  return insurance != null && insurance;
     i1_gift: return giftWrap != null && giftWrap;
     i1_none: default flow -->
<bpmn2:inclusiveGateway id="i2" gatewayDirection="Converging">...</bpmn2:inclusiveGateway>
"""

RUNS = """
$ curl -s -X POST localhost:8080/fulfil -H 'Content-Type: application/json' \\
    -d '{"express":true,"insurance":true,"giftWrap":true}'
{"id":"9f41c346-...","log":"start > Express shipping > Pack > Invoice > Add insurance > Gift wrap"}

$ curl -s -X POST localhost:8080/fulfil -H 'Content-Type: application/json' \\
    -d '{"express":false,"insurance":false,"giftWrap":true}'
{"id":"17bd369c-...","log":"start > Standard shipping > Invoice > Pack > Gift wrap"}

$ curl -s -X POST localhost:8080/fulfil -H 'Content-Type: application/json' -d '{}'
{"id":"f06378c2-...","log":"start > Standard shipping > Pack > Invoice > No extras"}
"""

SUB = """
<bpmn2:subProcess id="qc" name="Quality check">
  <bpmn2:startEvent id="qs">...</bpmn2:startEvent>
  <bpmn2:scriptTask id="qt" name="Inspect" scriptFormat="http://www.java.com/java">
    <bpmn2:script>System.out.println("checking for " + customer);
kcontext.setVariable("checked", true);</bpmn2:script>
  </bpmn2:scriptTask>
  <bpmn2:endEvent id="qe">...</bpmn2:endEvent>
  <!-- flows qs -> qt -> qe -->
</bpmn2:subProcess>
"""

CALL = """
<bpmn2:callActivity id="call" name="Notify customer" calledElement="notify"
                    drools:waitForCompletion="true" drools:independent="false">
  <bpmn2:ioSpecification>
    <bpmn2:dataInput id="call_message" itemSubjectRef="_str" name="message"/>
    <bpmn2:dataOutput id="call_receipt" itemSubjectRef="_str" name="receipt"/>
    ...
  </bpmn2:ioSpecification>
  <!-- customer -> call_message (becomes the child's variable "message")
       call_receipt -> receipt  (the child's variable "receipt" comes back) -->
</bpmn2:callActivity>
"""

SUB_RUN = """
$ curl -s -X POST localhost:8080/review -H 'Content-Type: application/json' -d '{"customer":"ACME"}'
{"id":"4eb3da5c-6937-4c41-a01a-8e4a779da748","checked":true,"receipt":"sent:ACME","outcome":null}

# service log
checking for ACME
notify: ACME

$ curl -s localhost:8080/notify
[]
"""

PRIVATE = """
<bpmn2:process id="notify" name="Notify customer" isExecutable="true" processType="Private" ...>

# generated NotifyResource after the change: no @POST any more
@GET  @GET @Path("schema")  @GET @Path("/{id}")  @DELETE @Path("/{id}")
@PUT @Path("/{id}")  @PATCH @Path("/{id}")  @GET @Path("/{id}/tasks")

$ curl -s -o /dev/null -w "%{http_code}\\n" -X POST localhost:8080/notify -H 'Content-Type: application/json' -d '{"message":"x"}'
405
"""

SIGNALS = """
<bpmn2:signal id="pickedUp" name="pickedUp"/>
<bpmn2:signal id="cancelled" name="cancelled"/>

<bpmn2:eventBasedGateway id="eg" gatewayDirection="Diverging">...</bpmn2:eventBasedGateway>
<bpmn2:intermediateCatchEvent id="sp" name="Picked up">
  <bpmn2:signalEventDefinition signalRef="pickedUp"/>
</bpmn2:intermediateCatchEvent>
<bpmn2:intermediateCatchEvent id="sc" name="Cancelled">
  <bpmn2:signalEventDefinition signalRef="cancelled"/>
</bpmn2:intermediateCatchEvent>
"""

SIG_API = """
$ curl -s localhost:8080/q/openapi | grep "^  /review"
  /review:
  /review/schema:
  /review/{id}:
  /review/{id}/cancelled:
  /review/{id}/pickedUp:
  /review/{id}/tasks:
"""

SIG_RUN = """
$ curl -s -i -X POST localhost:8080/review/4eb3da5c-.../pickedUp -H 'Content-Type: application/json'
HTTP/1.1 200 OK
{"id":"4eb3da5c-...","checked":true,"receipt":"sent:ACME","outcome":"picked up"}

$ curl -s -i -X POST localhost:8080/review/4eb3da5c-.../cancelled -H 'Content-Type: application/json'
HTTP/1.1 412 Precondition Failed

# a second instance, cancelled this time, with a value in the body
$ curl -s -X POST localhost:8080/review/ca5cfdc6-.../cancelled -H 'Content-Type: application/json' -d '"too late"'
{"id":"ca5cfdc6-...","checked":true,"receipt":"sent:Beta","outcome":"cancelled"}
"""

SIG_SRC = """
// ReviewResource.java, generated
@POST
@Path("/{id}/pickedUp")
... return processService.signalProcessInstance(process, id, null, "pickedUp")
        .orElseThrow(() -> new ClientErrorException(String.format(
            "Process instance %s is not currently accepting signal '%s'", id, "pickedUp"),
            Response.Status.PRECONDITION_FAILED));
"""

COMPLEX = """
<bpmn2:complexGateway id="x" gatewayDirection="Diverging">...</bpmn2:complexGateway>

$ mvn package
[ERROR] ... ProcessCodegenException: Processes with errors are Invalid process: 'com/example/cx.bpmn'.
  Found error: org.kie.kogito.process.validation.ValidationException: Node 'null' [x] Split has no type.
"""
