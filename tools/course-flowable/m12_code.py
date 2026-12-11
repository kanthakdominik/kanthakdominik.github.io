import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


POM = """
<dependency>
  <groupId>org.flowable</groupId>
  <artifactId>flowable-spring-boot-starter</artifactId>   <!-- includes the Event Registry -->
  <version>8.0.0</version>
</dependency>
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-kafka</artifactId>
</dependency>
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-jackson</artifactId>   <!-- Jackson 3 ObjectMapper bean -->
</dependency>
"""

NO_MAPPER = """
Error creating bean with name 'kafkaChannelDefinitionProcessor' ...
No qualifying bean of type 'tools.jackson.databind.ObjectMapper' available
"""

EVENT_PAID = """
{
  "key": "orderPaid",
  "name": "Order paid",
  "correlationParameters": [
    { "name": "orderId", "type": "string" }
  ],
  "payload": [
    { "name": "orderId", "type": "string" },
    { "name": "amount", "type": "double" }
  ]
}
"""

CHANNEL_IN = """
{
  "key": "paymentsInbound",
  "category": "channel",
  "name": "Payments inbound",
  "channelType": "inbound",
  "type": "kafka",
  "deserializerType": "json",
  "topics": ["payments"],
  "channelEventKeyDetection": { "jsonField": "type" }
}
"""

CHANNEL_SWAP = """
FlowableEventJsonException: Not supported kafka channel model type was found inbound
"""

FILES = """
src/main/resources/eventregistry/
├── orderPlaced.event
├── orderPaid.event
├── orderShipped.event
├── orders.channel        inbound,  topic orders,   key: fixedValue orderPlaced
├── payments.channel      inbound,  topic payments, key: jsonField type
└── shipping.channel      outbound, topic shipping
"""

START = """
<startEvent id="placed">
  <extensionElements>
    <flowable:eventType>orderPlaced</flowable:eventType>
    <flowable:channelKey>ordersInbound</flowable:channelKey>
    <flowable:eventOutParameter source="orderId" target="orderId"/>
    <flowable:eventOutParameter source="customer" target="customer"/>
    <flowable:eventOutParameter source="total" target="total"/>
    <flowable:startEventCorrelationConfiguration>storeAsUniqueReferenceId</flowable:startEventCorrelationConfiguration>
  </extensionElements>
</startEvent>
"""

UNIQUE = """
// orderPlaced.event gets a correlation parameter
"correlationParameters": [ { "name": "orderId", "type": "string" } ]

// the same message twice on the orders topic
without storeAsUniqueReferenceId:   2 instances for ORD-13
with storeAsUniqueReferenceId:      1 instance  for ORD-14
                                    referenceType = event-to-bpmn-2.0-process
"""

CATCH = """
<intermediateCatchEvent id="paid">
  <extensionElements>
    <flowable:eventType>orderPaid</flowable:eventType>
    <flowable:eventCorrelationParameter name="orderId" value="${orderId}"/>
    <flowable:eventOutParameter source="amount" target="paidAmount"/>
  </extensionElements>
</intermediateCatchEvent>
"""

FLOW_LOG = """
payments  ← {"type":"orderPaid","orderId":"ORD-999","amount":10}
            ORD-12 still at [paid]
payments  ← {"type":"orderPaid","orderId":"ORD-12","amount":99.5}
            ORD-12 at [done], paidAmount = 99.5
payments  ← {"type":"refund","orderId":"ORD-13"}
            ERROR No event model found for event key refund   (10 attempts, then skipped)
"""

SEND = """
<serviceTask id="ship" flowable:type="send-event">
  <extensionElements>
    <flowable:eventType>orderShipped</flowable:eventType>
    <flowable:channelKey>shippingOutbound</flowable:channelKey>
    <flowable:eventInParameter source="${orderId}" target="orderId"/>
    <flowable:eventInParameter source="DHL" target="carrier"/>
  </extensionElements>
</serviceTask>
"""

CHANNEL_OUT = """
{
  "key": "shippingOutbound",
  "category": "channel",
  "name": "Shipping outbound",
  "channelType": "outbound",
  "type": "kafka",
  "serializerType": "json",
  "topic": "shipping"
}
"""

COMPOSE = """
services:
  kafka:
    image: apache/kafka:4.1.1      # single node in KRaft mode, no ZooKeeper
    ports:
      - "9092:9092"
"""

YAML = """
spring:
  kafka:
    bootstrap-servers: localhost:9092
    consumer:
      auto-offset-reset: earliest
"""
