M = dict(
n=20, t="Testing with Camunda Process Test", short="Testing with CPT", track="Operations and quality",
intro="How to test processes: what to test at which level, Camunda Process Test with Spring Boot, mocking workers, the test clock, waiting assertions, model coverage, test cases from the modeler, and testing AI agents.",
lessons=[
("What to test at which level", r"""
<p>A process is a model plus code plus configuration, so tests have several levels too.</p>
<table>
<thead><tr><th>Level</th><th>What it checks</th><th>Tool</th></tr></thead>
<tbody>
<tr><td>Worker unit test</td><td>the worker's logic without the engine</td><td>JUnit, service mocks</td></tr>
<tr><td>Process test</td><td>model paths, conditions, events, mappings, error codes</td><td>Camunda Process Test</td></tr>
<tr><td>Integration test</td><td>the model with real workers and dependencies</td><td>CPT with mocks turned off, Testcontainers</td></tr>
<tr><td>End-to-end test</td><td>the whole system in a test environment</td><td>scripts, business scenarios</td></tr>
</tbody>
</table>
<p>Process tests give the most value per unit of effort: they are fast, deterministic and catch mistakes that a model review will not notice, such as a typo in a variable name, a wrong error code or a missing default flow.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>An in-memory engine</b></div><p>In C7 tests started an in-memory engine with an H2 database and <code>camunda-bpm-assert</code>. In C8 the engine is a separate system, so CPT runs it in a container or connects to a local Camunda 8 Run. Zeebe Process Test, CPT's predecessor, was removed in 8.10.</p></aside>
"""),
("The first process test", r"""
<p>With the Spring Boot starter, a process test is a Spring Boot test with one more annotation:</p>
<pre><code class="language-java">@SpringBootTest
@CamundaSpringProcessTest
class OrderProcessTest {

    @Autowired CamundaClient client;
    @Autowired CamundaProcessTestContext process;

    @Test
    void highValueOrderWaitsForApproval() {
        process.mockJobWorker("check-stock").thenComplete(Map.of("inStock", true));

        var instance = client.newCreateInstanceCommand()
            .bpmnProcessId("order")
            .latestVersion()
            .variables(Map.of("order", Map.of("id", "A-17", "total", 25_000)))
            .send().join();

        assertThat(instance).hasActiveElements("ApproveOrder");

        process.completeUserTask("ApproveOrder", Map.of("approved", true));
        assertThat(instance).isCompleted().hasVariable("approved", true);
    }
}
</code></pre>
<ol>
<li>The environment starts once per test class: Camunda in a container, or a remote Camunda 8 Run.</li>
<li>The test replaces workers with mocks by job type; you can also mock child processes and decisions, and connectors are disabled unless the test enables them.</li>
<li>The test drives the instance: it completes tasks, publishes messages and moves the clock.</li>
<li>Assertions wait until the engine reaches the expected state, up to ten seconds by default.</li>
<li>After each test the data and the clock are reset.</li>
</ol>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>No sleeps</b></div><p>The engine works asynchronously, so a naive test that checks the state right after starting an instance fails at random. CPT assertions wait by themselves; a <code>Thread.sleep</code> in a process test is a sign that something is wrong.</p></aside>
"""),
("Time, errors and rare paths", r"""
<p>The most valuable tests are those that force paths that are rare in production, because those break unnoticed.</p>
<table>
<thead><tr><th>What to force</th><th>How in CPT</th></tr></thead>
<tbody>
<tr><td>A timer: a reminder after 2 days</td><td><code>process.increaseTime(Duration.ofDays(2))</code></td></tr>
<tr><td>A BPMN error from a worker</td><td>a worker mock that throws an error with a code</td></tr>
<tr><td>A message arriving too early</td><td>publish the message before the token reaches the event</td></tr>
<tr><td>A missing variable in a condition</td><td>start without the variable and check that the default flow is taken</td></tr>
<tr><td>Compensation</td><td>an error at a late step, then check that the compensating activities ran</td></tr>
</tbody>
</table>
<p>A good rule: <strong>every gateway exit, every boundary event and every message has at least one test that forces it</strong>. CPT's coverage report shows which elements no test reached, so the gaps are visible immediately.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>The path nobody took</b></div><p>A boundary timer "Close after 30 days" had a typo in its output mapping. For two months nothing happened, because no case waited that long. Then, in one night, 400 incidents. A test that moved the clock by 30 days would have caught it in a minute.</p></aside>
"""),
("Test cases from the modeler and coverage", r"""
<p>Camunda Process Test understands <strong>JSON test cases</strong>, which can be created in the modeler's test mode, in Hub or in Desktop Modeler. The person modelling walks through the process, providing data and decisions, and the scenario is saved as a file that later runs in CI together with the Java tests.</p>
<p>This changes the division of work: an analyst can prepare business scenarios ("a premium customer with a large order"), and a developer makes sure they run in the pipeline. A shared format means the scenario from the modeler and the test in code check the same model.</p>
<p>The coverage report shows on the diagram the elements and flows that at least one test went through. 100% coverage is not a goal in itself, but an untouched boundary event or gateway exit is usually a missing test of an important path.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Tests in the pipeline on every model change</b></div><p>The model changes more often than the worker code, and often different people change it. Run the process tests on every change to a BPMN file, not only on changes in Java.</p></aside>
"""),
("Testing AI agents", r"""
<p>An AI agent is non-deterministic, so the classic assertion "the result equals X" does not work. Camunda Process Test in 8.10 has two tools for agents:</p>
<ul>
<li><strong>stubbing the model's answers</strong>: the test defines which tool calls or answer the model returns, so you can check deterministically whether the process runs the tools, retries and escalates correctly,</li>
<li><strong>assessing the result</strong>: assertions based on semantic similarity, or with a model acting as a judge that rates whether the agent's answer meets the described criteria.</li>
</ul>
<p>A sensible split: most tests with stubbed answers, because they are fast and repeatable, and a smaller set of tests with a real model and a judge, run less often, for example at night, to catch regressions after a prompt or model change.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A test with a real model costs money</b></div><p>Each run of a test with a real model uses tokens, and the result can vary between runs. Do not wire such tests into every build; give them a separate stage with a budget.</p></aside>
"""),
],
quiz=[
("What replaced Zeebe Process Test, which was removed in 8.10?", ["camunda-bpm-assert", "Camunda Process Test", "Testcontainers", "Optimize"], 1, "CPT is the successor of ZPT."),
("Why is Thread.sleep not used in CPT tests?", ["Because it is forbidden in Java", "Because the assertions wait for the expected state by themselves", "Because the engine is synchronous", "Because tests have no time limit"], 1, "Waiting assertions hide the engine's asynchrony."),
("How do you test a reminder after two days in CPT?", ["Wait two days", "process.increaseTime(Duration.ofDays(2))", "Change the system clock", "You cannot"], 1, "The test clock moves the engine's time."),
("What does the coverage report show?", ["Code coverage of the workers", "The model elements and flows that a test went through", "The number of incidents", "Memory usage"], 1, "Untouched elements point to missing tests."),
("How do you test AI agents deterministically?", ["You cannot", "By stubbing the model's answers", "By raising the temperature", "By turning off the tools"], 1, "Stubbed answers check the behaviour of the process around the agent."),
("Where is the best place to run tests with a real model and an AI judge?", ["In every build", "In a separate, less frequent stage with a budget", "Only in production", "Nowhere"], 1, "They are costly and non-deterministic."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm20_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
