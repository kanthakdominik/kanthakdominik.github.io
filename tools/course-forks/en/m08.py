import os, runpy
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm08_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=8, t="The database", short="The database", track="Data and the switch",
intro="Both forks work on the same ACT_ tables as Camunda 7.24, so migrating the database is not about moving data but about a few scripts and one entry in the schema log. This module compares the schemas the three engines create, runs both forks' scripts on a copy of a database with running instances, shows three traps we hit in the lab, covers the move with Liquibase, and checks the most important thing: whether you can go back to Camunda.",
lessons=[
("The same tables, different numbering", r"""
<p>Before running any script, it is worth knowing how much the schemas differ. The fairest comparison is three empty databases, each created by a different engine with <code>schema-update: true</code>. We compared the table lists, every column with its type, length and <code>NULL</code> flag, and the index definitions:</p>
""" + code('text', C['FRESH']) + r"""
<p>The columns are identical in all three databases. Operaton 2.2's schema differs from Camunda's in nothing but the log, and CIB seven 3.0 adds two indexes. An empty CIB seven 3.0 database has no modeler or chat tables, because the web client extensions are off by default. The differences are in just two places:</p>
<table>
<thead><tr><th>Place</th><th>Camunda 7.24</th><th>Operaton</th><th>CIB seven</th></tr></thead>
<tbody>
<tr><td>Numbering in <code>ACT_GE_SCHEMA_LOG</code></td><td>7.24.0</td><td>Continues Camunda's numbering: 7.25.0 in 2.2, 7.26.0 in the development branch</td><td>Its own version numbering: 2.1.0, 2.2.0, 3.0.0, 3.1.0 in the development branch</td></tr>
<tr><td>Installation id in <code>ACT_GE_PROPERTY</code></td><td><code>camunda.installation.id</code></td><td>Adds <code>operaton.installation.id</code>, the old one stays</td><td><code>camunda.installation.id</code></td></tr>
<tr><td>The <code>schema.version</code> entry</td><td colspan="3"><code>fox</code>, a leftover from the engine Camunda grew out of, not used by upgrades</td></tr>
</tbody>
</table>
""" + frame('tip', 'Tip', 'The log is the only source of truth about the version', r"""<p>The engine does not check at startup whether the log matches its version. In the lab all three engines started on a database with a 7.24.0 entry without a word of complaint. The log is therefore information for people and tools, not a lock, and it is up to you whether it tells the truth.</p>""") + r"""
"""),
("Both forks' upgrade scripts", r"""
<p>The scripts sit in the engine archive, in <code>org/operaton/bpm/engine/db/upgrade/</code> or <code>org/cibseven/bpm/engine/db/upgrade/</code>, separately for each database. For Operaton 2.2 from Camunda 7.24 there is one file:</p>
""" + code('sql', C['OP_SCRIPT']) + r"""
<p>That is the whole change: a log entry, with no change to any table. CIB seven has a longer chain, because each release line has its own step, and from 2.2 the web client tables come on top:</p>
""" + code('text', C['CIB_SCRIPTS']) + r"""
<p>We ran the whole chain on a copy of the course database with running instances: order W-201 waiting for approval and W-203 with an async job. Each script in its own transaction (<code>-1</code>) and stopping at the first error (<code>ON_ERROR_STOP</code>):</p>
""" + code('text', C['CIB_RUN']) + r"""
<p>Each script took tens of milliseconds, because on a small database it only creates empty tables and two indexes. After them CIB seven 3.0.0 started without errors, completed W-201 and accepted a new order.</p>
""" + frame('warn', 'Watch out', 'Choosing a fork is choosing a numbering', r"""<p>Operaton's first script and CIB seven's first script insert a log row with the same key, <code>1400</code>. A database upgraded with one fork will not accept the other's scripts:</p>""" + code('text', C['COLLISION']) + r"""<p>The same conflict waits at key <code>1500</code>: in Operaton it is the future version 7.26.0, in CIB seven it is 2.2.0. Trying both forks on the same database needs separate copies, and changing forks after the switch means cleaning up the log by hand.</p>""") + r"""
"""),
("Traps: schema-update and a large index", r"""
<h3>Engine first, scripts later</h3>
<p>The order is the easiest thing to get wrong. If CIB seven 2.2 starts on Camunda's database with <code>schema-update: true</code> before anyone runs the scripts, it creates the missing web client tables itself but writes nothing to the log. Scripts run later then meet tables that already exist:</p>
""" + code('text', C['AUTO_FIRST']) + r"""
<p>Without the <code>-1</code> option psql commits each statement separately. The log entry is the script's first statement, so it stays even though the rest of the script did not run, and the log starts to lie. With <code>-1</code> the whole script rolls back together with the entry, and you can calmly decide what to do next. Two conclusions follow: the scripts run before the fork's first start, and in production <code>schema-update</code> is <code>false</code>.</p>
<h3>An index on a large history table</h3>
<p>The <code>2.2_to_3.0</code> script creates an index on <code>ACT_HI_JOB_LOG</code>, one of the largest tables in databases with a long history. A plain <code>CREATE INDEX</code> blocks writes to the table while it builds, and every executed job adds a row to it. We measured it on a table with three million rows:</p>
""" + code('text', C['INDEX']) + r"""
<p>On 1.3 GB it takes a second and a half. CIB seven's documentation gives about 25 minutes for a 61 GB PostgreSQL database, and that is the order of magnitude to expect in production. It is safer to build both indexes beforehand, while Camunda is still running, with <code>CONCURRENTLY</code>, which does not block writes, and then run the script without those two statements. The index does not bother Camunda, so this step can be done days before the switch.</p>
"""),
("Liquibase instead of manual scripts", r"""
<p>Since 7.16 Camunda 7 has shipped a Liquibase changelog in the engine archive, and many teams manage the schema with it. Both forks have one too, but they behave entirely differently on a database with Camunda's Liquibase history. Liquibase recognises a changeset by three things: its id, its author and the path of the changelog file. The path changed in both forks along with the package, so to Liquibase every changeset looks new:</p>
""" + code('text', C['LIQUIBASE']) + r"""
<table>
<thead><tr><th></th><th>Operaton 2.2.3</th><th>CIB seven 3.0.0</th></tr></thead>
<tbody>
<tr><td>File</td><td><code>org/operaton/.../operaton-changelog.xml</code></td><td><code>org/cibseven/.../camunda-changelog.xml</code></td></tr>
<tr><td>On a database with Camunda's history</td><td>Tries to create the schema again and fails</td><td>Passes: Camunda's steps have preconditions on <code>ACT_GE_SCHEMA_LOG</code> and run only when the target version is missing</td></tr>
<tr><td>What to do</td><td>Once, <code>changelog-sync-to-tag --tag=7.24.0</code>, then a normal <code>update</code></td><td>Nothing, a normal <code>update</code></td></tr>
</tbody>
</table>
<p>The <code>changelog-sync-to-tag</code> command records in the <code>DATABASECHANGELOG</code> table that every changeset up to the 7.24.0 tag has been executed, without running anything. Run it only on a database that really is at version 7.24, and check that in the schema log first.</p>
""" + frame('c7', 'CIB seven', 'A changelog prepared for migration', r"""<p>CIB seven's changelog has a comment that describes exactly this problem: Camunda's Liquibase history is recorded under the path <code>org/camunda/...</code>, so without preconditions Liquibase would try to create the schema once more. The changelog also checks at the start whether the database is older than 7.16, and if so it stops with a message telling you to upgrade it to 7.24 first.</p>""") + r"""
"""),
("A trial on a copy, and the way back", r"""
<p>Scripts and the fork's first start always go on a copy of the production database first. In PostgreSQL the fastest way is <code>createdb -T production copy</code>, but it needs the source database to have no connections, so for a live database you are left with <code>pg_dump</code> and <code>pg_restore</code> or a copy from a backup. With a large history, measure the scripts' run time while you are at it, especially the indexes from the previous lesson.</p>
<p>The more important question is: after the switch, can you go back to Camunda 7.24 without restoring the database from a backup? We checked it for both forks. The fork ran on the database after its scripts, started an order and left it at a user task, and then the old Camunda application came back to the same database:</p>
""" + code('text', C['ROLLBACK']) + r"""
<p>Camunda started without warnings and completed both the orders the fork had started and the ones from before the migration. CIB seven's extra tables, the new indexes, the log entries and Operaton's installation id do not get in its way. The way back works because in the current versions the forks' scripts change no Camunda table; they only add new things. The scripts prepared in the development branches, Operaton 7.25→7.26 and CIB seven 3.0→3.1, are also only log entries so far.</p>
<ol>
<li><strong>The way back stays open as long as the scripts only add.</strong> Before every fork upgrade, read the script and check whether it changes columns or data in existing tables.</li>
<li><strong>Data written by the fork must be readable by Camunda.</strong> Variables serialized with a class from the fork's package are a separate problem, covered in module 9.</li>
<li><strong>A backup before the scripts.</strong> Even with a working way back, the backup is the fallback for the mistake you did not foresee.</li>
</ol>
"""),
],
quiz=[
("How do the columns of the ACT_ tables created by Camunda 7.24, Operaton 2.2.3 and CIB seven 3.0.0 differ?", ["Operaton has new columns", "Not at all, the columns are identical", "CIB seven removes history columns", "Different data types"], 1, "CIB seven 3.0 only adds two indexes."),
("What does Operaton's 7.24_to_7.25 script do on PostgreSQL?", ["Renames tables", "Inserts one row into ACT_GE_SCHEMA_LOG", "Creates webapps-neo tables", "Migrates variables"], 1, "The 2.2 schema is no different from 7.24."),
("Why can a database upgraded with Operaton's script not be upgraded further with CIB seven's scripts?", ["Different tables", "Both first scripts insert key 1400 into the log", "CIB seven detects Operaton", "A different database engine"], 1, "A primary key conflict in ACT_GE_SCHEMA_LOG."),
("What happened when CIB seven 2.2 started with schema-update before the scripts?", ["Nothing", "It created tables without a log entry, and the 2.1_to_2.2 script failed on chat_messages", "It refused to start", "It ran the scripts itself"], 1, "Without -1 the 2.2.0 entry stayed in the log despite the error."),
("Why run the scripts with psql -1?", ["They run faster", "The whole script, log entry included, runs or rolls back as one transaction", "It disables indexes", "It skips errors"], 1, "Otherwise the log can lie about the version."),
("What do you do with the Liquibase changelog when moving from Camunda to Operaton?", ["Nothing", "Once, changelog-sync-to-tag 7.24.0, then update", "Drop the DATABASECHANGELOG table", "Stay with Camunda's changelog"], 1, "The changelog path changed, so Liquibase sees every changeset as new."),
("Did Camunda 7.24 start on the database after CIB seven 3.0's scripts and complete an instance the fork started?", ["No, schema error", "Yes, without warnings", "Only after dropping the MOD_* tables", "Only in read-only mode"], 1, "The forks' scripts currently only add things."),
],
)
