import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm14_code.py'))
code = C['code']

M = dict(
n=14, t="Data Index and Jobs Service", short="Data Index and Jobs", track="Data and operations",
intro="Module 13 showed that the process database keeps only active instances as binary blocks that cannot be searched. Apache KIE's answer is the Data Index: a separate data model fed by events from the engine, with a GraphQL API to search instances, tasks and timers, including finished ones. In this module we run it in the compact architecture, that is in the same service and database as the processes. We search instances by variables, look at history, move a timer with a mutation and run into a mutation that silently wipes data.",
lessons=[
("The Data Index in the same service", r"""
<p>In the compact architecture the Data Index and the job engine are add-ons to the process service. Their versions come from a separate BOM:</p>
""" + code('xml', C['POM_EN']) + r"""
<p>The configuration adds a reactive URL to the ordinary data source, which the Data Index uses, and service URLs that in this setup point at the service itself. Without turning OIDC off the service does not start at all, as we saw in module 2:</p>
""" + code('properties', C['PROPS']) + r"""
<p>Startup took 5 seconds instead of 2, because on the first run four add-ons ran their own migrations:</p>
""" + code('text', C['TABLES']) + r"""
<p>Each add-on has its own migration history table, so they can be added and removed independently. The <code>processes</code>, <code>nodes</code>, <code>tasks</code> and <code>jobs</code> tables are the Data Index model: ordinary columns and rows, unlike the <code>payload</code> block.</p>
<table>
<thead><tr><th>Setup</th><th>Where the Data Index runs</th><th>How it gets events</th></tr></thead>
<tbody>
<tr><td>Compact (this module)</td><td>In the process service, same database</td><td>Directly, in the same transaction</td></tr>
<tr><td>Distributed</td><td>A separate service from the <code>incubator-kie-kogito-data-index-postgresql:10.2.0</code> image</td><td>Events sent by the process service</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>Like Operate and Tasklist without Elasticsearch</b></div><p>In Camunda 8 the engine exports records to a separate store that Operate, Tasklist and the search API read from. The Data Index plays a similar role, but in the compact setup it sits in the same PostgreSQL database as the processes and needs no separate search cluster.</p></aside>
"""),
("Searching instances with GraphQL", r"""
<p>The <code>/graphql</code> endpoint takes requests with a <code>query</code> field. After creating three orders with business keys and sending the signal to two of them, a query for everything looks like this:</p>
""" + code('text', C['ALL']) + r"""
<p>Variables are a plain JSON object, and the node list shows where the instance has been and where it is now: a node without an exit time is active. Instance S-2 stands on the <em>Paid</em> event, the others on the <em>Ship</em> task. Filters work on instance fields and on variables:</p>
""" + code('text', C['FILTERS']) + r"""
<ol>
<li><strong>The business key finally works.</strong> The process endpoint rejected it as an invalid UUID, here it is an ordinary filter field.</li>
<li><strong>Variable filters know types.</strong> <code>greaterThan</code> on the amount compares numbers, so only the order for 900 was left.</li>
<li><strong>Sorting, paging and counting are built in.</strong> Plus <code>CountProcessInstances</code>, <code>CountUserTaskInstances</code> and <code>CountJobs</code> with the same filters.</li>
</ol>
<p>User tasks have their own query, with groups, owner and a link to the instance:</p>
""" + code('text', C['TASKS']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Note</span><b>Introspection has a limit</b></div><p>A full schema query with many <code>fields</code> at once was rejected by the server with <code>BadFaithIntrospection</code>. Ask for the query type and the mutation type separately, or use a tool that fetches the schema in parts.</p></div>
"""),
("History: finished and aborted", r"""
<p>The S-1 task was claimed and completed by the user <code>piotr</code> from group <code>warehouse</code>, and I removed instance S-3 with <code>DELETE</code>. The Data Index remembers both:</p>
""" + code('text', C['HISTORY_EN']) + r"""
<table>
<thead><tr><th>Order</th><th>In the process database</th><th>In the Data Index</th></tr></thead>
<tbody>
<tr><td>S-1, completed</td><td>No row</td><td><code>COMPLETED</code>, end time, task <code>Completed</code> with owner, timer <code>CANCELED</code></td></tr>
<tr><td>S-2, active</td><td>A row with the state block</td><td><code>ACTIVE</code></td></tr>
<tr><td>S-3, aborted</td><td>No row</td><td><code>ABORTED</code>, task <code>Obsolete</code>, timer <code>CANCELED</code></td></tr>
</tbody>
</table>
<p>In the compact setup the Data Index writes its data in the same transaction as the engine. You can see it in a failed start with a repeated business key: the transaction rolled back and no trace of the attempt was left in the Data Index.</p>
""" + code('text', C['ROLLBACK_EN']) + r"""
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Read from the Data Index, change through the service</b></div><p>Send list screens, reports and search to GraphQL, because only there do you have finished instances and variable filters. Send state changes to the generated process and task endpoints. The last lesson shows why this split matters.</p></aside>
"""),
("Timers as jobs", r"""
<p>The <em>Ship</em> task has a non-interrupting reminder timer after one hour. Each timer is a job in the job engine, visible in the <code>Jobs</code> query. Instead of waiting an hour, I moved the due time with a mutation:</p>
""" + code('text', C['JOBS_EN']) + r"""
<ol>
<li><strong>The mutation worked.</strong> Five seconds later the <em>Remind</em> script printed the order number, and the job is <code>EXECUTED</code> with an execution counter of 1.</li>
<li><strong>The mutation's answer is misleading.</strong> The returned object shows the old due time of 05:51, so you have to confirm the effect with another query, not from the answer.</li>
<li><strong>Job states tell the story.</strong> <code>SCHEDULED</code> is waiting, <code>EXECUTED</code> fired, <code>CANCELED</code> was cancelled because the task finished earlier or the instance was aborted.</li>
</ol>
<p>In the distributed setup the same role is played by a separate Jobs Service from the <code>incubator-kie-kogito-jobs-service-postgresql:10.2.0</code> image, and the process service sends it requests to create and cancel jobs. The <code>embedded-jobs</code> add-on does the same inside the same Java process.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>A timer as a job</b></div><p>In Camunda 7 a timer is a row in <code>ACT_RU_JOB</code> handled by the Job Executor, and its due date is changed with <code>ManagementService.setJobDuedate</code>. Apache KIE has the same model, only the jobs live in a separate component and the due time is changed through GraphQL or the Jobs Service REST API.</p></aside>
"""),
("Mutations and their traps", r"""
<p>The Data Index GraphQL also has mutations that change the state of instances, tasks and timers in the process service:</p>
""" + code('text', C['MUTATIONS']) + r"""
<p>That is handy for admin tools, but one mutation behaves differently from what its name suggests. I wanted to correct the customer's name in instance S-2:</p>
""" + code('text', C['UPDATE']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Trap</span><b>UpdateVariables replaces all variables, and the Data Index does not see it</b></div><p>The engine treated the object it got as the full set of variables: the amount, order number and status became <code>null</code>. The Data Index received only the customer change and still shows the old values of the other fields. From now on a screen built on GraphQL shows an order for 900 whose amount the engine no longer knows.</p></div>
<ol>
<li><strong>When changing variables, send the full set.</strong> Read all variables, change one and send everything, or use <code>PATCH</code> on the process endpoint from module 4, which changes only the given fields.</li>
<li><strong>The Data Index is a copy.</strong> Usually consistent, but built from events. When the result has to be certain, for example before a payment decision, read the instance from the process service.</li>
<li><strong>Mutations are an operator's tool.</strong> The management console from module 15 works on the same GraphQL. In application code it is better to call the process endpoints you know from earlier modules.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Try a mutation on a copy before using it in production</b></div><p>A mutation's name does not tell you whether it changes one field or replaces everything. Try every mutation you plan to use in operating procedures on a test instance, and compare the result in the process service with the result in the Data Index.</p></aside>
"""),
],
quiz=[
("What can you not do without the Data Index, given the database from module 13?", ["Run a process", "Search finished instances and filter by variables", "Complete a task", "Send a signal"], 1, "The process database keeps only active instances as binary blocks."),
("How do you find an instance by business key?", ["GET /shop/S-2", "ProcessInstances(where: {businessKey: {equal: \"S-2\"}})", "The business_key_mapping table via REST", "You cannot"], 1, "The process endpoint rejects the key as an invalid UUID."),
("What state did the task of aborted instance S-3 have in the Data Index?", ["Completed", "Obsolete", "Ready", "It was deleted"], 1, "That instance's timer became CANCELED."),
("What was left in the Data Index after a start rolled back because of a duplicate key?", ["An instance in ERROR", "Nothing", "An ABORTED instance", "An empty entry"], 1, "In the compact setup the write happens in the same transaction."),
("What did the JobReschedule mutation's answer show?", ["The new due time", "The old due time, although the timer fired at the new one", "An error", "An empty result"], 1, "You have to check the effect with another query."),
("What did ProcessInstanceUpdateVariables do with a customer field?", ["Changed only customer", "Replaced all variables, the rest became null", "Rejected the change", "Created a new instance"], 1, "The Data Index still showed the old values of the other fields."),
("Where should you read from when the result must be certain?", ["Always the Data Index", "The process service", "The payload table", "The logs"], 1, "The Data Index is a copy built from events."),
],
)
