import os, runpy
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm07_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=7, t="Models and configuration", short="Models and configuration", track="Code and models",
intro="BPMN and DMN files are the part of the system the forks left alone: both read the camunda: namespace, so models from Camunda deploy unchanged. This module checks that on three engines at once, and then looks for the places where the calm ends: Operaton's own namespace, modelers and the model API, processes.xml descriptors and engine configuration.",
lessons=[
("The same files on three engines", r"""
<p>The simplest compatibility test for models is to deploy the same files, without any change, to Camunda and to both forks. We prepared a process that uses the typical Camunda extensions in one place: history time to live, a service task with an expression and <code>asyncBefore</code>, a user task with an assignee, a candidate group, a form key, a reference to a Modeler element template and an input mapping. On top of that, a DMN decision table with the FIRST hit policy.</p>
""" + code('xml', C['TEST_FILE']) + r"""
<p>The test script deploys each file separately over REST, starts an instance with <code>amount = 600</code>, executes the async job, reads the user task, the process variables and the local variables, and finally evaluates the decision for an amount of 1500. Each engine ran on its own empty PostgreSQL database:</p>
""" + code('text', C['RUN_ALL']) + r"""
<p>The results are identical to the character. Every extension from the <code>camunda:</code> namespace worked, and the attributes meant for tools, <code>modeler:executionPlatform</code> and <code>camunda:modelerTemplate</code>, were ignored just as in Camunda. The same goes for DMN: the namespace <code>http://camunda.org/schema/1.0/dmn</code> and the FEEL engine from the <code>org.camunda.feel</code> package work in both forks.</p>
""" + frame('c7', 'Operaton and CIB seven', 'Why this works', r"""<p>In Operaton the BPMN parser defines the <code>operaton:</code> namespace with <code>camunda:</code> as an alternative name, so every attribute is looked up first under the new namespace, then under the old one. CIB seven did not change the namespace at all; it reads only <code>camunda:</code>. That is why neither recipe touches <code>.bpmn</code> and <code>.dmn</code> files, and the models from the repository go to the fork unchanged.</p>""") + r"""
"""),
("The operaton: namespace and a one-way door", r"""
<p>Operaton has its own namespace, <code>http://operaton.org/schema/1.0/bpmn</code>, with the same attributes as <code>camunda:</code>. The same process written with the <code>operaton:</code> prefix behaves like this:</p>
""" + code('text', C['OPERATON_FILE']) + r"""
<p>Operaton deploys it without trouble. Camunda and CIB seven reject the file, but the error says nothing about the namespace: for them the <code>operaton:</code> attributes simply do not exist, so the history time to live and the service task's expression are missing. A model written in Operaton's namespace is therefore a one-way door. As long as the team wants to keep the way back to Camunda open (module 4), or to run the same models on two engines during the switch, every file should stay with <code>camunda:</code>.</p>
<p>More interesting is a file where both namespaces appear at once, for example after a manual edit or after merging two branches:</p>
""" + code('text', C['MIXED']) + r"""
<p>Camunda and CIB seven take <code>camunda:assignee</code>, Operaton takes <code>operaton:assignee</code>. No engine warns. The trickiest variant shows up when switching on the same database: a definition Camunda deployed earlier is not deployed again, because duplicate filtering compares content, and Operaton reads the same bytes its own way:</p>
""" + code('text', C['SAME_BYTES']) + r"""
<p>The same version 1 of the <code>m7mixed</code> process, deployed by Camunda, assigns tasks to a different person from the moment Operaton takes over the database. Before the switch, search all models, including the ones that exist only in the database, for <code>xmlns:operaton</code>. In the database a query on <code>bytes_</code> in <code>act_ge_bytearray</code> for <code>.bpmn</code> resources is enough, but the column is binary and has to be turned into text with <code>convert_from</code> first.</p>
"""),
("Modelers and the model API", r"""
<p>BPMN files are created in two places: in a modeler and in code that builds or changes models through the model API. After the migration both behave differently in each fork.</p>
<h3>The model API</h3>
<p>Operaton's recipe renames the builder methods from <code>camundaAssignee</code> to <code>operatonAssignee</code>, and likewise for all the others. The effect shows in the generated file:</p>
""" + code('java', C['MODEL_API']) + code('text', C['MODEL_API_OUT']) + r"""
<p>A new model built in Operaton gets the <code>operaton:</code> namespace, which puts it behind the one-way door from the previous lesson. The same code editing an existing file writes the change into the namespace the file already has, so files from Camunda stay with <code>camunda:</code>. The <code>getOperatonAssignee()</code> method reads both namespaces and in a mixed file returns the <code>operaton:</code> value, as the engine does. CIB seven kept the old method names and the <code>camunda:</code> namespace in its API, so nothing changes there.</p>
<h3>Modelers</h3>
<table>
<thead><tr><th>Tool</th><th>State in December 2026</th><th>What it writes</th></tr></thead>
<tbody>
<tr><td>Camunda Modeler (desktop)</td><td>Still supports the Camunda 7 platform, which Camunda supports in the Enterprise edition</td><td><code>camunda:</code>, read by both forks</td></tr>
<tr><td>Operaton Modeler</td><td>Derived from Fluxnova Modeler, version 1.0.0 in preparation, not released yet</td><td>On save it converts <code>camunda:</code> to <code>operaton:</code> in BPMN, DMN and CMMN</td></tr>
<tr><td>The modeler in CIB seven's web client</td><td>Part of the web client since 2.2</td><td>The namespace CIB seven reads</td></tr>
</tbody>
</table>
""" + frame('warn', 'Watch out', 'One rule for the whole team', r"""<p>If part of the team moves to Operaton Modeler and part stays with Camunda Modeler, files in the repository will switch namespace on every edit, and the diff will show a change on every line. Agree on one tool and one namespace for the duration of the migration, and make the change to <code>operaton:</code>, if at all, in a separate commit after the way back is closed.</p>""") + r"""
"""),
("Descriptors and redeployment", r"""
<p>Classic process applications, and Spring Boot applications with the <code>@EnableProcessApplication</code> annotation, have a <code>META-INF/processes.xml</code> file. A server with a shared engine, such as Tomcat or WildFly, also has <code>bpm-platform.xml</code>. Both files have their own namespaces, and this is where the forks differ:</p>
<table>
<thead><tr><th>Descriptor</th><th>Camunda 7 and CIB seven</th><th>Operaton</th></tr></thead>
<tbody>
<tr><td><code>processes.xml</code></td><td><code>http://www.camunda.org/schema/1.0/ProcessApplication</code></td><td><code>http://www.operaton.org/schema/1.0/ProcessApplication</code></td></tr>
<tr><td><code>bpm-platform.xml</code></td><td><code>http://www.camunda.org/schema/1.0/BpmPlatform</code></td><td><code>http://www.operaton.org/schema/1.0/BpmPlatform</code></td></tr>
</tbody>
</table>
<p>Operaton's parser validates the descriptor against an XSD schema, and there is no alternative name here as there is in BPMN. The order application with <code>@EnableProcessApplication</code> and the old descriptor does not start:</p>
""" + code('text', C['PROCESSES_XML']) + r"""
<p>This is the good kind of error: loud and at startup. Operaton's recipe 1.0.1 changes this namespace in the files it sees in the project, so the problem mostly affects descriptors outside the application repository, such as <code>bpm-platform.xml</code> in a server image or in an infrastructure repository. In CIB seven both descriptors stay as they are.</p>
<h3>What happens to deployments when the fork starts</h3>
<p>A Spring Boot application deploys the processes from <code>src/main/resources</code> at startup. On Camunda's database the fork compares them with the last deployment of the same name and, if the content has not changed, creates no new version: in our test <code>order</code> stayed at version 1, and REST deployments with duplicate filtering returned an empty list of new definitions. Process versions and their history carry on without a break, and running instances stay on their definitions.</p>
"""),
("Engine configuration and a checklist", r"""
<p>After the migration the engine configuration in Spring Boot takes one of three forms, depending on the fork. Modules 5 and 6 showed where the differences come from; here they are in one place:</p>
<table>
<thead><tr><th>Item</th><th>Camunda 7.24</th><th>Operaton 2.2</th><th>CIB seven 2.2 / 3.0</th></tr></thead>
<tbody>
<tr><td>Property prefix</td><td><code>camunda.bpm</code></td><td><code>operaton.bpm</code></td><td><code>camunda.bpm</code></td></tr>
<tr><td>Environment variables</td><td><code>CAMUNDA_BPM_*</code></td><td><code>OPERATON_BPM_*</code></td><td><code>CAMUNDA_BPM_*</code></td></tr>
<tr><td>Generic engine properties</td><td colspan="3"><code>generic-properties.properties</code>: the same configuration field names, for example <code>javaSerializationFormatEnabled</code></td></tr>
<tr><td>Additionally required</td><td>Nothing</td><td>Nothing</td><td><code>cibseven.webclient.authentication.jwtSecret</code></td></tr>
<tr><td>Webapps path</td><td><code>/camunda/app/</code></td><td><code>/operaton/app/</code></td><td>2.2: <code>/camunda/app/</code> and <code>/webapp/</code>; 3.0: only <code>/webapp/</code></td></tr>
</tbody>
</table>
<p>The quickest way to check that the engine got its whole configuration after the migration is to compare the <code>ENGINE-12003</code> line in the startup log. It lists every engine plugin, including the ones from Spring Boot auto-configuration:</p>
""" + code('text', C['PLUGINS']) + r"""
<p>The list has the same length and order; only the name prefixes differ. Our own <code>AuditPlugin</code> is in its place in all three. If something were missing, for example the authorization or Spin plugin, it would be a sign that some dependency or property did not survive the migration.</p>
<p>A checklist for models and configuration before the switch:</p>
<ol>
<li><strong>Models unchanged.</strong> BPMN and DMN files stay in the <code>camunda:</code> namespace; no recipe touches them, and none should.</li>
<li><strong>No operaton: namespace in files or in the database.</strong> Search for <code>xmlns:operaton</code> in the repository and in deployment resources.</li>
<li><strong>One modeling tool.</strong> A shared team decision, at least until the way back is closed.</li>
<li><strong>Code that builds models.</strong> With Operaton, awareness that new models from the API get <code>operaton:</code>.</li>
<li><strong>Descriptors.</strong> <code>processes.xml</code> and <code>bpm-platform.xml</code> in the namespace the fork expects, also outside the application repository.</li>
<li><strong>The ENGINE-12003 line.</strong> The same list of plugins as on Camunda, with new prefixes.</li>
</ol>
"""),
],
quiz=[
("Do BPMN files with the camunda: namespace have to change when migrating to Operaton or CIB seven?", ["Yes, in both forks", "No, both forks read them", "Only in CIB seven", "Only in Operaton"], 1, "Operaton treats camunda: as an alternative name; CIB seven reads only camunda:."),
("What does Camunda 7 do with a file written in the operaton: namespace?", ["Deploys it", "Rejects it with errors about TTL and a missing expression", "Converts the namespace", "Deploys it with a warning"], 1, "For Camunda the operaton: attributes simply do not exist."),
("Which attribute does Operaton take from camunda:assignee=\"anna\" operaton:assignee=\"olaf\"?", ["anna", "olaf", "Neither, deployment fails", "Whichever comes first"], 1, "Operaton looks in its own namespace first, without a warning."),
("Why is a mixed file dangerous when switching on the same database?", ["The fork deletes its definition", "The definition from Camunda is not redeployed, and the fork reads the same bytes differently", "Instances stop", "The database rejects queries"], 1, "The same process version starts behaving differently."),
("Which namespace does a new model built with Operaton's model API get?", ["camunda:", "operaton:", "No extensions", "It depends on the Modeler"], 1, "When editing an existing file, the namespace the file already has is kept."),
("What happened to the Operaton application with processes.xml in Camunda's namespace?", ["It started without deploying", "It did not start: cvc-elt.1.a", "A warning in the log", "It worked normally"], 1, "The descriptor is validated against an XSD with no alternative name."),
("Why compare the ENGINE-12003 line in the startup log?", ["It shows the database version", "It lists every engine plugin, so missing configuration shows up", "It shows the number of processes", "It measures startup time"], 1, "On the forks the list has the same length; only the prefixes change."),
],
)
