M = dict(
n=22, t="Lessons from practice", short="Lessons from practice", track="Wrapping up",
intro="A summary of the course from a project's point of view: mistakes whose effects we saw in the experiments, patterns that kept making work simpler, a checklist before the first production deployment, and self-check questions covering the whole course with pointers to the modules. Every item rests on something we verified on server 1.32.3 and Java SDK 1.42.0, not on general advice.",
lessons=[
("Common mistakes", r"""
<p>Most problems with Temporal do not come from server bugs but from workflow code written as if it were ordinary code. The table collects the mistakes we reproduced on a running system in this course, together with the exact symptom by which you can recognise them.</p>
<table>
<thead><tr><th>Mistake</th><th>What happens</th><th>How to avoid it</th></tr></thead>
<tbody>
<tr><td>Randomness or the system clock in a workflow</td><td><code>UUID.randomUUID()</code> returned a different value on replay, with no error at all; the workflow carried on with different data</td><td><code>Workflow.randomUUID()</code>, <code>Workflow.currentTimeMillis()</code>, everything else in an activity (module 5)</td></tr>
<tr><td>Reordering steps without versioning</td><td>An inserted activity caused <code>NonDeterministicException</code> [TMPRL1100] in running executions</td><td><code>Workflow.getVersion</code> or Worker Versioning (modules 5 and 11)</td></tr>
<tr><td><code>Thread.sleep</code> in a workflow</td><td><code>PotentialDeadlockException</code> [TMPRL1101] and a retried workflow task</td><td><code>Workflow.sleep</code> (module 5)</td></tr>
<tr><td>An activity stub without a timeout</td><td><code>IllegalArgumentException</code> in the workflow task; the workflow hangs in Running and is retried</td><td>Always <code>startToCloseTimeout</code> or <code>scheduleToCloseTimeout</code> (module 4)</td></tr>
<tr><td>No retry limit where the error is permanent</td><td>The default policy retries forever every 100 seconds</td><td><code>setDoNotRetry</code>, non-retryable <code>ApplicationFailure</code> or an attempt limit (module 6)</td></tr>
<tr><td>An endless workflow without Continue-As-New</td><td>From 4096 events the server suggests a new run; at 51,200 it terminates the execution</td><td><code>Workflow.continueAsNew</code>, checking <code>isContinueAsNewSuggested</code> (module 9)</td></tr>
<tr><td>Large data in arguments and results</td><td>The SDK rejects payloads over 2 MB [TMPRL1103], and the history grows with every step</td><td>IDs in the history, documents in the application's store (module 9)</td></tr>
<tr><td>A codec on only some workers</td><td>A worker without the codec could not read the data and retried the workflow task forever</td><td>The same data converter in every client and worker (module 16)</td></tr>
<tr><td>A primitive <code>int</code> in an activity interface</td><td>"Method probe produced no result" at registration</td><td>Object types such as <code>Integer</code> (module 15)</td></tr>
<tr><td>Spring Boot auto-discovery without <code>register-activity-beans</code></td><td>Activities not registered; tasks waited in Scheduled with no error</td><td>Explicit registration of activity beans (module 13)</td></tr>
<tr><td>Too few shards</td><td>The number cannot be changed after the cluster is initialised</td><td>A value with headroom before the first start (module 18)</td></tr>
<tr><td>Non-idempotent activities</td><td><code>shutdownNow()</code> and any failure mid-way end in another attempt from the start</td><td>An idempotency key in the service call (modules 6 and 19)</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>The most dangerous mistakes throw no exceptions</b></div><p>Non-determinism from <code>UUID.randomUUID()</code>, unregistered activities in Spring Boot and a workflow waiting for a signal that never comes produce no error at all. They show only in the history, in schedule-to-start metrics and in the number of workflows in Running, which is why these three are worth watching from day one.</p></aside>
"""),
("Patterns that work", r"""
<p>On the other side are decisions that kept making work simpler throughout the course. Most follow from one principle: the workflow coordinates, activities act.</p>
<ol>
<li><strong>Thin workflow, thick activities.</strong> The workflow holds only decisions, waiting and order. Everything that touches the network, files, the clock or randomness lives in activities, which can be retried and tested on their own.</li>
<li><strong>Idempotency in every activity.</strong> An activity may run more than once: after a timeout, after a worker crash, after a hard stop. The workflow and activity IDs make a ready-made idempotency key for the called service.</li>
<li><strong>A workflow ID from the domain.</strong> An order number or a process instance ID as the workflow ID gives deduplication of starts for free, which the Flowable bridge in module 21 relied on.</li>
<li><strong>Signals and updates instead of polling.</strong> The workflow waits for an external event instead of waking up on a timer to check. It is cheaper on Temporal Cloud and simpler in code.</li>
<li><strong>A replay test in the pipeline.</strong> Production histories saved as JSON files and <code>WorkflowReplayer</code> in tests catch non-deterministic changes before deployment, as in module 12.</li>
<li><strong>Search attributes as the business view.</strong> Status, customer and amount in attributes let you answer business questions with a visibility query, without building a separate reporting database.</li>
<li><strong>One namespace per application and environment.</strong> Limits, retention, permissions and costs then separate naturally.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>Shared with other engines</b></div><p>Idempotent steps, a business identifier and tests for every path are the same patterns that closed the Camunda and Flowable courses. Specific to Temporal are only the determinism of workflow code and the replay test, because in a BPMN engine the counterpart of workflow code is the diagram, which never needs replaying.</p></aside>
"""),
("Production checklist", r"""
<p>The list collects the settings and decisions from modules 11 to 20. Go through it before the first deployment and after every larger change. Each item is a question that should have a concrete answer, not "default".</p>
<table>
<thead><tr><th>Area</th><th>What to check</th><th>Module</th></tr></thead>
<tbody>
<tr><td>Versioning</td><td>A chosen strategy: <code>getVersion</code> or Worker Versioning; the team knows when to remove old branches</td><td>11</td></tr>
<tr><td>Tests</td><td>Time-skipping tests for every path, a replay test of production histories in the pipeline</td><td>12</td></tr>
<tr><td>Timeouts and retries</td><td>Every activity has a deliberately chosen timeout, retry policy and list of non-retryable errors</td><td>6, 10</td></tr>
<tr><td>History size</td><td>Long-lived workflows use Continue-As-New, payloads are small</td><td>9</td></tr>
<tr><td>Sensitive data</td><td>An encrypting codec in all clients and workers, a codec server for the Web UI and CLI, search attributes without personal data</td><td>16</td></tr>
<tr><td>Server</td><td>Shard count, database and visibility, at least two copies of each service, a rehearsed upgrade including rollback</td><td>18</td></tr>
<tr><td>Workers</td><td>At least two per queue, poller autoscaling, a graceful stop longer than a typical activity</td><td>19</td></tr>
<tr><td>Metrics and alerts</td><td>Schedule-to-start, free slots, <code>RESOURCE_EXHAUSTED</code>, the number of workflows in Running and with failing tasks</td><td>19, 20</td></tr>
<tr><td>Namespaces</td><td>Retention agreed with the team and the legal department, rate limits matched to traffic</td><td>20</td></tr>
<tr><td>Security</td><td>mTLS on the frontend and between services, authorization instead of <code>noopAuthorizer</code>, or Temporal Cloud with API keys</td><td>20</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>A checklist does not replace a rehearsal</b></div><p>The most valuable test before production is a rehearsal on a copy of the environment: killing a worker mid-activity, restarting the history service, deploying new code while executions are running, and upgrading the server by one version. We did each of these in the course, and each showed something the documentation did not: a race at service start, the sticky queue delay, retries after a hard stop.</p></aside>
"""),
("Self-check questions", r"""
<p>The questions cover the whole course. Try to answer in your own words before looking at the short answer. If the answer is not obvious, go back to the module shown.</p>
<table>
<thead><tr><th>Question</th><th>Short answer</th><th>Module</th></tr></thead>
<tbody>
<tr><td>Who runs workflow and activity code?</td><td>Your workers; the server stores histories and queues</td><td>2</td></tr>
<tr><td>How does a workflow recover its state after a worker restart?</td><td>It replays the code from the start using the event history</td><td>5</td></tr>
<tr><td>Are failed activity attempts in the history?</td><td>No; there is one <code>ActivityTaskStarted</code> with the attempt number and the last failure</td><td>6</td></tr>
<tr><td>How does a signal differ from an update?</td><td>An update returns a result and can be rejected by a validator without a trace in the history</td><td>7</td></tr>
<tr><td>What happens to a child when its parent closes?</td><td><code>TERMINATE</code> by default; with <code>ABANDON</code> it lives on</td><td>9</td></tr>
<tr><td>How do you undo the effects of steps after a failure?</td><td><code>Saga</code> with compensations in reverse order</td><td>10</td></tr>
<tr><td>What does <code>getVersion</code> return for an old execution?</td><td><code>DEFAULT_VERSION</code>, i.e. -1</td><td>11</td></tr>
<tr><td>How do you test three days of waiting?</td><td>A test environment with time skipping; in the course it took 703 ms</td><td>12</td></tr>
<tr><td>When do you use Nexus instead of a child workflow?</td><td>When the call crosses a namespace or team boundary</td><td>14</td></tr>
<tr><td>Why did priorities look random on the default server?</td><td>The queue has four partitions and each orders tasks separately</td><td>15</td></tr>
<tr><td>What does the codec not encrypt?</td><td>Search attributes</td><td>16</td></tr>
<tr><td>Why does an AI agent on Temporal not repeat model calls after a crash?</td><td>Model and tool calls are activities, and their results are in the history</td><td>17</td></tr>
<tr><td>What caps the number of history hosts?</td><td>The number of shards</td><td>18</td></tr>
<tr><td>What do zero free slots and zero pollers mean?</td><td>The worker is saturated and has stopped fetching tasks</td><td>19</td></tr>
<tr><td>What counts as an Action in Temporal Cloud?</td><td>A start, every activity attempt, a timer, signal, query, update</td><td>20</td></tr>
<tr><td>How do you build a user task in Temporal?</td><td>Waiting for an update with a validator, and a search attribute as the task list</td><td>21</td></tr>
</tbody>
</table>
<p>This is the end of the course. The best next step is a small but real process from your own work, written as a workflow from the first test to a deployment on a copy of production, with the checklist from the previous lesson. Temporal's documentation, the community forum and the server and SDK source code on GitHub will answer the remaining questions, and the comparison with BPMN engines is in the Camunda 7, Camunda 8 and Flowable courses on this site.</p>
"""),
],
quiz=[
("What happened when a workflow used UUID.randomUUID()?", ["NonDeterministicException", "A different value on replay, with no error at all", "The workflow did not start", "The server rejected the task"], 1, "That is what makes this mistake dangerous: nothing reports it."),
("How is an activity retried by default?", ["3 times", "Without an attempt limit, with the interval growing to 100 s", "Not at all", "Once after a minute"], 1, "Permanent errors must be marked as non-retryable."),
("From how many events does the server suggest Continue-As-New?", ["1000", "4096", "51,200", "10,000"], 1, "At 51,200 events the server terminates the execution."),
("What is a ready-made idempotency key for an activity?", ["The start time", "The workflow and activity IDs", "The queue name", "The attempt number"], 1, "It lets the service recognise a repeated call."),
("What does the codec from module 16 not encrypt?", ["Arguments", "Search attributes", "Results", "Memo"], 1, "That is why attributes should not hold personal data."),
("What is the most valuable test before production according to this lesson?", ["The number of unit tests", "A failure and deployment rehearsal on a copy of the environment", "A code review", "Going through the checklist"], 1, "Each such rehearsal in the course showed something new."),
],
)
