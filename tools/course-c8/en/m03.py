M = dict(
n=3, t="Local environment and the first process", short="Local environment", track="Foundations",
intro="How to run Camunda 8 on your own computer, how Camunda 8 Run differs from Docker Compose, how to install Desktop Modeler, and how to deploy and start your first process.",
lessons=[
("Camunda 8 Run", r"""
<p><strong>Camunda 8 Run</strong> is the simplest way to get a local cluster. It is a downloadable package that starts the Orchestration Cluster and the connectors runtime with a single command, without Kubernetes and without Docker. Since version 8.10 it includes its own Java runtime, so you do not even need the right Java version installed.</p>
<p>After you unpack it and run the start script, the cluster listens on two ports:</p>
<table>
<thead><tr><th>Port</th><th>What for</th></tr></thead>
<tbody>
<tr><td><code>8080</code></td><td>The REST API and the web applications: Operate, Tasklist and Admin</td></tr>
<tr><td><code>26500</code></td><td>gRPC, used by clients that rely on it</td></tr>
</tbody>
</table>
<p>Camunda 8 Run is meant for development and learning. It has no replication and no production-grade security, and it does not include every component, Optimize for example. For this course it is entirely sufficient.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Stop the cluster with the script, not by closing the window</b></div><p>The package has a stop script that shuts all processes down cleanly. Killing the terminal window can leave a background process that later blocks port 8080 on the next start.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>The counterpart of Camunda Run</b></div><p>In C7 a similar role was played by the Camunda 7 Run distribution. The difference is that there the application usually embedded the engine, and Run was just one option. In C8 the engine always runs separately, so every project needs a local cluster.</p></aside>
"""),
("Docker Compose for a fuller set", r"""
<p>When you need components that Camunda 8 Run does not include, such as Optimize, Elasticsearch as secondary storage or Keycloak to practise OIDC login, reach for the official <strong>Docker Compose</strong> files that Camunda publishes for each version. They contain ready-made sets of services and their configuration.</p>
<table>
<thead><tr><th>Need</th><th>Better choice</th></tr></thead>
<tbody>
<tr><td>Developing workers and models</td><td>Camunda 8 Run</td></tr>
<tr><td>Automated tests</td><td>Camunda Process Test with Testcontainers (module 20)</td></tr>
<tr><td>Practising Optimize, Identity and OIDC</td><td>Docker Compose</td></tr>
<tr><td>Reproducing the production topology</td><td>Kubernetes with the Helm chart, even locally</td></tr>
</tbody>
</table>
<p>Remember that since 8.10 there are no separate <code>camunda/zeebe</code>, <code>camunda/operate</code> or <code>camunda/tasklist</code> images any more. The core is one image, <code>camunda/camunda</code>. If you find a Compose file online with separate images, it is for an older version.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Memory</b></div><p>A set with Elasticsearch, Optimize and Keycloak needs several gigabytes of memory. If containers restart for no obvious reason, check Docker's memory limit first.</p></aside>
"""),
("Desktop Modeler and Camunda Hub", r"""
<p>Models are created in one of two tools. <strong>Desktop Modeler</strong> is a free, open-source application for Windows, macOS and Linux. It edits BPMN, DMN and form files that live in the repository together with the code, checks them with linter rules and can deploy a model straight to the cluster. <strong>Camunda Hub</strong> is a browser environment: modelling, comments, versions, a test mode and deployment, especially convenient for teams in which non-technical people also model.</p>
<p>When you create a new diagram in Desktop Modeler, you choose the target platform, Camunda 8, and the version. This matters: the modeler then only shows the properties that the given engine version supports, and the linter flags elements that the engine will not execute.</p>
<p>To deploy from Desktop Modeler to the local cluster, you only need to enter the REST API address, for example <code>http://localhost:8080</code>, and choose no authentication or basic authentication, depending on how Camunda 8 Run is configured.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The model belongs in the repository, not only in the tool</b></div><p>Whatever the tool, keep the BPMN files in the same repository as the workers that serve them. A change of job type in the model and in the code should be reviewed in one pull request.</p></aside>
"""),
("The first process: the model", r"""
<p>Let us build the simplest executable process: taking in an order. It consists of a start event, one service task and an end event.</p>
<ol>
<li>Create a new BPMN diagram for Camunda 8 and give the process the id <code>order</code> and the name "Order intake".</li>
<li>Add a service task "Reserve stock" and in its properties set the <strong>job type</strong> to <code>reserve-stock</code>.</li>
<li>Connect the start event, the task and the end event with sequence flows.</li>
<li>Save the file as <code>order.bpmn</code>.</li>
</ol>
<p>In XML the most important part looks like this:</p>
<pre><code class="language-xml">&lt;bpmn:process id="order" name="Order intake" isExecutable="true"&gt;
  &lt;bpmn:serviceTask id="ReserveStock" name="Reserve stock"&gt;
    &lt;bpmn:extensionElements&gt;
      &lt;zeebe:taskDefinition type="reserve-stock" retries="3" /&gt;
    &lt;/bpmn:extensionElements&gt;
  &lt;/bpmn:serviceTask&gt;
&lt;/bpmn:process&gt;
</code></pre>
<p>The job type is a contract between the model and the code. The engine knows nothing about Java classes; it only knows that when the token reaches this task, it has to create a job of type <code>reserve-stock</code> and wait until someone completes it.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>Instead of delegateExpression</b></div><p>In C7 the same task would have the attribute <code>camunda:delegateExpression="${reserveStock}"</code> pointing at a Spring bean. In C8 the model only names the kind of work, and who does it is decided in the worker code.</p></aside>
"""),
("The first process: deploying and starting", r"""
<p>The model has to be deployed and then an instance started. The easiest way is with the buttons in Desktop Modeler: <em>Deploy</em> sends the file to the cluster and <em>Start instance</em> creates an instance with optional variables in JSON, for example <code>{"orderId": "A-1001"}</code>.</p>
<p>The same through the REST API:</p>
<pre><code class="language-http">POST http://localhost:8080/v2/deployments
Content-Type: multipart/form-data
resources=@order.bpmn

POST http://localhost:8080/v2/process-instances
Content-Type: application/json

{ "processDefinitionId": "order", "variables": { "orderId": "A-1001" } }
</code></pre>
<p>Now open Operate at the cluster address. The instance is visible and waits at the "Reserve stock" task. Nothing happens, because nobody handles jobs of type <code>reserve-stock</code>. This is the most important observation of this module: <strong>the engine does not run code</strong>. The job waits until a worker shows up, and it can wait for as long as it takes.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>processDefinitionId is the id from BPMN</b></div><p>In the Camunda 8 API, <code>processDefinitionId</code> means the process id from the BPMN file, here <code>order</code>, and <code>processDefinitionKey</code> is the numeric key of a specific deployed version. In Camunda 7 it was the other way round, which is a frequent source of mistakes.</p></aside>
<p>In module 9 you will write a Spring Boot worker that handles this job. For now it is worth playing with Operate: start a few instances with different variables, see how they look in the list and in the detail view, and cancel one of them.</p>
"""),
],
quiz=[
("On which port does a local Camunda 8 Run cluster expose the REST API and the web applications?", ["26500", "8080", "9600", "5432"], 1, "The REST API and web applications are on 8080, gRPC on 26500."),
("What is new in Camunda 8 Run in version 8.10?", ["Built-in Optimize", "Its own Java runtime", "Replication across three nodes", "Built-in Keycloak"], 1, "Since 8.10 the package includes its own Java, so you do not have to install it separately."),
("When is Docker Compose a better choice than Camunda 8 Run?", ["For writing workers", "For practising Optimize and OIDC login", "For unit tests", "Never, Compose is not supported"], 1, "Compose gives a fuller set of components, such as Optimize, Elasticsearch and Keycloak."),
("What is the job type on a service task?", ["The name of the Java class to call", "The name of a kind of work that links the model with a worker", "The instance identifier", "The name of the REST connector"], 1, "The engine creates a job of the given type, and a worker subscribed to that type completes it."),
("An instance waits at a service task and nothing happens. The most likely cause?", ["The engine is overloaded", "No worker for that job type is running", "The licence is missing", "The process was not saved"], 1, "The engine does not run code itself; the job waits until a worker shows up."),
("What does processDefinitionId mean in the Camunda 8 API?", ["The numeric key of a deployed version", "The process id from the BPMN file", "The instance identifier", "The file name"], 1, "In C8 processDefinitionId is the id from BPMN and processDefinitionKey is the key of a deployed version, the opposite of C7."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm03_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
