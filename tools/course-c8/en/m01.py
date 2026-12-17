M = dict(
n=1, t="Why Camunda 8", short="Why Camunda 8", track="Foundations",
intro="Where Camunda 8 came from, how it differs from the previous version, which components make up the platform in 8.10 and how it is released. This module gives you the map that every later module refers back to.",
lessons=[
("From a library to a platform", r"""
<p>Camunda 7 was a Java library. The engine ran in the same process as the application, and it kept all of its state, meaning instances, variables, tasks and history, in a relational database. That model is easy to understand and very convenient at small scale: business code and the engine share a transaction, and an exception rolls everything back at once. It does have a hard ceiling, though. All engine nodes share one database, so the database decides the throughput, and every additional process instance means more rows in the same tables.</p>
<p><strong>Camunda 8</strong> turns this arrangement around. The engine is <strong>Zeebe</strong>, a separate, distributed system that the application talks to over the network. Zeebe does not keep its state in a relational database but in an <em>event log</em>: every change is appended to the end of the log, and the log is split into partitions and replicated between nodes. As a result the engine scales horizontally, by adding nodes and partitions, and the failure of one node does not stop your processes.</p>
<p>This change has consequences that run through the whole course:</p>
<ul>
<li><strong>Code does not run inside the engine.</strong> Service tasks are handled by <em>job workers</em>, which is code in your application that fetches work from the engine and reports the result.</li>
<li><strong>There is no shared transaction.</strong> Writing to your database and completing a task in the engine are two separate steps, so your code has to cope with repeats.</li>
<li><strong>Reading is separated from writing.</strong> The engine executes processes, while the data for searching and for the web applications goes to a separate store with a small delay.</li>
<li><strong>One expression language.</strong> Conditions, mappings and dynamic properties are written in FEEL, not in JUEL.</li>
</ul>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>Same notation, different engine</b></div><p>BPMN models look similar in both versions and most elements carry over unchanged. The difference lies underneath the model: in C7 a delegate runs in the engine's thread, while in C8 the engine only creates a job and waits until someone completes it. If you understand this at the start, you avoid most misunderstandings during the switch.</p></aside>
<p>The first version of Camunda 8, 8.0, came out in April 2022. Since then the platform has grown a lot: connectors, a REST API, forms, AI agents, relational databases as a data store and new modelling tools have been added. This course describes the state of version 8.10, released in October 2026.</p>
"""),
("What makes up the platform in 8.10", r"""
<p>Camunda 8 is not a single program but several components that together form a platform. It is worth learning their names right away, because they appear in the documentation, in Helm charts and in error messages.</p>
<table>
<thead><tr><th>Component</th><th>What it is for</th></tr></thead>
<tbody>
<tr><td><strong>Orchestration Cluster</strong></td><td>The core of the platform, shipped as a single application since 8.8: the Zeebe engine, Operate, Tasklist, Admin and the REST API.</td></tr>
<tr><td>Zeebe</td><td>The engine that runs BPMN processes and DMN decisions.</td></tr>
<tr><td>Operate</td><td>A view of process instances, incidents and repairs.</td></tr>
<tr><td>Tasklist</td><td>The task list for people, with forms.</td></tr>
<tr><td>Admin</td><td>Users, groups, roles, tenants and permissions inside the cluster.</td></tr>
<tr><td><strong>Camunda Hub</strong></td><td>Since 8.10 the browser-based place for modelling, collaboration, testing and managing environments; it replaced Web Modeler and Console.</td></tr>
<tr><td>Desktop Modeler</td><td>A free desktop application for BPMN, DMN and forms.</td></tr>
<tr><td>Connectors</td><td>A separate runtime for ready-made integrations such as REST, Kafka or e-mail.</td></tr>
<tr><td>Optimize</td><td>Reports, dashboards and process analysis.</td></tr>
<tr><td>Management Identity</td><td>Identity and access for components outside the cluster, such as Hub and Optimize.</td></tr>
</tbody>
</table>
<p>With this many components it is easy to get lost, so a simple split helps. <strong>Inside the cluster</strong> is everything needed for processes to run and for people to work on them. <strong>Around the cluster</strong> are the tools for design (Hub, Modeler), integration (connectors) and analysis (Optimize). The cluster can run without them; they make no sense without the cluster.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Old names in old material</b></div><p>In articles from before 8.8, Operate, Tasklist and Identity appear as separate applications with separate APIs, and browser modelling is called Web Modeler. The ideas are often still true, but the names, Docker images and API paths have changed. For every example you find, check which version it is about.</p></aside>
"""),
("SaaS or Self-Managed", r"""
<p>You can use Camunda 8 in two ways. In the <strong>SaaS</strong> model Camunda runs the clusters: you create them in Hub and get addresses and credentials, while upgrades, backups and scaling are the provider's job. In the <strong>Self-Managed</strong> model you run the platform on your own infrastructure, usually on Kubernetes with the official Helm chart, and you are responsible for operating it.</p>
<table>
<thead><tr><th>Question</th><th>SaaS</th><th>Self-Managed</th></tr></thead>
<tbody>
<tr><td>Who operates the cluster?</td><td>Camunda</td><td>Your team</td></tr>
<tr><td>Where is the data?</td><td>In the cloud region chosen when the cluster is created</td><td>Wherever you put it</td></tr>
<tr><td>When does it fit?</td><td>When a quick start matters and there is no platform team</td><td>When legal, network or cost requirements favour your own infrastructure</td></tr>
<tr><td>Licence for production</td><td>Subscription</td><td>Enterprise licence since version 8.6</td></tr>
</tbody>
</table>
<p>You do not need a licence for learning and local development: Self-Managed runs on your own machine at no cost. The enterprise licence is only required for production use.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The licence is an architectural decision</b></div><p>Teams who know Camunda 7 Community Edition often assume that Camunda 8 is also "free in production". Since 8.6 it is not. Check the licence terms at the start of the project, not a week before go-live.</p></aside>
<p>In this course the examples run locally, in the Self-Managed model. Everything you learn about modelling, workers and the API works the same way in SaaS; what differs is the addresses, the way you authenticate and who is responsible for operations.</p>
"""),
("How Camunda 8 is released", r"""
<p>Camunda 8 has a fixed rhythm: a new minor version comes out every six months, in April and in October. Each version is maintained for 18 months, so at any moment three consecutive versions are supported.</p>
<table>
<thead><tr><th>Version</th><th>Released</th><th>Maintained until</th></tr></thead>
<tbody>
<tr><td>8.8</td><td>October 2025</td><td>April 2027</td></tr>
<tr><td>8.9</td><td>April 2026</td><td>October 2027</td></tr>
<tr><td>8.10</td><td>October 2026</td><td>April 2028</td></tr>
</tbody>
</table>
<p>Self-Managed is upgraded <strong>one minor version at a time</strong>: from 8.8 to 8.9, then from 8.9 to 8.10. Skipping a version is not supported, because each upgrade may migrate data in the store and change the configuration. Patch versions such as 8.10.1 or 8.10.2 contain fixes and are worth installing as they come.</p>
<p>A few versions brought changes worth knowing, because they explain what the platform looks like today:</p>
<ul>
<li><strong>8.6</strong>: execution listeners, version tags, the first REST API of the cluster, Camunda 8 Run and the new Self-Managed licence.</li>
<li><strong>8.7</strong>: ad-hoc sub-processes, which later became the basis for AI agents.</li>
<li><strong>8.8</strong>: the Orchestration Cluster as a single application, REST as the default protocol, CamundaClient instead of ZeebeClient.</li>
<li><strong>8.9</strong>: relational databases as secondary storage, an audit log, conditional events.</li>
<li><strong>8.10</strong>: Camunda Hub, Business ID, suspending instances, native AI agent templates, removal of ZeebeClient and Zeebe Process Test.</li>
</ul>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Plan upgrades like a sprint, not like an outage</b></div><p>The six-month rhythm means that a two-year project will go through at least three upgrades. Teams that put them in the calendar and rehearse them on a test environment get through them in a few days. Teams that postpone them until support ends later make several jumps at once, under pressure.</p></aside>
"""),
("How to use this course", r"""
<p>The course has 26 modules arranged in six tracks. The first three modules lay the foundation and are worth taking in order. After that you can choose: someone who models processes will get the most from modules 4–8 and 13–17, a developer from 9–12, 19 and 20, and the person responsible for the platform from 18 and 21–24.</p>
<p>Lessons contain four kinds of frames:</p>
<ul>
<li><strong>In Camunda 7</strong> shows how the same thing worked in the previous version. If you do not know it, you can skip these.</li>
<li><strong>Tip</strong> is practical advice that saves time.</li>
<li><strong>Watch out</strong> warns about a trap that is easy to fall into.</li>
<li><strong>From a real project</strong> describes a situation from actual implementations.</li>
</ul>
<p>Every module ends with a quiz. You pass it with at least 70% correct answers, and your progress is saved in this browser. Code examples are in Java with Spring Boot, because that is the most common stack in Camunda projects, but the ideas carry over to other languages.</p>
<p><strong>What you need:</strong> Java 17 or newer, Maven or Gradle, Docker (useful for tests and for Docker Compose) and Desktop Modeler. A SaaS account is not required.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The course and the knowledge base complement each other</b></div><p>The course leads you step by step and checks your understanding with quizzes. The knowledge base on the same site is the reference: when at work you need to check a detail quickly, such as a REST API path or an incident type, look there, in the Camunda 8 chapters and the cheat sheets.</p></aside>
"""),
],
quiz=[
("Where does Zeebe keep the primary state of process instances?", ["In a relational database shared by the nodes", "In a replicated event log split into partitions", "In the memory of the application that started the process", "In Elasticsearch"], 1, "The primary state is an append-only log on each partition, replicated between brokers. Elasticsearch, OpenSearch or a relational database is secondary storage for reading."),
("What does the lack of a shared transaction between a worker and the engine mean?", ["That workers cannot use a database", "That writing to your database and completing the job are two separate steps, so the code must tolerate repeats", "That the engine does not guarantee the task will run", "That every task has to be marked as asynchronous"], 1, "Completing the job may fail after your transaction has already committed. The engine will then retry the job, which is why workers should be idempotent."),
("Which component replaces Web Modeler and Console since 8.10?", ["Desktop Modeler", "Admin", "Camunda Hub", "Management Identity"], 2, "Camunda Hub combines browser modelling, collaboration and environment management."),
("What do you need to use Camunda 8 Self-Managed in production (since 8.6)?", ["Nothing, Self-Managed is free in production too", "An enterprise licence", "A SaaS account", "Consent to send telemetry"], 1, "No licence is needed for learning and local development, but production use of Self-Managed requires an enterprise licence since 8.6."),
("How do you upgrade Self-Managed from 8.8 to 8.10?", ["Directly, in one step", "Through 8.9: one minor version at a time", "Only by reinstalling with a data export", "It always requires Camunda support"], 1, "The supported path is one minor version at a time, because each upgrade may migrate data and configuration."),
("How long is each minor version of Camunda 8 maintained?", ["6 months", "12 months", "18 months", "36 months"], 2, "Versions come out every six months and each is maintained for 18 months, so three versions are supported at the same time."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm01_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
