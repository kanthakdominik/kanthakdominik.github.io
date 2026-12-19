import os, runpy
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm04_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=4, t="Before the migration: version, Java, Spring Boot", short="Before the migration", track="Preparation",
intro="A fork takes over Camunda 7.24 at a specific point of the technology stack, and its newer versions move on: Spring Boot 4, Jakarta EE 11, new Java and library versions. This module sets the prerequisites: which Camunda version to start from, which fork lines run on which Spring Boot and Java, what happens when you combine the fork migration with the move to Spring Boot 4, and how to prepare a rollback plan. We tried every path on the order application.",
lessons=[
("Camunda 7.24 first", r"""
<p>Both forks start from the same point: the code, database schema and REST API of Camunda 7.24. Operaton's documentation says it plainly: first update the application to 7.24, and only then move to the fork. That way the move to the fork is a single step in which only the code changes, not the database schema as well. You can check the schema version with one query:</p>
""" + code('text', C['SCHEMA_CHECK']) + r"""
<p>The <code>ACT_GE_SCHEMA_LOG</code> table records every schema update. Its last row is the version the database is at today. If you see 7.22 or 7.23 there, the migration has two stages, and the first one still happens entirely in the Camunda world:</p>
<ol>
<li><strong>Update the database within Camunda 7.</strong> The scripts <code>&lt;database&gt;_engine_7.22_to_7.23.sql</code> and <code>&lt;database&gt;_engine_7.23_to_7.24.sql</code> are in Camunda's SQL script package and in the engine JAR itself. Run them in order, without skipping versions, following the Camunda 7 update guide.</li>
<li><strong>The application on 7.24.0.</strong> Raise the Camunda version in <code>pom.xml</code>, read the change notes of every intermediate version and run the tests. This is an ordinary Camunda update, with no fork involved.</li>
<li><strong>Only then the fork.</strong> Once the application runs on 7.24.0 in production, the move to the fork starts from a state both projects know.</li>
</ol>
""" + frame('c7', 'CIB seven', 'Older lines based on older Camunda versions', r"""<p>CIB seven's schedule states which Camunda version each line is based on: 2.0.x on 7.23 (no longer supported), 2.1.x on 7.24. Technically you could go from 7.23 straight to CIB seven 2.0, but that line ended in November 2026. It is more sensible to reach 7.24 within Camunda and only then change the engine.</p>""") + r"""
"""),
("Java and Spring Boot in each line", r"""
<p>Camunda 7.24.0 Community Edition runs on Spring Boot 3.5 and Java 17 or 21. Within a year the forks moved that point, so the first question is whether you can change Spring Boot together with the engine or have to stay on 3.5. The matrix below collects the data from the release notes and the POM files:</p>
<table>
<thead><tr><th>Engine</th><th>Spring Boot</th><th>Java</th><th>Jackson in Spin</th><th>Support</th></tr></thead>
<tbody>
<tr><td>Camunda 7.24.0 CE</td><td>3.5</td><td>17, 21</td><td>2</td><td>No fixes</td></tr>
<tr><td>Operaton 1.1.5</td><td>3.5</td><td>17, 21</td><td>2</td><td>End of life</td></tr>
<tr><td>Operaton 2.2.3</td><td>4.1</td><td>17, 21, 25</td><td>2</td><td>Maintained</td></tr>
<tr><td>CIB seven 2.2.0</td><td>3.5 or 4.0</td><td>21 only</td><td>2</td><td>Until November 2027</td></tr>
<tr><td>CIB seven 3.0.0</td><td>4.1 only</td><td>17 to 25</td><td>3</td><td>Until May 2028</td></tr>
</tbody>
</table>
<ol>
<li><strong>Spring Boot 4 means Jakarta EE 11 and Spring Framework 7.</strong> For an application already on Spring Boot 3 (and therefore on the <code>jakarta.*</code> packages) this is usually a smaller change than the move from 2 to 3. The trouble comes from libraries that do not support Spring Boot 4 yet, so check them in the inventory.</li>
<li><strong>Java 21 in CIB seven 2.2.</strong> This line supports only Java 21; the Java 17 images were removed. An application on Java 17 has to move to 21 first.</li>
<li><strong>Jackson 3 in CIB seven 3.0.</strong> This is the biggest code change: every Jackson configuration in Spin, every Jackson 2 annotation on classes stored as JSON variables. According to the release notes, Jackson 2 annotations on variable classes are ignored in 3.0.</li>
</ol>
"""),
("Operaton 2.2 and Spring Boot 4 in one step", r"""
<p>The shortest way to a maintained Operaton version goes through Spring Boot 4.1. We checked what it costs on the order application, which had already been moved to Operaton 1.1.5 (module 5 shows how). The change in <code>pom.xml</code> is two numbers:</p>
""" + code('diff', C['OP_DIFF']) + r"""
<p>And that was enough. The application compiled, both tests passed, and started on the same database it finished an order that Camunda had begun:</p>
""" + code('text', C['OP_RUN']) + r"""
<p>Why so smooth? Operaton 2.2.3 still uses Jackson 2 in its Spin module, and its Spring Boot starter pulls in the <code>spring-boot-jackson2</code> module, which provides Jackson 2 compatibility in Spring Boot 4. Our JSON configurator with <code>JavaTimeModule</code> therefore works unchanged, as the first line of the log shows. A real application will need more changes, because Spring Boot 4 also changes its own classes and properties, but that part is not specific to the fork.</p>
""" + frame('tip', 'Tip', 'Two commits instead of one', r"""<p>Even if you take both steps at once, keep them apart in the history: first a commit with the move to Operaton (packages, dependencies), then a commit that raises Spring Boot and Operaton to 2.x. When something breaks, you see at once which change caused it.</p>""") + r"""
"""),
("CIB seven 3.0 on Spring Boot 4.1", r"""
<p>From version 3.0, CIB seven requires Spring Boot 4.1 and also moves to Jackson 3. We moved the order application from CIB seven 2.2.0 to 3.0.0 by changing the Spring Boot and engine versions. It compiled, but it did not start:</p>
""" + code('text', C['CIB_ERR']) + r"""
<p>The message is unusually good, because it says straight away what to do. The Spin module in CIB seven 3.0 needs version 3 of the <code>json-path</code> library, while Spring Boot 4.1 manages version 2.10. A project with <code>spring-boot-starter-parent</code> solves it with one property:</p>
""" + code('diff', C['CIB_POM']) + r"""
<p>The second change concerns the code that configures Jackson. In Jackson 3 the packages changed from <code>com.fasterxml.jackson</code> to <code>tools.jackson</code>, and the mapper object is immutable, so you cannot add a module to it. Instead you build a new mapper:</p>
""" + code('java', C['CIB_JACKSON2']) + code('java', C['CIB_JACKSON3']) + r"""
<p>After these two changes the application started and finished the running orders. Note the last two lines of the output: the old Cockpit answers 404, because it was removed in 3.0, and the new webclient runs under <code>/webapp/</code>.</p>
""" + code('text', C['CIB_RUN']) + frame('warn', 'Watch out', 'A -4 starter in a Spring Boot 3.5 project', r"""<p>The CIB seven recipe (module 6) switches the starters to the <code>-4</code> variants meant for Spring Boot 4, even in a Spring Boot 3.5 project. Such a project compiles without warnings and fails only at startup:</p>""" + code('text', C['SB4_FAIL']) + r"""<p>In CIB seven 2.2 the starters without a suffix are for Spring Boot 3.5 and the ones with <code>-4</code> are for Spring Boot 4.0. In 3.0 the suffix is gone, because only one Spring Boot line is left.</p>""") + r"""
"""),
("Choosing a path and a rollback plan", r"""
<p>The previous lessons give three sensible paths from Camunda 7.24 to a maintained fork version. They differ in when you pay for the move to Spring Boot 4:</p>
<table>
<thead><tr><th>Path</th><th>Steps</th><th>When to choose it</th></tr></thead>
<tbody>
<tr><td>CIB seven without changing Spring Boot</td><td>7.24 → CIB seven 2.2 (SB 3.5), later → 3.0 (SB 4.1)</td><td>When Spring Boot 4 has to wait but you want fixes quickly</td></tr>
<tr><td>Operaton in one step</td><td>7.24 → Operaton 2.2 (SB 4.1)</td><td>When Spring Boot 4 is planned anyway and the application is small or well tested</td></tr>
<tr><td>Operaton through 1.1.5</td><td>7.24 → Operaton 1.1.5 (SB 3.5) → 2.2 (SB 4.1)</td><td>When you want to separate the engine change from the stack change, and 1.1.5 is a stage of weeks, not months</td></tr>
</tbody>
</table>
<p>Whatever the path, you need a rollback plan. Because a fork does not change the tables, going back to Camunda 7.24 is technically possible, but only under conditions you must know before the switch:</p>
<ol>
<li><strong>A database backup before the fork starts.</strong> It is the only certain point of return. Everything the fork writes after starting is lost when the backup is restored, so the decision to go back has to be made quickly.</li>
<li><strong>Watch out for automatic schema changes.</strong> CIB seven 2.2 with <code>schema-update: true</code> creates its own tables. Camunda will not use them, but they do not get in its way. The forks' update scripts add rows to <code>ACT_GE_SCHEMA_LOG</code>, and newer ones add indexes. Module 8 shows how to keep these changes under control.</li>
<li><strong>The old artifact ready to deploy.</strong> The built application on Camunda 7.24 must wait in the artifact repository, not in the Git history.</li>
<li><strong>A clear rollback criterion.</strong> For example: if within two hours of the switch an incident appears that we cannot explain, we go back.</li>
</ol>
""" + frame('c7', 'Operaton and CIB seven', 'The same row id, two different versions', r"""<p>Operaton's <code>postgres_engine_7.24_to_7.25.sql</code> and CIB seven's <code>postgres_engine_7.24_to_2.1.sql</code> both add a row to <code>ACT_GE_SCHEMA_LOG</code> with the same id, <code>1400</code>, once with version 7.25.0 and once with 2.1.0. A database that has been through one fork's scripts will not accept the other's script without a manual fix. At the start the forks are interchangeable, but their schemas have already begun to drift apart.</p>""") + r"""
"""),
],
quiz=[
("From which Camunda 7 version should a fork migration start?", ["7.20", "7.22", "7.24", "Any"], 2, "Both forks take over Camunda 7.24; an older database is first updated within Camunda."),
("Where do you check the database schema version?", ["ACT_RU_EXECUTION", "ACT_GE_SCHEMA_LOG", "ACT_RE_DEPLOYMENT", "ACT_HI_OP_LOG"], 1, "The last row of ACT_GE_SCHEMA_LOG is the current version."),
("Which Java does CIB seven 2.2 support?", ["17 only", "21 only", "17 and 21", "11 and up"], 1, "The Java 17 images were removed in 2.2."),
("What had to change when moving the application from Operaton 1.1.5 to 2.2.3 with Spring Boot 4.1?", ["All delegate code", "Only the Spring Boot and Operaton versions in pom.xml", "The BPMN models", "The database schema"], 1, "Operaton's Spin still uses Jackson 2, so the configurator worked unchanged."),
("Why did CIB seven 3.0 not start straight away on Spring Boot 4.1?", ["No licence", "Spring Boot 4.1 manages json-path 2.10 while Spin needs 3.0", "Wrong PostgreSQL driver", "No Java 25"], 1, "The fix: the json-path.version property set to 3.0.0."),
("What happens in a Spring Boot 3.5 project with CIB seven starters ending in -4?", ["It does not compile", "It compiles and fails at startup", "It works correctly", "The recipe detects it"], 1, "NoClassDefFoundError only at startup."),
("Why can a database not move freely between forks after the update scripts?", ["Different table names", "Both scripts add a row with the same id 1400 to ACT_GE_SCHEMA_LOG", "Different encoding", "The forks encrypt data"], 1, "Operaton writes 7.25.0, CIB seven 2.1.0, both with id 1400."),
],
)
