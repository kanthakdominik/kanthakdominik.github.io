import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm16_code.py'))
code = C['code']

M = dict(
n=16, t="History and queries", short="History", track="Operations and quality",
intro="What the engine records in history at each level, a history level for a single process, the task log, queries through the API and native SQL queries, and finally cleaning up history: the built-in cleanup, deleting in batches, and where to run reports so they do not load the engine.",
lessons=[
("History levels", r"""
<p>Every process run leaves a trace in the <code>ACT_HI_*</code> tables. How much of a trace depends on the <code>flowable.history-level</code> setting. In a Spring Boot application the default level is <code>audit</code>. To see the differences, we ran the same short process at every level and counted the new rows in the history tables:</p>
""" + code('text', C['LEVELS']) + r"""
<table>
<thead><tr><th>Level</th><th>What you get</th><th>When to choose it</th></tr></thead>
<tbody>
<tr><td><code>none</code></td><td>Nothing. After completion the instance disappears without a trace.</td><td>Technical processes where only the result matters</td></tr>
<tr><td><code>activity</code></td><td>Instances, the activity trail and the last variable values, but no user tasks and no links to people</td><td>Rarely: no tasks in history is usually a problem</td></tr>
<tr><td><code>audit</code></td><td>Also tasks, and who was a candidate, who claimed and who completed</td><td>The default choice for business processes</td></tr>
<tr><td><code>full</code></td><td>Also every change of every variable separately</td><td>When you must reconstruct how data changed, for example for an audit</td></tr>
</tbody>
</table>
<p>The level is set for the whole engine, but a single process can change it in its own definition. With the engine at <code>full</code>, a technical process with level <code>none</code> did not write a single history row. This is useful for processes started thousands of times a day, for example periodic control jobs:</p>
""" + code('xml', C['PER_PROCESS']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>The same level names</b></div><p>Camunda 7 has the same four levels, since both engines grew out of Activiti. The difference is the default level in the Spring Boot starter (<code>full</code> there) and that Camunda 7 also allows a custom history level as a class. When switching engines, compare what your reports really need.</p></aside>
"""),
("What exactly goes into history", r"""
<p>The activity history is a row for every element the token passed through, including every sequence flow. Our process with four elements left seven rows:</p>
""" + code('text', C['ACTS']) + r"""
<p>With large processes this grows fast: a process with a hundred elements run a million times is over a hundred million rows in <code>ACT_HI_ACTINST</code>. This table is usually the first to take most of the space in the database.</p>
<h4>Variables and their changes</h4>
<p>The <code>ACT_HI_VARINST</code> table holds one value per variable: the last one. At <code>full</code> the <code>ACT_HI_DETAIL</code> table is added, with every assignment as its own row. The script in our process set <code>total</code> twice, and both values were stored:</p>
""" + code('text', C['DETAILS']) + r"""
<h4>The task log</h4>
<p>Task history says who completed a task and when. It does not say who claimed it, gave it back, delegated it or changed its due date. That is what the task log is for. It is off by default and has no YAML setting. You turn it on in the engine configuration:</p>
""" + code('java', C['TASKLOG_CFG']) + code('text', C['TASKLOG']) + r"""
<p>In the test the user field in the log was empty, because no user was logged in. In an application with Spring Security from module 14, the log records who performed the operation. The log also lets you add your own entries through <code>createHistoricTaskLogEntryBuilder</code>, for example a status change in an external system.</p>
"""),
("Querying history", r"""
<p>The history service has queries for every kind of data: instances, activities, tasks, variables, details, the task log. They work like the runtime queries from module 7: you combine conditions with method calls and take the result as a count, a single row, a list or a page of a list.</p>
""" + code('java', C['QUERIES']) + r"""
<ol>
<li><code>includeProcessVariables()</code> adds the variables to the instances in one query. Without it, every instance in the list means a separate query for its variables.</li>
<li>Conditions on variables turn into joins with the variable table. Each extra condition is another join, so a query with five conditions on a large history can be slow.</li>
<li>The <code>or()</code> and <code>endOr()</code> block combines conditions with OR. Outside the block, conditions are combined with AND.</li>
<li><code>listPage(from, count)</code> always with ordering. Without it, the row order depends on the database and pages can repeat.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>History has no indexes for your queries</b></div><p>Flowable creates indexes for the queries it needs itself. Searching by a variable value or by end date in a large history can scan whole tables. If an application screen regularly searches history, check the query plan in the database and add your own index, or move that search out of the engine.</p></aside>
"""),
("Native queries", r"""
<p>When the API is not enough, every query has a native version. You write SQL, and the engine turns the result into the same objects as a normal query. Take the table name from the management service instead of hard-coding it, because the engine may run with a table prefix or in another schema:</p>
""" + code('java', C['NATIVE']) + r"""
<p>Parameters use the <code>#{name}</code> syntax, not string concatenation. The engine passes them to the database as query parameters, so there is no risk of SQL injection from user data.</p>
<table>
<thead><tr><th>Benefit</th><th>Cost</th></tr></thead>
<tbody>
<tr><td>Any joins, including with the application's own tables</td><td>A dependency on the internal schema, which may change with an upgrade</td></tr>
<tr><td>The result as ordinary Flowable objects</td><td>The SQL must return all columns of the main table</td></tr>
<tr><td>Full control over the query plan</td><td>Syntax differences between databases (variable value column types: <code>LONG_</code>, <code>DOUBLE_</code>, <code>TEXT_</code>)</td></tr>
</tbody>
</table>
<p>Treat native queries as an exception, covered by a test. A test from module 15 that runs such a query on real data will catch a schema change after a Flowable upgrade before production does.</p>
"""),
("Cleaning up history", r"""
<p>History grows forever until someone deletes it. Flowable has a built-in cleanup, which is off by default:</p>
""" + code('yaml', C['CLEAN_YAML']) + r"""
<p>Once on, the engine sets up a timer that every night at one o'clock creates a batch that deletes instances finished longer ago than the given period. The deletion is done by ordinary asynchronous jobs, piece by piece. A run with the clock moved forward:</p>
""" + code('text', C['CLEAN_LOG']) + r"""
<ol>
<li>Only finished instances are deleted. An instance that runs for two years stays, with all its history.</li>
<li>The period counts from the end of the instance, not its start.</li>
<li>The case engine has its own cleanup timer and cleans case history separately.</li>
<li>Deletion goes through the job executor, so on a node with the executor off nothing happens.</li>
</ol>
<h4>Deleting by hand</h4>
<p>When you need another rule, for example a shorter period for one process, delete history yourself. Historic process instance queries have three ways of deleting, depending on the number of rows:</p>
""" + code('java', C['DELETE']) + r"""
<p>In the test, deleting in a batch of two instances at a time left only the instance that was still running, together with its variables. Deleting many instances in one transaction is simple, but with hundreds of thousands of rows it locks tables and can exceed the transaction timeout. A batch splits the work into pieces done by jobs.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Decide on retention before production</b></div><p>Agree with the business and the legal team how long history must be available, and turn on the cleanup from day one. Deleting the first year of history from a large database takes many hours, while a cleanup that runs every night from the start deletes only one day.</p></aside>
"""),
("History and reporting", r"""
<p>The history tables are designed for the engine's needs: short queries about one instance, about a user's tasks, about a run. Business reports ask other questions: how many orders finished last month, what was the average packing time per warehouse, how many complaints missed their deadline. Such queries read millions of rows, and they do it in the same database where the engine runs processes.</p>
<table>
<thead><tr><th>Approach</th><th>Benefits</th><th>Drawbacks</th></tr></thead>
<tbody>
<tr><td>Reports straight on <code>ACT_HI_*</code></td><td>Nothing to build</td><td>Loads the engine's database, depends on the internal schema, stops working after history cleanup</td></tr>
<tr><td>A read replica of the database</td><td>Does not load the main database</td><td>The same schema and the same cleanup limits</td></tr>
<tr><td>Your own events to a data warehouse</td><td>A data model made for reports, history independent of cleanup</td><td>You have to build and maintain the export</td></tr>
</tbody>
</table>
<p>The third way is the cleanest. An engine event listener or the execution listeners from module 6 publish business facts (order accepted, packed, shipped) to a queue or a reporting table, in a format the reporting team understands. The engine's history then serves current cases and can be short.</p>
<aside class="call c7"><div class="call-h"><span class="tag">Comparison</span><b>Camunda 7 and Camunda 8</b></div><p>Camunda 7 keeps history in the same database, like Flowable, and has a similar cleanup, but with a time to live set per process definition. Camunda 8 separates execution from history: the engine exports records to a separate data store used by Operate and Tasklist. What you have to build yourself in Flowable is part of the architecture in Camunda 8, but also one more system to run.</p></aside>
"""),
],
quiz=[
("What history level does Flowable use by default in Spring Boot?", ["none", "activity", "audit", "full"], 2, "Camunda 7's Spring Boot starter defaults to full."),
("What is missing from history at activity level compared with audit?", ["Process instances", "Variables", "User tasks and links to people", "The activity trail"], 2, "In the test: TASKINST=0 and IDENTITYLINK=0."),
("Where does each separate variable change go at full level?", ["ACT_HI_VARINST", "ACT_HI_DETAIL", "ACT_HI_ACTINST", "ACT_RU_VARIABLE"], 1, "VARINST keeps only the last value."),
("How do you turn off history for one process when the engine runs at full?", ["You cannot", "With the flowable:historyLevel extension in the process definition", "By deleting history after completion", "With the isExecutable attribute"], 1, "A process with historyLevel none wrote no rows at all in the test."),
("How do you pass a parameter to a native query safely?", ["Concatenate it into the SQL text", "With the #{name} syntax and the parameter method", "Through a process variable", "You cannot"], 1, "The engine passes it to the database as a query parameter."),
("Which instances does the built-in history cleanup delete?", ["All older than the period", "Only those finished longer ago than the period", "Only cancelled ones", "Only instances with errors"], 1, "A running instance stays with all its history."),
("Why delete large amounts of history in a batch rather than with one deleteWithRelatedData?", ["A batch is more precise", "One transaction over hundreds of thousands of rows locks tables and can exceed the timeout", "deleteWithRelatedData does not delete variables", "A batch also deletes running instances"], 1, "A batch splits the work into jobs done piece by piece."),
],
)
