M = dict(
n=4, t="Logic in the process: delegates, listeners, scripts", short="Delegates and listeners", track="Java Developer",
intro="Four ways to implement a service task, the `DelegateExecution` API, execution and task listeners, input/output mapping, scripts and connectors.",
lessons=[
("Service task: four ways to implement it", r"""
<table>
<thead>
<tr>
<th>Way</th>
<th>XML</th>
<th>When</th>
</tr>
</thead>
<tbody>
<tr>
<td><strong>Java class</strong></td>
<td><code>camunda:class="com.acme.ReserveStock"</code></td>
<td>simple projects without Spring; the engine creates the instance itself</td>
</tr>
<tr>
<td><strong>Delegate expression</strong></td>
<td><code>camunda:delegateExpression="${reserveStock}"</code></td>
<td><strong>the standard in Spring Boot</strong>: a bean implementing <code>JavaDelegate</code></td>
</tr>
<tr>
<td><strong>Expression</strong></td>
<td><code>camunda:expression="${stockService.reserve(orderId)}"</code></td>
<td>a call to any bean's method; the result goes to <code>camunda:resultVariable</code></td>
</tr>
<tr>
<td><strong>External task</strong></td>
<td><code>camunda:type="external" camunda:topic="reserve-stock"</code></td>
<td>logic outside the engine (another service/language): module 08</td>
</tr>
</tbody>
</table>
<p>In addition there is the <strong>connector</strong> (<code>camunda:connector</code>, HTTP/SOAP, rarely used) and the <strong>script task</strong>.</p>
<pre><code class="language-java">@Component(&quot;reserveStock&quot;)
@RequiredArgsConstructor
public class ReserveStockDelegate implements JavaDelegate {
  private final StockService stockService;

  @Override
  public void execute(DelegateExecution execution) {
    String orderId = (String) execution.getVariable(&quot;orderId&quot;);
    Reservation r = stockService.reserve(orderId);
    if (!r.isAvailable()) {
      throw new BpmnError(&quot;OUT_OF_STOCK&quot;, &quot;No stock for &quot; + orderId);
    }
    execution.setVariable(&quot;reservationId&quot;, r.getId());
  }
}
</code></pre>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>camunda:class vs delegateExpression: the object lifecycle</b></div><p>With <code>camunda:class</code> the engine creates <strong>a new instance of the class on every execution</strong> of the activity (unlike old Activiti). That is safe, but the class is not a Spring bean, so there is no dependency injection.
With <code>delegateExpression</code> the Spring bean is usually a <strong>singleton</strong>, shared by all threads, so it must not keep state in its fields (for example from field injection). Field injection (<code>camunda:field</code>) on a singleton is a classic concurrency bug.</p></aside>
<p><strong>Field injection</strong>: injecting constants/expressions into the delegate's fields:</p>
<pre><code class="language-xml">&lt;bpmn:serviceTask id=&quot;Notify&quot; camunda:class=&quot;com.acme.NotifyDelegate&quot;&gt;
  &lt;bpmn:extensionElements&gt;
    &lt;camunda:field name=&quot;channel&quot; stringValue=&quot;email&quot;/&gt;
    &lt;camunda:field name=&quot;recipient&quot;&gt;&lt;camunda:expression&gt;${customer.email}&lt;/camunda:expression&gt;&lt;/camunda:field&gt;
  &lt;/bpmn:extensionElements&gt;
&lt;/bpmn:serviceTask&gt;
</code></pre>
<p>Fields of type <code>org.camunda.bpm.engine.delegate.Expression</code> (e.g. <code>private Expression recipient;</code>) are evaluated in <code>execute</code>: <code>recipient.getValue(execution)</code>.</p>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>JavaDelegate does not exist. The counterpart is the <strong>job worker</strong> (<code>@JobWorker(type = "reserve-stock")</code> in the Camunda Spring Boot Starter), running outside the broker and communicating over gRPC/REST. The key difference: the worker is <strong>not in a transaction</strong> with the process. Completing a job is a separate network call, so the semantics are <em>at-least-once</em>. For migration there is a community "Camunda 7 Adapter" that runs a JavaDelegate as a job worker, and OpenRewrite recipes that rewrite the code.</p></aside>
"""),
("DelegateExecution: what is at hand", r"""
<pre><code class="language-java">execution.getVariable(&quot;x&quot;);                 // looks in the current scope and upwards
execution.getVariableLocal(&quot;x&quot;);            // only the current scope
execution.setVariable(&quot;x&quot;, v);              // overwrites where it exists; otherwise creates it in the highest scope
                                            // (usually the process instance; exception: an activity with input/output)
execution.setVariableLocal(&quot;x&quot;, v);         // the current scope
execution.getVariableTyped(&quot;customer&quot;);     // TypedValue (e.g. ObjectValue)
execution.removeVariable(&quot;x&quot;);

execution.getProcessInstanceId();
execution.getProcessBusinessKey();
execution.setProcessBusinessKey(&quot;ORD-1&quot;);
execution.getCurrentActivityId();           // the element's ID in the BPMN
execution.getCurrentActivityName();
execution.getEventName();                   // in an execution listener: start/end/take
execution.getTenantId();
execution.getBpmnModelElementInstance();    // the model element (e.g. to read camunda:properties)
execution.getProcessEngineServices();       // access to RuntimeService etc. from a delegate
execution.getProcessEngine();
execution.getSuperExecution();              // the execution in the parent process (call activity)
execution.createIncident(&quot;myType&quot;, &quot;config&quot;, &quot;message&quot;);  // a custom incident
</code></pre>
<p>Practical notes:</p>
<ul>
<li>Calling <strong>engine services from a delegate</strong> (e.g. <code>runtimeService.correlateMessage</code> for another process) is possible and runs in the same transaction, but it is a short road to deadlocks and <code>OptimisticLockingException</code> when you touch <strong>the same</strong> instance. Do not correlate messages to an instance from that instance's own delegate.</li>
<li>Variables set in a delegate reach the database only at the flush at the end of the transaction.</li>
<li>A delegate should not catch and swallow engine exceptions: it can leave the transaction in a <em>rollback-only</em> state.</li>
</ul>
"""),
("Execution listeners", r"""
<p>Code run on lifecycle events of an element, <strong>without drawing it on the diagram</strong>.</p>
<table>
<thead>
<tr>
<th>Event</th>
<th>Where</th>
<th>When</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>start</code></td>
<td>process, activity, gateway, event</td>
<td>entering the element</td>
</tr>
<tr>
<td><code>end</code></td>
<td>process, activity, gateway, event</td>
<td>leaving the element</td>
</tr>
<tr>
<td><code>take</code></td>
<td>sequence flow</td>
<td>taking the flow</td>
</tr>
</tbody>
</table>
<pre><code class="language-xml">&lt;bpmn:userTask id=&quot;Approve&quot;&gt;
  &lt;bpmn:extensionElements&gt;
    &lt;camunda:executionListener event=&quot;start&quot; delegateExpression=&quot;${auditListener}&quot;/&gt;
    &lt;camunda:executionListener event=&quot;end&quot;&gt;
      &lt;camunda:script scriptFormat=&quot;groovy&quot;&gt;execution.setVariable('approvedAt', new Date())&lt;/camunda:script&gt;
    &lt;/camunda:executionListener&gt;
  &lt;/bpmn:extensionElements&gt;
&lt;/bpmn:userTask&gt;
</code></pre>
<pre><code class="language-java">@Component
public class AuditListener implements ExecutionListener {
  public void notify(DelegateExecution execution) {
    log.info(&quot;{} {}&quot;, execution.getEventName(), execution.getCurrentActivityId());
  }
}
</code></pre>
<p>Uses: audit, setting technical variables, initialising data at process start, notifications. Listeners run in the same transaction, so an exception in a listener rolls back the step.</p>
<p>Global listeners (for every element of every process) are added through a <strong><code>BpmnParseListener</code></strong> in an engine plugin or, in Spring Boot, through the <strong>eventing bridge</strong> (<code>camunda.bpm.eventing.execution=true</code> + <code>@EventListener</code>), described in module 12.</p>
"""),
("Task listeners", r"""
<p>They apply only to <strong>user tasks</strong>.</p>
<table>
<thead>
<tr>
<th>Event</th>
<th>When</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>create</code></td>
<td>task created (after the properties from the XML are set)</td>
</tr>
<tr>
<td><code>assignment</code></td>
<td>assignee changed (also on creation with an assignee)</td>
</tr>
<tr>
<td><code>update</code></td>
<td>a task property changed (since 7.12): assignee, priority, due date, local variables…</td>
</tr>
<tr>
<td><code>complete</code></td>
<td>before the task completes (the task still exists)</td>
</tr>
<tr>
<td><code>delete</code></td>
<td>task deleted (e.g. interrupted by a boundary event, instance cancelled)</td>
</tr>
<tr>
<td><code>timeout</code></td>
<td>a timer defined in the listener (<code>camunda:timerEventDefinition</code>), e.g. a reminder after 2 days</td>
</tr>
</tbody>
</table>
<pre><code class="language-java">@Component
public class AssignByAmountListener implements TaskListener {
  public void notify(DelegateTask task) {
    Long amount = (Long) task.getVariable(&quot;amount&quot;);
    if (amount &gt; 10_000) task.addCandidateGroup(&quot;directors&quot;);
    task.setDueDate(Date.from(Instant.now().plus(Duration.ofDays(2))));
  }
}
</code></pre>
<p>Typical uses: dynamic assignment (e.g. from an external permission system), sending notifications about a new task, validation on <code>complete</code> (an exception blocks completion), escalations through <code>timeout</code>.</p>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>Execution listeners arrived in 8.6 (start/end) and user task listeners in 8.8 (e.g. creating, assigning, updating, completing); 8.9 added global listeners configured in the cluster. But, like everything in C8, they are <strong>jobs for workers</strong>, not code in the engine's transaction. A listener can stop a transition (e.g. reject a complete), but it does so through the worker's response.</p></aside>
"""),
("Input/Output mapping", r"""
<p><code>camunda:inputOutput</code> creates <strong>local variables</strong> of the activity (input) and copies values back to the parent scope (output). An activity with input/output gets its own scope.</p>
<pre><code class="language-xml">&lt;bpmn:serviceTask id=&quot;CalculatePrice&quot; camunda:delegateExpression=&quot;${priceCalculator}&quot;&gt;
  &lt;bpmn:extensionElements&gt;
    &lt;camunda:inputOutput&gt;
      &lt;camunda:inputParameter name=&quot;net&quot;&gt;${order.net}&lt;/camunda:inputParameter&gt;
      &lt;camunda:inputParameter name=&quot;currency&quot;&gt;PLN&lt;/camunda:inputParameter&gt;
      &lt;camunda:inputParameter name=&quot;items&quot;&gt;
        &lt;camunda:list&gt;&lt;camunda:value&gt;${a}&lt;/camunda:value&gt;&lt;camunda:value&gt;${b}&lt;/camunda:value&gt;&lt;/camunda:list&gt;
      &lt;/camunda:inputParameter&gt;
      &lt;camunda:outputParameter name=&quot;grossPrice&quot;&gt;${gross}&lt;/camunda:outputParameter&gt;
    &lt;/camunda:inputOutput&gt;
  &lt;/bpmn:extensionElements&gt;
&lt;/bpmn:serviceTask&gt;
</code></pre>
<ul>
<li>The delegate sees <code>net</code> and <code>currency</code> as local variables. Whatever it sets with <code>setVariable("gross", ...)</code> stays in the local scope; the <code>grossPrice</code> output copies it to the process.</li>
<li>Types: a text value, an expression, <code>camunda:list</code>, <code>camunda:map</code>, <code>camunda:script</code>.</li>
<li>Thanks to this, the same delegate can be used in many places with different data, which is a good pattern for "generic" delegates.</li>
<li>Watch out: an output mapping whose expression refers to a non-existent variable throws a <code>PropertyNotFoundException</code>.</li>
</ul>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p><code>zeebe:ioMapping</code> with FEEL expressions works the same way conceptually. The difference: in C8, by default <strong>all</strong> variables returned by the worker go to the process scope (propagated upwards), unless you define an output mapping, in which case only the mapped ones do.</p></aside>
"""),
("Scripts", r"""
<p>C7 supports scripts through JSR-223: <strong>Groovy</strong> (the most popular; requires the <code>groovy-jsr223</code> dependency), <strong>JavaScript</strong> (GraalVM JS, since Nashorn disappeared from JDK 15+), Python (Jython), Ruby (JRuby). A script can be:</p>
<ul>
<li>inline in a script task, a listener, input/output or a sequence flow condition,</li>
<li>a resource in the deployment (<code>camunda:resource="deployment://scripts/calc.groovy"</code>) or on the classpath (<code>classpath://...</code>).</li>
</ul>
<pre><code class="language-xml">&lt;bpmn:scriptTask id=&quot;Calc&quot; scriptFormat=&quot;groovy&quot; camunda:resultVariable=&quot;discount&quot;&gt;
  &lt;bpmn:script&gt;amount &gt; 1000 ? amount * 0.05 : 0&lt;/bpmn:script&gt;
&lt;/bpmn:scriptTask&gt;
</code></pre>
<p>A script can use process variables, <code>execution</code> (or <code>task</code>) and beans (in Spring).</p>
<p>Risks and good practices:</p>
<ul>
<li>Scripts in the model are code without unit tests and without code review in an IDE; most projects limited them to simple transformations.</li>
<li><strong>Security:</strong> anyone who can deploy BPMN (for example through an open REST API) can run arbitrary code on the server. Since 7.x you can restrict script engines (e.g. by disabling Groovy, setting <code>scriptEngineNameJavaScript</code>, configuring the GraalJS sandbox).</li>
<li>Compiled scripts are cached (<code>enableScriptCompilation</code>).</li>
</ul>
"""),
("Connectors", r"""
<p><strong>Camunda Connect</strong> (<code>camunda-connect-http-client</code>, <code>camunda-connect-soap-http-client</code> + <code>camunda-engine-plugin-connect</code>) lets you call HTTP without Java code:</p>
<pre><code class="language-xml">&lt;bpmn:serviceTask id=&quot;CallApi&quot;&gt;
  &lt;bpmn:extensionElements&gt;
    &lt;camunda:connector&gt;
      &lt;camunda:connectorId&gt;http-connector&lt;/camunda:connectorId&gt;
      &lt;camunda:inputOutput&gt;
        &lt;camunda:inputParameter name=&quot;url&quot;&gt;https://api.acme.com/orders/${orderId}&lt;/camunda:inputParameter&gt;
        &lt;camunda:inputParameter name=&quot;method&quot;&gt;GET&lt;/camunda:inputParameter&gt;
        &lt;camunda:outputParameter name=&quot;status&quot;&gt;${response.statusCode}&lt;/camunda:outputParameter&gt;
      &lt;/camunda:inputOutput&gt;
    &lt;/camunda:connector&gt;
  &lt;/bpmn:extensionElements&gt;
&lt;/bpmn:serviceTask&gt;
</code></pre>
<p>In practice it was rarely used in serious projects: weak error handling, parsing logic in scripts, hard to test. A JavaDelegate with an ordinary HTTP client, or an external task, usually won.</p>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p><strong>Connectors</strong> in C8 are an entirely different and central feature: ready-made integrations (REST, Kafka, SQS, Slack, AI Agent…) with element templates in the Modeler, run in the Connector Runtime as job workers. So "connector" means something different in C7 and C8.</p></aside>
"""),
],
quiz=[
("You have a Spring bean (singleton) used through camunda:delegateExpression, and camunda:field was added in the model. What is the risk?", ["No risk: the engine creates a copy of the bean", "Field injection stores values in the fields of a shared singleton, so threads race each other", "The deployment fails", "The bean is created again"], 1, "With delegateExpression the engine uses the bean from the context (usually a singleton). State in its fields is shared by all Job Executor threads and HTTP requests."),
("Which task listener lets you block a task's completion with validation?", ["create", "assignment", "complete (an exception in the listener rolls back the complete)", "delete"], 2, "The complete listener runs before the task ends, in the same transaction; an exception rolls back the whole complete operation."),
("A delegate calls execution.setVariable(\"x\", 1) in an activity with inputOutput, and the variable x did not exist before. Where does it end up?", ["In the activity's local scope (because input/output creates a scope); getting it out needs an output mapping", "Always in the process instance", "In every scope", "It throws an exception"], 0, "An activity with input/output has its own isolated scope, and a new variable stays in it. Only an outputParameter takes it outside. This is a common \"why did my variable disappear after the task?\"."),
("Why are BPMN scripts deployed through an open REST API a security problem?", ["Because they slow down the engine", "Because they allow arbitrary code to run on the engine's server", "Because they are not versioned", "They are not a problem"], 1, "Deploying BPMN with a Groovy script task is practically remote code execution. Hence REST authentication and restricting script engines."),
("What is the closest counterpart of a JavaDelegate in C8?", ["An execution listener", "A connector template", "A job worker handling a given job type (outside the broker, without a shared transaction)", "A FEEL script"], 2, "C8 does not run user code inside the engine. A service task creates a job, which is handled by an external worker with at-least-once semantics."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm04_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
