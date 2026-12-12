import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


IFACE = """
public record Expense(String id, String employee, int amount, int slaSeconds) {}
public record Status(String state, int amount, String decidedBy, List<String> log) {}

@WorkflowInterface
public interface ExpenseWorkflow {
    @WorkflowMethod String process(Expense e);

    @SignalMethod void approve(String by);
    @SignalMethod void reject(String by);

    @QueryMethod Status status();

    @UpdateMethod int changeAmount(int newAmount);
    @UpdateValidatorMethod(updateName = "changeAmount") void validateAmount(int newAmount);
}
"""

IMPL = """
public class ExpenseImpl implements ExpenseWorkflow {
    private String state = "WAITING";
    private int amount;
    private String decision, decidedBy;
    private final List<String> log = new ArrayList<>();

    public String process(Expense e) {
        amount = e.amount();
        boolean decided = Workflow.await(Duration.ofSeconds(e.slaSeconds()), () -> decision != null);
        if (!decided) {
            state = "ESCALATED";
            log.add("no decision after " + e.slaSeconds() + "s");
            notify.remind("manager-of-" + e.employee(), e.id());
            Workflow.await(() -> decision != null);           // now wait without a limit
        }
        if (decision.equals("REJECTED")) { state = "REJECTED"; return "rejected by " + decidedBy; }
        state = "PAYING";
        String t = notify.pay(e.employee(), amount);
        state = "PAID";
        return "paid " + amount + " (" + t + "), approved by " + decidedBy;
    }

    public void approve(String by) {
        if (decision == null) { decision = "APPROVED"; decidedBy = by; log.add("approved by " + by); }
    }
    public void reject(String by) {
        if (decision == null) { decision = "REJECTED"; decidedBy = by; log.add("rejected by " + by); }
    }
    public Status status() { return new Status(state, amount, decidedBy, log); }
    ...
}
"""

SIGNAL_RUN = """
$ temporal workflow start --type ExpenseWorkflow --task-queue msgs -w expense-17 \\
      --input '{"id":"E-17","employee":"jan","amount":420,"slaSeconds":600}'

$ temporal workflow signal -w expense-17 --name approve --input '"ewa"'
Signal workflow succeeded

$ temporal workflow result -w expense-17
  Result          "paid 450 (transfer-450), approved by ewa"
"""

BUFFERED = """
# no worker is running
$ temporal workflow start ... -w expense-19 --input '{..., "amount":90, "slaSeconds":5}'
$ temporal workflow signal -w expense-19 --name approve --input '"piotr"'
Signal workflow succeeded
$ temporal workflow show -w expense-19
   1  WorkflowExecutionStarted
   2  WorkflowTaskScheduled
   3  WorkflowExecutionSignaled

# 40 seconds later a worker starts
   4  WorkflowTaskStarted
   5  WorkflowTaskCompleted
   6  ActivityTaskScheduled       # Pay: the condition was already true, no timer at all
   ...
  12  WorkflowExecutionCompleted  "paid 90 (transfer-90), approved by piotr"
"""

SWS = """
// start the workflow if it does not run yet, and deliver the signal in one call
BatchRequest req = client.newSignalWithStartRequest();
req.add(wf::process, expense);
req.add(wf::approve, "ewa");
client.signalWithStart(req);
"""

SWS_CLI = """
$ temporal workflow signal-with-start --type ExpenseWorkflow --task-queue msgs \\
      --workflow-id expense-21 --input '{...}' \\
      --signal-name approve --signal-input '"ewa"'
"""

QUERY_RUN = """
$ temporal workflow query -w expense-17 --name status
  QueryResult  {"amount":420,"decidedBy":null,"log":null,"state":"WAITING"}

# after the workflow completed (a worker is running)
$ temporal workflow query -w expense-17 --name status
  QueryResult  {"amount":450,"decidedBy":"ewa",
                "log":["amount 420 -> 450","approved by ewa"],"state":"PAID"}

# expense-19, no worker running
$ temporal workflow query -w expense-19 --name status
Error: querying workflow failed: query timed out before a worker could process it
real    0m30.062s
"""

UPDATE = """
public void validateAmount(int n) {                       // runs before the update is accepted
    if (n <= 0) throw new IllegalArgumentException("amount must be positive");
    if (decision != null) throw new IllegalStateException("already decided");
}

public int changeAmount(int n) {                          // runs after acceptance, may call activities
    log.add("amount " + amount + " -> " + n);
    amount = n;
    return amount;
}
"""

UPDATE_RUN = """
$ temporal workflow update execute -w expense-17 --name changeAmount --input '-5'
Error: unable to update workflow: amount must be positive
       (type: java.lang.IllegalArgumentException, retryable: true)

$ temporal workflow update execute -w expense-17 --name changeAmount --input '450'
  Name      changeAmount
  UpdateID  d7bbd05a-b529-479a-b4b1-cc7557fb0e14
  Result    450

# after the workflow has completed
$ temporal workflow update execute -w expense-17 --name changeAmount --input '500'
Error: unable to update workflow: workflow execution already completed
"""

UPDATE_HIST = """
$ temporal workflow show -w expense-17
   1  WorkflowExecutionStarted
   2  WorkflowTaskScheduled
   3  WorkflowTaskStarted
   4  WorkflowTaskCompleted
   5  TimerStarted                       # the 600 s SLA
   6  WorkflowTaskScheduled
   7  WorkflowTaskStarted
   8  WorkflowTaskCompleted
   9  WorkflowExecutionUpdateAccepted    # 450; the rejected -5 left no trace
  10  WorkflowExecutionUpdateCompleted
  11  WorkflowExecutionSignaled          # approve "ewa"
  12  WorkflowTaskScheduled
  13  WorkflowTaskStarted
  14  WorkflowTaskCompleted
  15  TimerCanceled                      # the condition became true before the SLA
  16  ActivityTaskScheduled              # Pay
  ...
  22  WorkflowExecutionCompleted
"""

CART = """
@WorkflowInterface
public interface CartWorkflow {
    @WorkflowMethod List<String> run();
    @UpdateMethod int addItem(String sku);
    @SignalMethod void checkout();
}

public class CartImpl implements CartWorkflow {
    private final List<String> items = new ArrayList<>();
    private boolean done;

    public List<String> run() {
        Workflow.await(Duration.ofHours(1), () -> done);
        Workflow.await(Workflow::isEveryHandlerFinished);   // let running handlers finish
        return items;
    }
    public int addItem(String sku) { items.add(sku); return items.size(); }
    public void checkout() { done = true; }
}
"""

CART_CLIENT = """
for (String sku : List.of("book", "pen")) {
    CartWorkflow cart = client.newWorkflowStub(CartWorkflow.class, WorkflowOptions.newBuilder()
            .setTaskQueue("msgs")
            .setWorkflowId("cart-anna")
            .setWorkflowIdConflictPolicy(WorkflowIdConflictPolicy.WORKFLOW_ID_CONFLICT_POLICY_USE_EXISTING)
            .build());
    WithStartWorkflowOperation<List<String>> start = new WithStartWorkflowOperation<>(cart::run);
    int n = WorkflowClient.executeUpdateWithStart(cart::addItem, sku,
            UpdateOptions.<Integer>newBuilder().build(), start);
    System.out.println("CART added " + sku + ", items=" + n);
}
client.newWorkflowStub(CartWorkflow.class, "cart-anna").checkout();
"""

CART_RUN = """
CART added book, items=1
CART added pen, items=2
CART result [book, pen]

$ temporal workflow list -q "WorkflowId='cart-anna'"
   Status    WorkflowId      Type
  Completed  cart-anna   CartWorkflow          # one execution for both calls

$ temporal workflow show -w cart-anna
   1  WorkflowExecutionStarted
   ...
   5  WorkflowExecutionUpdateAccepted          # book, in the very first workflow task
   6  WorkflowExecutionUpdateCompleted
   7  TimerStarted
   ...
  11  WorkflowExecutionUpdateAccepted          # pen
  12  WorkflowExecutionUpdateCompleted
  13  WorkflowExecutionSignaled                # checkout
  ...
  18  WorkflowExecutionCompleted  ["book","pen"]
"""

ESCALATE = """
$ temporal workflow start ... -w expense-20 --input '{..., "amount":1200, "slaSeconds":5}'
# 9 seconds later
$ temporal workflow query -w expense-20 --name status
  QueryResult  {"amount":1200,"decidedBy":null,"log":["no decision after 5s"],"state":"ESCALATED"}
$ temporal workflow signal -w expense-20 --name reject --input '"cfo"'
$ temporal workflow result -w expense-20
  Result          "rejected by cfo"

# worker log
ACT remind manager-of-adam about E-20

$ temporal workflow show -w expense-20
   5  13:02:24  TimerStarted
   6  13:02:29  TimerFired                 # SLA of 5 s passed
  10  13:02:29  ActivityTaskScheduled      # Remind
  16  13:02:32  WorkflowExecutionSignaled  # reject "cfo"
  20  13:02:32  WorkflowExecutionCompleted
"""
