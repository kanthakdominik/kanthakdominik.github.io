import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm12_code.py'))
code = C['code']

M = dict(
n=12, t="Event Registry", short="Events", track="Integrations",
intro="The Flowable Event Registry connects processes and cases to message brokers. This module shows event and channel definitions, starting a process from a Kafka message, waiting for an event with correlation, sending events, and the traps found in tests against a real broker: a missing ObjectMapper, duplicate instances and messages sent before a transaction was rolled back.",
lessons=[
("Why an event registry", r"""
<p>The BPMN message events from module 8 have one weakness: the engine does not know where a message comes from. Someone has to take it off a queue, find the right instance and call <code>messageEventReceived</code>. Every project writes this glue code again, and it usually has a few bugs. The Event Registry moves that work into the engine. You describe in JSON files what an event looks like and which channel it arrives on, and the engine listens on the channel, recognises the event, pulls the data out of it and matches it to waiting instances.</p>
<table>
<thead><tr><th></th><th>BPMN message</th><th>Event Registry</th></tr></thead>
<tbody>
<tr><td>Who takes the message from the broker</td><td>Your code</td><td>The engine, through a channel</td></tr>
<tr><td>Who finds the instance</td><td>Your code (a subscription query)</td><td>The engine, through correlation parameters</td></tr>
<tr><td>Data description</td><td>None, you pass variables by hand</td><td>An event definition with fields and types</td></tr>
<tr><td>Transports</td><td>Anything, since you do it all yourself</td><td>Kafka, JMS, RabbitMQ</td></tr>
<tr><td>Sending</td><td>Your own service task</td><td>A task of type <code>send-event</code></td></tr>
</tbody>
</table>
<p>The registry works in BPMN processes and in CMMN cases. The full <code>flowable-spring-boot-starter</code> already includes it. On top of that you need a client for the chosen broker, Kafka in our example:</p>
""" + code('xml', C['POM']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>The missing ObjectMapper</b></div><p>The first start of the application without <code>spring-boot-starter-jackson</code> ends in a Spring context error. Flowable 8 uses Jackson 3 (package <code>tools.jackson</code>) and expects a ready <code>ObjectMapper</code> bean. Spring Boot 4 moved the Jackson auto-configuration into its own starter, so the Kafka starter alone does not bring it. The message is long, but its end says it all:</p></aside>
""" + code('text', C['NO_MAPPER']) + r"""
<p>Two words come back throughout this module. An <strong>event</strong> describes the content: a key, fields with types, and which fields are used for correlation. A <strong>channel</strong> describes the route: the transport type, the direction, the topic or queue, how to read the content and how to recognise which event has arrived. One channel can carry several kinds of events, and one event can arrive over several channels.</p>
"""),
("Event and channel definitions", r"""
<p>The engine reads definitions from the <code>eventregistry/</code> folder in the application resources (setting <code>flowable.eventregistry.resource-location</code>, by default <code>classpath*:/eventregistry/</code>). Files ending in <code>.event</code> describe events, and <code>.channel</code> files describe channels. The example in this module has six of them:</p>
""" + code('text', C['FILES']) + r"""
<h4>The event</h4>
<p>An event definition has a key that process models use, a list of content fields (<code>payload</code>) and a list of correlation parameters. A correlation parameter is a field the engine uses to match the event to a waiting instance. Here a payment points to its order through <code>orderId</code>:</p>
""" + code('json', C['EVENT_PAID']) + r"""
<h4>The inbound channel</h4>
<p>The channel says where to read from and how to recognise the event. The <code>payments</code> topic carries JSON messages, and the kind of event is written in the <code>type</code> field of each message:</p>
""" + code('json', C['CHANNEL_IN']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>channelType and type are easy to swap</b></div><p>The <code>channelType</code> field is the direction (<code>inbound</code> or <code>outbound</code>), and the <code>type</code> field is the transport (<code>kafka</code>, <code>jms</code>, <code>rabbit</code>). With the values swapped the application does not start, and the message is confusing, because it talks about a "channel model type" that is not supported:</p></aside>
""" + code('text', C['CHANNEL_SWAP']) + r"""
<p>Event recognition (<code>channelEventKeyDetection</code>) comes in several variants. Pick the one that fits the format of the sender's messages:</p>
<table>
<thead><tr><th>Variant</th><th>When to use it</th></tr></thead>
<tbody>
<tr><td><code>fixedValue</code></td><td>The topic carries one kind of event only, for example <code>orders</code> always carries <code>orderPlaced</code>.</td></tr>
<tr><td><code>jsonField</code></td><td>The kind of event is in a top-level field of the JSON message.</td></tr>
<tr><td><code>jsonPointerExpression</code></td><td>The kind is deeper in the structure, for example <code>/meta/type</code>.</td></tr>
<tr><td><code>xmlXPathExpression</code></td><td>The messages are XML.</td></tr>
<tr><td><code>delegateExpression</code></td><td>The rule is more complex and you write it in Java as a bean.</td></tr>
</tbody>
</table>
<p>Each Kafka channel gets its own consumer in a group named <code>org.flowable.eventregistry.kafka.ChannelKafkaListenerEndpointContainer#&lt;channel key&gt;</code>, unless you set a <code>groupId</code> field in the channel. This matters with several application nodes: all nodes with the same channel definition belong to one group, so only one of them receives each message. The channel definition can also set, among others, <code>topicPattern</code> instead of a list of topics, and <code>concurrency</code>, the number of consumer threads.</p>
"""),
("Starting a process from an event", r"""
<p>A start event with the <code>flowable:eventType</code> extension creates a process instance for every matching event. The <code>eventOutParameter</code> entries copy content fields into process variables. The <code>channelKey</code> element limits the start to one channel:</p>
""" + code('xml', C['START']) + r"""
<p>After deployment there is nothing to call. In the test, the message <code>{"orderId":"ORD-12","customer":"ACME","total":99.5}</code> sent to the <code>orders</code> topic started a process instance within a second, with the variables <code>orderId</code>, <code>customer</code> and <code>total</code>.</p>
<h4>Duplicates</h4>
<p>Message brokers usually guarantee "at least once" delivery. The same message can arrive twice, for example when the producer resends after losing an acknowledgement. Without extra configuration each copy starts its own process, so the customer gets two parcels. Flowable has the <code>startEventCorrelationConfiguration</code> setting with the value <code>storeAsUniqueReferenceId</code> for this. The engine then computes a reference id from the event's correlation parameters, stores it on the instance and does not start a second instance with the same id. The condition: the start event's definition must have a correlation parameter.</p>
""" + code('text', C['UNIQUE']) + r"""
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>A duplicate is detected by content, not by message</b></div><p>The engine does not remember which Kafka messages it has already read. It compares the value of <code>orderId</code>. Two different messages about the same order also give one instance, and a repeated order with a new number gives a second one. Pick the correlation parameter so that it really identifies the business case.</p></aside>
"""),
("Waiting for an event and correlation", r"""
<p>The order process waits for a payment. An intermediate catch event with an event type works like a message event, but the engine does the correlation. The <code>eventCorrelationParameter</code> says: accept only an <code>orderPaid</code> whose <code>orderId</code> field equals my <code>orderId</code> variable.</p>
""" + code('xml', C['CATCH']) + r"""
<p>When an instance reaches this event, the engine stores a subscription in the <code>ACT_RU_EVENT_SUBSCR</code> table. The subscription type is the event key, and the configuration field holds a hash of the correlation values, not the values themselves. This makes matching an incoming event a single simple query, however many instances are waiting. The test run with three messages on the <code>payments</code> topic:</p>
""" + code('text', C['FLOW_LOG']) + r"""
<ol>
<li>The payment for another order was received and recognised, but it matched no subscription. The engine skipped it without an error.</li>
<li>The payment for <code>ORD-12</code> matched. The instance moved on, and the amount went into the <code>paidAmount</code> variable.</li>
<li>The message with the key <code>refund</code>, for which there is no definition, ended in an error in the log. Spring Kafka's default error handling retried it ten times about half a second apart, then skipped it, and the consumer read on.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>An event with no receiver is lost</b></div><p>An event that arrives before the instance reaches the catch event is not buffered. If the payment can overtake the process, for example when there is an asynchronous task before the wait, consider an event sub-process or a CMMN case that listens from the start. Messages with an unknown key are also lost after the retries. If they matter, configure a dead letter topic in Spring Kafka.</p></aside>
<p>The same kind of wait exists in CMMN as an <code>eventListener</code> with an event type. A case can also start from an event, just like the process in the previous lesson.</p>
"""),
("Sending events", r"""
<p>The other direction is a service task of type <code>send-event</code>. The <code>eventInParameter</code> entries build the event content from expressions and constants, and the outbound channel says where to send it:</p>
""" + code('xml', C['SEND']) + code('json', C['CHANNEL_OUT']) + r"""
<p>In the test the message <code>{"orderId":"ORD-12","carrier":"DHL"}</code> appeared on the <code>shipping</code> topic. The fields go into the JSON under the names from the <code>target</code> attribute.</p>
<h4>Sending and the transaction</h4>
<p>A message on Kafka is not part of the engine's database transaction. The test showed this directly: after the <code>send-event</code> task there was a script that threw an exception. The transaction was rolled back and the process returned to its state before the task, but the message was already on the topic. The send ran in an asynchronous job, so the engine retried the job and sent the event again each time. The receiver got several copies about an order that the process formally never shipped.</p>
<ol>
<li>Put a transaction boundary right after the send: set <code>flowable:async="true"</code> on the next element. A failure in the rest of the process then neither rolls back the send nor repeats it.</li>
<li>Do not put steps that often fail before the send in the same transaction. When such a step is needed, separate it with an asynchronous boundary.</li>
<li>Design receivers to be idempotent. Even with good transaction boundaries, a retry of the job that sends can send the event a second time.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>At least once in both directions</b></div><p>The Event Registry does not give "exactly once" delivery, neither in nor out. On the way in you are protected by <code>storeAsUniqueReferenceId</code> at the start and by the subscription that disappears after the first match. On the way out only the process design and the receiver protect you.</p></aside>
"""),
("Example with Kafka in Docker", r"""
<p>The whole example from this module runs locally with one container. The <code>apache/kafka</code> image runs in KRaft mode, without ZooKeeper, and a single node is enough for learning and tests:</p>
""" + code('yaml', C['COMPOSE']) + r"""
<p>The Spring Boot application needs the broker address. The <code>auto-offset-reset: earliest</code> setting makes a new consumer group read the topic from the beginning, so a message sent before the application started is processed too:</p>
""" + code('yaml', C['YAML']) + r"""
<ol>
<li>Start the broker with <code>docker compose up -d</code>.</li>
<li>Start the application. The engine reads the definitions from <code>eventregistry/</code>, creates consumers for the inbound channels and deploys the process.</li>
<li>Send an order with the Kafka console producer and check in REST or in code that an instance was created.</li>
<li>Send a payment with the same <code>orderId</code> and watch the <code>shipping</code> topic with the console consumer.</li>
</ol>
<p>The broker needs no manual setup: topics are created automatically on first use. In production this setting is usually off and the platform team creates topics with the right number of partitions and replicas. The number of partitions limits the useful <code>concurrency</code> value in a channel, because one partition is read by one thread at a time.</p>
<p>In automated tests, Testcontainers with its Kafka module can replace the fixed container. Module 15 shows how to test processes, including ones that wait for events.</p>
"""),
],
quiz=[
("What does the Event Registry do for you compared with a BPMN message?", ["It only stores messages in history", "It takes messages from the broker, recognises the event and matches it to an instance", "It replaces the message broker", "It translates BPMN into CMMN"], 1, "The glue code between the queue and the engine goes away."),
("Why did the application not start without spring-boot-starter-jackson?", ["No database driver", "No Jackson 3 ObjectMapper bean", "No Kafka topic", "Wrong Java version"], 1, "Spring Boot 4 moved the Jackson auto-configuration into its own starter."),
("What does the channelType field mean in a channel definition?", ["The transport, for example kafka", "The direction: inbound or outbound", "The content format", "The topic name"], 1, "The transport is the type field; swapping them gives an error about an unsupported channel model type."),
("Which recognition variant fits a topic that carries only orders?", ["jsonField", "fixedValue", "xmlXPathExpression", "delegateExpression"], 1, "A fixed value does not need to read the content."),
("What does storeAsUniqueReferenceId on a start event give you?", ["A faster start", "One instance for events with the same correlation values", "The message stored in a table", "Exactly-once delivery from Kafka"], 1, "The engine compares an id computed from the correlation parameters, not the message itself."),
("What happened to a payment for an order nobody was waiting for?", ["An error and retries", "It was skipped without an error", "It started a new process", "It waits in a buffer"], 1, "A recognised event with no matching subscription is skipped."),
("What did the test see when the transaction was rolled back after an event was sent?", ["The message disappeared from the topic", "The message stayed, and job retries sent more copies", "The engine locked the process", "Nothing was sent"], 1, "Sending is not part of the database transaction; an async boundary after the send and idempotent receivers help."),
],
)
