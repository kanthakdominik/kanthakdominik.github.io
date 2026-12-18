M = dict(
n=17, t="Camunda 7 in a microservice architecture", short="Microservices and SAGA", track="Microservices",
intro="Where to put the engine in a world of microservices, orchestration versus choreography, integration through queues, SAGA with compensation, the outbox and idempotency.",
lessons=[
("Where to put the engine", r"""
<p>Three patterns found in C7 projects:</p>
<p><strong>A. An engine embedded in every service that has a process</strong> ("process per service")</p>
<pre><code class="language-text"> order-service (Spring Boot + C7 + schema camunda_order)
 payment-service (Spring Boot + C7 + schema camunda_payment)
 shipping-service (no process)
</code></pre>
<ul>
<li>Each team owns its process end to end within its domain. Processes communicate through <strong>messages</strong> (Kafka/RabbitMQ/REST), not through call activities.</li>
<li>Pros: team autonomy, a shared transaction with the service's data, independent deployments.</li>
<li>Cons: many engines and databases to maintain, no single Cockpit (each service has its own or none), a harder end-to-end picture (hence Optimize/custom dashboards).</li>
</ul>
<p><strong>B. A central engine + external tasks</strong> ("remote engine")</p>
<ul>
<li>One engine (Camunda Run or a dedicated application); the services are workers on topics.</li>
<li>Pros: one Cockpit, one database, workers in any language.</li>
<li>Cons: a central component (a platform team, an organisational bottleneck), no transaction with the services' data.</li>
</ul>
<p><strong>C. Hybrid</strong>: embedded for services with logic "close to the data", with end-to-end orchestration in a central engine.</p>
<p>Camunda's recommendation from the C7 era: start with an embedded engine in the service that owns the business process; use a central engine only when there is a platform team and a need for shared monitoring.</p>
"""),
("Orchestration vs choreography", r"""
<ul>
<li><strong>Choreography</strong>: services react to each other's events (event-driven), with no central "conductor". Easy at the start, hard to maintain: the process logic is scattered, it is hard to answer "where is order X", and timeouts are hard to handle.</li>
<li><strong>Orchestration</strong>: one component (a BPMN process) issues commands and waits for results; visibility, timeouts and compensations live in the model.</li>
</ul>
<p>The typical compromise: <strong>orchestration within a domain, choreography (events) between domains</strong>. The process in order-service orchestrates payment and shipping through commands/events on Kafka.</p>
"""),
("Integration through queues", r"""
<p><strong>Outgoing</strong> (process → service): a send task / service task with a delegate that publishes a command to a topic + a receive task for the response. Remember the race from module 10 (a response before the commit).</p>
<pre><code class="language-text">[Send ChargePayment command] ─► (Receive PaymentCharged) ─► ...
        └─ asyncBefore, outbox                 └─ boundary timer PT10M → escalation
</code></pre>
<p><strong>Incoming</strong> (service → process): a Kafka listener correlates the message:</p>
<pre><code class="language-java">@KafkaListener(topics = &quot;payment-events&quot;)
public void onPaymentEvent(PaymentEvent e) {
  try {
    runtimeService.createMessageCorrelation(&quot;PaymentCharged&quot;)
        .processInstanceBusinessKey(e.orderId())
        .setVariable(&quot;paymentId&quot;, e.paymentId())
        .correlate();
  } catch (MismatchingMessageCorrelationException ex) {
    // the instance is not waiting yet (race) or no longer waiting (duplicate)
    // → retry with backoff / DLQ / log and ignore the duplicate
    throw ex;
  }
}
</code></pre>
<p>The most important design decisions:</p>
<ul>
<li><strong>The correlation key</strong>: business key vs a variable (<code>processInstanceVariableEquals</code>); the business key is indexed and faster.</li>
<li><strong>Duplicates</strong>: Kafka gives at-least-once → a second correlation of the same event hits a void (<code>Mismatching...</code>), and this has to be told apart from a race (e.g. through state in the domain database).</li>
<li><strong>Order</strong>: messages can arrive in a different order than the model expects → event-based gateway, non-interrupting event subprocesses, a buffer.</li>
</ul>
"""),
("The transactional outbox", r"""
<p>The problem: a delegate saves state (in the engine's transaction) and publishes a command to Kafka. If the publish succeeds and the transaction rolls back, the outside world has received a command "from a future that never happened". If it is the other way round, the command is lost.</p>
<p><strong>Outbox</strong>: the delegate writes the message to an <code>outbox</code> table <strong>in the same transaction</strong> as the process state (a shared DataSource, an advantage of C7!), and a separate process (a poller, Debezium/CDC) publishes from the outbox to Kafka.</p>
<pre><code class="language-java">public void execute(DelegateExecution ex) {
  outboxRepository.save(new OutboxMessage(&quot;payment-commands&quot;,
      ex.getProcessBusinessKey(), toJson(new ChargePayment(...))));
  // committed together with moving the process forward: atomically
}
</code></pre>
<p>A simpler alternative: <code>TransactionSynchronizationManager.registerSynchronization(afterCommit → send)</code>; no guarantee if the node dies after the commit, but often good enough.</p>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>An outbox on the engine side is not possible (there is no shared transaction with the broker). The typical approach: the worker performs the write/send idempotently and only then calls <code>complete</code>; on failure the job is retried. Reply messages are published with a TTL, so the "response before subscription" race disappears.</p></aside>
"""),
("SAGA with compensation", r"""
<p>A SAGA is a long business transaction made of local transactions in different services, with <strong>compensating actions</strong> instead of a global rollback. BPMN in C7 expresses it directly:</p>
<pre><code class="language-text"> ┌──────────── Trip (subprocess) ────────────────────────────────┐
 │ [Book hotel]─────○comp┄►[Cancel hotel]                         │
 │        │                                                       │
 │ [Book flight]────○comp┄►[Cancel flight]                        │
 │        │                                                       │
 │ [Charge card] ──(BpmnError PAYMENT_FAILED)──►[throw compensation]──► (end: cancelled)
 └───────────────────────────────────────────────────────────────┘
</code></pre>
<ul>
<li>Every step that has an effect in another system has a compensation handler.</li>
<li>A business error (e.g. a declined payment) → a compensation event → the engine runs the handlers <strong>only for completed steps</strong>, in reverse order.</li>
<li>Compensations must be idempotent and must "always succeed eventually" (retry, incident, manual handling).</li>
<li>Alternatively: a transaction subprocess + a cancel end event (module 10).</li>
<li>This is the classic SAGA pattern with Camunda as the orchestrator, described at length, among other places, in Bernd Rücker's book "Practical Process Automation".</li>
</ul>
"""),
("Idempotency, timeouts and resilience", r"""
<p>A checklist for C7 with microservices:</p>
<ul>
<li><strong>Idempotent steps</strong>: an idempotency key (business key + activity/instance ID), deduplication on the receiving side.</li>
<li><strong>Business timeouts</strong> in the model: a boundary timer on waiting for a response (escalation, re-sending the command, a manual path).</li>
<li><strong>Technical retries</strong>: <code>failedJobRetryTimeCycle</code> with backoff, then an incident.</li>
<li>A <strong>circuit breaker</strong> in the delegate/worker (Resilience4j): do not flood a system that is down with retries from hundreds of instances.</li>
<li><strong>No call activities between services</strong>: a call activity works only within one engine; between services, use messages.</li>
<li><strong>Versioned message contracts</strong> (variables/payload): instances live longer than API versions.</li>
<li><strong>End-to-end observability</strong>: a correlation ID in the MDC (business key), Optimize, or history events in a shared store.</li>
</ul>
"""),
],
quiz=[
("Why is a call activity unsuitable for calling a process of another microservice that has its own C7 engine?", ["Because it is slow", "Because a call activity works only within one engine (one database); between engines you need messages", "Because it does not pass variables", "Because it does not support versioning"], 1, "A call activity creates a sub-instance in the same engine. The engines of different services know nothing about each other."),
("What problem does a transactional outbox solve in a C7 delegate?", ["Atomicity between moving the process/saving data and publishing a message: the message goes out only if the transaction committed", "The speed of sending messages", "Message order in Kafka", "Message encryption"], 0, "Writing to the outbox table in the same transaction and publishing separately means no \"ghost\" or lost messages."),
("A Kafka listener gets a MismatchingMessageCorrelationException. Which two causes do you have to tell apart?", ["No network and no database", "A race (the instance is not waiting yet: retry) and a duplicate (the instance has already moved on: ignore)", "A licence error and an authorization error", "A wrong variable type and a wrong tenant"], 1, "The same exception has two quite different causes that need different reactions."),
("How do you express a SAGA in C7 BPMN?", ["Through a parallel gateway", "Through steps with compensation boundary events and handlers, triggered by a compensation event after a business error", "Through multi-instance", "Through a timer start event"], 1, "BPMN compensation is the natural way to write a SAGA: undoing completed steps in reverse order."),
("Which C7 deployment model gives each team autonomy and a shared transaction with the service's data?", ["A central engine + external tasks", "An embedded engine in the service that owns the process", "A shared engine on WildFly", "Camunda Run"], 1, "An embedded engine in the service gives autonomy and transactionality, at the cost of many engines to maintain."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm17_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
