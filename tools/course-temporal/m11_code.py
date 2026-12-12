import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


V1 = """
public String process(String o) {                       // V1, deployed first
    s.charge(o);
    Workflow.sleep(Duration.ofSeconds(15));
    s.ship(o);
    return "v1 done " + o;
}
"""

V2 = """
public String process(String o) {                       // V2: fraud check after charge
    s.charge(o);
    int v = Workflow.getVersion("add-fraud-check", Workflow.DEFAULT_VERSION, 1);
    if (v == 1) s.fraudCheck(o);
    Workflow.sleep(Duration.ofSeconds(15));
    s.ship(o);
    return "v2 done " + o + " (version " + v + ")";
}
"""

PATCH_RUN = """
# V1 worker: o-old starts, charges, goes to sleep; the worker is stopped
ACT[v1] charge A1

# V2 worker deployed; o-new starts on it
ACT[v2patch] charge B1
ACT[v2patch] fraudCheck B1
ACT[v2patch] ship A1                 # o-old woke up on V2 and continued without a fraud check
ACT[v2patch] ship B1

$ temporal workflow result -w o-old
  Result          "v2 done A1 (version -1)"
$ temporal workflow result -w o-new
  Result          "v2 done B1 (version 1)"

# o-new history
  11  MarkerRecorded   Version  {changeId: "add-fraud-check", version: 1}
"""

PHASES = """
// phase 1: both paths (deployed above)
int v = Workflow.getVersion("add-fraud-check", Workflow.DEFAULT_VERSION, 1);
if (v == 1) s.fraudCheck(o);

// phase 2: no execution without the marker is left; drop the old path
Workflow.getVersion("add-fraud-check", 1, 1);           // minSupported = 1
s.fraudCheck(o);

// phase 3: no execution from before phase 1 is left at all; remove the call
s.fraudCheck(o);
"""

SA = """
w.registerWorkflowImplementationTypes(
        WorkflowImplementationOptions.newBuilder()
                .setEnableUpsertVersionSearchAttributes(true)     // off by default in Java SDK 1.42
                .build(),
        OrderV2.class);

# history of o-new2
  11  MarkerRecorded
  12  UpsertWorkflowSearchAttributes

$ temporal workflow list -q "TemporalChangeVersion='add-fraud-check-1'"
  Status   WorkflowId   Type
  Running  o-new2      OrderWf
"""

DEP_WORKER = """
Worker w = factory.newWorker("orders-dep", WorkerOptions.newBuilder()
        .setDeploymentOptions(WorkerDeploymentOptions.newBuilder()
                .setUseVersioning(true)
                .setVersion(new WorkerDeploymentVersion("shop", "1.0"))   // deployment + build id
                .setDefaultVersioningBehavior(VersioningBehavior.PINNED)
                .build())
        .build());
w.registerWorkflowImplementationTypes(OrderV1.class);

// per workflow type instead of the worker default:
// @WorkflowVersioningBehavior(VersioningBehavior.AUTO_UPGRADE) on the workflow method of the implementation
"""

DEP_RUN = """
# build 1.0 worker running
$ temporal worker deployment set-current-version --deployment-name shop --build-id 1.0 --yes
Successfully set the current worker deployment version
$ temporal workflow start --type OrderWf --task-queue orders-dep -w o-pin-1 --input '"P1"'

# build 2.0 worker started next to it (V2 without any getVersion: fraudCheck before the sleep)
$ temporal worker deployment set-current-version --deployment-name shop --build-id 2.0 --yes
$ temporal workflow start --type OrderWf --task-queue orders-dep -w o-pin-2 --input '"P2"'

$ temporal worker deployment describe --name shop
  CurrentVersionBuildID         2.0
Version Summaries:
  DeploymentName  BuildID  DrainageStatus
  shop            2.0      unspecified
  shop            1.0      draining

# worker logs
ACT[build 1.0] charge P1
ACT[build 1.0] ship P1
ACT[build 2.0] charge P2
ACT[build 2.0] fraudCheck P2
ACT[build 2.0] ship P2

$ temporal workflow describe -w o-pin-1 -o json     # versioningInfo
  "behavior": "VERSIONING_BEHAVIOR_PINNED",
  "deploymentVersion": { "buildId": "1.0", "deploymentName": "shop" }

$ temporal workflow list -q "TemporalWorkerDeploymentVersion='shop:1.0'"
  Completed  o-pin-1     OrderWf
"""

RAMP = """
# send 10 % of new executions to the new version, the rest to the current one
$ temporal worker deployment set-ramping-version --deployment-name shop --build-id 3.0 --percentage 10

# move one execution to another version by hand (for example a fix for a pinned bug)
$ temporal workflow update-options -w o-pin-7 \\
      --versioning-override-behavior pinned \\
      --versioning-override-deployment-name shop --versioning-override-build-id 3.0
"""
