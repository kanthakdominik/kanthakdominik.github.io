import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm14_code.py'))
code = C['code']

M = dict(
n=14, t="Spring Boot and the app engine", short="Spring Boot", track="Integrations",
intro="Flowable embedded in a Spring Boot application: starters and settings, several engines in one application and a shared transaction, auto-deployment and how changing one file bumps the versions of every process, the app engine, your own source of users and groups instead of the IDM tables, and the Actuator.",
lessons=[
("Starters and settings", r"""
<p>Flowable ships Spring Boot starters in two sizes. The full starter runs every engine, and the partial starters run only one of them together with what that engine needs. Earlier modules used the full one, because the course touches every engine. In an application that only has processes, a smaller starter means fewer tables, fewer threads and a faster start.</p>
<table>
<thead><tr><th>Starter</th><th>What it runs</th></tr></thead>
<tbody>
<tr><td><code>flowable-spring-boot-starter</code></td><td>All engines: processes, cases, decisions, events, apps, IDM</td></tr>
<tr><td><code>flowable-spring-boot-starter-process</code></td><td>The process engine (with the IDM and event registry it uses)</td></tr>
<tr><td><code>flowable-spring-boot-starter-cmmn</code></td><td>The case engine</td></tr>
<tr><td><code>flowable-spring-boot-starter-dmn</code></td><td>The decision engine</td></tr>
<tr><td><code>flowable-spring-boot-starter-app</code></td><td>The app engine with the engines it manages</td></tr>
<tr><td><code>flowable-spring-boot-starter-rest</code></td><td>Everything above plus the REST APIs from module 13</td></tr>
</tbody>
</table>
<p>Settings use the <code>flowable.</code> prefix, and settings of a specific engine add its name, for example <code>flowable.cmmn.</code>. The most important ones in one file:</p>
""" + code('yaml', C['YAML']) + r"""
<table>
<thead><tr><th>Setting</th><th>Default</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td><code>database-schema-update</code></td><td><code>true</code></td><td>The engine creates and updates its tables at start. Module 18 comes back to this for production.</td></tr>
<tr><td><code>history-level</code></td><td><code>audit</code></td><td>How much history to store. Module 16 shows the differences.</td></tr>
<tr><td><code>process-definition-location-prefix</code></td><td><code>classpath*:/processes/</code></td><td>Where to take processes for auto-deployment from. The other engines use <code>cases/</code>, <code>dmn/</code>, <code>eventregistry/</code>, <code>apps/</code>.</td></tr>
<tr><td><code>check-process-definitions</code></td><td><code>true</code></td><td>Whether to deploy processes at start at all.</td></tr>
<tr><td><code>flowable.&lt;engine&gt;.enabled</code></td><td><code>true</code></td><td>Turns off a whole engine, its tables and threads.</td></tr>
<tr><td><code>async-executor-activate</code></td><td><code>true</code></td><td>Whether this node runs asynchronous jobs and timers.</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>Same idea, different defaults</b></div><p>The Camunda 7 starter has similar settings under the <code>camunda.bpm.</code> prefix, but its default history level is <code>full</code>. When moving an application, check that reports and history queries do not assume data that Flowable does not store at <code>audit</code>.</p></aside>
"""),
("Several engines in one application", r"""
<p>The full starter creates six engines. Each is a separate Spring bean with its own services, but all of them share one data source and one transaction manager. The process and case engines also have separate job executors, so the logs and a thread dump show two pools. After turning off the engines the application does not use, fewer than half of the tables remain in the database:</p>
""" + code('text', C['ENGINES']) + r"""
<h4>A shared transaction</h4>
<p>Calls to Flowable services join the Spring transaction if one is open. A process start in a <code>@Transactional</code> method is rolled back together with everything else when the method throws. In the test, an exception thrown after the start left zero instances in the database. This is one of the biggest benefits of an embedded engine: saving an order and starting its process happen atomically, with no extra machinery.</p>
""" + code('java', C['TX']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>The transaction ends at an asynchronous boundary</b></div><p>Atomicity covers only the part of the process up to the first asynchronous element, user task or catch event. What happens after that is done by the job executor in separate transactions, as in module 8. An exception in your method rolls back the process start, but it does not undo work a job did a few seconds later.</p></aside>
<h4>Tuning the configuration</h4>
<p>Not everything can be set in the YAML file. For the rest there is a bean of type <code>EngineConfigurationConfigurer</code> typed with a specific engine's configuration. The starter calls it before building the engine, so you can change any configuration field. An example from the next lesson:</p>
""" + code('java', C['CONFIGURER']) + r"""
"""),
("Auto-deployment and versions", r"""
<p>On every start the starter collects the files from the resource folders and deploys them as one deployment named <code>SpringBootAutoDeployment</code>. The engine compares the new deployment with the last one of the same name and creates a new one only if something changed. A test with two processes and successive restarts of the application showed what this means in practice:</p>
""" + code('text', C['DEPLOY_LOG']) + r"""
<ol>
<li>A restart without changes creates no new versions. That is how it should be, and how it is.</li>
<li>Changing one file creates a new deployment with all files, so every process gets a new version, including the one nobody touched. The version history of <code>refund</code> shows a version 2 identical to version 1.</li>
<li>The <code>single-resource</code> mode deploys each file separately. Only the changed process gets a new version. Switching the mode bumps every version once, because the deployment names change.</li>
</ol>
<p>The default gets in the way when process versions mean something: instance migration in module 17, reports by version, comparisons. The mode is set through the <code>EngineConfigurationConfigurer</code> from the previous lesson, because the settings file does not have it.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>A version is a deployment, not a change in the file</b></div><p>A process version number says how many times the definition was deployed, not how many times it was changed. If you need your own business version in a process, add it as an attribute or in the name, and do not infer changes from the number alone.</p></aside>
<h4>Several nodes at once</h4>
<p>When several instances of the application start at the same time on the same database, each one tries to deploy the resources. The settings <code>flowable.auto-deployment.use-lock</code> (off by default) and <code>lock-wait-time</code> exist for this: a node takes a lock in the database, deploys and releases it, and the others wait. In production with several nodes, turn it on, or deploy models in a separate pipeline step instead of at application start.</p>
"""),
("The app engine", r"""
<p>The app engine groups models into one unit. An app definition is a small JSON file with a key and a name, packed together with processes, cases and decisions in a <code>.zip</code> or <code>.bar</code> archive. The starter deploys archives from the <code>apps/</code> folder.</p>
""" + code('json', C['APP_JSON']) + code('text', C['APP_ZIP']) + r"""
<p>Deploying it creates an app deployment and child deployments in the process and case engines. Each of them points to the app deployment as its parent:</p>
""" + code('text', C['APP_LOG']) + r"""
<p>This lets you find the models of one app together, whichever engine they live in:</p>
""" + code('java', C['APP_QUERY']) + r"""
<table>
<thead><tr><th>When it helps</th><th>When it is unnecessary</th></tr></thead>
<tbody>
<tr><td>Several teams or domains in one engine, each with its own set of models</td><td>One Spring Boot application with a few processes in <code>processes/</code></td></tr>
<tr><td>Models that must be deployed together, for example a case and the processes it calls</td><td>Models deployed independently, each at its own pace</td></tr>
<tr><td>Tools that show users a list of apps (this is how Flowable's commercial products work)</td><td>No user interface that uses the grouping</td></tr>
</tbody>
</table>
<p>The app engine does not change execution. A process from an archive runs the same as a process deployed on its own, and versioning behaves as in the previous lesson: a change to one model in the archive gives a new deployment of the whole app.</p>
"""),
("Your own source of users and groups", r"""
<p>In module 7, a query for a candidate's tasks looked up the user's groups in the IDM engine tables. In a real company users and groups live in LDAP, Keycloak or an HR system, and copying them into Flowable's tables soon drifts apart. There are three ways out, and the choice depends on how much code uses groups.</p>
<h4>Turning IDM off</h4>
<p>The simplest is to turn the IDM engine off. Tasks, processes and assignments keep working, because candidates are just text in the identity link table. What stops working is anything that looks up a user's groups:</p>
""" + code('text', C['IDM_OFF']) + r"""
<p>The query does not report an error, it returns zero, so the change is easy to miss. The application then has to pass the groups in the query itself. The groups are usually already in the Spring Security context:</p>
""" + code('java', C['GROUPS_IN']) + r"""
<p>In the test with IDM off, this query found the task with <code>candidateGroups="sales"</code> for Anna and not for Piotr. It is a good way when one application uses the tasks and already knows the logged-in user.</p>
<h4>Your own identity service</h4>
<p>If groups must work everywhere, including REST queries and code you do not control, replace the IDM engine's identity service. A candidate task query asks it for the user's groups with <code>createGroupQuery().groupMember(...)</code>, so it is enough for that one query to return the groups from the company directory:</p>
""" + code('java', C['DIRECTORY']) + code('java', C['DIRECTORY_CFG']) + code('text', C['DIRECTORY_LOG']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>The directory is asked on every query</b></div><p>In the test, a single task search called the group query twice. The engine keeps no result, so the directory gets traffic proportional to how often task lists are refreshed. With LDAP or a remote API, add a cache with a short lifetime. Flowable also has a ready LDAP integration (settings <code>flowable.idm.ldap.*</code>) that works the same way.</p></aside>
<h4>Spring Security and the engine user</h4>
<p>When the application has Spring Security, the starter connects its context to the engine. The id of the logged-in user goes wherever the engine records an author, for example the instance's <code>startUserId</code>:</p>
""" + code('java', C['SEC']) + r"""
"""),
("The Actuator", r"""
<p>The starter adds two things to Spring Boot Actuator: the Flowable version in the <code>info</code> endpoint and its own <code>flowable</code> endpoint with process engine statistics. It has to be exposed explicitly, like every endpoint except <code>health</code>:</p>
""" + code('yaml', C['ACT_YAML']) + code('text', C['ACT_OUT']) + r"""
<p>The endpoint computes its data with database queries on every call and returns lists with an entry for every version of every definition. With a few hundred versions the response gets long and the queries costly, so do not poll it every few seconds from a monitoring system.</p>
<table>
<thead><tr><th>For what</th><th>What to use</th></tr></thead>
<tbody>
<tr><td>Is the application alive and does it have its database</td><td><code>/actuator/health</code></td></tr>
<tr><td>Which Flowable and database schema version</td><td><code>/actuator/info</code></td></tr>
<tr><td>A quick look at deployed definitions and instance counts</td><td><code>/actuator/flowable</code></td></tr>
<tr><td>Metrics over time, alerts on dead letter jobs</td><td>Your own Micrometer gauges, shown in module 18</td></tr>
</tbody>
</table>
<p>Remember the security lesson from module 13. Endpoints such as <code>env</code>, <code>beans</code> or <code>threaddump</code> reveal secrets and the structure of the application. Expose only what monitoring uses, and protect the Actuator like the rest of the API.</p>
"""),
],
quiz=[
("Which starter fits an application that has only BPMN processes?", ["flowable-spring-boot-starter", "flowable-spring-boot-starter-process", "flowable-spring-boot-starter-rest", "flowable-spring-boot-starter-app"], 1, "Fewer engines mean fewer tables and threads."),
("What happened to a process instance when a transactional method threw after starting it?", ["It stayed in the database", "It was rolled back with the transaction", "It went to the dead letter jobs", "It was suspended"], 1, "The engine joins the Spring transaction."),
("What happens by default after changing one of two BPMN files and restarting?", ["A new version of the changed process only", "A new version of both processes", "No new versions", "A deployment error"], 1, "All files go into one new deployment."),
("How do you make only the changed process get a new version?", ["flowable.deployment-name", "The single-resource mode set through EngineConfigurationConfigurer", "check-process-definitions=false", "You cannot"], 1, "Each file is then a separate deployment."),
("How are the models from an app archive linked?", ["They are not", "Their deployments have the app deployment as their parent", "They share a key", "They are in one table"], 1, "A parentDeploymentId query finds them together."),
("What does taskCandidateUser return with IDM off, when a task only has a candidate group?", ["An exception", "Zero tasks, no error", "All tasks", "The task, because the group is in the table"], 1, "The engine does not know the user's groups, so nothing matches."),
("Where do you plug in groups from the company directory so they work in every query?", ["In the process engine's CandidateManager", "In the IDM identity service, through createGroupQuery", "In the process definition", "In the Actuator"], 1, "A task query asks the IDM service for the user's groups; in the test replacing CandidateManager changed nothing."),
],
)
