import os, runpy
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm11_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=11, t="Tests after the migration", short="Tests", track="After the migration",
intro="Process tests are the best safety net when you change the engine, provided they survive the migration themselves. This module takes the test project from module 13 of the Camunda 7 course, with assertions, coverage and mocks from community extensions, and moves it to both forks. Along the way three silent traps come out that production code does not show, plus one test that passed on Camunda only by accident.",
lessons=[
("The starting point and the test libraries", r"""
<p>The project has four classes and eleven tests: the order process with mocked delegates, deliberately wrong tests that show pitfalls, a parent process with a mocked called process, and a test in a Spring Boot context. Before changing anything we record the result on Camunda. We run each class on its own, because in a full run one of them depends on the class order, as the C7 course explains:</p>
""" + code('text', C['BASELINE']) + r"""
<p>The goal of migrating tests is not a green bar but the same result as before the migration: the same tests pass, the same ones fail, with the same messages. The three errors in <code>OrderPitfallsTest</code> are intended, so they should show up after the migration too. For that we need counterparts of four libraries:</p>
<table>
<thead><tr><th>Library in Camunda 7.24</th><th>Operaton 2.2</th><th>CIB seven 2.2 / 3.0</th></tr></thead>
<tbody>
<tr><td><code>camunda-bpm-junit5</code></td><td><code>operaton-bpm-junit5</code></td><td><code>cibseven-bpm-junit5</code></td></tr>
<tr><td><code>camunda-bpm-assert</code></td><td><code>operaton-bpm-assert</code></td><td><code>cibseven-bpm-assert</code></td></tr>
<tr><td>Process test coverage (community)</td><td>Nothing under the <code>org.operaton</code> group, and our search found no counterpart</td><td><code>org.cibseven.community.process_test_coverage</code> 2.2.0</td></tr>
<tr><td><code>camunda-platform-7-mockito</code> (community)</td><td>As above, none</td><td><code>org.cibseven.community.mockito:cibseven-mockito</code> 2.2.0</td></tr>
</tbody>
</table>
<p>This table largely decides the amount of work. CIB seven moved the community extensions under its own group and releases them together with the engine, while Operaton has no such counterparts as of December 2026.</p>
"""),
("Operaton: without community extensions", r"""
<p>The Operaton recipe swapped the engine libraries and imports, but left the community extensions alone, because there is nothing to swap them for. After raising the version to 2.2.3, test compilation fails, because the old extensions reach for classes in the <code>org.camunda</code> package:</p>
""" + code('text', C['OP_RECIPE']) + r"""
<p>The extensions have to go and be replaced by what the engine itself provides. Coverage simply disappears from the report, and plain <code>ProcessEngineExtension</code> is enough for the tests. The mocked called process and the fake execution for a delegate unit test can be replaced in a dozen or so lines:</p>
""" + code('java', C['STUB']) + r"""
<p>The child process stub is an ordinary process with a single end event, built with the model API, deployed in the test and removed after each test. That last detail turned out to matter. The <code>childMissing</code> test checks what happens without the child process, and it passed on Camunda. Now it fails with <code>no processes deployed with key 'payment'</code>, which is what it should have done from the start. On Camunda it passed only because the mock from the mockito library stayed deployed after the previous test in the same class. The migration exposed a test that checked nothing.</p>
"""),
("Operaton: two silent traps in tests", r"""
<p>After removing the extensions, the first run looked like this:</p>
""" + code('text', C['OP_FIRST']) + r"""
<p>We know the error in <code>ParentMockTest</code> from the previous lesson. The error in <code>OrderSpringTest</code> is more interesting: the Spring context does not start, because the engine deploys two files with the <code>order</code> process. The test sets the deployment pattern in the <code>@SpringBootTest(properties = ...)</code> annotation with the <code>camunda.bpm</code> prefix. The recipe changes the prefix in <code>application*.yaml</code> files, but not in strings in Java code. Operaton ignores such a property and falls back to the default pattern, which also picks up the copy of the model in the test resources. Here it ended with a loud error, but the second property in the same annotation, turning off the job executor, would have been ignored silently.</p>
<p>The second trap is quieter still. The <code>OrderProcessTest</code> tests passed, even though the test engine configuration file was still called <code>camunda.cfg.xml</code>. We checked whether it was read at all by breaking the database URL in it:</p>
""" + code('text', C['CFG']) + r"""
<p>Operaton's JUnit 5 extension looks for <code>operaton.cfg.xml</code>, and if it is not there, it starts the default in-memory configuration without a warning. Tests that depend on nothing in that file keep passing, but engine plugins, the history level or your own settings from the file stop working. In our project the mocks from <code>Mocks</code> worked without the file as well, so nothing gave the problem away. After renaming the file and changing the prefix in the annotation, the result matches Camunda, except for the corrected <code>childMissing</code> test:</p>
""" + code('text', C['OP_FINAL']) + r"""
"""),
("CIB seven: the extensions come along with the recipe", r"""
<p>The CIB seven recipe knows the community extensions and swaps them together with the engine, including the coverage configuration class in the XML file:</p>
""" + code('text', C['CIB_RECIPE']) + r"""
<p>One thing is new compared with module 6. This project has the BOM version written in directly, not through the <code>camunda.version</code> property. The recipe only changes the property, so it left <code>cibseven-bom</code> at a version 7.24.0 that does not exist. Add the familiar <code>-4</code> suffix on the starter. After two fixes the result is identical to Camunda, including 90.5% coverage for the <code>OrderProcessTest</code> class:</p>
""" + code('text', C['CIB_FINAL']) + r"""
<p>The same project moved to CIB seven 3.0.0 with Spring Boot 4.1.4 after changing two versions. The community extensions have no 3.0 release yet, but version 2.2.0 works with the 3.0 engine to the extent this project uses it. With a larger test suite, check this on your own tests rather than assume it.</p>
""" + frame('c7', 'CIB seven', 'The configuration file and the prefix stay', r"""<p>Neither of Operaton's silent traps occurs in CIB seven: the default test configuration file is still called <code>camunda.cfg.xml</code>, and the Spring Boot property prefix is still <code>camunda.bpm</code>. The test in the Spring context passed without changing the annotation.</p>""") + r"""
"""),
("A comparison test and regression", r"""
<p>The most valuable thing in this module is the approach, not the fixes themselves. Tests after the migration should give the same result as before it, so we compare results, not just the number of green tests. A simple script helps: it runs each class separately and prints the counts and the first lines of the error messages. We save the Camunda result before the migration and the fork results after it, and compare them with a plain <code>diff</code>. Every difference has an explanation or is a migration bug.</p>
<table>
<thead><tr><th>Difference</th><th>What it meant in the lab</th></tr></thead>
<tbody>
<tr><td>A test stopped compiling</td><td>A library with no counterpart in the fork (Operaton: coverage, mockito)</td></tr>
<tr><td>The Spring context does not start</td><td>A property with the old prefix in test code</td></tr>
<tr><td>A test passes when it should not</td><td>The test configuration file is read under a different name</td></tr>
<tr><td>A test fails that used to pass</td><td>A hidden dependency between tests, exposed by the migration</td></tr>
</tbody>
</table>
<p>Process unit tests check models and code, but not the production database. The second layer is a regression test on a copy of the database (modules 8 and 9): start the fork, read the variables of running instances, complete a few of them and run one full pass of a new process. A checklist:</p>
<ol>
<li><strong>Baseline result.</strong> A recorded test run on Camunda, class by class, before any change.</li>
<li><strong>Library counterparts.</strong> For Operaton, a plan to replace coverage and mockito; for CIB seven, a check of the community extension versions.</li>
<li><strong>Test configuration file.</strong> For Operaton, <code>operaton.cfg.xml</code> or an explicit <code>configurationResource(...)</code>.</li>
<li><strong>Properties in code.</strong> A search for <code>camunda.bpm</code> in all Java and Kotlin files, not only in YAML.</li>
<li><strong>Comparing results.</strong> Every difference explained before moving on.</li>
<li><strong>Regression on a database copy.</strong> Running production instances completed on the fork.</li>
</ol>
"""),
],
quiz=[
("What is the goal of migrating tests?", ["All tests green", "The same result as before the migration, with the same messages", "More tests", "Faster tests"], 1, "Deliberately wrong tests should fail the same way too."),
("Does Operaton have counterparts of process test coverage and camunda-platform-7-mockito in Maven Central?", ["Yes, under org.operaton.community", "We did not find them (December 2026)", "They are built into the engine", "Yes, in operaton-bpm-assert"], 1, "CIB seven has them under org.cibseven.community."),
("Why did the childMissing test pass on Camunda?", ["It was correct", "The mockito mock stayed deployed after the previous test", "Camunda ignores a missing process", "Because of a cache"], 1, "The migration exposed a test that checked nothing."),
("What does Operaton do with a camunda.cfg.xml file in JUnit 5 tests?", ["Reads it like Camunda", "Ignores it and uses the default configuration without a warning", "Reports an error", "Renames it"], 1, "It looks for operaton.cfg.xml."),
("What does the Operaton recipe not change in tests?", ["Imports", "camunda.bpm properties in strings in Java code, e.g. in @SpringBootTest", "The junit5 dependency", "Assertions"], 1, "It changes the prefix only in application*.yaml files."),
("What did the CIB seven recipe do with a BOM written with the literal version 7.24.0?", ["Set it to 2.2.0", "Changed the artifact but left the non-existent version 7.24.0", "Removed the BOM", "Set it to 3.0.0"], 1, "The recipe only changes the camunda.version property."),
("Did the CIB seven 2.2.0 community extensions work with the 3.0.0 engine in this project?", ["No", "Yes, the result was the same", "Only coverage", "Only mockito"], 1, "There is no 3.0 release of these extensions yet."),
],
)
