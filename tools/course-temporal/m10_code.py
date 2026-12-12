import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


APP_FAIL = """
public String run(String mode) {
    if (mode.equals("app"))
        throw ApplicationFailure.newFailure("invoice total is negative", "InvalidInvoice");
    ...
}

// client
try {
    p.run("app");
} catch (WorkflowFailedException e) {
    System.out.println(e.getClass().getSimpleName() + ": " + e.getMessage());
    for (Throwable c = e.getCause(); c != null; c = c.getCause())
        System.out.println("  cause " + c.getClass().getSimpleName() + ": " + c.getMessage());
}
"""

APP_FAIL_OUT = """
WorkflowFailedException: Workflow execution {workflowId='inv-1', runId='', workflowType='Plain'} failed.
  Metadata: {closeEventType='EVENT_TYPE_WORKFLOW_EXECUTION_FAILED',
             retryState='RETRY_STATE_RETRY_POLICY_NOT_SET', workflowTaskCompletedEventId=4'}
  cause ApplicationFailure: message='invoice total is negative', type='InvalidInvoice', nonRetryable=false

$ temporal workflow list -q "WorkflowId='inv-1'"
  Status  WorkflowId  Type
  Failed  inv-1       Plain
"""

NPE = """
if (mode.equals("npe")) { String s = null; return s.trim(); }      // a bug in workflow code

# default worker
$ temporal workflow list -q "WorkflowId='npe-1'"
  Running  npe-1  Plain
   4  WorkflowTaskFailed                    # retried until a fix is deployed

# worker registered with
WorkflowImplementationOptions.newBuilder()
        .setFailWorkflowExceptionTypes(NullPointerException.class)
        .build();

$ temporal workflow list -q "WorkflowId='npe-2'"
  Failed  npe-2  Plain
WorkflowExecutionFailed  Cannot invoke "String.trim()" because "s" is null
                         {'type': 'java.lang.NullPointerException'}
"""

SAGA = """
public String book(Trip t) {
    Saga saga = new Saga(new Saga.Options.Builder().setParallelCompensation(false).build());
    try {
        String flight = b.bookFlight(t.id());
        saga.addCompensation(b::cancelFlight, flight);

        String hotel = b.bookHotel(t.id(), t.hotelNights());
        saga.addCompensation(b::cancelHotel, hotel);

        String car = b.bookCar(t.id(), t.carAvailable());
        saga.addCompensation(b::cancelCar, car);

        return "booked " + flight + " " + hotel + " " + car;
    } catch (ActivityFailure e) {
        Workflow.newDetachedCancellationScope(saga::compensate).run();
        throw ApplicationFailure.newFailureWithCause(
                "trip " + t.id() + " not booked", "TripFailed", e.getCause());
    } catch (CanceledFailure e) {
        Workflow.newDetachedCancellationScope(saga::compensate).run();
        throw e;
    }
}
"""

SAGA_RUN = """
# worker log, trip-1 (carAvailable = false)
ACT bookFlight T1
ACT bookHotel T1 nights=3
ACT bookCar T1
ACT cancelHotel HT-T1
ACT cancelFlight FL-T1

$ temporal workflow show -w trip-1
   5  ActivityTaskScheduled  BookFlight
  11  ActivityTaskScheduled  BookHotel
  17  ActivityTaskScheduled  BookCar
  19  ActivityTaskFailed
  23  ActivityTaskScheduled  CancelHotel
  29  ActivityTaskScheduled  CancelFlight
  35  WorkflowExecutionFailed  trip T1 not booked | type=TripFailed
                               | cause=no cars left (NoCarAvailable)
"""

CANCEL_RUN = """
$ temporal workflow start --type TripWf ... -w trip-2 --input '{"id":"T2","customer":"slow",...}'
$ temporal workflow cancel -w trip-2              # while the workflow waits 30 s before the car
Canceled workflow

$ temporal workflow show -w trip-2
  17  TimerStarted
  18  WorkflowExecutionCancelRequested
  ...
  22  TimerCanceled                    # Workflow.sleep threw CanceledFailure
  23  ActivityTaskScheduled            # CancelHotel, in the detached scope
  29  ActivityTaskScheduled            # CancelFlight
  35  WorkflowExecutionCanceled

# worker log
ACT bookFlight T2
ACT bookHotel T2 nights=2
ACT cancelHotel HT-T2
ACT cancelFlight FL-T2
"""

RESET_RUN = """
# trip-3: 20 hotel nights, the hotel activity allows at most 14 (non-retryable)
$ temporal workflow execute --type TripWf ... -w trip-3 --input '{..., "hotelNights":20}'
  Status   FAILED
ACT bookFlight T3
ACT bookHotel T3 nights=20
ACT cancelFlight FL-T3

# the activity is fixed and redeployed, then:
$ temporal workflow reset -w trip-3 --type FirstWorkflowTask --reason "hotel limit raised to 30 nights"
Resetting workflow trip-3 to event ID 4

$ temporal workflow list -q "WorkflowId='trip-3'"
   Status    WorkflowId   Type
  Completed  trip-3      TripWf
  Failed     trip-3      TripWf

ACT bookFlight T3
ACT bookHotel T3 nights=20
ACT bookCar T3
  Result          "booked FL-T3 HT-T3 CR-T3"

# the new run
   1  WorkflowExecutionStarted
   2  WorkflowTaskScheduled
   3  WorkflowTaskStarted
   4  WorkflowTaskFailed     cause=WORKFLOW_TASK_FAILED_CAUSE_RESET_WORKFLOW  baseRunId=01a26a69-...
   5  WorkflowTaskScheduled
"""
