M = dict(
n=2, t="BPMN modelling in Camunda 7", short="BPMN in C7", track="Foundation",
intro="Which parts of BPMN 2.0 C7 actually executes, what the `camunda:` extensions look like in XML, how JUEL expressions work and how the engine versions definitions.",
lessons=[
("camunda: extensions in XML", r"""
<p>BPMN 2.0 is a standard, but the engine needs execution details (which class, which variable, who the assignee is). C7 keeps them in attributes and elements from the namespace <strong><code>xmlns:camunda="http://camunda.org/schema/1.0/bpmn"</code></strong>. In the Modeler you pick "Camunda Platform 7" as the target platform, and the properties panel then shows these fields.</p>
<pre><code class="language-xml">&lt;bpmn:process id=&quot;order-process&quot; name=&quot;Order handling&quot; isExecutable=&quot;true&quot;
              camunda:historyTimeToLive=&quot;P180D&quot;
              camunda:versionTag=&quot;2.3.0&quot;
              camunda:candidateStarterGroups=&quot;sales&quot;&gt;

  &lt;bpmn:startEvent id=&quot;StartEvent_1&quot; camunda:initiator=&quot;initiator&quot;/&gt;

  &lt;bpmn:serviceTask id=&quot;ReserveStock&quot; name=&quot;Reserve stock&quot;
                    camunda:asyncBefore=&quot;true&quot;
                    camunda:delegateExpression=&quot;${reserveStockDelegate}&quot;&gt;
    &lt;bpmn:extensionElements&gt;
      &lt;camunda:failedJobRetryTimeCycle&gt;R3/PT5M&lt;/camunda:failedJobRetryTimeCycle&gt;
      &lt;camunda:inputOutput&gt;
        &lt;camunda:inputParameter name=&quot;sku&quot;&gt;${order.sku}&lt;/camunda:inputParameter&gt;
      &lt;/camunda:inputOutput&gt;
    &lt;/bpmn:extensionElements&gt;
  &lt;/bpmn:serviceTask&gt;

  &lt;bpmn:userTask id=&quot;Approve&quot; name=&quot;Approve&quot;
                 camunda:assignee=&quot;${initiator}&quot;
                 camunda:candidateGroups=&quot;managers&quot;
                 camunda:dueDate=&quot;${dateTime().plusDays(2).toDate()}&quot;
                 camunda:formKey=&quot;camunda-forms:deployment:approve.form&quot;/&gt;
&lt;/bpmn:process&gt;
</code></pre>
<p>The most important attributes, worth recognising at a glance:</p>
<table>
<thead>
<tr>
<th>Attribute / element</th>
<th>Where</th>
<th>Meaning</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>isExecutable="true"</code></td>
<td>process</td>
<td>without it the engine ignores the process on deployment</td>
</tr>
<tr>
<td><code>camunda:historyTimeToLive</code></td>
<td>process</td>
<td>history TTL; <strong>required</strong> by default since 7.20</td>
</tr>
<tr>
<td><code>camunda:versionTag</code></td>
<td>process</td>
<td>a "business" version (e.g. semver), independent of the engine's version number</td>
</tr>
<tr>
<td><code>camunda:class</code> / <code>expression</code> / <code>delegateExpression</code> / <code>type="external"</code> + <code>topic</code></td>
<td>service/send task, listener</td>
<td>implementation of the logic</td>
</tr>
<tr>
<td><code>camunda:asyncBefore</code> / <code>asyncAfter</code> / <code>exclusive</code></td>
<td>almost every element</td>
<td>save points, transactions, jobs</td>
</tr>
<tr>
<td><code>camunda:assignee</code>, <code>candidateUsers</code>, <code>candidateGroups</code>, <code>dueDate</code>, <code>followUpDate</code>, <code>priority</code></td>
<td>user task</td>
<td>task assignment</td>
</tr>
<tr>
<td><code>camunda:formKey</code>, <code>camunda:formRef</code></td>
<td>user task, start event</td>
<td>form</td>
</tr>
<tr>
<td><code>camunda:inputOutput</code></td>
<td>activities</td>
<td>local variable mapping</td>
</tr>
<tr>
<td><code>camunda:in</code> / <code>camunda:out</code></td>
<td>call activity</td>
<td>passing variables to/from the subprocess</td>
</tr>
<tr>
<td><code>camunda:executionListener</code>, <code>camunda:taskListener</code></td>
<td>extensionElements</td>
<td>listeners</td>
</tr>
<tr>
<td><code>camunda:failedJobRetryTimeCycle</code></td>
<td>extensionElements</td>
<td>job retry strategy</td>
</tr>
<tr>
<td><code>camunda:properties</code></td>
<td>extensionElements</td>
<td>arbitrary key–value pairs (read through the model API)</td>
</tr>
</tbody>
</table>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>The namespace is <code>zeebe:</code> (e.g. <code>zeebe:taskDefinition type="..."</code>, <code>zeebe:ioMapping</code>, <code>zeebe:assignmentDefinition</code>, <code>zeebe:subscription correlationKey=...</code>). C7 models are <strong>not</strong> executable in C8 without conversion; that is what the Migration Analyzer &amp; Diagram Converter is for.</p></aside>
"""),
("BPMN coverage in C7", r"""
<p>C7 supports a very broad subset of BPMN 2.0, broader than C8 for most of its history. It is worth knowing what is <strong>specific</strong> to C7.</p>
<p><strong>Tasks:</strong> service, send, receive, user, manual (no-op), business rule (DMN), script, call activity, subprocess, event subprocess, <strong>transaction subprocess</strong>.</p>
<p><strong>Gateways:</strong> exclusive (XOR), parallel (AND), inclusive (OR), event-based. No <em>complex gateway</em>.</p>
<p><strong>Events:</strong> none, message, timer, error, escalation, signal, <strong>conditional</strong>, compensation, link, terminate, <strong>cancel</strong> (only in a transaction subprocess).</p>
<p>Not supported, among others: complex gateway, ad-hoc subprocess, choreographies, execution of data objects/data stores (those are notation only).</p>
<p>A few subtleties that show up in practice:</p>
<ul>
<li>An <strong>inclusive gateway join</strong> in C7 waits for every branch that "can still arrive"; in complex models (loops) this can be counter-intuitive.</li>
<li>A <strong>parallel gateway join</strong> does not check where tokens came from, it counts arrivals. A model with wrongly connected branches can deadlock or "let through" too early.</li>
<li>A <strong>manual task</strong> and a <strong>none task</strong> are executed immediately (no wait state).</li>
<li>A <strong>send task</strong> and a <strong>message end/intermediate throw event</strong> behave like a service task: you have to supply the implementation yourself (class/delegateExpression/external); the engine does not "send" anything.</li>
<li>A <strong>receive task</strong> is a wait state with a message subscription.</li>
</ul>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>Differences in coverage (roughly)</b></div><p>In C8 some elements arrived gradually: escalation and link (8.2), signal (8.2–8.3), compensation (8.5), inclusive gateway join (8.6), execution listeners (8.6), task listeners (8.8), conditional events (8.9). <strong>The transaction subprocess and the cancel event are not supported.</strong> On the other hand, C8 has the ad-hoc subprocess (important for AI agents), which C7 does not. When comparing, always check the release notes of the specific version.</p></aside>
"""),
("JUEL expressions", r"""
<p>C7 uses <strong>JUEL</strong> (Java Unified Expression Language, the same as in JSP/JSF) almost everywhere in the model: flow conditions, assignee, delegateExpression, input/output, dueDate.</p>
<pre><code class="language-text">${amount &gt; 1000}                         condition on a sequence flow
${order.customer.vip}                    object property (getter)
${orderService.isValid(execution)}       call to a Spring bean method
${execution.getVariable(&quot;x&quot;)}            access to DelegateExecution
${task.assignee}                         in a task listener
${authenticatedUserId}                   the currently authenticated user
${dateTime().plusDays(2).toDate()}       Joda DateTime (built-in function)
${currentUser()} / ${currentUserGroups()}  functions in query/filter context
</code></pre>
<p>What is available in the context of an expression:</p>
<ol>
<li><strong>Process variables</strong> (from the current scope and up the hierarchy).</li>
<li><strong>Beans</strong>: in Spring Boot, all beans from the context (as long as the <code>ExpressionManager</code> is the <code>SpringExpressionManager</code>, which the starter sets up automatically). You can restrict this with <code>beans</code> in the configuration.</li>
<li>Context objects: <code>execution</code>, <code>task</code>, <code>externalTask</code>, <code>authenticatedUserId</code>.</li>
</ol>
<p><code>${...}</code> and <code>#{...}</code> are treated the same in C7 (both are <em>immediate evaluation</em>).</p>
<p>A typical error: <strong><code>PropertyNotFoundException: Cannot resolve identifier 'xyz'</code></strong>: the variable is not in scope (for example a gateway condition refers to a variable that was not set on one of the paths). The fix: set a default value, or use <code>${execution.getVariable('xyz') != null &amp;&amp; ...}</code>.</p>
<p>Conditions on the outgoing flows of an XOR: the engine takes the <strong>first</strong> condition that holds, in XML order; if none matches and there is no <em>default flow</em> → <code>ProcessEngineException</code> ("No outgoing sequence flow…").</p>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p><strong>FEEL</strong> (Friendly Enough Expression Language, from DMN) everywhere; expressions start with <code>=</code> (e.g. <code>=amount &gt; 1000</code>). There is no access to Spring beans or to "execution": an expression sees only variables. This is a big change during migration: every <code>${bean.method()}</code> has to move into a worker.</p></aside>
"""),
("Deployments and definition versioning", r"""
<p>Each <strong>deployment</strong> is a bundle of resources (BPMN, DMN, CMMN, forms, scripts) stored in <code>ACT_RE_DEPLOYMENT</code> + <code>ACT_GE_BYTEARRAY</code>. From each BPMN file the engine creates <strong>process definitions</strong> in <code>ACT_RE_PROCDEF</code>.</p>
<pre><code class="language-java">Deployment d = repositoryService.createDeployment()
    .name(&quot;order-app&quot;)
    .addClasspathResource(&quot;bpmn/order.bpmn&quot;)
    .enableDuplicateFiltering(true)   // do not create a new version if nothing changed
    .deploy();
</code></pre>
<p>The versioning rules:</p>
<ul>
<li>The definition key is the process <code>id</code> in the XML (e.g. <code>order-process</code>). Every deployment of a changed file with that key creates a <strong>new version</strong> (1, 2, 3…), and the definition ID is <code>order-process:3:&lt;uuid&gt;</code>.</li>
<li><code>startProcessInstanceByKey("order-process")</code> starts the <strong>latest</strong> version.</li>
<li><strong>Running instances stay on their version</strong>: a new deployment does not change them. To move them you need <strong>instance migration</strong> (module 14).</li>
<li><code>enableDuplicateFiltering(true)</code> (and <code>deployChangedOnly</code> in <code>processes.xml</code>) prevents new versions being created on every application start. The Spring Boot starter does this automatically for auto-deployment.</li>
<li><code>versionTag</code> is the business version: you can look a definition up by it (<code>createProcessDefinitionQuery().versionTag("2.3.0")</code>), start an instance by that definition's ID and bind a call activity to it (<code>calledElementBinding="versionTag"</code>).</li>
<li>Deleting a deployment with running instances requires <code>cascade=true</code> (which also deletes the instances and their history!).</li>
</ul>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Timer and message start events and new versions</b></div><p>When a new version is deployed, the engine <strong>removes the timer start event jobs and message start event subscriptions of the previous version</strong> and creates them for the new one. If the new version no longer has a timer start event, the recurring process simply stops starting. A classic surprise after a deployment.</p></aside>
"""),
("Call activity and multi-instance", r"""
<p>A <strong>call activity</strong> calls a separate process definition (the subprocess is a separate instance with its own <code>PROC_INST_ID_</code>, linked through <code>SUPER_EXECUTION_ID_</code>).</p>
<pre><code class="language-xml">&lt;bpmn:callActivity id=&quot;CallPayment&quot; calledElement=&quot;payment-process&quot;
                   camunda:calledElementBinding=&quot;latest&quot;&gt;
  &lt;bpmn:extensionElements&gt;
    &lt;camunda:in businessKey=&quot;#{execution.processBusinessKey}&quot;/&gt;
    &lt;camunda:in source=&quot;orderId&quot; target=&quot;orderId&quot;/&gt;
    &lt;camunda:in sourceExpression=&quot;${order.total}&quot; target=&quot;amount&quot;/&gt;
    &lt;camunda:out source=&quot;paymentStatus&quot; target=&quot;paymentStatus&quot;/&gt;
    &lt;!-- or everything: &lt;camunda:in variables=&quot;all&quot;/&gt; --&gt;
  &lt;/bpmn:extensionElements&gt;
&lt;/bpmn:callActivity&gt;
</code></pre>
<ul>
<li><code>calledElementBinding</code>: <code>latest</code> (the default), <code>deployment</code> (the version from the same deployment), <code>version</code> (a specific number), <code>versionTag</code>.</li>
<li><strong>Variables are not passed automatically</strong>: you have to map them with <code>camunda:in</code>/<code>camunda:out</code> (or <code>variables="all"</code>, which is convenient but quickly makes a mess).</li>
<li>The subprocess's business key also has to be passed explicitly (<code>camunda:in businessKey=...</code>).</li>
<li>An exception or technical error in the subprocess rolls back the transaction in the parent process too (unless there is an async point in between). A <code>BpmnError</code> propagates up to a boundary event on the call activity.</li>
</ul>
<p><strong>Multi-instance</strong> (a "for each element" loop):</p>
<pre><code class="language-xml">&lt;bpmn:userTask id=&quot;Review&quot; camunda:assignee=&quot;${reviewer}&quot;&gt;
  &lt;bpmn:multiInstanceLoopCharacteristics isSequential=&quot;false&quot;
       camunda:collection=&quot;${reviewers}&quot; camunda:elementVariable=&quot;reviewer&quot;&gt;
    &lt;bpmn:completionCondition&gt;${nrOfCompletedInstances &gt;= 2}&lt;/bpmn:completionCondition&gt;
  &lt;/bpmn:multiInstanceLoopCharacteristics&gt;
&lt;/bpmn:userTask&gt;
</code></pre>
<ul>
<li>Built-in variables: <code>nrOfInstances</code>, <code>nrOfActiveInstances</code>, <code>nrOfCompletedInstances</code>, <code>loopCounter</code>.</li>
<li>A parallel MI creates all its instances <strong>in one transaction</strong>; with 5,000 elements that is one gigantic transaction. The fix: <code>camunda:asyncBefore</code> on the <strong>inner</strong> activity (each instance becomes a separate job) and/or <code>asyncBefore</code> on the <em>multi-instance body</em> (in the Modeler: "Multi-instance → Asynchronous before").</li>
<li>Collect results from parallel instances carefully: writing to the same list variable from many jobs means optimistic locking conflicts. It is better to write locally and aggregate after completion.</li>
</ul>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>Multi-instance has <code>inputCollection</code>, <code>inputElement</code>, <strong><code>outputCollection</code> and <code>outputElement</code></strong>, so collecting results is built in. Each instance is a separate step in the log anyway, so there is no "one gigantic transaction" problem. A call activity propagates all variables in both directions by default (configurable).</p></aside>
"""),
],
quiz=[
("What happens to running instances of version 3 after version 4 of the same process is deployed?", ["They are migrated to version 4 automatically", "They stay on version 3 until they finish, unless you migrate them explicitly", "They are cancelled", "The deployment fails as long as version 3 instances exist"], 1, "Versions are immutable, and instances are bound to their definition. Moving them requires the Migration API (MigrationPlan)."),
("You deployed a new version of a process with the recurring timer start event removed from the model. What happens?", ["The old timer keeps starting the previous version", "The previous version's timer start job is removed, so the process stops starting on a schedule", "The deployment is rejected", "The timer starts the new version"], 1, "When a new version is deployed, the engine removes the previous version's timer start jobs (and message start subscriptions). No timer in the new version means no starts."),
("An XOR gateway has two outgoing flows with conditions, neither condition holds and there is no default flow. What does C7 do?", ["Takes the first flow", "Ends the instance", "Throws a ProcessEngineException and rolls the transaction back to the last wait state", "Creates an incident without rolling back"], 2, "No matching flow is an execution error. If there was no async point/wait state before the gateway in this transaction, the exception reaches the caller (e.g. REST); if it was a job, the job fails and after the retries an incident is created."),
("How do you pass the business key to a process called by a call activity?", ["It happens automatically", "With <camunda:in businessKey=\"#{execution.processBusinessKey}\"/>", "With camunda:out", "You cannot: a subprocess cannot have a business key"], 1, "Neither variables nor the business key are passed by default. The business key is mapped with the businessKey attribute of camunda:in."),
("You have a parallel multi-instance user task for 3,000 people, the start takes very long and ends in a transaction timeout. What helps most?", ["Switching to sequential", "asyncBefore on the inner activity (and/or on the multi-instance body), so that creating the instances is split into jobs", "Raising the historyLevel", "Adding a default flow"], 1, "A parallel MI creates all its instances in one transaction. Async splits this into separate jobs run by the Job Executor."),
("Which BPMN elements does C7 support but C8 does not?", ["Message boundary event", "Call activity", "Transaction subprocess with a cancel event", "Timer start event"], 2, "The transaction subprocess and the cancel end/boundary event exist in C7 and are not supported in C8. The other elements work in both versions."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm02_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
