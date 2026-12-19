import os, runpy
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm01_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=1, t="Why a fork", short="Why a fork", track="Decision",
intro="Camunda 7 Community Edition will not get another fix, yet the systems built on it keep running and will keep running for years. This module sorts out the situation: what exactly ended and when, the four ways out, what a fork keeps from Camunda 7 and when it is the wrong choice. At the end it introduces the application we take through the whole course and the plan of the next modules.",
lessons=[
("What ended and when", r"""
<p>The simplest way to check the state of Camunda 7 is to look where every Maven project gets it from: Maven Central. The list of engine versions ends with one entry, and nothing new has appeared there for more than a year:</p>
""" + code('text', C['CENTRAL']) + r"""
<p>Version 7.24.0 is the last Community Edition release. Its JAR is dated 7 October 2025 and the metadata was last updated on 14 October, the day of the release. There is no 7.24.1 or 7.25.0 after it, and there will not be. Fixes for the 7.24 line are still being made, but they go only to Enterprise customers, through Camunda's private repository, with <code>-ee</code> in the version number.</p>
<p>This did not come out of the blue. Camunda announced it in March 2024, and from then on it was known that 7.24 would be the last minor version and that the free edition would end with it. Keep these dates in view, because they decide how much time a team has:</p>
<table>
<thead><tr><th>Date</th><th>What happened</th><th>What it means for a CE system</th></tr></thead>
<tbody>
<tr><td>March 2024</td><td>End of the Community Edition announced</td><td>Time to decide, without pressure</td></tr>
<tr><td>October 2025</td><td>7.24.0 released, public repository archived</td><td>Last version, last security fixes in CE</td></tr>
<tr><td>April 2030</td><td>End of standard Enterprise support</td><td>Only for paying customers</td></tr>
<tr><td>April 2032</td><td>End of extended support, paid on top</td><td>The final end of Camunda 7 at the vendor</td></tr>
</tbody>
</table>
<ol>
<li><strong>The engine does not stop working.</strong> An application on 7.24.0 will start tomorrow just as it does today. The end of the edition means no fixes, not that anything is switched off.</li>
<li><strong>The risk grows over time.</strong> Every new vulnerability in the engine's dependencies, in Spring Boot, in the JSON library or in the database driver, stays in the system until someone patches it. In CE that someone can only be your team.</li>
<li><strong>The stack gets older.</strong> Camunda 7.24.0 CE runs on Spring Boot 3.5 and Java 17/21. When the time comes for Spring Boot 4 and Jakarta EE 11, there will be no official CE version that supports them.</li>
</ol>
""" + frame('tip', 'Tip', 'Check where you stand', r"""<p>Before you plan anything, find out three things: which Camunda version you run (7.24.0 or older), whether you have an Enterprise contract, and whether the application uses features that were never in the Community Edition. These answers pick the way from the next lesson before you start comparing forks.</p>""") + r"""
"""),
("Four ways out", r"""
<p>A team with an application on Camunda 7 CE has four realistic ways forward. Each makes sense in a different situation, and this course is about the third one, so it is worth looking at all of them side by side honestly:</p>
<table>
<thead><tr><th>Way</th><th>What it means</th><th>Effort</th><th>What you gain</th><th>What to watch</th></tr></thead>
<tbody>
<tr><td>Camunda 7 Enterprise</td><td>A contract with Camunda, <code>-ee</code> fixes until 2030 or 2032</td><td>Small technically</td><td>The same product, vendor support</td><td>Licence cost, and a migration at the end anyway</td></tr>
<tr><td>Camunda 8</td><td>A move to a new architecture with the Zeebe engine</td><td>Large: models, code, data</td><td>A product under development, scaling, SaaS</td><td>It is a rewrite of the integrations, not a library swap</td></tr>
<tr><td>A Camunda 7 fork</td><td>Operaton, CIB seven or another fork under the Apache 2.0 licence</td><td>Small to medium</td><td>Fixes, a new stack (Spring Boot 4), the same way of working</td><td>The health of the project, differences that grow over time</td></tr>
<tr><td>Another engine</td><td>Flowable, jBPM or a workflow-as-code engine</td><td>Large</td><td>A fit for new needs</td><td>The most work, a different API and culture</td></tr>
</tbody>
</table>
<p>The difference in effort comes from one thing. A fork keeps Camunda 7's way of working: the engine embedded in the application, Java delegates run inside the engine's transaction, the same database tables and the same REST API. Camunda 8 changes that model completely: the engine is a separate cluster, code talks to it through job workers, and data has to be moved with a tool. A migration to a fork is mostly a rename of packages and dependencies done by a tool, plus a few manual fixes that this course shows one by one.</p>
<ol>
<li><strong>Enterprise buys time.</strong> If the company has a Camunda contract anyway, extending support gives a few quiet years, but it does not change the direction: in 2032 Camunda 7 ends for paying customers too.</li>
<li><strong>Camunda 8 is an architectural decision.</strong> It pays off when you need scale, SaaS or the new features of the 8 line. The Camunda 8 course on this site shows how much work a 7 → 8 migration hides.</li>
<li><strong>A fork is a decision about a supplier.</strong> It is the cheapest technically, but you choose an open source project and the people who maintain it. Module 2 shows how to judge them.</li>
</ol>
""" + frame('prod', 'From a real project', 'The most common scenario', r"""<p>In practice many companies take two steps. First they move the system to a fork, because it is quick and removes the risk of having no fixes. Then, without a deadline, they decide whether and when to move to Camunda 8. The last lesson of this module returns to that idea.</p>""") + r"""
"""),
("What a fork keeps and what it changes", r"""
<p>A fork is a copy of the Camunda 7 code that someone took over and develops further under their own name. One experiment from the course lab shows best what that means. The order application ran on Camunda 7.24.0 with a PostgreSQL database. We stopped it, rewrote the dependencies to Operaton 1.1.5 (module 5 shows how) and started it with the same database:</p>
""" + code('text', C['SAME_DB']) + r"""
<p>Operaton started on Camunda's database without a single change to the schema. It saw the process definition deployed by Camunda, finished an asynchronous job that Camunda had created and read the variables. The only trace of the new engine is an extra row with an installation id. That is the heart of a fork: underneath it is still the same engine.</p>
<table>
<thead><tr><th>Stays the same</th><th>Changes</th></tr></thead>
<tbody>
<tr><td><code>ACT_*</code> tables and the data in them</td><td>Java packages: <code>org.camunda.bpm</code> → <code>org.operaton.bpm</code> or <code>org.cibseven.bpm</code></td></tr>
<tr><td>Paths and format of the <code>/engine-rest</code> API</td><td>Maven coordinates: groupId and artifactId of the dependencies</td></tr>
<tr><td><code>camunda:</code> attributes in BPMN and DMN files</td><td>In Operaton the property prefix <code>camunda.bpm.*</code> → <code>operaton.bpm.*</code></td></tr>
<tr><td>Java API: <code>RuntimeService</code>, <code>JavaDelegate</code>, queries</td><td>Addresses and look of the web applications</td></tr>
<tr><td>Engine behaviour: transactions, job executor, history</td><td>Spring Boot, Java and library versions in newer fork lines</td></tr>
</tbody>
</table>
<p>The left column is why a migration to a fork is small. The right column is all the work to be done, and each of its rows has its own module in the course. Note the last row: newer fork versions go further than Camunda 7, for example CIB seven 3.0 moved to Jackson 3 in its Spin module, which changes JSON configuration code. A fork is compatible at the start, and the differences grow with every version.</p>
""" + frame('c7', 'Operaton and CIB seven', 'Two different naming decisions', r"""<p>Both forks changed the Java packages, but they differ in the details. Operaton also changed the Spring Boot property prefix to <code>operaton.bpm</code> and added its own BPMN namespace next to <code>camunda:</code>. CIB seven kept the <code>camunda.bpm</code> prefix, class names such as <code>CamundaBpmProperties</code> and only the <code>camunda:</code> namespace. For a migration this means fewer configuration files to touch on CIB seven.</p>""") + r"""
"""),
("When a fork is the wrong choice", r"""
<p>Because the migration is easy, it is tempting to treat a fork as the obvious choice. There are situations, though, where it leads into a dead end or only postpones the problem. It is better to recognise them before the migration than after it.</p>
<table>
<thead><tr><th>Situation</th><th>Why a fork will not help</th><th>A better way</th></tr></thead>
<tbody>
<tr><td>You need horizontal scaling to thousands of instances per second</td><td>A fork has the same architecture: one relational database and optimistic locking</td><td>Camunda 8</td></tr>
<tr><td>You want the engine as a cloud service</td><td>The forks offer no SaaS on the level of Camunda 8</td><td>Camunda 8 SaaS</td></tr>
<tr><td>The system relies on Enterprise edition features</td><td>That code was never open, a fork has them only if it wrote them itself</td><td>Check what the fork offers, or stay on Enterprise</td></tr>
<tr><td>The company requires a support contract with the engine vendor</td><td>Operaton has no vendor, only partner companies</td><td>CIB seven with a paid edition, or Camunda</td></tr>
<tr><td>You are rewriting the process from scratch anyway</td><td>The main advantage of a fork is no change, and here you change everything</td><td>Choose an engine afresh</td></tr>
</tbody>
</table>
<p>The third row is the one most often missed. The Camunda 7 Community Edition did not include some Cockpit features of the Enterprise edition, nor the Optimize tool. A fork was created from the CE code, so it inherited exactly what was in CE. If the team got used to Enterprise features, it has to check whether the chosen fork has an equivalent, because the migration alone will not bring them.</p>
<ol>
<li><strong>List the features you use.</strong> Not only in code, but also in the daily work of operators: modifying instances from the UI, migrating versions, reports.</li>
<li><strong>Compare the list with what the fork offers.</strong> Module 10 shows the web applications of both forks and what they have beyond the CE Cockpit.</li>
<li><strong>Count the cost of two migrations.</strong> If Camunda 8 awaits you in two years anyway, the fork is an intermediate cost. It is often money well spent, but it should be a conscious choice.</li>
</ol>
""" + frame('warn', 'Watch out', 'A fork does not fix architecture problems', r"""<p>If the Camunda 7 system has trouble with performance, locking or growing history, it will still have it after moving to a fork. A fork changes names and the stack, not how the engine works. Solve those problems before the migration, or at least do not expect the migration to improve them.</p>""") + r"""
"""),
("A fork as a bridge, and the plan of the course", r"""
<p>A migration to a fork does not have to be the last step. It is often a bridge: it quickly closes the problem of having no fixes, and lets you make the decision about Camunda 8 or another engine calmly, with data rather than under pressure. For the bridge to be stable, keep two things in mind.</p>
<ol>
<li><strong>The longer you stay on a fork, the further from Camunda 7 you get.</strong> Forks add features, change libraries and their own tables. Camunda's 7 → 8 migration tools are written with Camunda 7 in mind. If you plan to move on to Camunda 8, avoid fork-specific features where you can.</li>
<li><strong>Code after the migration has new package names.</strong> A package rename can be done by a tool in both directions, so it does not block future decisions, but keep the migration in separate, readable commits.</li>
</ol>
<p>Throughout the course we take one application through the migration. It is a typical order system on Spring Boot 3.5 and Camunda 7.24.0 with a PostgreSQL database, built to contain everything that causes trouble in real migrations:</p>
<table>
<thead><tr><th>Part of the application</th><th>Why it is in the example</th><th>Module</th></tr></thead>
<tbody>
<tr><td>A Java delegate as a Spring bean</td><td>The most common integration, package rename</td><td>5, 6</td></tr>
<tr><td>A variable stored with Java serialization</td><td>The class name ends up in the database</td><td>9</td></tr>
<tr><td>A user task with a boundary timer</td><td>Instances waiting during the switch</td><td>9</td></tr>
<tr><td>An external task with a worker</td><td>A REST client that may stay on the old library</td><td>10</td></tr>
<tr><td>An engine plugin and a file in <code>META-INF/services</code></td><td>Places that the tool rewrites wrongly or not at all</td><td>5, 6</td></tr>
<tr><td>Tests with <code>camunda-bpm-assert</code></td><td>Tests have to move too</td><td>11</td></tr>
</tbody>
</table>
<p>We went through every step for real, on Operaton and on CIB seven, and the outputs in the lessons come from those runs. The course assumes you know Camunda 7 at the level of the Camunda 7 course on this site: you know what a delegate, the job executor and the <code>ACT_RU</code> tables are. You do not need to know either fork.</p>
"""),
],
quiz=[
("What is the last Camunda 7 Community Edition version on Maven Central?", ["7.23.0", "7.24.0", "7.24.11", "7.25.0"], 1, "The list ends with 7.24.0 from October 2025; -ee fixes are for Enterprise only."),
("What happens to an application on Camunda 7.24.0 CE after the end of the edition?", ["It no longer starts", "It keeps running but gets no fixes", "It switches to read-only mode", "It needs a licence"], 1, "The end of the edition means no fixes, not a switched-off engine."),
("Until when does Camunda support Camunda 7 Enterprise with extended support?", ["2027", "2030", "2032", "Indefinitely"], 2, "Standard support until April 2030, extended until April 2032."),
("Why is a migration to a fork usually smaller than to Camunda 8?", ["Because forks have a better modeler", "Because a fork keeps Camunda 7's way of working, tables and API", "Because forks have no database", "Because Camunda 8 does not support BPMN"], 1, "The embedded engine, delegates, ACT_ tables and REST API stay."),
("What did we see after starting Operaton on a Camunda 7.24.0 database?", ["A full schema migration", "No schema change and an extra installation id", "Lost process definitions", "A compatibility error"], 1, "act_ge_schema_log still shows 7.24.0, operaton.installation.id was added."),
("Which fork kept the camunda.bpm property prefix?", ["Operaton", "CIB seven", "Both", "Neither"], 1, "Operaton uses operaton.bpm, CIB seven kept camunda.bpm."),
("When is a fork the wrong choice?", ["When you want security fixes quickly", "When you need the engine as a cloud service and horizontal scaling", "When you have a Spring Boot application", "When you use Java delegates"], 1, "A fork has Camunda 7's architecture; scale and SaaS come with Camunda 8."),
],
)
