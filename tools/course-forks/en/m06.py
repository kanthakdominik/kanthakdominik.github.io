import os, runpy
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm06_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=6, t="Code: migrating to CIB seven", short="Code to CIB seven", track="Code and models",
intro="CIB seven provides one OpenRewrite recipe for the migration, written in a YAML file. It behaves differently from Operaton's recipe: it is not an artifact on Maven Central, it does not change the property prefix, and it has its own habits when picking starters. This module runs it on the same order application, reads the markers it leaves in pom.xml, fixes the starters for the chosen CIB seven line and gets to a green build on version 2.2.0.",
lessons=[
("One recipe in one YAML file", r"""
<p>CIB seven's recipe lives in the <code>cibseven/cibseven-migration</code> repository as the file <code>replace-camunda-with-cibseven.yml</code>. It is a declarative OpenRewrite recipe: it contains no code, only a list of built-in recipes with parameters. It is about 2,100 lines long, but its structure is simple, and it is worth reading once before you run it:</p>
""" + code('yaml', C['RECIPE_HEAD']) + r"""
<table>
<thead><tr><th>Part of the file</th><th>What it does</th><th>What to watch for</th></tr></thead>
<tbody>
<tr><td>Maven properties</td><td>Renames <code>camunda.version</code> to <code>cibseven.version</code> and sets 2.2.0, and does the same for a few other property names</td><td>The version is fixed. If you are aiming for 3.0, change it by hand</td></tr>
<tr><td><code>spring.version</code></td><td>Sets 7.0.6, which is Spring Framework 7</td><td>This affects projects that set the property themselves. Spring 7 belongs to Spring Boot 4, so in an application on Boot 3.5 this change is a mistake</td></tr>
<tr><td>Dependencies</td><td>191 "old artifact → new" pairs for dependencies and as many for <code>dependencyManagement</code></td><td>Spring Boot starters are replaced with the variants that end in <code>-4</code> (lesson 3)</td></tr>
<tr><td>Packages and types</td><td><code>ChangePackage</code> and <code>ChangeType</code> from <code>org.camunda</code> to <code>org.cibseven</code>, recursively, plus a few exceptions for community extensions (mockito, process test coverage)</td><td>This also hits your own classes if someone once put them in an <code>org.camunda...</code> package</td></tr>
<tr><td>XML and YAML</td><td><code>FindAndReplace</code> with the expression <code>org\.camunda(?!\.feel)</code> in every <code>*.xml</code>, <code>*.yml</code> and <code>*.yaml</code> file</td><td>The FEEL engine stays in the <code>org.camunda.feel</code> package, because CIB seven uses it without renaming. Every other <code>org.camunda</code> string in these files is replaced, comments included</td></tr>
<tr><td>META-INF/services</td><td>Changes the content of every file and the name of two specific ones: the engine provider for REST and the process application EL resolver</td><td>Other files, such as the Spin configurator, keep their old names (lesson 4)</td></tr>
</tbody>
</table>
""" + frame('c7', 'CIB seven', 'What this recipe leaves out', r"""<p>The recipe does not touch the Spring Boot property prefix. That is right: CIB seven still reads <code>camunda.bpm.*</code>, because the constant <code>CamundaBpmProperties.PREFIX</code> kept its value. In Operaton the prefix change was required; here it would be a mistake.</p>""") + r"""
"""),
("Running it, and the markers in pom.xml", r"""
<p>The project's README gives a command with the file's address on GitHub Pages. The other option is a downloaded copy of the file. Both work, but the copy has to sit outside the project directory, for a reason we will see in a moment:</p>
""" + code('text', C['RUN_CMD']) + r"""
<p>On the order application the recipe ran for 25 seconds, half as long as Operaton's recipe. The log looks familiar:</p>
""" + code('text', C['RUN_LOG']) + r"""
<p>The first log line is a warning about a failed download of <code>camunda-bom:2.2.0</code>. The recipe changes the BOM's group and artifact in two steps, and between them it tries to fetch the intermediate combination, which does not exist. A trace of this stays in <code>pom.xml</code> itself:</p>
""" + code('diff', C['POM_MARKERS']) + r"""
<p>Strings of the form <code>&lt;!--~~(...)~~&gt;--&gt;</code> are OpenRewrite markers. They are XML comments, so Maven ignores them and the build does not break. They do say two things, though: next to the BOM, that the recipe could not resolve the dependency while it worked, and next to every dependency without a version, that it did not know the version from the BOM at the time of rewriting. The final coordinates are correct. Remove the markers by hand, or they will stay in the repository forever.</p>
""" + frame('warn', 'Watch out', 'A copy of the recipe inside the project rewrites itself', r"""<p>The README also shows a plugin configuration with <code>${project.basedir}/replace-camunda-with-cibseven.yml</code>. If you do that, the recipe treats its own file like any other YAML file in the project:</p>""" + code('text', C['SELF_REWRITE']) + r"""<p>Every <code>org.camunda</code> in the recipe file became <code>org.cibseven</code>, so a second run would have nothing left to look for. Keep the copy in <code>/tmp</code> or in a separate tools repository, never in the project being migrated.</p>""") + r"""
"""),
("Starters with the -4 suffix and choosing a line", r"""
<p>The recipe replaces the Spring Boot starters with the variants ending in <code>-4</code>, which are meant for Spring Boot 4. CIB seven 2.2.0 ships two sets of starters, because this line supports both Boots. The order application runs on Spring Boot 3.5.8, and after the recipe alone it compiles but does not start:</p>
""" + code('text', """$ java -jar target/orders-1.0.jar
Exception in thread "main" java.lang.NoClassDefFoundError:
  org/springframework/boot/web/servlet/support/ApplicationServletEnvironment
...
Caused by: java.lang.ClassNotFoundException:
  org.springframework.boot.web.servlet.support.ApplicationServletEnvironment""") + r"""
<p>Compilation passes because our code does not use the classes that changed. The error only appears at startup, when the Boot 4 starter reaches for a class that lives in a different package in Boot 3.5. The right starter depends on which CIB seven line you are migrating to:</p>
<table>
<thead><tr><th>CIB seven line</th><th>Application's Spring Boot</th><th>Starters</th><th>Notes</th></tr></thead>
<tbody>
<tr><td>2.1.x</td><td>3.5</td><td>No suffix</td><td>Based on Camunda 7.24, supported until May 2027</td></tr>
<tr><td>2.2.x</td><td>3.5</td><td>No suffix, the recipe's output needs a fix</td><td>The shortest path from Camunda 7.24 on Boot 3.5, supported until November 2027</td></tr>
<tr><td>2.2.x</td><td>4.0</td><td>With the <code>-4</code> suffix, as the recipe writes them</td><td>The only case where the recipe's output is right straight away</td></tr>
<tr><td>3.0.x</td><td>4.1</td><td>No suffix, but they pull in Spring Boot 4</td><td>The <code>-4</code> line is gone because Boot 3 is no longer supported. Add Jackson 3, json-path 3.0.0 and no old webapps (module 4)</td></tr>
</tbody>
</table>
<p>In our lab we chose the second option: CIB seven 2.2.0 on the same Spring Boot 3.5.8. It needed the suffix removed from two starters, <code>rest</code> and <code>webapp</code>. Moving to 3.0 is a separate step, best done only after production has switched to the fork, as module 4 describes.</p>
""" + frame('c7', 'CIB seven 3.0', 'Same code, different requirements', r"""<p>On version 3.0.0 with Spring Boot 4.1.4 the order application needed two more changes: the property <code>&lt;json-path.version&gt;3.0.0&lt;/json-path.version&gt;</code>, because without it startup fails with <code>SPIN/JACKSON-JSON-01018</code>, and a rewrite of the JSON configurator for Jackson 3, where <code>registerModule</code> no longer exists on a ready object and the mapper has to be rebuilt with <code>rebuild()</code>.</p>""") + r"""
"""),
("What the recipe does not do", r"""
<p>After the starter fix the application starts and handles orders. Two things, however, do not work as they did before the migration, and both fail silently.</p>
<h3>The Spin configurator's ServiceLoader file</h3>
<p>The recipe changed the interface our <code>JsonConfigurator</code> implements, but not the name of the file it is registered in. ServiceLoader looks for a file named after the new interface, does not find one, and the configurator is simply not loaded:</p>
""" + code('text', C['SERVICES']) + r"""
<p>Without the JSON configurator the Spin mapper has no Java date module, so the first JSON variable with a date will fail or be stored differently than before. A fault like this usually shows up only in production. Check the <code>META-INF/services</code> directory in every module and rename every file that starts with <code>org.camunda</code>.</p>
<h3>The web client's secret</h3>
<p>The <code>webapp</code> starter in CIB seven 2.2 contains a new web client that needs a secret for signing JWT tokens at startup. Without it the application does not start:</p>
""" + code('text', C['JWT']) + r"""
<p>The secret must be at least 155 characters long and valid base64. Do not write it into <code>application.yaml</code> in the repository: pass it in an environment variable or from a secrets store, like the database password. If all instances of the application are to share user sessions, they need the same secret.</p>
<h3>Artifact size</h3>
""" + code('text', C['SIZES']) + r"""
<p>The application on CIB seven 2.2.0 weighs almost twice as much as on Camunda. The list of libraries in the JAR shows where the difference comes from: the web client brings Hibernate (12 MB), its own webjar (11.9 MB), Spring Data JPA, and JDBC drivers for Oracle, DB2 and MySQL, together over 16 MB, even if the application only uses PostgreSQL. On 3.0.0 it is smaller, because the old webapps are gone. For container deployments this means more space in the registry and longer image pulls, so put it in the plan.</p>
"""),
("A green build and the two recipes compared", r"""
<p>The manual fixes on top of the commit with the recipe's output are: the markers removed, two starters without the suffix, the ServiceLoader file moved and one line with the secret:</p>
""" + code('text', C['GREEN']) + r"""
<p>The application built this way started on Camunda 7.24's database, completed order W-201 that Camunda had begun, and the log showed the line <code>JSON configurator applied</code>. With <code>schema-update: true</code>, however, CIB seven 2.2 added nine web client and modeler tables to the database; module 8 has more on that.</p>
<table>
<thead><tr><th>Aspect</th><th>Operaton's recipe</th><th>CIB seven's recipe</th></tr></thead>
<tbody>
<tr><td>Form</td><td>An artifact on Maven Central, versioned (1.0.1)</td><td>One YAML file, versioned only in the repository history</td></tr>
<tr><td>Time on the order application</td><td>About 50 s</td><td>About 25 s</td></tr>
<tr><td>Engine version after the recipe</td><td>BOM 1.0.3 hard-coded, the <code>camunda.version</code> property stays</td><td><code>cibseven.version</code> 2.2.0, property renamed</td></tr>
<tr><td>Spring Boot starters</td><td>Match the chosen line</td><td>Always <code>-4</code>, needs a fix for Boot 3.5 and for 3.0</td></tr>
<tr><td>Property prefix</td><td><code>camunda.bpm</code> → <code>operaton.bpm</code> (required)</td><td>Unchanged (correct)</td></tr>
<tr><td>ServiceLoader files</td><td>Name changed, content sometimes not</td><td>Content changed, name only for two files</td></tr>
<tr><td>Traces in files</td><td>None</td><td><code>~~(...)~~</code> markers in <code>pom.xml</code></td></tr>
<tr><td>Tests</td><td>Manual fix of the mock package</td><td>Passed unchanged</td></tr>
</tbody>
</table>
<p>The checklist from module 5 applies here too, with three additions for CIB seven:</p>
<ol>
<li><strong>The recipe copy outside the project.</strong> The GitHub Pages address or a file in <code>/tmp</code>, never in the directory of the application being migrated.</li>
<li><strong>Starters for the chosen line.</strong> The <code>-4</code> suffix only for 2.2 on Boot 4.0; remove the OpenRewrite markers from <code>pom.xml</code>.</li>
<li><strong>The web client's secret and the service files.</strong> <code>jwtSecret</code> from a secrets store, and a manual rename of every <code>META-INF/services/org.camunda.*</code> file.</li>
</ol>
"""),
],
quiz=[
("In what form does CIB seven provide its migration recipe?", ["An artifact on Maven Central", "One YAML file with a declarative recipe", "An IntelliJ plugin", "A Python script"], 1, "The file replace-camunda-with-cibseven.yml in the cibseven-migration repository."),
("Why does CIB seven's recipe not change the camunda.bpm prefix?", ["It is a bug in the recipe", "CIB seven still reads camunda.bpm.*", "A separate recipe changes the prefix", "Spring Boot changes it by itself"], 1, "The constant CamundaBpmProperties.PREFIX has the same value in CIB seven."),
("What are the <!--~~(...)~~>--> strings in pom.xml after the recipe?", ["Syntax errors that break the build", "OpenRewrite markers in XML comments, to be removed by hand", "Instructions for Maven", "New dependencies"], 1, "Maven ignores them, but they should not stay in the repository."),
("What happened to the Spring Boot 3.5 application with the -4 starters?", ["It did not compile", "It compiled, and startup ended with NoClassDefFoundError", "It worked fine", "Maven refused to download them"], 1, "The -4 starters are for Spring Boot 4."),
("Why not keep a copy of the recipe in the project directory?", ["It is too large", "The recipe rewrites its own YAML file", "Maven cannot find it", "Git rejects it"], 1, "FindAndReplace works on every *.yml file in the project."),
("What happens if the Spin configurator's META-INF/services file keeps its old name?", ["A startup error", "The configurator is silently not loaded", "A warning in the log", "CIB seven renames it by itself"], 1, "ServiceLoader looks for a file named after the new interface."),
("Which secret does the CIB seven 2.2 web client require?", ["The admin password", "jwtSecret, at least 155 characters of base64", "A licence key", "A TLS certificate"], 1, "Without it the application does not start."),
],
)
