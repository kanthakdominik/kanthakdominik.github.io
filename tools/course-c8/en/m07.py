M = dict(
n=7, t="Messages, signals and correlation", short="Messages and correlation", track="Modelling",
intro="How a process waits for events from outside: message subscriptions, the correlation key, time to live and buffering, publishing versus correlating, message start events and signals.",
lessons=[
("A message in Zeebe", r"""
<p>Processes rarely live in a vacuum. They wait for a payment, for a customer's reply, for the result of another system's work. In BPMN this kind of waiting is modelled with a <strong>message</strong>: an intermediate catch event, a receive task, a boundary event or a message start event.</p>
<p>A message in Zeebe has three key properties:</p>
<table>
<thead><tr><th>Property</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td><strong>name</strong></td><td>the kind of message, for example <code>payment-received</code>; it must match the name in the model</td></tr>
<tr><td><strong>correlation key</strong></td><td>a value that points to a specific case, for example an order number</td></tr>
<tr><td><strong>time to live</strong> (TTL)</td><td>how long the message may wait for a subscription if there is none yet</td></tr>
</tbody>
</table>
<p>On the event in the model you set the message name and an expression for the correlation key, usually <code>= orderId</code>. The expression is evaluated when the token reaches the event: at that moment Zeebe opens a <strong>subscription</strong> for the pair "name + key value".</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>Correlation by business key and variables</b></div><p>In C7 you usually correlated by business key or by process variables, calling <code>correlateMessage</code>, and if the instance was not waiting yet, the call failed. In C8 the correlation key is part of the subscription, and a message can wait for a subscription during its time to live.</p></aside>
"""),
("Publish or correlate", r"""
<p>A message can be sent to the cluster in two ways, and the difference matters.</p>
<table>
<thead><tr><th></th><th>Publish</th><th>Correlate</th></tr></thead>
<tbody>
<tr><td>REST</td><td><code>POST /v2/messages/publication</code></td><td><code>POST /v2/messages/correlation</code></td></tr>
<tr><td>Java</td><td><code>newPublishMessageCommand()</code></td><td><code>newCorrelateMessageCommand()</code></td></tr>
<tr><td>When there is no subscription</td><td>the message is buffered for its TTL</td><td>you know straight away that nothing matched</td></tr>
<tr><td>Response</td><td>message accepted</td><td>whether, and with which instance, it was correlated</td></tr>
</tbody>
</table>
<pre><code class="language-java">client.newPublishMessageCommand()
      .messageName("payment-received")
      .correlationKey(orderId)
      .timeToLive(Duration.ofMinutes(10))
      .variables(Map.of("paymentId", paymentId))
      .execute();
</code></pre>
<p><strong>Publishing with buffering</strong> solves the classic ordering problem: the payment system can reply faster than the process reaches the "Wait for payment" event. With a TTL the message waits and is correlated as soon as the subscription opens. <strong>Correlating</strong> is useful when the sender needs to know whether it hit, for example when the UI must show an error if the case is not waiting for a reply.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Choose the TTL to match the delays, not "just in case"</b></div><p>The TTL should cover the real delay between the sender and the process, usually seconds or minutes. A very long TTL means an old message might hit a new instance with the same correlation key.</p></aside>
"""),
("How Zeebe matches a message", r"""
<p>Matching goes like this:</p>
<ol>
<li><strong>The process subscribes.</strong> The token reaches the event, Zeebe evaluates the correlation key and opens a subscription.</li>
<li><strong>The sender publishes.</strong> The message goes to a partition chosen from the correlation key, so messages and subscriptions with the same key meet in one place.</li>
<li><strong>Zeebe correlates or buffers.</strong> If the subscription is open, the message variables go into the instance and the token moves on. If not, the message waits for its TTL.</li>
<li><strong>Once per process.</strong> The same message reaches at most one instance of each process (by process id, across all versions). Instances of different processes waiting for the same key all receive it.</li>
</ol>
<p>An optional <strong>message id</strong> lets you reject a duplicate: a second message with the same id, published within the first one's time to live, will not be accepted. This is useful when the sender retries after a network error.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The correlation key must point to one case</b></div><p>A key such as <code>customerId</code> seems convenient until a customer has two open orders. Then the payment for the first goes to both. Use the identifier of the case, not of a person or a system.</p></aside>
"""),
("Start messages and messages between processes", r"""
<p>A <strong>message start event</strong> starts a new instance when a message with the given name arrives. The correlation key has a different meaning here: Zeebe makes sure that for one key there are never two active instances started by the same start message at the same time. A message with the same key that arrives meanwhile is buffered until the instance completes, if it has a TTL.</p>
<p>Messages are also the basic way for processes to communicate. Process A publishes a message in a send task or in a worker, and process B waits for it. Unlike with a call activity, the processes are then loosely coupled: they can be deployed separately and can belong to different teams.</p>
<table>
<thead><tr><th>Need</th><th>Best choice</th></tr></thead>
<tbody>
<tr><td>The child process is part of the parent and the parent waits for the result</td><td>call activity</td></tr>
<tr><td>Two independent processes exchange information</td><td>messages with a correlation key</td></tr>
<tr><td>One event has to reach many instances without knowing their keys</td><td>signal</td></tr>
</tbody>
</table>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A unique Business ID as a second line of defence</b></div><p>If the start message comes from a system that is unreliable and sends duplicates, combine the message id with a unique Business ID. Even a duplicate with a new id will then not start a second instance for the same case.</p></aside>
"""),
("Signals", r"""
<p>A <strong>signal</strong> is a broadcast: it reaches all subscriptions with a given name, without a correlation key. Signal start events start new instances, and intermediate and boundary signal events react in the instances that are waiting for them at that moment.</p>
<pre><code class="language-http">POST /v2/signals/broadcast
{ "signalName": "price-list-updated", "variables": { "validFrom": "2027-01-01" } }
</code></pre>
<p>Typical uses are events that concern many cases at once: a price list change, a product being withdrawn, the end of a billing period. A signal boundary event on a long sub-process lets you, for example, interrupt all open applications for a product when it is withdrawn.</p>
<p>A signal is not buffered. It only reaches the subscriptions that exist at the moment of the broadcast; an instance that reaches the signal event a minute later will not receive it.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A signal is a sledgehammer</b></div><p>A signal reaches every instance of every process that subscribes to its name, including processes owned by other teams. Prefix signal names with the domain and use them only when you really mean "everyone".</p></aside>
"""),
],
quiz=[
("When does Zeebe evaluate the correlation key expression on a catch event?", ["When the model is deployed", "When the token reaches the event and opens the subscription", "When the message arrives", "When the instance starts"], 1, "The key value is fixed when the element is entered."),
("What happens to a published message when the subscription does not exist yet and the TTL is 10 minutes?", ["It is rejected", "It waits up to 10 minutes and is correlated when the subscription appears", "It starts a new instance", "It goes to incidents"], 1, "Publishing with a TTL buffers the message."),
("When is correlating a better choice than publishing?", ["When the sender needs to know whether the message hit", "When the message should wait for a subscription", "When we want to broadcast an event to everyone", "Never"], 0, "Correlating tells you whether, and with which instance, the message was correlated."),
("Why is customerId a bad correlation key for an order payment?", ["Because it is too long", "Because a customer can have several open orders and the message would reach the wrong case", "Because FEEL does not support identifiers", "Because the key must be a number"], 1, "The key must point to exactly one case."),
("How does a signal differ from a message?", ["A signal has a correlation key", "A signal is broadcast to all subscriptions and is not buffered", "A signal only works in sub-processes", "A signal requires a TTL"], 1, "A signal has no key and only reaches the subscriptions that exist at the moment of the broadcast."),
("What does a message id give you when publishing?", ["Encryption of the content", "Rejection of a duplicate published within the first message's time to live", "Correlation priority", "The start of a new instance"], 1, "The message id protects against duplicates when the sender retries."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm07_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
