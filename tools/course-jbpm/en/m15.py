import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm15_code.py'))
code = C['code']

M = dict(
n=15, t="Management Console", short="Management Console", track="Data and operations",
intro="An operator will not write GraphQL queries. Apache KIE has the Management Console for that: a browser application that connects to a process service, shows instances, tasks and timers from the Data Index, and lets you act on them. In this module we run console 10.2.0 from its container image next to the service from module 14 and walk through its screens. Along the way we check which requests it sends underneath, because that decides whether an operation is safe.",
lessons=[
("Starting and connecting", r"""
<p>The console is a static application served by Apache httpd from a container image. Its configuration has only three variables: the application name and two OIDC client settings. The process service address is not given at startup:</p>
""" + code('text', C['RUN']) + r"""
<p>When you open <code>http://localhost:8280</code> the console greets you with a <em>Connect to a runtime</em> button. In the dialog you enter an alias and the process service URL. The console runs in the browser and sends requests straight to the service, so the service has to allow cross-origin requests:</p>
""" + code('text', C['CORS_EN']) + r"""
<p>After connecting, the browser tools showed the first three requests:</p>
""" + code('text', C['CONNECT']) + r"""
<ol>
<li><strong>The console first looks for OIDC in the service.</strong> It asks for the OpenID Connect configuration under <code>/q/oidc</code>. A service with OIDC turned off answers 404, so the console treats it as unsecured and shows the user <em>Unknown user</em>.</li>
<li><strong>All data goes through the service's GraphQL.</strong> In the compact architecture it is the same address as the processes. The console has no database or backend of its own.</li>
<li><strong>There can be several connections.</strong> Each process service is a separate connection with its own alias, and the service URL goes into the browser path, for example <code>/http%3A%2F%2Flocalhost%3A8080/processes</code>.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>Cockpit and Operate</b></div><p>Cockpit in Camunda 7 and Operate in Camunda 8 are part of the platform and know their engine from the start. The Management Console is a separate application that connects to any number of process services, because in Apache KIE each service is a separate engine with its own processes.</p></aside>
"""),
("The instance list and details", r"""
<p>The <em>Process Instances</em> screen shows active instances by default, with a filter on state and business key and buttons for operations on the selected rows: <em>Abort selected</em>, <em>Skip selected</em> and <em>Retry selected</em>. Each row has the process name with the business key and a link to the service endpoint.</p>
<p>Clicking an instance shows its details. The screen is made of several cards:</p>
<table>
<thead><tr><th>Card</th><th>What it shows</th></tr></thead>
<tbody>
<tr><td><em>Details</em></td><td>Name, business key, state, id, endpoint, start and last update times</td></tr>
<tr><td><em>Variables</em></td><td>Variables as a JSON tree with types, editable, with a <em>Save</em> button</td></tr>
<tr><td><em>Timeline</em></td><td>Visited nodes with times and the active node, here <em>Ship</em></td></tr>
<tr><td><em>Jobs</em></td><td>The instance's timers with state and due time, here a reminder in an hour</td></tr>
<tr><td><em>Node Trigger</em></td><td>Running a chosen node by hand</td></tr>
</tbody>
</table>
<p>Variable editing in the console uses the mutation that wiped the other variables in module 14. I corrected the customer's name in instance S-4 and checked what the console sent:</p>
""" + code('text', C['VARS']) + r"""
<p>The console sends the full set of variables, not just the changed one, so nothing was lost. The amount went out as <code>250</code> instead of <code>250.0</code>, because the console shows it as an integer, but the engine converted it back to the variable's type. With fractional variables it is still worth checking the result in the service.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>A change in the console is a change in production</b></div><p>The console has no preview mode and no history of variable changes. Every <em>Save</em> changes the instance state in the service at once. Give production console access only to people who could just as well send such a request by hand.</p></aside>
"""),
("The process diagram", r"""
<p>The details screen had no diagram. The console shows one only when the service exposes process images, which is done by a separate add-on:</p>
""" + code('xml', r"""<dependency>
  <groupId>org.kie</groupId>
  <artifactId>kie-addons-quarkus-process-svg</artifactId>
</dependency>""") + r"""
<p>The add-on does not draw the diagram itself. It reads SVG files from the application resources, one per process, and for an instance it colours the visited nodes in them:</p>
""" + code('text', C['SVG_DIR']) + r"""
<p>My models came from a generator, so they had no SVG files. I exported them from bpmn-js, the same library that draws the diagrams on this site, and checked the add-on's endpoints:</p>
""" + code('text', C['SVG_RUN_EN']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Trap</span><b>The instance diagram needs an SVG from the KIE editor</b></div><p>The image of the definition worked once the DOCTYPE header was removed, but colouring an instance ended in a 500. The add-on expects a file laid out the way the Apache KIE BPMN editor exports it, and an export from bpmn-js has a different element structure.</p></div>
<p>In practice the SVG file is exported from the Apache KIE BPMN editor and placed in this folder under a name equal to the process id. If your models come from another tool, the console works, just without a diagram, and the <em>Timeline</em> card tells you where the instance is.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>A diagram from the BPMN alone</b></div><p>Cockpit and Operate draw the diagram from the model XML with bpmn-js and lay the tokens on top. They need no separate image files, so a model from any editor looks the same.</p></aside>
"""),
("Tasks and forms", r"""
<p>The <em>Tasks</em> screen shows tasks in the <code>Ready</code> and <code>Reserved</code> states. Since the service has no authentication, the console lets you choose on whose behalf you act: the <em>Impersonate</em> section takes a user name and groups. I entered <code>piotr</code> with group <code>warehouse</code>.</p>
<p>The console builds the task form itself from the task's JSON schema, but only when the task has data to fill in. For this test I added a <code>parcel</code> process with a task that has one input and two outputs:</p>
""" + code('xml', C['PARCEL_EN']) + r"""
<p>The form showed the fields <em>Fragile</em>, <em>Tracking</em> and <em>Order id</em> with the value S-4. Underneath, the console talked to the new task API from module 7:</p>
""" + code('text', C['TASK_REQ_EN']) + r"""
<ol>
<li><strong>The buttons are the allowed transitions.</strong> The console asks the service what may be done with the task and shows only those operations. For a task in <code>Ready</code> it was <em>Claim</em>, for a claimed one <em>Complete</em>, <em>Release</em> and <em>Skip</em>.</li>
<li><strong>The screen does not refresh after a claim.</strong> After <em>Claim</em> the fields stayed disabled and the button did not change until I opened the task again.</li>
<li><strong><em>Skip</em> is always at hand.</strong> As in module 7, the engine does not check whether a task may be skipped, so the button appears for every claimed task.</li>
</ol>
<p>The <em>Ship</em> task from the <code>shop</code> process has no outputs, and the console cannot handle it:</p>
""" + code('text', C['NOFORM']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Trap</span><b>A task without outputs has no buttons</b></div><p>For a task with no data the console shows only the message about a missing form, without <em>Claim</em> or <em>Complete</em>. Such a task has to be completed through the task API, or given at least one output, for example a comment field.</p></div>
"""),
("Operations and their effects", r"""
<p>The console also lets you act on instances and timers. I checked the two operations that are most common in practice: running a node by hand and aborting an instance.</p>
""" + code('text', C['OPS_EN']) + r"""
<table>
<thead><tr><th>Console operation</th><th>GraphQL mutation</th><th>What I noticed</th></tr></thead>
<tbody>
<tr><td><em>Node Trigger</em></td><td><code>NodeInstanceTrigger</code></td><td>The reminder script ran at once, and the <em>Ship</em> task is still waiting</td></tr>
<tr><td><em>Abort selected</em></td><td><code>ProcessInstanceAbort</code></td><td>Instance aborted with no confirmation, the dialog appears afterwards</td></tr>
<tr><td>Variable <em>Save</em></td><td><code>ProcessInstanceUpdateVariables</code></td><td>Sends the full set of variables, so it does not wipe the others</td></tr>
<tr><td>Task form</td><td>REST <code>/usertasks/.../transition</code></td><td>Buttons depend on the allowed transitions</td></tr>
</tbody>
</table>
<div class="call warn"><div class="call-h"><span class="tag">Note</span><b>Aborting the selection does not ask</b></div><p>The <em>Abort selected</em> button sends the mutation for all selected instances at once. The dialog listing the aborted processes appears only after the fact, with a single <em>OK</em> button. On a filtered list that selects more than you think, this is an easy way to make a mistake that cannot be undone.</p></div>
<p>The most important point, though, is identity. Without OIDC the <em>Impersonate</em> section lets anyone enter any user and any groups, and the service takes them from query parameters. In module 19 we turn on authentication and see how it changes the behaviour of the console and the service.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>A console without OIDC only locally</b></div><p>Treat a console connected to a service without authentication as a developer tool on your own machine. On shared environments the service and the console must have OIDC, and bulk operations are better done with a script that first shows the list of instances to change.</p></aside>
"""),
],
quiz=[
("Where do you give the process service address to console 10.2.0?", ["In an environment variable when starting the container", "In the Connect to a runtime dialog in the browser", "In the console's application.properties", "The console finds services by itself"], 1, "The image has only variables for the app name and the OIDC client."),
("What does the process service need for the console to connect?", ["Kafka", "CORS for the console's address", "A separate console database", "Keycloak"], 1, "The console runs in the browser and calls the service directly."),
("What does the Save button on instance variables send?", ["Only the changed variable", "The full set of variables via ProcessInstanceUpdateVariables", "A PATCH to the process endpoint", "Nothing, it is a preview"], 1, "That is why the other variables do not disappear."),
("Why did the console not show the instance diagram?", ["Diagrams are paid", "No process-svg add-on and no SVG from the KIE editor", "The Data Index does not know the nodes", "The browser blocks SVG"], 1, "An SVG from bpmn.io gave a 500 when colouring the instance."),
("Where does the console get the buttons for a task?", ["From console settings", "From the allowed transitions returned by /usertasks/.../transition", "From the BPMN model", "It always shows all of them"], 1, "For Ready it was Claim, for Reserved Complete, Release and Skip."),
("What did the console show for the Ship task without outputs?", ["An empty form with Complete", "The message Cannot show task form, with no buttons", "A 500 error", "The task disappeared"], 1, "Add an output or complete the task through the API."),
("What happens when you click Abort selected?", ["A confirmation dialog", "The instances are aborted at once, the dialog comes afterwards", "The instances go to a bin", "Nothing without permissions"], 1, "This operation cannot be undone."),
],
)
