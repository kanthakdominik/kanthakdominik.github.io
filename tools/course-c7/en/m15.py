M = dict(
n=15, t="History, the database and performance", short="History and the database", track="DevOps + Architect",
intro="History levels, history cleanup and TTL, custom history streams, supported databases and their requirements, schema upgrades and typical performance problems.",
lessons=[
("History levels", r"""
<p>The engine produces <strong>history events</strong> (instance start/end, activities, tasks, variable changes, incidents…) and stores them in the <code>ACT_HI_*</code> tables. How many is decided by <code>historyLevel</code>:</p>
<table>
<thead>
<tr>
<th>Level</th>
<th>What it contains (in short)</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>none</code></td>
<td>nothing</td>
</tr>
<tr>
<td><code>activity</code></td>
<td>process instances, activity instances, tasks, incidents etc.: "what happened and when"</td>
</tr>
<tr>
<td><code>audit</code></td>
<td>+ the <strong>latest values of variables</strong> (<code>ACT_HI_VARINST</code>)</td>
</tr>
<tr>
<td><code>full</code></td>
<td>+ <strong>every change</strong> of variables (<code>ACT_HI_DETAIL</code>), job/external task logs, the user operation log, full decision data, etc.</td>
</tr>
<tr>
<td>custom</td>
<td>your own <code>HistoryLevel</code> implementation: selected events</td>
</tr>
</tbody>
</table>
<p>The defaults: the engine uses <code>audit</code>, <strong>the Spring Boot starter uses <code>full</code></strong>. The level is stored in the database (<code>ACT_GE_PROPERTY</code>), and an engine configured differently from the database will not start (unless you set <code>auto</code>, which takes the level from the database). So changing the level on an existing database is a deliberate operation, not just a YAML change. Cockpit EE (the historical view) and Optimize need <code>full</code>. At high volumes many teams dropped to <code>audit</code> or a custom level.</p>
<p>History is also an <strong>audit trail</strong>: who completed a task, who modified an instance, who changed a variable (the user operation log). In regulated industries it is a requirement.</p>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>There are no history levels. The broker exports <strong>all</strong> records through exporters to secondary storage (Elasticsearch/OpenSearch, and since 8.9 also an RDBMS), from which Operate/Tasklist/the API read. Retention is handled by ILM/retention policies in the store, not by history cleanup in the engine.</p></aside>
"""),
("History cleanup and historyTimeToLive", r"""
<p>Without cleanup the <code>ACT_HI_*</code> tables grow without end. The mechanism:</p>
<ol>
<li>Every process/decision/case definition has a <strong><code>historyTimeToLive</code></strong> (TTL in days or <code>P180D</code>), set in the model: <code>camunda:historyTimeToLive="180"</code>.</li>
<li>The <strong>removal-time-based</strong> strategy (the default since 7.10): when an instance ends, the engine computes <code>REMOVAL_TIME_</code> = the end (or start) of the <strong>root instance</strong> + TTL and stores it in every history row of that instance and its subprocesses.</li>
<li>The <strong>history cleanup job</strong> runs within a <strong>time window</strong> (e.g. 22:00–05:00) and deletes rows with a past <code>REMOVAL_TIME_</code> in portions.</li>
</ol>
<pre><code class="language-yaml">camunda.bpm.generic-properties.properties:
  historyCleanupStrategy: removalTimeBased
  historyRemovalTimeStrategy: end          # end | start | none
  historyCleanupBatchWindowStartTime: &quot;22:00&quot;
  historyCleanupBatchWindowEndTime: &quot;05:00&quot;
  historyCleanupBatchSize: 500
  historyCleanupDegreeOfParallelism: 2     # 1..8
  enforceHistoryTimeToLive: true
</code></pre>
<ul>
<li>Since <strong>7.20</strong> <code>enforceHistoryTimeToLive</code> is on by default: a deployment without a TTL is <strong>rejected</strong> (the Modeler has been inserting 180 days by default for a while). A common shock when upgrading to 7.20.</li>
<li>Instances that ended <strong>before</strong> a TTL was set have no <code>REMOVAL_TIME_</code>, and you have to "backfill" them with a batch:</li>
</ul>
<pre><code class="language-java">historyService.setRemovalTimeToHistoricProcessInstances()
    .calculatedRemovalTime()
    .byQuery(historyService.createHistoricProcessInstanceQuery().finished())
    .hierarchical()
    .executeAsync();
</code></pre>
<ul>
<li>Manual trigger: <code>historyService.cleanUpHistoryAsync(true)</code>; status: a query for the history cleanup job / Cockpit.</li>
<li>Legacy: the <strong>end-time-based</strong> strategy (looks for completed instances with <code>END_TIME_ + TTL &lt; now</code>) is slower on large tables.</li>
</ul>
"""),
("History outside the database", r"""
<p>The built-in history storage can be replaced or supplemented with a <strong><code>HistoryEventHandler</code></strong>:</p>
<pre><code class="language-java">config.setHistoryEventHandler(new CompositeDbHistoryEventHandler(new KafkaHistoryEventHandler(producer)));
</code></pre>
<p>Patterns: history to Elasticsearch/ELK (search, dashboards), to Kafka (data lake, event-driven reporting), history in the database reduced to a minimum (<code>audit</code>) plus full data elsewhere. Important: the handler runs <strong>in the engine's transaction</strong>; a network send lengthens the transaction and can roll it back, so events were often buffered and sent after the commit.</p>
<p>Optimize (EE) imports history from the database through REST/an importer, which adds read load.</p>
"""),
("Databases and their requirements", r"""
<p>Supported (depending on the version): <strong>PostgreSQL</strong>, <strong>Oracle</strong>, <strong>Microsoft SQL Server</strong>, <strong>MySQL</strong>, <strong>MariaDB</strong>, <strong>IBM DB2</strong>, H2 (tests/dev only). CockroachDB was supported for a few versions and then removed.</p>
<p>Requirements people tripped over:</p>
<ul>
<li>Isolation level <strong>READ COMMITTED</strong>.</li>
<li><strong>SQL Server: <code>READ_COMMITTED_SNAPSHOT ON</code></strong>; without it, read locks lead to deadlocks between concurrent engine transactions. A classic in banks and insurers running MSSQL.</li>
<li><strong>Oracle</strong>: string length limits with multi-byte characters; sequences/IDs are not an issue (C7 uses UUIDs as IDs: the <code>StrongUuidGenerator</code> by default in Spring Boot, the <code>DbIdGenerator</code> in the older engine).</li>
<li><strong>MySQL/MariaDB</strong>: timestamp precision (milliseconds) and the right settings (<code>sql_mode</code>, utf8mb4 encoding); watch out for deadlocks under high concurrency.</li>
<li>A connection pool sized for the Job Executor threads plus HTTP.</li>
</ul>
"""),
("Schema and version upgrades", r"""
<ul>
<li>The schema version is in <code>ACT_GE_PROPERTY</code> and in <code>ACT_GE_SCHEMA_LOG</code>.</li>
<li>A minor upgrade (e.g. 7.21 → 7.22): the script <code>*_engine_7.21_to_7.22.sql</code> (and identity). When jumping several versions, <strong>all the scripts in order</strong> (7.19→7.20→7.21→7.22). Plus a review of each version's <em>update guide</em> (behaviour changes, e.g. enforced TTL in 7.20, Spring Boot 3 in 7.20).</li>
<li>Patch level (7.22.0 → 7.22.x): usually no schema changes, sometimes patch scripts.</li>
<li>Since 7.16 a <strong>Liquibase</strong> changelog is available for installation/upgrades.</li>
<li><strong>Rolling update</strong>: C7 supports updating a cluster without downtime: first the schema (the new version is compatible with the old engine one minor version back), then the nodes one by one.</li>
<li>Always: a database backup and a test upgrade on a copy of production (the scripts' running time on large history tables!).</li>
</ul>
"""),
("Performance: what hurts in practice", r"""
<table>
<thead>
<tr>
<th>Symptom</th>
<th>Typical cause</th>
<th>Direction of the fix</th>
</tr>
</thead>
<tbody>
<tr>
<td>Slow Tasklist / task list</td>
<td>authorizations + filters with variables, missing indexes</td>
<td>simplify filters, indexes, fewer variables in the list, a custom tasklist</td>
</tr>
<tr>
<td>Growing database, slow history queries</td>
<td>no TTL/cleanup, <code>full</code>, large variables</td>
<td>TTL + cleanup, <code>audit</code>, references instead of objects</td>
</tr>
<tr>
<td>Jobs executed late</td>
<td>too small a thread pool, long delegates, too few DB connections, acquisition contention</td>
<td>Job Executor tuning, async/external tasks for long operations, backoff, priorities</td>
</tr>
<tr>
<td><code>OptimisticLockingException</code> in the logs</td>
<td>parallel branches, correlations</td>
<td>async on joins, exclusive jobs, client-side retries</td>
</tr>
<tr>
<td>Long transactions / timeouts</td>
<td>many steps without save points, heavy MI</td>
<td>async continuations, batches, smaller transactions</td>
</tr>
<tr>
<td>Slow Cockpit (dashboard)</td>
<td>statistics computed on large runtime/history tables</td>
<td>cleanup, indexes, fewer "hanging" instances</td>
</tr>
<tr>
<td>Deadlocks</td>
<td>MSSQL without snapshot isolation, concurrent operations on the same instance</td>
<td>database configuration, modelling</td>
</tr>
</tbody>
</table>
<p>Diagnostic tools: SQL logs (<code>org.camunda.bpm.engine.impl.persistence.entity</code> at DEBUG), engine metrics, <code>managementService.getTableCount()</code>, query plans in the database, job/incident counters.</p>
<p>When scaling C7, the bottleneck is almost always the <strong>database</strong> (runtime writes + history), not the nodes' CPU. Adding nodes helps only as long as the database keeps up, hence the emphasis on smaller transactions, less history and fewer variables.</p>
"""),
],
quiz=[
("What is the default history level in the C7 Spring Boot starter?", ["none", "activity", "audit", "full"], 3, "The engine on its own defaults to audit, but the Spring Boot starter sets full. At high volumes it is worth changing this deliberately."),
("After upgrading to 7.20, deploying new processes started failing. The most likely cause?", ["enforceHistoryTimeToLive is on by default: processes without historyTimeToLive are rejected", "The default database changed", "JUEL was removed", "The REST API was disabled"], 0, "7.20 enforces a history TTL. The fix: add a TTL to the models (or deliberately turn the enforcement off)."),
("What is the removal-time-based strategy?", ["Cleanup looks for instances with END_TIME_ + TTL < now", "When the root instance ends (or starts), the engine writes REMOVAL_TIME_ into every history row, and cleanup deletes rows with a past removal time", "History is deleted when the instance ends", "The TTL is counted from the definition's deployment"], 1, "The removal time is computed once and inherited through the hierarchy, which makes cleanup a simple delete by index."),
("Which database setting is required for SQL Server to avoid deadlocks?", ["SERIALIZABLE", "READ_COMMITTED_SNAPSHOT ON", "AUTOCOMMIT OFF", "Table partitioning"], 1, "Without snapshot isolation, reads block writes, and concurrent engine transactions easily deadlock."),
("You are moving from 7.18 to 7.22. How do you update the schema?", ["You run only the 7.21_to_7.22 script", "You run all the scripts in order: 7.18→7.19, 7.19→7.20, 7.20→7.21, 7.21→7.22 (and read each version's update guide)", "schema-update=true is always enough", "You need a new database"], 1, "Minor scripts are incremental. The update guides describe behaviour changes, which can matter more than the SQL."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm15_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
