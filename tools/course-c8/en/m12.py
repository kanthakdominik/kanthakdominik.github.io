M = dict(
n=12, t="Idempotency and reliability patterns", short="Idempotency", track="Programming",
intro="How to write workers that tolerate repeats, how to combine a database write with completing a job, the outbox and saga patterns, and how the cluster itself takes care of reliability.",
lessons=[
("Why a job runs twice", r"""
<p>Module 10 showed that jobs have an <strong>at-least-once</strong> guarantee. It is worth looking at the concrete scenarios in which "at least once" turns into "twice":</p>
<ul>
<li>the worker did the work but crashed before reporting completion,</li>
<li>the completion report got lost on the network,</li>
<li>the work took longer than the timeout and a second worker got the job,</li>
<li>the cluster changed a partition leader in the meantime and the complete command was rejected,</li>
<li>a person in Operate retried an incident although the work had been partly done.</li>
</ul>
<p>None of these cases can be eliminated. An engine that never loses work must sometimes hand it out again, because it cannot be sure whether it was done. The responsibility for the consequences falls on the worker: it must be <strong>idempotent</strong>, meaning it gives the same effect however many times it runs.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>The illusion of one transaction</b></div><p>In C7 a delegate shared a transaction with the engine, so for operations on the same database there were no repeats. But calls to external services in a delegate had the same problem as in C8: a database rollback does not take back a sent e-mail or a card charge. C8 simply does not let you forget it.</p></aside>
"""),
("Idempotency techniques", r"""
<p>There are three basic techniques, often combined.</p>
<table>
<thead><tr><th>Technique</th><th>How it works</th><th>Example</th></tr></thead>
<tbody>
<tr><td>Idempotency key</td><td>The worker passes a stable operation identifier to the target system; the system rejects a repeat or returns its result</td><td>A payment with the key <code>orderId</code> or the job key</td></tr>
<tr><td>Check before acting</td><td>The worker first checks whether the effect already exists</td><td>"Is there already a reservation for this order?"</td></tr>
<tr><td>An inherently idempotent operation</td><td>Setting a state instead of an incremental change</td><td><code>status = PAID</code> instead of <code>paidCount++</code></td></tr>
</tbody>
</table>
<p>A business identifier from the process works well as an idempotency key, for example the order number with a step suffix (<code>A-1001-charge</code>). The job key is also stable across retries of the same job, but it changes when the instance is modified and the task is created anew, so a business identifier is safer.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>An e-mail is a side effect too</b></div><p>The most often forgotten non-idempotent operations are sending e-mails, text messages and notifications. A customer who received three identical "Your order has been accepted" e-mails will notice the problem faster than your monitoring.</p></aside>
"""),
("Writing to the database and completing the job", r"""
<p>A typical worker writes something to its own database and completes the job. These are two operations in two systems, so one may succeed and the other fail.</p>
<table>
<thead><tr><th>Order</th><th>What can happen</th><th>Effect</th></tr></thead>
<tbody>
<tr><td>Write first, then complete the job</td><td>the completion fails</td><td>the job comes back and the write is repeated: idempotency is needed</td></tr>
<tr><td>Complete the job first, then write</td><td>the write fails</td><td>the process moved on and the data is missing: a loss that nobody will retry</td></tr>
</tbody>
</table>
<p>The first order is always better: a failure leads to a repeat, which idempotency neutralises, not to a silent loss. The starter with automatic completion works exactly this way: it runs the method first, then completes the job.</p>
<p>When even a repeat is unacceptable and the database operation and the process's reaction must be consistent, use a <strong>transactional outbox</strong>: in one local transaction you store the business change and a "to be sent" record, and a separate mechanism sends it to Camunda, for example as a message, and retries until it succeeds.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A Spring transaction around the worker method</b></div><p>Annotating the worker method with <code>@Transactional</code> commits the database transaction before the starter completes the job. That is the right order, as long as the code is idempotent.</p></aside>
"""),
("Saga and compensation in practice", r"""
<p>A process that changes state in several systems is a distributed transaction without a transaction coordinator. The <strong>saga</strong> pattern says: each step is a local, committed operation, and for each there is a compensating step that undoes it. Camunda is a natural saga coordinator, because it keeps the state, knows which steps have run and can trigger compensation (module 8).</p>
<ol>
<li><strong>Reserve stock</strong>: compensation releases the reservation.</li>
<li><strong>Charge the card</strong>: compensation refunds the payment.</li>
<li><strong>Book a courier</strong>: if it fails, throw a BPMN error.</li>
<li>The error handling throws compensation: Zeebe starts the refund and the release of the reservation at the same time (module 8), and the process continues once both have finished.</li>
</ol>
<p>Compensation is not always a simple "undo". A refund is a new operation with its own cost and time; recalling a sent e-mail is impossible, you can only send another one. So when designing a saga, arrange the steps so that the hardest to undo come last.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>The order of steps as a business decision</b></div><p>In an insurance sales process, "Send the policy to the customer" was moved from the second step to the last. Before that, every later failure required sending the customer a cancellation. After the change, compensation came down to internal operations that the customer never sees.</p></aside>
"""),
("How the cluster takes care of reliability", r"""
<p>On the platform side, reliability comes from several mechanisms you met in module 2:</p>
<ul>
<li><strong>partition replication</strong>: each change is committed only once a majority of copies has written it, so the failure of one broker loses no data,</li>
<li><strong>leader election</strong>: after a failure, processing resumes within a few seconds,</li>
<li><strong>backpressure</strong>: an overloaded cluster rejects new requests instead of choking,</li>
<li><strong>backups</strong> of the state and of secondary storage, taken consistently (module 23),</li>
<li><strong>multiple regions</strong>: since 8.10 with synchronous replication, so losing a region loses no committed data.</li>
</ul>
<p>The platform knows nothing about your workers, though. If a worker is not idempotent, the platform does exactly what it promised, hands the job out again, and the business bears the consequences.</p>
<p><strong>The principle to remember:</strong> the reliability of a process is the sum of the reliability of the cluster and of the workers. The cluster guarantees that work will not be lost; the workers must guarantee that repeated work does no harm.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A small-scale chaos test</b></div><p>A simple test: in a test environment, kill the worker process in the middle of its work and see what happens after the timeout. If the effect is doubled, you have found a missing piece of idempotency before a customer found it.</p></aside>
"""),
],
quiz=[
("Which scenario does NOT lead to a job being executed again?", ["The worker crashed before reporting completion", "The work took longer than the timeout", "The worker completed the job and the response reached the engine", "The completion report got lost on the network"], 2, "Once the engine has received the completion, the job does not come back."),
("What is the safest idempotency key for a card charge?", ["A random UUID generated in the worker on each execution", "A business identifier with a step suffix, e.g. orderId-charge", "The current time", "The worker name"], 1, "The key must stay the same across repeats; a random UUID changes on every execution."),
("Which order is better: writing to the database and completing the job?", ["Complete the job first, then write", "Write first, then complete the job", "Both are equally good", "You need a distributed XA transaction"], 1, "A failure then leads to a repeat, which idempotency neutralises, not to a silent data loss."),
("What is a transactional outbox for?", ["Encrypting variables", "Consistently combining a database change with sending an event to the process", "Speeding up workers", "Archiving history"], 1, "The change and the record to be sent are in one local transaction, and sending is retried until it succeeds."),
("Which saga steps should go at the end?", ["The cheapest", "The hardest to undo", "The fastest", "Steps with user tasks"], 1, "The later a hard step comes, the less often it has to be compensated."),
("What does the platform provide, and what must the worker provide?", ["Platform: idempotency; worker: replication", "Platform: that work will not be lost; worker: that a repeat does no harm", "Platform: compensation; worker: backpressure", "Nothing, the platform provides everything"], 1, "These are the two halves of a process's reliability."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm12_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
