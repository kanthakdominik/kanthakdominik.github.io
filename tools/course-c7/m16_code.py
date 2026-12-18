import html, re


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


def extra(h):
    if not h:
        return 0
    words = len(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).split())
    return round(words / 90 + h.count('<pre>') * 1.5)


RUN_OUT = """
$ docker pull camunda/camunda-bpm-platform:run-7.24.0
Error response from daemon: pull access denied for camunda/camunda-bpm-platform,
repository does not exist or may require 'docker login'

$ curl -sI https://repo1.maven.org/maven2/org/camunda/bpm/run/camunda-bpm-run/7.24.0/camunda-bpm-run-7.24.0.zip
HTTP/2 404
$ curl -sL https://github.com/camunda/camunda-bpm-platform/releases/download/7.24.0/camunda-bpm-run-7.24.0.zip
404
(December 2026; the engine itself, camunda-engine 7.24.0, is still on Maven Central)
"""

DOCKERFILE = """
FROM eclipse-temurin:21-jre
RUN useradd --system --uid 1001 camunda
WORKDIR /app
COPY app.jar app.jar
USER 1001
EXPOSE 8097
ENTRYPOINT ["java", "-XX:MaxRAMPercentage=75", "-jar", "/app/app.jar"]
"""

DOCKER_OUT = """
docker build -t c7lab:1.0 .                      6 s
image c7lab:1.0  594 MB   (base eclipse-temurin:21-jre 462 MB + the 72.6 MB jar of the lab)
docker run -d --name c7app --network host --memory 768m -e DB_URL=jdbc:postgresql://localhost:5433/c7 c7lab:1.0
  /actuator/health UP after 14163 ms          "Started App in 9.651 seconds (process running for 11.528)"
  docker stats: 322.1MiB / 768MiB
  MaxHeapSize = 603979776  (576 MiB = 75 % of the container limit)
  id -> uid=1001(camunda)
"""

HEALTH_OUT = """
GET /actuator/health   (spring-boot-starter-actuator + management.endpoint.health.show-details=always)
{"status":"UP","components":{
  "db":{"status":"UP","details":{"database":"PostgreSQL","validationQuery":"isValid()"}},
  "jobExecutor":{"status":"UP","details":{"jobExecutor":{
      "name":"JobExecutor[org.camunda.bpm.engine.spring.components.jobexecutor.SpringJobExecutor]",
      "lockOwner":"0a40e717-a700-4991-8057-41d18ed6847c","lockTimeInMillis":300000,
      "maxJobsPerAcquisition":3,"waitTimeInMillis":5000,"processEngineNames":["default"]}}},
  "processEngine":{"status":"UP","details":{"name":"default"}},
  "diskSpace":{"status":"UP",...},"ping":{"status":"UP"},"ssl":{"status":"UP",...}}}
"""

PROBE_YAML = """
# application.yaml: management.endpoint.health.probes.enabled: true
# (without it, outside Kubernetes, /actuator/health/readiness answered 404; with it {"status":"UP"})
readinessProbe:
  httpGet: { path: /actuator/health/readiness, port: 8097 }
  periodSeconds: 5
livenessProbe:
  httpGet: { path: /actuator/health/liveness, port: 8097 }
  initialDelaySeconds: 30      # the lab needs 10-14 s to start, leave a margin
resources:
  limits: { memory: 768Mi }    # with -XX:MaxRAMPercentage=75 -> heap 576 MiB
"""

OPEN_BPMN = """
<bpmn:scriptTask id="sc" scriptFormat="groovy" camunda:resultVariable="who">
  <bpmn:script>System.getProperty('user.name') + ' on ' + InetAddress.localHost.hostName
    + ', java ' + System.getProperty('java.version')</bpmn:script>
</bpmn:scriptTask>
"""

OPEN_OUT = """
starter defaults, no authentication on /engine-rest:
$ curl -F deployment-name=probe -F data=@probe.bpmn localhost:8097/engine-rest/deployment/create   -> 200
$ curl -d '{"withVariablesInReturn":true}' -H 'Content-Type: application/json' \\
       localhost:8097/engine-rest/process-definition/key/m16probe/start
ended True who= camunda on vm, java 21.0.13.1           <- code written by an anonymous caller ran in the JVM
(deployment removed afterwards with DELETE /deployment/{id}?cascade=true -> 204)
"""

AUTH_JAVA = """
@Configuration
@ConditionalOnProperty(name = "lab.restauth", havingValue = "true")
public class M16Config {
  @Bean FilterRegistrationBean<ProcessEngineAuthenticationFilter> restAuth() {
    var r = new FilterRegistrationBean<>(new ProcessEngineAuthenticationFilter());
    r.addUrlPatterns("/engine-rest/*");
    r.addInitParameter("authentication-provider",
        "org.camunda.bpm.engine.rest.security.auth.impl.HttpBasicAuthenticationProvider");
    return r;
  }
}
"""

AUTH_OUT = """
GET /engine-rest/process-definition/count
  no credentials   -> 401 (empty body)
  -u demo:demo     -> 200
  -u demo:wrong    -> 401

GET /camunda/app/welcome/default/  (response headers, starter defaults)
  Set-Cookie: JSESSIONID=...; Path=/; HttpOnly;SameSite=Lax
  Set-Cookie: XSRF-TOKEN=...;Path=/camunda;SameSite=Lax
  X-XSS-Protection: 1; mode=block
  X-Content-Type-Options: nosniff
  Content-Security-Policy: base-uri 'self';script-src 'nonce-...' 'strict-dynamic' 'unsafe-eval' https: 'self'
      'unsafe-inline';style-src 'unsafe-inline' 'self';default-src 'self';... frame-ancestors 'none';object-src 'none';...
  (no Strict-Transport-Security, cookie without Secure: both come with HTTPS configuration)
"""

MDC_JAVA = """
@Component("m16log")
public static class LogStep implements JavaDelegate {
  static final Logger log = LoggerFactory.getLogger("lab.Payment");
  public void execute(DelegateExecution x) {
    log.info("charging card, MDC={}", MDC.getCopyOfContextMap());
    if (Boolean.TRUE.equals(x.getVariable("fail"))) throw new IllegalStateException("card declined");
  }
}
"""

MDC_OUT = """
starter defaults:
lab.Payment : charging card, MDC={activityName=Charge card, activityId=charge,
              processDefinitionId=m16pay:1:cb2f..., processInstanceId=cb35..., engineName=default}
              (no business key)

--camunda.bpm.generic-properties.properties.loggingContextBusinessKey=businessKey
--logging.pattern.console="%d{HH:mm:ss.SSS} %-5level [%X{businessKey:-}] [%X{activityId:-}] %logger{20} - %msg%n"
08:27:32.570 INFO  [ORD-1601] [charge] lab.Payment - charging card, MDC={..., businessKey=ORD-1601, ...}
08:27:32.659 INFO  [ORD-1602] [charge] lab.Payment - charging card, MDC={..., businessKey=ORD-1602, ...}
08:27:32.668 ERROR [ORD-1602] [charge] o.c.b.engine.context - ENGINE-16004 Exception while closing command context: card declined
"""

METRICS_OUT = """
managementService.reportDbMetricsNow();
managementService.createMetricsQuery().name(m).startDate(from).sum()      two instances, one failing job (3 tries)

root-process-instance-start   2      total in the lab database 1385
activity-instance-start       7      total 4207
job-successful                1      total 1227
job-failed                    3      total 13
job-acquisition-attempt      14      total 1700
job-acquired-success          4      total 1242
executed-decision-elements    0
getUniqueTaskWorkerCount(last 30 days) = 4
"""
