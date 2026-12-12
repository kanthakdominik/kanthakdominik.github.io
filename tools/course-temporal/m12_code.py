import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


POM = """
<dependency>
  <groupId>io.temporal</groupId><artifactId>temporal-testing</artifactId>
  <version>1.42.0</version><scope>test</scope>
</dependency>
<dependency>
  <groupId>org.junit.jupiter</groupId><artifactId>junit-jupiter</artifactId>
  <version>5.13.4</version><scope>test</scope>
</dependency>
<dependency>
  <groupId>org.mockito</groupId><artifactId>mockito-core</artifactId>
  <version>5.25.0</version><scope>test</scope>
</dependency>
"""

WF_TEST = """
class ExpenseWorkflowTest {

    @RegisterExtension
    static final TestWorkflowExtension testWorkflow = TestWorkflowExtension.newBuilder()
            .registerWorkflowImplementationTypes(ExpenseImpl.class)
            .setDoNotStart(true)                       // activities are registered in each test
            .build();

    @Test
    void escalatesAfterSlaAndPaysAfterApproval(TestWorkflowEnvironment env, Worker worker,
                                               WorkflowClient client) {
        Notify notify = mock(Notify.class, withSettings().withoutAnnotations());
        when(notify.pay("jan", 420)).thenReturn("transfer-420");
        worker.registerActivitiesImplementations(notify);
        env.start();

        ExpenseWorkflow wf = client.newWorkflowStub(ExpenseWorkflow.class,
                WorkflowOptions.newBuilder().setTaskQueue(worker.getTaskQueue()).build());
        WorkflowClient.start(wf::process, new Expense("E-1", "jan", 420, 600));

        env.sleep(Duration.ofSeconds(601));            // 10 minutes of workflow time
        assertEquals("ESCALATED", wf.status().state());
        verify(notify).remind("manager-of-jan", "E-1");

        wf.approve("ewa");
        String result = WorkflowStub.fromTyped(wf).getResult(String.class);
        assertEquals("paid 420 (transfer-420), approved by ewa", result);
    }

    @Test
    void rejectsNegativeAmount(TestWorkflowEnvironment env, Worker worker, WorkflowClient client) {
        ...
        WorkflowUpdateException e = assertThrows(WorkflowUpdateException.class, () -> wf.changeAmount(-5));
        assertEquals(500, wf.changeAmount(500));
    }
}
"""

TIME_TEST = """
@Test
void threeDaySleepTakesMilliseconds() {
    TestWorkflowEnvironment env = TestWorkflowEnvironment.newInstance();
    Worker worker = env.newWorker("time");
    worker.registerWorkflowImplementationTypes(ReportWfImpl.class);
    env.start();
    ReportWf wf = env.getWorkflowClient().newWorkflowStub(ReportWf.class,
            WorkflowOptions.newBuilder().setTaskQueue("time").build());
    assertEquals("report done", wf.run(3 * 24 * 3600));    // Workflow.sleep of 3 days
}
"""

TIME_OUT = """
TEST 3-day sleep: wall time 703 ms
TEST escalation: wall time 154 ms, workflow time 10 min
"""

ACT_TEST = """
class PaymentsActivityTest {
    TestActivityEnvironment env;

    @BeforeEach void setUp() {
        env = TestActivityEnvironment.newInstance();
        env.registerActivitiesImplementations(new PaymentsImpl());
    }

    @Test
    void importResumesFromHeartbeatDetails() {
        List<Integer> beats = new ArrayList<>();
        env.setActivityHeartbeatListener(Integer.class, beats::add);
        env.setHeartbeatDetails(7);                    // as if attempt 1 reached row 7
        Payments p = env.newActivityStub(Payments.class);
        assertEquals(10, p.importRows(10));
        assertEquals(List.of(8, 9, 10), beats);
    }

    @Test
    void declinedCardIsNonRetryable() {
        Payments p = env.newActivityStub(Payments.class);
        ActivityFailure e = assertThrows(ActivityFailure.class, () -> p.charge("A1"));
        ApplicationFailure cause = (ApplicationFailure) e.getCause();
        assertEquals("CardDeclined", cause.getType());
        assertTrue(cause.isNonRetryable());
    }
}
"""

ACT_OUT = """
TEST heartbeats [8, 9, 10]
TEST charge failed: CardDeclined nonRetryable=true
"""

EXPORT = """
# histories of real executions from module 11, saved as test resources
$ temporal workflow show -w o-old -o json > src/test/resources/o-old.json     # V1 path, no marker
$ temporal workflow show -w o-new -o json > src/test/resources/o-new.json     # with the version marker
"""

REPLAY_TEST = """
class ReplayTest {
    @Test
    void oldHistoryReplaysOnPatchedCode() throws Exception {
        WorkflowReplayer.replayWorkflowExecutionFromResource("o-old.json", OrderV2.class);
        WorkflowReplayer.replayWorkflowExecutionFromResource("o-new.json", OrderV2.class);
    }

    @Test
    void oldHistoryBreaksUnpatchedCode() {
        Exception e = assertThrows(Exception.class, () ->
                WorkflowReplayer.replayWorkflowExecutionFromResource("o-old.json", OrderV2Plain.class));
        System.out.println("TEST replay failed: " + e.getMessage());
    }
}
"""

REPLAY_OUT = """
TEST replay failed: query failure for workflow_id: "o-old" run_id: "run_id_in_replay",
  queryType=__replay_only, ..., error=io.temporal.worker.NonDeterministicException: [TMPRL1100]
  Failure handling event 11 of type 'EVENT_TYPE_TIMER_STARTED' during replay. [TMPRL1100]
  Event 11 of type EVENT_TYPE_TIMER_STARTED does not match command type COMMAND_TYPE_SCHEDULE_ACTIVITY_TASK.
"""

MVN = """
$ mvn test -Dtest='m12.*Test'
[INFO] Tests run: 1, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 1.983 s -- in m12.TimeSkippingTest
[INFO] Tests run: 2, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 2.415 s -- in m12.ExpenseWorkflowTest
[INFO] Tests run: 2, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.348 s -- in m12.ReplayTest
[INFO] Tests run: 2, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 3.056 s -- in m12.PaymentsActivityTest
[INFO] Tests run: 7, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
"""

ENVS = """
TestWorkflowExtension.newBuilder()
        .useInternalService()                 // default: in-memory test server with time skipping
        // .useDevServer()                    // a real dev server (the temporal CLI), no time skipping
        // .useExternalService("localhost:7233")  // an existing server, e.g. in CI from docker compose
        ...
"""
