import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm10_code.py'))
code = C['code']

M = dict(
n=10, t="Events and Kafka", short="Events and Kafka", track="Modelling and execution",
intro="Processes in services rarely live alone: an order arrives from a queue, another system confirms the payment, and shipping expects an event. In Apache KIE, BPMN message events turn into Kafka consumers and producers at build time, and the messages themselves use the CloudEvents format. In this module we build an order process driven by three Kafka topics. We check how a message finds the right instance, and what a single badly formatted message does to the whole channel.",
lessons=[
("Starting a process with a Kafka message", r"""
<p>Messaging needs two add-ons: Quarkus's Kafka connector and the add-on that links BPMN events to channels:</p>
""" + code('xml', C['POM']) + r"""
<p>Every BPMN message is a channel with the same name. The channel names a Kafka topic and how values are read:</p>
""" + code('properties', C['PROPS']) + r"""
<p>The message start event has an <code>event</code> output assigned to a process variable. The data class is an ordinary POJO from the application package:</p>
""" + code('xml', C['START_XML']) + r"""
<p>At build time, the generator created a separate class for every message event in the model:</p>
""" + code('text', C['GENERATED']) + r"""
""" + code('text', C['START_RUN']) + r"""
<ol>
<li><strong>The message is a CloudEvents event.</strong> The <code>specversion</code>, <code>id</code>, <code>source</code> and <code>type</code> fields are the envelope, and the process data sits in <code>data</code>. What happens without the envelope is shown in the last lesson.</li>
<li><strong>Every message creates a new instance.</strong> The <code>OrderResource</code> class is still generated, so instances can be seen and handled through REST as in earlier modules.</li>
<li><strong>The first messages can be lost.</strong> Two orders sent before the consumer was assigned a partition of the new topic were never read, because by default the consumer starts at the end of the topic. Create topics before the service starts.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>A connector instead of code</b></div><p>In Camunda 8 a Kafka inbound connector starts the process, and in Camunda 7 your own consumer calls <code>correlateMessage</code>. In Apache KIE you do not write the consumer: the generator creates it from the model, and you only configure the channel.</p></aside>
"""),
("A message sent by the process", r"""
<p>The <code>shipments</code> message end event has an <code>event</code> input with the order object. When the instance completed, this event appeared on the topic:</p>
""" + code('text', C['OUT']) + r"""
<table>
<thead><tr><th>Field</th><th>What it holds</th></tr></thead>
<tbody>
<tr><td><code>source</code></td><td>The process address in the service, here <code>/process/order</code></td></tr>
<tr><td><code>type</code></td><td>The message name from the model</td></tr>
<tr><td><code>kogitoprocinstanceid</code>, <code>kogitoprocid</code>, <code>kogitoprocversion</code></td><td>Which instance of which process sent the event</td></tr>
<tr><td><code>kogitoprocist</code></td><td>The instance state when it was sent: <code>Active</code>, because the end event was still running</td></tr>
<tr><td><code>data</code></td><td>The order object written as JSON</td></tr>
</tbody>
</table>
<p>The same extensions help in the other direction. A system that answers the event can copy <code>kogitoprocinstanceid</code> into its reply, and the process will recognise it. The next lesson shows how.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>An event from a process is a contract</b></div><p>Consumers of the <code>shipments</code> topic rely on the shape of the <code>data</code> field, that is, on the <code>Order</code> class. Changing that class in the process service changes a contract with other teams, so version it like a public API.</p></aside>
"""),
("Waiting for a message", r"""
<p>After logging the order, the process waits at an intermediate <code>payments</code> message event. Two instances, A-1 and A-2, were waiting when a payment for A-2 arrived:</p>
""" + code('text', C['BROADCAST']) + r"""
<p>Both instances accepted the same payment and both completed. Without extra information, a message goes to every instance waiting for it. The simplest way to point to one is the CloudEvents extension <code>kogitoprocrefid</code> with the instance id:</p>
""" + code('text', C['PROCREF']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>A message without an address applies to everyone</b></div><p>Nobody notices this in tests with a single instance. In production, one payment closes every waiting order. Every intermediate message event needs a way to name the instance: <code>kogitoprocrefid</code> or the correlation from the next lesson.</p></aside>
<p>A limit of the data model showed up along the way. The variable the event writes to cannot be marked <code>internal</code>, because the generated consumer sets it on the process model:</p>
""" + code('text', C['INTERNAL']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>The correlation key is mandatory</b></div><p>In Camunda 8 an intermediate message event requires a correlation key, and a message with no matching subscription is buffered for its time to live. In Apache KIE the key is optional, a message without it goes to every waiting instance, and a message with no receiver is lost.</p></aside>
"""),
("Correlation by business data", r"""
<p>The payment system knows the order number, not the process instance id. That is where BPMN correlation fits: a property that sits in a different place in each message, a key made of such properties, and a process subscription that says where the value lives in the instance data:</p>
""" + code('xml', C['CORR_XML']) + r"""
<p>Two things in this XML do not come from the specification, but the build fails without them:</p>
""" + code('text', C['CORR_ERRORS']) + r"""
<p>The generator turns the paths into MVEL expressions evaluated on the message data:</p>
""" + code('java', C['CORR_GEN']) + r"""
""" + code('text', C['CORR_RUN']) + r"""
<ol>
<li><strong>The payment reached only C-2.</strong> The order number from <code>orderId</code> was matched to the waiting instance's <code>order.id</code>.</li>
<li><strong>The sender does not need to know the process.</strong> The message has no Kogito fields, only business data.</li>
<li><strong>A message with no match vanishes silently.</strong> A payment for a non-existent order produced neither an error nor a log entry. If such payments need investigating, you need a separate consumer that records them.</li>
</ol>
"""),
("When a bad message arrives", r"""
<p>Someone sent plain JSON to the <code>orders</code> topic, without the CloudEvents envelope:</p>
""" + code('text', C['POISON']) + r"""
<p>One message stopped the whole orders channel, and the health check went <code>DOWN</code>. In Kubernetes that means a container restart, but a restart does not help: the consumer returns to the same message and fails again. All the valid orders behind it wait in the topic. The fix is a channel failure strategy from SmallRye Reactive Messaging:</p>
""" + code('properties', C['DLQ']) + r"""
""" + code('text', C['DLQ_RUN']) + r"""
<table>
<thead><tr><th>Strategy</th><th>What happens to the bad message</th><th>The channel</th></tr></thead>
<tbody>
<tr><td>Default (<code>fail</code>)</td><td>Stays in the topic and is read after every restart</td><td>Stopped, the service <code>DOWN</code></td></tr>
<tr><td><code>dead-letter-queue</code></td><td>Goes to the <code>dead-letter-topic-orders</code> topic</td><td>Keeps running</td></tr>
<tr><td><code>ignore</code></td><td>Skipped, only a log entry remains</td><td>Keeps running</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>A dead letter queue for every incoming channel</b></div><p>Set <code>failure-strategy=dead-letter-queue</code> on every incoming channel and monitor the dead letter topic. Without it, one producer that gets the format wrong stops every process waiting on that topic.</p></aside>
"""),
],
quiz=[
("What format must a message coming into a process have?", ["Any JSON", "A CloudEvent with the data in the data field", "XML", "Avro"], 1, "Plain JSON gave a missing specversion error."),
("What does the kogitoprocinstanceid extension hold in an event sent by a process?", ["The message id", "The id of the instance that sent the event", "The topic name", "The Quarkus version"], 1, "The receiver can send it back in a reply."),
("What happened when the payment for A-2 arrived without correlation?", ["It reached A-2", "Both waiting instances accepted it", "It was rejected", "It waited in a buffer"], 1, "A message without an address goes to every waiting instance."),
("How do you point to one instance without BPMN correlation?", ["The Kafka key header", "The CloudEvents extension kogitoprocrefid", "The id field", "You cannot"], 1, "Only instance B-2 received the payment."),
("What did the build require for BPMN correlation?", ["Nothing beyond the specification", "evaluatesToTypeRef on messagePath and a participant in the collaboration", "A custom Java class", "The Data Index"], 1, "Without them, an NPE or Correlation ck does not exist."),
("What happened to a payment for a non-existent order with correlation?", ["A 404 error", "It vanished silently", "It went to everyone", "It created an instance"], 1, "There was neither an error nor a log entry."),
("What did one message without a CloudEvents envelope do under the default failure strategy?", ["Nothing", "Stopped the channel, and stopped it again after a restart", "Went to the dead letter queue", "Created an empty instance"], 1, "Only the dead-letter-queue strategy helped."),
],
)
