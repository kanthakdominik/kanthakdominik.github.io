M = dict(
n=3, t="Process Engine API", short="Engine API", track="Java Developer",
intro="The engine services, starting and querying instances, the execution tree, the REST API and exceptions: everything your application code uses to \"talk\" to the engine.",
lessons=[
("ProcessEngine and the services", r"""
<p>The entry point is <code>ProcessEngine</code> (a bean in Spring Boot; outside Spring, <code>ProcessEngines.getDefaultProcessEngine()</code> or <code>ProcessEngineConfiguration...buildProcessEngine()</code>). You get the services from it; in Spring you inject them directly.</p>
<table>
<thead>
<tr>
<th>Service</th>
<th>What it is for</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>RepositoryService</code></td>
<td>deployments, process/decision definitions, suspending definitions, the BPMN model (<code>getBpmnModelInstance</code>)</td>
</tr>
<tr>
<td><code>RuntimeService</code></td>
<td>starting instances, message correlation, signals, variables, instance modification and migration, queries for executions/instances/incidents/subscriptions</td>
</tr>
<tr>
<td><code>TaskService</code></td>
<td>user tasks: queries, claim, complete, delegate, assignee, comments, attachments, task variables</td>
</tr>
<tr>
<td><code>HistoryService</code></td>
<td>history queries, reports, history cleanup, deleting history</td>
</tr>
<tr>
<td><code>ManagementService</code></td>
<td>jobs (execute, set retries, suspend), job definitions, batches, metrics, engine properties, tables (<code>getTableCount</code>)</td>
</tr>
<tr>
<td><code>IdentityService</code></td>
<td>users, groups, tenants, <code>setAuthenticatedUserId</code></td>
</tr>
<tr>
<td><code>AuthorizationService</code></td>
<td>authorizations</td>
</tr>
<tr>
<td><code>ExternalTaskService</code></td>
<td>fetchAndLock, complete, handleFailure, handleBpmnError: the Java API for external tasks</td>
</tr>
<tr>
<td><code>DecisionService</code></td>
<td>evaluating DMN decisions</td>
</tr>
<tr>
<td><code>FormService</code></td>
<td>forms (start/task form data, keys)</td>
</tr>
<tr>
<td><code>FilterService</code></td>
<td>Tasklist filters</td>
</tr>
<tr>
<td><code>CaseService</code></td>
<td>CMMN</td>
</tr>
</tbody>
</table>
<p>Every service method call is a <strong>Command</strong> executed by the <code>CommandExecutor</code> within its own <code>CommandContext</code>, that is, in a separate transaction (or one joined to an existing transaction). All services are thread-safe.</p>
<pre><code class="language-java">@Service
@RequiredArgsConstructor
class OrderStarter {
  private final RuntimeService runtimeService;

  public String start(Order order) {
    ProcessInstance pi = runtimeService.startProcessInstanceByKey(
        &quot;order-process&quot;,
        order.getId(),                         // business key
        Variables.createVariables()
            .putValue(&quot;orderId&quot;, order.getId())
            .putValue(&quot;amount&quot;, order.getTotal()));
    return pi.getId();
  }
}
</code></pre>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>There is no local engine: instead of services there is a <strong>client</strong> (<code>CamundaClient</code>, formerly <code>ZeebeClient</code>) and a REST API: <code>newCreateInstanceCommand().bpmnProcessId("order-process").latestVersion().variables(...).send()</code>. State queries (history, tasks) go to an API backed by secondary storage (Elasticsearch/OpenSearch or an RDBMS), not to "the same database".</p></aside>
"""),
("Starting instances and the business key", r"""
<p>Ways to start an instance:</p>
<pre><code class="language-java">// the simplest
runtimeService.startProcessInstanceByKey(&quot;order-process&quot;, businessKey, vars);

// by the ID of a specific definition (a specific version)
runtimeService.startProcessInstanceById(&quot;order-process:7:a1b2...&quot;, vars);

// through a message (message start event)
runtimeService.createMessageCorrelation(&quot;OrderReceived&quot;)
    .processInstanceBusinessKey(orderId)
    .setVariables(vars)
    .correlateStartMessage();

// builder: start in the middle of the process, return the variables
ProcessInstanceWithVariables pi = runtimeService
    .createProcessInstanceByKey(&quot;order-process&quot;)
    .businessKey(orderId)
    .setVariables(vars)
    .startBeforeActivity(&quot;ReserveStock&quot;)   // skips the beginning of the process
    .executeWithVariablesInReturn();
</code></pre>
<p>The <strong>business key</strong> is a domain identifier (e.g. an order number) stored on the instance (<code>BUSINESS_KEY_</code> in <code>ACT_RU_EXECUTION</code> and <code>ACT_HI_PROCINST</code>).</p>
<ul>
<li>It does not have to be unique (the engine does not enforce it); if you need uniqueness you have to ensure it yourself.</li>
<li>It is indexed and very convenient for correlation: <code>.processInstanceBusinessKey("ORD-123")</code>.</li>
<li>It is visible in Cockpit and you can filter by it in Tasklist.</li>
<li>It is not passed automatically to a call activity (you need <code>camunda:in businessKey</code>).</li>
<li>It can be changed: <code>runtimeService.updateBusinessKey(...)</code> or, in a delegate, <code>execution.setProcessBusinessKey(...)</code>.</li>
</ul>
<p>A call to <code>startProcessInstanceByKey</code> <strong>executes the process synchronously up to the first wait state</strong> and only then returns. If there are three service tasks without async on the way, the caller (e.g. a REST controller) waits for all of them, and an exception in the third rolls back the start of the whole instance.</p>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p><code>createInstance</code> returns as soon as the command has been written (the instance "lives" asynchronously). The <code>withResult()</code> variant lets you wait for completion. There is no classic business key: a correlation variable is used instead; Camunda announced a <em>business ID</em> field for newer 8.x versions.</p></aside>
"""),
("The Query API", r"""
<p>Every service has a fluent query. It always ends with <code>list()</code>, <code>listPage(first, max)</code>, <code>singleResult()</code> or <code>count()</code>.</p>
<pre><code class="language-java">List&lt;Task&gt; tasks = taskService.createTaskQuery()
    .processDefinitionKey(&quot;order-process&quot;)
    .taskCandidateGroup(&quot;managers&quot;)
    .taskUnassigned()
    .processVariableValueGreaterThan(&quot;amount&quot;, 1000)
    .orderByTaskCreateTime().desc()
    .listPage(0, 50);

long incidents = runtimeService.createIncidentQuery()
    .processDefinitionKeyIn(&quot;order-process&quot;)
    .count();

HistoricProcessInstance hpi = historyService.createHistoricProcessInstanceQuery()
    .processInstanceBusinessKey(&quot;ORD-123&quot;)
    .singleResult();   // DO NOT use if there can be &gt; 1 result: it throws an exception
</code></pre>
<p>Things that come up in practice:</p>
<ul>
<li><code>singleResult()</code> throws a <code>ProcessEngineException</code> when there is more than one result.</li>
<li>Filtering by variable values (<code>processVariableValueEquals</code>, <code>variableValueLike</code>) does a JOIN with <code>ACT_RU_VARIABLE</code>; with millions of rows it can be slow. String values longer than about 4,000 characters cannot be filtered.</li>
<li>Queries can be <strong>OR</strong>-ed: <code>.or().taskAssignee("x").taskCandidateGroup("y").endOr()</code>.</li>
<li><code>createNativeProcessInstanceQuery().sql("...")</code>: native SQL when the fluent API is not enough (table prefix: <code>managementService.getTableName(...)</code>).</li>
<li><strong>Always paginate.</strong> A <code>list()</code> over a history table in production is asking for an OOM.</li>
</ul>
"""),
("The execution tree and activity instances", r"""
<p>This topic is key for debugging and for operations on instances. A process instance at runtime is a <strong>tree of executions</strong> (<code>ACT_RU_EXECUTION</code>):</p>
<ul>
<li>The <strong>process instance</strong> is the root of the tree (the execution whose <code>id == processInstanceId</code>).</li>
<li>A parallel gateway creates <strong>concurrent executions</strong>, one per branch.</li>
<li>Elements with their own scope (subprocess, an activity with a boundary event, an activity with input/output, multi-instance) create <strong>scope executions</strong>; local variables live in them.</li>
<li>The engine "compacts" the tree when it can, so the number of executions does not correspond 1:1 to the number of active tokens.</li>
</ul>
<p>Because the execution tree is an implementation detail, C7 offers a clearer picture: the <strong>activity instance tree</strong>.</p>
<pre><code class="language-java">ActivityInstance tree = runtimeService.getActivityInstance(processInstanceId);
// ProcessInstance
//  ├─ SubProcess_1 (activity instance)
//  │   └─ UserTask_A
//  └─ UserTask_B
for (ActivityInstance child : tree.getChildActivityInstances()) { ... }
tree.getActivityInstances(&quot;UserTask_A&quot;);   // by activity ID
</code></pre>
<p>The activity instance ID (e.g. <code>UserTask_A:3f8e...</code>) is needed for <strong>instance modification</strong> (<code>cancelActivityInstance(...)</code>), and this is exactly the view Cockpit shows (the "tokens" on the diagram).</p>
"""),
("The REST API", r"""
<p>Every distribution (Run, Spring Boot with <code>camunda-bpm-spring-boot-starter-rest</code>, shared engine) can expose the REST API at <strong><code>/engine-rest</code></strong> (in Run: <code>/engine-rest</code>; in Spring Boot also <code>/engine-rest</code> by default). It covers practically the whole Java API.</p>
<pre><code class="language-http">POST /engine-rest/process-definition/key/order-process/start
Content-Type: application/json

{
  &quot;businessKey&quot;: &quot;ORD-123&quot;,
  &quot;variables&quot;: {
    &quot;amount&quot;:   { &quot;value&quot;: 1500, &quot;type&quot;: &quot;Integer&quot; },
    &quot;customer&quot;: { &quot;value&quot;: &quot;{\&quot;id\&quot;:7}&quot;, &quot;type&quot;: &quot;Json&quot; }
  },
  &quot;withVariablesInReturn&quot;: true
}
</code></pre>
<p>Key endpoints: <code>/process-definition</code>, <code>/process-instance</code>, <code>/task</code> (<code>/task/{id}/complete</code>, <code>/claim</code>), <code>/message</code> (correlation), <code>/signal</code>, <code>/external-task</code> (<code>/fetchAndLock</code>, <code>/{id}/complete</code>, <code>/failure</code>, <code>/bpmnError</code>), <code>/job</code> (<code>/{id}/retries</code>), <code>/incident</code>, <code>/history/*</code>, <code>/deployment/create</code> (multipart; this is how the Modeler deploys), <code>/decision-definition/key/{key}/evaluate</code>.</p>
<p>Variables in REST have the format <strong><code>{ "value": ..., "type": ..., "valueInfo": {...} }</code></strong>; Java objects are sent as <code>"type": "Object"</code> with <code>valueInfo.objectTypeName</code> and <code>serializationDataFormat: "application/json"</code>.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>REST API security</b></div><p><strong>The C7 REST API has no authentication by default.</strong> You have to enable a filter (e.g. <code>HttpBasicAuthenticationFilter</code> for Basic Auth against the IdentityService) or protect it with your own mechanism (Spring Security, a gateway). In Camunda Run you enable it in <code>production.yml</code> (<code>camunda.bpm.run.auth.enabled: true</code>). An open <code>/engine-rest</code> in production is a real security incident: among other things, it lets anyone deploy a process containing a script.</p></aside>
<p>OpenAPI: C7 publishes an OpenAPI specification of the REST API (since 7.13), from which you can generate a client.</p>
"""),
("Engine exceptions", r"""
<table>
<thead>
<tr>
<th>Exception</th>
<th>When</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>ProcessEngineException</code></td>
<td>the base one (a RuntimeException): any engine error</td>
</tr>
<tr>
<td><code>OptimisticLockingException</code></td>
<td>a conflict between concurrent modifications of the same data (<code>REV_</code>)</td>
</tr>
<tr>
<td><code>NullValueException</code> / <code>NotFoundException</code></td>
<td>no object with the given ID (e.g. the task has already been completed)</td>
</tr>
<tr>
<td><code>BadUserRequestException</code></td>
<td>an invalid API call (in REST → 400)</td>
</tr>
<tr>
<td><code>MismatchingMessageCorrelationException</code></td>
<td>correlation: 0 or &gt;1 matching subscriptions with <code>correlate()</code></td>
</tr>
<tr>
<td><code>AuthorizationException</code></td>
<td>missing permissions (when authorizations are enabled)</td>
</tr>
<tr>
<td><code>SuspendedEntityInteractionException</code></td>
<td>an operation on a suspended instance/definition</td>
</tr>
<tr>
<td><code>ScriptEvaluationException</code>, <code>ProcessEngineException</code> wrapping a <code>PropertyNotFoundException</code></td>
<td>a script / expression error</td>
</tr>
<tr>
<td><code>BpmnError</code></td>
<td><strong>not a technical error</strong>: thrown from code, caught by an error event in the model</td>
</tr>
</tbody>
</table>
<p>In the REST API exceptions are mapped to JSON <code>{"type": "...", "message": "...", "code": ...}</code> with status 400/404/500. Since 7.15 there is a <code>code</code> field with error codes (e.g. for OLE).</p>
"""),
],
quiz=[
("A client calls startProcessInstanceByKey. The process is: start → service A → service B → user task. When does the call return?", ["Immediately after the instance is saved", "After A and B have run, when the instance reaches the user task (a wait state) and the transaction is committed", "After the user task is completed", "After A has run"], 1, "The engine executes the process synchronously in the caller's thread up to the first wait state. An exception in B also rolls back the start of the instance."),
("What is the business key in C7?", ["A unique technical key enforced by the database", "A domain identifier of the instance, indexed but without enforced uniqueness", "The process definition key", "A key for encrypting variables"], 1, "The business key is a field on the instance used for correlation and searching. The engine does not guarantee uniqueness."),
("What is runtimeService.getActivityInstance(processInstanceId) for?", ["It returns a list of rows from ACT_RU_EXECUTION", "It returns the activity instance tree, a logical picture of where the tokens are, which is needed among other things for instance modification", "It returns the activity history", "It starts an activity"], 1, "The execution tree is an implementation detail (compaction, scope executions). The activity instance tree is a stable, logical view used by Cockpit and the modification API."),
("What is the default authentication state of the C7 REST API?", ["Off: you have to enable a filter or protect the endpoint yourself", "Basic Auth on", "OAuth2 on", "mTLS on"], 0, "/engine-rest is open by default. In Spring Boot you register a filter (e.g. HttpBasicAuthenticationFilter); in Run, camunda.bpm.run.auth.enabled."),
("What happens with taskQuery()...singleResult() when 3 tasks match?", ["It returns the first", "It returns null", "It throws a ProcessEngineException", "It returns a random one"], 2, "singleResult() expects 0 or 1 results. With more it throws an exception, a common bug in code that \"always worked\" on test data."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm03_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
