M = dict(
n=22, t="Deployment: SaaS and Self-Managed with Helm", short="Deployment", track="Operations and quality",
intro="How Camunda 8 gets onto environments: SaaS and Hub, Self-Managed on Kubernetes with Helm chart 15.x, topology modes, external databases after the removal of the Bitnami subcharts, the licence, and a checklist before the first production deployment.",
lessons=[
("SaaS or Self-Managed", r"""
<p>The first deployment decision is about who operates the platform. In SaaS Camunda runs the cluster for you: upgrades, backups, scaling and availability are the provider's job, and you manage projects, environments and access. In Self-Managed you run everything yourself, usually on Kubernetes, and you are responsible for each of these areas.</p>
<table>
<thead><tr><th>Criterion</th><th>SaaS</th><th>Self-Managed</th></tr></thead>
<tbody>
<tr><td>Who does upgrades and backups</td><td>Camunda</td><td>your team</td></tr>
<tr><td>Where the data is</td><td>in the region chosen when the cluster is created</td><td>wherever you set up the infrastructure</td></tr>
<tr><td>Access to internal systems</td><td>over the public network or private connections; the workers run on your side anyway</td><td>directly, within your network</td></tr>
<tr><td>Skills needed</td><td>modelling, programming, business operations</td><td>in addition Kubernetes, Elasticsearch or a database, monitoring</td></tr>
</tbody>
</table>
<p>In both models the workers are your applications and run on your infrastructure. This matters in conversations with the security department: in SaaS the engine does not connect to your systems; the workers connect to the engine and call the internal systems themselves.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>SaaS by default, unless there is a reason</b></div><p>If there are no hard requirements on data location or on working without internet access, SaaS usually comes out cheaper once you count the team's time. Choose Self-Managed deliberately, with people who will operate it.</p></aside>
"""),
("Hub: workspace, project, environment", r"""
<p>In 8.10 the SaaS console turned into Hub, and the names changed. A Workspace (formerly Project) groups a team's work. A Project (formerly Process application) is a set of models, forms and decisions deployed together. An Environment (formerly Cluster) is where you deploy to, for example dev, test and prod. Hub also has a catalog of reusable assets, a credentials manager and a version 2 API.</p>
<p>Older articles and forum answers use the old names. When reading material from before 8.10, keep this translation table in mind, because "create a new project" means something different today than it did a year ago.</p>
<table>
<thead><tr><th>Up to 8.9</th><th>Since 8.10</th></tr></thead>
<tbody>
<tr><td>Project</td><td>Workspace</td></tr>
<tr><td>Process application</td><td>Project</td></tr>
<tr><td>Cluster</td><td>Environment</td></tr>
</tbody>
</table>
"""),
("The Helm chart and topology modes", r"""
<p>Self-Managed on Kubernetes is installed with Camunda's official Helm chart. For 8.10 this is chart version 15.x. Helm 4 is recommended, and Helm 3 (from 3.10) is supported until 10 February 2027, so new installations are best done on Helm 4 right away.</p>
<p>New in 8.10 is the <code>global.topology.mode</code> setting, which says what this particular release should install:</p>
<table>
<thead><tr><th>Mode</th><th>What it installs</th><th>When</th></tr></thead>
<tbody>
<tr><td><code>combined</code></td><td>everything in one release</td><td>simpler environments, dev, test</td></tr>
<tr><td><code>orchestration</code></td><td>the orchestration cluster</td><td>production with separated layers</td></tr>
<tr><td><code>hub</code></td><td>the management components (Hub, Web Modeler)</td><td>one Hub for many clusters</td></tr>
<tr><td><code>optimize</code></td><td>Optimize</td><td>when analytics has its own life cycle</td></tr>
</tbody>
</table>
<p>Separating them lets you, for example, have one Hub for several orchestration clusters, or upgrade Optimize independently. In 8.10 the orchestration cluster is a single <code>camunda/camunda</code> image: the separate Zeebe, Operate and Tasklist images were removed. To migrate values files from older versions, Camunda provides the Helm Toolkit.</p>
<pre><code class="language-bash">helm repo add camunda https://helm.camunda.io
helm repo update
helm install camunda camunda/camunda-platform \
  --version 15.x.x \
  --namespace camunda --create-namespace \
  -f values-prod.yaml
</code></pre>
<p>Pin the exact chart version in your deployment configuration. "Latest" in a pipeline is a recipe for an unintended upgrade on a Friday afternoon.</p>
"""),
("Dependencies: database, search engine, Keycloak", r"""
<p>Up to 8.9 the chart could set up PostgreSQL, Elasticsearch and Keycloak as Bitnami subcharts. In 8.10 those subcharts were removed. This is not an obstacle but a signal: dependencies that hold production data should be operated like any other database in the company, not as a side effect of installing Camunda.</p>
<ul>
<li><strong>Secondary storage</strong> (search data for Operate, Tasklist and the API): Elasticsearch 8.19+ or 9.4+, OpenSearch 2.19+ or 3.6+, or since 8.9 a relational database. The simplest is a managed service from your cloud provider.</li>
<li><strong>PostgreSQL</strong> for Web Modeler and Management Identity: ideally a managed service with backups.</li>
<li><strong>Identity provider</strong>: Keycloak 26.x operated separately, or the company's OIDC provider.</li>
</ul>
<p>For development environments you still have the ready-made Docker Compose files and Camunda 8 Run, which set up the dependencies they need. In production there is no such shortcut, and that is a good thing.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>One database was enough</b></div><p>A C7 deployment was a Spring Boot application with the engine plus a relational database. C8 adds a cluster of brokers with their own disks, secondary storage and an identity provider. More parts mean more operational work, but also independent scaling of each of them.</p></aside>
"""),
("The licence and a checklist before production", r"""
<p>Self-Managed can be run without a licence for development and testing, but production use requires an Enterprise licence, and the licence key goes into the configuration. Components without a key show a notice that the licence is missing. Read the licence terms at the source, because they have changed several times.</p>
<p>Before the first production deployment, go through a checklist:</p>
<ol>
<li>The number of brokers, partitions and the replication factor are sized for the load and documented, because the partition count is not easy to change.</li>
<li>The brokers' disks are fast and durable, and their fill level is monitored.</li>
<li>Backups are configured and have been restored at least once in another environment.</li>
<li>Login goes through OIDC, authorizations are enabled, and clients have minimal permissions.</li>
<li>Secrets come from a secrets manager, not from values files in the repository.</li>
<li>Metrics and alerts work before the first traffic arrives.</li>
<li>The upgrade path is described and someone is responsible for it.</li>
</ol>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>A backup nobody restored</b></div><p>A team had backups configured from day one. At the first failure it turned out that the Zeebe and Elasticsearch backups were taken at different moments, and after the restore Operate showed instances the engine no longer knew. A trial restore before go-live would have revealed it in an hour.</p></aside>
"""),
],
quiz=[
("Who runs the workers in the SaaS model?", ["Camunda", "You, on your own infrastructure", "Nobody, they are built in", "The cloud provider"], 1, "Workers are always your applications."),
("What is the former console Cluster called in 8.10?", ["Workspace", "Project", "Environment", "Catalog"], 2, "Cluster was renamed Environment."),
("What does global.topology.mode in the 8.10 Helm chart determine?", ["The number of partitions", "Which parts of the platform a release installs", "The Java version", "The login mode"], 1, "The modes are combined, orchestration, hub and optimize."),
("Until when is Helm 3 supported with the chart for 8.10?", ["Without limit", "Until 10 February 2027", "Until the end of 2026", "It is not supported"], 1, "Helm 4 is recommended, Helm 3 until 10.02.2027."),
("What changed in 8.10 regarding dependency subcharts?", ["Kafka was added", "The Bitnami subcharts (PostgreSQL, Elasticsearch, Keycloak) were removed", "MongoDB was added", "Nothing"], 1, "Dependencies are now operated separately."),
("Which image runs the orchestration cluster in 8.10?", ["camunda/zeebe", "camunda/operate", "camunda/camunda", "camunda/tasklist"], 2, "The separate images were removed; one remains."),
("What does production use of Self-Managed require?", ["Nothing", "An Enterprise licence", "A SaaS account", "Kubernetes 2.0"], 1, "Production requires a licence key."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm22_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
