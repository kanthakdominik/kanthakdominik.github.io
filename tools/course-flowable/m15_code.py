import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


PROCESS = """
start → Reserve stock (delegateExpression ${stockService})
      → reserved?  yes → Pack the parcel (group warehouse, timer PT48H → Explain the delay)
                         → Book courier (async, ${courier.book(orderId)} → trackingNo) → end
                   no  → Backorder → end
"""

CFG = """
<!-- src/test/resources/flowable.cfg.xml -->
<beans xmlns="http://www.springframework.org/schema/beans" ...>
  <bean id="processEngineConfiguration"
        class="org.flowable.engine.impl.cfg.StandaloneInMemProcessEngineConfiguration">
    <property name="jdbcUrl" value="jdbc:h2:mem:standalone;DB_CLOSE_DELAY=1000"/>
    <property name="asyncExecutorActivate" value="false"/>
  </bean>

  <!-- every bean in this file is visible in expressions -->
  <bean id="stockService" class="demo.FakeStockService"/>
  <bean id="courier" class="demo.Courier"/>
</beans>
"""

STANDALONE = """
@FlowableTest
class OrderProcessStandaloneTest {

    @Test
    @Deployment(resources = "processes/order.bpmn20.xml")
    void outOfStockGoesToBackorder(RuntimeService runtimeService, TaskService taskService) {
        ProcessInstance pi = runtimeService.startProcessInstanceByKey("order",
                Map.of("sku", "B-2", "orderId", "ORD-1"));

        Task task = taskService.createTaskQuery().processInstanceId(pi.getId()).singleResult();
        assertThat(task.getTaskDefinitionKey()).isEqualTo("backorder");
    }
}
"""

FAKE = """
public class FakeStockService implements JavaDelegate {
    @Override
    public void execute(DelegateExecution execution) {
        execution.setVariable("reserved", !"B-2".equals(execution.getVariable("sku")));
    }
}
"""

SPRING = """
@SpringBootTest(properties = "flowable.async-executor-activate=false")
class OrderProcessSpringTest {

    @Autowired RuntimeService runtimeService;
    @Autowired TaskService taskService;
    @Autowired ManagementService managementService;
    @Autowired HistoryService historyService;

    @MockitoBean Warehouse warehouse;          // StockService gets the mock

    @Test
    void happyPath() {
        when(warehouse.reserve("A-1")).thenReturn(true);
        ProcessInstance pi = runtimeService.startProcessInstanceByKey("order", "ORD-7",
                Map.of("sku", "A-1", "orderId", "ORD-7"));

        Task pack = taskService.createTaskQuery().processInstanceId(pi.getId()).singleResult();
        assertThat(pack.getTaskDefinitionKey()).isEqualTo("pack");
        taskService.complete(pack.getId());

        // "Book courier" is asynchronous: the instance now waits for a job
        Job job = managementService.createJobQuery().processInstanceId(pi.getId()).singleResult();
        managementService.executeJob(job.getId());

        assertThat(runtimeService.createProcessInstanceQuery()
                .processInstanceId(pi.getId()).count()).isZero();
        assertThat(historyService.createHistoricVariableInstanceQuery()
                .processInstanceId(pi.getId()).variableName("trackingNo")
                .singleResult().getValue()).isEqualTo("TRK-ORD-7");
        verify(warehouse).reserve("A-1");
    }
}
"""

FAILURE = """
@Test
void warehouseDown() {
    when(warehouse.reserve(anyString())).thenThrow(new IllegalStateException("warehouse API timeout"));

    assertThatThrownBy(() -> runtimeService.startProcessInstanceByKey("order",
            Map.of("sku", "A-1", "orderId", "ORD-9")))
        .isInstanceOf(IllegalStateException.class);
    // in the test: 0 instances of "order" left in the database
}
"""

LEAK = """
@AfterEach: order instances still running = 1    (left by the timer test)
@AfterEach: order instances still running = 1    (next test, same Spring context, same H2)
"""

EXT = """
@SpringBootTest
@ExtendWith(FlowableSpringExtension.class)
class InvoiceTest {

    @Test
    @Deployment(resources = "invoice.bpmn20.xml")     // deployed before, removed after the test
    void sendsInvoice() { ... }
}
"""

NOOP = """
@Test
@Deployment(resources = "invoice.bpmn20.xml")
@NoOpServiceTasks(classes = SendInvoice.class)
void invoiceWithoutMail(RuntimeService runtimeService, FlowableTestHelper helper) {
    ProcessInstance pi = runtimeService.startProcessInstanceByKey("invoice");

    assertThat(pi.isEnded()).isTrue();
    assertThat(helper.getMockSupport().getNrOfNoOpServiceTaskExecutions()).isEqualTo(1);
}
"""

NOOP_LATE = """
// inside the test method, after @Deployment has already deployed the process:
helper.getMockSupport().addNoOpServiceTaskByClassName("demo.SendInvoice");
runtimeService.startProcessInstanceByKey("invoice");
// → IllegalStateException: mail server not available  (the real class still ran)
"""

TIMER_MOVE = """
Job timer = managementService.createTimerJobQuery().processInstanceId(pi.getId()).singleResult();
// timer.getDuedate() is about 48 h from now

Job executable = managementService.moveTimerToExecutableJob(timer.getId());
managementService.executeJob(executable.getId());

assertThat(taskService.createTaskQuery().processInstanceId(pi.getId())
        .singleResult().getTaskDefinitionKey()).isEqualTo("escalate");
"""

CLOCK = """
@SpringBootTest(properties =
        "flowable.process.async.executor.default-timer-job-acquire-wait-time=200ms")
class TimerWithClockTest {

    @Autowired ProcessEngineConfiguration config;

    @Test
    void lateParcel() {
        ProcessInstance pi = runtimeService.startProcessInstanceByKey("order", vars);
        // executable timers now: 0

        config.getClock().setCurrentTime(Date.from(Instant.now().plus(Duration.ofHours(49))));
        // executable timers now: 1

        JobTestHelper.waitForJobExecutorToProcessAllJobsAndExecutableTimerJobs(
                config, managementService, 20_000, 200);
        // task: escalate
    }

    @AfterEach
    void resetClock() {
        config.getClock().reset();
    }
}
"""

CLOCK_LOG = """
default acquire wait (10 s):   timer fired after 9940 ms
acquire wait 200 ms:           timer fired after  212 ms
async job, real executor:      done after 218 ms
"""

CMMN_TEST = """
CaseInstance c = cmmnRuntimeService.createCaseInstanceBuilder()
        .caseDefinitionKey("complaint").variable("amount", 1500).start();
complete(c, "review");
// callCustomer=enabled, decided=available, expert=active, inspect=active,
// investigation=active, photos=enabled, withdrew=available

complete(c, "inspect");
complete(c, "expert");
// callCustomer=enabled, withdrew=available

assertThat(cmmnHistoryService.createHistoricMilestoneInstanceQuery()
        .milestoneInstanceCaseInstanceId(c.getId()).count()).isEqualTo(1);
"""

ADAPTER = """
public class TestInboundAdapter implements InboundEventChannelAdapter {

    private InboundChannelModel channel;
    private EventRegistry eventRegistry;

    @Override
    public void setInboundChannelModel(InboundChannelModel channel) { this.channel = channel; }

    @Override
    public void setEventRegistry(EventRegistry eventRegistry) { this.eventRegistry = eventRegistry; }

    public void send(String json) {
        eventRegistry.eventReceived(channel, json);
    }
}
"""

EVENT_TEST = """
eventRepositoryService.createInboundChannelModelBuilder()
        .key("testPayments")
        .resourceName("testPayments.channel")
        .channelAdapter("${testAdapter}")              // a bean of type TestInboundAdapter
        .jsonDeserializer()
        .detectEventKeyUsingJsonField("type")
        .jsonFieldsMapDirectlyToPayload()
        .deploy();

String id = runtimeService.startProcessInstanceByKey("payment", Map.of("orderId", "ORD-20")).getId();

testAdapter.send("{\\"type\\":\\"orderPaid\\",\\"orderId\\":\\"ORD-99\\",\\"amount\\":5}");
// still waiting, no task

testAdapter.send("{\\"type\\":\\"orderPaid\\",\\"orderId\\":\\"ORD-20\\",\\"amount\\":49.9}");
// task "Ship", paidAmount = 49.9
"""
