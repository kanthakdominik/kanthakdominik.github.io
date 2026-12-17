import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


C7_BPMN = """
<bpmn:process id="c7order" name="C7 order" isExecutable="true">
  <bpmn:startEvent id="start"/>
  <bpmn:sequenceFlow id="f1" sourceRef="start" targetRef="charge"/>
  <bpmn:serviceTask id="charge" name="Charge" camunda:class="com.example.ChargeDelegate"/>
  <bpmn:sequenceFlow id="f2" sourceRef="charge" targetRef="big"/>
  <bpmn:exclusiveGateway id="big" name="Big order?" default="fSmall"/>
  <bpmn:sequenceFlow id="fBig" sourceRef="big" targetRef="review">
    <bpmn:conditionExpression xsi:type="bpmn:tFormalExpression">${amount &gt; 1000}</bpmn:conditionExpression>
  </bpmn:sequenceFlow>
  <bpmn:sequenceFlow id="fSmall" sourceRef="big" targetRef="end"/>
  <bpmn:userTask id="review" name="Review" camunda:assignee="anna" camunda:formKey="embedded:app:review.html"/>
  <bpmn:sequenceFlow id="f3" sourceRef="review" targetRef="end"/>
  <bpmn:endEvent id="end"/>
</bpmn:process>
"""

C7_ERRORS = """
# build 1
ProcessParsingValidationException: Unknown gateway direction: null
# build 2 (after gatewayDirection="Diverging")
ValidationException: This type of node [end, End] cannot have more than one incoming connection!
# build 3 (after a converging gateway before the end event)
ProcessParsingValidationException: No interfaces found
# build 4 (after implementation="Java" with interface and operation, without <property> for amount)
java.lang.IllegalArgumentException: java.lang.ClassNotFoundException: Double
"""

C7_JUEL = """
# build 5 passes; the JUEL condition fails only at run time
$ curl -s -X POST -H 'Content-Type: application/json' localhost:8080/c7order -d '{"amount":200}'
{"message":"[c7order:675230d2-b111-4c9b-a300-0d9a6500fa28 - Big order?:[uuid=big]] -- Exception when trying to evaluate constraint fBig in split Big order?","failedNodeId":"big","id":"675230d2-b111-4c9b-a300-0d9a6500fa28"}
"""

C7_FIXES = """
<bpmn:property id="amount" itemSubjectRef="_d" name="amount"/>
<bpmn:property id="paid" itemSubjectRef="_b" name="paid"/>

<bpmn:exclusiveGateway id="big" name="Big order?" default="fSmall" gatewayDirection="Diverging"/>

<bpmn:conditionExpression xsi:type="bpmn:tFormalExpression"
    language="http://www.java.com/java">return amount &gt; 1000;</bpmn:conditionExpression>

<bpmn:exclusiveGateway id="join" gatewayDirection="Converging"/>

<bpmn:serviceTask id="charge" name="Charge" implementation="Java" operationRef="chargeOp">
  <!-- ioSpecification: Parameter <- amount, Result -> paid -->
</bpmn:serviceTask>
"""

C7_ASSIGNEE = """
# camunda:assignee="anna" is silently ignored
$ curl -s "localhost:8080/usertasks/instance?user=anna"
[]
$ curl -s "localhost:8080/usertasks/instance"
[]
$ curl -s "localhost:8080/c7order/$I/tasks?user=bob"
[{"id":"0ee7b53f-e38b-4a33-8220-17b40ea67fb2","name":"Review","state":1,"phase":"activate","phaseStatus":"Activated","parameters":{},"results":{}}]

# after ActorId = anna in the task ioSpecification
$ curl -s "localhost:8080/usertasks/instance?user=anna"
# -> 1 task: Review, Reserved, actualOwner anna
"""

J7_COLLISION = """
[error]: Build step io.quarkus.resteasy.reactive.server.deployment.ResteasyReactiveProcessor#setupEndpoints threw an exception:
jakarta.enterprise.inject.spi.DeploymentException: POST /evaluation is declared by :
Evaluation.src.main.resources.EvaluationResource#completeTask_PerformanceEvaluation_0 consumes application/json, produces application/json
Evaluation.src.main.resources.EvaluationResource#completeTask_PerformanceEvaluation_1 consumes application/json, produces application/json
Evaluation.src.main.resources.EvaluationResource#completeTask_PerformanceEvaluation_2 consumes application/json, produces application/json
"""

J7_RUN = """
$ curl -s -X POST -H 'Content-Type: application/json' localhost:8080/evaluation \\
    -d '{"employee":"krisv","reason":"yearly"}'
{"message":"Unable to execute Assignment","failedNodeId":"_D3E17247-1D94-47D8-93AD-D645E317B736","id":"00a4ff37-d937-4ff5-8328-888dcdb82bcd"}

$ curl -s -X POST -H 'Content-Type: application/json' localhost:8080/evaluation \\
    -d '{"employee":"krisv","reason":"yearly","initiator":"mary"}'
{"id":"068ea324-56d2-4b30-83e9-a5be9cfdd395","reason":"yearly","performance":null,"initiator":"mary","employee":"krisv"}

# tasks: (taskName, status, owner or groups)
krisv : ('SelfEvaluation', 'Reserved', 'krisv', {'reason': 'yearly'})
self complete 200
PM    : ('PMEvaluation', 'Ready', ['PM'])
HR    : ('HREvaluation', 'Ready', ['HR'])
pm complete 200
hr complete 200
"""

KIE_SERVER = """
# jBPM 7, KIE Server (kjar deployed as container "evaluation_1.0")
POST /kie-server/services/rest/server/containers/evaluation_1.0/processes/evaluation/instances
GET  /kie-server/services/rest/server/queries/tasks/instances/pot-owners
PUT  /kie-server/services/rest/server/containers/evaluation_1.0/tasks/{taskId}/states/completed

# Apache KIE 10.2, generated from the model
POST /evaluation
GET  /usertasks/instance?user=...&group=...
POST /usertasks/instance/{taskId}/transition   {"transitionId":"complete","data":{...}}
"""
