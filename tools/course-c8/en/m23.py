M = dict(
n=23, t="Monitoring, backups and upgrades", short="Monitoring and backups", track="Operations and quality",
intro="How to keep Camunda 8 alive: metrics and health checks, what to alert on, logs, consistent backups of the brokers and secondary storage, the release cycle and a safe upgrade path.",
lessons=[
("What to measure", r"""
<p>Every component of the cluster exposes metrics in Prometheus format and health endpoints through Spring Boot Actuator on the management port (9600 by default): <code>/actuator/prometheus</code> for metrics, and <code>/actuator/health</code> with liveness and readiness variants for Kubernetes. Camunda provides ready-made Grafana dashboards, which are worth starting from instead of building your own from scratch.</p>
<p>There are hundreds of metrics. To begin with, it is enough to watch a few groups, because they tell you whether processes are moving forward:</p>
<table>
<thead><tr><th>Area</th><th>What to look at</th><th>What a rise means</th></tr></thead>
<tbody>
<tr><td>Throughput</td><td>processed records and created instances per second</td><td>more traffic; a drop at constant traffic is a problem</td></tr>
<tr><td>Backpressure</td><td>the number of rejected requests</td><td>the broker cannot keep up; clients get <code>RESOURCE_EXHAUSTED</code></td></tr>
<tr><td>Export lag</td><td>the difference between the last written and the last exported record</td><td>Operate and Tasklist show increasingly stale data</td></tr>
<tr><td>Broker disk</td><td>usage and growth rate</td><td>the log is not being compacted, usually because of a blocked export</td></tr>
<tr><td>Partition health</td><td>the leader and followers of each partition, the health state</td><td>a partition without a leader processes nothing</td></tr>
<tr><td>Workers</td><td>activated, completed and failed jobs, handling time</td><td>a slow external system or a bug in the code</td></tr>
</tbody>
</table>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Worker metrics are on your side</b></div><p>The Spring Boot starter exposes worker metrics through Micrometer in your application. The cluster sees jobs, but it does not know how long your code waits for an external system. Together these two perspectives show where the real bottleneck is.</p></aside>
"""),
("Alerts that make sense", r"""
<p>A good alert wakes someone only when something needs to be done. For Camunda 8 a short list works well:</p>
<ol>
<li><strong>A partition without a healthy leader for more than a few minutes.</strong> Some instances are stuck and clients get errors.</li>
<li><strong>Broker disk above a threshold, for example 80 percent.</strong> Beyond the high watermark the broker stops accepting new commands so as not to run out of space.</li>
<li><strong>Export lag growing steadily for a quarter of an hour.</strong> Secondary storage cannot keep up or the exporter is blocked, and the log grows.</li>
<li><strong>Persistent backpressure.</strong> Occasional rejections are normal; a constant level means too few resources.</li>
<li><strong>A rise in the number of incidents.</strong> This is a business alert: the process stops even though everything is technically working.</li>
</ol>
<p>The last point is easy to overlook, because it is not an infrastructure metric. The number of open incidents can be read from API v2 or from Operate. A sudden jump usually means a new deployment with a bug, or an outage of a system the workers talk to.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A stopped export fills the disk</b></div><p>The broker can delete old parts of the log only once all exporters have processed them. When Elasticsearch is down for a few hours, the broker's log grows without limit. That is why an alert on export lag is as important as an alert on disk.</p></aside>
"""),
("Backups", r"""
<p>The state of Camunda 8 lives in two places: in the brokers' log and state (the primary data) and in secondary storage (the search data for Operate, Tasklist and the API). A backup must cover both and must be consistent, that is taken in such a way that after a restore both parts match.</p>
<p>Camunda has a backup API for this: you trigger a backup with an identifier, the brokers write their data to an object store (S3, GCS, Azure Blob), and the components holding secondary data create snapshots in their store. The exact order of steps is described in the documentation for your version, and you have to follow it to the letter, because reversing the order produces a backup that looks fine but does not match after a restore.</p>
<p>Components outside the orchestration cluster (the Web Modeler database, the Management Identity database, Keycloak) have their own backups, taken with the tools of those databases.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>A restore as a quarterly drill</b></div><p>In one team, restoring a backup to a test environment was a calendar task once a quarter. The second time, it turned out that a changed retention policy on the object store was deleting parts of the backup after 30 days. Without the drill they would have found out during an outage.</p></aside>
"""),
("The release cycle and the support window", r"""
<p>Camunda 8 releases a minor version twice a year, in April and October. Each version is maintained for about 18 months, so the three latest versions are supported at the same time. For example, 8.8 is supported until 13 April 2027, 8.9 until 12 October 2027 and 8.10 until 11 April 2028. During that time patch versions with bug and security fixes are released.</p>
<p>A plan that works: apply patches regularly, for example monthly, and the minor version once a year, moving to a version that has been out for a few months and has had a few patch releases. That way you never fall out of the support window, and you are never the first to hit new bugs.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>SQL scripts between versions</b></div><p>In C7 an upgrade meant database schema migration scripts and a new engine library version in the application. In C8 you upgrade the cluster's containers, and the brokers' data migrates itself when the new version starts. In exchange, you have to keep the client, secondary storage and the chart compatible.</p></aside>
"""),
("A safe upgrade", r"""
<p>A minor upgrade is a planned operation, not a change of one number in a values file:</p>
<ol>
<li><strong>Read the release notes and the upgrade guide.</strong> Look for removals and behaviour changes; for example, 8.10 removed the Operate and Tasklist v1 APIs, ZeebeClient and Zeebe Process Test.</li>
<li><strong>Check dependency compatibility.</strong> The versions of Java, Elasticsearch or OpenSearch, the chart, Helm and the starter in your applications must be on the supported list.</li>
<li><strong>Do not skip minor versions.</strong> From 8.8 to 8.10 you go through 8.9, because data migrations are written for adjacent versions.</li>
<li><strong>Take a backup just before the upgrade.</strong> Going back to an older version after data migration is not supported; the only way back is restoring the backup.</li>
<li><strong>Rehearse in an environment with production-like data.</strong> Run the process tests and check that workers and integrations work.</li>
<li><strong>Update the clients in your applications.</strong> A client can be older than the cluster within the compatibility rules, but new features need a new client.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Removed APIs are the most common surprise</b></div><p>Applications that called the Operate v1 API for years or used ZeebeClient stop working after upgrading to 8.10. Search your code for references to removed interfaces before you plan the maintenance window.</p></aside>
"""),
],
quiz=[
("Where does a cluster component expose Prometheus metrics?", ["On port 26500", "On the management port, /actuator/prometheus", "In Operate", "In the broker log"], 1, "The default management port is 9600."),
("Export lag is growing. What is the side effect for the broker?", ["None", "The log is not compacted and the disk fills up", "The number of partitions drops", "gRPC is switched off"], 1, "The broker cleans up the log only after export."),
("What does a consistent backup of the orchestration cluster cover?", ["Only the brokers", "Only Elasticsearch", "The brokers' data and secondary storage, taken in the right order", "Only the BPMN models"], 2, "Both parts must match after a restore."),
("How long is a Camunda 8 minor version maintained?", ["6 months", "About 18 months", "5 years", "Until the next version"], 1, "For example 8.10: from October 2026 to April 2028."),
("How do you upgrade from 8.8 to 8.10?", ["Directly", "Through 8.9", "By reinstalling", "You cannot"], 1, "Minor versions are not skipped."),
("What is the way back after a failed upgrade with data migration?", ["helm rollback", "Restoring a backup", "Restarting the brokers", "Deleting partitions"], 1, "Downgrading data is not supported."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm23_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
