M = dict(
n=1, t="What Flowable is", short="What Flowable is", track="Foundations",
intro="Where Flowable came from, how the open source edition differs from the commercial platform, what releases 7 and 8 changed and where Flowable stands next to Camunda 7 and 8. This module gives you the map that all the following ones refer to.",
lessons=[
("From Activiti to Flowable", r"""
<p>The story of Flowable starts a few years before Flowable itself, in the <strong>Activiti</strong> project. In May 2010 Alfresco, a company known for its document management system, announced a new process engine under the Apache licence. It was led by Tom Baeyens and Joram Barrez, who had earlier built jBPM at JBoss. From the start Activiti was meant to be a lightweight Java library: the engine ran inside the same application as the business code, kept its state in a relational database and executed models written in BPMN 2.0, which was just becoming the standard.</p>
<p>That single project gave rise to the two engines that dominate the Java world today. In March 2013 the Camunda team, which had been developing Activiti together with Alfresco, made its own fork and called it Camunda BPM; it later became Camunda 7. Three years later, in October 2016, the two lead developers of Activiti, Joram Barrez and Tijs Rademakers, left Alfresco. They wrote plainly that talks about the direction of the project had not led to an agreement and that a fork was the only way to keep developing their ideas. That is how <strong>Flowable</strong> was born.</p>
<table>
<thead><tr><th>Date</th><th>Event</th></tr></thead>
<tbody>
<tr><td>May 2010</td><td>Alfresco announces Activiti</td></tr>
<tr><td>March 2013</td><td>Camunda forks it, the start of Camunda BPM (later Camunda 7)</td></tr>
<tr><td>October 2016</td><td>The Flowable fork; first version 5.22.0, based on Activiti 5.21</td></tr>
<tr><td>February 2017</td><td>Flowable 6.0 with a rewritten process execution core</td></tr>
<tr><td>October 2017</td><td>Flowable 6.2.0 with the first CMMN engine</td></tr>
<tr><td>October 2020</td><td>Flowable 6.6.0: external workers and Event Registry events in BPMN</td></tr>
<tr><td>September 2023</td><td>Flowable 7.0: Java 17, Spring Boot 3, the end of the UI apps in open source</td></tr>
<tr><td>February 2026</td><td>Flowable 8.0: Spring Boot 4, Spring 7, Jackson 3</td></tr>
</tbody>
</table>
<p>This shared past has very practical consequences. If you know Camunda 7, you will recognise familiar names in Flowable straight away: <code>RuntimeService</code>, <code>TaskService</code>, <code>RepositoryService</code>, <code>JavaDelegate</code>, tables prefixed with <code>ACT_</code> or expressions such as <code>${orderService.check(execution)}</code>. The similarity is not complete, though. After the fork the two projects evolved separately for more than ten years, so the same names often hide different details, and in some areas, such as CMMN and the Event Registry, Flowable went in a direction Camunda did not take.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>A cousin, not a twin</b></div><p>Camunda 7 and Flowable share an ancestor, but they parted ways in 2013. Code written for one API can usually be moved to the other, but not just by changing the imports. The XML extensions differ (<code>camunda:</code> versus <code>flowable:</code>), and so do the details of queries, the configuration and some engine behaviour. Module 20 brings these differences together in one map.</p></aside>
<p>Activiti did not disappear after the fork. Alfresco kept developing it, and in later years the project moved towards a Kubernetes-oriented edition (Activiti 7). Today, however, it is chosen far less often than Flowable or Camunda, and in this course it appears only as historical background.</p>
"""),
("Open source and the commercial platform", r"""
<p>The name Flowable covers two different things, and it is worth separating them from the start, because documentation, articles and job offers often use one word for both.</p>
<p><strong>Flowable Open Source</strong> is a set of Java engines under the Apache 2.0 licence, developed in public on GitHub and published to Maven Central. It gives you the BPMN, CMMN and DMN engines, the Event Registry, the app engine, identity management (IDM), a REST API and Spring Boot starters. You can embed it in your own application or run it as a ready REST application in Docker. What it does not give you is any ready-made screen: since version 7 the open source edition has no modeler, no task list and no admin console.</p>
<p><strong>The commercial platform</strong> is the set of products from the company Flowable, built on the same engines. Its versions are numbered by year and release, for example 2025.1, 2025.2 or 2026.1, and follow their own release cycle, independent of open source. In the documentation as of November 2026 the platform consists of several products:</p>
<table>
<thead><tr><th>Product</th><th>What it is for</th></tr></thead>
<tbody>
<tr><td>Flowable Case Platform</td><td>A ready application for working with processes and cases: task list, forms, search, permissions.</td></tr>
<tr><td>Flowable Agentic Case Platform</td><td>The same, extended with AI agents that act inside cases and processes.</td></tr>
<tr><td>Flowable Design</td><td>Modelling in the browser: processes, cases, decisions, forms and data models.</td></tr>
<tr><td>Flowable Hub</td><td>Managing environments and inspecting running instances; replaces the older Flowable Control.</td></tr>
<tr><td>Flowable Forms</td><td>The form engine used by the platform's applications.</td></tr>
</tbody>
</table>
<p>The names of the commercial products have changed several times in recent years. In older material you will come across Flowable Work, Flowable Engage, Flowable Orchestrate or AI Studio. The idea stays the same: the core is the open source engines, and around them the company adds applications for users, tools for modelling and management, and features that open source does not have, such as the AI agent engine available since version 2025.1.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Check which edition the documentation describes</b></div><p>The official documentation at documentation.flowable.com mainly describes the commercial platform. Some chapters also apply to the open source engines, but many features, for example forms, AI agents or data models, only work in the paid edition. For every feature you find, make sure it is in the <code>org.flowable</code> artifacts on Maven Central before you plan a project around it.</p></aside>
<p>This course mainly teaches the open source edition, because anyone can run it on their own computer and it is the common foundation. The commercial platform gets its own module 19, which covers what it adds to open source and when it is worth paying for.</p>
"""),
("What versions 7 and 8 changed", r"""
<p>If you find a Flowable tutorial from a few years ago, it may well start by launching the Flowable UI application and drawing a process in the browser. That tutorial will not work today, because the last two major releases changed a lot about what open source contains.</p>
<p><strong>Flowable 7.0</strong> (September 2023) moved the project to a modern stack and slimmed it down at the same time:</p>
<ul>
<li>Java 17 is required, and the Spring integration runs on Spring Boot 3 and Jakarta EE instead of the old <code>javax</code>.</li>
<li>The Flowable UI applications were removed: Modeler, Task, Admin and IDM. They were built on AngularJS and the Oryx editor, both long out of support.</li>
<li>The Form and Content engines were removed. The last version of those artifacts is 6.8.1.</li>
<li>Async history was removed: historic data is written in the same transaction as the runtime data.</li>
</ul>
<p><strong>Flowable 8.0</strong> (February 2026) is another jump in dependencies plus a few new capabilities:</p>
<ul>
<li>Spring Framework 7 and Spring Boot 4; Spring Boot 3 is no longer supported. The minimum Java version stays at 17.</li>
<li>The default JSON library is Jackson 3. During the transition you can go back to Jackson 2 with <code>flowable.variable-json-mapper=jackson2</code>.</li>
<li>Support for JUnit 3 and 4 is gone; tests are written in JUnit 5.</li>
<li>Expressions support lambdas, a <code>stream()</code> method on collections and Java records.</li>
<li>Instance history remembers the user who ended it (<code>endUserId</code>), and the migration of process and case instances gained new options.</li>
</ul>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>How to spot outdated material</b></div><p>If an example imports <code>javax.*</code>, uses <code>flowable-ui</code>, forms from the Form engine or JUnit 4's <code>@RunWith</code>, it is about version 6. If it runs on Spring Boot 3, it is about version 7. With version 8, pay special attention to code that touches JSON nodes directly, because some method names changed in Jackson 3.</p></aside>
<p>The next open source release will be 8.1.0 and is to run on Spring Boot 4.1; the Flowable team does not plan fixes in the 8.0.x line. The course describes the state of version 8.0.0, and I will add differences from later releases in frames.</p>
"""),
("Flowable next to Camunda 7 and 8", r"""
<p>The question most often heard by someone who knows Camunda is: how exactly does Flowable differ? The answer depends on which Camunda you compare it with, because Camunda 7 and Camunda 8 are two completely different engines.</p>
<p>Flowable shares its architecture with <strong>Camunda 7</strong>. Both engines are Java libraries that can be embedded in an application, both keep their state in a relational database, run Java code in the engine's thread and share a transaction with it. The differences lie in scope and in what was developed after the fork. With <strong>Camunda 8</strong> Flowable shares almost nothing except the notation: Zeebe is a separate, distributed system, keeps its state in a replicated log, and business code is run by external job workers.</p>
<table>
<thead><tr><th>Aspect</th><th>Flowable OSS 8.0</th><th>Camunda 7</th><th>Camunda 8</th></tr></thead>
<tbody>
<tr><td>Kind of engine</td><td>Java library, state in a relational database</td><td>Java library, state in a relational database</td><td>Distributed Zeebe cluster, state in an event log</td></tr>
<tr><td>Standards</td><td>BPMN, CMMN, DMN</td><td>BPMN, DMN, formerly CMMN</td><td>BPMN, DMN</td></tr>
<tr><td>Expression language</td><td>UEL (JUEL) with extensions</td><td>JUEL, FEEL in DMN</td><td>FEEL</td></tr>
<tr><td>Code in the process</td><td>Java delegates in the engine or external workers</td><td>Java delegates in the engine or External Tasks</td><td>External job workers only</td></tr>
<tr><td>Event-driven integration</td><td>Event Registry (Kafka, JMS, RabbitMQ)</td><td>None built in, own code</td><td>Connectors, Kafka included</td></tr>
<tr><td>Ready web applications</td><td>None, REST only</td><td>Cockpit, Tasklist, Admin</td><td>Operate, Tasklist, Hub</td></tr>
<tr><td>Licence in production</td><td>Apache 2.0, free of charge</td><td>CE ended with 7.24; EE supported until 2030</td><td>Self-Managed needs an enterprise licence</td></tr>
</tbody>
</table>
<p>Three observations follow from this table. First, Flowable is today the most mature open source engine with the Camunda 7 architecture that is still being developed; next to it there are only the new Camunda 7 forks, such as Operaton and CIB seven, described in the knowledge base. Second, Flowable puts a strong emphasis on CMMN, the modelling of cases whose course is not fixed in advance. Third, you pay for the absence of licence fees with the absence of ready screens: in open source everything a person sees has to be built by you, or you buy the commercial platform.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>Where to look for differences</b></div><p>If you are coming from Camunda 7, do not look for differences in the core API, because that is where there are fewest. Look for them in the XML extensions, in the handling of asynchronous work (the async executor instead of the job executor), in the fact that Flowable has no Cockpit, and in features Camunda did not have: CMMN developed on a par with BPMN, the Event Registry and the app engine.</p></aside>
"""),
("When to choose Flowable", r"""
<p>No engine is best at everything. Flowable has a few strengths that decide the choice in certain projects, and a few limitations you need to know about before you decide.</p>
<p>Flowable is a good choice when:</p>
<ul>
<li><strong>The process is part of a Java application.</strong> An engine embedded in Spring Boot gives you a shared transaction with the business code, simple tests and no infrastructure beyond the database.</li>
<li><strong>The work is case-like.</strong> Handling complaints, applications or investigations, where a person decides what to do next, fits CMMN well, and Flowable has one of the most mature CMMN engines in open source.</li>
<li><strong>Processes must react to events from Kafka or queues.</strong> The Event Registry lets you start and correlate instances from messages without writing your own consumer.</li>
<li><strong>The licence matters.</strong> Apache 2.0 lets you use the engine in production free of charge and without restrictions, including in products you sell on.</li>
<li><strong>The organisation is leaving Camunda 7 Community Edition</strong> and wants to keep a similar architecture. Flowable is then one option next to the Camunda 7 forks, and its advantage is a longer history of independent development.</li>
</ul>
<p>Flowable is a weaker choice when:</p>
<ul>
<li>You need a ready task list and an operations console, and you do not want to build them or buy the commercial platform.</li>
<li>Processes must handle very high traffic spread over many services in different languages. The architecture of Camunda 8, or a workflow-as-code engine such as Temporal, scales more naturally then.</li>
<li>The team does not work in Java. External workers and the REST API make it possible, but most of Flowable's capabilities are best used from Java.</li>
</ul>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Choosing an engine means choosing screens</b></div><p>In projects with an open source engine, most of the time often goes not into modelling processes but into building the task list, the forms and a tool for the support team that has to repair stuck instances. Before you choose Flowable OSS, estimate that cost and compare it with the licence price of the commercial platform or of another engine.</p></aside>
"""),
("How to use this course", r"""
<p>The course has 21 modules arranged in six tracks. The first three modules lay the foundation and are worth taking in order: after them you will have a running engine in Docker and a Spring Boot project, which the exercises build on. After that you can pick tracks as you need them. Someone who models processes will get the most from modules 4, 7 and 9–11, a developer from 4–8 and 12–15, and someone responsible for operations from 16–18.</p>
<p>Lessons contain four kinds of frames:</p>
<ul>
<li><strong>In Camunda 7</strong> shows how the same thing works in Camunda, most often version 7, with which Flowable shares the most. If you do not know it, you can skip these.</li>
<li><strong>Tip</strong> is practical advice that saves time.</li>
<li><strong>Watch out</strong> warns about a trap that is easy to fall into.</li>
<li><strong>From a real project</strong> describes a situation from real projects.</li>
</ul>
<p>Every module ends with a quiz. You pass it with at least 70% correct answers, and your progress is saved in this browser.</p>
<p><strong>What you need:</strong> Java 17 or newer (21 is best for Spring Boot 4), Maven, Docker and an editor that is comfortable for writing XML. Flowable Open Source has no modeler of its own, so the models in the course are short and shown in full, and the BPMN viewer in the Playground section of this site is enough to look at them.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The course and the knowledge base complement each other</b></div><p>The course assumes you know the basics of BPMN. If an element of the notation, for example an event-based gateway or an event sub-process, is new to you, turn to the BPMN chapters in the knowledge base. They describe it independently of any engine, while the course focuses on how it works in Flowable.</p></aside>
"""),
],
quiz=[
("Which project does Flowable come from?", ["jBPM", "Activiti", "Camunda 7", "Bonita"], 1, "Flowable is a fork of Activiti from October 2016, made by its lead developers, Joram Barrez and Tijs Rademakers."),
("What do Flowable and Camunda 7 have in common?", ["The same source code to this day", "A common ancestor, Activiti, and a similar architecture of a Java library with a relational database", "A shared Zeebe engine", "Nothing but the BPMN notation"], 1, "Both engines grew out of Activiti: Camunda forked it in 2013, Flowable in 2016. Since then they have evolved separately."),
("What has Flowable Open Source lacked since version 7?", ["The CMMN engine", "The REST API", "The UI applications: modeler, task list and admin console", "The DMN engine"], 2, "Version 7 removed the Flowable UI applications and the Form and Content engines. CMMN, DMN and the REST API stayed."),
("Which Spring version does Flowable 8.0 require?", ["Spring Boot 2", "Spring Boot 3", "Spring Boot 4 and Spring Framework 7", "Any, because Flowable does not depend on Spring"], 2, "Flowable 8.0 moved to Spring Boot 4 and Spring 7; Spring Boot 3 is no longer supported. The engine itself can also run without Spring."),
("Which JSON library is the default in Flowable 8.0?", ["Gson", "Jackson 2", "Jackson 3", "JSON-B"], 2, "Jackson 3 is the default. During the transition you can go back to Jackson 2 with the property flowable.variable-json-mapper=jackson2."),
("Which licence is Flowable Open Source under?", ["GPL 3", "Apache 2.0", "An enterprise licence is required in production", "AGPL"], 1, "The open source engines are under Apache 2.0 and can be used in production free of charge. The commercial platform is paid."),
("Which standard does Flowable develop on a par with BPMN, while Camunda 8 does not support it?", ["DMN", "CMMN", "FEEL", "BPEL"], 1, "Flowable has an extensive CMMN engine for case modelling. Camunda 8 supports only BPMN and DMN."),
],
)
