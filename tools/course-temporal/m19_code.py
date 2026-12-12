import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


DEFAULTS = """
$ mvn -q exec:java -Dexec.mainClass=m19.Tune -Dexec.args="defaults"
maxConcurrentActivityExecutionSize = 200
maxConcurrentWorkflowTaskExecutionSize = 200
maxConcurrentLocalActivityExecutionSize = 200
maxConcurrentWorkflowTaskPollers = 5
maxConcurrentActivityTaskPollers = 5
stickyQueueScheduleToStartTimeout = PT5S
workflowCacheSize = 600
"""

BATCH = """
public static class BatchImpl implements Batch {
  final Work w = Workflow.newActivityStub(Work.class, ActivityOptions.newBuilder()
      .setStartToCloseTimeout(Duration.ofSeconds(30)).build());

  public int run(Integer n) {
    List<Promise<String>> ps = new ArrayList<>();
    for (int i = 0; i < n; i++) ps.add(Async.function(w::work, i));   // each activity sleeps 1 s
    Promise.allOf(ps).get();
    return ps.size();
  }
}

// worker with a fixed number of activity slots
Worker w = factory.newWorker("tuning", WorkerOptions.newBuilder()
    .setMaxConcurrentActivityExecutionSize(slots)
    .build());
"""

SLOTS = """
# 2 activity slots, 20 activities of 1 s
20 activities finished in 11.5 s
temporal_activity_schedule_to_start_latency_seconds_count 20
temporal_activity_schedule_to_start_latency_seconds_sum 92.782
temporal_activity_schedule_to_start_latency_seconds_max 9.298
temporal_activity_succeed_endtoend_latency_seconds_max 10.304

# 20 activity slots, the same workflow
20 activities finished in 2.5 s
temporal_activity_schedule_to_start_latency_seconds_count 20
temporal_activity_schedule_to_start_latency_seconds_sum 1.028
temporal_activity_schedule_to_start_latency_seconds_max 0.084
temporal_activity_succeed_endtoend_latency_seconds_max 1.099
"""

BACKLOG = """
# 2 slots, 30 activities, 10 seconds into the run
$ temporal task-queue describe --task-queue tuning
Task Queue Statistics:
    BuildID    TaskQueueType  ApproximateBacklogCount  ApproximateBacklogAge  BacklogIncreaseRate  TasksAddRate  TasksDispatchRate
  UNVERSIONED  activity                            24  6.023968484s                     0.5519316     0.9179065          0.3659749
  UNVERSIONED  workflow                             0  0s                                       0   0.029796524        0.029796524

# worker metrics at the same moment (labels shortened)
temporal_worker_task_slots_available{worker_type="ActivityWorker"} 0.0
temporal_worker_task_slots_used{worker_type="ActivityWorker"} 2.0
temporal_num_pollers{poller_type="activity_task"} 0.0
"""

AUTO = """
WorkerOptions options = WorkerOptions.newBuilder()
    .setWorkflowTaskPollersBehavior(new PollerBehaviorAutoscaling(1, 20, 2))   // min, max, initial
    .setActivityTaskPollersBehavior(new PollerBehaviorAutoscaling(1, 20, 2))
    .build();
"""

AUTO_OUT = """
# temporal_num_pollers sampled from the worker's /metrics endpoint
t=idle      activity_task=2  workflow_sticky_task=2  workflow_task=2
t=load+4s   activity_task=2  workflow_sticky_task=2  workflow_task=2
t=load+6s   activity_task=17 workflow_sticky_task=2  workflow_task=2
t=load+8s   activity_task=20 workflow_sticky_task=1  workflow_task=2
400 activities finished in 4.0 s
t=after+10s activity_task=20 workflow_sticky_task=1  workflow_task=2
t=after+30s activity_task=20 workflow_sticky_task=1  workflow_task=1
t=after+60s activity_task=1  workflow_sticky_task=1  workflow_task=1
"""

RESOURCE = """
WorkerOptions options = WorkerOptions.newBuilder()
    .setWorkerTuner(ResourceBasedTuner.newBuilder()
        .setControllerOptions(ResourceBasedControllerOptions.newBuilder(0.8, 0.9).build()) // memory, CPU
        .build())
    .build();
// setMaxConcurrentActivityExecutionSize together with a tuner ->
// IllegalStateException: maxConcurrentActivityExecutionSize must not be set if workerTuner is set
"""

RESOURCE_OUT = """
400 activities finished in 19.5 s          # fixed 200 slots: 3.1 s

temporal_resource_slots_cpu_usage 40.48
temporal_resource_slots_mem_usage 1.29
temporal_resource_slots_cpu_pid_output 2.48
temporal_resource_slots_mem_pid_output 3.94
"""

RESOURCE_DEFAULTS = """
// ResourceBasedTuner defaults read from the SDK 1.42.0 classes
DEFAULT_WORKFLOW_SLOT_OPTIONS: minimumSlots 5, maximumSlots 500,  rampThrottle 0
DEFAULT_ACTIVITY_SLOT_OPTIONS: minimumSlots 1, maximumSlots 1000, rampThrottle 50 ms
DEFAULT_NEXUS_SLOT_OPTIONS:    minimumSlots 1, maximumSlots 1000, rampThrottle 50 ms
"""

METRICS = """
// pom.xml: io.micrometer:micrometer-registry-prometheus 1.16.9 AND micrometer-core 1.16.9
PrometheusMeterRegistry registry = new PrometheusMeterRegistry(PrometheusConfig.DEFAULT);
Scope scope = new RootScopeBuilder()
    .reporter(new MicrometerClientStatsReporter(registry))
    .reportEvery(com.uber.m3.util.Duration.ofSeconds(1));
WorkflowServiceStubs service = WorkflowServiceStubs.newServiceStubs(
    WorkflowServiceStubsOptions.newBuilder().setMetricsScope(scope).build());

HttpServer http = HttpServer.create(new InetSocketAddress(9464), 0);
http.createContext("/metrics", ex -> {
  byte[] body = registry.scrape().getBytes();
  ex.sendResponseHeaders(200, body.length);
  ex.getResponseBody().write(body);
  ex.close();
});
http.start();
"""

METRICS_TRAP = """
$ mvn dependency:tree | grep micrometer
[INFO] |  +- io.micrometer:micrometer-core:jar:1.9.9:compile        <- pulled in by temporal-sdk 1.42.0
[INFO] +- io.micrometer:micrometer-registry-prometheus:jar:1.16.9:compile

java.lang.NoClassDefFoundError: io/micrometer/common/util/internal/logging/WarnThenDebugLogger
"""

METRICS_LIST = """
$ curl -s localhost:9464/metrics | grep -c '^temporal_'
1180
$ curl -s localhost:9464/metrics | grep '^# TYPE temporal_' | awk '{print $3}'
temporal_activity_execution_latency_seconds
temporal_activity_schedule_to_start_latency_seconds
temporal_activity_succeed_endtoend_latency_seconds
temporal_long_request_latency_seconds
temporal_num_pollers
temporal_request_latency_seconds
temporal_sticky_cache_hit_total
temporal_sticky_cache_size
temporal_worker_task_slots_available
temporal_worker_task_slots_used
temporal_workflow_active_thread_count
temporal_workflow_endtoend_latency_seconds
temporal_workflow_task_execution_latency_seconds
temporal_workflow_task_replay_latency_seconds
temporal_workflow_task_schedule_to_start_latency_seconds
...
"""

SHUTDOWN = """
Thread.sleep(lifeMillis);
factory.shutdown();                               // or factory.shutdownNow();
factory.awaitTermination(30, TimeUnit.SECONDS);
"""

SHUTDOWN_OUT = """
# three activities of 8 s each are running when the worker stops

$ ... worker 200 10 shutdown
worker started, mode 200
shutdown done after 7.5 s
# history: 3 x ActivityTaskStarted + ActivityTaskCompleted

$ ... worker 200 10 shutdownNow
worker started, mode 200
activity 1 interrupted
activity 2 interrupted
activity 0 interrupted
shutdownNow done after 0.3 s
# history: 3 x ActivityTaskScheduled, pending activities:
  Attempt             2
  LastFailure         {"message":"sleep interrupted", ... "type":"java.lang.InterruptedException"}
"""
