import os, runpy
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm12_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=12, t="Maintaining the fork", short="Maintenance", track="After the migration",
intro="The migration ends on the day of the switch, and maintenance only begins there. This module shows where each fork's fixes come from and what a user without a contract gets, what an update within a line looks like on a real database, what the official images and the Run distribution contain, and what to watch to know whether the project your system stands on is doing well.",
lessons=[
("Release lines: what the community gets", r"""
<p>Both forks release new versions regularly, but at a very different pace and on different terms. This is the most important difference for maintenance, and it is easy to miss when choosing, because it only shows in the release calendar.</p>
<table>
<thead><tr><th></th><th>Operaton</th><th>CIB seven</th></tr></thead>
<tbody>
<tr><td>Pace</td><td>A patch release every month (2.2.0 in October 2026, 2.2.3 on 18 December)</td><td>A main release twice a year, in May and November (2.2.0 on 31 May, 3.0.0 on 20 November 2026)</td></tr>
<tr><td>Patches for everyone</td><td>Yes: every release in Maven Central and Docker Hub</td><td>No: 2.2.1 to 2.2.6 and 3.0.1 came out as Community+ and Enterprise</td></tr>
<tr><td>Where patches come from</td><td>Maven Central</td><td><code>artifacts.cibseven.org</code>, repositories that need credentials</td></tr>
<tr><td>Supported lines</td><td>Only the latest (2.2.x); 2.1.x and 1.1.x have ended</td><td>3.0.x latest, 2.2.x and 2.1.x in maintenance (until 2027), 2.0.x ended</td></tr>
</tbody>
</table>
<p>In practice this means two different strategies. An Operaton user gets security fixes for free, but only in the latest line, so they have to keep up with it and move to the next minor version every few months, sometimes together with a new Spring Boot (2.0 brought Spring Boot 4). A CIB seven user without a contract gets new versions twice a year, with no fixes in between. Long support for older lines exists, but behind credentials for the Community+ or Enterprise repository, whose terms the public documentation does not describe.</p>
""" + code('text', C['TAGS']) + r"""
<p>The same difference shows in the Docker Hub images: Operaton has a tag for every patch and every Java version, CIB seven only for main releases. When planning, write down in the system's documentation which path applies: either regular moves to new minor versions, or a contract that provides fixes for the line the system runs on.</p>
""" + frame('warn', 'Watch out', 'The same situation as with Camunda 7', r"""<p>The last years of Camunda 7 Community looked much like the CIB seven model: minor releases for everyone, patches only in the Enterprise edition (module 1 of the C7 course). If you are migrating away from Camunda because the fixes ran out, choose consciously whether you want the same arrangement again.</p>""") + r"""
"""),
("A patch update in practice", r"""
<p>The most frequent maintenance task is an update within a line, for example from Operaton 2.2.2 to 2.2.3. We checked it on a copy of the database from module 4: Run 2.2.2 took over the database after Camunda, we completed one task on it, then stopped it and started 2.2.3 on the same database.</p>
""" + code('text', C['PATCH_RUN']) + r"""
<p>The outage lasted 14 seconds, the schema did not change, and tasks created by three different engines (Camunda, 2.2.2 and 2.2.3) waited in the same queue. Patch releases have no database scripts, so with several nodes you can also replace them one at a time, with no outage for users, just as with Camunda 7 patch releases.</p>
<p>More interesting is what changed inside. We compared the library lists of both distributions:</p>
""" + code('text', C['PATCH_LIBS']) + r"""
<p>A patch release of the engine is largely new versions of third-party libraries, including Spring Boot, Spring and Tomcat. In an application with an embedded engine, the same only happens when you raise the fork version and Spring Boot together. The fork's BOM alone will not change the Spring Boot version, which comes from the project's parent.</p>
<ol>
<li><strong>Read the release notes.</strong> Look for behaviour changes and new defaults, not just the list of fixes.</li>
<li><strong>Raise the fork and Spring Boot together.</strong> To the version the fork was tested with (for Operaton 2.2.3 that is Spring Boot 4.1.4).</li>
<li><strong>Run the tests and compare the results.</strong> The script from module 11 works for this unchanged.</li>
<li><strong>Check for database scripts.</strong> There should be none within a line; if there are, proceed as in module 8.</li>
<li><strong>Replace nodes one at a time.</strong> With a single node, the outage is the application's start time.</li>
</ol>
"""),
("Images and the Run distribution", r"""
<p>The official Camunda 7 image disappeared from Docker Hub, and both forks have their own. The lab had no Docker, so we read the image configuration through the registry API, unpacked their layers and started the Run distribution found in them with plain Java:</p>
""" + code('text', C['IMAGES']) + r"""
<p>Both images look like the Camunda image they grew out of: Alpine, <code>tini</code> as the init process, an unprivileged user and the same <code>DB_URL</code>, <code>DB_USERNAME</code>, <code>DB_PASSWORD</code> variables. If you ran Camunda Run in a container, you will mostly change the image name. CIB seven even kept the <code>camunda</code> user and the <code>/camunda</code> directory, which makes moving volumes and scripts easier.</p>
<p>The differences are in the extras. The CIB seven image is larger mainly because of the AI connector and MCP server libraries (217 MB), switched on with the <code>AI_AGENT_ENABLED</code> variable. Operaton has separate tags for Java 17, 21 and 25, and the default image runs on Java 17. For metrics, Operaton adds the JMX Prometheus agent and CIB seven the OpenTelemetry agent.</p>
""" + frame('c7', 'Operaton and CIB seven', 'Run does not contain your code', r"""<p>Run is a ready engine without application code. Java delegates, listeners and your own plugins have to be added as a JAR in <code>configuration/userlib</code> or moved to external workers. If the system on Camunda 7 was a Spring Boot application with an embedded engine, the natural path is the same application on the fork (modules 5 and 6), not Run.</p>""") + r"""
"""),
("Run on a database after Camunda: the defaults", r"""
<p>The Run distribution has two modes: the default one, meant for trying things out, and the production one, switched on with the <code>--production</code> flag. We started both forks in default mode on a copy of the database after Camunda, as someone might do who just wants to see whether the fork starts on their data:</p>
""" + code('text', C['RUN_DEFAULT']) + r"""
<p>In both forks the default mode deploys the sample invoice application to the database and starts eight of its instances. On a copy that is just clutter, but on a production database these would be foreign definitions and instances visible in Cockpit and in reports. In CIB seven the default mode also uses <code>pseudo</code> authentication, which lets a request through with no password and with a wrong password, and creates fifteen web client tables without an entry in the schema log (we saw the same in module 8). The production mode looks completely different:</p>
""" + code('text', C['RUN_PROD']) + r"""
<p>The password of the <code>demo</code> user from Camunda's tables works in both forks, and an anonymous request gets 401. The <code>production.yml</code> file also turns on authorizations, the password policy and type checks on deserialization, with empty <code>deserialization-allowed-packages</code> and <code>deserialization-allowed-classes</code> lists. If the system has Java variables from Camunda (module 9), fill these lists deliberately or convert the variables to JSON first.</p>
""" + frame('tip', 'Good practice', 'Always with --production and your own file', r"""<p>On any database with real data, start Run with the <code>--production</code> flag and your own copy of <code>production.yml</code>. In CIB seven, set a fixed web client <code>jwtSecret</code>: the default mode writes a random key into the <code>configuration/userlib</code> directory, which in a container without a volume is created afresh at every start, and every replica then has a different key.</p>""") + r"""
"""),
("Monitoring, security and project health", r"""
<p>Monitoring after the migration looks almost the same as on Camunda. In Run both forks have an <code>/actuator/health</code> endpoint with <code>liveness</code> and <code>readiness</code> groups for Kubernetes probes, the same metrics REST (<code>/engine-rest/metrics</code>), the same incident tables and the same queries for jobs with exhausted retries. The names in the logs change (<code>org.operaton.bpm</code>, <code>org.cibseven.bpm</code>), so filters and alerts based on logger names have to be fixed together with the code. Message codes such as <code>ENGINE-14006</code> stayed the same.</p>
<p>Tracking security needs two sources. The first is the fork's advisories: both take reports through GitHub Security Advisories and publish them there. The second is third-party libraries, which matter more than the engine itself with a fork, because that is where vulnerabilities appear most often. The bill of materials shipped with the distribution helps:</p>
""" + code('text', C['SBOM']) + r"""
<p>You can feed this file to a vulnerability scanner instead of building your own list. In an application with an embedded engine, the CycloneDX Maven plugin generates the same list.</p>
<table>
<thead><tr><th>Signal</th><th>Operaton (December 2026)</th><th>CIB seven (December 2026)</th></tr></thead>
<tbody>
<tr><td>Who develops it</td><td>A community of volunteers, 18 people in the last 6 months</td><td>The company CIB software GmbH, 18 people, almost all from cib.de</td></tr>
<tr><td>Activity</td><td>505 commits by people and 477 by bots in 6 months</td><td>262 commits in 6 months</td></tr>
<tr><td>Promise in the security policy</td><td>No guaranteed timelines, fixes for the latest version</td><td>A pointer to the security guide; long support in the company's offer</td></tr>
<tr><td>Commercial support</td><td>We found no offer in the project's documents</td><td>Enterprise and Community+ from CIB</td></tr>
</tbody>
</table>
<p>These numbers are a snapshot of one day. Check them every quarter together with the dependency review: release pace, response time to security reports, the number of active people outside a single company. A drop in any of them is a signal to return earlier to the plan of moving to Camunda 8 or another engine, which the next module talks about.</p>
"""),
],
quiz=[
("Where does a CIB seven user without a contract get fixes between main releases?", ["From Maven Central", "Nowhere: patch versions come out as Community+ and Enterprise", "From Docker Hub", "From GitHub Releases"], 1, "Only the May and November releases are public."),
("Which Operaton line does the project maintain?", ["All since 1.0", "Only the latest (2.2.x)", "1.1.x and 2.2.x", "Only LTS versions"], 1, "2.1.x and 1.1.x are end of life."),
("What did the Operaton 2.2.2 → 2.2.3 update change in the database?", ["It added tables", "Nothing: no new entry in the schema log", "It needed a script", "It changed indexes"], 1, "The outage lasted 14 s and the tasks kept waiting."),
("What was a large part of the changes in patch release 2.2.3?", ["New tables", "49 new versions of third-party libraries, including Spring Boot and Tomcat", "A new modeler", "A REST API change"], 1, "With an embedded engine you also have to raise Spring Boot."),
("What does Run of both forks do in default mode on your database?", ["Nothing", "Deploys the sample invoice application and starts its instances", "Cleans the history", "Refuses to start"], 1, "On a database with real data, use --production."),
("How does CIB seven Run REST behave in default mode (auth: pseudo)?", ["Requires a correct password", "Lets a request through with no password and with a wrong password", "Requires a JWT token", "Turns REST off"], 1, "In --production mode an anonymous request gets 401."),
("What needs fixing in monitoring after the migration?", ["ENGINE- codes", "Filters based on logger names (org.camunda → org.operaton / org.cibseven)", "Actuator probes", "The metrics REST"], 1, "Message codes stayed the same."),
],
)
