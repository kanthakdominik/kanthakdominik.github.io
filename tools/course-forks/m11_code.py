# Real outputs from the module 11 lab (19.12.2026): the test project from module 13 of the Camunda 7 course
# (4 classes, 11 tests; JUnit 5, camunda-bpm-assert, process test coverage 3.0.1, camunda-platform-7-mockito 7.24.2)

BASELINE = """
# runcls.sh: every test class in its own Maven run (in the C7 course one class depends on the order in a full run)
== Camunda 7.24.0
Tests run: 3, Failures: 0, Errors: 0  OrderProcessTest
Tests run: 3, Failures: 1, Errors: 2  OrderPitfallsTest          <- the pitfalls fail on purpose
      java.lang.IllegalStateException: Call a process instance assertion first - e.g. assertThat(processInstance)... !
      org.camunda.bpm.engine.ProcessEngineException: Unknown property used in expression: ${amount > 1000}. ...
      java.lang.AssertionError: Expecting ProcessInstance {...} to be waiting at [aprove], but it is actually waiting at [approve].
Tests run: 4, Failures: 0, Errors: 0  ParentMockTest
Tests run: 1, Failures: 0, Errors: 0  OrderSpringTest
"""

OP_RECIPE = """
# Operaton recipe 1.0.1 (MigrateSpringBootApplication), 20 s
-  camunda-bom 7.24.0                    +  operaton-bom 1.0.3
-  camunda-bpm-junit5, camunda-bpm-assert +  operaton-bpm-junit5, operaton-bpm-assert
   camunda-process-test-coverage-junit5-platform-7 3.0.1     <- unchanged
   camunda-platform-7-mockito 7.24.2                         <- unchanged
-import static org.camunda.bpm.engine.test.assertions.bpmn.BpmnAwareTests.*;
+import static org.operaton.bpm.engine.test.assertions.bpmn.BpmnAwareTests.*;
   import org.camunda.community.process_test_coverage.junit5.platform7.ProcessEngineCoverageExtension;   <- unchanged
   @SpringBootTest(properties = {"camunda.bpm.job-execution.enabled=false", ...})                       <- unchanged

# operaton-bom 2.2.3 + Spring Boot 4.1.4, then mvn test-compile
[ERROR] OrderPitfallsTest.java:[18,96] cannot access org.camunda.bpm.engine.test.junit5.ProcessEngineExtension
[ERROR] ParentMockTest.java:[22,40] cannot access org.camunda.bpm.engine.variable.VariableMap
[ERROR] ParentMockTest.java:[44,59] cannot access org.camunda.bpm.engine.delegate.DelegateExecution
"""

OP_FIRST = """
# after removing the two community libraries and rewriting ParentMockTest (lesson 2); camunda.cfg.xml not renamed yet
== Operaton 2.2.3
Tests run: 3, Failures: 0, Errors: 0  OrderProcessTest
Tests run: 3, Failures: 1, Errors: 2  OrderPitfallsTest          <- the same three messages as on Camunda
Tests run: 4, Failures: 0, Errors: 1  ParentMockTest
      org.operaton.bpm.engine.exception.NullValueException: no processes deployed with key 'payment' ...
Tests run: 1, Failures: 0, Errors: 1  OrderSpringTest
      Caused by: org.operaton.bpm.engine.ProcessEngineException: The deployment contains definitions
                 with the same key 'order' (id attribute), this is not allowed
"""

CFG = """
# camunda.cfg.xml with a deliberately broken JDBC address: jdbc:nonexistent:driver
Camunda 7.24:  Tests run: 1, Failures: 0, Errors: 1   OrderProcessTest   <- the file is used
Operaton 2.2:  Tests run: 3, Failures: 0, Errors: 0   OrderProcessTest   <- the file is ignored

// ProcessEngineExtension in Operaton 2.2.3
protected String configurationResource = "operaton.cfg.xml";
...
} else {
  LOG.debug("no configuration resource provided. Using default StandaloneInMemProcessEngineConfiguration");
"""

STUB = """
// ParentMockTest on Operaton: the child process "payment" as a stub built with the model API
static String deployPaymentStub(boolean setPaid) {
  var b = Bpmn.createExecutableProcess("payment").operatonHistoryTimeToLive(1).startEvent();
  var end = setPaid
      ? b.endEvent().operatonExecutionListenerExpression("start", "${execution.setVariable('paid', true)}").done()
      : b.endEvent().done();
  return repositoryService().createDeployment().addModelInstance("payment-stub.bpmn", end).deploy().getId();
}
@AfterEach void cleanup() {
  repositoryService().createProcessDefinitionQuery().processDefinitionKey("payment").list()
      .forEach(d -> repositoryService().deleteDeployment(d.getDeploymentId(), true));
}

// DelegateExecutionFake replaced with a plain Mockito mock
DelegateExecution ex = mock(DelegateExecution.class);
when(ex.getVariable("amount")).thenReturn(1500);
new MyDelegate().execute(ex);
verify(ex).setVariable("big", true);
"""

OP_FINAL = """
$ git mv src/test/resources/camunda.cfg.xml src/test/resources/operaton.cfg.xml
# and in OrderSpringTest: camunda.bpm.* -> operaton.bpm.* inside @SpringBootTest(properties = ...)
== Operaton 2.2.3
Tests run: 3, Failures: 0, Errors: 0  OrderProcessTest
Tests run: 3, Failures: 1, Errors: 2  OrderPitfallsTest          <- as on Camunda
Tests run: 4, Failures: 0, Errors: 1  ParentMockTest             <- childMissing: now fails, as it should
      org.operaton.bpm.engine.exception.NullValueException: no processes deployed with key 'payment' ...
Tests run: 1, Failures: 0, Errors: 0  OrderSpringTest
$ git diff --stat HEAD
 6 files changed, 34 insertions(+), 22 deletions(-)
"""

CIB_RECIPE = """
# CIB seven recipe, 20 s
-  camunda-bom 7.24.0                                 +  cibseven-bom 7.24.0          <- the literal version stays
-  camunda-bpm-spring-boot-starter                    +  cibseven-bpm-spring-boot-starter-4
-  camunda-process-test-coverage-junit5-platform-7 3.0.1
+  org.cibseven.community.process_test_coverage:cibseven-process-test-coverage-junit5-platform-7 2.2.0
-  camunda-platform-7-mockito 7.24.2
+  org.cibseven.community.mockito:cibseven-mockito 2.2.0
-  class="org.camunda.community.process_test_coverage.engine.platform7.ProcessCoverageInMemProcessEngineConfiguration"
+  class="org.cibseven.community.process_test_coverage.engine.platform7.ProcessCoverageInMemProcessEngineConfiguration"

$ mvn test-compile
[ERROR] Non-resolvable import POM: ... org.cibseven.bpm:cibseven-bom:pom:7.24.0 (absent)
"""

CIB_FINAL = """
# cibseven-bom 2.2.0, starter without -4 (Spring Boot 3.5.8): 2 lines
== CIB seven 2.2.0
Tests run: 3, Failures: 0, Errors: 0  OrderProcessTest
Tests run: 3, Failures: 1, Errors: 2  OrderPitfallsTest          <- as on Camunda
Tests run: 4, Failures: 0, Errors: 0  ParentMockTest
Tests run: 1, Failures: 0, Errors: 0  OrderSpringTest
INFO ...ProcessEngineCoverageExtensionHelper -- OrderProcessTest test class coverage is: 0.9047619047619048

# cibseven-bom 3.0.0 + Spring Boot 4.1.4, community libraries still 2.2.0 (no 3.0 release)
== CIB seven 3.0.0
... the same four lines
$ mvn dependency:tree
+- org.cibseven.bpm.springboot:cibseven-bpm-spring-boot-starter:jar:3.0.0:compile
|  \\- org.springframework.boot:spring-boot:jar:4.1.4:compile
\\- org.cibseven.community.mockito:cibseven-mockito:jar:2.2.0:test
"""
