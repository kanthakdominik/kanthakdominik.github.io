import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm18_code.py'))
code = C['code']

M = dict(
n=18, t="Self-hosting Temporal", short="Self-hosting", track="Production",
intro="The dev server from module 3 is the whole of Temporal in one process with SQLite. In production the same services run separately, in several copies, on a real database, and you are responsible for their configuration and upgrades. We built a cluster of four separate services on PostgreSQL at version 1.31.4, spread the shards over two history hosts, tried to change the number of shards, and upgraded the cluster to 1.32.3 while twenty workflows were running. Finally we look at the official Helm chart for Kubernetes.",
lessons=[
("The server services", r"""
<p>The Temporal server is a single binary that can run all four services at once or only selected ones. In production each runs separately, because each has a different load profile and scales independently:</p>
<table>
<thead><tr><th>Service</th><th>gRPC port</th><th>Role</th></tr></thead>
<tbody>
<tr><td>frontend</td><td>7233</td><td>API gateway: accepts calls from clients and workers, checks limits and permissions, routes them on</td></tr>
<tr><td>history</td><td>7234</td><td>Owner of state: writes events, runs timers and internal task queues, split into shards</td></tr>
<tr><td>matching</td><td>7235</td><td>Task queues: matches tasks to worker pollers, handles the priorities and partitions from module 15</td></tr>
<tr><td>worker</td><td>7239</td><td>Internal system workflows: schedules, batch operations, cleanup, replication</td></tr>
</tbody>
</table>
<p>The <code>temporalio/server</code> image selects services with the <code>TEMPORAL_SERVICES</code> variable and takes the rest of its configuration from the environment variables of its built-in template. We split the cluster from module 3 into four containers sharing one database:</p>
""" + code('yaml', C['COMPOSE']) + code('text', C['GOSSIP']) + r"""
<p>The services find each other without any address configuration. Each one registers itself in a membership table in the database at startup and then exchanges information with the others over a gossip protocol. The <code>tdbg</code> tool from the <code>admin-tools</code> image shows this state.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>All services at once on first start</b></div><p>On the first start the worker service container exited, and during the upgrade the same happened to one of the two history copies:</p>""" + code('text', C['RACE']) + r"""<p>Each service writes cluster metadata with a version check at startup. When several start at the same moment on an empty database or after a version change, one loses the race and exits. Starting it again was enough, and in Kubernetes a pod restart does that by itself. Still, it is worth knowing where the error comes from before you start hunting for a database problem.</p></aside>
"""),
("Database and visibility", r"""
<p>Temporal needs two stores. The default store holds histories, execution state, timers and tasks. The visibility store holds what the workflow list and the queries from module 16 need. They can live in the same database instance, but always as two separate databases:</p>
<table>
<thead><tr><th>Store</th><th>Supported databases</th><th>Notes</th></tr></thead>
<tbody>
<tr><td>Default</td><td>PostgreSQL, MySQL, Cassandra, SQLite</td><td>SQLite only for local work. Cassandra for very large scale, SQL for most installations</td></tr>
<tr><td>Visibility</td><td>PostgreSQL, MySQL, SQLite, Elasticsearch or OpenSearch</td><td>SQL is enough for typical installations; Elasticsearch for many executions and complex queries</td></tr>
</tbody>
</table>
<p>Schemas are created and upgraded by the <code>temporal-sql-tool</code> from the <code>admin-tools</code> image, as in module 3. The schema version is stored in the <code>schema_version</code> table of each database:</p>
""" + code('text', C['SCHEMA']) + r"""
<p>Server 1.31.4 worked with schema 1.19 of the main database and 1.14 of the visibility database. The <code>min_compatible_version</code> column says from which schema version the code can work with it. A server instance refuses to start if the schema is older than its code requires, which is why the schema is always upgraded before the server.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>One engine database versus two</b></div><p>Camunda 7 kept everything in one relational database, with history in the <code>ACT_HI_*</code> tables next to the runtime tables. Camunda 8 separates the engine state, which lives in Zeebe, from the search data in Elasticsearch or OpenSearch. Temporal is closer to the second split, but lets you stay with PostgreSQL alone for both stores, which for many teams means one technology less to operate.</p></aside>
"""),
("History shards", r"""
<p>The history service splits all executions into shards. Every execution lands in one shard computed from the namespace and workflow id, and each shard has exactly one owner among the history hosts at any moment. This way writes to one execution need no coordination between hosts. We started a second history copy and checked who owns the first shards and how the 20 workflows were spread in the database:</p>
""" + code('text', C['SHARDS']) + r"""
<p>Sixteen shards were split between two hosts 9 to 7, and executions in the database are spread over shards by their ids. When a history host disappears, the others take over its shards, and when a new one joins, some shards move to it. The number of shards therefore sets the upper bound for scaling: there is no point in having more history hosts than shards.</p>
<p>We tried to change the number of shards from 16 to 8 in the running cluster:</p>
""" + code('text', C['SHARD_TRAP']) + r"""
<p>The server ignored the new value with a warning and kept working with the 16 shards stored in the cluster metadata. The change is impossible because the assignment of executions to shards depends on their number, and changing it would mean moving all the data.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Choose the shard count once, with headroom</b></div><p>The dev server has 1 shard, our Compose had 4, and the Helm chart defaults to 512. Too few limits scaling forever; too many only adds a little overhead under light load. For production choose a value that is enough for many times today's traffic; the only way to change it is a new cluster and a migration.</p></aside>
"""),
("Upgrading the server", r"""
<p>The server documentation describes an upgrade as a two-step process repeated for each minor version in turn: first the database schema with the new version's tools, then the binaries, one service at a time. Jumping several versions at once is not blocked, but it is not the tested path. We checked this on a cluster with 20 workflows, each waiting 150 seconds on a timer:</p>
""" + code('text', C['UPGRADE']) + r"""
<ol>
<li><strong>Schema before server.</strong> The 1.32.3 tool found no changes, because the schema did not change between 1.31 and 1.32. Running the step is still necessary, because other versions do have changes, and old servers work correctly with a newer schema.</li>
<li><strong>One service at a time.</strong> Each container was recreated with the new image while the others kept running. With at least two copies of each service, clients notice no gap; our frontend had one copy, so it was unavailable for a few seconds and the SDK retried its calls.</li>
<li><strong>The workflows did not notice.</strong> Timers set on 1.31.4 fired on 1.32.3 exactly on time, and all 20 workflows completed. The application worker kept running the whole time without a restart.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>A rollback changes only the binaries</b></div><p>Schema tools only move forward. If a new version causes trouble, you go back to the previous server version and leave the schema at the new version, again one minor version at a time. Compatibility holds between adjacent minor versions, so rehearse the whole process on a copy before upgrading production, rollback included.</p></aside>
"""),
("Kubernetes and the Helm chart", r"""
<p>The official Helm chart is in the <code>temporalio/helm-charts</code> repository. Version 1.9.0 from 8 December 2026 installs server 1.32.3. Since version 1.0 the chart installs only Temporal components: the four services, the Web UI and admin-tools. Databases, Elasticsearch, Prometheus and Grafana you provide yourself, which is a change from older versions that installed them as dependencies:</p>
""" + code('text', C['HELM_CMD']) + code('yaml', C['HELM_VALUES']) + r"""
<p>The store configuration uses the server's configuration file format, with a few fields that only the chart interprets. <code>createDatabase</code> and <code>manageSchema</code> decide whether the chart creates the databases and runs the schema tool, and <code>existingSecret</code> points to a Kubernetes secret with the password.</p>
<table>
<thead><tr><th>Decision</th><th>Recommendation</th></tr></thead>
<tbody>
<tr><td>Service replicas</td><td>At least two per service, so upgrades and pod failures do not interrupt work</td></tr>
<tr><td>Shard count</td><td>Fixed before the first install; the default 512 is a sensible starting point</td></tr>
<tr><td>Schema</td><td><code>manageSchema</code> in the chart or a separate job in the deployment pipeline, always before new pods</td></tr>
<tr><td>Dynamic config</td><td>Limits and switches such as <code>matching.enableFairness</code> from module 15 in a ConfigMap; the server reads them without a restart</td></tr>
<tr><td>Retention</td><td>Set per namespace; after it passes, closed histories are deleted from the database</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Running the server is a product of its own</b></div><p>Self-hosted Temporal means responsibility for the database, backups, upgrades every few months, monitoring and on-call. Before deciding on your own installation, compare that cost with Temporal Cloud, covered in module 20. For a team without experience running databases under load, the cloud is often cheaper.</p></aside>
"""),
],
quiz=[
("Which service owns execution state and is split into shards?", ["frontend", "history", "matching", "worker"], 1, "Each shard has one owner among the history hosts."),
("How did the services in separate containers find each other?", ["Hand-written addresses", "Through a membership table in the database and a gossip protocol", "Kubernetes DNS", "The Web UI"], 1, "tdbg membership list-gossip shows the state."),
("Why did the worker container exit on first start?", ["Out of memory", "A race writing cluster metadata when all services started at once", "A wrong database version", "No namespace"], 1, "Starting it again was enough."),
("What happened when changing the shard count from 16 to 8?", ["The cluster rebuilt the data", "The server ignored the new value with a warning and kept 16", "The server did not start", "Data was lost"], 1, "The shard count cannot change after initialisation."),
("In what order do you upgrade?", ["Server first, then schema", "Schema first with the new version's tools, then the services one by one", "Everything at once", "Only the schema"], 1, "A server will not start on an older schema than it needs."),
("What happened to workflows waiting on timers during the 1.31.4 → 1.32.3 upgrade?", ["They were lost", "The timers fired on time on the new version and all 20 completed", "They had to be restarted", "They failed"], 1, "The application worker ran without a restart."),
("What does Helm chart 1.9.0 install?", ["Temporal with PostgreSQL and Elasticsearch", "Only Temporal components; you provide the databases", "Only the Web UI", "Temporal Cloud"], 1, "Since 1.0 the chart has no database dependencies."),
],
)
