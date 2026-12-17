M = dict(
n=4, t="Modelling for Zeebe: what works and what does not", short="Modelling for Zeebe", track="Modelling",
intro="Which BPMN elements Zeebe executes, which it does not and what to use instead, what the XML of an executable model looks like and how processes are versioned.",
lessons=[
("Executable model versus descriptive model", r"""
<p>The same BPMN diagram can be used to talk about a process or to execute it. A descriptive model may use any element of the notation, because only people read it. An executable model must also meet the engine's requirements: every element must be supported, every service task must have a job type, every exclusive gateway must have conditions, and the process must be marked as executable.</p>
<p>In practice it works well to start with a model the business understands and gradually "harden" it: add job types, mappings and conditions. Desktop Modeler and Hub help with a linter that shows problems right as you draw, for example a missing job type or an element that the selected engine version does not support.</p>
<p>Execution details are written in the <code>zeebe:</code> namespace, inside <code>extensionElements</code>. The BPMN notation itself stays standard, so the model can be opened in another tool; only the execution configuration will be lost.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Names for people, ids for machines</b></div><p>Write element names in business language ("Reserve stock") and keep the ids stable and technical (<code>ReserveStock</code>). Ids appear in Operate, in tests and in instance migrations, so changing them has a cost, while changing a name does not.</p></aside>
"""),
("What Zeebe executes", r"""
<p>Zeebe executes almost everything used in practical models. The table below groups the element families.</p>
<table>
<thead><tr><th>Family</th><th>Executed in 8.10</th><th>Not supported</th></tr></thead>
<tbody>
<tr><td>Tasks</td><td>service, user, send, receive, script, business rule, manual, undefined</td><td>—</td></tr>
<tr><td>Gateways</td><td>exclusive, parallel, inclusive, event-based</td><td>complex</td></tr>
<tr><td>Sub-processes</td><td>embedded, event, call activity, ad-hoc</td><td>transaction</td></tr>
<tr><td>Markers</td><td>parallel and sequential multi-instance, compensation</td><td>standard loop</td></tr>
<tr><td>Data</td><td>only as documentation on the diagram</td><td>data objects and data stores have no effect at runtime</td></tr>
</tbody>
</table>
<p>Among events, the supported triggers are: none, message, timer, signal, conditional (since 8.9 also intermediate and boundary), error, escalation, compensation, link and terminate. Cancel events, which go together with the transaction sub-process, and multiple events are not supported.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>What is missing compared with C7</b></div><p>C7 supported the transaction sub-process, the cancel event and CMMN. C8 has none of these. On the other hand C8 has the ad-hoc sub-process, which has become the basis of AI agents.</p></aside>
"""),
("Replacements for the missing elements", r"""
<p>The gaps rarely get in the way, because each has a simple replacement.</p>
<table>
<thead><tr><th>Element</th><th>What to use instead</th></tr></thead>
<tbody>
<tr><td>Transaction sub-process and cancel event</td><td>Compensation and explicit error handling: an error event triggers a path that runs compensation for the steps already done.</td></tr>
<tr><td>Standard loop</td><td>Sequential multi-instance when you know the list of items, or an explicit loop with a gateway when the number of repeats depends on a result.</td></tr>
<tr><td>Complex gateway</td><td>An inclusive gateway, or splitting the logic into several simpler gateways.</td></tr>
<tr><td>Multiple event</td><td>An event-based gateway with several single events.</td></tr>
<tr><td>Receive task as the process start</td><td>A message start event.</td></tr>
</tbody>
</table>
<p>These replacements usually improve readability. An explicit loop with a gateway "More items?" tells the reader more than a small loop marker in the corner of a task, and compensation shows exactly what will be undone.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A model with an unsupported element cannot be deployed</b></div><p>The engine rejects the whole deployment, with a message that points to the element. It is better to find out from the linter while modelling than from the deployment pipeline.</p></aside>
"""),
("The service task from the inside", r"""
<p>The service task is the most common element of an executable model. Its configuration in Zeebe has several parts:</p>
<pre><code class="language-xml">&lt;bpmn:serviceTask id="ChargeCard" name="Charge card"&gt;
  &lt;bpmn:extensionElements&gt;
    &lt;zeebe:taskDefinition type="charge-card" retries="5" /&gt;
    &lt;zeebe:taskHeaders&gt;
      &lt;zeebe:header key="provider" value="acme-pay" /&gt;
    &lt;/zeebe:taskHeaders&gt;
    &lt;zeebe:ioMapping&gt;
      &lt;zeebe:input source="=order.total" target="amount" /&gt;
      &lt;zeebe:output source="=paymentId" target="order.paymentId" /&gt;
    &lt;/zeebe:ioMapping&gt;
  &lt;/bpmn:extensionElements&gt;
&lt;/bpmn:serviceTask&gt;
</code></pre>
<ul>
<li><strong>type</strong> names the kind of work; it can be a constant or a FEEL expression.</li>
<li><strong>retries</strong> says how many times the job may fail before an incident is raised; the default is 3.</li>
<li><strong>headers</strong> are constant parameters passed to the worker, handy for configuring one worker for several tasks.</li>
<li><strong>mappings</strong> decide what the worker sees and what comes back into the process (module 6).</li>
</ul>
<p>The same applies to send, script and business rule tasks when they are handled by a job. A script task can also evaluate a FEEL expression without any worker, and a business rule task can call a DMN decision (module 14).</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Job types like API names</b></div><p>Treat a job type like an endpoint name: short, stable and in one style, for example <code>charge-card</code>, <code>send-email</code>. Changing a type in a running system requires the old worker to keep running as long as instances on the old model version are alive.</p></aside>
"""),
("Process versions", r"""
<p>Each deployment of a changed model creates a new <strong>version</strong> of the process definition. New instances start on the latest version by default, and running instances stay on the version they started on until they finish. This makes it safe to deploy changes: nothing happens to instances in progress.</p>
<p>Deploying an identical file does not create a new version. Zeebe compares the content and, if it has not changed, returns the existing definition.</p>
<p>Since version 8.6 you can give a version a <strong>tag</strong> (version tag), for example <code>2026-12</code> or <code>v3</code>. The tag lets a call activity call a specific version of a child process, or a business rule task call a specific decision, instead of always taking the latest. The way the version is chosen is called the <em>binding type</em>: <code>latest</code>, <code>deployment</code> (the version deployed together with the caller) or <code>versionTag</code>.</p>
<p>Instances can also be moved to a new version through <strong>instance migration</strong> in Operate or through the API. This is useful when a model fix should also cover instances in progress. Details in module 18.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Old worker, new version</b></div><p>A team changed a job type from <code>send-mail</code> to <code>send-email</code> and removed the old worker at the same time. Instances from before the change that were waiting on a timer reached the old task a week later and got stuck. The rule: deploy job type changes so that both worker versions live as long as old instances live, or migrate the instances.</p></aside>
"""),
],
quiz=[
("Which element does Zeebe 8.10 not execute?", ["The inclusive gateway", "The ad-hoc sub-process", "The transaction sub-process", "The compensation event"], 2, "The transaction sub-process and the cancel event are not supported; compensation with error handling replaces them."),
("What should replace a standard loop on a task?", ["A complex gateway", "Sequential multi-instance or an explicit loop with a gateway", "A multiple event", "It cannot be replaced"], 1, "When you know the list of items, multi-instance is enough; when the number of repeats depends on a result, use an explicit loop with a gateway."),
("By default, how many times can a job fail before an incident is raised?", ["Not once", "1", "3", "10"], 2, "The default retries value is 3; you can change it on the task."),
("What happens to running instances after a new process version is deployed?", ["They move to the new version automatically", "They finish on the version they started on, unless they are migrated", "They are cancelled", "They stop until an administrator decides"], 1, "Instances stay on their version; instance migration is a separate, deliberate operation."),
("What is a version tag for?", ["To mark an instance as a test", "To point to a specific process or decision version when calling it", "To encrypt the model", "To version workers"], 1, "The versionTag binding type lets a call activity or a business rule task pick the tagged version."),
("What happens when you deploy a model with an unsupported element?", ["The element is skipped", "The whole deployment is rejected", "The process runs up to that element", "The element is turned into an undefined task"], 1, "The engine rejects the deployment, which is why it pays to rely on the linter in the modeler."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm04_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
