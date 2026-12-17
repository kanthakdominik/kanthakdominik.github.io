import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm18_code.py'))
code = C['code']

M = dict(
n=18, t="Deployment and monitoring", short="Deployment", track="Production and wrap-up",
intro="A service with Apache KIE processes is an ordinary Quarkus application, so you deploy it like any other: as a JAR or a container image, with health probes for the orchestrator and metrics for Prometheus. The difference is that you want to see not only memory and threads but also process instances: how many started, how many are waiting, how many ended in an error. In this module we build an image of the payment process from the previous module, wire up probes, the process metrics addon, Prometheus and JSON logs, and run into two surprises in the configuration along the way.",
lessons=[
("Container image", r"""
<p>After <code>mvn package</code> Quarkus assembles the application in <code>target/quarkus-app</code>. This is the "fast-jar" layout: a small <code>quarkus-run.jar</code>, libraries in <code>lib/</code> and generated code in <code>quarkus/</code>. Our service with the process, REST, process management and metrics weighs 69 MB and has 309 libraries. We copy these directories into the image separately, so that the library layer does not change with every change to the process:</p>
""" + code('dockerfile', C['DOCKERFILE']) + r"""
<p>You can build the image with a plain <code>docker build</code>, but it is more convenient to do it in the same step as the package. The <code>quarkus-container-image-docker</code> extension looks for <code>src/main/docker/Dockerfile.jvm</code> and builds an image from it when you turn on the <code>quarkus.container-image.build</code> property:</p>
""" + code('xml', C['POM_IMAGE']) + code('text', C['BUILD']) + r"""
<table>
<thead><tr><th>Decision in the Dockerfile</th><th>Reason</th></tr></thead>
<tbody>
<tr><td>Base image with only JRE 21</td><td>Compilation happens in Maven; the container only needs the runtime</td></tr>
<tr><td><code>USER 1001</code></td><td>The process does not run as root, which many Kubernetes clusters and OpenShift require</td></tr>
<tr><td><code>-XX:MaxRAMPercentage=75</code></td><td>The JVM sizes the heap from the container limit, not from the memory of the whole host</td></tr>
<tr><td><code>exec java</code></td><td>Java becomes process number 1 and receives the stop signal from Docker</td></tr>
</tbody>
</table>
<p>The container with a 512 MB limit started in 1.7 seconds and used 138 MB after a few instances. Process number 1 really is Java with the memory option, as the last command shows.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>Your service is the engine</b></div><p>In Camunda 8 you deploy a Zeebe cluster with Operate, Tasklist and Elasticsearch, and processes go to it as BPMN files. Apache KIE has no separate server: the image contains the compiled process and the engine together, and scaling means more replicas of the same service with a shared database, as covered in module 13. A new process version means a new image.</p></aside>
"""),
("Health probes", r"""
<p>The orchestrator needs to know whether the service is alive and whether it can take traffic. The SmallRye Health extension adds the <code>/q/health/live</code> and <code>/q/health/ready</code> endpoints, and the process engine registers its own check in them:</p>
""" + code('xml', C['POM_HEALTH']) + code('text', C['HEALTH']) + r"""
<p>The <code>Processes</code> check lists the processes loaded by the engine together with their versions. It appears in both the liveness and the readiness probe. When you add PostgreSQL persistence, a database connection check joins it. In module 13 a stopped database produced a 503 response with state <code>DOWN</code>, and once it started again the service returned to <code>UP</code> on its own.</p>
<p>In Kubernetes you wire both endpoints up as probes:</p>
""" + code('yaml', C['PROBES']) + r"""
<ol>
<li><strong>The readiness probe decides about traffic.</strong> When the database is unavailable, the replica drops out of the service and does not accept process starts that would end in a 500 anyway.</li>
<li><strong>The liveness probe decides about restarts.</strong> A restart will not fix an unavailable database, so it is not worth letting a database outage kill pod after pod.</li>
<li><strong>The memory limit goes together with the JVM option.</strong> With 512 MB and 75 percent the heap can grow to about 384 MB, and the rest is left for metaspace and threads.</li>
</ol>
<div class="call warn"><div class="call-h"><span class="tag">Note</span><b>A green probe does not mean processes are moving</b></div><p>The <code>Processes</code> check only says that the definitions are loaded. It knows nothing about instances in error, stuck timers or tasks nobody responds to. For that you need the metrics from the next lesson.</p></div>
"""),
("Process metrics", r"""
<p>Instance metrics come from the <code>kie-addons-quarkus-monitoring-prometheus</code> addon. It registers a process event listener and exposes counters through Micrometer at <code>/q/metrics</code>. The first attempt to add it to our service ended with a build error:</p>
""" + code('text', C['REST_CLASH']) + r"""
<p>In version 10.2.0 the addon depends on classic RESTEasy, while the service used the new Quarkus REST. Excluding that dependency does not help either, because the addon uses its classes and the build fails with a missing <code>QuarkusRestPathTemplate</code> class. The only thing that works is moving the whole service to the classic stack, as the official <code>process-monitoring-quarkus</code> example does:</p>
""" + code('xml', C['POM_METRICS']) + r"""
<p>After a few process starts, one task completed by a user, one abort and one start without an amount, the metrics look like this:</p>
""" + code('text', C['METRICS']) + r"""
<table>
<thead><tr><th>Metric</th><th>Type</th><th>What it showed</th></tr></thead>
<tbody>
<tr><td><code>kogito_process_instance_started_total</code></td><td>counter</td><td>4 starts; the start that ended with a 500 was not counted</td></tr>
<tr><td><code>kogito_process_instance_running_total</code></td><td>gauge</td><td>0, although the instance in error was still on the <code>GET /payment</code> list</td></tr>
<tr><td><code>kogito_process_instance_completed_total</code></td><td>counter</td><td>Separate series for <code>Completed</code> and <code>Aborted</code></td></tr>
<tr><td><code>kogito_process_instance_duration_seconds</code></td><td>summary</td><td>Time from start to end; 6.66 s is the instance that waited for a decision</td></tr>
<tr><td><code>kogito_process_instance_error_total</code></td><td>counter</td><td>Errors with the exception text in a label</td></tr>
<tr><td><code>kogito_work_item_duration_seconds</code></td><td>summary</td><td>Task durations, separately for the <code>charge</code> handler and the <code>ManualCheck</code> task</td></tr>
</tbody>
</table>
<div class="call warn"><div class="call-h"><span class="tag">Trap</span><b>The exception message as a label</b></div><p>The error metric has an <code>error_message</code> label with the full exception text. Every different message creates a new time series in Prometheus. If exceptions contain order ids or amounts, the number of series grows with traffic. Throw exceptions with fixed text and write the details to the log.</p></div>
<p>On top of that come the usual JVM and HTTP metrics from Micrometer, with the prefixes <code>jvm_</code>, <code>http_server_</code> and <code>process_</code>. The last ones are about the operating system's Java process, not BPMN processes.</p>
"""),
("Prometheus and dashboards", r"""
<p>Prometheus pulls metrics from the service every few seconds. All you need is to point it at <code>/q/metrics</code> instead of the default <code>/metrics</code>:</p>
""" + code('yaml', C['PROM_YML']) + code('text', C['PROM_RUN']) + r"""
<p>The query, run after two more payments in the new container, returned three completed instances. Prometheus 3.17.0 scraped the service container over a shared Docker network.</p>
<p>The addon also prepares Grafana dashboards. During the build it generates one dashboard per process and one global dashboard, and the service exposes their list:</p>
""" + code('text', C['DASH']) + r"""
<p>The example's README mentions the <code>target/resources/dashboards</code> directory, but in version 10.2.0 the files ended up in the application resources, as above. The process dashboard has five panels with these queries:</p>
""" + code('text', C['PANELS']) + r"""
<ol>
<li><strong>The completed panel adds up both states.</strong> The query takes a <code>sum</code> without splitting by <code>process_state</code>, so aborted instances count together with successful ones. It is worth adding your own panel with <code>sum by (process_state)</code>.</li>
<li><strong>The SLA panel needs deadlines in the model.</strong> In a process without an SLA deadline the <code>kogito_process_instance_sla_violated_total</code> metric did not appear at <code>/q/metrics</code> at all, so the panel stays empty.</li>
<li><strong>There is no error panel.</strong> The <code>kogito_process_instance_error_total</code> metric has no panel, yet it tells you the most about trouble. An alert on its increase is the first thing to add.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>Engine metrics instead of service metrics</b></div><p>Zeebe exposes broker metrics: partitions, exporting, backpressure, and Operate shows instance and incident counts without any extra configuration. In Apache KIE process metrics come as an addon to your service, and the overview of instances in error comes from Data Index with the console from modules 14 and 15.</p></aside>
"""),
("Logs", r"""
<p>Without any configuration the service logs have an unusual format with vertical bars. It is set by a configuration file hidden in one of the Kogito modules:</p>
""" + code('properties', C['LOG_DEFAULTS']) + r"""
<p>The third field is the process instance id from the MDC. The engine sets it while it executes an instance, so node errors carry it straight away, while startup logs leave the field empty:</p>
""" + code('text', C['LOG_PLAIN']) + r"""
<p>The same file causes a warning on every start, because it uses a deprecated property name. Next to it there is a second one, about the unknown key <code>kogito.faultToleranceEnabled</code>. That is a build-time property we know from module 4: at build time it removes <code>@Retry</code>, and at run time Quarkus no longer recognises it. Both warnings can be ignored:</p>
""" + code('text', C['LOG_WARN']) + r"""
<p>Log collectors such as Loki, Elasticsearch or CloudWatch prefer JSON. After adding the <code>quarkus-logging-json</code> extension the console still printed text, because the Kogito module turns JSON off. You have to turn it on explicitly, most simply with a container environment variable:</p>
""" + code('xml', C['POM_JSON']) + code('text', C['JSON_RUN']) + code('json', C['LOG_JSON']) + r"""
<p>The instance id goes into the <code>mdc.processInstanceId</code> field, so in the log system you can search for everything that concerned one instance. It is the same id the console and Data Index show.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Three signals, three questions</b></div><p>A health probe answers whether the service can take traffic. Metrics tell you whether processes are moving: how many start, how many end in an error, how long tasks take. Logs with the instance id explain what went wrong in a particular case. Missing any of these signals means you will hear about the problem from a user.</p></aside>
"""),
],
quiz=[
("What does the image of a service with Apache KIE processes contain?", ["Only BPMN files for an external server", "The compiled process together with the engine in one application", "Only a REST client", "KIE Server"], 1, "A new process version means a new image."),
("Why the -XX:MaxRAMPercentage=75 option in a container?", ["It speeds up startup", "The heap is sized from the container memory limit", "It disables GC", "It enables metrics"], 1, "With a 512 MB limit the heap can grow to about 384 MB."),
("What does the Processes check in /q/health verify?", ["Instances in error", "Loaded process definitions and their versions", "Overdue timers", "The connection to Data Index"], 1, "It knows nothing about instance state."),
("Why did adding kie-addons-quarkus-monitoring-prometheus break the build?", ["Micrometer was missing", "The addon pulls in classic RESTEasy, which clashes with Quarkus REST", "Wrong Java version", "Prometheus was missing"], 1, "You have to switch to quarkus-resteasy-jackson."),
("What is the risk of the error_message label on the error metric?", ["None", "A new time series for every different exception message", "Losing logs", "Disabling the probe"], 1, "Messages with ids multiply series in Prometheus."),
("What does the completed instances panel in the generated dashboard show?", ["Only successful ones", "The sum of the Completed and Aborted states", "Only aborted ones", "Instances in error"], 1, "The query does not split series by process_state."),
("How do you turn on JSON logs in a service with Kogito?", ["Adding quarkus-logging-json is enough", "Add the extension and set quarkus.log.console.json.enabled=true", "Change the format in the Dockerfile", "You cannot"], 1, "The Kogito module turns JSON off on the console by default."),
],
)
