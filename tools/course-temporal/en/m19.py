import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm19_code.py'))
code = C['code']

M = dict(
n=19, t="Workers in production", short="Workers in production", track="Production",
intro="The server executes nothing itself: every workflow step and every activity runs in a worker process. How much work flows through the system, and how fast, therefore depends largely on how you configure your workers. In this module we measured on server 1.32.3 and Java SDK 1.42.0 what happens when there are too few slots, how poller autoscaling reacts to a sudden burst, when the resource-based tuner helps and when it gets in the way, which metrics the SDK exposes, and how a graceful worker shutdown differs from an immediate one.",
lessons=[
("Slots and pollers", r"""
<p>A worker has two independent limits. <strong>Pollers</strong> are threads that hold open long-poll requests to the server and wait for tasks from the queue. <strong>Slots</strong> are places for tasks being executed right now: one workflow task or one activity occupies one slot until it finishes. A poller fetches a task only when a slot is free, so full slots stop fetching and tasks wait on the server. We read the Java SDK defaults from the options object:</p>
""" + code('text', C['DEFAULTS']) + r"""
<p>To see the limit at work, we wrote a workflow that starts a given number of activities in parallel, each sleeping for one second. We ran the same workflow with twenty activities on a worker with two slots and on one with twenty:</p>
""" + code('java', C['BATCH']) + code('text', C['SLOTS']) + r"""
<p>The activity code did not change, yet the run time fell from 11.5 to 2.5 seconds. The difference shows in the <code>activity_schedule_to_start_latency</code> metric: the time from scheduling an activity in the history to a worker picking it up. With two slots the last activity waited more than 9 seconds; with twenty the longest wait was 84 milliseconds. Execution itself took about a second in both cases.</p>
<p>During a run with two slots and thirty activities we looked at the queue and at the worker's metrics at the same moment:</p>
""" + code('text', C['BACKLOG']) + r"""
<ol>
<li><strong>The backlog is visible on the server.</strong> <code>task-queue describe</code> showed 24 activity tasks waiting for 6 seconds, with the add rate higher than the dispatch rate.</li>
<li><strong>The worker stops asking.</strong> Both slots were busy and the number of activity pollers dropped to zero. The SDK does not fetch a task it would have nowhere to run, because it would hold it without progress.</li>
<li><strong>The cause is visible only in the worker.</strong> The server shows the queue but not why it grows. Zero free slots with low CPU means too few slots; zero free slots with CPU at its limit means too few workers.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>The same question as with job workers</b></div><p>In Camunda 8 a job worker has <code>maxJobsActive</code>; in Camunda 7 and Flowable the async job executor has a thread pool and a fetch batch size. The terms differ, but the principle is the same: a worker fetches as much as it can execute and the rest waits in the engine. Temporal splits this into pollers and slots, separately for workflow tasks, activities, local activities and Nexus operations.</p></aside>
"""),
("Poller autoscaling", r"""
<p>A fixed number of pollers is a compromise. Too few means that in a burst the worker cannot fetch fast enough even though it has free slots. Too many means hundreds of open long polls that mostly come back empty and load the server. Poller autoscaling, generally available in all SDKs since 30 October 2026, changes the count based on the server's responses: when the queue has a backlog the server suggests scaling up, and when polls come back empty the worker winds them down.</p>
""" + code('java', C['AUTO']) + r"""
<p>The defaults are the same in all SDKs: minimum 1, initial 5, maximum 100. In the experiment we set the start to 2 and the ceiling to 20 so the changes are easy to see, and dropped 400 activities at once. We read the poller count from the <code>num_pollers</code> metric every few seconds:</p>
""" + code('text', C['AUTO_OUT']) + r"""
<table>
<thead><tr><th>Moment</th><th>What happened</th></tr></thead>
<tbody>
<tr><td>Idle</td><td>Two pollers of each kind, the initial value</td></tr>
<tr><td>A few seconds into the burst</td><td>Activity pollers rose from 2 to 17, and a moment later to the ceiling of 20</td></tr>
<tr><td>After completion</td><td>The count held for about half a minute</td></tr>
<tr><td>After a minute without traffic</td><td>Down to the minimum of 1, because the long polls came back empty</td></tr>
</tbody>
</table>
<p>Workflow pollers barely changed, because all the traffic was on the activity side: one workflow and its few tasks. Autoscaling works separately for each kind of poller, so you do not have to guess which kind of traffic will dominate.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Pollers automatically, slots deliberately</b></div><p>The documentation recommends poller autoscaling as the default choice, and on Temporal Cloud supported SDK versions use it on their own for every poller kind you leave unconfigured. Autoscaling does not replace the decision about slots, though: pollers decide how fast the worker fetches tasks, slots decide how many it runs at once.</p></aside>
"""),
("The resource-based tuner", r"""
<p>A fixed slot count assumes you know how many tasks the machine can carry. When activities vary a lot in memory or CPU use, it is easy to overshoot in either direction. The resource-based tuner replaces fixed numbers with a controller that hands out more slots while the process's memory and CPU use stay below the target:</p>
""" + code('java', C['RESOURCE']) + code('text', C['RESOURCE_DEFAULTS']) + r"""
<p>A tuner and fixed sizes exclude each other: the SDK rejects options that set both. When you want fixed slots for workflow tasks and a controller for activities, <code>CompositeTuner</code> takes a separate slot supplier for each kind of task. We ran the same test as in the previous lesson, with 400 activities, using the tuner:</p>
""" + code('text', C['RESOURCE_OUT']) + r"""
<p>The result is six times worse than with a fixed 200 slots, although CPU and memory were far from the target. The cause is <code>rampThrottle</code>: for activities the tuner starts with one slot and hands out the next one at most every 50 milliseconds, so it can see the effect of the previous one. That allows at most 20 new activities per second, which is exactly how long 400 activities took: about 20 seconds.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>The resource tuner is not for activities that wait</b></div><p>Our activities only slept, like an activity waiting for an external API to respond. Such tasks use almost no resources, so the tuner has nothing to measure, and careful slot allocation only slows things down. The resource tuner pays off for activities that really compute or process large data in memory. The <code>resource_slots_*</code> metrics show what the controller sees and what it decides.</p></aside>
"""),
("Worker metrics", r"""
<p>The SDK measures everything that happens in the worker but exposes nothing until you plug in a metrics registry. In the Java SDK the bridge is <code>MicrometerClientStatsReporter</code>, passed through the metrics scope in the connection options. In the Spring Boot application from module 13 the starter does this once Actuator is added; in a plain application a dozen lines are enough:</p>
""" + code('java', C['METRICS']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>The old micrometer-core from the SDK</b></div><p>The first run ended with a class error, because <code>temporal-sdk</code> 1.42.0 pulls in <code>micrometer-core</code> 1.9.9, while the Prometheus registry 1.16.9 needs a newer core:</p>""" + code('text', C['METRICS_TRAP']) + r"""<p>Adding <code>micrometer-core</code> explicitly, in the same version as the registry, fixed it. In Spring Boot the problem does not occur, because Boot's dependency management aligns the versions.</p></aside>
""" + code('text', C['METRICS_LIST']) + r"""
<p>One worker exposed 1180 time series after a few tests. Day to day, a handful is enough, grouped by the question each answers:</p>
<table>
<thead><tr><th>Question</th><th>Metric</th><th>What a bad value means</th></tr></thead>
<tbody>
<tr><td>Are tasks waiting for a worker?</td><td><code>activity_schedule_to_start_latency</code>, <code>workflow_task_schedule_to_start_latency</code></td><td>A growing time means too few slots, pollers or workers</td></tr>
<tr><td>Does the worker have room?</td><td><code>worker_task_slots_available</code>, <code>worker_task_slots_used</code></td><td>Zero free for a long time is saturation; check CPU before adding slots</td></tr>
<tr><td>Is the worker fetching tasks?</td><td><code>num_pollers</code>, <code>long_request_latency</code></td><td>Zero pollers with free slots points to a connection problem</td></tr>
<tr><td>Is the workflow code fast?</td><td><code>workflow_task_execution_latency</code></td><td>Long workflow tasks mean heavy logic in the workflow or large histories on replay</td></tr>
<tr><td>Is the cache working?</td><td><code>sticky_cache_hit</code>, <code>sticky_cache_miss</code>, <code>sticky_cache_size</code></td><td>Many misses mean frequent full history replays; consider a bigger cache</td></tr>
<tr><td>How long does a whole activity take?</td><td><code>activity_succeed_endtoend_latency</code></td><td>From scheduling to success, including waiting and retries</td></tr>
</tbody>
</table>
<p>Temporal's documentation gives no alert thresholds, because they depend on the kind of work. A sensible starting point is an alert on schedule-to-start time above what your processes can still tolerate, and on a long-lasting lack of free slots. On the server side, watch the queue backlogs that <code>task-queue describe</code> shows, and <code>RESOURCE_EXHAUSTED</code> errors, which mean a namespace limit was exceeded.</p>
"""),
("Stopping and deploying", r"""
<p>Every deployment of a new application version stops the old workers. How they stop decides whether activities in progress finish or are interrupted and retried. The worker factory has two methods, which we tried on three activities of 8 seconds each, stopping the worker in the middle of them:</p>
""" + code('java', C['SHUTDOWN']) + code('text', C['SHUTDOWN_OUT']) + r"""
<table>
<thead><tr><th></th><th><code>shutdown()</code></th><th><code>shutdownNow()</code></th></tr></thead>
<tbody>
<tr><td>New tasks</td><td>Stops fetching</td><td>Stops fetching</td></tr>
<tr><td>Activities in progress</td><td>Finished, the stop took 7.5 s</td><td>Threads interrupted, the stop took 0.3 s</td></tr>
<tr><td>History</td><td>Three activities completed successfully</td><td>Attempt 1 failed with <code>InterruptedException</code>, activities wait for attempt 2</td></tr>
<tr><td>Effect on the workflow</td><td>None; the next worker just completes the workflow</td><td>No data lost, but the activities run again from the start</td></tr>
</tbody>
</table>
<p>After a new worker started, both workflows completed correctly. The interrupted activities were retried under the retry policy from module 6, so even a hard stop loses nothing. The cost is repeated work and, for non-idempotent activities, the risk of a double effect.</p>
<ol>
<li><strong>Allow time for a graceful stop.</strong> In Kubernetes, <code>terminationGracePeriodSeconds</code> must be longer than a typical activity, and on the stop signal the application should call <code>shutdown()</code> and wait in <code>awaitTermination</code>.</li>
<li><strong>Long activities heartbeat.</strong> An hour-long activity fits in no grace period. With heartbeats and saved progress, the new worker picks it up where it stopped, as in module 6.</li>
<li><strong>At least two workers per queue.</strong> Then a rolling deployment never leaves the queue unserved. When a worker disappears, tasks on its sticky queue return to the normal queue after 5 seconds, as we saw in module 5.</li>
<li><strong>Workflow code changes need versioning.</strong> The new worker replays histories started by the old one, so the rules from module 11 apply: <code>getVersion</code> or Worker Versioning.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Tune one change at a time</b></div><p>The documentation recommends load tests under production-like conditions and changing one parameter at a time, watching the metrics after each change. Start with the default slots and poller autoscaling, find the bottleneck in the metrics, and only then change slots, the number of workers or the tuner.</p></aside>
"""),
],
quiz=[
("What happens when all of a worker's activity slots are busy?", ["The worker fetches tasks in advance", "The worker stops fetching tasks and they wait on the server", "The server rejects new activities", "The workflow fails"], 1, "In the experiment the activity poller count dropped to zero and the queue backlog grew to 24."),
("Which metric shows how long an activity waited to be picked up by a worker?", ["activity_execution_latency", "activity_schedule_to_start_latency", "sticky_cache_size", "num_pollers"], 1, "With two slots the maximum was 9.3 s, with twenty 84 ms."),
("What are the poller autoscaling defaults?", ["min 5, initial 5, max 5", "min 1, initial 5, max 100", "min 0, initial 10, max 200", "min 2, initial 2, max 20"], 1, "They are the same in all SDKs."),
("When did autoscaling reduce the poller count in the experiment?", ["Immediately after the work finished", "After about a minute without traffic, when polls came back empty", "Never", "After a worker restart"], 1, "About half a minute after completion there were still 20 pollers, then down to 1."),
("Why did the resource-based tuner run 400 sleeping activities in 19.5 s instead of 3 s?", ["It ran out of memory", "It handed out a new slot at most every 50 ms", "The server throttled it", "Pollers were disabled"], 1, "rampThrottle of 50 ms allows at most 20 new activities per second."),
("What caused the NoClassDefFoundError when connecting Prometheus?", ["Missing Actuator", "The old micrometer-core 1.9.9 pulled in by temporal-sdk", "A wrong server version", "Port 9464 missing"], 1, "An explicit micrometer-core 1.16.9 dependency fixed it."),
("How does shutdownNow() differ from shutdown()?", ["It does not", "It interrupts activities in progress, which are then retried; shutdown() lets them finish", "It deletes workflows", "It fails workflows"], 1, "After shutdownNow the activities were on attempt 2 with InterruptedException as the last failure."),
],
)
