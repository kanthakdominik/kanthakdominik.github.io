import os, runpy
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm03_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=3, t="An inventory of the Camunda 7 system", short="Inventory", track="Preparation",
intro="A tool will rename the packages in Java code, but it does not know what else in the system depends on Camunda: files in META-INF, configuration, scripts in models, variables stored in the database with class names, REST clients in other repositories. This module builds a short inventory script and a set of SQL queries, runs them on the order application and its database, and finally turns the results into a list of risks that the following modules work through.",
lessons=[
("What to record before the migration", r"""
<p>An inventory answers one question: which places in the system stop working when the <code>org.camunda</code> packages disappear from the classpath and the engine gets a different name. Do it with a tool, not from memory, because the most dangerous places are the ones nobody on the team remembers any more. We record six categories:</p>
<table>
<thead><tr><th>Category</th><th>What we check</th><th>Who rewrites it</th></tr></thead>
<tbody>
<tr><td>Dependencies</td><td><code>org.camunda</code> artifacts in <code>pom.xml</code> and Gradle, community extensions included</td><td>The recipe, with exceptions</td></tr>
<tr><td>Java code</td><td>Imports by package, especially the internal <code>impl</code> API</td><td>The recipe, but the internal API may differ</td></tr>
<tr><td>Files outside Java</td><td><code>META-INF/services</code>, <code>processes.xml</code>, <code>bpm-platform.xml</code>, <code>camunda.cfg.xml</code>, Spring Boot properties</td><td>Partly the recipe, partly by hand</td></tr>
<tr><td>Models</td><td><code>camunda:</code> attributes, scripts, references to classes</td><td>Usually unchanged, but scripts need checking</td></tr>
<tr><td>External clients</td><td>External task workers, calls to <code>/engine-rest</code>, the frontend</td><td>By hand, often in other repositories</td></tr>
<tr><td>Database</td><td>Schema version, running instances, jobs, variables with class names, foreign tables</td><td>Nobody, it has to be planned</td></tr>
</tbody>
</table>
<p>The last two categories are the ones most often skipped, because they are not visible in the application repository. A Python worker or a React application calling Camunda's REST API may live somewhere else entirely, and data in the database lives longer than the code that wrote it.</p>
""" + frame('tip', 'Tip', 'An inventory is documentation too', r"""<p>The inventory is useful beyond the migration. It is the first up-to-date description in years of how the system uses the engine. Keep it in the repository next to the code and update it with later changes.</p>""") + r"""
"""),
("Dependencies and imports", r"""
<p>The inventory script is deliberately simple: a few <code>grep</code> and <code>find</code> commands that run in any repository without installing anything. The full script looks like this:</p>
""" + code('bash', C['SCRIPT']) + r"""
<p>Run on the order application, its first two sections show the dependencies and the imports:</p>
""" + code('text', C['OUT_CODE']) + r"""
<ol>
<li><strong>Dependencies.</strong> Eight artifacts, including the BOM. Each has an equivalent in both forks, but not always under the obvious name: in module 5 we will see that Operaton keeps its JUnit 5 extension in a different artifact than Camunda did. If community extensions show up in this section, for example <code>camunda-platform-7-mockito</code> or <code>camunda-process-test-coverage</code>, mark them separately, because the fork recipes do not rewrite them.</li>
<li><strong>Imports.</strong> The number of imports per package shows how deep the code reaches into the engine. The <code>engine</code>, <code>delegate</code>, <code>runtime</code> and <code>variable</code> packages are the public API that the forks guard. Test packages are a separate group, because in the forks they live in different artifacts.</li>
<li><strong>The version in a property.</strong> The BOM uses the <code>${camunda.version}</code> property. That matters, because the recipes treat the version differently: one hard-codes it, the other renames the property. Modules 5 and 6 show both cases.</li>
</ol>
"""),
("Internal API and files outside Java", r"""
<p>The next sections of the output cover the places where migrations most often break: classes from internal packages and files that a Java refactoring tool does not read as code.</p>
""" + code('text', C['OUT_REST']) + r"""
<p><code>AuditPlugin.java</code> uses classes from the <code>impl</code> packages: <code>AbstractProcessEnginePlugin</code>, <code>ProcessEngineConfigurationImpl</code> and history event handling. In Camunda 7 this was a common way to extend the engine, but formally it was not public API. The forks are free to change it and they do: Operaton 2.1 removed the static <code>INSTANCE</code> fields from several internal classes, and Operaton 2.2 changed the behaviour of <code>Context.getProcessEngineConfiguration()</code> as part of its nullability annotations. Every file in this section has to be reviewed by hand and tested after the migration.</p>
<table>
<thead><tr><th>File</th><th>Why it is risky</th><th>What happens to it in the migration</th></tr></thead>
<tbody>
<tr><td><code>META-INF/services/org.camunda.spin.spi.DataFormatConfigurator</code></td><td>The file name is the interface name, and the interface changes package</td><td>Operaton renames the file, CIB seven does not; in neither case does an error stop the start</td></tr>
<tr><td><code>application.yaml</code> with <code>camunda.bpm</code></td><td>Properties without a matching prefix are silently ignored</td><td>Operaton needs <code>operaton.bpm</code>, CIB seven keeps <code>camunda.bpm</code></td></tr>
<tr><td><code>camunda.cfg.xml</code> in tests</td><td>Class names in XML</td><td>Both recipes change packages in XML files</td></tr>
</tbody>
</table>
""" + frame('warn', 'Watch out', 'Silent failures are the worst', r"""<p>A file in <code>META-INF/services</code> that was not renamed, or a property with the old prefix, does not cause a startup error. The application starts and the configuration simply does not apply. In the lab our JSON configurator stopped running after the move to CIB seven and nothing said so. That is why the inventory lists these files separately, and module 11 shows how to check them with a test.</p>""") + r"""
"""),
("Process models", r"""
<p>The fifth section of the output counts the <code>camunda:</code> attributes in every BPMN, DMN and CMMN file and lists scripts and class references:</p>
""" + code('text', "== 5. Process models\n./src/main/resources/order.bpmn: camunda:asyncBefore×1 camunda:candidateGroups×1\n    camunda:delegateExpression×1 camunda:historyTimeToLive×1 camunda:topic×1 camunda:type×1") + r"""
<p>For a fork migration this section usually brings good news: both forks read the <code>camunda:</code> namespace, so the models stay as they are. We checked it live: the process definition deployed by Camunda kept running on Operaton and on CIB seven, and the same file deployed again did not create a new version. There are, however, three things worth catching in the models:</p>
<ol>
<li><strong>Scripts.</strong> The <code>scriptFormat</code> attribute says which language a script is in. JavaScript in Camunda 7 on Java 17 and 21 does not work without an extra script engine, and the forks moved to GraalJS in newer versions. CIB seven 3.0 also changes the type of numbers in JavaScript scripts and blocks some expressions by default. Every script in a model is an item to test.</li>
<li><strong>Class references.</strong> A <code>camunda:class</code> with a class name from the <code>org.camunda</code> package stops working after the migration, because that class no longer exists. It is rare, but it happens with built-in listeners or classes from extensions.</li>
<li><strong>External resources.</strong> <code>camunda:resource</code> points to a script or form file. Those files have to move together with the model.</li>
</ol>
""" + frame('c7', 'Operaton', 'Two namespaces', r"""<p>Operaton has its own namespace, <code>http://operaton.org/schema/1.0/bpmn</code>, but it also reads <code>camunda:</code>. Rewriting the models is not needed for the migration. Module 7 shows when it is worth doing and what happens to the modeler then.</p>""") + r"""
"""),
("The database and data in flight", r"""
<p>Code can be rewritten in a day, but the data in the database stays. The second part of the inventory is a few SQL queries that show what the new engine will find in the database at the moment of the switch:</p>
""" + code('sql', C['SQL']) + r"""
<p>On the order application's database, in its state just before the migration, the result looks like this:</p>
""" + code('text', C['OUT_SQL']) + r"""
<ol>
<li><strong>Schema version 7.24.0.</strong> This is a prerequisite for both forks. An older database first needs an update within Camunda 7, which module 4 covers.</li>
<li><strong>Three jobs are waiting.</strong> Two timers and one asynchronous continuation will be run by the new engine, in its threads and with its classes. If a job's handler depends on code the migration changed, this is where the error will appear.</li>
<li><strong><code>serializable</code> variables with a class name.</strong> Three variables of type <code>shop.Order</code> stored with Java serialization. Our class lives in the application's package, so the migration does not change it, but if it were in an <code>org.camunda</code> package, the new engine could not read the variable. Module 9 checks that case live.</li>
<li><strong>No foreign tables.</strong> The last query shows tables without the <code>ACT_</code> prefix. Our database has none before the migration; after starting CIB seven 2.2 there were nine. Know the starting state, so that after the migration you know what the new engine added.</li>
</ol>
"""),
("A list of risks from the inventory", r"""
<p>The last step turns the results of the script and the queries into a list of risks. Each item gets a rating and the course module that resolves it. For the order application the list looks like this:</p>
<table>
<thead><tr><th>Item</th><th>Risk</th><th>Why</th><th>Module</th></tr></thead>
<tbody>
<tr><td>8 <code>org.camunda</code> dependencies</td><td>Low</td><td>The recipes have a mapping; versions and test artifacts need checking</td><td>5, 6</td></tr>
<tr><td>Imports from the public API</td><td>Low</td><td>The package change is automatic</td><td>5, 6</td></tr>
<tr><td><code>AuditPlugin</code> with <code>impl</code> classes</td><td>Medium</td><td>The internal API may differ between forks and versions</td><td>5, 6, 11</td></tr>
<tr><td>File in <code>META-INF/services</code></td><td>High</td><td>A silent failure, the configurator stops working without a message</td><td>5, 6, 11</td></tr>
<tr><td><code>application.yaml</code> with the <code>camunda.bpm</code> prefix</td><td>Medium</td><td>In Operaton the old properties are ignored</td><td>5, 7</td></tr>
<tr><td>Model <code>order.bpmn</code></td><td>Low</td><td>Only standard attributes, no scripts</td><td>7</td></tr>
<tr><td><code>ShipWorker</code> with the external task client</td><td>Medium</td><td>The client may stay on the old library, a decision is needed</td><td>10</td></tr>
<tr><td>3 running instances, 3 jobs</td><td>Medium</td><td>They must be completed by the new engine</td><td>8, 9</td></tr>
<tr><td>Variables with Java serialization</td><td>Medium</td><td>Class names in the database</td><td>9</td></tr>
<tr><td>Tests with <code>camunda-bpm-assert</code></td><td>Medium</td><td>The forks split their test artifacts differently</td><td>11</td></tr>
</tbody>
</table>
<p>In a real system the list will be longer, but the pattern holds: the high-risk items are the ones that break silently, not the ones that give a compilation error. A compilation error is the best thing that can happen in a migration, because you see it immediately.</p>
""" + frame('prod', 'From a real project', 'Look beyond the repository', r"""<p>Ask the teams that integrate with the process whether they call the engine's REST API. Check the API gateway configuration or the access logs for the <code>/engine-rest</code> path. A client nobody knew about usually shows up in the first hour after the switch, when the address or the authentication changes.</p>""") + r"""
"""),
],
quiz=[
("Which inventory category is skipped most often?", ["Maven dependencies", "External clients and data in the database", "Imports", "Tests"], 1, "They are not visible in the application repository."),
("Why are classes from impl packages risky?", ["They are paid", "They are internal API that the forks may change", "They do not compile on Java 21", "The recipes delete them"], 1, "Operaton 2.1 and 2.2 have already changed part of the internal API."),
("What happens when a file in META-INF/services has the old interface name?", ["The application does not start", "The class is not loaded and nothing says so", "The recipe reports an error", "The engine enters a safe mode"], 1, "It is a silent failure."),
("Do BPMN models with camunda: attributes have to be rewritten when moving to a fork?", ["Yes, always", "No, both forks read the camunda: namespace", "Only on CIB seven", "Only DMN files"], 1, "Models stay unchanged; scripts and class references need attention."),
("What does the TEXT2_ column of ACT_RU_VARIABLE hold for a serializable variable?", ["Its size", "The object's class name", "The date it was written", "Its owner"], 1, "For Java serialization it is the class name, for example shop.Order."),
("Which items get a high risk rating?", ["Those that give a compilation error", "Those that break silently", "Dependencies from the BOM", "Models without scripts"], 1, "A compilation error is visible at once, a silent failure is not."),
],
)
