import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm15_code.py'))
code = C['code']

M = dict(
n=15, t="Standalone activities, priority and routing", short="Activities, priority, routing", track="Advanced",
intro="This module brings together three tools that decide what runs first and where. Standalone Activities, generally available since September 2026, let you run a durable task with retries without writing a workflow. Priority and fairness set the order of tasks waiting in a queue, and routing to worker-specific queues lets several steps run on the same machine. We checked each behaviour on the server, and with priority we ran into a detail without which the results look random.",
lessons=[
("Standalone activities", r"""
<p>Until now an activity was always part of a workflow. If you simply wanted to generate a report with retries on errors, you had to write a workflow with one activity. A standalone activity is an activity started directly from a client, with its own id, timeouts and retry policy, and no workflow around it. The feature has been generally available in all SDKs since 15 September 2026.</p>
""" + code('java', C['SA']) + r"""
<p>The worker registers the <code>Reports</code> implementation exactly as for an activity in a workflow, because for the worker this is an ordinary activity task on the <code>reports</code> queue. We ran two reports. The second uses a PDF service that fails the first two times:</p>
""" + code('text', C['SA_OUT']) + code('text', C['SA_DESC']) + r"""
<p>The execution context shows <code>workflowId=null</code>, because there is no workflow. Even so, the server retried the activity twice, one second apart, and remembered the last failure, the attempt number and the worker identity. Durability is the same as in a workflow: had the worker died midway, the activity would have gone back to the queue after <code>StartToCloseTimeout</code>.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>Primitive types in the signature</b></div><p>The first version of the interface had an <code>int month</code> parameter. The call through <code>ActivityClient</code> failed before anything reached the server:</p>""" + code('text', C['PROBE']) + r"""<p>The client identifies the method by calling the <code>Reports::generate</code> reference on a dummy with empty arguments, and <code>null</code> cannot be unboxed into an <code>int</code>. After switching to <code>Integer</code> everything worked. Workflows do not have this problem, because the activity stub is called with real values.</p></aside>
"""),
("Managing standalone activities", r"""
<p>Standalone activities have their own CLI command set, similar to the workflow commands: <code>start</code>, <code>execute</code>, <code>result</code>, <code>describe</code>, <code>list</code>, <code>count</code>, <code>cancel</code>, <code>terminate</code> and <code>delete</code>:</p>
""" + code('text', C['CLI']) + r"""
<ol>
<li>An activity id behaves like a workflow id. Once the activity has finished, the id can be reused and a new run is created, which is why <code>report-acme-11</code> appears twice in the list.</li>
<li>While an activity with that id is still running, a second start fails with <code>activity execution already started</code>. This is the same duplicate protection we know from workflows, and <code>setIdReusePolicy</code> and <code>setIdConflictPolicy</code> let you change it.</li>
<li>The list can be filtered with a query in the same language as the workflow list, more on that in module 16.</li>
</ol>
<table>
<thead><tr><th></th><th>Workflow with one activity</th><th>Standalone activity</th></tr></thead>
<tbody>
<tr><td>Code</td><td>Workflow interface and implementation plus the activity</td><td>Only the activity</td></tr>
<tr><td>History events</td><td>A dozen or so, including workflow tasks</td><td>No workflow history, only the activity's execution state</td></tr>
<tr><td>Retries, timeouts, heartbeat</td><td>Yes</td><td>Yes</td></tr>
<tr><td>Signals, timers, further steps</td><td>Yes</td><td>No; a second step needs a workflow</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>A job without a process</b></div><p>In Camunda every task for a worker belongs to a process instance, so even a single technical task needs a model with one service task. A standalone activity is Temporal's equivalent of a job that exists without a process: it has the engine's retries and durability, but no model and no instance.</p></aside>
"""),
("Priority", r"""
<p>By default tasks in a queue are handed to workers roughly in the order they were added. When workers are scarce, urgent tasks wait behind a long series of nightly batch tasks. Priority is a number from 1 to 5, where a smaller number means a more urgent task, and a task without a key gets the middle of the scale, 3. Priority is set in the options of an activity, a standalone activity or a workflow:</p>
""" + code('java', C['PRIO']) + r"""
<p>The test: with no worker running we first add six batch tasks with key 5, then three urgent ones with key 1, then three normal ones with key 3. Then a worker with a single activity slot starts and records the order in which it receives the tasks:</p>
""" + code('text', C['PRIO_OUT']) + r"""
<p>On the dev server with default settings the order looked random, although priority was working. Every task queue is split into four partitions, which is the default of <code>matching.numTaskqueueReadPartitions</code> and <code>matching.numTaskqueueWritePartitions</code> in the server code. Tasks spread over the partitions, priority applies within each one, and the worker polls a random partition. After starting a second server with a single partition the order matched the keys exactly: first all urgent tasks, then the normal ones, the batch ones last, and within a level in the order they were added.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>Priority is not an ordering guarantee</b></div><p>With many partitions and many workers, priority moves urgent tasks forward statistically, not strictly. That is enough to stop a nightly batch from blocking customer orders, but it does not replace business logic that needs strict order. Such order has to be ensured in the workflow, for example by running steps one after another.</p></aside>
"""),
("Fairness", r"""
<p>Priority solves urgency, but not the noisy neighbour. If one customer in a multi-tenant system drops a thousand tasks into the queue, the other customers at the same priority wait until all of them have run. A fairness key tells the server who a task belongs to, and the server hands tasks out in turn, evenly for each key within one priority level:</p>
""" + code('java', C['FAIR']) + r"""
<p>Tenant A added twelve tasks, then B and C three each, all with priority key 3:</p>
""" + code('text', C['FAIR_OUT']) + r"""
<p>Without fairness, B and C waited for all of A's tasks. With fairness on, tasks alternated A, B, C, and once B and C were done, A got the rest. A weight lets some keys get a larger share, for example customers on a more expensive plan.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>Fairness has to be switched on</b></div><p>In server 1.32 priority works out of the box, because the new task matcher is enabled by default. Fairness needs <code>matching.enableFairness=true</code> in dynamic config, which is off by default in the server code. Without it the fairness key is stored but ignored, which in tests looks like an ordinary queue.</p></aside>
"""),
("Routing to a specific worker", r"""
<p>Sometimes several steps must run on the same machine: the first downloads a large file to the local disk, the second processes it, the third cleans up. Temporal has no dedicated feature for this, because what we already know is enough: a task queue is just a name, and a workflow can choose it for each activity. Each worker process polls the shared queue and its own unique queue, and the first activity returns the name of the latter:</p>
""" + code('java', C['ROUTE']) + code('text', C['ROUTE_OUT']) + r"""
<p>Two worker processes handled two imports each, and processing always landed on the machine that had downloaded the file. The queue name goes into the history as the result of the first activity, so on replay the workflow picks the same queue.</p>
<ol>
<li>If the machine holding the file dies, the task on its queue is never picked up. Set <code>ScheduleToStartTimeout</code> on such activities, and when it expires, start again in the workflow from the download on another machine.</li>
<li>The same pattern routes tasks to machines with GPUs, to a particular region, or to a worker with access to a specific network. Then a queue per kind of machine is enough instead of a queue per machine.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>A queue is an address, not a kind of work</b></div><p>Design queues around who can do the task, not around what kind of task it is. A separate queue makes sense when tasks need different resources, different limits or a different machine. Splitting queues per activity type only multiplies workers and makes scaling harder.</p></aside>
"""),
],
quiz=[
("What is a standalone activity?", ["A local activity", "An activity started directly from a client, with retries and timeouts, without a workflow", "An activity without a worker", "A workflow without activities"], 1, "Generally available since 15 September 2026."),
("Why did the ActivityClient call with an int parameter fail?", ["The server does not support numbers", "The client calls the method reference on a dummy with nulls, and null cannot be unboxed into int", "No worker", "A wrong timeout"], 1, "The fix is Integer."),
("What happened on a second start with the same activity id while the first was still running?", ["A second one was created", "The error activity execution already started", "The first was cancelled", "Nothing"], 1, "After it finishes, the id can be reused."),
("Which priority key is the most urgent?", ["5", "3", "1", "0"], 2, "A smaller number is higher priority; the default is 3."),
("Why did the order look random on the default server?", ["Priority did not work", "The queue has 4 partitions, priority applies within each, and the worker polls a random one", "The worker had too many slots", "An SDK bug"], 1, "With one partition the order was exact."),
("What does a fairness key give you?", ["Higher priority", "Tasks handed out in turn for different keys within a priority level", "Encryption", "A separate queue"], 1, "It protects against the noisy neighbour."),
("What is needed for fairness to work in server 1.32?", ["Nothing", "Enabling matching.enableFairness in dynamic config", "Buying Cloud", "Changing the SDK"], 1, "By default the key is ignored."),
("How do you run several activities on the same machine?", ["You cannot", "The worker polls its own queue and the first activity returns its name for the next ones", "Always with a local activity", "With a signal"], 1, "The queue name goes into the history as a result."),
],
)
