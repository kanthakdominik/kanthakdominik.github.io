import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


SA = """
@ActivityInterface
public interface Reports {
    String generate(String customer, Integer month);   // Integer, not int: see the note below
}

ActivityClient activities = ActivityClient.newInstance(service);   // next to WorkflowClient

StartActivityOptions options = StartActivityOptions.newBuilder()
        .setId("report-acme-11")                          // the activity's own id, like a workflow id
        .setTaskQueue("reports")
        .setStartToCloseTimeout(Duration.ofSeconds(10))
        .setRetryOptions(RetryOptions.newBuilder().setInitialInterval(Duration.ofSeconds(1)).build())
        .build();

String r = activities.execute(Reports.class, Reports::generate, options, "acme", 11);   // waits
ActivityHandle<String> h = activities.start(Reports.class, Reports::generate, options, "acme", 11);
"""

SA_OUT = """
report-acme-2026-11 (attempt 1, workflowId=null)  (445 ms)
report-flaky-2026-11 (attempt 3, workflowId=null)  (3434 ms)
"""

SA_DESC = """
$ temporal activity describe --activity-id report-flaky-11
Activity Execution Info:
  ActivityId               report-flaky-11
  Type                     Generate
  Status                   Completed
  TaskQueue                reports
  StartToCloseTimeout      10s
  Attempt                  3
  ExecutionDuration        3.041951743s
  LastFailure
    Message: PDF service unavailable (attempt 2)
  LastWorkerIdentity       32174@vm
"""

PROBE = """
Method probe produced no result for m15.Sa$Reports: m15.Sa$$Lambda/0x00007fb82c41cd90@320b709f
"""

CLI = """
$ temporal activity execute --type Generate --task-queue reports --activity-id report-cli-12 \\
    --start-to-close-timeout 10s --input '"globex"' --input 12
Results:
  Status  COMPLETED
  Result  "report-globex-2026-12 (attempt 1, workflowId=null)"

$ temporal activity list
   Status      ActivityId       Type      StartTime
  Completed  report-cli-12    Generate  now
  Completed  report-acme-11   Generate  now
  Completed  report-flaky-11  Generate  12 seconds ago
  Completed  report-acme-11   Generate  3 minutes ago

$ temporal activity start ... --activity-id report-dup-1     # first time: RunId 01a26a90-...
$ temporal activity start ... --activity-id report-dup-1     # still running
Error: failed starting activity: activity execution already started
"""

PRIO = """
Priority vip   = Priority.newBuilder().setPriorityKey(1).build();   // 1 = most urgent
Priority batch = Priority.newBuilder().setPriorityKey(5).build();   // 5 = least urgent

// on a standalone activity, an activity in a workflow, or a whole workflow:
StartActivityOptions.newBuilder()...setPriority(vip)
ActivityOptions.newBuilder()...setPriority(batch)
WorkflowOptions.newBuilder()...setPriority(vip)       // for the workflow itself
"""

PRIO_OUT = """
enqueued: batch1..6 (key 5), then vip1..3 (key 1), then normal1..3 (key 3); one worker, one slot

dev server, default 4 partitions:
ORDER q-vip2 q-normal1 q-normal3 q-batch2 q-batch4 q-vip1 q-batch6 q-batch5 q-batch1 q-batch3 q-vip3 q-normal2

dev server with matching.numTaskqueueRead/WritePartitions=1:
ORDER q-vip1 q-vip2 q-vip3 q-normal1 q-normal2 q-normal3 q-batch1 q-batch2 q-batch3 q-batch4 q-batch5 q-batch6
"""

FAIR = """
Priority.newBuilder()
        .setPriorityKey(3)
        .setFairnessKey("tenant-A")        // who the task belongs to (max 64 bytes)
        .setFairnessWeight(1.0f)           // optional: a bigger weight gets a bigger share
        .build();
"""

FAIR_OUT = """
enqueued: A1..A12, then B1..B3, then C1..C3 (same priority key 3)

without fairness:
ORDER q-A1 q-A2 q-A3 q-A4 q-A5 q-A6 q-A7 q-A8 q-A9 q-A10 q-A11 q-A12 q-B1 q-B2 q-B3 q-C1 q-C2 q-C3

temporal server start-dev ... --dynamic-config-value matching.enableFairness=true:
ORDER q-A1 q-B1 q-C1 q-A2 q-B2 q-C2 q-A3 q-B3 q-C3 q-A4 q-A5 q-A6 q-A7 q-A8 q-A9 q-A10 q-A11 q-A12
"""

ROUTE = """
public class ImportImpl implements Import {
    public String run(String url) {
        ActivityOptions base = ActivityOptions.newBuilder()
                .setStartToCloseTimeout(Duration.ofSeconds(30)).build();
        Files shared = Workflow.newActivityStub(Files.class, base);       // queue "files"
        String[] r = shared.download(url).split("\\\\|");                  // returns "files-host1|/tmp/..."
        Files sameHost = Workflow.newActivityStub(Files.class,
                ActivityOptions.newBuilder(base).setTaskQueue(r[0]).build());
        return sameHost.process(r[1]);                                    // runs where the file is
    }
}

// each worker process polls the shared queue and its own one
FilesImpl impl = new FilesImpl("files-" + host);
factory.newWorker("files").registerActivitiesImplementations(impl);
factory.newWorker("files-" + host).registerActivitiesImplementations(impl);
"""

ROUTE_OUT = """
import 1: processed on files-host1
import 2: processed on files-host1
import 3: processed on files-host2
import 4: processed on files-host2

files-host1: download https://example.com/data1.csv
files-host1: process /tmp/-585738914.csv
files-host2: download https://example.com/data3.csv
files-host2: process /tmp/-583891872.csv
"""
