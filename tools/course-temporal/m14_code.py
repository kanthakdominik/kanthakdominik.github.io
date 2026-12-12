import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


SETUP = """
$ temporal operator namespace create --namespace payments
Namespace payments successfully registered.

$ temporal operator nexus endpoint create --name payments-endpoint \\
    --target-namespace payments --target-task-queue payments-nexus \\
    --description 'Charging cards for the shop. Operations: fraudScore (sync), charge (workflow).'
Endpoint payments-endpoint successfully created.

$ temporal operator nexus endpoint list
  ID                       13167091-cf16-4035-9604-2bb2e5a7a656
  Name                     payments-endpoint
  Target.Worker.Namespace  payments
  Target.Worker.TaskQueue  payments-nexus
  Description              Charging cards for the shop. Operations: fraudScore (sync), charge (workflow).
"""

CONTRACT = """
public record ChargeInput(String orderId, long amount) {}
public record ChargeResult(String paymentId, String status) {}

@Service                                         // io.nexusrpc.Service
public interface PaymentService {
    @Operation int fraudScore(ChargeInput in);          // short: answered synchronously
    @Operation ChargeResult charge(ChargeInput in);     // long: backed by a workflow
}
"""

HANDLER = """
@ServiceImpl(service = PaymentService.class)
public class PaymentServiceImpl {

    @OperationImpl
    public OperationHandler<ChargeInput, Integer> fraudScore() {
        return OperationHandler.sync((ctx, details, in) -> {
            if (in.amount() < 0) throw OperationException.failed("amount must not be negative");
            return in.amount() > 3000 ? 80 : 10;
        });
    }

    @OperationImpl
    public OperationHandler<ChargeInput, ChargeResult> charge() {
        return WorkflowRunOperation.fromWorkflowMethod((ctx, details, in) ->
                Nexus.getOperationContext().getWorkflowClient().newWorkflowStub(ChargeWorkflow.class,
                        WorkflowOptions.newBuilder()
                                .setWorkflowId("charge-" + in.orderId())   // business key
                                .build())::charge);
    }
}

// the payments team's ordinary workflow, invisible to the caller
public class ChargeWorkflowImpl implements ChargeWorkflow {
    private final Bank bank = Workflow.newActivityStub(Bank.class,
            ActivityOptions.newBuilder().setStartToCloseTimeout(Duration.ofSeconds(10)).build());
    public ChargeResult charge(ChargeInput in) {
        Workflow.sleep(Duration.ofSeconds(3));                    // e.g. waiting for 3-D Secure
        return new ChargeResult(bank.authorize(in.orderId(), in.amount()), "CAPTURED");
    }
}
"""

HANDLER_WORKER = """
WorkflowClient client = WorkflowClient.newInstance(service,
        WorkflowClientOptions.newBuilder().setNamespace("payments").build());
WorkerFactory factory = WorkerFactory.newInstance(client);
Worker worker = factory.newWorker("payments-nexus");          // the endpoint's target queue
worker.registerWorkflowImplementationTypes(ChargeWorkflowImpl.class);
worker.registerActivitiesImplementations(new BankImpl());
worker.registerNexusServiceImplementation(new PaymentServiceImpl());
factory.start();
"""

CALLER = """
public class OrderWorkflowImpl implements OrderWorkflow {
    private final PaymentService payments = Workflow.newNexusServiceStub(PaymentService.class,
            NexusServiceOptions.newBuilder()
                    .setEndpoint("payments-endpoint")             // the only address the caller knows
                    .setOperationOptions(NexusOperationOptions.newBuilder()
                            .setScheduleToCloseTimeout(Duration.ofMinutes(10)).build())
                    .build());

    public String process(String orderId, long amount) {
        ChargeInput in = new ChargeInput(orderId, amount);
        int score = payments.fraudScore(in);                       // blocks like an activity
        if (score > 50) return "review " + orderId + " (score " + score + ")";

        NexusOperationHandle<ChargeResult> h = Workflow.startNexusOperation(payments::charge, in);
        h.getExecution().get();                                    // the operation has started
        try {
            ChargeResult r = h.getResult().get();                  // ...and now it has finished
            return "order " + orderId + " paid: " + r.paymentId() + " " + r.status();
        } catch (NexusOperationFailure e) {
            return "order " + orderId + " failed: " + e.getCause();
        }
    }
}
"""

RUNS = """
order 4001 paid: pay-4001 CAPTURED  (5030 ms)
review 4002 (score 80)  (542 ms)
order 4003 failed: io.temporal.failure.ActivityFailure: Activity with activityType='Authorize' failed:
    'Activity task failed'. ... retryState=RETRY_STATE_NON_RETRYABLE_FAILURE  (3584 ms)
"""

HIST = """
$ temporal workflow show -w order-4001
    5  2026-12-12T13:46:34Z  NexusOperationScheduled      fraudScore
    6  2026-12-12T13:46:35Z  NexusOperationCompleted      result 10
   10  2026-12-12T13:46:35Z  NexusOperationScheduled      charge
   11  2026-12-12T13:46:35Z  NexusOperationStarted        operationToken eyJ0IjoxLCJucyI6InBheW1lbnRzIiwid2lkIjoiY2hhcmdlLTQwMDEifQ
   15  2026-12-12T13:46:38Z  NexusOperationCompleted      {"paymentId":"pay-4001","status":"CAPTURED"}
   19  2026-12-12T13:46:38Z  WorkflowExecutionCompleted

$ echo eyJ0IjoxLCJucyI6InBheW1lbnRzIiwid2lkIjoiY2hhcmdlLTQwMDEifQ== | base64 -d
{"t":1,"ns":"payments","wid":"charge-4001"}
"""

CALLBACK = """
$ temporal workflow describe -w charge-4001 --namespace payments
  Type                  ChargeWorkflow
  Namespace             payments
  TaskQueue             payments-nexus
Callbacks: 1
  URL                      temporal://system
  Links                    [temporal:///namespaces/default/workflows/order-4001/01a26a81-.../history
                            ?eventID=10&eventType=NexusOperationScheduled&referenceType=EventReference]
  Trigger                  WorkflowClosed
  State                    Succeeded
  Attempt                  1
Results:
  Status          COMPLETED
  Result          {"paymentId":"pay-4001","status":"CAPTURED"}
"""

DOWN = """
$ temporal workflow describe -w order-4006        # payments worker stopped
Pending Nexus Operations: 1
  Endpoint                 payments-endpoint
  Service                  PaymentService
  Operation                fraudScore
  State                    Scheduled
  Attempt                  2
  ScheduleToCloseTimeout   10m 0s
  LastAttemptFailure       {"message":"upstream timeout","nexusHandlerFailureInfo":{"type":"UPSTREAM_TIMEOUT"}}

# payments worker started again
    5  2026-12-12T13:47:38Z  NexusOperationScheduled
    6  2026-12-12T13:48:09Z  NexusOperationCompleted
   ...
  Result          "order 4006 paid: pay-4006 CAPTURED"
"""

CHAINS = """
order-4003 (charge, card blocked in the bank activity)
  nexus operation completed unsuccessfully   NexusOperationFailure
    Activity task failed                     ActivityFailure
      card blocked                           ApplicationFailure type=CardBlocked

order-4005 (fraudScore, amount -5)
  nexus operation completed unsuccessfully   NexusOperationFailure
    amount must not be negative              ApplicationFailure type=OperationError
  -> not caught in the workflow: WorkflowExecutionFailed
"""

CANCEL = """
$ temporal workflow cancel -w order-4007          # the charge workflow sleeps for 60 s

order-4007 (namespace default)
   11  NexusOperationStarted
   15  WorkflowExecutionCancelRequested
   19  NexusOperationCancelRequested
   20  NexusOperationCancelRequestCompleted
   24  NexusOperationCanceled
   28  WorkflowExecutionCanceled

charge-4007 (namespace payments)
    5  TimerStarted
    6  WorkflowExecutionCancelRequested
   10  TimerCanceled
   11  WorkflowExecutionCanceled
"""
