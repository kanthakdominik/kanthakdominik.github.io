M = dict(
n=9, t="CamundaClient and the Spring Boot starter", short="CamundaClient and starter", track="Programming",
intro="How to connect a Java application to the cluster: the CamundaClient library, the Spring Boot starter, configuration, the first worker, starting instances and deploying models from code.",
lessons=[
("Java libraries in 8.10", r"""
<p>For Java, Camunda 8.10 provides two related libraries:</p>
<ul>
<li><strong>CamundaClient</strong> is the cluster client: commands (create an instance, publish a message, complete a job) and queries (search instances, tasks, incidents).</li>
<li><strong>camunda-spring-boot-starter</strong> builds the Spring integration on top of it: configuration from <code>application.yaml</code>, the <code>@JobWorker</code> annotation, automatic model deployment and a ready-made client bean.</li>
</ul>
<p>The starter is published as <code>io.camunda:camunda-spring-boot-starter</code> and targets Spring Boot 4.1. For applications that stay on Spring Boot 3.5 there is a separate artifact, <code>camunda-spring-boot-3-starter</code>. Both require Java 17 or newer, and the library version should match the cluster version.</p>
<pre><code class="language-xml">&lt;dependency&gt;
  &lt;groupId&gt;io.camunda&lt;/groupId&gt;
  &lt;artifactId&gt;camunda-spring-boot-starter&lt;/artifactId&gt;
  &lt;version&gt;8.10.0&lt;/version&gt;
&lt;/dependency&gt;
</code></pre>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>ZeebeClient and Spring Zeebe are gone in 8.10</b></div><p>The old <code>ZeebeClient</code> library and the Spring Zeebe SDK were deprecated since 8.8 and removed in 8.10. Code from articles and older projects that uses them has to be rewritten to <code>CamundaClient</code> and the new starter. The changes are mostly in package and class names; the programming model has stayed similar.</p></aside>
"""),
("Connection configuration", r"""
<p>The starter reads its configuration from the <code>camunda.client</code> section. For a local cluster a few lines are enough:</p>
<pre><code class="language-yaml">camunda:
  client:
    mode: self-managed
    rest-address: http://localhost:8080
    grpc-address: http://localhost:26500
</code></pre>
<p>The <code>saas</code> mode switches the default addresses and the authentication to what clusters run by Camunda need; in Self-Managed with OIDC you add the client id, the secret and the identity provider address. The addresses must include the scheme, <code>http://</code> or <code>https://</code>.</p>
<p>Since 8.8 the client uses the <strong>REST API</strong> by default. gRPC is still available and makes sense for very high worker throughput, but for most applications REST is simpler on the network, behind proxies and when debugging.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Check the connection at startup</b></div><p>The <code>newTopologyRequest()</code> command returns the list of brokers and partitions. Calling it in an integration test or in the application's health check quickly shows whether the address and credentials are correct.</p></aside>
"""),
("The first worker", r"""
<p>A worker in the starter is a method annotated with <code>@JobWorker</code>. Let us go back to the process from module 3, which was waiting at the <code>reserve-stock</code> task:</p>
<pre><code class="language-java">@Component
public class StockWorker {

    private final StockService stock;

    public StockWorker(StockService stock) {
        this.stock = stock;
    }

    @JobWorker(type = "reserve-stock")
    public Map&lt;String, Object&gt; reserve(@Variable String orderId) {
        String reservationId = stock.reserve(orderId); // idempotent by orderId
        return Map.of("reservationId", reservationId);
    }
}
</code></pre>
<ul>
<li><code>type</code> binds the method to the job type from the model; without it the default type is the method name.</li>
<li><code>@Variable</code> injects a process variable by name; <code>@VariablesAsType</code> maps all the variables you need onto one object.</li>
<li>The returned map (or object) becomes process variables.</li>
<li><code>autoComplete</code> is on by default: when the method finishes without an exception, the starter completes the job.</li>
</ul>
<p>Once the application starts, the instance that was waiting in Operate moves on and reaches the end. It is a good moment to look at the new <code>reservationId</code> variable in Operate.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>JavaDelegate and external task in one</b></div><p>The worker code resembles a <code>JavaDelegate</code>, but it behaves like an external task from C7: it runs outside the engine, fetches work over the network and completes it. If you have written external tasks, you will feel at home here.</p></aside>
"""),
("Starting instances and sending messages from code", r"""
<p>The <code>CamundaClient</code> bean is available for injection. Typical operations from a business application:</p>
<pre><code class="language-java">@Service
public class OrderService {

    private final CamundaClient camunda;

    public OrderService(CamundaClient camunda) {
        this.camunda = camunda;
    }

    public long placeOrder(Order order) {
        var result = camunda.newCreateInstanceCommand()
            .bpmnProcessId("order")
            .latestVersion()
            .variables(Map.of("orderId", order.id(), "total", order.total()))
            .execute();
        return result.getProcessInstanceKey();
    }

    public void paymentReceived(String orderId, String paymentId) {
        camunda.newPublishMessageCommand()
            .messageName("payment-received")
            .correlationKey(orderId)
            .variables(Map.of("paymentId", paymentId))
            .execute();
    }
}
</code></pre>
<p><code>execute()</code> waits for the cluster's response. For operations done at large scale the library also allows asynchronous calls that return a future, but in an ordinary application a synchronous call is easier to read.</p>
<p>Creating an instance returns as soon as the command is accepted; the process continues asynchronously. If the caller has to wait for the result of a whole short process, there is a variant that awaits the result, but use it only for processes that take seconds.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Store the instance key on your side</b></div><p>Storing the instance key with the order in your database makes diagnosis easier later: from the business case you go straight to the instance in Operate. Since 8.10 the Business ID can play the same role.</p></aside>
"""),
("Deploying models from code", r"""
<p>The starter can deploy models when the application starts:</p>
<pre><code class="language-java">@SpringBootApplication
@Deployment(resources = "classpath:order.bpmn")
public class OrderApplication { }
</code></pre>
<p>This is very convenient during development and in tests: the model and the workers are always at the same version. In production it has drawbacks, though. Deploying the model is tied to restarting the application, and with several replicas each of them tries to deploy the same file. Zeebe will not create a new version for identical content, but it is worth keeping the model deployment process under control.</p>
<table>
<thead><tr><th>Approach</th><th>When</th></tr></thead>
<tbody>
<tr><td><code>@Deployment</code> at startup</td><td>development, tests, small systems with one application</td></tr>
<tr><td>A CI/CD pipeline step through the REST API</td><td>production, when the model has its own release cycle</td></tr>
<tr><td>Deploying from Hub</td><td>when non-technical people model and deployments go through an approval process</td></tr>
</tbody>
</table>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Worker first, then the model</b></div><p>The deployment order matters when a new model version adds a new job type. If the model reaches the cluster before the worker, new instances arrive at a task nobody handles and wait. If the worker comes first, it simply waits for work. Deploy workers before models.</p></aside>
"""),
],
quiz=[
("Which library replaced ZeebeClient?", ["Camunda Process Test", "CamundaClient", "Camunda REST Template", "Spring Zeebe 2"], 1, "ZeebeClient was deprecated since 8.8 and removed in 8.10; CamundaClient replaces it."),
("Which Spring Boot version does camunda-spring-boot-starter target in 8.10?", ["2.7", "3.5", "4.1", "5.0"], 2, "The default starter is for Spring Boot 4.1; for 3.5 there is camunda-spring-boot-3-starter."),
("Which protocol does the client use by default since version 8.8?", ["gRPC", "REST", "AMQP", "WebSocket"], 1, "REST is the default, gRPC is still available."),
("What does the starter do when a @JobWorker method finishes without an exception (default settings)?", ["Nothing, you have to complete the job manually", "It completes the job and stores the returned values as variables", "It creates an incident", "It retries the job"], 1, "autoComplete is on by default."),
("What is the default job type when type is not given in @JobWorker?", ["The class name", "The method name", "The process id", "There is none; the annotation requires type"], 1, "The starter uses the method name as the job type."),
("Why should you deploy the worker before a new model version with a new job type?", ["Because a model without a worker cannot be deployed", "Because otherwise new instances get stuck at a task nobody handles", "Because the worker deploys the model", "The order does not matter"], 1, "A worker can wait for work, but a job will not run without a worker."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm09_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
