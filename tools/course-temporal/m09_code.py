import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


CHILD = """
@WorkflowInterface public interface Shipment { @WorkflowMethod String ship(String orderId); }

public class BatchImpl implements Batch {
    public List<String> run(List<String> orders) {
        List<Promise<String>> results = new ArrayList<>();
        for (String o : orders) {
            Shipment child = Workflow.newChildWorkflowStub(Shipment.class,
                    ChildWorkflowOptions.newBuilder()
                            .setWorkflowId("ship-" + o)              // business id, like any workflow
                            .build());
            results.add(Async.function(child::ship, o));             // start all, wait later
        }
        List<String> out = new ArrayList<>();
        for (Promise<String> p : results) out.add(p.get());
        return out;
    }
}

// in the child
return "shipped " + orderId + " by " + Workflow.getInfo().getWorkflowId()
        + " parent=" + Workflow.getInfo().getParentWorkflowId().orElse("-");
"""

CHILD_RUN = """
$ temporal workflow execute --type Batch --task-queue kids -w batch-1 --input '["A1","A2","A3"]'
  RunTime         2.77s
  Result          ["shipped A1 by ship-A1 parent=batch-1",
                   "shipped A2 by ship-A2 parent=batch-1",
                   "shipped A3 by ship-A3 parent=batch-1"]

$ temporal workflow show -w batch-1
   4  WorkflowTaskCompleted
   5  StartChildWorkflowExecutionInitiated      # ship-A1
   6  StartChildWorkflowExecutionInitiated      # ship-A2
   7  StartChildWorkflowExecutionInitiated      # ship-A3
   8  ChildWorkflowExecutionStarted
   9  WorkflowTaskScheduled
  10  ChildWorkflowExecutionStarted
  11  ChildWorkflowExecutionStarted
  ...
  14  ChildWorkflowExecutionCompleted
  16  ChildWorkflowExecutionCompleted
  17  ChildWorkflowExecutionCompleted
  ...
  20  WorkflowExecutionCompleted
"""

CLOSE = """
.setParentClosePolicy(o.startsWith("keep")
        ? ParentClosePolicy.PARENT_CLOSE_POLICY_ABANDON
        : ParentClosePolicy.PARENT_CLOSE_POLICY_TERMINATE)     // TERMINATE is the default
"""

CLOSE_RUN = """
$ temporal workflow start --type Batch --task-queue kids -w batch-2 --input '["B-slow","keep-slow"]'
$ temporal workflow terminate -w batch-2 --reason "operator test"

$ temporal workflow list -q "WorkflowId STARTS_WITH 'ship-B' OR WorkflowId STARTS_WITH 'ship-keep' OR WorkflowId='batch-2'"
    Status      WorkflowId      Type
  Running     ship-keep-slow  Shipment        # ABANDON: lives on
  Terminated  ship-B-slow     Shipment        # TERMINATE: ended with the parent
  Terminated  batch-2         Batch

# last event of ship-B-slow
WorkflowExecutionTerminated  {"reason": "by parent close policy", "identity": "history-service"}
"""

CAN = """
public record Sub(String customer, int month, int totalBilled) {}

public class SubscriptionImpl implements Subscription {
    private boolean cancelled;

    public String run(Sub s) {
        int month = s.month(), total = s.totalBilled();
        for (int i = 0; i < 3; i++) {                          // 3 "months" per run (1 s each here)
            if (Workflow.await(Duration.ofSeconds(1), () -> cancelled))
                return "cancelled after " + month + " months, billed " + total;
            month++; total += 30;
        }
        Workflow.continueAsNew(new Sub(s.customer(), month, total));   // never returns
        return "unreachable";
    }
    public void cancel() { cancelled = true; }
}
"""

CAN_RUN = """
# worker log
WF run 01a26a62 months=3 history=18 -> continueAsNew
WF run a8a9ba85 months=6 history=18 -> continueAsNew

$ temporal workflow signal -w sub-anna --name cancel
$ temporal workflow result -w sub-anna
  Result          "cancelled after 7 months, billed 210"

$ temporal workflow list -q "WorkflowId='sub-anna'"
      Status      WorkflowId      Type
  Completed       sub-anna    Subscription
  ContinuedAsNew  sub-anna    Subscription
  ContinuedAsNew  sub-anna    Subscription

# first run: 20 events, the last one
  20  WorkflowExecutionContinuedAsNew
# last run, event 1
   1  WorkflowExecutionStarted   continuedExecutionRunId=a8a9ba85-...  initiator=CONTINUE_AS_NEW_INITIATOR_WORKFLOW
"""

LOOPER = """
public String run(boolean honour) {
    for (int i = 0; ; i++) {
        Workflow.sleep(Duration.ofMillis(1));
        WorkflowInfo info = Workflow.getInfo();
        if (info.isContinueAsNewSuggested()) {
            System.out.println("WF suggested at iteration " + i + " history=" + info.getHistoryLength()
                    + " bytes=" + info.getHistorySize() + " honour=" + honour);
            if (honour) return "stopped at " + info.getHistoryLength();   // real code: continueAsNew
        }
    }
}
"""

LIMIT_SERVER = """
# a second dev server with lowered limits (defaults: 4096 / 10240 / 51200 events)
$ docker run -d --name tlim -p 7234:7233 temporalio/temporal:latest server start-dev --ip 0.0.0.0 --headless \\
      --dynamic-config-value limit.historyCount.suggestContinueAsNew=100 \\
      --dynamic-config-value limit.historyCount.warn=150 \\
      --dynamic-config-value limit.historyCount.error=200
"""

LIMIT_RUN = """
# loop-ok (honour = true)
WF suggested at iteration 19 history=103 bytes=7765 honour=true
  Result          "stopped at 103"

# loop-bad (honour = false): the suggestion is ignored
WF suggested at iteration 38 history=200 bytes=14674 honour=false

$ temporal workflow show --address localhost:7234 -w loop-bad
  200  WorkflowTaskStarted          suggestContinueAsNew=true
                                    reasons=[SUGGEST_CONTINUE_AS_NEW_REASON_TOO_MANY_HISTORY_EVENTS]
  201  WorkflowTaskFailed           cause=WORKFLOW_TASK_FAILED_CAUSE_FORCE_CLOSE_COMMAND
  202  WorkflowExecutionTerminated  reason="Workflow history count exceeds limit."
"""

BLOB = """
public String blob(int mb) { return "x".repeat(mb * 1024 * 1024); }   // activity returns 3 MB

# worker log
ERROR io.temporal.internal.payload.limits.PayloadLimitValidator - [TMPRL1103] Attempted to upload
  payloads with size that exceeded the error limit. (size=3145764, limit=2097152, path=result)

$ temporal workflow show -w big-3mb
   7  ActivityTaskFailed        type=PayloadsTooLarge  retryState=RETRY_STATE_MAXIMUM_ATTEMPTS_REACHED
  11  WorkflowExecutionFailed   cause: [TMPRL1103] ... PayloadsTooLarge
"""
