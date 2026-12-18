M = dict(
n=10, t="Events, messages and error handling", short="Events and errors", track="Java Developer",
intro="Message correlation (and its famous traps), signals, conditions, escalations, BpmnError versus technical exceptions, the event subprocess, compensation and the transaction subprocess.",
lessons=[
("Message correlation", r"""
<p>A message in C7 is an <strong>API call</strong> that looks for a matching subscription in <code>ACT_RU_EVENT_SUBSCR</code> and triggers it. Subscriptions are created by: the message start event, the intermediate message catch, the receive task, the message boundary event and the message start in an event subprocess.</p>
<pre><code class="language-java">MessageCorrelationResult r = runtimeService
    .createMessageCorrelation(&quot;PaymentReceived&quot;)        // the name from &lt;bpmn:message name=&quot;...&quot;&gt;
    .processInstanceBusinessKey(&quot;ORD-123&quot;)              // narrowing
    .processInstanceVariableEquals(&quot;orderId&quot;, &quot;123&quot;)    // further narrowing
    .setVariable(&quot;paymentId&quot;, &quot;PAY-9&quot;)                  // variables for the process
    .correlateWithResult();
</code></pre>
<table>
<thead>
<tr>
<th>Method</th>
<th>Behaviour</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>correlate()</code> / <code>correlateWithResult()</code></td>
<td><strong>exactly one</strong> subscription or message start event must match; 0 or &gt;1 → <code>MismatchingMessageCorrelationException</code></td>
</tr>
<tr>
<td><code>correlateAll()</code></td>
<td>triggers all matches (0..n), no exception at 0</td>
</tr>
<tr>
<td><code>correlateStartMessage()</code> / <code>startMessageOnly()</code></td>
<td>only the message start event: creates a new instance</td>
</tr>
<tr>
<td><code>correlateAllWithResult()</code>, <code>correlateAllAsync</code> (batch)</td>
<td>variants</td>
</tr>
</tbody>
</table>
<p>Important: <code>correlate()</code> considers <strong>both</strong> waiting instances <strong>and</strong> message start events. If no instance is waiting but there is a process with a message start event of that name, a new instance is started.</p>
<p>REST: <code>POST /engine-rest/message</code> with <code>messageName</code>, <code>businessKey</code>, <code>correlationKeys</code>, <code>processVariables</code>, <code>resultEnabled</code>, <code>all</code>.</p>
<p>A message start event's name must be unique among the latest versions of the definitions; deploying a second process with the same message start is rejected.</p>
"""),
("Correlation traps: no buffering and races", r"""
<p><strong>C7 does not buffer messages.</strong> If a message arrives before the instance reaches the event waiting for it, there is no subscription, and:</p>
<ul>
<li><code>correlate()</code> throws a <code>MismatchingMessageCorrelationException</code>,</li>
<li><code>correlateAll()</code> does nothing: the message is <strong>silently lost</strong>.</li>
</ul>
<p>The classic "send → receive" race:</p>
<pre><code class="language-text">[Send request to system X] ─► (receive: Response from X)
          │                                 ▲
          └── X replies within 50 ms ───────┘  ← the subscription is not committed yet!
</code></pre>
<p>The delegate sends the request, and the subscription for the response is created <strong>in the same transaction</strong> and becomes visible only after the commit. A fast response (e.g. via Kafka/a webhook) hits a void.</p>
<p>Solutions used in projects:</p>
<ol>
<li><strong>Retrying correlation</strong> on the consumer side (e.g. a Kafka listener retries with backoff, dead-letter after N attempts).</li>
<li><strong>Sending after the commit</strong>: <code>TransactionSynchronization.afterCommit</code> / a transactional outbox, so that the request goes out only once the subscription exists.</li>
<li>Modelling: an <strong>event-based gateway / receive before sending</strong> (e.g. parallel branches: first the subscription, then the send with <code>asyncBefore</code>).</li>
<li>A custom <strong>message buffer</strong> (a table) from which the process "pulls" the message itself once it reaches the event.</li>
</ol>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>C8 solves this in the engine: a message is published with a <strong><code>correlationKey</code> and a <code>timeToLive</code></strong>, the broker buffers it and matches it when the subscription appears. The correlation key is defined <strong>in the model</strong> (<code>zeebe:subscription correlationKey="=orderId"</code>), not in the query. Publishing a message with no matching subscription is not an error. There is also no correlation "by any variable" like <code>processInstanceVariableEquals</code>.</p></aside>
"""),
("Signals, conditions, escalations, links", r"""
<p>A <strong>signal</strong> is a broadcast to <strong>all</strong> subscriptions with a given name (instances and signal start events).</p>
<pre><code class="language-java">runtimeService.createSignalEvent(&quot;PriceListChanged&quot;).setVariables(vars).send();
// narrowing to one execution: .executionId(id)
</code></pre>
<p>A <strong>conditional event</strong> is triggered when <strong>a variable changes</strong> and the condition becomes true (unique to C7 for years).</p>
<pre><code class="language-xml">&lt;bpmn:boundaryEvent id=&quot;Cancelled&quot; attachedToRef=&quot;Prepare&quot; cancelActivity=&quot;true&quot;&gt;
  &lt;bpmn:conditionalEventDefinition camunda:variableName=&quot;cancelled&quot; camunda:variableEvents=&quot;create, update&quot;&gt;
    &lt;bpmn:condition xsi:type=&quot;bpmn:tFormalExpression&quot;&gt;${cancelled == true}&lt;/bpmn:condition&gt;
  &lt;/bpmn:conditionalEventDefinition&gt;
&lt;/bpmn:boundaryEvent&gt;
</code></pre>
<p>The condition is evaluated when a variable changes in the event's scope (or when the event is entered). A conditional start event is triggered through <code>runtimeService.createConditionEvaluation().setVariable(...).evaluateStartConditions()</code>.</p>
<p>An <strong>escalation</strong> is a signal "upwards" to the parent scope, usually <strong>non-interrupting</strong> (for example a subprocess reports "manager approval needed" but keeps working). It is thrown by an event or from code (<code>taskService.handleEscalation</code>).</p>
<p><strong>Link events</strong> are a "goto" within one level of the diagram (for the readability of large models).</p>
<p>An <strong>event-based gateway</strong> waits for the <strong>first</strong> of several events (message, timer, signal, conditional), e.g. "the customer's reply or 7 days of silence".</p>
"""),
("BpmnError versus a technical exception", r"""
<p>This is one of the most important distinctions in C7:</p>
<table>
<thead>
<tr>
<th></th>
<th><code>BpmnError</code></th>
<th>Technical exception (<code>RuntimeException</code>)</th>
</tr>
</thead>
<tbody>
<tr>
<td>Meaning</td>
<td>an alternative <strong>business</strong> outcome (out of stock, refusal)</td>
<td>a failure (timeout, NPE, 500 from an API)</td>
</tr>
<tr>
<td>Handling</td>
<td>in the model: error boundary event / error event subprocess</td>
<td>transaction rollback → retry → incident (or an exception to the caller)</td>
</tr>
<tr>
<td>Transaction</td>
<td>does <strong>not</strong> roll back: the process takes the error path</td>
<td>rolls back to the last save point</td>
</tr>
<tr>
<td>Visibility</td>
<td>on the diagram</td>
<td>in Cockpit as an incident</td>
</tr>
</tbody>
</table>
<pre><code class="language-java">throw new BpmnError(&quot;OUT_OF_STOCK&quot;, &quot;SKU missing: &quot; + sku);
// optionally with variables: new BpmnError(code, message) + execution.setVariable before throwing
</code></pre>
<pre><code class="language-xml">&lt;bpmn:error id=&quot;Error_OutOfStock&quot; name=&quot;Out of stock&quot; errorCode=&quot;OUT_OF_STOCK&quot;/&gt;
&lt;bpmn:boundaryEvent id=&quot;OnOutOfStock&quot; attachedToRef=&quot;ReserveStock&quot;&gt;
  &lt;bpmn:errorEventDefinition errorRef=&quot;Error_OutOfStock&quot;
      camunda:errorCodeVariable=&quot;errorCode&quot; camunda:errorMessageVariable=&quot;errorMessage&quot;/&gt;
&lt;/bpmn:boundaryEvent&gt;
</code></pre>
<ul>
<li>A boundary event without <code>errorRef</code> catches <strong>all</strong> BpmnErrors.</li>
<li>A BpmnError propagates up through the scopes: subprocess → call activity → parent process.</li>
<li>An <strong>uncaught BpmnError</strong> by default simply ends the current path of execution (without an exception!); the flag <code>enableExceptionsAfterUnhandledBpmnError</code> changes this. A source of mysteriously "ending" instances.</li>
<li>From an external task: <code>handleBpmnError</code>; from a user task: <code>taskService.handleBpmnError</code>.</li>
<li>Do not model every technical exception as a BpmnError "so that it shows on the diagram": you lose automatic retries and incidents. The exception: a deliberate handling path after N failed attempts (e.g. "hand over to manual handling").</li>
</ul>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>The same idea: <code>throwError(errorCode)</code> from a worker is a BPMN error, <code>failJob</code> is a technical error (retry, incident). An uncaught BPMN error in C8 creates an <strong>incident</strong> (<code>UNHANDLED_ERROR_EVENT</code>) instead of silently ending the path. In newer versions a worker can return an error with variables and an <code>errorMessage</code>.</p></aside>
"""),
("The event subprocess", r"""
<p>A subprocess without incoming flows, triggered by an event in the scope it sits in (the whole process or a subprocess):</p>
<ul>
<li><strong>interrupting</strong>: it cancels everything in the scope and runs instead (e.g. "order cancellation" on a message, error handling for the whole process),</li>
<li><strong>non-interrupting</strong>: it runs in parallel (e.g. "the customer changed their address", or a reminder by timer).</li>
</ul>
<p>The start event of an event subprocess can be: message, timer, signal, conditional, error (interrupting only), escalation, compensation. An event subprocess with an error start event at process level is a convenient "global catch" for business errors.</p>
"""),
("Compensation and the transaction subprocess", r"""
<p><strong>Compensation</strong> is the semantic undoing of <strong>completed</strong> steps (things a database transaction cannot undo, for example a hotel booking that has been sent).</p>
<pre><code class="language-text">[Book hotel]   ──○ compensation boundary ┄┄► [Cancel booking] (isForCompensation)
[Book flight]  ──○ compensation boundary ┄┄► [Cancel flight]
        ...
(payment error) ─► [throw compensation] ─► compensates in reverse order
</code></pre>
<ul>
<li>A compensation handler is an ordinary activity with <code>isForCompensation="true"</code>, connected by an <strong>association</strong> to a compensation boundary event.</li>
<li>Only activities that <strong>completed successfully</strong> are compensated, in reverse order; an activity executed several times (a loop, MI) is compensated that many times.</li>
<li>Triggering: a compensation intermediate throw / end event (everything in the scope, or a specific activity through <code>activityRef</code>).</li>
<li>This is the natural way to write a <strong>SAGA</strong> in BPMN (module 17).</li>
</ul>
<p>The <strong>transaction subprocess</strong> (unique to C7 compared with C8): a subprocess with "business transaction" semantics. A <strong>cancel end event</strong> inside it → compensation of all completed activities in the subprocess plus an exit through the <strong>cancel boundary event</strong>. It has nothing to do with a database transaction.</p>
"""),
],
quiz=[
("A message arrives before the instance has reached the receive task. What does C7 do on runtimeService.correlateMessage(...)?", ["It buffers the message until the subscription appears", "It throws a MismatchingMessageCorrelationException (no matching subscription)", "It creates an incident on the instance", "It waits 30 seconds"], 1, "C7 does not buffer messages. You need retries on the sender's side, sending after the commit, or your own buffer. C8 buffers (TTL)."),
("How does correlateAll() differ from correlate() when there are no matching subscriptions?", ["correlateAll() does nothing (the message is lost), correlate() throws an exception", "Both throw an exception", "correlateAll() buffers the message", "correlate() always starts a new process"], 0, "correlateAll accepts 0..n matches. No match means silent loss of the message, which the design has to account for."),
("A delegate throws BpmnError(\"REJECTED\"), and there is no error event in the model to catch it. The default C7 behaviour?", ["An incident", "Rollback and retry", "The current path of execution simply ends (without an exception), unless enableExceptionsAfterUnhandledBpmnError is on", "An exception to the caller"], 2, "An uncaught BpmnError ends the path by default. In C8 the same case creates an incident."),
("Which steps are compensated after a compensation event is thrown?", ["All activities in the process", "Only those that completed successfully and have a compensation handler, in reverse order", "Only the current activity", "Activities with asyncBefore"], 1, "Compensation semantically undoes completed steps. Interrupted or unexecuted activities are not compensated."),
("When is a conditional boundary event triggered in C7?", ["Every minute through the Job Executor", "When a variable changes in the event's scope (or the event is entered) and the condition becomes true", "Only at process start", "After a signal is sent"], 1, "Conditional events are driven by variable changes (camunda:variableName, camunda:variableEvents), not by polling."),
("In C8, how do you make sure that a message sent \"too early\" is not lost?", ["You cannot", "By publishing it with a timeToLive: the broker buffers the message until a subscription with that correlationKey appears", "By using correlateAll", "Through a signal"], 1, "The TTL on publish message is the built-in buffering that C7 lacked."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm10_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
