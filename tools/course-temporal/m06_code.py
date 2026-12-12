import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


OPTS = """
Payments p = Workflow.newActivityStub(Payments.class, ActivityOptions.newBuilder()
        .setStartToCloseTimeout(Duration.ofSeconds(5))          // one attempt
        .setScheduleToCloseTimeout(Duration.ofMinutes(10))      // all attempts together (optional)
        .setRetryOptions(RetryOptions.newBuilder()
                .setInitialInterval(Duration.ofSeconds(2))
                .setBackoffCoefficient(2)
                .setMaximumAttempts(3)
                .build())
        .build());
"""

FLAKY = """
public String reserve(String order) {
    ActivityInfo i = Activity.getExecutionContext().getInfo();
    System.out.println("ACT reserve attempt=" + i.getAttempt()
            + " key=" + i.getWorkflowId() + "/" + i.getActivityId());
    if (i.getAttempt() < 3) throw new IllegalStateException("payment gateway 503");
    return "res-" + order;
}
"""

PENDING = """
$ temporal workflow describe -w retry-A7
Pending Activities: 1
  ActivityId          5e24ac1a-aeeb-3b38-82de-d973918137b7
  Type                Reserve
  State               Scheduled
  Attempt             2
  MaximumAttempts     3
  ScheduledTime       1 second from now
  LastFailure         {"message":"payment gateway 503", ...,
                       "applicationFailureInfo":{"type":"java.lang.IllegalStateException"}}
  LastWorkerIdentity  19539@vm
"""

RETRY_LOG = """
ACT reserve attempt=1 key=retry-A7/5e24ac1a-aeeb-3b38-82de-d973918137b7
ACT reserve attempt=2 key=retry-A7/5e24ac1a-aeeb-3b38-82de-d973918137b7
ACT reserve attempt=3 key=retry-A7/5e24ac1a-aeeb-3b38-82de-d973918137b7
"""

RETRY_HIST = """
 5  12:53:23  ActivityTaskScheduled   Reserve
 6  12:53:29  ActivityTaskStarted     attempt=3  lastFailure="payment gateway 503"
 7  12:53:29  ActivityTaskCompleted
"""

NONRETRY = """
// in the activity: a business error that no retry will fix
public String charge(String order) {
    throw ApplicationFailure.newNonRetryableFailure("card declined", "CardDeclined");
}

// or, without touching the activity: in the retry policy on the workflow side
RetryOptions.newBuilder().setDoNotRetry("CardDeclined", "java.lang.IllegalArgumentException")
"""

CATCH = """
try {
    p.charge(order);
} catch (ActivityFailure e) {                       // always ActivityFailure on the workflow side
    ApplicationFailure c = (ApplicationFailure) e.getCause();
    log.info(c.getType() + ": " + c.getOriginalMessage() + " nonRetryable=" + c.isNonRetryable());
    // compensate, pick another payment method, or rethrow
}
"""

CATCH_OUT = """
ACT charge attempt=1
ACT refundLegacy attempt=1
ACT refundLegacy attempt=2
ACT refundLegacy attempt=3

ActivityFailure <- CardDeclined: card declined nonRetryable=true
ActivityFailure <- java.lang.IllegalStateException: legacy system down nonRetryable=false

13  ActivityTaskFailed  Charge        retryState=RETRY_STATE_NON_RETRYABLE_FAILURE
19  ActivityTaskFailed  RefundLegacy  retryState=RETRY_STATE_MAXIMUM_ATTEMPTS_REACHED
"""

HB = """
public int importRows(int total) {
    ActivityExecutionContext ctx = Activity.getExecutionContext();
    int start = ctx.getHeartbeatDetails(Integer.class).orElse(0);   // progress of the previous attempt
    System.out.println("ACT import attempt=" + ctx.getInfo().getAttempt()
            + " resume from row " + (start + 1));
    for (int row = start + 1; row <= total; row++) {
        importOne(row);                                              // about 1 s per row
        System.out.println("ACT import row " + row);
        ctx.heartbeat(row);                                          // "I am alive, done up to row"
    }
    return total;
}

// in the workflow
ActivityOptions.newBuilder()
        .setStartToCloseTimeout(Duration.ofMinutes(2))
        .setHeartbeatTimeout(Duration.ofSeconds(3))
        .build();
"""

HB_RUN = """
# worker 1, killed after about 3 seconds
ACT import attempt=1 resume from row 1
ACT import row 1
ACT import row 2
ACT import row 3

$ temporal workflow describe -w hb-2          # a moment later
  State                 Scheduled
  Attempt               2
  LastFailure           {"message":"activity Heartbeat timeout","source":"Server",
                         "timeoutFailureInfo":{"timeoutType":"TIMEOUT_TYPE_HEARTBEAT"}}
  LastHeartbeatDetails  [1]

# worker 2
ACT import attempt=2 resume from row 2
ACT import row 2
ACT import row 3
...
ACT import row 10
"""

ASYNC = """
public String approve(String order) {
    ActivityExecutionContext ctx = Activity.getExecutionContext();
    byte[] token = ctx.getTaskToken();
    approvals.save(order, token);         // e.g. a database row, a message to another system
    ctx.doNotCompleteOnReturn();          // returning does NOT complete the activity
    return null;
}

// anywhere else, even days later, in another application
ActivityCompletionClient completion = client.newActivityCompletionClient();
completion.complete(token, "approved by manager");
// or: completion.completeExceptionally(token, new RuntimeException("rejected"));
//     completion.heartbeat(token, details);
"""

ASYNC_RUN = """
ACT approve: token saved (149 bytes), returning without result

$ temporal workflow describe -w approve-A8
  Type                Approve
  State               Started
  Attempt             1
                                         # ...completion.complete(token, ...) from another process
$ temporal workflow result -w approve-A8
  Result          "approval: approved by manager"

# without the token: workflow id + activity id, here from the CLI
$ temporal activity complete -w approve-A9 \\
      --activity-id a29221f8-b91c-3077-a4a8-3e3ed23e5f20 --result '"approved in CLI"'
$ temporal workflow result -w approve-A9
  Result          "approval: approved in CLI"
"""

LOCAL = """
Payments p = Workflow.newLocalActivityStub(Payments.class, LocalActivityOptions.newBuilder()
        .setStartToCloseTimeout(Duration.ofSeconds(2))
        .build());
String price = p.price(sku);
"""

LOCAL_HIST = """
$ temporal workflow show -w local-1
   1  WorkflowExecutionStarted
   2  WorkflowTaskScheduled
   3  WorkflowTaskStarted
   4  WorkflowTaskCompleted
   5  MarkerRecorded              # name LocalActivity: activityId, input, result, type, time
   6  WorkflowExecutionCompleted
"""
