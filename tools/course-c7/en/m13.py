M = dict(
n=13, t="Testing processes", short="Testing", track="Java Developer",
intro="Unit tests with an in-memory engine, camunda-bpm-assert, mocking, scenario tests, async and timers in tests, process coverage and tests in Spring Boot.",
lessons=[
("The engine in a test", r"""
<p>A huge advantage of C7: the engine is a library, so <strong>a whole process can be tested in JUnit in milliseconds</strong> on an in-memory H2 database.</p>
<p>JUnit 5 (<code>camunda-bpm-junit5</code>):</p>
<pre><code class="language-java">@ExtendWith(ProcessEngineExtension.class)
class OrderProcessTest {

  ProcessEngine processEngine;   // injected by the extension

  @Test
  @Deployment(resources = &quot;bpmn/order.bpmn&quot;)
  void happyPath() {
    ProcessInstance pi = processEngine.getRuntimeService()
        .startProcessInstanceByKey(&quot;order-process&quot;, Map.of(&quot;amount&quot;, 500));
    assertThat(pi).isWaitingAt(&quot;Approve&quot;);
  }
}
</code></pre>
<p>JUnit 4: <code>@Rule public ProcessEngineRule rule = new ProcessEngineRule();</code> (common in older projects). The test engine configuration: <code>camunda.cfg.xml</code> on the test classpath (H2, <code>jobExecutorActivate=false</code>, <code>historyLevel=full</code>, plugin registration, e.g. Spin).</p>
<p><code>@Deployment</code> deploys the given resources before the test and removes them afterwards.</p>
"""),
("camunda-bpm-assert", r"""
<p>An AssertJ-style assertion library (<code>camunda-bpm-assert</code>, formerly a community extension, later taken into Camunda's main repository):</p>
<pre><code class="language-java">import static org.camunda.bpm.engine.test.assertions.bpmn.BpmnAwareTests.*;

ProcessInstance pi = runtimeService().startProcessInstanceByKey(&quot;order-process&quot;,
    withVariables(&quot;amount&quot;, 15000, &quot;customerType&quot;, &quot;VIP&quot;));

assertThat(pi).isStarted().isWaitingAt(&quot;Approve&quot;);
assertThat(task()).hasCandidateGroup(&quot;managers&quot;).isNotAssigned();

complete(task(), withVariables(&quot;approved&quot;, true));

assertThat(pi).isWaitingAt(&quot;ReserveStock&quot;);      // asyncBefore → a job is waiting
execute(job());                                   // we execute the job by hand

assertThat(pi)
    .hasPassed(&quot;Approve&quot;, &quot;ReserveStock&quot;)
    .hasNotPassed(&quot;Reject&quot;)
    .isEnded()
    .variables().containsEntry(&quot;approved&quot;, true);
</code></pre>
<p>Helpers: <code>task("Approve")</code>, <code>job()</code>, <code>processInstanceQuery()</code>, <code>externalTask()</code>, <code>complete(externalTask())</code>, <code>fetchAndLock(...)</code>, <code>decisionDefinition()</code>, <code>calledProcessInstance()</code>.</p>
"""),
("Mocking delegates and subprocesses", r"""
<p><strong>Beans in expressions</strong> (<code>delegateExpression="${reserveStock}"</code>) have to be registered in a test without Spring:</p>
<pre><code class="language-java">@BeforeEach
void setup() {
  Mocks.register(&quot;reserveStock&quot;, (JavaDelegate) ex -&gt; ex.setVariable(&quot;reservationId&quot;, &quot;R-1&quot;));
}
</code></pre>
<p><code>Mocks</code> works with the <code>MockExpressionManager</code> (in <code>camunda.cfg.xml</code>).</p>
<p><strong>camunda-bpm-mockito</strong> (community) gives more convenient mocks:</p>
<pre><code class="language-java">DelegateExpressions.registerJavaDelegateMock(&quot;reserveStock&quot;)
    .onExecutionThrowBpmnError(&quot;OUT_OF_STOCK&quot;);

ProcessExpressions.registerCallActivityMock(&quot;payment-process&quot;)
    .onExecutionSetVariables(Variables.putValue(&quot;paymentStatus&quot;, &quot;PAID&quot;))
    .deploy(rule);
</code></pre>
<p>A call activity mock replaces the called process with a dummy, so the parent process test does not depend on the subprocess.</p>
"""),
("Async, timers and external tasks in tests", r"""
<p>In tests the Job Executor is <strong>off</strong>, so you control jobs deterministically:</p>
<pre><code class="language-java">assertThat(pi).isWaitingAt(&quot;ReserveStock&quot;);
execute(job());                                     // async continuation

// timer: find it and execute it (without waiting)
Job timer = managementService.createJobQuery().timers().singleResult();
managementService.executeJob(timer.getId());

// or move the engine clock
ClockUtil.setCurrentTime(Date.from(Instant.now().plus(Duration.ofDays(3))));
ClockUtil.reset();

// external task
complete(externalTask(), withVariables(&quot;paymentTxId&quot;, &quot;TX-1&quot;));
</code></pre>
<p>Testing the <strong>error path</strong>: a mock delegate throws a <code>BpmnError</code> → <code>assertThat(pi).isWaitingAt("ManualHandling")</code>. Testing an <strong>incident</strong>: the mock throws a <code>RuntimeException</code>, you execute the job until 0 retries and check <code>runtimeService.createIncidentQuery().count()</code>.</p>
"""),
("Scenario tests and coverage", r"""
<p><strong>camunda-platform-scenario</strong> (community) gives "actor" tests: you define what happens at each wait state, and the library drives the process to the end, including the passage of time:</p>
<pre><code class="language-java">when(scenario.waitsAtUserTask(&quot;Approve&quot;)).thenReturn(task -&gt; task.complete(withVariables(&quot;approved&quot;, false)));
when(scenario.waitsAtReceiveTask(&quot;WaitPayment&quot;)).thenReturn(msg -&gt; msg.defer(&quot;P3D&quot;, msg::receive));
Scenario.run(scenario).startByKey(&quot;order-process&quot;).execute();
verify(scenario).hasFinished(&quot;Rejected&quot;);
</code></pre>
<p><strong>camunda-process-test-coverage</strong> produces a coverage report: which elements and flows have been tested, with the diagram coloured in. Many teams had a coverage threshold in CI.</p>
"""),
("Tests in Spring Boot", r"""
<pre><code class="language-java">@SpringBootTest
@ActiveProfiles(&quot;test&quot;)
class OrderProcessIT {
  @Autowired RuntimeService runtimeService;
  @MockBean PaymentClient paymentClient;          // mock of the delegate's dependency

  @Test
  void paysAndShips() {
    when(paymentClient.charge(any())).thenReturn(&quot;TX-1&quot;);
    ProcessInstance pi = runtimeService.startProcessInstanceByKey(&quot;order-process&quot;, Map.of(&quot;amount&quot;, 100));
    assertThat(pi).isWaitingAt(&quot;ReserveStock&quot;);
    execute(job());
    assertThat(pi).isEnded();
  }
}
</code></pre>
<p><code>application-test.yaml</code>: H2, <code>camunda.bpm.job-execution.enabled: false</code>, <code>generate-unique-process-engine-name: true</code> (when there are several contexts in the JVM), and for the assertions <code>BpmnAwareTests.init(processEngine)</code> (in newer versions <code>camunda-bpm-spring-boot-starter-test</code> makes this more convenient).</p>
<p>The process test pyramid in a typical project: many unit tests of delegates (plain JUnit), model tests with mocked delegates (in-memory engine), and a few Spring Boot integration tests with real beans and Testcontainers for the database.</p>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>The engine is not a library, so a test has to start an engine: <strong>Camunda Process Test</strong> (CPT, recommended since 8.8; Testcontainers or a lightweight runtime in the JVM) or the older <code>zeebe-process-test</code> (an in-memory engine). The assertions look similar (<code>assertThat(processInstance).isActive().hasCompletedElements(...)</code>), and workers are either mocked or run for real. C8 tests are slower and more "integration-like" than in C7.</p></aside>
"""),
],
quiz=[
("A process has asyncBefore on a service task. After the start, a test checks isEnded() and fails. Why?", ["Because asyncBefore does not work with H2", "Because the Job Executor is off in tests, so you have to execute the job by hand (execute(job()))", "Because history has to be enabled", "Because the test has to wait with Thread.sleep"], 1, "In tests, jobs are executed explicitly. That keeps the test deterministic."),
("How do you test a timer boundary event with P3D without waiting 3 days?", ["Execute the timer job with managementService.executeJob, or move the clock with ClockUtil", "Set a shorter timer in the production model", "You cannot", "Turn the Job Executor on in the test"], 0, "A timer is a job: you can execute it by hand or move the engine's time."),
("What is registerCallActivityMock from camunda-bpm-mockito for?", ["Mocking a user task", "Replacing the called process with a dummy, so the parent process test does not depend on the subprocess", "Performance tests", "Mocking the REST API"], 1, "A call activity mock deploys an artificial process with the given key which, for example, sets output variables."),
("How does testing in C8 differ from C7?", ["C8 needs no tests", "C8 requires starting an engine (CPT / zeebe-process-test), whereas C7 is an in-memory library in JUnit", "C8 has camunda-bpm-assert", "There is no difference"], 1, "C7's architecture allowed very fast unit tests of processes. In C8 tests are closer to integration tests."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm13_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
