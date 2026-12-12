import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm20_code.py'))
code = C['code']

M = dict(
n=20, t="Operations and Temporal Cloud", short="Operations and Cloud", track="Production",
intro="Module 18 showed how to stand up a server and module 19 how to tune workers. This module is about day-to-day work with a running system: namespaces and retention, the limits that protect the server, batch operations, security, and finally Temporal Cloud as an alternative to running it yourself. We checked the server operations on server 1.32.3 and in the source code of that version. We have no Temporal Cloud account in this environment, so the cloud part relies on the documentation and price list from December 2026; the only thing we counted ourselves is the Actions in the histories of our own workflows.",
lessons=[
("Namespaces and retention", r"""
<p>A namespace is Temporal's unit of isolation. Workflow IDs only have to be unique within it; rate limits, retention, archival and permissions are set per namespace; and in Temporal Cloud a namespace is also the unit of billing. A typical split is one namespace per application or team and environment, for example <code>orders-prod</code> and <code>orders-staging</code>. We created a namespace, changed its retention and tried to set one that is too short:</p>
""" + code('text', C['NS']) + r"""
<p>Retention says how long the history of a closed workflow stays in the database. After that the server deletes it, the workflow disappears from the list and can no longer be queried or replayed. The lower bound comes from two dynamic configuration settings:</p>
""" + code('go', C['MIN_RET']) + r"""
<table>
<thead><tr><th>Decision</th><th>What to consider</th></tr></thead>
<tbody>
<tr><td>Retention length</td><td>How long the team needs to analyse a failure and run the reset from module 10; a longer retention simply means more data in the database</td></tr>
<tr><td>Archival</td><td>When histories must be kept longer, for example for audit, the server can move them to object storage instead of keeping them in the database</td></tr>
<tr><td>Global namespace</td><td>The <code>--global</code> flag turns on replication between clusters; it needs at least 24 hours of retention</td></tr>
<tr><td>Deletion</td><td><code>temporal operator namespace delete</code> removes the namespace with its executions; rarely done in production</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>Retention instead of history cleanup</b></div><p>In Camunda 7 history was cleaned up by the <code>historyCleanup</code> job according to each process definition's <code>historyTimeToLive</code>; in Camunda 8, data in Operate and Tasklist expires according to the index policy. Temporal sets retention for the whole namespace, with no distinction between workflow types. If different processes need very different retention, that is a sign they belong in separate namespaces.</p></aside>
"""),
("Limits and batch operations", r"""
<p>The frontend protects the rest of the cluster with per-namespace rate limits. The default <code>frontend.namespaceRPS</code> is 2400 calls per second per frontend instance, and <code>frontend.globalNamespaceRPS</code> sets a single limit for the whole cluster. To see them in action, we started a second dev server with a limit of 5 calls per second and started 40 workflows as fast as possible:</p>
""" + code('text', C['RATE']) + r"""
<ol>
<li><strong>The server rejects the excess.</strong> Bare gRPC calls got <code>RESOURCE_EXHAUSTED</code> in 35 cases out of 40. Only what fit within the limit went through.</li>
<li><strong>The SDK retries for you.</strong> The same starts through <code>WorkflowClient</code> finished without an error but took 9.3 seconds, a little over 4 starts per second. The client retried rejected calls with a growing backoff.</li>
<li><strong>A limit shows as latency, not as an error.</strong> In an application an exceeded limit shows up as slower starts, signals and polling. That is why <code>RESOURCE_EXHAUSTED</code> errors in the SDK's and the server's <code>request_failure</code> metrics belong on a dashboard.</li>
</ol>
<p>The second everyday tool is batch operations. Every command that accepts <code>--query</code> starts a batch job on the server, executed by the worker service from module 18. After the rate test, 40 workflows without a worker were left on the main server, so we terminated them with one command:</p>
""" + code('text', C['BATCH']) + r"""
<p>The same mechanism powers <code>workflow cancel</code>, <code>signal</code>, <code>reset</code> from module 10 and <code>delete</code>.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>Count the query first</b></div><p>A batch operation acts on everything that matches the query when it starts, and it cannot be undone. Before <code>terminate</code> or <code>reset</code>, run <code>temporal workflow count</code> with the same query and check that the number matches what you expect.</p></aside>
"""),
("Security", r"""
<p>The dev server and a freshly installed cluster accept any call from anyone who can reach port 7233. The default <code>noopAuthorizer</code> allows everything and TLS is off. The documentation calls this state outright insecure for production. Securing it has three layers, configured in the server file:</p>
""" + code('yaml', C['TLS']) + r"""
<table>
<thead><tr><th>Layer</th><th>What it protects</th><th>Configuration keys</th></tr></thead>
<tbody>
<tr><td>mTLS between services</td><td>Traffic between frontend, history, matching and worker</td><td><code>global.tls.internode</code></td></tr>
<tr><td>Frontend mTLS</td><td>Client and worker connections; <code>requireClientAuth</code> demands a client certificate</td><td><code>global.tls.frontend</code></td></tr>
<tr><td>Authorization</td><td>Who may do what in which namespace</td><td><code>global.authorization</code>: <code>authorizer</code>, <code>claimMapper</code>, <code>jwtKeyProvider</code></td></tr>
</tbody>
</table>
<p>Authorization has two parts. The <strong>ClaimMapper</strong> turns the caller's identity, a JWT or a certificate, into roles. The <strong>Authorizer</strong> decides on every call, from those roles, whether to let it through. The value <code>default</code> enables the built-in implementations: the mapper checks the token signature with keys from a JWKS URL and reads permissions in the form <code>namespace:role</code>, where the role is <code>read</code>, <code>write</code>, <code>worker</code> or <code>admin</code>. An empty value means the "noop" implementations, which check nothing. The special namespace <code>temporal-system</code> grants cluster-wide roles, so <code>temporal-system:read</code> allows reading every namespace.</p>
<p>On the tooling side it is convenient to keep connection settings in CLI profiles instead of passing addresses and keys to every command. Profiles are stored in a TOML file:</p>
""" + code('text', C['PROFILES']) + r"""
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>A codec and authorization are different things</b></div><p>mTLS and authorization decide who talks to the server. The codec from module 16 decides whether the server sees the content of the data at all. Full protection of sensitive data needs both: even a cluster administrator with the <code>temporal-system:admin</code> role cannot read encrypted arguments without the codec key.</p></aside>
"""),
("Temporal Cloud: connecting and billing", r"""
<p>Temporal Cloud is the same server and the same programming model, operated by Temporal Technologies. Your workers still run on your side: the cloud takes over the database, the shards, the upgrades from module 18 and the on-call duty, but it does not run your code. The change in the application is limited to the connection. Each namespace has its own address of the form <code>namespace.account.tmprl.cloud:7233</code>, and authentication uses an API key or an mTLS certificate; both methods work with every kind of endpoint:</p>
""" + code('java', C['CLOUD_JAVA']) + r"""
<p>Billing is based on <strong>Actions</strong>, operations the server records durably, and on stored data. According to the price list dated 10 December 2026, the plans look like this:</p>
<table>
<thead><tr><th>Plan</th><th>Base fee</th><th>Included</th><th>Actions</th></tr></thead>
<tbody>
<tr><td>Developer</td><td>None; 10% of usage</td><td>Nothing</td><td>USD 50 per million at any volume</td></tr>
<tr><td>Business</td><td>The greater of USD 500 a month or 10% of usage</td><td>2.5M Actions, 2.5 GB active and 100 GB retained storage</td><td>From USD 50 per million, down to USD 25 above 100M</td></tr>
<tr><td>Enterprise, Mission Critical</td><td>Annual contract</td><td>10M Actions, 10 GB and 400 GB of storage</td><td>As Business</td></tr>
</tbody>
</table>
<p>An Action is, among other things, a workflow start, every activity attempt, every timer, signal, query, accepted or rejected update, and a heartbeat that reaches the server. Starting a child workflow is two Actions, and each schedule execution is three. Replays, deduplicated starts with the same ID and heartbeats throttled by the SDK do not count. Since most Actions leave a trace in the history, we wrote a script that estimates them for workflows from earlier modules:</p>
""" + code('python', C['ACTIONS_PY']) + code('text', C['ACTIONS_OUT']) + r"""
<p>A workflow with twenty activities is 21 Actions, about a tenth of a cent at USD 50 per million. The second result is more interesting: the three activities interrupted by <code>shutdownNow()</code> cost double, because each retried attempt is a new Action even though the history has no separate event for it. The script is an approximation: it skips queries and local activities, and the cloud's usage dashboard shows the exact numbers.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>Patterns that multiply Actions</b></div><p>An activity retried every second for an hour, a heartbeat every few milliseconds with throttling turned off, polling a workflow's state with a query in a loop from a UI, or a timer that wakes the workflow every second to check a condition that could arrive as a signal. Each works fine on your own server, and in the cloud each shows on the invoice. Retry policies with a sensible <code>maximumInterval</code> and signals instead of polling are cheaper in both places.</p></aside>
"""),
("High availability and the choice", r"""
<p>A standard Temporal Cloud namespace is replicated across three availability zones of one region and survives losing one of them. When that is not enough, you can add a replica in another region, with another cloud provider or, in public preview, in the same region. The replica receives state asynchronously, and on an outage the namespace endpoint is pointed at the active region through DNS:</p>
<table>
<thead><tr><th></th><th>Standard namespace</th><th>Namespace with a replica</th></tr></thead>
<tbody>
<tr><td>SLA commitment</td><td>99.9% monthly</td><td>99.99% monthly</td></tr>
<tr><td>Data loss on failover (RPO)</td><td>Not applicable</td><td>Under a minute</td></tr>
<tr><td>Failover time (RTO)</td><td>Not applicable</td><td>20 minutes, automatic failover</td></tr>
<tr><td>Cost</td><td>Per the price list</td><td>Actions and storage times two</td></tr>
</tbody>
</table>
<p>Failover covers only the server. Workers, databases and the services that activities use must survive a regional outage on their own, which is why the documentation describes two patterns: workers active in both regions, or a hot standby in the second one. Your own cluster offers something similar through global namespaces with the <code>--global</code> flag and replication between clusters, but configuring it, testing failover and maintaining it is then on you.</p>
<table>
<thead><tr><th>Question</th><th>Rather your own server</th><th>Rather Temporal Cloud</th></tr></thead>
<tbody>
<tr><td>May data leave your infrastructure?</td><td>No, not even encrypted</td><td>Yes, especially with the codec from module 16</td></tr>
<tr><td>Does the team run databases under load?</td><td>Yes, with experience and on-call</td><td>No, or does not want to</td></tr>
<tr><td>How large is the traffic?</td><td>Very large and steady, where Action costs exceed people costs</td><td>Small or medium, variable</td></tr>
<tr><td>How important is availability?</td><td>One region is enough</td><td>Cross-region replication needed without your own effort</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>The same choice as with Camunda 8</b></div><p>Camunda 8 offers SaaS and Self-Managed. The difference lies in the division of work: in Camunda SaaS, Operate, Tasklist and connectors also run in the cloud, while Temporal Cloud runs only the server, because your workers execute all the logic. That is why moving between your own server and the cloud in Temporal comes down to changing the address and authentication in the client.</p></aside>
"""),
],
quiz=[
("What is the minimum retention of a local namespace in server 1.32.3?", ["1 minute", "1 hour", "24 hours", "7 days"], 1, "30 minutes was rejected; for global namespaces the minimum is 24 hours."),
("What happened to 40 starts through WorkflowClient with a limit of 5 calls per second?", ["35 failed", "All succeeded but took 9.3 s, because the SDK retried rejected calls", "The server shut down", "All were rejected"], 1, "Bare gRPC calls got RESOURCE_EXHAUSTED in 35 cases."),
("What does temporal workflow terminate --query do?", ["Terminates one workflow", "Starts a batch job on the server for all matching workflows", "Deletes the namespace", "Changes retention"], 1, "temporal batch describe showed 40/40."),
("Which authorizer does a freshly installed server have?", ["default with JWT", "noopAuthorizer, which allows everything", "mTLS", "None, the server rejects everything"], 1, "Authorization must be enabled in global.authorization."),
("What does Temporal Cloud run?", ["The server and the workers", "Only the server; workers with your code run on your side", "Only the workers", "Only the Web UI"], 1, "The change in the application is limited to the connection."),
("How many Actions did the workflow with three activities interrupted by shutdownNow and retried cost?", ["4", "7", "3", "17"], 1, "Every activity attempt is an Action, even though retries have no separate events."),
("What SLA does a namespace with a replica have in Temporal Cloud?", ["99.9%", "99.99%", "99.999%", "100%"], 1, "A standard namespace has 99.9%; a replica doubles the cost of Actions and storage."),
],
)
