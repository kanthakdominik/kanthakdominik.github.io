import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm19_code.py'))
code = C['code']

M = dict(
n=19, t="Security", short="Security", track="Production and wrap-up",
intro="The generated process and task endpoints have no protection until you add it, and in user tasks the identity comes from query parameters. In this module we put the payment service behind Keycloak with OIDC and check what that really changes. It turns out that logging in is not enough: the engine keeps trusting the user and group parameters until you turn on a separate Kogito property. Then we add roles for administrative operations, impersonation for an administrator, and work around a trap in Quarkus permissions.",
lessons=[
("Everything is open by default", r"""
<p>We start from the service of module 17, where the <code>ManualCheck</code> task is now assigned to the <code>ops</code> group through <code>GroupId</code>. It has no security extension at all. Here is what anyone who can reach port 8080 can do:</p>
""" + code('text', C['OPEN']) + r"""
<p>An anonymous call started the process and then, by putting <code>user=olek&amp;group=ops</code> in the URL, claimed and completed the task that was meant for the operations team. The engine recorded olek as the owner, although olek did nothing. In module 7 we saw that the <code>user</code> and <code>group</code> parameters are used to check task permissions. Without authentication they are just a statement anyone can type.</p>
<table>
<thead><tr><th>Endpoint</th><th>What it allows without protection</th></tr></thead>
<tbody>
<tr><td><code>POST /payment</code>, <code>PUT/PATCH /payment/{id}</code></td><td>Starting instances and changing their variables</td></tr>
<tr><td><code>DELETE /payment/{id}</code></td><td>Aborting any instance</td></tr>
<tr><td><code>/usertasks/instance</code></td><td>Reading, claiming and completing tasks as any user</td></tr>
<tr><td><code>/management/processes/...</code></td><td>Retrying and skipping nodes, aborting instances</td></tr>
<tr><td><code>/graphql</code> in the compact architecture</td><td>Reading the history of all instances and their variables</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>Authentication is part of the platform</b></div><p>Camunda 8 requires a token from Identity or an external OIDC provider for the Orchestration Cluster API and has resource-level authorizations. In Camunda 7 the REST API also starts unprotected, but the engine has its own authorization service with permissions on definitions, instances and tasks. In Apache KIE you add protection yourself, with Quarkus tools.</p></aside>
"""),
("Logging in with OIDC", r"""
<p>The simplest way to get real tokens is Keycloak in development mode with a realm imported from a file. The course realm has three roles and three users: anna is a clerk, olek belongs to the ops team, admin administers:</p>
""" + code('json', C['REALM']) + code('text', C['KC_RUN']) + r"""
<p>On the service side you need the <code>quarkus-oidc</code> extension and a few properties. The <code>service</code> application type means the service only checks tokens in the <code>Authorization</code> header and does not redirect to a login page:</p>
""" + code('xml', C['POM_OIDC']) + code('properties', C['PROPS_OIDC']) + r"""
<ol>
<li><strong>The <code>all</code> permission requires login on every path.</strong> That covers processes, tasks, management and the OpenAPI document.</li>
<li><strong>Health probes stay open.</strong> Kubernetes has no token, so <code>/q/health/*</code> gets the <code>permit</code> policy. The more specific path wins over <code>/*</code>.</li>
<li><strong>The client secret should not sit in the file.</strong> In a container you pass it in the <code>QUARKUS_OIDC_CREDENTIALS_SECRET</code> variable.</li>
</ol>
<p>We get test tokens with a short script that uses the password grant. In a real application the token comes from the frontend after the user logs in:</p>
""" + code('sh', C['TOK']) + code('text', C['TOKEN_CLAIMS']) + r"""
<p>Anna's token carries her name in <code>preferred_username</code> and the realm roles in <code>realm_access.roles</code>. Quarkus reads the roles from there without extra configuration. The result after restarting the service:</p>
""" + code('text', C['OIDC_RUN']) + r"""
<p>Without a token and with a made-up token the service answers 401, the health probe works without login, and anna with a valid token starts the process.</p>
"""),
("Identity in tasks", r"""
<p>The service now requires a token, so it looks as if the problem from the first lesson is gone. Let us check what logged-in anna, who is not in the <code>ops</code> group, can do:</p>
""" + code('text', C['IMPOSTOR']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Trap</span><b>A logged-in user still supplies any identity</b></div><p>Without parameters anna's task list is empty, because the engine used her identity from the token. But adding <code>user=olek&amp;group=ops</code> is enough to see, claim and complete olek's task. Logging in only confirms that someone is a user of the system. The engine still trusts the URL parameters more than the token.</p></div>
<p>Whom the engine trusts is controlled by a Kogito property that is off by default. You can set it at run time, without a rebuild:</p>
""" + code('properties', C['PROPS_AUTH']) + code('text', C['AUTH_ON']) + r"""
<table>
<thead><tr><th>Attempt</th><th><code>auth.enabled=false</code></th><th><code>auth.enabled=true</code></th></tr></thead>
<tbody>
<tr><td>anna lists tasks with <code>user=olek&amp;group=ops</code></td><td>1 task</td><td>Empty list, parameters ignored</td></tr>
<tr><td>olek lists tasks without parameters</td><td>From the token</td><td>1 task, role <code>ops</code> acts as a group</td></tr>
<tr><td>anna claims the task as olek</td><td>200, owner olek</td><td>403 with a not-authorized message</td></tr>
<tr><td>anna reads one task by id</td><td>200</td><td>200</td></tr>
</tbody>
</table>
<p>Token roles become engine groups, so a task's <code>GroupId</code> must match a role name in Keycloak. The old task API on the process URLs applies the same rules:</p>
""" + code('text', C['OLD_API']) + r"""
<p>One thing stays open: a single task read by its id returns 200 to every logged-in user, as in module 7. The task does not show up on anna's list, but if she knows its id she will see its inputs, including the amount.</p>
"""),
("Roles and impersonation", r"""
<p>Even with task identity turned on, anna can do quite a few things that should not belong to a clerk:</p>
""" + code('text', C['STILL_OPEN']) + r"""
<p>Aborting an instance, management operations and the list of all instances with their variables only require a login. The engine has no permissions on process instances, so we close these paths with Quarkus role policies. Along the way we let the administrator impersonate others in tasks, so they can help when someone is on leave:</p>
""" + code('properties', C['PROPS_ROLES']) + r"""
<p>After the restart anna could not even start a process:</p>
""" + code('text', C['METHOD_TRAP']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Trap</span><b>A permission with methods blocks the other methods</b></div><p>The <code>abort</code> permission covers the <code>/payment/*</code> path, which also includes <code>/payment</code> itself, and lists only the <code>DELETE</code> method. When the most specific path has only method-restricted permissions, Quarkus rejects every other method instead of falling back to the general <code>/*</code>. POST and GET got 403 for everyone.</p></div>
<p>The fix is a second permission for the same path, with the remaining methods:</p>
""" + code('properties', C['PROPS_FIX']) + code('text', C['ROLES_RUN']) + r"""
<ol>
<li><strong>Aborting and management belong to admin.</strong> anna gets 403 on <code>DELETE</code> and <code>/management</code>, admin gets 200.</li>
<li><strong>Admin without parameters sees their own tasks.</strong> They are not in the <code>ops</code> group, so their list is empty.</li>
<li><strong>With parameters admin acts as olek.</strong> The <code>admin</code> role is on the list of roles allowed to impersonate, so the engine uses the identity from the URL.</li>
<li><strong>anna with parameters gets an empty list.</strong> The engine silently ignores the attempt instead of returning 403.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>Authorizations instead of paths</b></div><p>In Camunda you grant permissions on resources: a process definition, an instance, a task, with access types such as read or update. In Apache KIE the engine checks task permissions from the assignment, and everything else you secure at the HTTP path level. That way you cannot say that anna sees only her own process instances. You have to write that in your own endpoint.</p></aside>
"""),
("Pre-production checklist", r"""
<p>Here are the conclusions of this module and the earlier ones, in the order worth checking them before exposing the service:</p>
<table>
<thead><tr><th>Check</th><th>Why</th></tr></thead>
<tbody>
<tr><td>The OIDC extension and an <code>authenticated</code> permission for <code>/*</code></td><td>Without it, anyone who reaches the port controls the processes</td></tr>
<tr><td><code>kogito.security.auth.enabled=true</code></td><td>Otherwise a logged-in user supplies any identity in the parameters</td></tr>
<tr><td>Role names in Keycloak equal to <code>GroupId</code> in the models</td><td>Token roles are engine groups</td></tr>
<tr><td>Role policies for <code>DELETE</code>, <code>/management</code> and <code>/graphql</code></td><td>The engine has no permissions on instances</td></tr>
<tr><td>Every path with a method permission also has a permission for the other methods</td><td>Otherwise Quarkus rejects the remaining methods</td></tr>
<tr><td>Impersonation only for a narrow role</td><td>A role on the list can act as any user</td></tr>
<tr><td>Health probes open, the rest of <code>/q</code> closed</td><td>The OpenAPI document and metrics reveal the structure of the service</td></tr>
<tr><td>The client secret in an environment variable</td><td>The <code>application.properties</code> file ends up in the image and the repository</td></tr>
<tr><td>The management console with its own OIDC client</td><td>Without an OIDC client it shows "Unknown user" (module 15), and a secured service accepts only calls with a token</td></tr>
</tbody>
</table>
<p>The most important conclusion is about the split of responsibility. Quarkus answers who is calling the service and whether they have the role for a given path. The engine only answers whether a given user may perform a transition on a particular task. Everything in between, for example who sees which instances, is your code.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Test with another user's token</b></div><p>Every problem in this module showed up only when someone tried to do something with another account or another id. Write process security tests the same way: get tokens for two roles and check that the second role gets a 403 or an empty list where it should.</p></aside>
"""),
],
quiz=[
("Where does the engine take the task user from in an unsecured service?", ["From the token", "From the user and group parameters in the URL", "From the Host header", "From the HTTP session"], 1, "Anyone can type any value."),
("What does quarkus.oidc.application-type=service mean?", ["Login through a redirect to Keycloak", "The service only checks tokens in the Authorization header", "OIDC disabled", "Client mode"], 1, "No redirects to a login page."),
("What does kogito.security.auth.enabled=true change?", ["It enables OIDC", "The engine takes the identity from the token and ignores the user and group parameters", "It encrypts variables", "It disables the old task API"], 1, "It is false by default."),
("How does the engine treat token roles?", ["It ignores them", "As groups, compared with the task GroupId", "As ActorId", "Only for admin"], 1, "The ops role gave access to the ops group task."),
("What happened after adding a permission with methods=DELETE for /payment/*?", ["Nothing", "Other methods on /payment started getting 403", "DELETE stopped working", "The service did not start"], 1, "You need a second permission with the remaining methods."),
("What does anna get when she tries to impersonate without a listed role?", ["403", "An empty task list", "500", "Olek's tasks"], 1, "The engine silently ignores the parameters."),
("What stayed open to every logged-in user even with identity turned on?", ["Nothing", "Reading a single task by id", "Completing other people's tasks", "The /management endpoint"], 1, "GET of the task returned 200 to anna as well."),
],
)
