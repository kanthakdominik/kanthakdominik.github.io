import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


POM = """
<dependency>
  <groupId>io.quarkus</groupId>
  <artifactId>quarkus-messaging-kafka</artifactId>
</dependency>
<dependency>
  <groupId>org.kie</groupId>
  <artifactId>kie-addons-quarkus-messaging</artifactId>
</dependency>
"""

PROPS = """
kafka.bootstrap.servers=localhost:9092

mp.messaging.incoming.orders.connector=smallrye-kafka
mp.messaging.incoming.orders.topic=orders
mp.messaging.incoming.orders.value.deserializer=org.apache.kafka.common.serialization.StringDeserializer

mp.messaging.incoming.payments.connector=smallrye-kafka
mp.messaging.incoming.payments.topic=payments
mp.messaging.incoming.payments.value.deserializer=org.apache.kafka.common.serialization.StringDeserializer

mp.messaging.outgoing.shipments.connector=smallrye-kafka
mp.messaging.outgoing.shipments.topic=shipments
mp.messaging.outgoing.shipments.value.serializer=org.apache.kafka.common.serialization.StringSerializer
"""

START_XML = """
<bpmn2:itemDefinition id="_order" structureRef="com.example.Order"/>
<bpmn2:message id="mOrders" itemRef="_order" name="orders"/>

<bpmn2:startEvent id="start" name="Order received">
  <bpmn2:dataOutput id="start_ev" itemSubjectRef="_order" name="event"/>
  <bpmn2:dataOutputAssociation>
    <bpmn2:sourceRef>start_ev</bpmn2:sourceRef>
    <bpmn2:targetRef>order</bpmn2:targetRef>
  </bpmn2:dataOutputAssociation>
  <bpmn2:outputSet><bpmn2:dataOutputRefs>start_ev</bpmn2:dataOutputRefs></bpmn2:outputSet>
  <bpmn2:messageEventDefinition drools:msgref="orders" messageRef="mOrders"/>
</bpmn2:startEvent>
"""

GENERATED = """
$ ls target/generated-sources/kogito/com/example/
OrderMessageConsumer_start.java     # reads the "orders" channel, starts the process
OrderMessageConsumer_wait.java      # reads "payments", delivers to waiting instances
OrderMessageProducer_end.java       # writes to "shipments"
OrderModel.java  OrderProcess.java  OrderResource.java  ...
"""

START_RUN = """
$ kafka-console-producer.sh --bootstrap-server localhost:9092 --topic orders
{"specversion":"1.0","id":"e3","source":"/shop","type":"orders","data":{"id":"A-1","amount":120}}
{"specversion":"1.0","id":"e4","source":"/shop","type":"orders","data":{"id":"A-2","amount":80}}

# service log
order A-1 for 120 waits for payment, instance bfd58d1f-ab47-418d-9447-61c374a2257d
order A-2 for 80 waits for payment, instance bfd81112-1e2a-46e9-beb4-7aa96f27d67a

$ curl -s localhost:8080/order
[{"id":"bfd58d1f-...","payment":null},{"id":"bfd81112-...","payment":null}]
"""

OUT = """
$ kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic shipments --from-beginning
{"specversion":"1.0",
 "id":"26ce2b71-501e-4919-a792-bb9dc7efd807",
 "source":"/process/order",
 "type":"shipments",
 "time":"2026-12-17T04:19:35.994843184Z",
 "kogitoproctype":"BPMN",
 "kogitoprocinstanceid":"bfd81112-1e2a-46e9-beb4-7aa96f27d67a",
 "kogitoprocist":"Active",
 "kogitoprocversion":"1.0",
 "kogitoprocid":"order",
 "data":{"id":"A-2","amount":80,"status":"paid 80"}}
"""

BROADCAST = """
# two orders wait: A-1 and A-2; a payment for A-2 arrives
$ kafka-console-producer.sh --bootstrap-server localhost:9092 --topic payments
{"specversion":"1.0","id":"p1","source":"/bank","type":"payments","data":{"orderId":"A-2","paid":80}}

order A-1 got payment for A-2: 80
order A-2 got payment for A-2: 80

$ curl -s localhost:8080/order
[]
"""

PROCREF = """
# orders B-1 and B-2 wait; the payment names the instance of B-2
{"specversion":"1.0","id":"p2","source":"/bank","type":"payments",
 "kogitoprocrefid":"ee9491dc-95a7-4ee7-a5f0-75b39524c56d",
 "data":{"orderId":"B-2","paid":20}}

order B-2 got payment for B-2: 20

$ curl -s localhost:8080/order
[{"id":"351919b0-21d4-433b-bf12-1404d2b77502","payment":null}]      # B-1 still waits
"""

INTERNAL = """
[ERROR] ... KieMemoryCompilerException: [com/example/OrderMessageConsumer_wait.java (51:18) : cannot find symbol
[ERROR]   symbol:   method setPayment(com.example.Payment)
[ERROR]   location: variable model of type com.example.OrderModel]
"""

CORR_XML = """
<bpmn2:correlationProperty id="cpOrderId" name="orderId" type="_s">
  <bpmn2:correlationPropertyRetrievalExpression messageRef="mOrders">
    <bpmn2:messagePath xsi:type="bpmn2:tFormalExpression" evaluatesToTypeRef="_s">id</bpmn2:messagePath>
  </bpmn2:correlationPropertyRetrievalExpression>
  <bpmn2:correlationPropertyRetrievalExpression messageRef="mPayments">
    <bpmn2:messagePath xsi:type="bpmn2:tFormalExpression" evaluatesToTypeRef="_s">orderId</bpmn2:messagePath>
  </bpmn2:correlationPropertyRetrievalExpression>
</bpmn2:correlationProperty>

<bpmn2:collaboration id="collab">
  <bpmn2:participant id="pt" name="Order" processRef="order"/>
  <bpmn2:correlationKey id="ck" name="orderKey">
    <bpmn2:correlationPropertyRef>cpOrderId</bpmn2:correlationPropertyRef>
  </bpmn2:correlationKey>
</bpmn2:collaboration>

<bpmn2:process id="order" ...>
  <bpmn2:correlationSubscription id="cs" correlationKeyRef="ck">
    <bpmn2:correlationPropertyBinding correlationPropertyRef="cpOrderId">
      <bpmn2:dataPath xsi:type="bpmn2:tFormalExpression" evaluatesToTypeRef="_s">order.id</bpmn2:dataPath>
    </bpmn2:correlationPropertyBinding>
  </bpmn2:correlationSubscription>
  ...
"""

CORR_ERRORS = """
# without evaluatesToTypeRef on messagePath
java.lang.NullPointerException: Cannot invoke "org.jbpm.bpmn2.core.ItemDefinition.getStructureRef()" ...
    at org.jbpm.bpmn2.xml.CorrelationPropertyHandler.buildMessagePathExpression(...)

# without the participant in the collaboration
java.lang.IllegalStateException: Correlation ck does not exist
    at org.jbpm.process.core.correlation.CorrelationManager.subscribeTo(...)
"""

CORR_GEN = """
// OrderProcess.java
factory.newCorrelationKey("ck", "orderKey");
factory.newCorrelationProperty("ck", "mOrders", "cpOrderId",
        new org.jbpm.process.instance.impl.MVELInterpretedReturnValueEvaluator("id"));
factory.newCorrelationProperty("ck", "mPayments", "cpOrderId",
        new org.jbpm.process.instance.impl.MVELInterpretedReturnValueEvaluator("orderId"));
"""

CORR_RUN = """
order C-1 for 11 waits for payment, instance b09f4a03-7353-44c1-8fb2-68e0cd8ff86e
order C-2 for 22 waits for payment, instance 894d21a4-bc73-4a37-ac9e-f22baf344256

# payment for C-2, without kogitoprocrefid
{"specversion":"1.0","id":"p3","source":"/bank","type":"payments","data":{"orderId":"C-2","paid":22}}
order C-2 got payment for C-2: 22

# payment for an order that does not exist
{"specversion":"1.0","id":"p4","source":"/bank","type":"payments","data":{"orderId":"X-9","paid":5}}
# nothing in the log, no error, C-1 still waits
"""

POISON = """
$ echo '{"id":"B-3","amount":30}' | kafka-console-producer.sh --bootstrap-server localhost:9092 --topic orders

ERROR SRMSG00201: Error caught while processing a message in method org.kie.kogito.app.OrdersTxEventReceiver#onEvent:
      java.io.UncheckedIOException: ... MismatchedInputException: Missing mandatory specversion attribute

# a correct order B-4 sent afterwards is not consumed
$ curl -s localhost:8080/q/health
"status": "DOWN"
  SmallRye Reactive Messaging - liveness check DOWN
    {"payments":"[OK]","orders":"[KO] - ... Missing mandatory specversion attribute", ...}

# after a restart: the same message is read again, the channel goes down again
SRMSG18256: Initialize record store for topic-partition 'orders-0' at position 5.
$ kafka-consumer-groups.sh --describe --group msg-jbpm
TOPIC   PARTITION CURRENT-OFFSET LOG-END-OFFSET LAG
orders  0         6              8              2
"""

DLQ = """
# application.properties
mp.messaging.incoming.orders.failure-strategy=dead-letter-queue
mp.messaging.incoming.payments.failure-strategy=dead-letter-queue
"""

DLQ_RUN = """
order B-4 for 40 waits for payment, instance 3f399f0f-9e2c-4ab4-80f1-9d5046492750

$ curl -s localhost:8080/q/health
"status": "UP"

$ kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic dead-letter-topic-orders --from-beginning
{"id":"B-3","amount":30}
"""
