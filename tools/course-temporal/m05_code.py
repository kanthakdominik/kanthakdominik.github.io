import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


V1 = """
public class ReportV1 implements ReportWorkflow {
    private static final Logger log = Workflow.getLogger(ReportV1.class);

    public String build(String name) {
        Steps s = Workflow.newActivityStub(Steps.class,
                ActivityOptions.newBuilder().setStartToCloseTimeout(Duration.ofSeconds(10)).build());

        String token = UUID.randomUUID().toString().substring(0, 8);       // wrong
        String safe  = Workflow.randomUUID().toString().substring(0, 8);   // right
        System.out.println("WF start replaying=" + Workflow.isReplaying()
                + " token=" + token + " safe=" + safe);
        log.info("WF logger: start " + name);

        String data = s.fetch(name);
        Workflow.sleep(Duration.ofSeconds(8));
        System.out.println("WF after sleep replaying=" + Workflow.isReplaying()
                + " token=" + token + " safe=" + safe);
        return s.render(data, token);
    }
}
"""

RUN1 = """
# worker 1: started the workflow, ran fetch, went into the 8 s sleep and was killed
WF start replaying=false token=4f2b3eca safe=43631bec
[workflow-method-r4-01a26a4c-...] INFO m05.Replay$ReportV1 - WF logger: start q4
ACT fetch q4
"""

RUN2 = """
# worker 2: a new process, empty cache; the timer fired, so it gets the whole history
WF start replaying=true token=f905e93a safe=43631bec
WF after sleep replaying=false token=f905e93a safe=43631bec
ACT render token=f905e93a
"""

STICKY = """
11  TimerStarted
12  TimerFired
13  WorkflowTaskScheduled   taskQueue 18961@vm:c6ea5b8c-...  kind STICKY  (normalName reports)
14  WorkflowTaskTimedOut    timeoutType SCHEDULE_TO_START
15  WorkflowTaskScheduled   taskQueue reports  kind NORMAL
16  WorkflowTaskStarted
17  WorkflowTaskCompleted
18  ActivityTaskScheduled   Render
"""

V2 = """
public String build(String name) {          // V2: someone added an audit step at the beginning
    Steps s = stub();
    String token = UUID.randomUUID().toString().substring(0, 8);
    String safe  = Workflow.randomUUID().toString().substring(0, 8);
    s.audit(name);                           // new
    String data = s.fetch(name);
    Workflow.sleep(Duration.ofSeconds(8));
    return s.render(data, "x");
}
"""

NDE = """
java.lang.RuntimeException: Failure processing workflow task. WorkflowId=r3, ..., Attempt=2
Caused by: io.temporal.worker.NonDeterministicException: [TMPRL1100] Failure handling event 5
  of type 'EVENT_TYPE_ACTIVITY_TASK_SCHEDULED' during replay. [TMPRL1100] Command
  COMMAND_TYPE_SCHEDULE_ACTIVITY_TASK doesn't match event EVENT_TYPE_ACTIVITY_TASK_SCHEDULED
  with EventId=5 on check activityType with an expected value 'name: "Audit"'
  and an actual value 'name: "Fetch"'.
"""

NDE_HIST = """
$ temporal workflow show -w r3
   ...
  11  TimerStarted
  12  TimerFired
  13  WorkflowTaskScheduled
  14  WorkflowTaskTimedOut
  15  WorkflowTaskScheduled
  16  WorkflowTaskStarted
  17  WorkflowTaskFailed          # the workflow is still Running
"""

BLOCK = """
public String build(String name) {
    try { Thread.sleep(2000); } catch (InterruptedException e) { }   // blocks the workflow thread
    return "done";
}
"""

BLOCK_LOG = """
java.lang.RuntimeException: Failure processing workflow task. WorkflowId=b1, ..., Attempt=2
...
Caused by: io.temporal.internal.sync.PotentialDeadlockException: [TMPRL1101] Potential deadlock
  detected. Workflow thread "workflow-method-b1-01a26a4b-..." didn't yield control for over 1s.

$ temporal workflow show -w b1
   1  WorkflowExecutionStarted
   2  WorkflowTaskScheduled
   3  WorkflowTaskStarted
   4  WorkflowTaskFailed
"""

SIDE = """
// a value from outside that may differ on every run: computed once, then read from history
String region = Workflow.sideEffect(String.class, () -> System.getenv("REGION"));

// a value that may change while the workflow runs: a marker is written only when it changes
int limit = Workflow.mutableSideEffect("limit", Integer.class,
        (oldV, newV) -> !oldV.equals(newV), () -> config.currentLimit());
"""
