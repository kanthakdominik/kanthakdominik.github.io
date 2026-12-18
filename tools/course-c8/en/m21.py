M = dict(
n=21, t="Identity, authorizations and multi-tenancy", short="Identity and tenants", track="Operations and quality",
intro="Who logs in to Camunda 8 and how the engine knows what they are allowed to do: two identity layers, OIDC, authorizations on resources, machine clients, logical and physical tenants, and connector secrets.",
lessons=[
("Two identity layers", r"""
<p>In Camunda 8 identity is split into two parts, and that is the first thing that confuses people coming from C7. The orchestration cluster (Zeebe, Operate, Tasklist and API v2 in one application) has its own identity and authorization management, built into the cluster. The management components, Web Modeler, Console and Optimize, use a separate application, Management Identity, which usually runs on Keycloak or an external OIDC provider.</p>
<table>
<thead><tr><th>Layer</th><th>What it covers</th><th>Where it is managed</th></tr></thead>
<tbody>
<tr><td>Orchestration cluster identity</td><td>users, groups, roles, machine clients and authorizations on processes, tasks, decisions</td><td>in the cluster's administration interface and through API v2</td></tr>
<tr><td>Management Identity</td><td>access to Web Modeler, Console and Optimize</td><td>in a separate application, with Keycloak or an external OIDC provider</td></tr>
</tbody>
</table>
<p>In practice this means permissions to start processes and work on tasks are defined close to the engine, not in an external application. It makes sense: the decision "may this user complete this task" is taken in the same place where the task lives, so there is no delay and no drift between two systems.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>One database, one service</b></div><p>In C7 users, groups and authorizations lived in the same database as the processes, and <code>IdentityService</code> and <code>AuthorizationService</code> were part of the engine. LDAP integration was done with a plugin. In C8 the role of LDAP is usually taken by an OIDC provider, and authorizations live in the cluster.</p></aside>
"""),
("Authentication: basic and OIDC", r"""
<p>The orchestration cluster supports two ways of logging in. Basic authentication (username and password stored in the cluster) is enough locally and in simple test environments. In shared and production environments you use OIDC: the cluster trusts tokens issued by an external identity provider, for example Keycloak, Microsoft Entra ID or Okta.</p>
<p>With OIDC you have to decide how the information in the token turns into permissions in the cluster. Mapping rules do this: a rule says, for example, "if the token contains the group <code>claims-team</code>, assign the role <code>claims-handler</code>". This way nobody creates accounts by hand, and an employee leaving the company (being removed from the identity provider) loses access immediately.</p>
<p>Applications that connect to the cluster (workers, services calling the API) log in as machine clients through the client credentials flow. The Spring Boot starter then needs the token issuer address, the client id and the secret:</p>
<pre><code class="language-yaml">camunda:
  client:
    mode: self-managed
    auth:
      method: oidc
      client-id: order-workers
      client-secret: ${ORDER_WORKERS_SECRET}
      token-url: https://login.example.com/realms/camunda/protocol/openid-connect/token
</code></pre>
<p>Check the property names in the starter documentation for your version, because they have changed between releases. The principle stays the same: the client secret comes from an environment variable or a secrets manager, never from the repository.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>One client per application</b></div><p>Do not give all applications one client with full permissions. A separate client per application lets you grant it only the permissions it needs, and the logs show straight away who did what.</p></aside>
"""),
("Authorizations on resources", r"""
<p>When authorizations are enabled, every operation in the cluster is checked: does this user or client have the permission for this action on this resource? An authorization has three parts: who it is granted to (a user, group, role, client or mapping rule), on which resource (for example a process definition with a given id, or all definitions) and which permissions it gives (for example creating instances, reading instances, updating tasks).</p>
<table>
<thead><tr><th>Who</th><th>Resource</th><th>Permission</th><th>Why</th></tr></thead>
<tbody>
<tr><td>client <code>shop-backend</code></td><td>process definition <code>order</code></td><td>create instances</td><td>the shop may only start orders</td></tr>
<tr><td>client <code>order-workers</code></td><td>process definition <code>order</code></td><td>update instances (including handling jobs)</td><td>the workers complete this process's tasks</td></tr>
<tr><td>role <code>claims-handler</code></td><td>process definition <code>claim</code></td><td>read and update user tasks</td><td>the claims team sees and works on its tasks</td></tr>
<tr><td>role <code>support</code></td><td>all definitions</td><td>read instances</td><td>support sees the state but changes nothing</td></tr>
</tbody>
</table>
<p>The exact names of resource types and permissions are in the authorization documentation for your version. More important is the way of thinking: design roles around the work people do, not around tools, and start with the smallest set of permissions.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Enabled authorizations change search results</b></div><p>Once authorizations are enabled, searching through the API returns only what the caller is allowed to see. An empty list does not always mean "no data"; it can mean "no permission". This is a common cause of surprise at the first deployment to an environment with OIDC.</p></aside>
"""),
("Logical multi-tenancy", r"""
<p>Multi-tenancy lets you keep the processes and data of several parties (departments, customers, brands) in one cluster so that they cannot see each other. The most common form is logical: every resource has a tenant identifier, and users and clients are assigned to the tenants they may access.</p>
<p>The tenant appears in three places. When you deploy a model, you specify which tenant the definition goes to. When you start an instance, publish a message or evaluate a decision, you pass the tenant. A worker declares which tenants it wants to fetch jobs from:</p>
<pre><code class="language-java">client.newCreateInstanceCommand()
    .bpmnProcessId("order")
    .latestVersion()
    .tenantId("brand-north")
    .variables(Map.of("orderId", "A-17"))
    .send().join();
</code></pre>
<pre><code class="language-yaml">camunda:
  client:
    worker:
      defaults:
        tenant-ids: [brand-north, brand-south]
</code></pre>
<p>A message published in one tenant will not correlate with an instance in another, and a worker not assigned to a tenant will not see its jobs. This is a safe default, but also a source of "the message got lost" bugs when someone forgets to pass the tenant.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>The tenant as a parameter, not a constant</b></div><p>In a project for a group of several companies, the tenant was hard-coded in the workers' configuration. Adding a new company meant releasing all applications. After the change, the list of tenants came from the environment configuration, and a new company only needed a configuration change and authorizations.</p></aside>
"""),
("Physical tenants and choosing an isolation model", r"""
<p>A logical tenant separates data, but everyone shares the same brokers, partitions and resources. One noisy tenant can therefore slow the others down. When the requirements are stronger, for example regulations demand full separation of data, or customers have different availability requirements, you need physical isolation: separate engines for different tenants. In version 8.10 Camunda extended this model, and it is worth checking the details in that version's documentation, because this area changes quickly.</p>
<table>
<thead><tr><th>Question</th><th>Rather logical</th><th>Rather physical</th></tr></thead>
<tbody>
<tr><td>Is it enough that tenants cannot see each other's data?</td><td>yes</td><td>no, separation of infrastructure is required</td></tr>
<tr><td>Is the load of the tenants similar?</td><td>yes</td><td>no, one could starve the others</td></tr>
<tr><td>How many tenants are there?</td><td>many, with new ones added often</td><td>a few, rarely changing</td></tr>
<tr><td>Can upgrades be shared?</td><td>yes</td><td>no, different maintenance windows</td></tr>
</tbody>
</table>
<p>There is also a third, simplest option: a separate cluster for each customer. It costs the most, but it gives full independence and is easy to explain to an auditor.</p>
"""),
("Connector secrets", r"""
<p>Connectors need passwords, API keys and tokens. You never write them into the model directly; you refer to a secret instead: the connector field contains <code>{{secrets.CRM_API_KEY}}</code>, and since 8.10 the notation <code>camunda.secrets.CRM_API_KEY</code> works in expressions too. The connectors runtime substitutes the value at execution time, so it never reaches the model, the process variables or Operate.</p>
<p>Where the runtime gets the value from depends on the environment. In SaaS you add secrets in the cluster console. In Self-Managed they are by default environment variables of the connectors runtime, and 8.10 added integration with AWS Secrets Manager and GCP Secret Manager. For HashiCorp Vault and Azure Key Vault you currently need your own solution, for example syncing them into environment variables.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A secret in a process variable is no longer a secret</b></div><p>If a worker or an output mapping writes a token into a process variable, the token ends up in the event log, the exporter and Operate. Filter connector results with output mappings, and keep credentials in secrets only.</p></aside>
"""),
],
quiz=[
("Where are permissions to start processes and work on tasks defined in C8?", ["In Web Modeler", "In the orchestration cluster", "In Optimize", "In the BPMN file"], 1, "Authorizations on processes and tasks are part of the orchestration cluster."),
("What is Management Identity for?", ["Authorizing jobs", "Access to Web Modeler, Console and Optimize", "Encrypting variables", "Correlating messages"], 1, "It is a separate application for the management components."),
("How do workers log in to the cluster with OIDC?", ["With a user's username and password", "As machine clients through client credentials", "Without authentication", "With a certificate in the BPMN model"], 1, "Applications use the client credentials flow."),
("An API search returns an empty list after authorizations were enabled. What should you check first?", ["Whether the cluster is running", "Whether the caller has read permission on those resources", "Whether the model has DI", "The Java version"], 1, "Results are filtered by permissions."),
("A message published without a tenant did not correlate with an instance of the brand-north tenant. Why?", ["An engine bug", "Correlation works within a tenant", "Messages do not support tenants", "The TTL was too long"], 1, "The message must go to the same tenant as the instance."),
("When should you consider physical rather than logical isolation?", ["Always", "When separation of infrastructure is required or tenant loads differ a lot", "When there are very many tenants", "Never"], 1, "A logical tenant shares resources; a physical one separates them."),
("How do you safely use an API key in a connector?", ["Write it into the model", "Refer to a secret", "Pass it as a process variable", "Put it in the task description"], 1, "The connectors runtime substitutes the secret outside the model and the variables."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm21_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
