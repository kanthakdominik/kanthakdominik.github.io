import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


ORDER = """
public String run(String orderId, Double total) {
  Saga saga = new Saga(new Saga.Options.Builder().build());
  String reservation = steps.reserve(orderId);                         // service task
  saga.addCompensation(steps::release, reservation);                   // compensation handler

  if (total > 1000) {                                                  // exclusive gateway
    setStatus("AWAITING_APPROVAL");                                    // user task created
    awaiting = true;
    boolean decided = Workflow.await(Duration.ofSeconds(30), () -> decision != null); // timer boundary
    if (!decided) {
      steps.notifyEscalation(orderId);                                // escalation e-mail
      setStatus("ESCALATED");
      decided = Workflow.await(Duration.ofSeconds(30), () -> decision != null);
    }
    awaiting = false;
    if (!decided || !decision.approved()) {
      setStatus("REJECTED");
      saga.compensate();                                               // compensation end event
      return "rejected" + (decided ? " by " + decision.approver() : " (no decision)");
    }
  }

  setStatus("FULFILLING");
  Promise<String> ship = Async.function(steps::ship, orderId);          // parallel gateway: split
  Promise<String> invoice = Async.function(steps::invoice, orderId);
  Promise.allOf(ship, invoice).get();                                  // parallel gateway: join
  setStatus("DONE");
  return "done: " + ship.get() + ", " + invoice.get()
      + (decision != null ? ", approved by " + decision.approver() : "");
}

void setStatus(String s) {                                             // visible in the task list
  status = s;
  Workflow.upsertTypedSearchAttributes(STATUS.valueSet(s));
}
"""

RUNS = """
order-21a -> done: S-order-21a, F-order-21a                 # total 300: no approval needed
order-21b -> done: S-order-21b, F-order-21b, approved by marta
order-21c -> rejected (no decision)                         # total 7000: nobody answered
"""

HIST_C = """
$ temporal workflow show -w order-21c          (workflow tasks left out, our notes on the right)
  5  ActivityTaskScheduled            Reserve
 11  UpsertWorkflowSearchAttributes   OrderStatus = AWAITING_APPROVAL
 12  TimerStarted                     30 s
 13  TimerFired
 17  ActivityTaskScheduled            NotifyEscalation
 23  UpsertWorkflowSearchAttributes   OrderStatus = ESCALATED
 24  TimerStarted                     30 s
 25  TimerFired
 29  UpsertWorkflowSearchAttributes   OrderStatus = REJECTED
 30  ActivityTaskScheduled            Release
 36  WorkflowExecutionCompleted
"""

TASK_API = """
public record Decision(String approver, String role, boolean approved) {}

@UpdateMethod boolean decide(Decision d);
@UpdateValidatorMethod(updateName = "decide") void validateDecide(Decision d);
@QueryMethod String status();

public void validateDecide(Decision d) {                // runs before anything is written
  if (!awaiting) throw new IllegalStateException("no approval task is open");
  if (!"manager".equals(d.role())) throw new IllegalArgumentException("only a manager may decide");
}

public boolean decide(Decision d) { decision = d; return d.approved(); }
"""

TASK_CLI = """
$ temporal workflow list --query "OrderStatus='AWAITING_APPROVAL'"
  Status   WorkflowId      Type        StartTime
  Running  order-21c   OrderProcess  3 seconds ago
  Running  order-21b   OrderProcess  4 seconds ago

$ temporal workflow query -w order-21b --type status
  QueryResult  "AWAITING_APPROVAL"

$ temporal workflow update execute -w order-21b --name decide \\
    --input '{"approver":"ola","role":"clerk","approved":true}'
Error: unable to update workflow: only a manager may decide (type: java.lang.IllegalArgumentException, retryable: true)

$ temporal workflow update execute -w order-21b --name decide \\
    --input '{"approver":"marta","role":"manager","approved":true}'
  Result    true
"""

HIST_B = """
$ temporal workflow show -w order-21b          (selected events)
 11  UpsertWorkflowSearchAttributes
 12  TimerStarted
 16  WorkflowExecutionUpdateAccepted          <- marta's decision; ola's left no event
 17  WorkflowExecutionUpdateCompleted
 18  TimerCanceled                            <- the boundary timer is gone
 19  UpsertWorkflowSearchAttributes
 20  ActivityTaskScheduled                    <- ship and invoice in parallel
 21  ActivityTaskScheduled
"""

REJECT = """
$ temporal workflow update execute -w order-21e --name decide \\
    --input '{"approver":"marta","role":"manager","approved":false}'
  Result    false

[activity] reserve order-21e
[activity] release R-order-21e                # compensation
order-21e -> rejected by marta
"""

BPMN_XML = """
<process id="orderBridge" name="Order handled by Temporal" isExecutable="true">
  <startEvent id="start"/>
  <sequenceFlow id="f1" sourceRef="start" targetRef="fulfil"/>
  <serviceTask id="fulfil" name="Fulfil order (Temporal)"
               flowable:type="external-worker" flowable:topic="temporal-order"/>
  <sequenceFlow id="f2" sourceRef="fulfil" targetRef="confirm"/>
  <userTask id="confirm" name="Confirm delivery"/>
  <sequenceFlow id="f3" sourceRef="confirm" targetRef="end"/>
  <endEvent id="end"/>
</process>
"""

BRIDGE = """
while (running) {
  JsonNode jobs = post("/acquire/jobs", Map.of("topic", "temporal-order", "lockDuration", "PT10M",
      "numberOfTasks", 5, "workerId", "temporal-bridge"));
  for (JsonNode job : jobs) {
    String orderId = var(job, "orderId").asText();
    double total = var(job, "total").asDouble();
    String workflowId = "flowable-" + job.get("processInstanceId").asText();   // one workflow per instance
    Order.OrderProcess wf = client.newWorkflowStub(Order.OrderProcess.class, WorkflowOptions.newBuilder()
        .setTaskQueue(Order.Q).setWorkflowId(workflowId)
        .setWorkflowIdConflictPolicy(WorkflowIdConflictPolicy.WORKFLOW_ID_CONFLICT_POLICY_USE_EXISTING)
        .build());
    String result = wf.run(orderId, total);                 // blocks until the workflow completes
    post("/acquire/jobs/" + job.get("id").asText() + "/complete", Map.of("workerId", "temporal-bridge",
        "variables", List.of(Map.of("name", "fulfilment", "type", "string", "value", result))));
  }
  if (jobs.isEmpty()) Thread.sleep(1000);
}
"""

BRIDGE_OUT = """
# two process instances started through the Flowable REST API
50a87b37-f63e-11f1-866d-46ad8e5fe19d A-100      (total 400)
50b6d323-f63e-11f1-866d-46ad8e5fe19d A-200      (total 2500)

$ temporal workflow list --query "WorkflowId STARTS_WITH 'flowable-'"
  Running    flowable-50b6d323-f63e-11f1-866d-46ad8e5fe19d  OrderProcess
  Completed  flowable-50a87b37-f63e-11f1-866d-46ad8e5fe19d  OrderProcess

# bridge log (A-200 waited for marta's update)
job 50ab8882 -> workflow flowable-50a87b37-f63e-11f1-866d-46ad8e5fe19d
completed job with fulfilment = done: S-A-100, F-A-100
job 50b6fa3e -> workflow flowable-50b6d323-f63e-11f1-866d-46ad8e5fe19d
completed job with fulfilment = done: S-A-200, F-A-200, approved by marta

# Flowable afterwards: both instances moved on to the user task
Confirm delivery 50a87b37
Confirm delivery 50b6d323
{'total': 400.0, 'orderId': 'A-100', 'fulfilment': 'done: S-A-100, F-A-100'}
{'total': 2500.0, 'orderId': 'A-200', 'fulfilment': 'done: S-A-200, F-A-200, approved by marta'}
"""

ATTACH = """
# a second client starts the same workflow ID with USE_EXISTING while the first one waits
order-21d -> done: S-order-21d, F-order-21d, approved by marta                 # first client
second start, same id -> done: S-order-21d, F-order-21d, approved by marta     # second client

$ temporal workflow list -q "WorkflowId='order-21d'"
  Completed  order-21d   OrderProcess  16 seconds ago                          # one execution
"""
