M = dict(
n=15, t="Connectors: usage and secrets", short="Connectors", track="People, decisions and integrations",
intro="Ready-made integrations configured in the model: outbound and inbound connectors, how the connectors runtime works, mapping results and errors, secrets, and when to choose a connector and when your own worker.",
lessons=[
("What a connector is", r"""
<p>A <strong>connector</strong> is a reusable integration that you configure in the model instead of programming it. The person modelling chooses, say, "Send REST Request" on a task, fills in the address, the method and the body, and the process calls the service without a single line of code in your application.</p>
<table>
<thead><tr><th>Kind</th><th>Where in the model</th><th>Example</th></tr></thead>
<tbody>
<tr><td><strong>Outbound</strong></td><td>a task</td><td>a REST call, a Slack message, a write to a queue, an e-mail</td></tr>
<tr><td><strong>Inbound</strong></td><td>a start or catch event</td><td>a webhook, a message from Kafka or a queue, a polled source</td></tr>
</tbody>
</table>
<p>Camunda provides dozens of connectors: protocols (REST, GraphQL, SOAP), queues and streams (Kafka, RabbitMQ, SQS), clouds, collaboration tools, e-mail, AI and more. In 8.10 the modeler lets you search connectors by operation, for example "send a message", not only by product name.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A connector is an element template</b></div><p>Technically, an outbound connector is an element template (module 16) plus code that runs as a worker. That is why in XML a connector looks like an ordinary service task with a job type, headers and mappings.</p></aside>
"""),
("How an outbound connector works", r"""
<ol>
<li><strong>The model points to a template.</strong> The task has the template ID and the values entered by the modeller, stored as headers and input mappings.</li>
<li><strong>The engine creates a job.</strong> For Zeebe it is an ordinary job of the connector's type.</li>
<li><strong>The connectors runtime picks it up.</strong> The connector runtime is a separate Spring Boot application with many connectors; it activates the job, resolves secrets and calls the target system.</li>
<li><strong>The result comes back through mappings.</strong> The result expression picks parts of the response, and the error expression can turn a response into a BPMN error.</li>
</ol>
<pre><code class="language-text">Result expression:  = { customerId: response.body.id, tier: response.body.tier }
Error expression:   = if error.code = "404" then bpmnError("NOT_FOUND", "No such customer") else null
</code></pre>
<p>The error expression is a way to tell a business outcome from a technical failure without code: 404 "no such customer" follows a path in the model, while 503 "service unavailable" is an ordinary failure with retries.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The whole response in a variable</b></div><p>A result variable without a result expression stores the whole response, with headers and the full body, in the process. With large responses that is a quick way to heavy instances. Pick from the response only what the process needs.</p></aside>
"""),
("Inbound connectors", r"""
<p>An inbound connector waits for an event from outside and starts a process or correlates a message to a waiting instance. A webhook exposes an HTTP endpoint in the connectors runtime; Kafka or queue connectors subscribe to a topic; polling connectors check a source at intervals.</p>
<table>
<thead><tr><th>Position in the model</th><th>Effect</th></tr></thead>
<tbody>
<tr><td>start event</td><td>each event starts a new instance</td></tr>
<tr><td>intermediate catch or boundary event</td><td>the event is correlated to the waiting instance by the correlation key</td></tr>
</tbody>
</table>
<p>An inbound connector has an activation condition (a FEEL expression that rejects uninteresting events), a variable mapping and, for webhooks, signature verification or authentication. Inbound connectors require secondary storage in the cluster.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>A webhook without verification</b></div><p>A public webhook without signature checking let anyone who guessed the address start a refund process. Every webhook reachable from the internet should verify an HMAC signature or a token, and the activation condition should reject events with unexpected content.</p></aside>
"""),
("Secrets and credentials", r"""
<p>Passwords, API keys and tokens never belong in the model, because models are versioned, exported and shown on screens. Connectors refer to a secret by name:</p>
<pre><code class="language-text">Authorization: Bearer {{secrets.CRM_TOKEN}}     // older notation, still works
camunda.secrets.CRM_TOKEN                        // notation recommended in 8.10
</code></pre>
<p>The connectors runtime resolves the value when the job runs. Where it gets it from:</p>
<ul>
<li>in SaaS: secrets managed per cluster in the console,</li>
<li>in Self-Managed: environment variables of the connectors runtime, and since 8.10 also AWS Secrets Manager and Google Cloud Secret Manager.</li>
</ul>
<p>Version 8.10 also adds <strong>credentials as cluster variables</strong>: one configuration, for example of an OAuth client, can be used by many tasks instead of repeating it in each one.</p>
<p><strong>The principle to remember:</strong> the model contains the name of a secret, never its value.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Secret names per environment</b></div><p>The same secret name, <code>CRM_TOKEN</code>, can have a different value in the test and production environments. The model moves between environments unchanged; only the secrets differ.</p></aside>
"""),
("Connector or your own worker", r"""
<table>
<thead><tr><th>Situation</th><th>Better choice</th></tr></thead>
<tbody>
<tr><td>A simple call to a standard API with a token</td><td>the REST connector</td></tr>
<tr><td>Sending a message to a queue or a chat tool</td><td>a connector</td></tr>
<tr><td>Domain logic, transformations, loops</td><td>your own worker</td></tr>
<tr><td>Writing to your service's database within its transaction</td><td>your own worker</td></tr>
<tr><td>The same call in many processes of many teams</td><td>your own connector (module 16)</td></tr>
<tr><td>An unusual protocol</td><td>your own worker or your own connector</td></tr>
</tbody>
</table>
<p>A warning sign is a long FEEL expression in a connector: if the result expression has twenty lines, domain logic has made its way into the model. Such logic is better moved to code that can be unit tested.</p>
<p>The connectors runtime is an ordinary application with workers. It scales and fails in the same way: you can run several instances, and its jobs and incidents are visible in Operate. In 8.10 the connector management view shows their state in one place.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>Connect</b></div><p>C7 had Camunda Connect with simple HTTP and SOAP connectors called in the engine's thread. C8 connectors are a separate, extensive ecosystem that runs outside the engine, with inbound events, secrets and templates.</p></aside>
"""),
],
quiz=[
("What, technically, is an outbound connector for Zeebe?", ["A plugin in the engine", "An ordinary job handled by the connectors runtime", "A user task", "A FEEL script"], 1, "The engine creates a job and the connector runtime executes it."),
("How do you turn an HTTP 404 response into a BPMN error without code?", ["With an error expression in the connector", "With an input mapping", "By changing the number of retries", "You cannot"], 0, "The error expression can return bpmnError based on the response."),
("Where does an inbound connector in an intermediate position deliver the event?", ["It starts a new instance", "It correlates it to the waiting instance by the correlation key", "It stores it in Optimize", "It sends it to all instances"], 1, "In the start position it starts an instance; in an intermediate position it correlates."),
("How do you refer to a secret in a connector in 8.10?", ["Write the value into the model", "camunda.secrets.NAME", "As a process variable", "In a task header as plain text"], 1, "The model contains the secret's name; the connectors runtime resolves the value."),
("Where can Self-Managed fetch connector secrets from since 8.10?", ["Only from an XML file", "From AWS Secrets Manager and Google Cloud Secret Manager, besides environment variables", "From Operate", "From Optimize"], 1, "Version 8.10 added these two stores."),
("When is it better to write your own worker than to use a connector?", ["For a simple REST call", "For domain logic and writes to the service's database", "For posting to Slack", "Never"], 1, "Domain logic deserves code with unit tests."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm15_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
