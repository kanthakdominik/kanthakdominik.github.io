import os, runpy
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm05_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=5, t="Code: migrating to Operaton", short="Code to Operaton", track="Code and models",
intro="Operaton provides an OpenRewrite recipe that rewrites dependencies, packages, properties and ServiceLoader files in under a minute. This module runs it on the order application: first as a dry run, then for real, reads the result file by file and fixes what the recipe did not do or did its own way. At the end the application builds on Operaton 2.2.3, passes its tests and runs on Camunda's database.",
lessons=[
("The recipe and two ways to run it", r"""
<p>OpenRewrite is a tool for automated code refactoring: it parses Java sources, Maven, YAML and XML files, and then applies recipes, which are described changes, to them. Operaton maintains its own set of recipes in the <code>operaton/migrate-from-camunda-recipe</code> repository, published on Maven Central as <code>org.operaton:migrate-camunda-recipe</code>. Three composite recipes matter most:</p>
<table>
<thead><tr><th>Recipe</th><th>For whom</th><th>What it contains</th></tr></thead>
<tbody>
<tr><td><code>org.operaton.rewrite.MigrateFromCamunda</code></td><td>Any project</td><td>Dependencies, packages, types, constants and methods with “Camunda” in the name, XML descriptors, ServiceLoader files, deprecated APIs</td></tr>
<tr><td><code>org.operaton.rewrite.spring.MigrateSpringBootApplication</code></td><td>Spring Boot applications</td><td>All of the above plus the property prefix change <code>camunda.bpm</code> → <code>operaton.bpm</code></td></tr>
<tr><td><code>org.operaton.rewrite.quarkus.MigrateQuarkusApplication</code></td><td>Quarkus applications</td><td>Everything in the first plus Quarkus configuration</td></tr>
</tbody>
</table>
<p>There are two ways to run the recipe. The first is to add the <code>rewrite-maven-plugin</code> to <code>pom.xml</code> and run <code>mvn rewrite:run</code>. The second, handier for a one-off migration, needs no change to the project: the recipe coordinates and name are passed on the command line. Always start with <code>dryRun</code>, which changes nothing and writes the planned changes as a patch:</p>
""" + code('text', C['DRYRUN']) + r"""
<p>Recipe version 1.0.1 prepared a 220-line patch. Two things we will come back to are already visible: the file in <code>META-INF/services</code> will be moved under a new name, and the new dependencies get a version from the 1.0 line.</p>
""" + frame('tip', 'Tip', 'A clean branch before the recipe', r"""<p>Run the recipe on a clean working tree, on a separate branch. The recipe changes files in place, so <code>git diff</code> is the best way to read what it did, and <code>git checkout .</code> the quickest way to start over.</p>""") + r"""
"""),
("The run on the order application", r"""
<p>After the dry run we run the recipe for real, with the same command and the <code>run</code> goal. On the order application it takes about 50 seconds, most of it spent parsing sources. The recipe reports which of its parts changed which file:</p>
""" + code('text', C['RUN_LOG']) + r"""
<p>Ten files changed, one moved. Read the changes in three groups, because each needs a different check:</p>
""" + code('diff', C['JAVA_DIFF']) + r"""
<ol>
<li><strong>Java code.</strong> In every file only the imports changed, from <code>org.camunda.bpm</code> to <code>org.operaton.bpm</code> and from <code>org.camunda.spin</code> to <code>org.operaton.spin</code>. That includes the internal classes in <code>AuditPlugin</code>. Method bodies are untouched, because the API stayed the same.</li>
<li><strong>Configuration.</strong> The prefix in <code>application.yaml</code> changed to <code>operaton.bpm</code>, and the packages in <code>camunda.cfg.xml</code> to the new ones. The file name <code>camunda.cfg.xml</code> itself stayed, because the test looks it up by name.</li>
<li><strong>Resource files.</strong> The ServiceLoader file has a new name, <code>org.operaton.spin.spi.DataFormatConfigurator</code>. Its content is the name of our class, <code>shop.JsonConfigurator</code>, which did not change package, so it is correct.</li>
</ol>
""" + frame('c7', 'Operaton', 'A known issue with ServiceLoader files', r"""<p>The recipe documentation describes the case where a ServiceLoader file contains a class name from a Camunda package, for example a built-in data format provider. The recipe then renames the file but not its content, and the class will not be found. After every run, look in the log for warnings from <code>RenameServiceLoader</code> and open every moved file.</p>""") + r"""
"""),
("Versions the recipe cannot guess", r"""
<p>The most important change in <code>pom.xml</code> looks harmless, but it has two problems:</p>
""" + code('diff', C['POM_DIFF']) + r"""
<ol>
<li><strong>Version 1.0.3, hard-coded.</strong> Recipe 1.0.1 writes a BOM version from the 1.0 line, which in December 2026 is out of support. Instead of <code>${camunda.version}</code> there is a fixed number, so the version has to be set by hand to the one you are migrating to.</li>
<li><strong>An orphaned property.</strong> <code>camunda.version</code> stays in the <code>properties</code> section with the value 7.24.0, although nothing uses it any more. It does not break the build, but it confuses whoever opens the file a year from now. Replace it with <code>operaton.version</code> and use that in the BOM.</li>
</ol>
<p>After raising the BOM to 2.2.3 and Spring Boot to 4.1.4 (module 4), the main code compiles, but the tests do not:</p>
""" + code('text', C['TEST_ERR']) + r"""
<p>The test mocking classes, <code>Mocks</code> and <code>MockExpressionManager</code>, changed package in Operaton: from <code>engine.test.mock</code> to <code>engine.impl.mock</code>. The recipe on the repository's main branch already handles this, but the released version 1.0.1 does not yet. The fix is manual and touches two places:</p>
""" + code('diff', C['MOCK_FIX']) + frame('c7', 'Operaton 1.x', 'The JUnit 5 extension in a different artifact', r"""<p>If you migrate to the 1.x line first, you hit one more error. The recipe replaces <code>camunda-bpm-junit5</code> with <code>operaton-bpm-junit5</code>, but in Operaton 1.1.5 that artifact does not contain the <code>ProcessEngineExtension</code> class:</p>""" + code('text', C['TEST_ERR_1x']) + r"""<p>In the 1.x line the extension lives in the engine artifact with the <code>junit5</code> classifier. In 2.2.3 <code>operaton-bpm-junit5</code> depends on it itself and the problem goes away:</p>""" + code('xml', C['JUNIT_1x'])) + r"""
"""),
("The operaton.bpm prefix and configuration outside the repository", r"""
<p>The Spring Boot recipe changes the property prefix in <code>application*.yaml</code> and <code>application*.properties</code> files. What happens if a property keeps the old prefix? We checked by starting the migrated application on an empty database with the old configuration file:</p>
""" + code('text', C['PREFIX_EXP']) + r"""
<p>The application started without a warning, but the admin account was not created. Spring Boot does not report unknown properties, and Operaton reads only <code>operaton.bpm.*</code>. Every other property shares that fate: the number of job executor threads, the history level, authorization settings. On a database with Camunda's data the admin account already exists, so the problem is easy to miss when testing on a copy of production.</p>
<table>
<thead><tr><th>Where else to look for the old prefix</th><th>Form</th><th>Does the recipe see it</th></tr></thead>
<tbody>
<tr><td><code>application*.yaml</code> files in the repository</td><td><code>camunda.bpm.job-execution...</code></td><td>Yes</td></tr>
<tr><td>Environment variables in Docker Compose, Helm, Kubernetes</td><td><code>CAMUNDA_BPM_ADMIN_USER_ID</code></td><td>No</td></tr>
<tr><td>External configuration: Config Server, Vault, ConfigMap</td><td><code>camunda.bpm.*</code></td><td>No</td></tr>
<tr><td>Startup parameters in scripts</td><td><code>--camunda.bpm.database.schema-update=false</code></td><td>No</td></tr>
<tr><td>Annotations and code that read properties</td><td><code>@Value("${camunda.bpm...}")</code></td><td>Not always</td></tr>
</tbody>
</table>
""" + frame('warn', 'Watch out', 'Environment variables are properties too', r"""<p>Spring Boot turns the variable <code>CAMUNDA_BPM_DATABASE_SCHEMA_UPDATE</code> into the property <code>camunda.bpm.database.schema-update</code>. After the move to Operaton such a variable in a deployment manifest stops working, and the engine falls back to the default. Go through all deployment manifests and replace <code>CAMUNDA_BPM_</code> with <code>OPERATON_BPM_</code>.</p>""") + r"""
"""),
("A green build and a checklist", r"""
<p>After two manual fixes, the BOM version and the mock package, the build passes:</p>
""" + code('text', C['GREEN']) + r"""
<p>The whole code migration of the order application to Operaton is 23 changed lines in nine files and one moved file. The recipe did about 90% of the work. The remaining 10% are places where knowledge of a specific Operaton version matters more than a mechanical rename. The application built this way started on the Camunda 7.24 database, finished an order Camunda had begun, and the JSON configurator from the ServiceLoader file ran, as the <code>JSON configurator applied</code> line in the log shows.</p>
<p>The same order works in any project:</p>
<ol>
<li><strong>Branch and clean tree.</strong> A separate branch, no uncommitted changes.</li>
<li><strong>Dry run.</strong> <code>dryRun</code> and a read of the patch, especially <code>pom.xml</code> and moved files.</li>
<li><strong>Real run and commit.</strong> The recipe's result as its own commit, without manual fixes.</li>
<li><strong>Versions.</strong> The BOM at the target version, orphaned properties removed, Spring Boot matching the Operaton line.</li>
<li><strong>Compilation and tests.</strong> Fixes for packages the recipe does not know, each as a separate, described commit.</li>
<li><strong>ServiceLoader files.</strong> Open every moved file and check its content.</li>
<li><strong>Configuration outside the repository.</strong> Environment variables and external configuration sources with the <code>camunda.bpm</code> prefix.</li>
<li><strong>Start on a copy of the production database.</strong> Startup logs, a test of one full pass through the process, a check that plugins and configurators ran.</li>
</ol>
"""),
],
quiz=[
("Which Operaton recipe should you pick for a Spring Boot application?", ["MigrateFromCamunda", "spring.MigrateSpringBootApplication", "quarkus.MigrateQuarkusApplication", "ChangePackage"], 1, "It includes all of MigrateFromCamunda plus the property prefix change."),
("What does dryRun do?", ["Starts the application", "Writes the planned changes as a patch without changing anything", "Compiles the project", "Sends a report to Operaton"], 1, "The patch goes to target/rewrite/rewrite.patch."),
("Which BOM version did recipe 1.0.1 write?", ["${camunda.version}", "1.0.3, hard-coded", "2.2.3", "The newest from Maven Central"], 1, "The version has to be set to the target by hand."),
("Why did the tests not compile after the move to 2.2.3?", ["No JUnit", "Mocks and MockExpressionManager live in engine.impl.mock in Operaton", "Wrong Java version", "The recipe deleted the tests"], 1, "The fix is on the recipe's main branch but not in release 1.0.1."),
("What happened when Operaton ran with camunda.bpm properties on an empty database?", ["A startup error", "It started without a warning and the admin account was not created", "A warning in the log", "Operaton rewrote the properties"], 1, "Properties with the old prefix are silently ignored."),
("What will the recipe not change?", ["Java imports", "CAMUNDA_BPM_* environment variables in deployment manifests", "application.yaml", "camunda.cfg.xml"], 1, "Docker, Helm and Kubernetes manifests have to be checked by hand."),
("Which artifact contains ProcessEngineExtension in Operaton 1.1.5?", ["operaton-bpm-junit5", "operaton-engine with the junit5 classifier", "operaton-bpm-assert", "operaton-test"], 1, "In 2.2.3 operaton-bpm-junit5 depends on that artifact itself."),
],
)
