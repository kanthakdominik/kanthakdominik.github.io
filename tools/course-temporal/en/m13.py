import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm13_code.py'))
code = C['code']

M = dict(
n=13, t="Spring Boot", short="Spring Boot", track="Change and testing",
intro="In module 3 we ran the simplest possible application with the Spring Boot starter. Now we build something closer to a real service: two workers on two task queues configured in YAML, activities that use injected beans, a REST controller that starts workflows, sends signals and runs queries, tests inside the Spring context with the test server, and metrics in Prometheus. Everything ran on Spring Boot 4.0.10 with starter 1.42.0, and along the way we hit two registration traps that stop a workflow without any error.",
lessons=[
("What the starter gives you", r"""
<p>The <code>temporal-spring-boot-starter</code> does for you what you write by hand in plain Java: it creates the connection to the server, the client, the worker factory and the workers, registers implementations in them and starts them once the Spring context is ready. The project in this module needs the dependencies below. Actuator and Prometheus are only needed for metrics, and <code>temporal-testing</code> only for tests:</p>
""" + code('xml', C['POM']) + r"""
<p>After the application starts, the Spring context holds ready-made beans that you can inject anywhere:</p>
<table>
<thead><tr><th>Bean</th><th>What it is for</th></tr></thead>
<tbody>
<tr><td><code>WorkflowServiceStubs</code></td><td>The gRPC connection to the server, shared by all clients</td></tr>
<tr><td><code>WorkflowClient</code></td><td>Starting workflows, signals, queries, updates, cancellation</td></tr>
<tr><td><code>ScheduleClient</code></td><td>The schedules from module 8</td></tr>
<tr><td><code>ActivityClient</code>, <code>NexusClient</code></td><td>Standalone activities and Nexus operations from modules 14 and 15</td></tr>
<tr><td><code>WorkerFactory</code> and a collection of <code>Worker</code></td><td>Workers created from the configuration; you rarely need to touch them</td></tr>
<tr><td><code>TestWorkflowEnvironment</code></td><td>Only when the test server is enabled, as shown in lesson 6</td></tr>
</tbody>
</table>
<p>The connection is configured under <code>spring.temporal.connection</code>. Locally <code>target</code> is enough; for Temporal Cloud or a server with TLS you add an API key or mTLS certificates. The property <code>start-workers: false</code> is useful in an application that only starts workflows while the workers run in another service:</p>
""" + code('yaml', C['CONN_YAML']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>Engine inside the application or next to it</b></div><p>The Camunda 7 starter embedded the whole engine in the Spring Boot application: engine, database access and process code lived in one process. The Temporal starter embeds nothing. The server runs separately, and the Spring Boot application is only a client and a worker, much like an application with the Camunda 8 starter that connects to an external Zeebe cluster and handles jobs.</p></aside>
"""),
("Workers in YAML", r"""
<p>In module 3 the starter invented the workers itself: it found annotated classes and created a worker with default settings for each task queue name. In a real service you want control over this, because different queues need different limits. Orders can handle many tasks at once, while payments should go slower so as not to exceed the limit of an external gateway. The list <code>spring.temporal.workers</code> describes each worker separately:</p>
""" + code('yaml', C['YAML']) + r"""
<p>The worker <code>orders-worker</code> serves the <code>orders</code> queue and gets 50 slots for workflow tasks and 20 for activities. The worker <code>payments-worker</code> serves the <code>payments</code> queue, runs at most 5 activities at once, and the whole queue is limited to 10 activities per second. The starter confirms the configuration in the startup log:</p>
""" + code('text', C['START_LOG']) + r"""
<p>The easiest way to check that the YAML limits really reached the workers is the metrics covered in lesson 7. The number of free slots at rest matches exactly what we set, and where we set nothing the default of 200 remains:</p>
""" + code('text', C['SLOTS']) + r"""
<table>
<thead><tr><th>Worker property</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td><code>name</code>, <code>task-queue</code></td><td>The name annotations refer to, and the queue it serves</td></tr>
<tr><td><code>workflow-classes</code>, <code>activity-beans</code></td><td>An explicit list of workflow classes and activity bean names, without annotations</td></tr>
<tr><td><code>capacity.max-concurrent-*</code></td><td>How many workflow tasks, activities, local activities and Nexus tasks run at once</td></tr>
<tr><td><code>capacity.*-pollers-configuration</code></td><td>The number of pollers, including the autoscaling from module 19</td></tr>
<tr><td><code>rate-limits</code></td><td>Activities per second for one worker or for the whole task queue</td></tr>
<tr><td><code>deployment-properties</code></td><td>Worker Versioning from module 11: deployment name, version, default behaviour</td></tr>
<tr><td><code>virtual-threads</code></td><td>Running tasks on Java 21 virtual threads</td></tr>
</tbody>
</table>
"""),
("Registration: annotations, bean names and a trap", r"""
<p>Workflows and activities can be assigned to workers in two ways, and one application may mix them. The first is annotations carrying a worker name from YAML, found by auto-discovery. The second is an explicit list in YAML, where an activity is named by its bean name. The workflow implementation in our service uses an annotation and sends the payment to the second queue:</p>
""" + code('java', C['WF']) + code('java', C['ACTS']) + r"""
<p>Shipping carries <code>@ActivityImpl(workers = "orders-worker")</code> and is found automatically. Payments carry no Temporal annotation at all: it is an ordinary bean named <code>paymentActivities</code>, which the payments worker receives because it is listed in its <code>activity-beans</code>. Instead of <code>workers</code>, the annotations also accept <code>taskQueues</code>, as in module 3, but then the starter creates a worker with default settings rather than the one from YAML.</p>
<p>The first version of the configuration lacked the line <code>register-activity-beans: true</code>. The application started without warnings, the payment ran, and the order got stuck:</p>
""" + code('yaml', C['TRAP_YAML']) + code('text', C['TRAP_OUT']) + r"""
<p>The startup log was missing the line "Registering auto-discovered activity bean 'shippingActivitiesImpl'". The property <code>workflow-packages</code> only says where to look for workflow classes. Activity beans with <code>@ActivityImpl</code> are registered only once <code>register-activity-beans</code> is on. The older property <code>packages</code> from module 3 did both at once, which is why it is deprecated, with the reason that its meaning for activity beans is unclear. After adding the line and restarting, the scheduled <code>Ship</code> activity went straight to the new worker and order 3001 completed with the result <code>"acme/pay-3001/200, parcel-3001"</code>.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>A missing worker is not an error</b></div><p>From the server's point of view an activity with no worker is a task waiting in a queue that nobody has come for yet. There is no exception and no incident, and by default no limit on how long it waits either. After every configuration change read the <code>Registering</code> lines in the startup log, and keep an alert on growing queue wait time, covered in module 19.</p></aside>
"""),
("Activities are beans, workflows are not", r"""
<p>An activity implementation is an ordinary Spring bean. Its constructor receives <code>PaymentGateway</code>, which in turn gets the merchant name from <code>application.yaml</code> via <code>@Value</code>. In a real service this is where repositories, HTTP clients, transactions and everything the rest of the application uses come in. The activity method runs on a Temporal worker thread, as its printout shows, yet it still has the whole Spring context available:</p>
""" + code('text', C['CHARGE_LOG']) + r"""
<p>A workflow implementation is not a bean and cannot be one. The starter registers the class, not an object, because the SDK creates a new workflow object for every execution and every replay of the history. If the workflow had a repository injected, it could read from it, which would break the determinism from module 5: during replay the database might return something different than the first time.</p>
<ol>
<li>Put everything that touches the outside world in an activity, which is a bean and can use injection.</li>
<li>Pass configuration that the workflow logic depends on, such as the amount above which approval is needed, as a workflow argument, or fetch it with an activity. Then it lands in the history and is the same during replay.</li>
<li>Workflow options that cannot be set in code, such as the exception types that fail the workflow from module 10, are set with a <code>WorkflowImplementationOptionsCustomizer</code> bean.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Injection stops at the activity boundary</b></div><p>If <code>@Autowired</code>, <code>@Value</code> or static access to the Spring context shows up in a workflow class, it is almost certainly a design mistake. The workflow decides, the activities act. The same rule makes testing easier, because the workflow is then tested with nothing but activity mocks.</p></aside>
"""),
("The client in a REST controller", r"""
<p><code>WorkflowClient</code> is thread-safe and meant to be shared, so the controller simply injects it. Three endpoints match the three kinds of communication with a workflow from module 7: starting it, signalling it and querying it:</p>
""" + code('java', C['CTRL']) + r"""
<p>The controller builds the workflow id from the order id, so for a signal or a query it only needs the order number from the URL. A stub created from an id alone does not need a task queue, because the server knows where the execution lives. A large order waits for approval and moves on after the signal:</p>
""" + code('text', C['CURL']) + r"""
<ol>
<li><code>POST /orders/3002</code> returns at once with the run id, because <code>WorkflowClient.start</code> does not wait for the result. A controller that waited for the result of a workflow waiting for a human would block a server thread for two days.</li>
<li><code>GET</code> returns the state from a query, computed by the worker from workflow memory, with nothing written to the history.</li>
<li><code>POST /approve</code> sends a signal. Event 6, <code>WorkflowExecutionSignaled</code>, appears in the history, and the workflow charges the card and ships the parcel.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>The second click</b></div><p>When a user submits the same order twice, the second <code>start</code> throws <code>WorkflowExecutionAlreadyStarted</code>, because an execution with that id is already running. That is good news, since the order is not duplicated, but the exception should become a sensible HTTP response, for example 409 or 200 with the existing id, in the controller's <code>@ExceptionHandler</code>.</p></aside>
"""),
("Tests in the Spring context", r"""
<p>The tests in module 12 did not need Spring. Sometimes, though, you want to check a workflow together with the real configuration: the same workers, activity beans and injection. The starter can then replace the server connection with the in-memory test server, with time skipping. One property in a test profile is enough:</p>
""" + code('yaml', C['TEST_YAML']) + code('java', C['TEST']) + code('text', C['TEST_OUT']) + r"""
<p>In the test context the starter creates a <code>TestWorkflowEnvironment</code> bean and connects <code>WorkflowClient</code> to it instead of <code>localhost:7233</code>. Workers and registrations come from the same <code>application.yaml</code> as in production. Instead of the real payment gateway the test plugs in a mock with <code>@MockitoBean</code>, which comes from Spring Framework, because the old <code>@MockBean</code> is gone in Spring Boot 4. The log confirms that the payments worker registered the mock class. Two days of waiting for approval passed in 19 milliseconds, and the three tests together with context startup took about 6 seconds.</p>
<p>The mock must replace the bean under the same name the configuration knows. We checked what happens when we mock by type the shipping activity, which is registered through its annotation:</p>
""" + code('text', C['MOCK_TRAP']) + r"""
<p>The mock class has no <code>@ActivityImpl</code> annotation, so auto-discovery did not find it, and the workflow waited for the <code>Ship</code> activity until its one-minute execution timeout ran out. In a test this looks exactly like the trap from lesson 3: nobody picks up the task. There are two fixes: list this bean in <code>activity-beans</code> in YAML, as with payments, or register the mock by hand on the worker from <code>TestWorkflowEnvironment</code>.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>Metric noise with time skipping</b></div><p>If Micrometer is on the classpath, the log of time-skipping tests may show the exception <code>Timer measurements cannot be negative</code> from <code>MicrometerClientStatsReporter</code>. The metrics reporter computes activity latency from the difference between the test server's clock and the real clock, and gets a negative value. The test does not turn red because of it; the exception only affects the metric.</p></aside>
"""),
("Metrics and customising workers", r"""
<p>When Micrometer is in the application, the starter connects the SDK metrics to it automatically. It was enough to add Actuator and the Prometheus registry and expose the <code>prometheus</code> endpoint. After a few orders the endpoint returned more than 1800 lines of metrics prefixed with <code>temporal_</code>, each labelled with namespace, task queue, workflow type and activity type:</p>
""" + code('text', C['PROM']) + r"""
<table>
<thead><tr><th>Metric</th><th>What it tells you</th></tr></thead>
<tbody>
<tr><td><code>temporal_worker_task_slots_available</code> / <code>_used</code></td><td>Free and used worker slots; a constant zero free means the worker is too small</td></tr>
<tr><td><code>temporal_workflow_task_schedule_to_start_latency_seconds</code></td><td>How long a workflow task waited in the queue for a worker</td></tr>
<tr><td><code>temporal_activity_schedule_to_start_latency_seconds</code></td><td>The same for activities; the most important signal of missing workers</td></tr>
<tr><td><code>temporal_activity_execution_latency_seconds</code></td><td>Duration of one activity attempt</td></tr>
<tr><td><code>temporal_workflow_completed_total</code>, <code>temporal_workflow_endtoend_latency_seconds</code></td><td>Completed workflows and their time from start to end</td></tr>
<tr><td><code>temporal_sticky_cache_size</code></td><td>The number of workflows in the worker's cache</td></tr>
</tbody>
</table>
<p>Settings that YAML does not cover need not be given up. Before building each options object the starter looks for beans of type <code>TemporalOptionsCustomizer</code>: for workers, the worker factory, the client, schedules and workflow implementations. A worker customizer receives the worker name and the task queue, so it can change one worker and leave the rest alone:</p>
""" + code('java', C['CUSTOM']) + code('text', C['CUSTOM_OUT']) + r"""
<p>The customizer was called once for each worker from YAML, and the server sees the payments queue poller under its new identity. The <code>RatePerSecond</code> column shows the limit of 10 activities per second from <code>rate-limits</code>, which confirms that the task queue limit is enforced on the server side, not only in the worker.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>YAML for numbers, code for logic</b></div><p>Keep limits, poller counts and queue names in YAML, because they differ between environments and change without recompiling. Leave customizers for things that need code: interceptors, data converters, an identity computed at startup. Data converters and encryption come in module 16.</p></aside>
"""),
],
quiz=[
("What is a Spring Boot application with the Temporal starter in relation to the server?", ["It embeds the server", "A client and a worker; the server runs separately", "It replaces the server", "Only a web UI"], 1, "Much like an application with the Camunda 8 starter."),
("How do you assign a workflow to a worker configured in YAML?", ["@WorkflowImpl(workers = \"orders-worker\")", "@Component", "@Service(\"orders\")", "You cannot"], 0, "taskQueues instead of workers creates a worker with default settings."),
("Why did order 3001 get stuck in SHIPPING?", ["The server was down", "Without register-activity-beans: true the @ActivityImpl shipping bean was not registered", "A wrong queue limit", "A missing signal"], 1, "workflow-packages only covers workflow classes."),
("Why is a workflow implementation not a Spring bean?", ["Spring does not support it", "The SDK creates a new object for every execution and replay, and injected dependencies would break determinism", "For performance", "Because it must be static"], 1, "Dependencies belong in activities."),
("Why does the controller use WorkflowClient.start rather than calling the workflow method?", ["It is cheaper on CPU", "It does not wait for the result; a workflow waiting for approval would block a server thread for days", "Otherwise signals cannot be sent", "Spring requires it"], 1, "The result can be read later."),
("What does spring.temporal.test-server.enabled turn on?", ["A dev server in Docker", "The in-memory test server with time skipping and a TestWorkflowEnvironment bean", "Debug mode", "Load tests"], 1, "The client connects to it instead of localhost:7233."),
("What happened after mocking by type an activity registered by annotation?", ["The test passed", "The mock was not registered and the workflow hit its execution timeout", "Spring failed to start", "The mock was called twice"], 1, "The mock class carries no @ActivityImpl."),
("Which metric shows missing activity workers fastest?", ["temporal_sticky_cache_size", "temporal_activity_schedule_to_start_latency_seconds", "temporal_workflow_completed_total", "temporal_request_total"], 1, "It grows while tasks wait in the queue."),
],
)
