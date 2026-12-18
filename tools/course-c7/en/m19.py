M = dict(
n=19, t="Camunda 7 and Camunda 8: differences and migration", short="C7 vs C8", track="C7 → C8",
intro="A systematic comparison: architecture, the programming model, transactions, expressions and variables, BPMN coverage, components and APIs, and finally migration strategies and tools.",
lessons=[
("Architecture", r"""
<table>
<thead>
<tr>
<th></th>
<th>Camunda 7</th>
<th>Camunda 8</th>
</tr>
</thead>
<tbody>
<tr>
<td>Engine</td>
<td>a Java library in your JVM</td>
<td><strong>Zeebe</strong>: a separate cluster (brokers + gateway)</td>
</tr>
<tr>
<td>State</td>
<td>a relational database (<code>ACT_*</code>) is the source of truth</td>
<td>a <strong>replicated event log</strong> on partitions (Raft), with RocksDB as the snapshot</td>
</tr>
<tr>
<td>Scaling</td>
<td>stateless nodes + one database (the database is the ceiling)</td>
<td>horizontal: partitions and brokers</td>
</tr>
<tr>
<td>Reading data (UI, queries)</td>
<td>the same database</td>
<td><strong>secondary storage</strong> fed by exporters: Elasticsearch/OpenSearch, and since 8.9 also an RDBMS</td>
</tr>
<tr>
<td>Read consistency</td>
<td>immediate (the same transaction)</td>
<td><strong>eventual</strong>: Operate/Tasklist/the search API see data with a delay</td>
</tr>
<tr>
<td>Communication</td>
<td>Java calls / REST v1</td>
<td>gRPC and the Orchestration Cluster REST API (v2)</td>
</tr>
<tr>
<td>Deployment</td>
<td>a JAR/image with the application, or Run</td>
<td>Helm (many components) or SaaS</td>
</tr>
<tr>
<td>Licence</td>
<td>CE Apache 2.0 (EOL 2025) / EE</td>
<td>Camunda License (self-managed production requires a licence), SaaS</td>
</tr>
</tbody>
</table>
<p>The most important consequence: in C8 there is <strong>no</strong> "ask the engine in the same transaction and see the result immediately". For example, right after <code>createInstance</code> a search query may not return the instance yet.</p>
"""),
("The programming model and transactions", r"""
<table>
<thead>
<tr>
<th>Topic</th>
<th>C7</th>
<th>C8</th>
</tr>
</thead>
<tbody>
<tr>
<td>Service task logic</td>
<td>a JavaDelegate in the engine's transaction (or an external task)</td>
<td>a <strong>job worker</strong> (always remote)</td>
</tr>
<tr>
<td>Transaction with business data</td>
<td>shared (atomic)</td>
<td>none: at-least-once, idempotency</td>
</tr>
<tr>
<td>Transaction boundaries</td>
<td>up to a wait state; controlled with <code>asyncBefore/After</code></td>
<td>each step is a separate stored record; no async continuations</td>
</tr>
<tr>
<td>Retry</td>
<td>Job Executor, <code>failedJobRetryTimeCycle</code></td>
<td><code>retries</code> in the model (<code>zeebe:taskDefinition</code>), the worker calls <code>failJob(retries, backoff)</code></td>
</tr>
<tr>
<td>Technical error</td>
<td>exception → rollback → retry → incident</td>
<td><code>failJob</code> → retry → incident</td>
</tr>
<tr>
<td>Business error</td>
<td><code>throw new BpmnError</code></td>
<td><code>throwError(code)</code></td>
</tr>
<tr>
<td>Uncaught BPMN error</td>
<td>quietly ends the path (by default)</td>
<td>an <strong>incident</strong></td>
</tr>
<tr>
<td>Listeners</td>
<td>execution/task listeners in the JVM (synchronous)</td>
<td>execution listeners (8.6), user task listeners (8.8), as jobs</td>
</tr>
<tr>
<td>Engine plugins</td>
<td><code>ProcessEnginePlugin</code>, parse listeners, handlers</td>
<td>none; exporters, interceptors, workers</td>
</tr>
<tr>
<td>Long operations</td>
<td>external task + extendLock</td>
<td>worker + <code>updateJobTimeout</code> / the send/receive pattern</td>
</tr>
<tr>
<td>Tests</td>
<td>an in-memory engine in JUnit</td>
<td>Camunda Process Test (CPT) / zeebe-process-test</td>
</tr>
</tbody>
</table>
<p>API mapping (for developers):</p>
<table>
<thead>
<tr>
<th>C7</th>
<th>C8</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>runtimeService.startProcessInstanceByKey</code></td>
<td><code>client.newCreateInstanceCommand().bpmnProcessId(...)</code></td>
</tr>
<tr>
<td><code>runtimeService.createMessageCorrelation(...).correlate()</code></td>
<td><code>client.newPublishMessageCommand().messageName().correlationKey().timeToLive()</code> / <code>newCorrelateMessageCommand</code> (8.6+, synchronous correlation with a response)</td>
</tr>
<tr>
<td><code>taskService.complete</code></td>
<td>User Task API: <code>complete</code> (REST v2)</td>
</tr>
<tr>
<td><code>externalTaskService.fetchAndLock</code></td>
<td><code>ActivateJobs</code> / job streaming (<code>@JobWorker</code>)</td>
</tr>
<tr>
<td><code>managementService.setJobRetries</code></td>
<td><code>newUpdateRetriesCommand</code> / Operate</td>
</tr>
<tr>
<td><code>repositoryService.createDeployment()</code></td>
<td><code>newDeployResourceCommand()</code></td>
</tr>
<tr>
<td><code>historyService.create...Query()</code></td>
<td>Search API (v2) / Operate</td>
</tr>
<tr>
<td><code>runtimeService.createProcessInstanceModification</code></td>
<td><code>newModifyProcessInstanceCommand</code></td>
</tr>
<tr>
<td><code>runtimeService.newMigration</code></td>
<td><code>newMigrateProcessInstanceCommand</code></td>
</tr>
</tbody>
</table>
"""),
("Expressions, variables and correlation", r"""
<table>
<thead>
<tr>
<th></th>
<th>C7</th>
<th>C8</th>
</tr>
</thead>
<tbody>
<tr>
<td>Expression language</td>
<td><strong>JUEL</strong> (<code>${...}</code>), access to beans and <code>execution</code></td>
<td><strong>FEEL</strong> (<code>=...</code>), variables only</td>
</tr>
<tr>
<td>Scripts in the model</td>
<td>Groovy/JS/...</td>
<td>none (FEEL; logic in workers; a script task with FEEL or as a job)</td>
</tr>
<tr>
<td>Variable types</td>
<td>Java (primitives, Date, objects serialised as Java/JSON/XML, files)</td>
<td><strong>JSON</strong></td>
</tr>
<tr>
<td>Large data</td>
<td>a bytearray in the database</td>
<td>a record size limit (about 4 MB): <strong>documents</strong> for files</td>
</tr>
<tr>
<td>Transient variables</td>
<td>yes</td>
<td>no</td>
</tr>
<tr>
<td>Business key</td>
<td>yes (indexed)</td>
<td>no classic one; a correlation variable (Camunda announced a <em>business ID</em> for newer 8.x)</td>
</tr>
<tr>
<td>Message correlation</td>
<td>a query at the time of sending (business key, any variables)</td>
<td>a <code>correlationKey</code> defined <strong>in the model</strong> + publishing with the key</td>
</tr>
<tr>
<td>Message buffering</td>
<td>none (<code>Mismatching...</code>)</td>
<td><strong>TTL</strong>: the broker buffers</td>
</tr>
<tr>
<td>Uniqueness</td>
<td><code>correlate()</code> = exactly 1 match</td>
<td>publishing correlates to all matching subscriptions; deduplication through <code>messageId</code></td>
</tr>
</tbody>
</table>
<p>Typical migration work in the models: <code>${bean.method()}</code> → move it into a worker; <code>${amount &gt; 1000}</code> → <code>=amount &gt; 1000</code>; Groovy scripts → FEEL or a worker; <code>camunda:class</code> → <code>zeebe:taskDefinition type</code>; Java object variables → JSON.</p>
"""),
("BPMN coverage and features", r"""
<table>
<thead>
<tr>
<th>Element / feature</th>
<th>C7</th>
<th>C8</th>
</tr>
</thead>
<tbody>
<tr>
<td>Transaction subprocess, cancel event</td>
<td>✓</td>
<td>✗</td>
</tr>
<tr>
<td>Conditional events</td>
<td>✓</td>
<td>since 8.9</td>
</tr>
<tr>
<td>Compensation</td>
<td>✓</td>
<td>since 8.5</td>
</tr>
<tr>
<td>Signal events</td>
<td>✓</td>
<td>since 8.2–8.3</td>
</tr>
<tr>
<td>Escalation, link events</td>
<td>✓</td>
<td>since 8.2</td>
</tr>
<tr>
<td>Inclusive gateway (join)</td>
<td>✓</td>
<td>since 8.6</td>
</tr>
<tr>
<td>Ad-hoc subprocess</td>
<td>✗</td>
<td>✓ (key for AI agents)</td>
</tr>
<tr>
<td>CMMN</td>
<td>✓</td>
<td>✗</td>
</tr>
<tr>
<td>Task listeners</td>
<td>✓</td>
<td>since 8.8</td>
</tr>
<tr>
<td>Execution listeners</td>
<td>✓</td>
<td>since 8.6</td>
</tr>
<tr>
<td>Message TTL / buffering</td>
<td>✗</td>
<td>✓</td>
</tr>
<tr>
<td>Connectors (ready-made integrations)</td>
<td>a simple http-connector</td>
<td>a rich ecosystem + element templates</td>
</tr>
<tr>
<td>Forms</td>
<td>embedded/generated/Camunda Forms</td>
<td>Camunda Forms</td>
</tr>
<tr>
<td>Multi-tenancy</td>
<td>✓</td>
<td>since 8.3</td>
</tr>
<tr>
<td>Suspending instances/definitions</td>
<td>✓</td>
<td>✗</td>
</tr>
<tr>
<td>Restart from history</td>
<td>✓</td>
<td>✗</td>
</tr>
</tbody>
</table>
<p>(The C8 versions are approximate; for a specific decision, check the release notes.)</p>
"""),
("Components and tools", r"""
<table>
<thead>
<tr>
<th>C7</th>
<th>C8</th>
<th>Notes</th>
</tr>
</thead>
<tbody>
<tr>
<td>Cockpit</td>
<td><strong>Operate</strong></td>
<td>incidents, variables, modification, migration, batch</td>
</tr>
<tr>
<td>Tasklist</td>
<td><strong>Tasklist</strong></td>
<td>a new UI; tasks through API v2</td>
</tr>
<tr>
<td>Admin</td>
<td><strong>Identity</strong> / Admin (8.8+)</td>
<td>OIDC, resource authorizations</td>
</tr>
<tr>
<td>Optimize</td>
<td>Optimize</td>
<td>the same product, a different data source</td>
</tr>
<tr>
<td>Desktop Modeler</td>
<td>Desktop Modeler + <strong>Web Modeler</strong></td>
<td>Web Modeler: collaboration, deploy, Play</td>
</tr>
<tr>
<td>REST API <code>/engine-rest</code></td>
<td>Orchestration Cluster REST API v2</td>
<td>different resources and formats</td>
</tr>
<tr>
<td>External Task Client</td>
<td>Job worker (Java client, Spring starter)</td>
<td></td>
</tr>
<tr>
<td>Spring Boot starter (<code>camunda-bpm-spring-boot-starter</code>)</td>
<td>Camunda Spring Boot Starter (formerly spring-zeebe)</td>
<td></td>
</tr>
<tr>
<td>HistoryEventHandler</td>
<td>exporters</td>
<td></td>
</tr>
<tr>
<td>Job Executor</td>
<td>none (the broker)</td>
<td></td>
</tr>
<tr>
<td>—</td>
<td>Connectors runtime, Console, Zeebe gateway</td>
<td></td>
</tr>
</tbody>
</table>
"""),
("Migrating C7 → C8", r"""
<p>The strategies:</p>
<ol>
<li><strong>Drain out</strong> (the most popular): new instances start in C8, old ones finish in C7. Both systems run in parallel for the lifetime of the longest instances. No data migration, but two systems to maintain.</li>
<li><strong>Big bang with data migration</strong>: stop C7, move the running instances (and history) to C8 with a tool, start C8.</li>
<li><strong>Process by process</strong>: migrate one process/domain after another, by risk and value.</li>
</ol>
<p>Tools from Camunda (Migration Tooling, developed since 2025):</p>
<ul>
<li><strong>Migration Analyzer &amp; Diagram Converter</strong>: analysis of C7 models (a report on what is unsupported and what needs changes) and automatic conversion of BPMN/DMN to the C8 format.</li>
<li><strong>Code conversion</strong>: <strong>OpenRewrite</strong> recipes that rewrite code (delegates → workers, C7 API calls → the C8 client), plus patterns/examples.</li>
<li><strong>Data Migrator</strong>: moves <strong>running instances</strong> (since 8.8, requires C7 7.24) and <strong>history</strong> (History Data Migrator since 8.9, requires an RDBMS as secondary storage); identity/authorizations have a separate migrator.</li>
<li>The community <strong>Camunda 7 Adapter</strong>: running JavaDelegates as job workers (as a transitional step).</li>
</ul>
<p>What to pay attention to in a migration:</p>
<ul>
<li>An inventory: the number of processes, unsupported elements (transaction subprocess, CMMN, scripts, JUEL with beans), plugins and listeners, custom UIs on REST v1, dependence on the shared transaction.</li>
<li><strong>Redesigning transactionality</strong>: every delegate that relied on a shared transaction with JPA needs idempotency/an outbox.</li>
<li>Correlation: business key → a correlation key in the model; message behaviour (TTL) changes how races are handled.</li>
<li>Variables: Java objects → JSON, size limits.</li>
<li>Reporting: SQL queries against <code>ACT_HI_*</code> will stop working; you have to move to the Search API/Optimize/exports.</li>
<li>Operations: Cockpit → Operate (new on-call procedures), infrastructure (Elasticsearch/OpenSearch or an RDBMS, Helm).</li>
</ul>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The differences in one paragraph</b></div><p>C7 is a library with a relational database: code runs in the engine's transaction, and scaling is limited by the database. C8 is a distributed engine based on an event log: all logic lives in remote workers and there is no shared transaction, so idempotency is mandatory, but horizontal scaling and message buffering are built in.</p></aside>
"""),
],
quiz=[
("What is the most important architectural difference between C7 and C8?", ["C8 does not support BPMN", "C7 is a library with a relational database as the source of truth; C8 is a cluster with a replicated event log and a separate store for reads", "C7 runs only in the cloud", "C8 has no retries"], 1, "Everything else follows from this difference: transactions, scaling, read consistency, the worker model."),
("After an instance is created in C8, a Search API query does not return it straight away. Why?", ["A configuration error", "Secondary storage is fed asynchronously by exporters: eventual consistency", "The instance was not created", "History has to be enabled"], 1, "In C7 reads came from the same database, so they were immediate. In C8 search data appears with a delay."),
("How do you write, in C8, a condition that in C7 was ${amount > 1000}?", ["${amount > 1000}", "=amount > 1000 (FEEL)", "#amount > 1000", "amount > 1000 without a prefix, in JUEL"], 1, "C8 uses FEEL; an expression starts with =."),
("Which migration strategy does not require moving running instances?", ["Drain out: new instances in C8, old ones finish in C7", "Big bang with the Data Migrator", "History migration", "Diagram conversion"], 0, "Drain out means both systems run in parallel until the C7 instances die out."),
("A C7 delegate saved a JPA entity and moved the process forward atomically. What do you have to do when migrating to C8?", ["Nothing: C8 has shared transactions", "Design an idempotent worker (or an outbox), because the save and completing the job are separate operations", "Use asyncBefore", "Move the logic into FEEL"], 1, "In C8 there is no shared transaction with the broker. At-least-once requires idempotency."),
("Which C7 element has no counterpart in C8?", ["Compensation", "Inclusive gateway", "Transaction subprocess with a cancel event", "Execution listener"], 2, "Compensation, the inclusive join and listeners arrived in later C8 versions. The transaction subprocess and the cancel event are not supported."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm19_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
