import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm12_code.py'))
code = C['code']

M = dict(
n=12, t="Testing", short="Testing", track="Change and testing",
intro="Workflow code is plain Java, so it is tested with plain JUnit, with one superpower: the test server skips time, so a workflow waiting three days finishes in a fraction of a second. We write workflow tests with mocked activities, activity tests with heartbeats, and replay tests on real histories from module 11. All seven tests passed in a single Maven run.",
lessons=[
("Kinds of tests", r"""
<p>Temporal offers four levels of tests, each with a different tool from the <code>temporal-testing</code> library:</p>
<table>
<thead><tr><th>Level</th><th>Tool</th><th>What it checks</th></tr></thead>
<tbody>
<tr><td>Activity</td><td><code>TestActivityEnvironment</code></td><td>Activity logic, heartbeats, cancellation, errors, with no server</td></tr>
<tr><td>Workflow</td><td><code>TestWorkflowEnvironment</code> or <code>TestWorkflowExtension</code></td><td>Workflow logic with mocked activities, with time skipping</td></tr>
<tr><td>Replay</td><td><code>WorkflowReplayer</code></td><td>Whether new code is compatible with histories of old executions</td></tr>
<tr><td>Integration</td><td>A dev or external server</td><td>The whole thing with real activities and dependencies</td></tr>
</tbody>
</table>
<p>Three test dependencies are enough. Mockito is not required, but it is a convenient way to replace activities in workflow tests:</p>
""" + code('xml', C['POM']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>Testing a process without a modeler</b></div><p>In Camunda a process test deploys the model to a test engine and then drives the token: complete a task, move a timer, check where the instance is. In Temporal a workflow test looks like a test of any other Java class: you call methods, mock dependencies and check the result. Time skipping replaces triggering timers by hand.</p></aside>
"""),
("A workflow test with mocked activities", r"""
<p>The JUnit 5 extension <code>TestWorkflowExtension</code> creates a fresh in-memory test server, worker and client for every test and injects them as parameters of the test method. We test <code>ExpenseWorkflow</code> from module 7, the request that escalates after its deadline:</p>
""" + code('java', C['WF_TEST']) + r"""
<ol>
<li><code>setDoNotStart(true)</code> keeps the worker from starting right away, so each test can register its own activity implementations and then call <code>env.start()</code>.</li>
<li>A Mockito mock replaces the activities. The <code>withoutAnnotations()</code> option is needed because the mock class inherits the interface's annotations in a way that confuses activity registration in the SDK.</li>
<li>The test starts the workflow with a 600 second deadline, moves time forward by 601 seconds with <code>env.sleep</code>, checks with a query that the request is escalated, and Mockito confirms the reminder was called.</li>
<li>The <code>approve</code> signal completes the request, and the test checks the result with the amount returned by the mocked payment activity.</li>
</ol>
<p>The second test checks the update validator. A rejected update reaches the client as a <code>WorkflowUpdateException</code>, with a cause carrying the validator's message:</p>
""" + code('text', 'TEST update rejected: message=\'amount must be positive\', type=\'java.lang.IllegalArgumentException\', nonRetryable=false') + r"""
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Test behaviour, not the order of calls</b></div><p>Check the workflow result, the state visible through queries, and whether key activities were called with the right arguments. Avoid asserting the exact sequence of every call, because then every small code change will require fixing the tests.</p></aside>
"""),
("Time skipping", r"""
<p>The in-memory test server has its own clock. When all executions are waiting only on timers and nothing else is happening, it moves the clock straight to the next timer. This happens automatically while the test waits for a workflow result, and <code>env.sleep</code> lets you move time by a specific amount to check the state midway.</p>
""" + code('java', C['TIME_TEST']) + code('text', C['TIME_OUT']) + r"""
<p>A workflow sleeping three days finished after 703 milliseconds, most of it the test server starting up. The escalation test moved the workflow clock by 10 minutes in 154 milliseconds. Workflow code does not know time is simulated: <code>Workflow.currentTimeMillis()</code> returns the test server's clock, and <code>env.currentTimeMillis()</code> reads it in the test.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>Time does not skip while something is running</b></div><p>The clock moves only when nothing is in progress. A real activity that sleeps 5 seconds takes 5 seconds in the test, and workflow time passes normally meanwhile. That is why activities are mocked in workflow tests and long activities are tested separately.</p></aside>
"""),
("Activity tests", r"""
<p>An activity is an ordinary class, so its logic can be tested without any Temporal tools. <code>TestActivityEnvironment</code> helps when the activity uses its execution context: heartbeats, details of the previous attempt, attempt information or cancellation. We test the activities from module 6:</p>
""" + code('java', C['ACT_TEST']) + code('text', C['ACT_OUT']) + r"""
<p>The first test simulates the second import attempt: it sets the heartbeat details to 7, as if the previous attempt had reached row seven, and checks that the activity resumed from row 8 and sent a heartbeat after each following row. The second test checks that a declined card is a non-retryable error with the right type. In both cases the activity is called through a stub, so exceptions arrive wrapped in <code>ActivityFailure</code>, just as in a workflow.</p>
<table>
<thead><tr><th><code>TestActivityEnvironment</code> method</th><th>Purpose</th></tr></thead>
<tbody>
<tr><td><code>setHeartbeatDetails(x)</code></td><td>Simulates details from a previous attempt</td></tr>
<tr><td><code>setActivityHeartbeatListener(...)</code></td><td>Collects heartbeats sent by the activity</td></tr>
<tr><td><code>requestCancelActivity()</code></td><td>Simulates cancellation; the next heartbeat throws</td></tr>
</tbody>
</table>
"""),
("Replay tests", r"""
<p>Workflow tests check that new code works correctly for new executions. They do not check whether it can cope with executions already in flight. That is what replay tests are for: you take histories of real executions recorded in production or a test environment and replay them on the new code. If the code produces different commands than the history, the test fails.</p>
""" + code('text', C['EXPORT']) + code('java', C['REPLAY_TEST']) + code('text', C['REPLAY_OUT']) + r"""
<p>History <code>o-old</code> was produced by V1 code and <code>o-new</code> by the patched code. Both replay correctly on the code with the <code>getVersion</code> patch. On V2 without the patch, history <code>o-old</code> gives a <code>NonDeterministicException</code>: event 11 is a timer, while the code wants to schedule the <code>fraudCheck</code> activity at that point. That is exactly the error that in production would have stopped every waiting order, and here it only stopped the build.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Collect histories automatically and replay them in CI</b></div><p>The most effective setup is a job that regularly downloads histories of a random sample of executions of each type from production and stores them as test resources, plus a test that replays all of them on every build. Then every incompatible change is caught before deployment, including ones the author never thought about.</p></aside>
"""),
("Test environments and running", r"""
<p>The in-memory test server is just one option. The same extension can work with a real server:</p>
""" + code('java', C['ENVS']) + r"""
<table>
<thead><tr><th>Environment</th><th>Pros</th><th>Cons</th></tr></thead>
<tbody>
<tr><td>In-memory test server</td><td>Fast, no dependencies, time skipping</td><td>A simplified implementation; not every new server feature is supported</td></tr>
<tr><td>Dev server</td><td>A real server, full compatibility</td><td>Slower start, time passes for real</td></tr>
<tr><td>External server</td><td>Tests on the same configuration as the target environment</td><td>Needs infrastructure; tests may interfere with each other</td></tr>
</tbody>
</table>
<p>We ran all the tests from this module together:</p>
""" + code('text', C['MVN']) + r"""
<p>Seven tests, including a workflow with a three-day timer and one with a ten-minute deadline, took under 8 seconds in total. Workflow tests are fast enough to run on every change, like ordinary unit tests.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>A test does not replace replay</b></div><p>Green workflow tests do not guarantee that a deployment will not break running executions. These are two different questions: is the new code correct, and is it compatible with the old. Workflow tests answer the first; only replay tests or Worker Versioning with pinning answer the second.</p></aside>
"""),
],
quiz=[
("Which tool checks that new code is compatible with old histories?", ["TestActivityEnvironment", "WorkflowReplayer", "TestWorkflowExtension", "Mockito"], 1, "It replays the history on the new code."),
("Why setDoNotStart(true) in TestWorkflowExtension?", ["To turn off time skipping", "So each test can register its own activities before env.start()", "To skip creating a client", "To use an external server"], 1, "For example mocks with different answers."),
("Why is an activity mock created with withoutAnnotations()?", ["For speed", "Because annotations inherited by the mock class confuse activity registration in the SDK", "Because Mockito always requires it", "To make the activity local"], 1, "It is the recommended way to mock activities."),
("How long did the test of a workflow sleeping three days take?", ["Three days", "About 700 ms", "A minute", "It cannot be tested"], 1, "The test server skipped time."),
("When does time not skip in the test server?", ["It never skips", "When something is in progress, such as a real activity", "In activity tests", "After midnight"], 1, "That is why activities are mocked in workflow tests."),
("What did replaying history o-old on unpatched code show?", ["It passed", "NonDeterministicException: a timer in the history, while the code wants to schedule an activity", "A network error", "No history"], 1, "The same error in production would have stopped waiting orders."),
("Where should histories for replay tests come from?", ["Written by hand", "Exported from real executions, e.g. temporal workflow show -o json", "Generated randomly", "Screenshots from the Web UI"], 1, "Ideally automatically, a regular sample from production."),
],
)
