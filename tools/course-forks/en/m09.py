import os, runpy
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm09_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=9, t="Running instances and the switch", short="The switch", track="Data and the switch",
intro="At the moment of the switch the database is full of work in progress: user tasks, timers, async jobs, external tasks with locks, and variables. This module checks what the fork takes over without a word and what needs preparing while Camunda is still running. Most attention goes to variables serialized with a class name from the org.camunda package, because they can stop work after the switch and block the way back.",
lessons=[
("What is waiting in the database at the switch", r"""
<p>The lab database copy has orders in three typical states: W-200 and W-201 wait for approval, each with a three-day boundary timer ticking; W-203 has an async job before shipping. In the jobs table it looks like this:</p>
""" + code('text', C['STATE']) + r"""
<p>None of these rows contains anything that was renamed in the forks. Job types and handler configurations such as <code>timer-transition</code> or <code>async-continuation</code> are internal engine names, shared by Camunda and both forks. The same goes for user tasks, message subscriptions and the execution tree. The risk lies elsewhere:</p>
<table>
<thead><tr><th>What is in the database</th><th>Does the fork take it over</th><th>What to watch for</th></tr></thead>
<tbody>
<tr><td>User tasks, subscriptions, executions</td><td>Yes, unchanged</td><td>Nothing</td></tr>
<tr><td>Timers</td><td>Yes</td><td>Timers that came due during the break fire right after startup (lesson 2)</td></tr>
<tr><td>Async jobs</td><td>Yes</td><td>Locks left by a stopped Camunda and suspended job definitions (lessons 2 and 5)</td></tr>
<tr><td>External tasks</td><td>Yes</td><td>Worker locks expire on their own schedule, whatever the engine</td></tr>
<tr><td>Delegates and expressions in models</td><td>Yes</td><td>The names of your classes and beans do not change</td></tr>
<tr><td>Java-serialized variables</td><td>Depends on the class</td><td>A class from the <code>org.camunda</code> package does not exist in the fork (lessons 3 and 4)</td></tr>
</tbody>
</table>
"""),
("Timers and async jobs after the engine change", r"""
<p>To avoid waiting three days, we moved the due date of order W-201's timer to yesterday while no engine was running, and started Operaton with the job executor on:</p>
""" + code('text', C['TIMER']) + r"""
<p>The timer fired 0.2 seconds after the application started, and the order ended at the "Expired" event. W-203's async job, created long ago by Camunda, ran at the same moment. The fork does not tell jobs it created from jobs Camunda created, because the database holds no such information.</p>
<p>Three things follow that need planning:</p>
<ol>
<li><strong>Overdue timers all fire at once.</strong> If the break lasts an hour, everything that was due in that hour starts in the first seconds after the fork starts. Count those timers with a query on <code>duedate_</code> in <code>act_ru_job</code> and check whether the systems on the other side can take such a peak.</li>
<li><strong>Locks of a stopped Camunda.</strong> A job that Camunda acquired and did not finish before stopping has a lock owner and an expiry time in the database. The fork will take it only after the lock expires, by default after five minutes. The simplest approach is to stop Camunda gracefully, after turning off its job executor first.</li>
<li><strong>External tasks locked by workers.</strong> A worker that fetched a task from Camunda can complete it on the fork, because REST and the ids are the same. If the worker died together with Camunda, the task returns to the pool after its own lock duration.</li>
</ol>
"""),
("Variables with Camunda classes", r"""
<p>A Java-serialized variable stores the object's bytes in the database and its class name in the <code>TEXT2_</code> column. As long as it is a class from your own code, like <code>shop.Order</code>, the fork reads it without trouble. The trouble starts when the variable holds an object of a Camunda class. The most common example is saving, as a whole, the map returned by <code>execution.getVariables()</code>, which is a <code>VariableMapImpl</code> object:</p>
""" + code('text', C['SNAPSHOT_C7']) + r"""
<p>After switching to Operaton, the same instance behaves like this:</p>
""" + code('text', C['SNAPSHOT_FORK']) + r"""
<table>
<thead><tr><th>Operation</th><th>Result</th></tr></thead>
<tbody>
<tr><td>Reading all variables with deserialization (the default in REST, Tasklist, Cockpit)</td><td>Error ENGINE-09017 for the whole instance</td></tr>
<tr><td>Reading without deserialization, or a single other variable</td><td>Works</td></tr>
<tr><td>Task form variables</td><td>Error</td></tr>
<tr><td>Completing a task without reading this variable</td><td>Works</td></tr>
<tr><td>Fetching an external task without a variable list</td><td>Works, but the worker gets raw bytes; with <code>deserializeValues</code>, an error</td></tr>
</tbody>
</table>
<p>So the process can carry on, but every tool that shows all variables stops working for that instance. CIB seven behaves the same, because there the class is called <code>org.cibseven.bpm.engine.variable.impl.VariableMapImpl</code>, and no archive contains the class under its old name.</p>
""" + frame('warn', 'Watch out', 'Not only VariableMap', r"""<p>The same problem affects any object from the <code>org.camunda</code> package in a Java-serialized variable, and also your own object that has a field of such a type, for example a typed value or a Spin node. The class name in <code>TEXT2_</code> shows only the top-level class, so an object with a Camunda-typed field shows up only when you try to read it on a database copy.</p>""") + r"""
"""),
("Converting before the switch, and the way back", r"""
<p>Such variables have to be found and rewritten while Camunda is still running, because only Camunda can read them. Start with a query on <code>act_ru_variable</code> with <code>type_ = 'serializable'</code> and a class name from <code>org.camunda</code>, and then try reading all variables of every running instance on a database copy with the fork; that also catches objects with fields of Camunda types. The conversion itself is easiest through Camunda's REST or Java API: read the value and write it back in a form that does not depend on an engine class:</p>
""" + code('text', C['CONVERT']) + r"""
<p>After the conversion the variable has the type <code>json</code>, and the fork reads the whole instance without an error. The current value in history (<code>/history/variable-instance</code>) has the new form too. The old entry stays only in the history details: <code>/history/detail</code> returns an <code>errorMessage</code> field with ENGINE-09017 for it instead of a value, but does not fail the whole query. That is usually acceptable, and it goes away with the old history. You also have to fix the code that writes such variables, or after the switch the fork will create new ones, this time with its own class name.</p>
<p>That other side matters for the way back. A variable written by the fork with a class from its package cannot be read by Camunda:</p>
""" + code('text', C['REVERSE']) + r"""
<p>As long as you want to keep the way back to Camunda open, the code must not write objects of engine classes, Camunda's or the fork's, into variables. The simplest way to enforce that is to turn off Java serialization for new variables and use JSON for domain objects.</p>
"""),
("The order of steps, and switching without downtime", r"""
<p>The simplest switch is a short break: Camunda stops, the scripts run, the fork starts. Can it be done without a break? We ran Camunda and Operaton at the same time on the same database, each with its job executor and the shipping worker, and pushed 60 orders through them crosswise:</p>
""" + code('text', C['DUAL']) + r"""
<p>All orders completed, with no incidents and no failed jobs, and the async jobs were spread across both engines. A short period with both running is therefore technically possible and lets you move traffic gradually. There are two conditions: both engines must understand the same models (module 7), and neither may write variables with engine classes (previous lesson).</p>
""" + frame('warn', 'Watch out', 'Suspended job definitions carry over to the fork', r"""<p>A tempting way to quiet Camunda before the switch is to suspend job definitions. That state is stored in the database, though, so the fork inherits it:</p>""" + code('text', C['SUSPEND']) + r"""<p>If you use suspension, activation has to be in the switch plan as a separate step. To quiet Camunda itself, turning off the job executor in its configuration is the better tool.</p>""") + r"""
<p>The order that worked in the lab:</p>
<ol>
<li><strong>Days before, on Camunda.</strong> Convert variables with engine classes, build the indexes with <code>CONCURRENTLY</code> (module 8), rehearse the whole thing on a database copy.</li>
<li><strong>Quiet down.</strong> Camunda's job executor off, incoming traffic paused or sent to a queue.</li>
<li><strong>Stop and back up.</strong> Stop Camunda gracefully, back up the database.</li>
<li><strong>Scripts.</strong> In a transaction, stopping on error, before the fork's first start.</li>
<li><strong>Start the fork.</strong> One instance first, review the startup log (plugin list, no errors), then the rest.</li>
<li><strong>Check.</strong> Overdue timers and async jobs executed, variables of a few running instances readable, one full pass of a new process.</li>
<li><strong>Traffic.</strong> Resume incoming traffic and the workers.</li>
</ol>
"""),
],
quiz=[
("Will the fork execute an async job created by Camunda 7.24?", ["No, it has to be created again", "Yes, the database does not record which engine created it", "Only after migrating the instance", "Only in CIB seven"], 1, "Job types and handler configurations are shared."),
("What happens to timers that came due during the break?", ["They are lost", "They fire right after the fork starts", "They are shifted by the length of the break", "They have to be activated by hand"], 1, "In the lab the timer fired 0.2 s after startup."),
("What does the fork return when reading all variables of an instance with a variable of class org.camunda...VariableMapImpl?", ["An empty map", "Error ENGINE-09017 for the whole instance", "A warning in the log", "The variable as text"], 1, "The class under its old name does not exist in the fork."),
("Which action still worked despite such a variable?", ["Task form variables", "Completing the task without reading this variable", "Reading all variables with deserialization", "fetchAndLock with deserializeValues"], 1, "The process can carry on, but tools that show variables stop working."),
("Where must such variables be rewritten?", ["On the fork after the switch", "On Camunda before the switch, because only it can read them", "In the database with an UPDATE", "Nowhere, the fork converts them"], 1, "For example, read over REST and write back as Json."),
("Can Camunda and Operaton run at the same time on the same database?", ["No, the database rejects the second engine", "Yes, 60 orders went through without incidents", "Only without the job executor", "Only in read-only mode"], 1, "Provided they share the models and no variables hold engine classes."),
("What happens to job definitions suspended on Camunda before the switch?", ["The fork activates them", "They stay suspended on the fork as well", "They are deleted", "The fork refuses to start"], 1, "The suspension state is stored in the database."),
],
)
