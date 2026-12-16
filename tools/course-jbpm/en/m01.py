import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm01_code.py'))
code = C['code']

M = dict(
n=1, t="What jBPM is today", short="What jBPM is today", track="Foundations",
intro="The name jBPM covers two quite different products today: classic jBPM 7, with a central server and a browser-based workbench, and the jBPM of the Apache KIE project, where a process is compiled together with a Quarkus or Spring Boot service. This module explains where the change came from, what Apache KIE 10.2.0 contains, what is left of jBPM 7 and how to read the rest of the course. To start, we ran a ready-made example from the project's repository, so that from the very first lesson you can see what this looks like in practice.",
lessons=[
("The engine inside the service", r"""
<p>The quickest way to understand today's jBPM is to build one service. We took the orders example from the Kogito examples repository (branch 10.2.x) and built it as a plain Maven project with two dependency lists, Quarkus and Kogito:</p>
""" + code('xml', C['POM']) + r"""
<p>The project has three BPMN files, a few Java classes and a Drools rules file. There is no REST controller class at all, and yet after building and starting it the service accepts orders over HTTP:</p>
""" + code('text', C['RUN']) + r"""
<p>The service started in 1.3 seconds, and the list of installed features shows what it got: processes, rules, decisions and predictions. Starting the <code>orders</code> process is a single <code>POST</code> request, and the response contains the instance id and the process variables, including the total computed by the service task.</p>
<p>Where did the <code>/orders</code> endpoint come from? During the build Maven read the BPMN files and generated Java code for them:</p>
""" + code('text', C['GENERATED']) + r"""
<ol>
<li><strong>The process becomes a class.</strong> The file <code>orders.bpmn2</code> produced classes for the process, its instances and its data model. An error in the model stops the build before anything reaches a server.</li>
<li><strong>Variables become a model.</strong> The classes <code>OrdersModelInput</code> and <code>OrdersModelOutput</code> describe what the REST API accepts and returns, so process variables have types checked at compile time.</li>
<li><strong>REST appears on its own.</strong> <code>OrdersResource</code> has methods to start, read, update and abort an instance, and to list its user tasks.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>Deployed model versus compiled model</b></div><p>In Camunda 7 and 8, and in Flowable, a BPMN file is deployed to a running engine, which reads it at runtime. A new process version does not require rebuilding the application. In Apache KIE the model is part of the service's source code: changing the process means a new build and a new deployment, just like changing any class.</p></aside>
"""),
("Where it came from", r"""
<p>jBPM is the oldest open source process engine in the Java world that is still being developed. Each generation answered a different question, and today's shape is easier to understand once you know that path:</p>
<table>
<thead><tr><th>Period</th><th>Generation</th><th>What changed</th></tr></thead>
<tbody>
<tr><td>2000s</td><td>jBPM 3 and 4</td><td>Tom Baeyens builds an engine with its own process language, jPDL; the project joins JBoss, which Red Hat buys in 2006</td></tr>
<tr><td>2010–2011</td><td>jBPM 5</td><td>The engine is rebuilt on the Drools core and moves to BPMN 2.0; Baeyens and Joram Barrez leave and found Activiti, from which Flowable and Camunda later grow</td></tr>
<tr><td>2017</td><td>jBPM 7</td><td>KIE Server executes processes and rules, Business Central provides a browser modeler; Red Hat sells it all as Process Automation Manager</td></tr>
<tr><td>2019</td><td>Kogito</td><td>A new generation for cloud-native services is announced: processes and rules compiled at build time into a Quarkus application</td></tr>
<tr><td>January 2023</td><td>Apache KIE</td><td>Drools, jBPM and Kogito move to the Apache Software Foundation incubator</td></tr>
<tr><td>July 2023</td><td>End of jBPM 7</td><td>The last release of the classic line: 7.74.1.Final</td></tr>
<tr><td>December 2024 – April 2026</td><td>Apache KIE 10.x</td><td>Releases 10.0.0, 10.1.0 and 10.2.0; the latest brings Quarkus 3.27, Spring Boot 3.5 and a new BPMN editor</td></tr>
</tbody>
</table>
<p>Over the same period commercial support moved from Red Hat to IBM. In 2023 Red Hat announced the transfer of Process Automation Manager and Decision Manager to IBM, which sells them as Business Automation Manager Open Editions (BAMOE). Version 8 of that product continues the jBPM 7 line, while version 9 is built on Kogito.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>Common ancestors</b></div><p>Camunda 7 and Flowable descend from Activiti, which was created when the authors of jBPM left Red Hat. That is why Camunda 7 and jBPM 7 are similar in spirit: a Java engine, a relational database, a browser console. Kogito broke with that model, and Camunda took a different road, building a separate Zeebe cluster in version 8.</p></aside>
"""),
("What is in Apache KIE", r"""
<p>Apache KIE (from "Knowledge Is Everything") is a family of projects, and jBPM is only one of them. They are all released together, with a single version number, under the Apache 2.0 licence:</p>
<table>
<thead><tr><th>Project</th><th>What it does</th><th>In this course</th></tr></thead>
<tbody>
<tr><td>jBPM</td><td>BPMN process engine</td><td>Main topic</td></tr>
<tr><td>Drools</td><td>Rule engine (DRL) and a DMN engine with full FEEL, with DMN 1.6 since 10.2</td><td>Modules 11 and 12</td></tr>
<tr><td>Kogito</td><td>Service layer: code generation, REST, add-ons (persistence, events), supporting services</td><td>Every module</td></tr>
<tr><td>Data Index, Jobs Service, Management Console</td><td>Separate services for browsing instances, durable timers and administration</td><td>Modules 14 and 15</td></tr>
<tr><td>SonataFlow</td><td>Runs flows written in the CNCF Serverless Workflow specification, with a Kubernetes operator</td><td>Out of scope</td></tr>
<tr><td>OptaPlanner</td><td>Solves planning and optimisation problems</td><td>Out of scope</td></tr>
<tr><td>Tooling</td><td>BPMN, DMN and test scenario editors for VS Code and the browser</td><td>Module 3</td></tr>
</tbody>
</table>
<p>The artifacts on Maven Central also show which line is alive. We checked the latest versions of a few key artifacts:</p>
""" + code('text', C['ARTIFACTS']) + r"""
<p>The new jBPM artifacts are at version 10.2.0, the same number as Kogito and Drools. The engine core (<code>jbpm-flow</code>, <code>jbpm-bpmn2</code>) did not disappear, it changed group: under <code>org.jbpm</code> it stopped at 7.74.1.Final, and it carries on under <code>org.kie.kogito</code> at version 10.2.0. It is the same process-executing code, reworked for code generation. If you see <code>org.jbpm</code> dependencies at 7.x in a project, that is classic jBPM, not the one this course teaches.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>The project is still incubating</b></div><p>"Incubating" in the name means the project has not yet met all of the Apache Software Foundation's requirements for governance and dependency licensing. The code is mature and used in production, but the release pace is slower than Camunda's or Flowable's: nine months passed between 10.1.0 and 10.2.0.</p></aside>
"""),
("jBPM 7 versus today's jBPM", r"""
<p>Many materials online, forum answers and company projects still concern jBPM 7. It pays to recognise straight away which jBPM is meant, because they differ in almost everything except the notation itself:</p>
<table>
<thead><tr><th></th><th>jBPM 7</th><th>jBPM in Apache KIE 10</th></tr></thead>
<tbody>
<tr><td>Where the engine runs</td><td>KIE Server, shared by many applications</td><td>Inside each service, as a library</td></tr>
<tr><td>How a process gets there</td><td>A KJAR deployed to a running server</td><td>A BPMN file in the sources, compiled at build time</td></tr>
<tr><td>API</td><td>A generic KIE Server REST API for all processes</td><td>A separate REST API generated for each process</td></tr>
<tr><td>Modelling</td><td>Business Central in the browser</td><td>An editor in VS Code or the browser, models in Git</td></tr>
<tr><td>Task list and administration</td><td>Business Central</td><td>Task REST API, Management Console, your own screens</td></tr>
<tr><td>Overview of all instances</td><td>A single server database</td><td>Data Index built from events</td></tr>
<tr><td>Platform</td><td>Application servers (WildFly, EAP), Spring Boot</td><td>Quarkus 3.27 or Spring Boot 3.5</td></tr>
<tr><td>Development</td><td>Ended with 7.74.1.Final (July 2023)</td><td>Active, 10.2.0 (April 2026)</td></tr>
</tbody>
</table>
<p>The most important difference concerns the life cycle of a process. In jBPM 7 an analyst could change a process in Business Central and deploy it to a running server without a developer. In Apache KIE a process change goes through the repository, the build, the tests and the service deployment, like any code change. For teams that already work this way it is an advantage; for organisations that want the business to change processes on its own, it is a real loss.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Check the version before you trust advice</b></div><p>When searching for a solution, watch the names: KIE Server, Business Central, KJAR, <code>KieSession</code> and <code>RuntimeManager</code> mean jBPM 7. Kogito, Quarkus, <code>jbpm-quarkus</code>, Data Index and generated endpoints mean the line this course covers. Advice from one world rarely works in the other.</p></aside>
"""),
("How to read this course", r"""
<p>The course has 21 modules in six tracks and describes the state of Apache KIE 10.2.0. Every module is based on a working project: command results and program output come from real runs, not from the documentation.</p>
<table>
<thead><tr><th>Track</th><th>Modules</th><th>About</th></tr></thead>
<tbody>
<tr><td>Foundations</td><td>1–4</td><td>What jBPM is, the architecture of Kogito services, getting started, the first process</td></tr>
<tr><td>Modelling and execution</td><td>5–10</td><td>Service tasks, gateways and events, user tasks, time, errors and compensation, Kafka</td></tr>
<tr><td>Rules and decisions</td><td>11–12</td><td>DMN in a process and Drools rules</td></tr>
<tr><td>Data and operations</td><td>13–15</td><td>Persistence in PostgreSQL, Data Index and Jobs Service, Management Console</td></tr>
<tr><td>Change and testing</td><td>16–17</td><td>Versioning, instance migration, tests</td></tr>
<tr><td>Production and wrap-up</td><td>18–21</td><td>Deployment and monitoring, security, comparison with Camunda and Flowable, lessons from practice</td></tr>
</tbody>
</table>
<ol>
<li><strong>Quarkus as the main platform.</strong> Most of the project's examples and the best tooling support target Quarkus, so that is what we build on. Spring Boot appears where it behaves differently.</li>
<li><strong>Java and Maven.</strong> Familiarity with Java 17, Maven and REST basics helps. Previous experience with Quarkus is not needed.</li>
<li><strong>"In Camunda" boxes.</strong> If you know Camunda 7, Camunda 8 or Flowable, these boxes show how the same thing looks there. Module 20 brings the comparisons together.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>When this course is for you</b></div><p>If you maintain jBPM 7 or Red Hat Process Automation Manager and are looking for a way forward, or if rules and decisions are the heart of your processes and Drools with full DMN is a real advantage, this course is for you. If you need one central engine with a modeler for analysts, Camunda or Flowable may fit better.</p></aside>
"""),
],
quiz=[
("Where did the /orders REST API in the example service come from?", ["A hand-written controller", "It was generated from the BPMN file during the build", "KIE Server", "Business Central"], 1, "Maven generated OrdersResource from orders.bpmn2."),
("What does changing a process mean in Apache KIE?", ["Deploying a new file to a running server", "A new build and a new deployment of the service", "Editing it in Business Central", "Restarting the database"], 1, "The model is part of the service's source code."),
("Which version ended the jBPM 7 line?", ["7.24", "7.74.1.Final", "8.0.0", "10.0.0"], 1, "The last release, from July 2023."),
("Since when have Drools, jBPM and Kogito been in the Apache incubator?", ["Since 2019", "Since January 2023", "Since 2010", "Since April 2026"], 1, "Apache KIE entered the incubator on 13 January 2023."),
("Which Apache KIE project executes rules and DMN decisions?", ["Kogito", "Drools", "SonataFlow", "OptaPlanner"], 1, "The Drools DMN engine supports full FEEL and DMN 1.6."),
("Which name tells you that advice is about jBPM 7?", ["Data Index", "KIE Server", "jbpm-quarkus", "Quarkus"], 1, "KIE Server, Business Central and KJAR belong to the jBPM 7 world."),
("Who offers commercial support for jBPM today?", ["Red Hat", "IBM, in the BAMOE product", "Camunda", "Nobody"], 1, "Red Hat transferred Process Automation Manager to IBM."),
],
)
