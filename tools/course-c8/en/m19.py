M = dict(
n=19, t="REST API v2 and search", short="REST API v2", track="Programming",
intro="The Orchestration Cluster REST API in practice: commands and searches, filtering, sorting and paging, eventual consistency, authentication and SDKs for other languages.",
lessons=[
("One API for the cluster", r"""
<p>Since 8.8 the <strong>Orchestration Cluster REST API</strong> version 2 is the main way to talk to the cluster. It replaced the separate APIs of Operate, Tasklist and Zeebe; the old Operate and Tasklist v1 APIs were removed in 8.10. All paths start with <code>/v2</code>.</p>
<p>The endpoints fall into two groups that behave differently:</p>
<table>
<thead><tr><th></th><th>Commands</th><th>Searches and reads</th></tr></thead>
<tbody>
<tr><td>Examples</td><td>create an instance, publish a message, complete a task, resolve an incident</td><td>search instances, tasks, variables, incidents</td></tr>
<tr><td>Go to</td><td>the engine (Zeebe)</td><td>secondary storage</td></tr>
<tr><td>Consistency</td><td>immediate: the response means the command was accepted</td><td>eventual: data appears with a delay</td></tr>
</tbody>
</table>
<p>This difference explains most surprises. Completing a task and immediately searching the task list may still show the completed task. A well-designed interface updates the view locally after sending a command, instead of querying straight away.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>One database, immediate queries</b></div><p>The C7 REST API read from the same database the engine wrote to, so a query after a command always saw the change. In C8 you have to accept a brief delay or use the command's result.</p></aside>
"""),
("Search: filter, sort, pages", r"""
<p>Searches are <code>POST</code> requests with the filter in the body, because filters can be complex. The common shape:</p>
<pre><code class="language-http">POST /v2/process-instances/search
Content-Type: application/json

{
  "filter": {
    "processDefinitionId": "order",
    "state": "ACTIVE",
    "hasIncident": true
  },
  "sort": [ { "field": "startDate", "order": "DESC" } ],
  "page": { "limit": 50 }
}
</code></pre>
<p>The response contains the list of results and paging information, including a cursor to fetch the next page. For large sets use the cursor rather than an offset, because it stays stable while the data changes.</p>
<p>Field filters often accept not only equality but also operators, for example a set of values or a date range. The most frequently used searches:</p>
<ul>
<li><code>/v2/process-instances/search</code>, <code>/v2/user-tasks/search</code>,</li>
<li><code>/v2/incidents/search</code>, <code>/v2/variables/search</code>,</li>
<li><code>/v2/jobs/search</code> and job statistics for monitoring workers.</li>
</ul>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Fetch only what you will show</b></div><p>Searches return data from secondary storage, which also has to be maintained. An interface that fetches a thousand instances every second to show ten puts needless load on the store. Use limits and refresh sensibly.</p></aside>
"""),
("The most commonly used commands", r"""
<table>
<thead><tr><th>Goal</th><th>Endpoint</th></tr></thead>
<tbody>
<tr><td>Deployment</td><td><code>POST /v2/deployments</code></td></tr>
<tr><td>Starting an instance</td><td><code>POST /v2/process-instances</code></td></tr>
<tr><td>Cancellation</td><td><code>POST /v2/process-instances/{key}/cancellation</code></td></tr>
<tr><td>Message</td><td><code>POST /v2/messages/publication</code> or <code>/correlation</code></td></tr>
<tr><td>Signal</td><td><code>POST /v2/signals/broadcast</code></td></tr>
<tr><td>Variables</td><td><code>PUT /v2/element-instances/{key}/variables</code></td></tr>
<tr><td>Incident</td><td><code>POST /v2/incidents/{key}/resolution</code></td></tr>
<tr><td>User task</td><td><code>POST /v2/user-tasks/{key}/assignment</code>, <code>/completion</code></td></tr>
<tr><td>Decision</td><td><code>POST /v2/decision-definitions/evaluation</code></td></tr>
<tr><td>Jobs (without a library)</td><td><code>POST /v2/jobs/activation</code>, <code>/v2/jobs/{key}/completion</code>, <code>/failure</code>, <code>/error</code></td></tr>
</tbody>
</table>
<p>Keys in paths (<code>{key}</code>) are long numbers. In JSON the API returns them as strings, so they do not lose precision in JavaScript, which cannot store numbers of that size exactly.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A key as a number in JavaScript</b></div><p>Converting a key to the <code>number</code> type in the browser can round it, and a rounded key points to an instance that does not exist. Treat keys as text identifiers.</p></aside>
"""),
("Authentication and SDKs", r"""
<p>The way you authenticate depends on the installation:</p>
<table>
<thead><tr><th>Installation</th><th>Authentication</th></tr></thead>
<tbody>
<tr><td>Camunda 8 Run locally</td><td>none or basic, depending on the configuration</td></tr>
<tr><td>Self-Managed in production</td><td>OIDC: a token from the identity provider (e.g. Keycloak, Entra ID) for the application's client</td></tr>
<tr><td>SaaS</td><td>API client credentials created for the cluster, exchanged for a token</td></tr>
</tbody>
</table>
<p>The application obtains an OAuth token and passes it in the <code>Authorization: Bearer</code> header. Camunda's libraries fetch and refresh the token themselves once they have the client id, the secret and the provider address.</p>
<p>Besides Java, Camunda 8.10 has official SDKs for <strong>TypeScript, Python and C#</strong>, while Go and Rust are in technical preview. For other languages the REST API is entirely sufficient: it is described by an OpenAPI specification from which a client can be generated.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A worker in any language</b></div><p>A job worker is basically a loop: activate jobs, do the work, complete or report a failure. Through the REST API you can write one in any language, although a library saves you from handling retries, tokens and concurrency.</p></aside>
"""),
],
quiz=[
("Where do REST API v2 searches go?", ["To Zeebe", "To secondary storage", "To Optimize", "To Hub"], 1, "Searches read from secondary storage, so they are eventually consistent."),
("Why are searches POST requests?", ["Because they change data", "Because the filter in the body can be complex", "Because GET is disabled", "Because OAuth requires it"], 1, "The filter, sort and paging are in the request body."),
("How should you safely store instance keys in JavaScript?", ["As a number", "As a string", "As a float", "Do not store them"], 1, "Large numbers lose precision in the number type."),
("What happened to the Operate and Tasklist v1 APIs in 8.10?", ["They are still the default", "They were removed", "They exist only in SaaS", "They were renamed v3"], 1, "The old v1 APIs were removed in 8.10."),
("Which SDKs are officially supported in 8.10 besides Java?", ["Go and Rust", "TypeScript, Python and C#", "Only TypeScript", "PHP and Ruby"], 1, "Go and Rust are in technical preview."),
("What should the UI do after completing a task so it does not still show it in the list?", ["Query the search straight away", "Update the view locally based on the command result", "Reload the page", "Turn off secondary storage"], 1, "The command result is immediate; the search catches up a moment later."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm19_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
