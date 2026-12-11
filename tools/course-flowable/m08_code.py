import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


TIMER_XML = """
<userTask id="approve" name="Approve" flowable:candidateGroups="managers"/>

<!-- non-interrupting: a reminder every hour, twice -->
<boundaryEvent id="remind" attachedToRef="approve" cancelActivity="false">
  <timerEventDefinition>
    <timeCycle>R2/PT1H</timeCycle>
  </timerEventDefinition>
</boundaryEvent>

<!-- interrupting: after the time from a variable the task goes to the head of sales -->
<boundaryEvent id="escalate" attachedToRef="approve" cancelActivity="true">
  <timerEventDefinition>
    <timeDuration>${approvalTimeout}</timeDuration>
  </timerEventDefinition>
</boundaryEvent>
"""

TIMER_TEST = """
runtimeService.startProcessInstanceByKey("m8timer", Map.of("approvalTimeout", "PT2H"));

managementService.createTimerJobQuery().processInstanceId(pi.getId()).list();
// remind    due=12:39  handler=trigger-timer  retries=3
// escalate  due=13:39  handler=trigger-timer  retries=3

managementService.moveTimerToExecutableJob(remindJobId);   // "fire now" in a test
// reminders=1, task "Approve" still open, a new remind timer for the next hour
"""

START_TIMER = """
<startEvent id="nightly">
  <timerEventDefinition>
    <timeCycle>0 0 2 * * ?</timeCycle>   <!-- every day at 02:00 -->
  </timerEventDefinition>
</startEvent>
"""

MSG_XML = """
<message id="orderPlaced" name="orderPlaced"/>
<message id="paymentReceived" name="paymentReceived"/>
<signal id="stockUpdated" name="stockUpdated"/>

<process id="m8msg" isExecutable="true">
  <startEvent id="start">
    <messageEventDefinition messageRef="orderPlaced"/>
  </startEvent>
  ...
  <intermediateCatchEvent id="payment">
    <messageEventDefinition messageRef="paymentReceived"/>
  </intermediateCatchEvent>
  ...
  <intermediateCatchEvent id="stock">
    <signalEventDefinition signalRef="stockUpdated"/>
  </intermediateCatchEvent>
"""

MSG_JAVA = """
runtimeService.startProcessInstanceByMessage("orderPlaced", "ORD-1",
        Map.of("orderId", "ORD-1"));

// correlation = find the execution that waits for the message
Execution waiting = runtimeService.createExecutionQuery()
        .messageEventSubscriptionName("paymentReceived")
        .processVariableValueEquals("orderId", "ORD-1")
        .singleResult();

runtimeService.messageEventReceived("paymentReceived", waiting.getId(),
        Map.of("paid", 100));
"""

MSG_ERRORS = """
// the same message a second time
FlowableException: Execution[...] - activity 'stock' does not have a subscription
  to a message event with name 'paymentReceived'

// a start message nobody listens to
FlowableObjectNotFoundException: Cannot start process instance by message:
  no subscription to message with name 'nobodyListens' found.
"""

BK_QUERY = """
.messageEventSubscriptionName("paymentReceived")
.processInstanceBusinessKey("ORD-1")           // 0 results
.processInstanceBusinessKey("ORD-1", true)     // 1 result: includes child executions
"""

SIGNAL = """
runtimeService.signalEventReceived("stockUpdated");        // every waiting instance
runtimeService.signalEventReceivedAsync("stockUpdated");   // through jobs, one per receiver
"""

ERROR_XML = """
<error id="noStock" errorCode="NO_STOCK"/>

<subProcess id="sub">
  ...
  <endEvent id="errEnd">
    <errorEventDefinition errorRef="noStock"/>
  </endEvent>
</subProcess>

<boundaryEvent id="caught" attachedToRef="sub">
  <errorEventDefinition errorRef="noStock" flowable:errorVariableName="errCode"/>
</boundaryEvent>
<sequenceFlow id="f3" sourceRef="caught" targetRef="backorder"/>
"""

UNCAUGHT = """
runtimeService.startProcessInstanceByKey("m8err2");
// org.flowable.engine.delegate.BpmnError: No catching boundary event found for error
//   with errorCode 'noStock', neither in same process nor in parent process
"""

COMP_XML = """
<scriptTask id="hotel" .../>
<boundaryEvent id="cHotel" attachedToRef="hotel"><compensateEventDefinition/></boundaryEvent>
<scriptTask id="cancelHotel" isForCompensation="true" .../>

<scriptTask id="flight" .../>
<boundaryEvent id="cFlight" attachedToRef="flight"><compensateEventDefinition/></boundaryEvent>
<scriptTask id="cancelFlight" isForCompensation="true" .../>

<intermediateThrowEvent id="compensate"><compensateEventDefinition/></intermediateThrowEvent>

<association id="a1" sourceRef="cHotel" targetRef="cancelHotel" associationDirection="One"/>
<association id="a2" sourceRef="cFlight" targetRef="cancelFlight" associationDirection="One"/>
"""

ASYNC_XML = """
<serviceTask id="prepare" flowable:expression="${execution.setVariable('prepared', true)}"/>
<sequenceFlow id="f2" sourceRef="prepare" targetRef="charge"/>
<serviceTask id="charge" flowable:async="true" flowable:expression="${payments.charge(execution)}">
  <extensionElements>
    <flowable:failedJobRetryTimeCycle>R2/PT1S</flowable:failedJobRetryTimeCycle>
  </extensionElements>
</serviceTask>
"""

JOB_TABLES = """
managementService.createJobQuery();             // ACT_RU_JOB            ready to run
managementService.createTimerJobQuery();        // ACT_RU_TIMER_JOB      waiting for a date
managementService.createSuspendedJobQuery();    // ACT_RU_SUSPENDED_JOB  instance suspended
managementService.createDeadLetterJobQuery();   // ACT_RU_DEADLETTER_JOB no retries left
"""

PROPS = """
flowable:
  async-executor-activate: true          # false = this node runs no jobs
  process:
    async:
      executor:
        default-async-job-acquire-wait-time: 10s    # defaults shown
        default-timer-job-acquire-wait-time: 10s
        max-async-jobs-due-per-acquisition: 512
        async-job-lock-time: 1h

spring:
  task:
    execution:
      pool:
        core-size: 8                    # threads that run the jobs
"""

RETRY_LOG = """
returned after 19ms, prepared=true
charge attempt 1 at 11:38:52.975 on task-1
charge attempt 2 at 11:39:02.093 on task-2
deadletter retries=0 msg=Error while evaluating expression: ${m8.charge(execution)} ...
"""

DEADLETTER = """
Job dead = managementService.createDeadLetterJobQuery()
        .processInstanceId(pi.getId())
        .singleResult();

dead.getExceptionMessage();                                   // short message
managementService.getDeadLetterJobExceptionStacktrace(dead.getId());  // full trace

// after fixing the cause: back to the queue with one attempt
managementService.moveDeadLetterJobToExecutableJob(dead.getId(), 1);
"""

EXCL_XML = """
<parallelGateway id="fork"/>
<serviceTask id="a" flowable:async="true" flowable:expression="${m8.slow('a')}"/>
<serviceTask id="b" flowable:async="true" flowable:expression="${m8.slow('b')}"/>
<parallelGateway id="join"/>

<!-- the same with flowable:exclusive="false" on both tasks -->
"""
