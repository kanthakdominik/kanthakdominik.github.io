import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


VERIFY_XML = """
<bpmn2:error id="invalid" name="invalid" errorCode="INVALID"/>

<bpmn2:subProcess id="sub" name="Validate">
  <bpmn2:startEvent id="s1"/>
  <bpmn2:exclusiveGateway id="g" name="Valid?" default="ok"/>
  <bpmn2:endEvent id="eErr" name="Invalid">
    <bpmn2:errorEventDefinition errorRef="invalid"/>
  </bpmn2:endEvent>
  <bpmn2:endEvent id="eOk"/>
  <!-- g -> eErr when: return amount == null || amount <= 0; -->
</bpmn2:subProcess>

<bpmn2:boundaryEvent id="bErr" attachedToRef="sub">
  <bpmn2:errorEventDefinition errorRef="invalid"/>
</bpmn2:boundaryEvent>
<!-- bErr -> "Reject", the normal flow after sub -> "Accept" -->
"""

VERIFY_RUN = """
$ curl -s -X POST localhost:8080/verify -H 'Content-Type: application/json' -d '{"amount":5}'
{"id":"fd59d732-fc22-4e0e-a378-9f283f40276b","log":"accepted"}

$ curl -s -X POST localhost:8080/verify -H 'Content-Type: application/json' -d '{"amount":-1}'
{"id":"900c7f0f-4ff1-4911-85aa-322df544c897","log":"rejected"}
"""

PAYMENTS = """
@ApplicationScoped
public class Payments {

    public static volatile boolean gatewayDown = true;   // switched off by POST /gateway/up

    public String charge(Integer amount) {
        if (amount > 1000) {
            throw new IllegalStateException("card declined for " + amount);
        }
        if (amount == 13 && gatewayDown) {
            throw new RuntimeException("payment gateway unavailable");
        }
        System.out.println("charged " + amount);
        return "PAY-" + amount;
    }
}
"""

EXC_XML = """
<bpmn2:error id="declined" name="declined" errorCode="java.lang.IllegalStateException"/>

<bpmn2:serviceTask id="charge" name="Charge card" implementation="Java" operationRef="chargeOp">...</bpmn2:serviceTask>

<bpmn2:boundaryEvent id="eCharge" name="declined" attachedToRef="charge">
  <bpmn2:errorEventDefinition errorRef="declined"/>
</bpmn2:boundaryEvent>
"""

EXC_LOG = """
INFO  DefaultKogitoWorkItemHandler  error workItem WorkItem c1c8c6f7-... [name=com.example.Payments_charge_charge_Handler, ...
	at com.example.Payments.charge(Payments.java:12)
	at com.example.Payments_ClientProxy.charge(Unknown Source)
	at org.kie.kogito.handlers.Payments_charge_charge_Handler.activateWorkItemHandler(...)
	... (about 90 lines)
INFO  WorkItemNodeInstance  exception scope java.lang.IllegalStateException: card declined for 2000
      with exception handlers [java.lang.IllegalStateException ...
"""

COMP_XML = """
<bpmn2:scriptTask id="hotel" name="Book hotel">...</bpmn2:scriptTask>
<bpmn2:boundaryEvent id="cHotel" attachedToRef="hotel">
  <bpmn2:compensateEventDefinition/>
</bpmn2:boundaryEvent>
<bpmn2:scriptTask id="uHotel" name="Cancel hotel" isForCompensation="true">...</bpmn2:scriptTask>
<bpmn2:association id="aH" associationDirection="One" sourceRef="cHotel" targetRef="uHotel"/>

<!-- the same for flight: cFlight -> uFlight -->

<!-- on the error path: compensate everything that has completed -->
<bpmn2:intermediateThrowEvent id="comp" name="Undo bookings">
  <bpmn2:compensateEventDefinition/>
</bpmn2:intermediateThrowEvent>
"""

COMP_RUN = """
$ curl -s -X POST localhost:8080/trip -H 'Content-Type: application/json' -d '{"customer":"anna","amount":500}'
{"id":"a1982038-...","log":"hotel booked > flight booked > confirmed","payment":"PAY-500"}

$ curl -s -i -X POST localhost:8080/trip -H 'Content-Type: application/json' -d '{"customer":"bob","amount":2000}'
HTTP/1.1 201 Created
{"id":"d85b7e4e-...",
 "log":"hotel booked > flight booked > flight cancelled > hotel cancelled > customer notified",
 "payment":null}
"""

START_ERR = """
$ curl -s -i -X POST localhost:8080/trip -H 'Content-Type: application/json' -d '{"customer":"carl","amount":13}'
HTTP/1.1 500 Internal Server Error
{"message":"[trip:c01a6538-... - Charge card:[uuid=charge]] -- payment gateway unavailable",
 "failedNodeId":"charge","id":"c01a6538-21e7-4a94-ab1d-d1e60dd9105d"}

$ curl -s localhost:8080/management/processes/trip/instances/c01a6538-.../error
{"failedNodeId":"start","id":"c01a6538-...","message":"java.lang.RuntimeException - payment gateway unavailable"}

$ curl -s -X POST localhost:8080/gateway/up
gateway up
$ curl -s -i -X POST localhost:8080/management/processes/trip/instances/c01a6538-.../retrigger
HTTP/1.1 400 Bad Request
{"message":"A StartNode does not accept incoming connections!","failedNodeId":"start","id":"c01a6538-..."}

$ curl -s -X POST localhost:8080/management/processes/trip/instances/c01a6538-.../skip
{"id":"c01a6538-...","amount":13,
 "log":"hotel booked > flight booked > hotel booked > flight booked > confirmed",
 "payment":"PAY-13","customer":"carl"}
"""

START_ERR_DB = """
# the same request with kie-addons-quarkus-persistence-jdbc
$ curl -s -X POST localhost:8080/trip -H 'Content-Type: application/json' -d '{"customer":"carl","amount":13}'
{"message":"[trip:fee22103-... - Charge card:[uuid=charge]] -- payment gateway unavailable",
 "failedNodeId":"charge","id":"fee22103-6350-4766-9646-30d4866576bd"}

$ curl -s localhost:8080/management/processes/trip/instances/fee22103-.../error
Process instance with id fee22103-6350-4766-9646-30d4866576bd not found
$ curl -s localhost:8080/trip
[]
"""

ASYNC_MEM = """
# process pay: Prepare -> timer PT1S -> Charge card -> Confirm; in memory
$ curl -s -i -X POST localhost:8080/pay -H 'Content-Type: application/json' -d '{"amount":13}'
HTTP/1.1 201 Created
{"id":"52e572b8-48a8-474e-b181-762862cf7659","log":"prepared","payment":null}

# a second later, in the log:
ERROR NodeInstanceImpl  Error [pay:52e572b8-... - Charge card:[uuid=charge]] -- payment gateway unavailable ...

$ curl -s localhost:8080/management/processes/pay/instances/52e572b8-.../error
Process instance with id 52e572b8-... is not in error state
$ curl -s localhost:8080/management/processes/pay/instances/52e572b8-.../nodeInstances
[{"nodeInstanceId":"2de91694-d3eb-405b-b043-5355723b4902","name":"Charge card","state":1,
  "phase":"activate","phaseStatus":"Activated", ...}]

$ curl -s -X POST localhost:8080/gateway/up
$ curl -s -X POST localhost:8080/management/processes/pay/instances/52e572b8-.../nodeInstances/2de91694-...
{"id":"52e572b8-...","amount":13,"log":"prepared > confirmed","payment":"PAY-13"}
"""

ASYNC_JOBS = """
# the same process with persistence-jdbc and embedded-jobs-jpa
ERROR ErrorHandlingJobTimeoutInterceptor  there was error in job JobDetails[id='f0d92759-...',
      correlationId='ef2b0bd4-...', status=RETRY, retries=1, ...

$ curl -s localhost:8080/management/processes/pay/instances/ef2b0bd4-.../error
{"failedNodeId":"t","id":"ef2b0bd4-...","message":"java.lang.RuntimeException - payment gateway unavailable"}

$ curl -s -X POST localhost:8080/gateway/up
$ curl -s -i -X POST localhost:8080/management/processes/pay/instances/ef2b0bd4-.../retrigger | head -1
HTTP/1.1 500 Internal Server Error
# log: NullPointerException: Cannot invoke "...JobDetails.getId()" because "jobDetails" is null
"""
