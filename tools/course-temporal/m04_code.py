import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


RECORDS = """
public record OrderRequest(String orderId, String customer, int amountCents) {}
public record OrderResult(String orderId, String paymentId, String status) {}
"""

WF_IFACE = """
@WorkflowInterface
public interface CheckoutWorkflow {
    @WorkflowMethod                       // workflow type = "CheckoutWorkflow"
    OrderResult checkout(OrderRequest request);
}
"""

WF_IMPL = """
public class CheckoutWorkflowImpl implements CheckoutWorkflow {

    private final PaymentActivities payments = Workflow.newActivityStub(
            PaymentActivities.class,
            ActivityOptions.newBuilder()
                    .setStartToCloseTimeout(Duration.ofSeconds(10))
                    .build());

    @Override
    public OrderResult checkout(OrderRequest r) {
        String paymentId = payments.charge(r.customer(), r.amountCents());
        payments.sendReceiptEmail(r.customer(), paymentId);
        return new OrderResult(r.orderId(), paymentId, "PAID");
    }
}
"""

ACT = """
@ActivityInterface
public interface PaymentActivities {

    String charge(String customer, int amountCents);          // activity type = "Charge"

    @ActivityMethod(name = "SendReceipt")                    // activity type = "SendReceipt"
    void sendReceiptEmail(String customer, String paymentId);
}

public class PaymentActivitiesImpl implements PaymentActivities {
    public String charge(String customer, int amountCents) {
        return "pay-" + customer + "-" + amountCents;        // a real payment API call goes here
    }
    public void sendReceiptEmail(String customer, String paymentId) {
        System.out.println("receipt " + paymentId);
    }
}
"""

WORKER = """
WorkflowClient client = WorkflowClient.newInstance(WorkflowServiceStubs.newLocalServiceStubs());
WorkerFactory factory = WorkerFactory.newInstance(client);

Worker worker = factory.newWorker("checkout");               // task queue
worker.registerWorkflowImplementationTypes(CheckoutWorkflowImpl.class);   // a class: new instance per execution
worker.registerActivitiesImplementations(new PaymentActivitiesImpl());    // an object: shared, must be thread-safe
factory.start();
"""

SCHEDULED = """
event 5   ActivityTaskScheduled
          activityType            Charge
          input                   "ewa", 2500
          startToCloseTimeout     10s
          retryPolicy             initialInterval 1s, backoffCoefficient 2, maximumInterval 100s
event 11  ActivityTaskScheduled
          activityType            SendReceipt
          input                   "ewa", "pay-ewa-2500"
"""

CLIENT_SYNC = """
CheckoutWorkflow wf = client.newWorkflowStub(CheckoutWorkflow.class,
        WorkflowOptions.newBuilder()
                .setTaskQueue("checkout")
                .setWorkflowId("checkout-A1")        // business key: one order = one workflow
                .build());

OrderResult res = wf.checkout(new OrderRequest("A1", "anna", 12900));   // blocks until the end
System.out.println(res);
"""

CLIENT_SYNC_OUT = """
receipt pay-anna-12900
OrderResult[orderId=A1, paymentId=pay-anna-12900, status=PAID]
"""

CLIENT_ASYNC = """
CheckoutWorkflow wf2 = client.newWorkflowStub(CheckoutWorkflow.class,
        WorkflowOptions.newBuilder().setTaskQueue("checkout").setWorkflowId("checkout-A2").build());

WorkflowExecution ex = WorkflowClient.start(wf2::checkout, new OrderRequest("A2", "jan", 4500));
System.out.println("started " + ex.getWorkflowId() + " run " + ex.getRunId());

// later, anywhere, even in another process: only the workflow id is needed
WorkflowStub later = client.newUntypedWorkflowStub("checkout-A2");
System.out.println("result " + later.getResult(OrderResult.class));
"""

CLIENT_ASYNC_OUT = """
started checkout-A2 run 01a26a45-9250-7d25-9ce6-f320c4fcd23c
receipt pay-jan-4500
result OrderResult[orderId=A2, paymentId=pay-jan-4500, status=PAID]
"""

CLI_START = """
$ temporal workflow start --type CheckoutWorkflow --task-queue checkout \\
      --workflow-id checkout-C1 \\
      --input '{"orderId":"C1","customer":"ewa","amountCents":2500}'
Running execution:
  WorkflowId  checkout-C1
  RunId       01a26a45-844d-7062-85b9-4f852bcbe53d
  Type        CheckoutWorkflow
  Namespace   default
  TaskQueue   checkout

$ temporal workflow result -w checkout-C1
Results:
  Status          COMPLETED
  Result          {"orderId":"C1","paymentId":"pay-ewa-2500","status":"PAID"}
  ResultEncoding  json/plain
"""

REUSE = """
$ temporal workflow list -q "WorkflowId='checkout-A1'"
   Status    WorkflowId         Type          StartTime
  Completed  checkout-A1  CheckoutWorkflow  9 seconds ago
  Completed  checkout-A1  CheckoutWorkflow  1 minute ago
"""

HISTORY = """
$ temporal workflow show -w checkout-A1
  ID  Type
   1  WorkflowExecutionStarted
   2  WorkflowTaskScheduled
   3  WorkflowTaskStarted
   4  WorkflowTaskCompleted
   5  ActivityTaskScheduled
   6  ActivityTaskStarted
   7  ActivityTaskCompleted
   8  WorkflowTaskScheduled
   9  WorkflowTaskStarted
  10  WorkflowTaskCompleted
  11  ActivityTaskScheduled
  12  ActivityTaskStarted
  13  ActivityTaskCompleted
  14  WorkflowTaskScheduled
  15  WorkflowTaskStarted
  16  WorkflowTaskCompleted
  17  WorkflowExecutionCompleted
"""

NT_CODE = """
// no ActivityOptions at all
private final PaymentActivities payments = Workflow.newActivityStub(PaymentActivities.class);
"""

NT_LOG = """
java.lang.RuntimeException: Failure processing workflow task.
    WorkflowId=checkout-NT, WorkflowType=CheckoutWorkflow, Attempt=2
...
java.lang.IllegalArgumentException: Both StartToCloseTimeout and ScheduleToCloseTimeout
    aren't specified for Charge activity. Please set at least one of the above through
    the ActivityStub or WorkflowImplementationOptions.

$ temporal workflow list -q "WorkflowId='checkout-NT'"
    Status    WorkflowId         Type          StartTime
  Running     checkout-NT  CheckoutWorkflow  3 seconds ago

$ temporal workflow show -w checkout-NT
   1  WorkflowExecutionStarted
   2  WorkflowTaskScheduled
   3  WorkflowTaskStarted
   4  WorkflowTaskFailed
"""
