import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


TIMERS = """
Workflow.sleep(Duration.ofDays(30));                       // blocks this workflow thread, durably

Promise<Void> deadline = Workflow.newTimer(Duration.ofHours(48));   // does not block
// ... do other things, then
deadline.get();

boolean paid = Workflow.await(Duration.ofDays(3), () -> payment != null);   // timer + condition

long now = Workflow.currentTimeMillis();                   // never System.currentTimeMillis()
"""

RACE = """
public String run(int activitySeconds) {
    Promise<String>[] quote = new Promise[1];
    CancellationScope scope = Workflow.newCancellationScope(() -> {
        quote[0] = Async.function(q::slowQuote, activitySeconds);   // start, do not wait
    });
    scope.run();

    Promise<Void> deadline = Workflow.newTimer(Duration.ofSeconds(4));
    Promise.anyOf(quote[0], deadline).get();                        // whichever comes first

    if (quote[0].isCompleted()) return "got " + quote[0].get();
    scope.cancel();                                                 // cancel the activity
    try { quote[0].get(); } catch (ActivityFailure e) {
        return "deadline passed, activity " + e.getCause().getClass().getSimpleName();
    }
    return "unexpected";
}

// activity options
ActivityOptions.newBuilder()
        .setStartToCloseTimeout(Duration.ofSeconds(30))
        .setHeartbeatTimeout(Duration.ofSeconds(3))
        .setCancellationType(ActivityCancellationType.WAIT_CANCELLATION_COMPLETED)
        .build();
"""

RACE_RUN = """
RESULT got quote after 2s                                   # quote-fast: activity takes 2 s
RESULT deadline passed, activity CanceledFailure            # quote-slow: activity would take 8 s

# worker log for quote-slow
ACT quote second 1
...
ACT quote second 5
ACT quote: cancellation received, cleaning up

$ temporal workflow show -w quote-slow
   5  13:06:32  ActivityTaskScheduled
   6  13:06:32  TimerStarted
   7  13:06:36  TimerFired
   8  13:06:36  WorkflowTaskScheduled
   9  13:06:36  WorkflowTaskStarted
  10  13:06:36  WorkflowTaskCompleted
  11  13:06:36  ActivityTaskCancelRequested
  12  13:06:32  ActivityTaskStarted          # written only now, with the original time
  13  13:06:38  ActivityTaskCanceled
  ...
  17  13:06:38  WorkflowExecutionCompleted
"""

WF_TIMEOUT = """
$ temporal workflow start --type ReportWf --task-queue time -w report-timeout \\
      --input 20 --execution-timeout 5s
$ temporal workflow show -w report-timeout
   5  13:07:50  TimerStarted
   6  13:07:55  WorkflowExecutionTimedOut
$ temporal workflow list -q "WorkflowId='report-timeout'"
   Status     WorkflowId      Type
  TimedOut  report-timeout  ReportWf
"""

SCHED_CLI = """
$ temporal schedule create --schedule-id daily-report \\
      --interval 10s --overlap-policy Skip \\
      --workflow-id report --type ReportWf --task-queue time --input 25

$ temporal schedule describe --schedule-id daily-report
  ScheduleId        daily-report
  Spec              [{"every":"10s"}]
  OverlapPolicy     Skip
  CatchupWindow     365d 0h 0m 0s
  Paused            false
  NextRunTime       4 seconds from now
  LastRunTime       5 seconds ago
  RunningWorkflows  [report-2026-12-12T13:07:30Z]
  ActionCounts      {"Total":2,"MissedCatchupWindow":0,"SkippedOverlap":2}

$ temporal workflow list -q "TemporalScheduledById='daily-report'"
   Status            WorkflowId             Type
  Running    report-2026-12-12T13:07:30Z  ReportWf
  Completed  report-2026-12-12T13:07:00Z  ReportWf
"""

SCHED_JAVA = """
ScheduleClient schedules = ScheduleClient.newInstance(service);

Schedule schedule = Schedule.newBuilder()
        .setAction(ScheduleActionStartWorkflow.newBuilder()
                .setWorkflowType(ReportWf.class)
                .setArguments(5)
                .setOptions(WorkflowOptions.newBuilder()
                        .setWorkflowId("nightly-report")
                        .setTaskQueue("time")
                        .build())
                .build())
        .setSpec(ScheduleSpec.newBuilder()
                .setCronExpressions(List.of("30 2 * * MON-FRI"))
                .setTimeZoneName("Europe/Warsaw")
                .build())
        .setPolicy(SchedulePolicy.newBuilder()
                .setOverlap(ScheduleOverlapPolicy.SCHEDULE_OVERLAP_POLICY_SKIP)
                .setCatchupWindow(Duration.ofHours(6))
                .build())
        .build();

ScheduleHandle h = schedules.createSchedule("nightly-report", schedule,
        ScheduleOptions.newBuilder().build());
System.out.println("next " + h.describe().getInfo().getNextActionTimes().subList(0, 3));
"""

SCHED_JAVA_OUT = """
next [2026-12-14T01:30:00Z, 2026-12-15T01:30:00Z, 2026-12-16T01:30:00Z]
"""

SCHED_OPS = """
$ temporal schedule toggle --schedule-id daily-report --pause --reason "maintenance"
$ temporal schedule describe --schedule-id daily-report
  Notes             maintenance
  Paused            true

$ temporal schedule trigger --schedule-id daily-report --overlap-policy AllowAll
Trigger request sent

$ temporal schedule backfill --schedule-id daily-report \\
      --start-time 2026-12-12T13:04:00Z --end-time 2026-12-12T13:05:00Z --overlap-policy AllowAll
Backfill request sent

$ temporal workflow list -q "TemporalScheduledById='daily-report'"
   Status            WorkflowId             Type
  Running    report-2026-12-12T13:05:00Z  ReportWf     # backfill: 7 runs, 13:04:00 to 13:05:00
  Running    report-2026-12-12T13:04:50Z  ReportWf
  ...
  Running    report-2026-12-12T13:04:00Z  ReportWf
  Running    report-2026-12-12T13:07:41Z  ReportWf     # trigger, despite the pause
  Running    report-2026-12-12T13:07:30Z  ReportWf
  Completed  report-2026-12-12T13:07:00Z  ReportWf

$ temporal schedule delete --schedule-id daily-report
Schedule deleted
"""
