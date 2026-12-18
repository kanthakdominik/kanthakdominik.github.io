M = dict(
n=16, t="Deployment, security and monitoring", short="Deployment and DevOps", track="DevOps",
intro="Camunda Run and Docker images, a shared engine on Tomcat/WildFly, Kubernetes, securing REST and the webapps, logging, metrics and health checks.",
lessons=[
("Camunda Run and Docker", r"""
<p><strong>Camunda Run</strong> is the official, ready-made distribution (Spring Boot underneath) for running the engine without writing an application:</p>
<pre><code class="language-text">camunda-bpm-run-7.22.0/
  start.sh / start.bat           ./start.sh --webapps --rest --production
  configuration/
    default.yml                  dev configuration (H2, examples)
    production.yml               production configuration (used with --production)
    userlib/                     JDBC drivers, engine plugins (JAR)
    resources/                   BPMN/DMN/forms deployed at startup
    keystore/                    HTTPS certificates
</code></pre>
<pre><code class="language-yaml"># production.yml (excerpt)
camunda.bpm:
  run:
    auth: { enabled: true, authentication: basic }    # securing REST
    cors: { enabled: true, allowed-origins: &quot;https://app.acme.com&quot; }
  admin-user: { id: admin, password: ${ADMIN_PASSWORD} }
  authorization: { enabled: true }
spring.datasource:
  url: jdbc:postgresql://db:5432/camunda
  username: camunda
  password: ${DB_PASSWORD}
</code></pre>
<p>The Docker image (historically; in 2026 the repository disappeared from Docker Hub, details below): <strong><code>camunda/camunda-bpm-platform</code></strong> with tags <code>run-7.x.y</code>, <code>tomcat-7.x.y</code>, <code>wildfly-7.x.y</code> (and <code>run-latest</code>). Configured through the variables <code>DB_DRIVER</code>, <code>DB_URL</code>, <code>DB_USERNAME</code>, <code>DB_PASSWORD</code>, <code>WAIT_FOR</code>, or a mounted <code>production.yml</code>. EE images come from Camunda's private registry.</p>
<p>Run does not take your own Java delegates in the usual way: the logic is meant to live in <strong>external task workers</strong>, and engine extensions go in as JARs in <code>userlib</code>.</p>
"""),
("Shared engine: Tomcat and WildFly", r"""
<p>Older environments: the <strong>pre-packaged distribution</strong> (Tomcat or WildFly with the engine, webapps and REST installed).</p>
<ul>
<li>Engine configuration: <code>bpm-platform.xml</code> (Tomcat) or a subsystem in <code>standalone.xml</code> (WildFly): engine definitions, the Job Executor, plugins.</li>
<li>A datasource through JNDI (<code>java:jdbc/ProcessEngine</code>).</li>
<li>Process applications as a WAR/EAR with <code>@ProcessApplication</code> (<code>ServletProcessApplication</code>, <code>EjbProcessApplication</code>) and <code>META-INF/processes.xml</code>.</li>
<li>The engine sits in the server's shared libraries → the application does <strong>not</strong> package <code>camunda-engine</code> (scope <code>provided</code>).</li>
</ul>
<p>Typical pains: classloaders (the engine does not see application classes outside the PA context, a problem when deserialising variables in Cockpit and in jobs), an engine upgrade = an upgrade of the whole server, long restarts. This is one of the reasons for the migration to Spring Boot in 2018–2022.</p>
"""),
("Kubernetes and clustering", r"""
<p>C7 containerises well, because the nodes are stateless:</p>
<pre><code class="language-text">         Ingress (sticky sessions for /camunda)
              │
   ┌──────────┼──────────┐
 Pod A      Pod B      Pod C        (Spring Boot with the engine, or Camunda Run)
   └──────────┼──────────┘
          PostgreSQL (managed)       ← the only state
</code></pre>
<p>In practice:</p>
<ul>
<li>Helm: the community chart <code>camunda-bpm-platform</code> (Camunda Community Hub) or your own chart for the Spring Boot application.</li>
<li><strong>Probes</strong>: the starter provides Actuator health indicators for the engine and the Job Executor (<code>/actuator/health</code>); for Run, e.g. <code>GET /engine-rest/engine</code> as readiness.</li>
<li><strong>Sticky sessions</strong> for the webapps (HTTP session).</li>
<li><strong>Rolling deploys and BPMN</strong>: during a rolling update two versions of the application (old and new) work on the same database. The new one deploys a new model version, and old pods can pick up jobs of new-version instances for which they have no beans (<code>PropertyNotFoundException</code> → retry → incident). Fixes: backward-compatible code, a deployment-aware Job Executor, a short rollout window, deploying the model only after all pods have been replaced.</li>
<li>Horizontal scaling of the Job Executor has limits (the database): module 07.</li>
<li>Separating roles: "web/API" pods with the Job Executor off and "worker" pods with it on.</li>
</ul>
"""),
("Security", r"""
<p>A checklist for C7 in production:</p>
<table>
<thead>
<tr>
<th>Area</th>
<th>What to do</th>
</tr>
</thead>
<tbody>
<tr>
<td>REST API</td>
<td><strong>turn on authentication</strong> (none by default!): Basic (<code>HttpBasicAuthenticationFilter</code>), OAuth2/JWT through Spring Security, or a gateway</td>
</tr>
<tr>
<td>Authorizations</td>
<td><code>authorization.enabled: true</code>, minimal permissions for groups</td>
</tr>
<tr>
<td>Webapps</td>
<td>the CSRF prevention filter (on by default), security headers (<code>camunda.bpm.webapp.header-security</code>: CSP, HSTS, X-Content-Type-Options), session cookie attributes (Secure, SameSite)</td>
</tr>
<tr>
<td>Login</td>
<td>limits on failed logins (<code>loginMaxAttempts</code>, delays), a password policy (<code>enablePasswordPolicy</code>)</td>
</tr>
<tr>
<td>Deserialisation</td>
<td><code>javaSerializationFormatEnabled: false</code> (the default)</td>
</tr>
<tr>
<td>Scripts</td>
<td>restricting script languages, no way for untrusted users to deploy</td>
</tr>
<tr>
<td>XML</td>
<td>protection against XXE (<code>enableXxeProcessing=false</code>, the default)</td>
</tr>
<tr>
<td>Admin</td>
<td>a strong <code>admin-user</code> password, restricting the <code>camunda-admin</code> group</td>
</tr>
<tr>
<td>Network</td>
<td>Cockpit/Admin only from the internal network / VPN</td>
</tr>
<tr>
<td>Versions</td>
<td>current patches; after the CE end of life there are no security fixes for CE</td>
</tr>
</tbody>
</table>
"""),
("Logging and metrics", r"""
<p><strong>Logging</strong> uses SLF4J; the engine's categories let you turn on DEBUG selectively:</p>
<table>
<thead>
<tr>
<th>Logger</th>
<th>What it shows</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>org.camunda.bpm.engine.context</code></td>
<td>exceptions in commands (delegate errors end up here)</td>
</tr>
<tr>
<td><code>org.camunda.bpm.engine.jobexecutor</code></td>
<td>job acquisition and execution</td>
</tr>
<tr>
<td><code>org.camunda.bpm.engine.persistence</code></td>
<td>flush, optimistic locking</td>
</tr>
<tr>
<td><code>org.camunda.bpm.engine.impl.persistence.entity</code></td>
<td><strong>SQL</strong> (at DEBUG)</td>
</tr>
<tr>
<td><code>org.camunda.bpm.engine.bpmn.behavior</code></td>
<td>the behaviour of BPMN elements</td>
</tr>
<tr>
<td><code>org.camunda.bpm.engine.cmd</code></td>
<td>commands</td>
</tr>
<tr>
<td><code>org.camunda.bpm.engine.rest.exception</code></td>
<td>REST exceptions</td>
</tr>
</tbody>
</table>
<p>Messages carry <code>ENGINE-xxxxx</code> codes (e.g. groups for the job executor, persistence, BPMN behaviour), which are easy to search for in ELK.</p>
<p><strong>MDC context</strong>: the engine can put <code>processInstanceId</code>, <code>processDefinitionKey</code>, <code>activityId</code>, <code>businessKey</code>, <code>tenantId</code> etc. into the MDC (the <code>loggingContext*</code> configuration), so delegate logs can be filtered by instance.</p>
<p><strong>Engine metrics</strong> (<code>ACT_RU_METER_LOG</code>, <code>managementService.createMetricsQuery()</code>): among others <code>activity-instance-start</code>, <code>job-successful</code>, <code>job-failed</code>, <code>job-acquisition-attempt</code>, <code>job-acquired-success</code>, <code>executed-decision-elements</code>, <code>root-process-instance-start</code>. Some of them are also used for EE licence accounting.</p>
<p><strong>Monitoring in practice</strong>: Prometheus/Grafana through Actuator plus your own gauges (number of incidents, jobs with retries=0, overdue jobs with <code>DUEDATE_ &lt; now</code>, the age of the oldest job, instances per version) or community exporters. Alerts: a growing number of incidents, a growing job queue, no acquisition (the Job Executor has stopped), the history cleanup duration.</p>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>Installation is Camunda's Helm chart (Zeebe brokers + gateway, Operate, Tasklist, Optimize, Identity, Connectors, Elasticsearch/OpenSearch or an RDBMS; since 8.8 some components are combined into the Orchestration Cluster) or SaaS. Monitoring: built-in Prometheus metrics from the brokers (backpressure, latency, partitions) and Grafana dashboards from Camunda. Much more infrastructure than C7, which is a common argument of teams that stay on C7.</p></aside>
"""),
],
quiz=[
("Where in Camunda Run do you add a JDBC driver for Oracle?", ["In resources/", "In configuration/userlib/", "In start.sh", "In the database"], 1, "userlib is the folder for extra JARs: drivers, engine plugins."),
("During a rolling update on Kubernetes, the old pods start creating \"Unknown property used in expression\" incidents. What is happening?", ["The new model version (deployed by a new pod) refers to beans that the old pods do not have, and the old pods pick up its jobs", "The database did not update the schema", "The webapps have no sticky sessions", "The connection pool ran out"], 0, "Nodes share jobs. Mixed code versions in a cluster require backward compatibility or restricting who executes jobs of the new version."),
("Which logger do you set to DEBUG to see the engine's SQL?", ["org.camunda.bpm.engine.cmd", "org.camunda.bpm.engine.impl.persistence.entity", "org.camunda.bpm.webapp", "org.springframework.jdbc"], 1, "The MyBatis mappers of the engine entities log SQL in this category."),
("Which metric/indicator shows fastest that the Job Executor has stopped working?", ["The number of deployments", "A growing number of jobs with DUEDATE_ in the past (overdue) and no acquisition", "The number of users", "The size of ACT_RE_PROCDEF"], 1, "Overdue jobs and a drop in job-acquired-success are the typical \"Job Executor has stopped\" alert."),
("Why were Cockpit/Admin often exposed only on the internal network?", ["Because they do not work over HTTPS", "Because they are administrative tools with wide powers (instance modification, variables, users), so a smaller attack surface helps", "Because they require a licence", "Because they are slow"], 1, "The C7 webapps allow high-impact operations. Restricting network access is a standard layer of defence."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm16_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
