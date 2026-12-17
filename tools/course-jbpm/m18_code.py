import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


DOCKERFILE = """
FROM eclipse-temurin:21-jre
WORKDIR /deployments
COPY target/quarkus-app/lib/ lib/
COPY target/quarkus-app/*.jar ./
COPY target/quarkus-app/app/ app/
COPY target/quarkus-app/quarkus/ quarkus/
EXPOSE 8080
USER 1001
ENV JAVA_OPTS="-XX:MaxRAMPercentage=75"
ENTRYPOINT ["sh", "-c", "exec java $JAVA_OPTS -jar quarkus-run.jar"]
"""

POM_IMAGE = """
<dependency>
  <groupId>io.quarkus</groupId>
  <artifactId>quarkus-container-image-docker</artifactId>
</dependency>
"""

BUILD = """
$ du -sh target/quarkus-app; ls target/quarkus-app/lib/main | wc -l
69M	target/quarkus-app
309

$ mvn package -DskipTests -Dquarkus.container-image.build=true \\
      -Dquarkus.container-image.image=payment-ops:1.0
real	0m22.704s

$ docker images payment-ops:1.0 --format '{{.Repository}}:{{.Tag}} {{.Size}}'
payment-ops:1.0 593MB

$ docker run -d --name pops -m 512m -p 8080:8080 payment-ops:1.0
$ docker logs pops | grep started
... payment-ops 1.0 on JVM (powered by Quarkus 3.27.2) started in 1.734s. Listening on: http://0.0.0.0:8080
$ docker stats --no-stream --format '{{.MemUsage}}' pops
137.7MiB / 512MiB
$ docker exec pops cat /proc/1/cmdline
java -XX:MaxRAMPercentage=75 -jar quarkus-run.jar
"""

POM_HEALTH = """
<dependency>
  <groupId>io.quarkus</groupId>
  <artifactId>quarkus-smallrye-health</artifactId>
</dependency>
"""

HEALTH = """
$ curl -s localhost:8080/q/health/ready
{
    "status": "UP",
    "checks": [
        {
            "name": "Processes",
            "status": "UP",
            "data": {
                "payment": "1.0"
            }
        }
    ]
}
"""

PROBES = """
livenessProbe:
  httpGet:
    path: /q/health/live
    port: 8080
  periodSeconds: 10
readinessProbe:
  httpGet:
    path: /q/health/ready
    port: 8080
  periodSeconds: 5
resources:
  limits:
    memory: 512Mi
"""

POM_METRICS = """
<!-- the monitoring addon pulls in classic RESTEasy -->
<dependency>
  <groupId>io.quarkus</groupId>
  <artifactId>quarkus-resteasy-jackson</artifactId>   <!-- not quarkus-rest-jackson -->
</dependency>
<dependency>
  <groupId>org.kie</groupId>
  <artifactId>kie-addons-quarkus-monitoring-prometheus</artifactId>
</dependency>
"""

REST_CLASH = """
[error]: Build step io.quarkus.deployment.steps.CapabilityAggregationStep#aggregateCapabilities threw an exception:
java.lang.IllegalStateException: Please make sure there is only one provider of the following capabilities:
capability io.quarkus.rest is provided by:
  - io.quarkus:quarkus-rest:3.27.2
  - io.quarkus:quarkus-resteasy:3.27.2
"""

METRICS = """
$ curl -s localhost:8080/q/metrics | grep '^kogito'
kogito_process_instance_error_total{app_id="default-process-monitoring-listener",artifactId="payment-ops",error_message="java.lang.NullPointerException - Cannot invoke \\"java.lang.Double.doubleValue()\\" because \\"amount\\" is null",process_id="payment",version="1.0"} 1.0
kogito_process_instance_started_total{app_id="default-process-monitoring-listener",artifactId="payment-ops",process_id="payment",version="1.0"} 4.0
kogito_process_instance_completed_total{app_id="default-process-monitoring-listener",artifactId="payment-ops",process_id="payment",process_state="Aborted",version="1.0"} 1.0
kogito_process_instance_completed_total{app_id="default-process-monitoring-listener",artifactId="payment-ops",process_id="payment",process_state="Completed",version="1.0"} 3.0
kogito_process_instance_duration_seconds_max{app_id="default-process-monitoring-listener",artifactId="payment-ops",process_id="payment",version="1.0"} 6.66
kogito_process_instance_duration_seconds_count{app_id="default-process-monitoring-listener",artifactId="payment-ops",process_id="payment",version="1.0"} 4.0
kogito_process_instance_duration_seconds_sum{app_id="default-process-monitoring-listener",artifactId="payment-ops",process_id="payment",version="1.0"} 6.7250000000000005
kogito_process_instance_running_total{app_id="default-process-monitoring-listener",artifactId="payment-ops",process_id="payment",version="1.0"} 0.0
kogito_work_item_duration_seconds_max{artifactId="payment-ops",name="com.example.PaymentService_charge_charge_Handler",version="1.0"} 0.007
kogito_work_item_duration_seconds_max{artifactId="payment-ops",name="ManualCheck",version="1.0"} 6.657
kogito_work_item_duration_seconds_count{artifactId="payment-ops",name="com.example.PaymentService_charge_charge_Handler",version="1.0"} 4.0
kogito_work_item_duration_seconds_count{artifactId="payment-ops",name="ManualCheck",version="1.0"} 2.0
"""

PROM_YML = """
global:
  scrape_interval: 5s
scrape_configs:
  - job_name: payment-ops
    metrics_path: /q/metrics
    static_configs:
      - targets: ['pops:8080']
"""

PROM_RUN = """
$ docker network create kops && docker network connect kops pops
$ docker run -d --name kprom --network kops -p 9090:9090 \\
    -v $PWD/prom/prometheus.yml:/etc/prometheus/prometheus.yml prom/prometheus:latest

$ curl -s localhost:9090/api/v1/query \\
    --data-urlencode 'query=sum by (process_state) (kogito_process_instance_completed_total)'
{"status":"success","data":{"resultType":"vector","result":[{"metric":{"process_state":"Completed"},"value":[1797495906.187,"3"]}]}}
"""

DASH = """
$ find target -path '*dashboards*' -name '*.json'
target/classes/META-INF/resources/monitoring/dashboards/operational-dashboard-payment-ops_1.0-Global.json
target/classes/META-INF/resources/monitoring/dashboards/list.json
target/classes/META-INF/resources/monitoring/dashboards/operational-dashboard-payment-ops_1.0-payment.json

$ curl -s localhost:8080/monitoring/dashboards/list.json
["operational-dashboard-payment-ops_1.0-payment.json","operational-dashboard-payment-ops_1.0-Global.json"]
"""

PANELS = """
payment instances started       | sum(kogito_process_instance_started_total{process_id='payment'})
payment running instances       | sum(kogito_process_instance_running_total{process_id='payment'})
payment completed instances     | sum(kogito_process_instance_completed_total{process_id='payment'})
payment SLA violated instances  | sum(kogito_process_instance_sla_violated_total{process_id='payment'})
payment process execution time  | avg_over_time(kogito_process_instance_duration_seconds_sum{process_id='payment'}[1m])
                                  / avg_over_time(kogito_process_instance_duration_seconds_count{process_id='payment'}[1m])
"""

LOG_DEFAULTS = """
# application.properties inside kogito-quarkus-common-deployment 10.2.0
quarkus.log.console.format=%d{yyyy-MM-dd HH:mm:ss.SSS}|%p|%X{processInstanceId}|%c|%s%e%n
quarkus.log.file.json.enabled=true
quarkus.log.console.json=false
"""

LOG_PLAIN = """
2026-12-17 08:22:32.967|INFO||io.quarkus|payment-ops 1.0 on JVM (powered by Quarkus 3.27.2) started in 1.620s. Listening on: http://0.0.0.0:8080
2026-12-17 08:23:40.812|ERROR|3348cc9e-b168-4d27-b61b-ad182e9d88f9|org.jbpm.workflow.instance.impl.NodeInstanceImpl|Error [payment:3348cc9e-b168-4d27-b61b-ad182e9d88f9 - Charge card:[uuid=charge]] -- Cannot invoke "java.lang.Double.doubleValue()" because "amount" is null
2026-12-17 08:23:40.817|INFO||org.kie.kogito.app.ExceptionHandlerTransaction|handling exception org.kie.kogito.process.ProcessInstanceExecutionException: Process instance with id 3348cc9e-b168-4d27-b61b-ad182e9d88f9 failed because of ...
"""

LOG_WARN = """
2026-12-17 08:22:32.344|WARN||io.quarkus.config|Unrecognized configuration key "kogito.faultToleranceEnabled" was provided; it will be ignored; verify that the dependency extension for this configuration is set or that you did not make a typo
2026-12-17 08:22:32.371|WARN||io.quarkus.config|The "quarkus.log.console.json" config property is deprecated and should not be used anymore.
"""

POM_JSON = """
<dependency>
  <groupId>io.quarkus</groupId>
  <artifactId>quarkus-logging-json</artifactId>
</dependency>
"""

JSON_RUN = """
$ docker run -d --name pops -m 512m -p 8080:8080 \\
    -e QUARKUS_LOG_CONSOLE_JSON_ENABLED=true payment-ops:1.0
"""

LOG_JSON = """
{
  "timestamp": "2026-12-17T08:24:35.095546171Z",
  "sequence": 178,
  "loggerClassName": "org.slf4j.impl.Slf4jLogger",
  "loggerName": "org.jbpm.workflow.instance.impl.NodeInstanceImpl",
  "level": "ERROR",
  "message": "Error [payment:0261b28d-80c6-4f11-b887-60ea6a21bbe5 - Charge card:[uuid=charge]] -- Cannot invoke \\"java.lang.D…",
  "threadName": "executor-thread-1",
  "threadId": 19,
  "mdc": {
    "processInstanceId": "0261b28d-80c6-4f11-b887-60ea6a21bbe5"
  },
  "ndc": "",
  "hostName": "5d6b4393e527",
  "processName": "/opt/java/openjdk/bin/java",
  "processId": 1
}
"""
