import os, runpy
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm10_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=10, t="REST, clients and web applications", short="REST and webapps", track="Data and the switch",
intro="Everything that talks to the engine from outside, workers, front ends, integrations and people in Cockpit, sees the fork through the REST API and the web applications. This module compares the REST responses of three engines, connects unchanged Camunda clients in Java and JavaScript to the forks, and walks through the web applications, which already look different in each fork.",
lessons=[
("/engine-rest: the same paths, two new fields", r"""
<p>The REST API is the contract between the engine and everything around it, so we checked it mechanically. A script made 25 typical calls on a copy of the same database in Camunda, Operaton and CIB seven, and recorded the status code and JSON keys of each result. Then we compared the files:</p>
""" + code('text', C['REST_KEYS']) + r"""
<p>CIB seven answers exactly like Camunda. So does Operaton, with one exception: the <code>camundaFormRef</code> field, the reference to a Camunda Forms form, is now called <code>operatonFormRef</code>. A look through the REST DTO classes in the source showed these are the only such changes in the public API:</p>
""" + code('text', C['REST_DTO']) + r"""
<p>A client that reads <code>camundaFormRef</code>, for example your own task list with Camunda Forms, will simply find the field missing after switching to Operaton, without an error. Paths, parameters, status codes and the variable format are the same everywhere, so an ordinary worker, integration or operations script works unchanged.</p>
""" + frame('warn', 'Watch out', 'No authentication by default, as in Camunda', r"""<p>The forks also took over the default REST configuration in Spring Boot, including the lack of authentication:</p>""" + code('text', C['AUTH']) + r"""<p>An anonymous deployment over REST amounts to remote code execution (module 16 of the C7 course). If Camunda had an authentication filter, check after the migration that its class and registration came across with the code; accounts and passwords in the <code>ACT_ID_*</code> tables work in the fork unchanged.</p>""") + r"""
"""),
("The Java external task client, unchanged", r"""
<p>Workers are often separate applications, deployed independently of the engine. If every one of them had to migrate together with the engine, the switch would become a large, coordinated release. So we checked whether the client from Camunda 7.24 can serve a fork without any change:</p>
""" + code('java', C['JAVA_CLIENT']) + code('text', C['JAVA_RUN']) + r"""
<p>The same unchanged client served both forks: it fetched tasks, including ones Camunda had created earlier, read the Java-serialized variable as a <code>shop.Order</code> object, and completed the tasks with a result variable. The client talks to the engine only over REST, so package names on the engine side do not concern it.</p>
<table>
<thead><tr><th>Approach</th><th>When it makes sense</th></tr></thead>
<tbody>
<tr><td>Workers stay on Camunda's client</td><td>During the switch and shortly after; workers can migrate later, one at a time</td></tr>
<tr><td>Workers move to the fork's client (<code>operaton-external-task-client</code>, <code>cibseven-external-task-client</code>)</td><td>In the end, because the Camunda 7.24 client gets no more fixes; the recipes from modules 5 and 6 make this swap automatically</td></tr>
</tbody>
</table>
"""),
("The JavaScript client and other REST clients", r"""
<p>For Node.js, Camunda published the <code>camunda-external-task-client-js</code> package. Its last version, 3.1.0, is from April 2024. We found no official counterpart from Operaton or CIB seven on npm, so we checked whether the old package is enough:</p>
""" + code('javascript', C['JS_CLIENT']) + r"""
<p>It works with both forks, for the same reason as the Java client: it is just REST. Since nobody develops it any more, it is worth having a longer-term plan, for example your own thin client on <code>fetchAndLock</code> and <code>complete</code>, which is a few dozen lines.</p>
<p>That leaves clients generated from OpenAPI and hand-written integrations. Three things to check there:</p>
<ol>
<li><strong>Fields with the engine's name.</strong> With Operaton, every use of <code>camundaFormRef</code> has to become <code>operatonFormRef</code>, and classes generated from Camunda's API description need regenerating.</li>
<li><strong>The base address.</strong> <code>/engine-rest</code> stays, but if the client also calls web application paths such as <code>/camunda/api/...</code>, in Operaton they are under <code>/operaton/api/...</code>.</li>
<li><strong>Authentication.</strong> The same accounts and passwords, because the identity tables are shared; we checked this on an account created by Camunda, whose password Operaton verified through <code>/identity/verify</code>.</li>
</ol>
"""),
("The web applications in each fork", r"""
<p>This is where the forks have diverged the most. In Camunda, Cockpit, Tasklist and Admin live under <code>/camunda/app/</code>. In the forks it looks like this:</p>
<table>
<thead><tr><th>Engine</th><th>Classic applications</th><th>New interface</th></tr></thead>
<tbody>
<tr><td>Camunda 7.24</td><td><code>/camunda/app/{cockpit,tasklist,admin}/</code></td><td>None</td></tr>
<tr><td>Operaton 2.2</td><td><code>/operaton/app/{cockpit,tasklist,admin}/</code></td><td>webapps-neo, technical preview: a separate starter and the property <code>operaton.bpm.webapp.neo.enabled</code></td></tr>
<tr><td>CIB seven 2.2</td><td><code>/camunda/app/...</code> branded CIB seven</td><td>Web client under <code>/webapp/</code></td></tr>
<tr><td>CIB seven 3.0</td><td>Removed</td><td>Only the web client under <code>/webapp/</code></td></tr>
</tbody>
</table>
<p>We checked Operaton's new interface by adding its starter next to the classic one:</p>
""" + code('text', C['NEO']) + r"""
<p>Once enabled, webapps-neo takes over the application root and answers every path nothing else handles, even the old <code>/camunda/app/...</code>. The classic Cockpit keeps working alongside. If your application has its own pages or controllers under <code>/</code>, take this into account; the new interface's path can be changed with the property <code>operaton.bpm.webapp.neo.application-path</code>.</p>
""" + code('text', C['CIB_WEB']) + r"""
<p>CIB seven 3.0 has no classic applications any more, so bookmarks, links in notification emails, reverse proxy rules and ingress entries that point at <code>/camunda/app/</code> stop working on the day you move to 3.0. In 2.2 both run side by side, which gives people time to get used to the new interface.</p>
"""),
("Plugins, forms and a checklist", r"""
<p>Web application extensions are the part no recipe can carry over completely. Server-side Cockpit and Tasklist plugins register through ServiceLoader, and the interfaces moved package: in Operaton <code>org.operaton.bpm.cockpit.plugin.spi.CockpitPlugin</code>, in CIB seven <code>org.cibseven.bpm.cockpit.plugin.spi.CockpitPlugin</code>. The recipe rewrites the Java code; the file in <code>META-INF/services</code> needs checking as in modules 5 and 6. The client side of plugins, the JavaScript Cockpit loads, uses extension points that still exist in Operaton's classic applications, but Operaton's new interface and CIB seven's web client work differently and need a separate assessment.</p>
<table>
<thead><tr><th>Item</th><th>Operaton 2.2 (classic)</th><th>CIB seven 2.2</th><th>CIB seven 3.0</th></tr></thead>
<tbody>
<tr><td>Paths in links and proxies</td><td>Change to <code>/operaton/app/</code></td><td>Unchanged</td><td>Change to <code>/webapp/</code></td></tr>
<tr><td>Server-side Cockpit plugins</td><td>New SPI package and service file name</td><td>New SPI package and service file name</td><td>To be moved to the web client</td></tr>
<tr><td>Embedded forms in Tasklist</td><td>Tasklist as in Camunda</td><td>Tasklist as in Camunda</td><td>To be checked in the web client</td></tr>
<tr><td>The <code>camundaFormRef</code> REST field</td><td>Now <code>operatonFormRef</code></td><td>Unchanged</td><td>Unchanged</td></tr>
</tbody>
</table>
<p>A checklist for this part of the migration:</p>
<ol>
<li><strong>An inventory of REST clients.</strong> Workers, front ends, integrations, operations scripts, with their addresses and the fields they use (module 3).</li>
<li><strong>Workers on the old client.</strong> They can stay during the switch; move them to the fork's client one by one, later.</li>
<li><strong>Fields with the engine's name.</strong> With Operaton, <code>camundaFormRef</code> → <code>operatonFormRef</code>.</li>
<li><strong>Web application paths.</strong> Bookmarks, links in notifications, reverse proxy, ingress, availability monitoring.</li>
<li><strong>REST authentication.</strong> The same level of protection as before the migration, checked with an anonymous request.</li>
<li><strong>Plugins and forms.</strong> A separate assessment for each extension, especially before moving to CIB seven 3.0.</li>
</ol>
"""),
],
quiz=[
("How do CIB seven 3.0's /engine-rest responses differ from Camunda 7.24's in 25 typical calls?", ["Different paths", "Not at all", "A new variable format", "Different error codes"], 1, "The files with the JSON keys were identical."),
("Which REST field was renamed in Operaton?", ["businessKey", "camundaFormRef → operatonFormRef", "processDefinitionId", "tenantId"], 1, "Plus operatonIntegration in the telemetry data."),
("Did the external task client from Camunda 7.24 serve a fork unchanged?", ["No, it needs new packages", "Yes, both forks, including a Java-serialized variable", "Only Operaton", "Only after changing the address to /operaton-rest"], 1, "The client talks to the engine only over REST."),
("Why move to the fork's client in the end?", ["The old client does not work", "The Camunda 7.24 client gets no more fixes", "The fork blocks old clients", "It is faster"], 1, "For the switch itself the old client is enough."),
("What happens after enabling webapps-neo in Operaton 2.2.3?", ["The classic Cockpit disappears", "The new interface takes over the application root, the classic one keeps working alongside", "The database has to change", "REST stops working"], 1, "It even answers /camunda/app/... paths."),
("What about /camunda/app/cockpit in CIB seven 3.0?", ["It works", "404, only the web client under /webapp/ remains", "It redirects to /operaton/app", "It needs a licence"], 1, "The classic applications were removed in 3.0."),
("Is the forks' REST protected by authentication by default in Spring Boot?", ["Yes, always", "No, as in Camunda, anonymous calls and deployments go through", "Only in CIB seven", "Only in Operaton"], 1, "Protection has to be enabled yourself."),
],
)
