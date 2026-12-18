M = dict(
n=9, t="User tasks, forms, identity and authorizations", short="User tasks and access", track="Java Developer + Admin",
intro="The lifecycle of a user task, kinds of forms, Tasklist and filters, the IdentityService (DB, LDAP, SSO/Keycloak), the authorization model and multi-tenancy.",
lessons=[
("The user task and its lifecycle", r"""
<pre><code class="language-xml">&lt;bpmn:userTask id=&quot;ApproveInvoice&quot; name=&quot;Approve invoice&quot;
   camunda:candidateGroups=&quot;accounting,${department}&quot;
   camunda:candidateUsers=&quot;anna,piotr&quot;
   camunda:dueDate=&quot;${invoice.dueDate}&quot;
   camunda:followUpDate=&quot;${dateTime().plusDays(1).toDate()}&quot;
   camunda:priority=&quot;${amount &gt; 10000 ? 80 : 50}&quot;
   camunda:formKey=&quot;camunda-forms:deployment:approve-invoice.form&quot;/&gt;
</code></pre>
<p>Task properties: <code>assignee</code> (who does it), <code>owner</code> (the owner when delegating), <strong>candidate users/groups</strong> (who may assign themselves; table <code>ACT_RU_IDENTITYLINK</code>), <code>dueDate</code> (deadline), <code>followUpDate</code> (when to show it/come back; used in filters), <code>priority</code> (50 by default), <code>formKey</code>, local variables.</p>
<p>The lifecycle and the API:</p>
<pre><code class="language-java">taskService.claim(taskId, &quot;anna&quot;);          // assign yourself (throws if someone already has it)
taskService.setAssignee(taskId, &quot;piotr&quot;);   // assign without a check
taskService.claim(taskId, null);            // "unclaim"
taskService.delegateTask(taskId, &quot;ewa&quot;);    // owner=anna, assignee=ewa, delegationState=PENDING
taskService.resolveTask(taskId);            // back to the owner, delegationState=RESOLVED
taskService.complete(taskId, vars);         // the process moves on (synchronously up to a wait state!)
taskService.createComment(taskId, piId, &quot;Signature missing&quot;);
taskService.createAttachment(...);
taskService.handleBpmnError(taskId, &quot;REJECTED&quot;);       // a BPMN error from a user task (newer 7.x)
taskService.handleEscalation(taskId, &quot;NEEDS_REVIEW&quot;);
</code></pre>
<p>Notes from practice:</p>
<ul>
<li><strong><code>claim</code> vs <code>setAssignee</code></strong>: claim checks that the task is not already assigned (<code>TaskAlreadyClaimedException</code>), which is right for a UI; <code>setAssignee</code> is for system assignment.</li>
<li>Candidates are <strong>groups from the IdentityService</strong> (or from the identity source, e.g. LDAP). A typo in a group name = a task nobody can see.</li>
<li><code>complete</code> runs the rest of the process in the request thread, so an error in the next service task blocks completing the task (hence <code>asyncAfter</code> on user tasks before integrations).</li>
<li>Standalone tasks (<code>taskService.newTask()</code>) are tasks without a process; rarely used.</li>
</ul>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>Since 8.5 the user task in C8 is a native engine element (the <strong>Camunda user task</strong>; before that, a job-based user task with type <code>io.camunda.zeebe:userTask</code>). Assignment: <code>zeebe:assignmentDefinition</code> (assignee, candidateGroups, candidateUsers); dates: <code>zeebe:taskSchedule</code> (dueDate, followUpDate). The task API is the Orchestration Cluster REST API / Tasklist API. The notion of delegation (owner/delegationState) does not exist.</p></aside>
"""),
("Forms", r"""
<p>C7 went through several generations of forms, and older projects often contain more than one.</p>
<table>
<thead>
<tr>
<th>Kind</th>
<th><code>formKey</code></th>
<th>Description</th>
</tr>
</thead>
<tbody>
<tr>
<td><strong>Embedded forms</strong></td>
<td><code>embedded:app:forms/approve.html</code> or <code>embedded:deployment:approve.html</code></td>
<td>HTML with <code>cam-variable-name</code>, <code>cam-variable-type</code> attributes, JS through <code>camForm</code> (AngularJS). Shown in Tasklist. The most popular kind for a long time.</td>
</tr>
<tr>
<td><strong>Generated task forms</strong></td>
<td>none (definition in <code>camunda:formData</code>)</td>
<td>fields defined in the BPMN (<code>camunda:formField id type label</code> + validators <code>required</code>, <code>minlength</code>…). Simple, limited.</td>
</tr>
<tr>
<td><strong>Camunda Forms</strong></td>
<td><code>camunda-forms:deployment:approve.form</code> or <code>camunda:formRef</code> + binding</td>
<td>JSON forms built in the Modeler (since 7.15), a format shared with C8.</td>
</tr>
<tr>
<td><strong>External task forms</strong></td>
<td><code>app:approve-invoice</code> / any URL</td>
<td>Tasklist only links to an external application.</td>
</tr>
<tr>
<td><strong>Custom frontend</strong></td>
<td>any</td>
<td>your own application (React/Angular) using the REST <code>/task</code> API. <strong>The most common in large companies.</strong></td>
</tr>
</tbody>
</table>
<p>An embedded form example:</p>
<pre><code class="language-html">&lt;form role=&quot;form&quot; name=&quot;approveForm&quot;&gt;
  &lt;input type=&quot;text&quot; cam-variable-name=&quot;invoiceNumber&quot; cam-variable-type=&quot;String&quot; readonly&gt;
  &lt;input type=&quot;checkbox&quot; cam-variable-name=&quot;approved&quot; cam-variable-type=&quot;Boolean&quot;&gt;
  &lt;script cam-script type=&quot;text/form-script&quot;&gt;
    camForm.on('submit', function(evt) { /* validation */ });
  &lt;/script&gt;
&lt;/form&gt;
</code></pre>
<p>A custom Tasklist over REST is the typical picture: <code>GET /task?candidateGroup=...&amp;assignee=...</code>, <code>GET /task/{id}/form-variables</code>, <code>POST /task/{id}/claim</code>, <code>POST /task/{id}/complete</code>. Many organisations built their own "task inboxes" integrated with the rest of their systems.</p>
"""),
("Tasklist and filters", r"""
<p>Tasklist shows tasks through <strong>filters</strong>, which are saved task queries (<code>ACT_RU_FILTER</code>):</p>
<ul>
<li>criteria (e.g. candidate group = <code>${currentUserGroups()}</code>, assignee = <code>${currentUser()}</code>, due date before <code>${now()}</code>),</li>
<li>the variables shown in the list,</li>
<li>colour, priority, automatic refresh,</li>
<li>permissions (a filter visible to groups/users through authorizations on the Filter resource).</li>
</ul>
<p>The Spring Boot starter can create a default filter: <code>camunda.bpm.filter.create: "All tasks"</code>.</p>
"""),
("Identity: IdentityService, LDAP, SSO", r"""
<p><strong>By default</strong> users, groups and memberships are in the engine database (<code>ACT_ID_*</code>), managed in Admin. Passwords are hashed (SHA-512 + salt in newer versions). In Spring Boot, <code>camunda.bpm.admin-user</code> creates an admin at startup, and the <strong><code>camunda-admin</code></strong> group has full permissions.</p>
<p>Integrations with corporate identity:</p>
<ul>
<li><strong>LDAP Identity Provider Plugin</strong> (<code>LdapIdentityProviderPlugin</code>): the engine reads users and groups from LDAP/AD (read-only; management in Admin is disabled). In addition, <code>AdministratorAuthorizationPlugin</code> grants administrator permissions to a chosen LDAP group/user.</li>
<li><strong>SSO for the webapps</strong>: the webapps have their own form login. SSO required an authentication filter (<code>ContainerBasedAuthenticationFilter</code>) with a custom <code>AuthenticationProvider</code> that reads the user from the context (e.g. Spring Security, a header from a reverse proxy).</li>
<li><strong>Keycloak</strong>: the popular community plugin <em>Keycloak Identity Provider</em> (reads users/groups from Keycloak through its Admin API) plus Spring Security OAuth2 for login. In newer versions (7.20+) Camunda added an official <strong>Spring Security OAuth2</strong> integration for the webapps in Spring Boot.</li>
<li><strong>Azure AD / Entra ID</strong>: usually through OAuth2/OIDC (Spring Security) plus a custom identity provider (or group synchronisation), because the LDAP plugin does not support Entra natively.</li>
</ul>
<pre><code class="language-java">// in code (e.g. an HTTP filter / controller): set the user context for authorization
identityService.setAuthentication(&quot;anna&quot;, List.of(&quot;accounting&quot;), List.of(&quot;tenant-pl&quot;));
try { taskService.complete(taskId); } finally { identityService.clearAuthentication(); }
</code></pre>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>Identity in C8 has been based on OIDC from the start: up to 8.7 through <strong>Management Identity + Keycloak</strong> (included in the Helm chart by default); since 8.8 the Orchestration Cluster has its own Identity with authorizations and can use an external IdP (Entra ID, Okta, Keycloak) directly. C7 identity plugins have no counterpart.</p></aside>
"""),
("Authorizations", r"""
<p><strong>Off</strong> by default: everyone logged into the webapps sees everything, and the Java API does not check permissions. To enable: <code>camunda.bpm.authorization.enabled: true</code>.</p>
<p>The model: <strong>authorization = (type, user/group, resource, resource ID, permissions)</strong>.</p>
<ul>
<li><strong>Types:</strong> <code>GLOBAL</code> (for everyone, <code>*</code>), <code>GRANT</code> (give), <code>REVOKE</code> (take away).</li>
<li><strong>Resources (examples):</strong> Application (access to Cockpit/Tasklist/Admin), Process Definition, Process Instance, Task, Historic Process Instance, Historic Task, Deployment, Decision Definition, Filter, Batch, User, Group, Tenant, Authorization, System.</li>
<li><strong>Permissions (examples):</strong> <code>READ</code>, <code>UPDATE</code>, <code>CREATE</code>, <code>DELETE</code>, <code>ACCESS</code>, <code>CREATE_INSTANCE</code>, <code>READ_INSTANCE</code>, <code>UPDATE_INSTANCE</code>, <code>READ_TASK</code>, <code>UPDATE_TASK</code>, <code>TASK_WORK</code>, <code>TASK_ASSIGN</code>, <code>READ_HISTORY</code>.</li>
<li>Resource ID: a specific one (e.g. the definition key <code>order-process</code>) or <code>*</code>.</li>
</ul>
<pre><code class="language-java">Authorization auth = authorizationService.createNewAuthorization(AUTH_TYPE_GRANT);
auth.setGroupId(&quot;accounting&quot;);
auth.setResource(Resources.PROCESS_DEFINITION);
auth.setResourceId(&quot;invoice-process&quot;);
auth.addPermission(ProcessDefinitionPermissions.READ);
auth.addPermission(ProcessDefinitionPermissions.CREATE_INSTANCE);
authorizationService.saveAuthorization(auth);
</code></pre>
<p>Behaviour you need to know:</p>
<ul>
<li>Checks only apply when there is an <strong>authenticated user</strong> in the context (<code>setAuthentication</code>). System code (e.g. a delegate in a job) runs without a user, so without checks.</li>
<li>The assignee and the candidates get <strong>default task permissions</strong> (e.g. <code>TASK_WORK</code> / <code>UPDATE</code>).</li>
<li>Authorizations have a cost: queries (e.g. the task list) get extra JOINs with <code>ACT_RU_AUTHORIZATION</code>. With thousands of entries they can slow Tasklist down.</li>
<li>REVOKE takes precedence over GRANT; user permissions over group permissions.</li>
</ul>
"""),
("Multi-tenancy", r"""
<p>Two approaches:</p>
<ol>
<li><strong>One engine, tenant identifiers</strong>: deployments, definitions, instances and tasks have a <code>TENANT_ID_</code>. A user belongs to tenants (<code>ACT_ID_TENANT_MEMBER</code>), and the engine filters the data (<em>tenant check</em>). Shared definitions for many tenants: a deployment without a tenant plus a <code>TenantIdProvider</code> that assigns the tenant to an instance at start.</li>
<li><strong>An engine/schema per tenant</strong>: full data isolation (separate databases/schemas, separate engines in one application or separate deployments). More expensive to operate, but simpler for regulatory requirements.</li>
</ol>
<pre><code class="language-java">repositoryService.createDeployment().tenantId(&quot;tenant-pl&quot;).addClasspathResource(&quot;order.bpmn&quot;).deploy();
runtimeService.createProcessInstanceByKey(&quot;order-process&quot;).processDefinitionTenantId(&quot;tenant-pl&quot;).execute();
</code></pre>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>Multi-tenancy since 8.3 (Self-Managed): a tenant ID on deployments, instances and jobs, and workers subscribe to specific tenants. Conceptually it corresponds to option 1.</p></aside>
"""),
],
quiz=[
("How does taskService.claim differ from setAssignee?", ["claim checks that the task has no assignee yet (throws TaskAlreadyClaimedException); setAssignee overwrites without a check", "claim only works in Tasklist", "setAssignee requires authorization, claim does not", "They do not differ"], 0, "Claim models \"I am taking this task\" and protects against a race between two users."),
("Authorizations are enabled, yet a JavaDelegate in a job calls runtimeService without a problem. Why?", ["Delegates always have administrator permissions", "Authorization checks only apply when there is an authenticated user in the context, and a Job Executor job has none", "Authorizations do not apply to RuntimeService", "It is a configuration error"], 1, "Authorization checks are performed for the current Authentication. System code without a user is not checked."),
("Which kind of C7 form uses cam-variable-name attributes?", ["Camunda Forms", "Embedded forms (HTML in Tasklist)", "Generated forms", "External forms"], 1, "Embedded forms are HTML with cam-* attributes and the camForm API, rendered in Tasklist (AngularJS)."),
("A company wants to log into Cockpit through Keycloak/Entra ID. How was this usually done in C7?", ["Just turn on sso=true", "Spring Security OAuth2/OIDC plus a webapp authentication filter (a custom AuthenticationProvider or the official 7.20+ integration), and for users/groups an identity provider plugin (e.g. Keycloak) or synchronisation", "Through the LDAP plugin", "It cannot be done"], 1, "The C7 webapps have their own login. SSO requires plugging in authentication from the context (OAuth2) and a source of groups for authorizations and task candidates."),
("What does followUpDate on a user task mean?", ["A deadline after which the task is closed automatically", "The date when it is worth coming back to the task, used mainly in Tasklist filters", "The task's creation date", "An escalation deadline through a timer"], 1, "followUpDate has no execution behaviour. It is an organisational attribute used in filters and sorting."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm09_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
