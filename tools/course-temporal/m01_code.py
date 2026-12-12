import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


DIY = """
orders                 (id, status, next_step, retry_count, wake_up_at)
cron every minute:     SELECT * FROM orders WHERE wake_up_at < now() AND status = 'WAITING'
payment consumer:      on message -> UPDATE orders SET status = 'PAID' ... -> send to shipping queue
retry job:             SELECT * FROM orders WHERE status = 'PAYMENT_FAILED' AND retry_count < 5
dead letter handler:   ...
"""

WORKFLOW = """
public class OrderWorkflowImpl implements OrderWorkflow {

    private final OrderActivities activities = Workflow.newActivityStub(OrderActivities.class,
            ActivityOptions.newBuilder().setStartToCloseTimeout(Duration.ofSeconds(30)).build());

    @Override
    public String process(String orderId) {
        activities.charge(orderId);          // payment service, retried on failure
        activities.ship(orderId);            // warehouse
        Workflow.sleep(Duration.ofDays(3));  // three days, survives restarts and deployments
        activities.askForReview(orderId);    // e-mail
        return "done";
    }
}
"""

HISTORY = """
$ temporal workflow show -w order-1001
  ID  Type
   1  WorkflowExecutionStarted
   2  WorkflowTaskScheduled
   3  WorkflowTaskStarted
   4  WorkflowTaskCompleted
   5  ActivityTaskScheduled      charge
   6  ActivityTaskStarted
   7  ActivityTaskCompleted
   8  WorkflowTaskScheduled
  ...
  11  ActivityTaskScheduled      ship
  ...
  13  ActivityTaskCompleted
  ...
  17  TimerStarted               3 days
"""
