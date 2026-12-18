M = dict(
n=12, t="Spring Boot, the process application and extending the engine", short="Spring Boot and plugins", track="Java Developer",
intro="Starters, `application.yaml` configuration, auto-deployment and `processes.xml`, the eventing bridge, engine plugins and extension points: in other words, what a typical C7 project looked like.",
lessons=[
("Starters and project structure", r"""
<pre><code class="language-xml">&lt;dependencyManagement&gt;
  &lt;dependencies&gt;
    &lt;dependency&gt;
      &lt;groupId&gt;org.camunda.bpm&lt;/groupId&gt;
      &lt;artifactId&gt;camunda-bom&lt;/artifactId&gt;
      &lt;version&gt;7.22.0&lt;/version&gt;&lt;type&gt;pom&lt;/type&gt;&lt;scope&gt;import&lt;/scope&gt;
    &lt;/dependency&gt;
  &lt;/dependencies&gt;
&lt;/dependencyManagement&gt;

&lt;dependency&gt;&lt;groupId&gt;org.camunda.bpm.springboot&lt;/groupId&gt;
  &lt;artifactId&gt;camunda-bpm-spring-boot-starter-webapp&lt;/artifactId&gt;&lt;/dependency&gt;   &lt;!-- engine + Cockpit/Tasklist/Admin --&gt;
&lt;dependency&gt;&lt;groupId&gt;org.camunda.bpm.springboot&lt;/groupId&gt;
  &lt;artifactId&gt;camunda-bpm-spring-boot-starter-rest&lt;/artifactId&gt;&lt;/dependency&gt;     &lt;!-- /engine-rest --&gt;
&lt;dependency&gt;&lt;groupId&gt;org.camunda.bpm&lt;/groupId&gt;
  &lt;artifactId&gt;camunda-engine-plugin-spin&lt;/artifactId&gt;&lt;/dependency&gt;               &lt;!-- JSON through Spin --&gt;
&lt;dependency&gt;&lt;groupId&gt;org.camunda.spin&lt;/groupId&gt;
  &lt;artifactId&gt;camunda-spin-dataformat-json-jackson&lt;/artifactId&gt;&lt;/dependency&gt;
</code></pre>
<p>Variants: <code>camunda-bpm-spring-boot-starter</code> (the engine alone), <code>-webapp-ee</code> (EE; needs the repository and a licence), <code>-test</code>, <code>-external-task-client</code>. The starter version = the engine version (shared numbering since 7.13).</p>
<p>A typical repository layout:</p>
<pre><code class="language-text">src/main/java/com/acme/order/
  OrderApplication.java          @SpringBootApplication (+ @EnableProcessApplication)
  delegate/                      JavaDelegates (beans)
  listener/                      execution/task listeners
  service/                       domain logic
  config/CamundaConfig.java      plugins, REST filters, configuration
src/main/resources/
  bpmn/order.bpmn, dmn/discount.dmn, forms/*.form
  META-INF/processes.xml         (empty, or with configuration if @EnableProcessApplication)
  application.yaml
src/test/java/...                process tests (module 13)
</code></pre>
"""),
("application.yaml configuration", r"""
<pre><code class="language-yaml">camunda:
  bpm:
    admin-user: { id: admin, password: ${ADMIN_PASSWORD}, first-name: Admin }
    filter: { create: &quot;All tasks&quot; }
    default-serialization-format: application/json
    history-level: audit              # starter default: full
    authorization: { enabled: true }
    database:
      schema-update: false            # prod: false + SQL scripts / Liquibase
      type: postgres
      jdbc-batch-processing: true
    auto-deployment-enabled: true
    webapp:
      application-path: /camunda      # Cockpit: /camunda/app/cockpit/
    job-execution: { enabled: true, core-pool-size: 5, max-pool-size: 20 }
    generic-properties:
      properties:
        enforceHistoryTimeToLive: true
        historyCleanupBatchWindowStartTime: &quot;22:00&quot;
        historyCleanupBatchWindowEndTime: &quot;05:00&quot;
        failedJobRetryTimeCycle: R3/PT5M
        javaSerializationFormatEnabled: false
    eventing: { execution: true, task: true, history: true }
spring:
  datasource:
    url: jdbc:postgresql://db:5432/camunda
</code></pre>
<ul>
<li><code>generic-properties</code> is the back door to <strong>any</strong> property of <code>ProcessEngineConfigurationImpl</code> that the starter does not expose directly.</li>
<li><code>database.schema-update</code>: <code>true</code> (the default: creates/updates the schema at startup; convenient locally, risky in production), <code>false</code> (checks compatibility, changes nothing), <code>create-drop</code> (tests). In production the schema is created with the SQL scripts from the distribution or with <strong>Liquibase</strong> (a changelog has been shipped since 7.16).</li>
<li>The Camunda database can be a separate schema in the same database as the domain data; then the shared transaction works (module 06).</li>
</ul>
"""),
("Auto-deployment and processes.xml", r"""
<p><strong>Without <code>@EnableProcessApplication</code>:</strong> the starter scans the classpath (<code>deployment-resource-pattern</code>, by default <code>*.bpmn</code>, <code>*.bpmn20.xml</code>, <code>*.dmn</code>, <code>*.cmmn</code>, forms) and deploys at startup as one deployment with duplicate filtering, so a new version is created only when a file changes.</p>
<p><strong>With <code>@EnableProcessApplication</code>:</strong> the Spring Boot application becomes a <em>process application</em>, and deployment is controlled by <code>META-INF/processes.xml</code>:</p>
<pre><code class="language-xml">&lt;process-application xmlns=&quot;http://www.camunda.org/schema/1.0/ProcessApplication&quot;&gt;
  &lt;process-archive name=&quot;order-archive&quot;&gt;
    &lt;process-engine&gt;default&lt;/process-engine&gt;
    &lt;properties&gt;
      &lt;property name=&quot;isDeleteUponUndeploy&quot;&gt;false&lt;/property&gt;
      &lt;property name=&quot;isScanForProcessDefinitions&quot;&gt;true&lt;/property&gt;
      &lt;property name=&quot;isResumePreviousVersions&quot;&gt;true&lt;/property&gt;
      &lt;property name=&quot;resumePreviousBy&quot;&gt;process-definition-key&lt;/property&gt;
    &lt;/properties&gt;
  &lt;/process-archive&gt;
&lt;/process-application&gt;
</code></pre>
<p>This gives you, among other things: <code>@PostDeploy</code>/<code>@PreUndeploy</code> (e.g. starting a process after deployment), <strong>resume previous versions</strong> (registering old deployments with a deployment-aware Job Executor), and the process application context for delegates and deserialisation.</p>
<p><code>isDeleteUponUndeploy=true</code> in production = the deployment (and its instances!) is deleted when the application shuts down. A classic mine left over from examples.</p>
"""),
("The eventing bridge", r"""
<p>The starter can publish engine events as <strong>Spring events</strong> (<code>camunda.bpm.eventing.*</code>):</p>
<pre><code class="language-java">@Component
class ProcessEventsListener {

  @EventListener(condition = &quot;#task.eventName == 'create'&quot;)
  public void onTaskCreated(DelegateTask task) {
    notifications.newTask(task.getAssignee(), task.getName());
  }

  @EventListener
  public void onExecutionEvent(DelegateExecution execution) { /* start/end/take of every element */ }

  @EventListener
  public void onHistoryEvent(HistoryEvent event) { /* e.g. sending to ELK/Kafka */ }
}
</code></pre>
<p>These are global listeners that do not touch the models, popular for audit, metrics and notifications. DelegateExecution/DelegateTask listeners run <strong>synchronously in the engine's transaction</strong> (exception = rollback). When sending things outside, it is better to use <code>@TransactionalEventListener(phase = AFTER_COMMIT)</code> with the data copied into your own object (a DelegateExecution is valid only during the command).</p>
"""),
("Engine plugins and extension points", r"""
<p>The main mechanism for modifying the engine is the <strong><code>ProcessEnginePlugin</code></strong> (a bean in Spring Boot):</p>
<pre><code class="language-java">@Component
public class GlobalAsyncPlugin extends AbstractProcessEnginePlugin {
  @Override
  public void preInit(ProcessEngineConfigurationImpl config) {
    config.getCustomPreBPMNParseListeners().add(new AbstractBpmnParseListener() {
      @Override
      public void parseServiceTask(Element el, ScopeImpl scope, ActivityImpl activity) {
        activity.setAsyncBefore(true);                       // e.g. force async before every service task
        activity.addListener(ExecutionListener.EVENTNAME_START, auditListener);
      }
    });
  }
}
</code></pre>
<p>The most commonly used extension points:</p>
<table>
<thead>
<tr>
<th>Extension</th>
<th>Use</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>BpmnParseListener</code></td>
<td>modifying the model at deployment: global listeners, forcing async, validating conventions</td>
</tr>
<tr>
<td><code>IncidentHandler</code></td>
<td>reacting to incidents (alert, ticket)</td>
</tr>
<tr>
<td><code>HistoryEventHandler</code> / <code>CompositeHistoryEventHandler</code></td>
<td>history to another store (ELK, Kafka) instead of/alongside the database</td>
</tr>
<tr>
<td><code>CommandInterceptor</code></td>
<td>logic around every command (MDC, metrics, tracing)</td>
</tr>
<tr>
<td><code>FailedJobCommandFactory</code> / retry</td>
<td>a custom retry strategy</td>
</tr>
<tr>
<td><code>TenantIdProvider</code></td>
<td>automatic tenant assignment</td>
</tr>
<tr>
<td><code>DelegateInterceptor</code></td>
<td>around delegate calls (e.g. a security context)</td>
</tr>
<tr>
<td><code>ProcessEnginePlugin</code> with an identity provider</td>
<td>a custom source of users/groups</td>
</tr>
<tr>
<td><code>VariableSerializers</code></td>
<td>custom variable types</td>
</tr>
<tr>
<td><code>PasswordPolicy</code>, <code>PasswordEncryptor</code></td>
<td>password policy</td>
</tr>
</tbody>
</table>
<p>Ready-made plugins: LDAP, Spin, Connect, <code>AdministratorAuthorizationPlugin</code>, and from the community, among others, the Keycloak identity provider and metric exporters for Prometheus.</p>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>The C8 engine has no plugins in this sense: you cannot inject code into the broker. Extensions are: <strong>exporters</strong> (a stream of records to external systems, the counterpart of HistoryEventHandler), gateway interceptors (gRPC), workers, connectors, and since 8.6/8.8 execution and task listeners. Global behaviours like "async before every service task" are simply not needed.</p></aside>
"""),
],
quiz=[
("What does camunda.bpm.database.schema-update: true do when the application starts?", ["Creates or updates the Camunda database schema automatically", "Only checks version compatibility", "Drops the schema on shutdown", "Migrates process instances"], 0, "It is convenient locally. In production you usually set false and manage the schema with SQL scripts or Liquibase."),
("What is generic-properties in the starter configuration for?", ["Configuring Spring Security", "Setting any property of ProcessEngineConfigurationImpl that the starter does not expose directly", "Defining process variables", "Configuring Tasklist"], 1, "generic-properties.properties.* maps to the engine configuration setters, e.g. failedJobRetryTimeCycle or enforceHistoryTimeToLive."),
("You want to add an execution listener to every service task in all processes without changing the models. Which tool?", ["camunda:properties", "A BpmnParseListener in a ProcessEnginePlugin (or Spring's eventing bridge)", "IncidentHandler", "A task listener"], 1, "A BpmnParseListener modifies the executable model at deployment, for example by adding listeners or setting async."),
("What does isDeleteUponUndeploy=true in processes.xml do when the application shuts down?", ["Nothing in production", "Deletes the deployment together with its process instances", "Suspends the instances", "Clears history older than the TTL"], 1, "It is a setting from developer examples. In production it should be false."),
("Why is it better to send things outside from an eventing bridge listener after the commit?", ["Because DelegateExecution is slow", "Because the listener runs in the engine's transaction, so a sent event could describe state that will be rolled back", "Because Spring requires it", "It makes no difference"], 1, "A synchronous listener in the transaction can publish information about a step that is about to be rolled back. AFTER_COMMIT prevents that."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm12_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
