import html, re


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


def extra(h):
    if not h:
        return 0
    words = len(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).split())
    return round(words / 90 + h.count('<pre>') * 1.5)


POM = """
<dependency><groupId>org.camunda.bpm</groupId><artifactId>camunda-bpm-junit5</artifactId><scope>test</scope></dependency>
<dependency><groupId>org.camunda.bpm</groupId><artifactId>camunda-bpm-assert</artifactId><scope>test</scope></dependency>
<dependency><groupId>org.camunda.community.mockito</groupId><artifactId>camunda-platform-7-mockito</artifactId>
  <version>7.24.2</version><scope>test</scope></dependency>
<dependency><groupId>org.camunda.community.process_test_coverage</groupId>
  <artifactId>camunda-process-test-coverage-junit5-platform-7</artifactId><version>3.0.1</version><scope>test</scope></dependency>
<!-- versions of camunda-bpm-junit5 and camunda-bpm-assert come from camunda-bom 7.24.0 -->
"""

CFG = """
<!-- src/test/resources/camunda.cfg.xml -->
<bean id="processEngineConfiguration"
      class="org.camunda.community.process_test_coverage.engine.platform7.ProcessCoverageInMemProcessEngineConfiguration">
  <property name="jdbcUrl" value="jdbc:h2:mem:camunda-test;DB_CLOSE_DELAY=-1"/>
  <property name="jobExecutorActivate" value="false"/>
  <property name="history" value="full"/>
  <property name="expressionManager">
    <bean class="org.camunda.bpm.engine.test.mock.MockExpressionManager"/></property>
</bean>
"""

TTL_OUT = """
parent.bpmn without camunda:historyTimeToLive, every test in the class:
ParseException: ENGINE-09005 Could not parse BPMN process. Errors:
* ENGINE-12018 History Time To Live (TTL) cannot be null. TTL is necessary for the History Cleanup to work.
  The following options are possible:
* Set historyTimeToLive in the model
* Set a default historyTimeToLive as a global process engine configuration
* (Not recommended) Deactivate the enforceTTL config to disable this check
"""

COV_WARN = """
camunda.cfg.xml with StandaloneInMemProcessEngineConfiguration + ProcessEngineCoverageExtension:
WARN ... smallOrderShipsDirectly() test method coverage could not be calculated, check configuration
WARN ... OrderProcessTest test class coverage could not be calculated, check configuration
(tests green, no report written)

ProcessCoverageInMemProcessEngineConfiguration + plain ProcessEngineExtension in another class:
ParentMockTest.childMockedAndExternalTaskCompleted ? IllegalArgument Coverage state must be initialized
"""

TEST_JAVA = """
@Deployment(resources = "order.bpmn")
class OrderProcessTest {
  @RegisterExtension static ProcessEngineCoverageExtension ext = ProcessEngineCoverageExtension.builder().build();
  static List<String> shipped = new ArrayList<>();

  @BeforeEach void mocks() {
    Mocks.register("reserveStock", (JavaDelegate) ex -> ex.setVariable("reservationId", "R-1"));
    Mocks.register("ship", (JavaDelegate) ex -> shipped.add(ex.getProcessBusinessKey()));
  }
  @AfterEach void reset() { Mocks.reset(); ClockUtil.reset(); }

  @Test void smallOrderShipsDirectly() {
    ProcessInstance pi = runtimeService().startProcessInstanceByKey("order", "ORD-1", withVariables("amount", 500));
    assertThat(pi).isWaitingAt("reserve");          // asyncBefore: nothing ran yet
    execute(job());
    assertThat(pi).isEnded().hasPassedInOrder("reserve", "big", "join", "ship", "shipped")
        .variables().containsEntry("reservationId", "R-1");
  }

  @Test void bigOrderApproved() {
    ProcessInstance pi = runtimeService().startProcessInstanceByKey("order", "ORD-2", withVariables("amount", 5000));
    execute(job(pi));
    assertThat(pi).isWaitingAt("approve").task().hasCandidateGroup("managers").isNotAssigned();
    complete(task(), withVariables("approved", true));
    assertThat(pi).isEnded().hasPassed("ship");
  }
}
"""

MODEL = """
order.bpmn (used throughout this module):
start -> reserve (service task, asyncBefore, ${reserveStock})
      -> XOR "big": ${amount > 1000} -> approve (user task, candidateGroups=managers,
                                               boundary timer P2D -> escalated end)
                                     -> XOR "approved": ${approved} -> join, default -> rejected end
                    default fSmall -> join
      -> join -> ship (${ship}) -> shipped end
"""

RUN_OUT = """
mvn -q -B test -Dtest=OrderProcessTest          (H2 in memory, three tests)
  smallOrderShipsDirectly   0.597 s   (first test: engine start + deployment)
  bigOrderApproved          0.207 s
  approvalTimesOut          0.081 s
real 0m8.0s   (most of it is Maven and the JVM, not the engine)
"""

JOB_OUT = """
@Test void jobWithoutAssert() {
  runtimeService().startProcessInstanceByKey("order", "ORD-0", withVariables("amount", 500));
  execute(job());
}
-> IllegalStateException: Call a process instance assertion first - e.g. assertThat(processInstance)... !

same call in a class where an earlier test had asserted an instance that has already ended:
-> IllegalArgumentException: Illegal call of execute(job = 'null') - must not be null!
"""

ASSERT_OUT = """
assertThat(pi).isWaitingAt("aprove");      // typo, the activity id is "approve"
-> AssertionError: Expecting ProcessInstance {id='206', processDefinitionId='order:1:203', businessKey='ORD-4'}
   to be waiting at [aprove], but it is actually waiting at [approve].

start without the variable amount, then execute(job(pi)):
-> ProcessEngineException: Unknown property used in expression: ${amount > 1000}.
   Cause: Cannot resolve identifier 'amount'
"""

PARENT = """
parent.bpmn: start -> call (callActivity calledElement="payment", in/out variables="all")
                   -> notify (external task, topic "notify") -> end
"""

MOCK_JAVA = """
import static org.camunda.community.mockito.ProcessExpressions.*;

@Test void childMockedAndExternalTaskCompleted() {
  registerCallActivityMock("payment")
      .onExecutionSetVariables(Variables.putValue("paid", true))
      .deploy(ext.getProcessEngine());
  ProcessInstance pi = runtimeService().startProcessInstanceByKey("parent", Variables.putValue("amount", 99));
  assertThat(pi).isWaitingAt("notify").externalTask().hasTopicName("notify");
  assertThat(pi).variables().containsEntry("paid", true);

  List<LockedExternalTask> locked = externalTaskService()
      .fetchAndLock(10, "test-worker").topic("notify", 60000).execute();
  System.out.println("LOCKED " + locked.size() + " vars=" + locked.get(0).getVariables());
  externalTaskService().complete(locked.get(0).getId(), "test-worker");
  assertThat(pi).isEnded();
}

@Test void childMissing() {                     // no mock registered in this test
  runtimeService().startProcessInstanceByKey("parent");
}
"""

MOCK_OUT = """
LOCKED 1 vars={
  amount => Value '99' of type 'PrimitiveValueType[integer]', isTransient=false
  paid => Value 'true' of type 'PrimitiveValueType[boolean]', isTransient=false
}

whole class (4 tests):  childMissing  PASSED  0.093 s     <- the mock "payment" from an earlier test is still deployed
childMissing alone:     NullValueException: no processes deployed with key 'payment' and tenant-id 'null':
                        processDefinition is null
coverage log for the class: "ParentMockTest test class coverage is: 1.3"   (130 %)
"""

FAKE_JAVA = """
DelegateExecutionFake ex = new DelegateExecutionFake().withVariable("amount", 1500).withBusinessKey("ORD-7");
new BigOrderDelegate().execute(ex);          // sets "big" = amount > 1000
System.out.println("FAKE big=" + ex.getVariable("big") + " bk=" + ex.getBusinessKey());
// FAKE big=true bk=ORD-7        (no engine, no database)
"""

TIMER_JAVA = """
@Test void approvalTimesOut() {
  ProcessInstance pi = runtimeService().startProcessInstanceByKey("order", "ORD-3", withVariables("amount", 5000));
  execute(job(pi));                              // the asyncBefore job of "reserve"
  assertThat(pi).isWaitingAt("approve");
  ClockUtil.offset(2L * 24 * 3600 * 1000 + 1000); // engine clock: two days and one second later
  Job due = managementService().createJobQuery().processInstanceId(pi.getId()).timers()
      .duedateLowerThan(ClockUtil.getCurrentTime()).singleResult();
  execute(due);
  assertThat(pi).isEnded().hasPassed("escalated").hasNotPassed("ship");
}
// 0.081 s; @AfterEach calls ClockUtil.reset(), otherwise the next test runs two days in the future
"""

EXT_JAVA = """
@Test void completeShortcut() {
  registerCallActivityMock("payment").deploy(ext.getProcessEngine());
  ProcessInstance pi = runtimeService().startProcessInstanceByKey("parent");
  complete(externalTask(pi), withVariables("sent", true));   // fetch, lock and complete in one call
  assertThat(pi).isEnded().variables().containsEntry("sent", true);
}
"""

COV_OUT = """
INFO ... smallOrderShipsDirectly() test method coverage is 0.5238095238095238
INFO ... bigOrderApproved() test method coverage is 0.7142857142857143
INFO ... approvalTimesOut() test method coverage is 0.47619047619047616
INFO ... OrderProcessTest test class coverage is: 0.9047619047619048

target/process-test-coverage/lab.OrderProcessTest/report.html   (diagram with covered elements)
target/process-test-coverage/lab.OrderProcessTest/report.json   (events: FLOW_NODE START/END, SEQUENCE_FLOW TAKE)
21 elements (nodes + flows), 19 covered: missing fRejected and the end event "rejected"
"""

RELOC = """
camunda-process-test-coverage-junit5-platform-7 3.0.1 pom:
<relocation>
  <groupId>io.holunda.c7</groupId>
  <artifactId>c7-process-test-coverage-junit5</artifactId>
  <version>2025.12.2</version>
  <message>This artifact has moved: please use io.holunda.c7:c7-process-test-coverage-junit5.</message>
</relocation>
(the Java packages stay org.camunda.community.process_test_coverage.*)
"""

SB_JAVA = """
@SpringBootTest(properties = {
    "camunda.bpm.job-execution.enabled=false",
    "spring.datasource.url=jdbc:h2:mem:sb;DB_CLOSE_DELAY=-1",
    "camunda.bpm.deployment-resource-pattern=classpath*:bpmn/*.bpmn"})
class OrderSpringTest {
  @Autowired RuntimeService runtime;
  @MockitoBean(name = "ship") JavaDelegate ship;     // replaces the real bean "ship" from App

  @Test void realReserveMockedShip() throws Exception {
    ProcessInstance pi = runtime.startProcessInstanceByKey("order", "ORD-S1", Map.of("amount", 10));
    assertThat(pi).isWaitingAt("reserve");
    execute(job());
    assertThat(pi).isEnded().variables().containsEntry("reservationId", "REAL-ORD-S1");
    verify(ship, times(1)).execute(any());
  }
}
// App: @Bean JavaDelegate reserveStock() { return ex -> ex.setVariable("reservationId", "REAL-" + ex.getProcessBusinessKey()); }
"""

SB_OUT = """
first attempt, without deployment-resource-pattern:
Caused by: ProcessEngineException: The deployment contains definitions with the same key 'order' (id attribute),
this is not allowed
(the default pattern scans the whole classpath: src/main/resources/bpmn/order.bpmn
 AND src/test/resources/order.bpmn used by the plain engine tests)

with the pattern:
Started OrderSpringTest in 5.141 seconds (process running for 6.09)
SPRINGTEST ok, history instances=1
real 0m10.3s
"""
