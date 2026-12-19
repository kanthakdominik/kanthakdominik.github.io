import os, runpy
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm13_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=13, t="The migration from start to finish", short="End-to-end", track="After the migration",
intro="The last module puts everything into a single run. The order application from the previous modules collects two thousand orders in different states on Camunda 7, then moves to Operaton and, from the same copy, to CIB seven, with real timings for every step. On top of that: a tested rollback plan, a checklist for the whole migration and an answer to the question of when a fork stops being enough.",
lessons=[
("The switch-day plan", r"""
<p>The switch itself takes seconds, but it needs weeks of preparation. A well laid out plan splits the work into stages with a clear condition for moving on to the next. The layout below follows from the earlier modules of the course:</p>
<table>
<thead><tr><th>When</th><th>What</th><th>Condition for moving on</th></tr></thead>
<tbody>
<tr><td>Weeks before</td><td>Camunda 7.24, Java 17+, Spring Boot in the fork's version (module 4); inventory (module 3)</td><td>The system runs on 7.24 in production</td></tr>
<tr><td>Weeks before</td><td>Recipe, manual fixes, models and configuration (modules 5 to 7)</td><td>Tests give the same result as on Camunda (module 11)</td></tr>
<tr><td>Days before</td><td>A dress rehearsal on a copy of the production database: scripts, start, completing instances (modules 8 and 9)</td><td>Zero incidents, variables readable, timings measured</td></tr>
<tr><td>Days before</td><td>Workers, clients, log filters, monitoring, Run with <code>--production</code> (modules 10 and 12)</td><td>Every client checked on the fork</td></tr>
<tr><td>Switch day</td><td>Stop, backup, scripts, fork start, verification</td><td>Instance counts before and after match</td></tr>
<tr><td>Week after</td><td>Watching incidents, timers and workers; rollback plan at the ready</td><td>Decision to remove the way back</td></tr>
</tbody>
</table>
<p>The most important one is the dress rehearsal condition. Every timing and count on switch day should already be known from the rehearsal on a copy, so that nothing happens for the first time in production.</p>
""" + frame('tip', 'Good practice', 'One script for the whole day', r"""<p>Write the switch-day steps as one script that times each step, like <code>phaseB.sh</code> in the next lesson. The same script run in the dress rehearsal and in production gives comparable numbers and leaves no room for a skipped step.</p>""") + r"""
"""),
("The whole run on two thousand orders", r"""
<p>The order application has everything that caused trouble in the earlier modules: a Java delegate, a Java-serialized variable, a user task with a timer, an external task with <code>asyncBefore</code> and a worker in the same application. First, Camunda 7.24 with the worker switched off builds up state:</p>
""" + code('text', C['PHASE_A']) + r"""
<p>The database holds three kinds of instances: 666 waiting for approval with a timer, 666 waiting for shipping as an external task, and 668 that ended in rejection. Now the switch to Operaton, with a single script:</p>
""" + code('text', C['SWITCH_OP']) + r"""
<p>The application was unavailable for about seven seconds: stop, backup, script and start. The fork's worker completed all the shipments started on Camunda, the approval tasks from Camunda could be completed on the fork, and new orders went the same way. No incident, the same definition version, and the Java-serialized variables were read without trouble, because the <code>shop.Order</code> class does not depend on engine packages.</p>
<p>The same pre-switch state, restored from the backup, also moved to CIB seven 3.0.0 with its chain of four scripts:</p>
""" + code('text', C['SWITCH_CIB']) + r"""
<p>The result is the same as far as instances go. The differences are a longer application start (10.4 instead of 6.5 seconds) and fifteen extra tables. With a real database the longest step will be the backup and any indexes from the CIB seven scripts (module 8), not the engine start, so measure them on a full copy of production.</p>
"""),
("A rollback plan, tested", r"""
<p>A rollback plan nobody has tried is only a hope. In module 8 we checked that Camunda 7.24 starts on a database after the fork. Here we repeat it after real work by the fork: Operaton completed the shipments and took new orders, and then we go back to Camunda:</p>
""" + code('text', C['ROLLBACK']) + r"""
<p>Camunda took over the database together with the tasks created by Operaton and completed them without errors. So there are two ways back, and it is worth knowing how they differ:</p>
<table>
<thead><tr><th></th><th>Camunda 7 on the database after the fork</th><th>Restoring the pre-switch backup</th></tr></thead>
<tbody>
<tr><td>Work done on the fork</td><td>Stays</td><td>Is lost: it has to be repeated or reconciled with external systems</td></tr>
<tr><td>Time in the lab</td><td>8.5 s start</td><td>0.8 s restore (1.2 MB backup; much longer in production)</td></tr>
<tr><td>Risk</td><td>Variables written by the fork with <code>org.operaton</code> or <code>org.cibseven</code> classes are unreadable for Camunda (module 9); with CIB seven the extra tables stay</td><td>Shipments, payments and messages done by the fork do not vanish from the outside world</td></tr>
<tr><td>When to choose it</td><td>The problem with the fork shows after a few hours or days</td><td>The problem shows at once, before the fork has done anything outside</td></tr>
</tbody>
</table>
""" + frame('warn', 'Watch out', 'The way back has an expiry date', r"""<p>Going back to Camunda works as long as the fork does not change the schema in a way Camunda does not know, and the code does not start writing variables with fork classes. After the first fork update with a schema change, or after moving to the new API, the way back is gone. Write down until when it is kept, and after that date drop it deliberately.</p>""") + r"""
"""),
("A checklist for the whole migration", r"""
<p>This list collects the most important checks from the whole course, in working order. Each item points to the module where it is discussed and checked on a running engine.</p>
<table>
<thead><tr><th>Module</th><th>Check</th></tr></thead>
<tbody>
<tr><td>1–2</td><td>The chosen fork and the reason written down: release model, support, fit with the current stack</td></tr>
<tr><td>3</td><td>Inventory: dependencies, extensions, plugins, classes in variables, scripts, REST clients</td></tr>
<tr><td>4</td><td>Production on Camunda 7.24; Java and Spring Boot in the versions the fork requires</td></tr>
<tr><td>5–6</td><td>Recipe run, manual fixes done, <code>META-INF/services</code> files checked including their content</td></tr>
<tr><td>7</td><td>Models unchanged or deliberately moved to the new namespace; descriptors and configuration with the new prefix where the fork requires it</td></tr>
<tr><td>8</td><td>Database scripts chosen for the fork and rehearsed on a copy; the id collision in the schema log known</td></tr>
<tr><td>9</td><td>Variables with <code>org.camunda</code> classes found and converted; running instances completed on a copy</td></tr>
<tr><td>10</td><td>Workers, REST clients and web applications checked; REST authentication on</td></tr>
<tr><td>11</td><td>Tests give the same result as before the migration; test configuration file and properties in code fixed</td></tr>
<tr><td>12</td><td>Patch path decided; Run only with <code>--production</code>; monitoring and alerts on the new logger names</td></tr>
<tr><td>13</td><td>A switch-day script from the dress rehearsal; a rollback plan with an expiry date</td></tr>
</tbody>
</table>
<p>If an item cannot be ticked, it is better to move the switch date than to carry an unknown into production. Throughout the course, the quiet things brought the most surprises: a configuration file read under another name, a property ignored without a warning, a test that checked nothing. Loud errors, such as a failed compilation, were the easiest.</p>
"""),
("When a fork stops being enough", r"""
<p>A fork buys time: it lets you stay on a familiar engine with security fixes, without rewriting processes. It does not change the nature of Camunda 7. It is still an engine embedded in a shared relational database, with a way of working we have known for years. So decide from the start whether the fork is a destination or a bridge.</p>
<table>
<thead><tr><th>A fork as the destination makes sense when</th><th>Time to plan further when</th></tr></thead>
<tbody>
<tr><td>The embedded engine and transactions shared with the application are an important part of the project</td><td>Scale requires separating the engine from the application, or many clusters</td></tr>
<tr><td>The processes are stable and need no new features</td><td>You need features the fork does not develop, or develops more slowly than you need</td></tr>
<tr><td>The team knows Camunda 7 and wants to keep its way of working</td><td>The organisation is moving to Camunda 8 or another engine in other projects anyway</td></tr>
<tr><td>The project health signals are good (module 12)</td><td>The release pace slows, security fixes come late, fewer people outside one company contribute</td></tr>
</tbody>
</table>
<p>If the fork is a bridge, the work from this course is not wasted. The inventory, the comparison tests, and the knowledge of Java-serialized variables and running instances carry straight over to a move to Camunda 8, which a separate course on this site covers. The Camunda 8.10 migration tools (the diagram converter, OpenRewrite recipes for code and the Data Migrator for running instances) are designed for Camunda 7. We did not check how they work on a database after a fork, so with such a plan verify it on a copy before the fork starts writing anything to the database that Camunda 7 does not know.</p>
""" + frame('c7', 'Operaton and CIB seven', 'Two forks, two risk profiles', r"""<p>Operaton gives fixes to everyone every month, but only in the latest line and with no company to guarantee them. CIB seven has a company and long support, but fixes between main releases come with a contract. Both passed the same trials in this course on the same application and database. Choosing between them is therefore more a decision about the maintenance model than about technology.</p>""") + r"""
"""),
],
quiz=[
("What should be known before switch day?", ["Nothing, everything is measured in production", "Every timing and count from the dress rehearsal on a copy of the production database", "Only the fork's start time", "Only the database size"], 1, "Nothing should happen for the first time in production."),
("How long was the application unavailable during the switch to Operaton in the lab?", ["A few minutes", "About 7 seconds", "An hour", "Not at all"], 1, "Stop, backup, script and fork start."),
("What happened to the 666 shipments started on Camunda after the switch?", ["They created incidents", "The fork's worker completed all of them", "They had to be started again", "They were cancelled"], 1, "The external tasks waited in the same table."),
("How did the run on CIB seven 3.0.0 differ?", ["The instances did not move", "A longer start and 15 extra tables, the same instance result", "It required a data migration", "New definition versions"], 1, "The chain of four scripts took 0.19 s."),
("When should you roll back by restoring the pre-switch backup?", ["Always", "When the problem showed at once, before the fork did anything outside", "After a week of fork work", "Never"], 1, "Work done on the fork is lost after a restore."),
("When does the way back to Camunda 7 stop working?", ["After the first restart", "When the fork changes the schema in a way Camunda does not know, or the code writes variables with fork classes", "After 24 hours", "It never stops"], 1, "Write down its expiry date."),
("What carries straight over from a fork migration to a later move to Camunda 8?", ["Delegate code unchanged", "The inventory, comparison tests and knowledge of variables and running instances", "The database schema", "The web applications"], 1, "C8 tools on a post-fork database have to be checked separately."),
],
)
