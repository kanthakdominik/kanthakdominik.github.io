import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


ORDER = """
package com.example;

public class Order {
    private String number;
    private String customer;
    private double amount;

    // getters and setters for all three fields, toString()
}
"""

VARS = """
<bpmn2:itemDefinition id="_orderItem" structureRef="com.example.Order"/>
<bpmn2:itemDefinition id="_stringItem" structureRef="String"/>
<bpmn2:itemDefinition id="_doubleItem" structureRef="Double"/>
<bpmn2:itemDefinition id="_booleanItem" structureRef="Boolean"/>

<bpmn2:process id="approval" name="Order approval" isExecutable="true" drools:packageName="com.example">
  <bpmn2:property id="order" itemSubjectRef="_orderItem" name="order">
    <bpmn2:extensionElements>
      <drools:metaData name="customTags"><drools:metaValue>input</drools:metaValue></drools:metaData>
    </bpmn2:extensionElements>
  </bpmn2:property>
  <!-- reviewer: String, input;  discount: Double, output;
       approved: Boolean, output;  note: String, internal -->
"""

SCRIPT = """
<bpmn2:scriptTask id="calc" name="Calculate discount" scriptFormat="http://www.java.com/java">
  <bpmn2:script>double d = order.getAmount() &gt;= 1000 ? 0.05 : 0.0;
kcontext.setVariable("discount", d);
kcontext.setVariable("note", "calculated for " + order.getCustomer());
System.out.println("discount for " + order + " = " + d);</bpmn2:script>
</bpmn2:scriptTask>
"""

USERTASK = """
<bpmn2:userTask id="approve" name="Approve order">
  <bpmn2:ioSpecification>
    <bpmn2:dataInput id="approve_TaskName" itemSubjectRef="_stringItem" name="TaskName"/>
    <bpmn2:dataInput id="approve_ActorId" itemSubjectRef="_stringItem" name="ActorId"/>
    <bpmn2:dataInput id="approve_order" itemSubjectRef="_orderItem" name="order"/>
    <bpmn2:dataInput id="approve_discount" itemSubjectRef="_doubleItem" name="discount"/>
    <bpmn2:dataOutput id="approve_approved" itemSubjectRef="_booleanItem" name="approved"/>
    <!-- inputSet / outputSet listing the ids above -->
  </bpmn2:ioSpecification>
  <!-- TaskName = "ApproveOrder", ActorId = "#{reviewer}" (assignments) -->
  <!-- order -> approve_order, discount -> approve_discount (input associations) -->
  <!-- approve_approved -> approved (output association) -->
</bpmn2:userTask>

<bpmn2:sequenceFlow id="yes" sourceRef="gw" targetRef="endOk">
  <bpmn2:conditionExpression xsi:type="bpmn2:tFormalExpression"
      language="http://www.java.com/java">return approved != null &amp;&amp; approved;</bpmn2:conditionExpression>
</bpmn2:sequenceFlow>
"""

MODELS = """
// target/generated-sources/kogito/com/example/
public class ApprovalModelInput  ... {   // what POST accepts
    private String reviewer;
    private Order order;
}
public class ApprovalModelOutput ... {   // what the API returns
    private String id;
    private Boolean approved;
    private Double discount;
}
public class ApprovalModel ... {         // all variables except internal ones
    private String id;
    private Boolean approved;
    private Double discount;
    private String reviewer;
    private Order order;
}
"""

START = """
$ curl -s -i -X POST localhost:8080/approval -H 'Content-Type: application/json' \\
    -d '{"order":{"number":"A-100","customer":"ACME","amount":1500},"reviewer":"anna"}'
HTTP/1.1 201 Created
Location: http://localhost:8080/approval/2f52f808-903f-4419-a426-dada451100b5
{"id":"2f52f808-903f-4419-a426-dada451100b5","approved":null,"discount":0.05}

$ curl -s -X POST "localhost:8080/approval?businessKey=ORD-200" -H 'Content-Type: application/json' \\
    -d '{"order":{"number":"A-200","customer":"Beta","amount":300},"reviewer":"anna"}'
{"id":"343c003a-f2de-4440-9cf7-dad1f25e34ce","approved":null,"discount":0.0}

$ curl -s -X POST localhost:8080/approval -H 'Content-Type: application/json' \\
    -d '{"order":{"number":"A-300","customer":"Gamma","amount":10},"reviewer":"anna","approved":true}'
{"id":"07201c95-7e00-46b8-a953-21100a3ec8d7","approved":null,"discount":0.0}

# service log
discount for Order[A-100, ACME, 1500.0] = 0.05
discount for Order[A-200, Beta, 300.0] = 0.0
discount for Order[A-300, Gamma, 10.0] = 0.0
"""

READ = """
$ curl -s localhost:8080/approval
[{"id":"07201c95-...","approved":null,"discount":0.0},
 {"id":"2f52f808-...","approved":null,"discount":0.05},
 {"id":"343c003a-...","approved":null,"discount":0.0}]

$ curl -s localhost:8080/approval/2f52f808-903f-4419-a426-dada451100b5
{"id":"2f52f808-903f-4419-a426-dada451100b5","approved":null,"discount":0.05}

$ curl -s -o /dev/null -w "%{http_code}\\n" localhost:8080/approval/ORD-200
404

$ curl -s "localhost:8080/approval/2f52f808-.../tasks?user=anna"
[{"id":"06f2dffa-ddd2-4652-83be-465e578838e2","name":"ApproveOrder","state":1,
  "phase":"activate","phaseStatus":"Activated",
  "parameters":{"discount":0.05,"order":{"number":"A-100","customer":"ACME","amount":1500.0}},
  "results":{"approved":null}}]

$ curl -s "localhost:8080/approval/2f52f808-.../tasks?user=bob"
[]
"""

CHANGE = """
$ curl -s -X PATCH localhost:8080/approval/2f52f808-... -H 'Content-Type: application/json' -d '{"discount":0.1}'
{"id":"2f52f808-...","approved":null,"discount":0.05}

$ curl -s -X PUT localhost:8080/approval/2f52f808-... -H 'Content-Type: application/json' \\
    -d '{"reviewer":"bob","order":{"number":"A-100","customer":"ACME","amount":1600}}'
{"id":"2f52f808-...","approved":null,"discount":null}

$ curl -s "localhost:8080/approval/2f52f808-.../tasks?user=anna"
[{"id":"06f2dffa-...","name":"ApproveOrder",...,
  "parameters":{"discount":0.05,"order":{"number":"A-100","customer":"ACME","amount":1500.0}},...}]
"""

COMPLETE = """
$ curl -s -i -X POST "localhost:8080/approval/343c003a-.../ApproveOrder/608ca500-...?user=bob" \\
    -H 'Content-Type: application/json' -d '{"approved":true}'
HTTP/1.1 500 Internal Server Error
# service log:
# NotAuthorizedException: this work item 608ca500-... is not allows by this owner anna or null

$ curl -s -i -X POST "localhost:8080/approval/343c003a-.../ApproveOrder/608ca500-...?user=anna" \\
    -H 'Content-Type: application/json' -d '{"approved":true}'
HTTP/1.1 200 OK
{"id":"343c003a-f2de-4440-9cf7-dad1f25e34ce","approved":true,"discount":0.0}

$ curl -s -o /dev/null -w "%{http_code}\\n" localhost:8080/approval/343c003a-...
404

$ curl -s -i -X DELETE localhost:8080/approval/07201c95-...
HTTP/1.1 200 OK
{"id":"07201c95-7e00-46b8-a953-21100a3ec8d7","approved":null,"discount":0.0}
"""

HANDLER = """
<dependency>
  <groupId>org.kie</groupId>
  <artifactId>kie-addons-quarkus-rest-exception-handler</artifactId>
</dependency>
"""

FORBIDDEN = """
$ curl -s -i -X POST "localhost:8080/approval/a8d53f3e-.../ApproveOrder/e1998b68-...?user=bob" ...
HTTP/1.1 403 Forbidden
{"message":"this work item e1998b68-3df6-43a4-b9fd-7d4a3b7c84b0 is not allows by this owner anna or null"}

$ curl -s -i localhost:8080/approval/nope
HTTP/1.1 404 Not Found

$ curl -s -i -X POST localhost:8080/approval -H 'Content-Type: application/json' -d '{"order":{"amount":"abc"}}'
HTTP/1.1 400 Bad Request
"""

FAIL = """
$ curl -s -i -X POST localhost:8080/approval -H 'Content-Type: application/json' -d '{}'
HTTP/1.1 500 Internal Server Error
{"message":"[approval:9ef5e169-... - Calculate discount:[uuid=calc]] -- Cannot invoke
  \\"com.example.Order.getAmount()\\" because \\"<local1>\\" is null",
 "failedNodeId":"calc","id":"9ef5e169-a2cd-4cab-a184-aac1e156bf6d"}

$ curl -s localhost:8080/approval
[{"id":"9ef5e169-...","approved":null,"discount":null},
 {"id":"684b7d6b-...","approved":null,"discount":null},
 {"id":"c308d9b7-...","approved":null,"discount":null},
 {"id":"2f18373f-...","approved":null,"discount":null}]
"""

RETRY = """
// target/generated-sources/kogito/com/example/ApprovalResource.java
@POST
@jakarta.transaction.Transactional()
@org.eclipse.microprofile.faulttolerance.Retry()
public Response createResource_approval(...) { ... }
"""

RETRY_FIX = """
# application.properties (read at build time by the generator)
kogito.faultToleranceEnabled=false
"""

RETRY_AFTER = """
$ grep -c Retry target/generated-sources/kogito/com/example/ApprovalResource.java
0
$ curl -s -X POST localhost:8080/approval -H 'Content-Type: application/json' -d '{}'
{"message":"[approval:5b213a99-... - Calculate discount:[uuid=calc]] -- Cannot invoke ..."}
$ curl -s localhost:8080/approval
[{"id":"5b213a99-6b92-4e88-bd02-f14fd7f63019","approved":null,"discount":null}]

$ curl -s localhost:8080/management/processes/approval/instances/066dbdcd-.../error
{"failedNodeId":"start","id":"066dbdcd-...",
 "message":"java.lang.NullPointerException - Cannot invoke \\"com.example.Order.getAmount()\\" because \\"<local1>\\" is null"}
"""
