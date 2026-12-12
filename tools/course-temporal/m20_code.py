import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


NS = """
$ temporal operator namespace create --namespace ops-demo --retention 72h --description "Kurs m20"
Namespace ops-demo successfully registered.

$ temporal operator namespace describe --namespace ops-demo
  NamespaceInfo.Name                    ops-demo
  NamespaceInfo.State                   Registered
  Config.WorkflowExecutionRetentionTtl  72h0m0s
  ReplicationConfig.ActiveClusterName   active
  Config.HistoryArchivalState           Disabled
  Config.VisibilityArchivalState        Disabled
  IsGlobalNamespace                     false

$ temporal operator namespace update --namespace ops-demo --retention 168h
Namespace ops-demo update succeeded.

$ temporal operator namespace create --namespace ops-tiny --retention 30m
Error: unable to create namespace ops-tiny: A valid retention period is not set on request.
"""

MIN_RET = """
// common/dynamicconfig/constants.go, server v1.32.3
NamespaceMinRetentionGlobal = "system.namespaceMinRetentionGlobal"  default 24h
NamespaceMinRetentionLocal  = "system.namespaceMinRetentionLocal"   default 1h
"""

RATE = """
# second dev server: --dynamic-config-value frontend.namespaceRPS=5
#                    --dynamic-config-value frontend.namespaceBurstRatio=1

# raw gRPC stub, 40 StartWorkflowExecution calls in a loop
first error: RESOURCE_EXHAUSTED: namespace rate limit exceeded
40 starts in 0.6 s, 35 errors

# the same 40 starts through WorkflowClient
40 starts in 9.3 s, 0 errors

# the default server (frontend.namespaceRPS = 2400), raw stub
40 starts in 0.7 s, 0 errors
"""

BATCH = """
$ temporal workflow terminate --query "WorkflowType='Demo' AND ExecutionStatus='Running'" \\
    --reason "cleanup after rate test" --yes
Started batch for job ID: c3056c10-8c59-4d21-996c-206d4a242ddb

$ temporal batch describe --job-id c3056c10-8c59-4d21-996c-206d4a242ddb
  State           Completed
  Type            TerminateWorkflow
  CompletedCount  40/40
  FailureCount    0/40
"""

TLS = """
# server configuration (config/development.yaml or the Helm values)
global:
  tls:
    internode:                       # history <-> matching <-> frontend <-> worker
      server: { certFile: ..., keyFile: ..., requireClientAuth: true, clientCaFiles: [...] }
      client: { serverName: temporal-internode, rootCaFiles: [...] }
    frontend:                        # clients and workers -> frontend
      server: { certFile: ..., keyFile: ..., requireClientAuth: true, clientCaFiles: [...] }
  authorization:
    jwtKeyProvider:
      keySourceURIs: [ "https://login.example.com/.well-known/jwks.json" ]
      refreshInterval: 1m
    permissionsClaimName: permissions
    authorizer: default
    claimMapper: default

# JWT claim "permissions": [ "orders:write", "orders:worker", "temporal-system:read" ]
"""

PROFILES = """
$ export TEMPORAL_CONFIG_FILE=/tmp/m20/temporal.toml
$ temporal config set --profile cloud --prop address --value my-namespace.my-account.tmprl.cloud:7233
$ temporal config set --profile cloud --prop namespace --value my-namespace.my-account
$ temporal config set --profile cloud --prop api_key --value '<API key>'
$ temporal config set --profile local --prop address --value localhost:7233
$ cat /tmp/m20/temporal.toml
[profile]
  [profile.cloud]
    address = "my-namespace.my-account.tmprl.cloud:7233"
    api_key = "<API key>"
    namespace = "my-namespace.my-account"
  [profile.local]
    address = "localhost:7233"

$ temporal workflow list --profile local --limit 1
"""

CLOUD_JAVA = """
WorkflowServiceStubs service = WorkflowServiceStubs.newServiceStubs(
    WorkflowServiceStubsOptions.newBuilder()
        .setTarget("my-namespace.my-account.tmprl.cloud:7233")   // namespace endpoint
        .setEnableHttps(true)
        .addApiKey(() -> System.getenv("TEMPORAL_API_KEY"))     // read on every call, so it can rotate
        .build());
WorkflowClient client = WorkflowClient.newInstance(service, WorkflowClientOptions.newBuilder()
    .setNamespace("my-namespace.my-account")
    .build());
// mTLS instead of an API key: .setSslContext(SimpleSslContextBuilder.forPKCS8(cert, key).build())
"""

ACTIONS_PY = """
# actions.py: rough estimate of billable Actions from a workflow's history
for e in history['events']:
    if t == 'EVENT_TYPE_WORKFLOW_EXECUTION_STARTED': add('workflow start')
    elif t == 'EVENT_TYPE_ACTIVITY_TASK_STARTED':          # retries are not separate events,
        add('activity attempts', attempt)                   # so count the attempt number
    elif t == 'EVENT_TYPE_TIMER_STARTED': add('timers')
    elif t == 'EVENT_TYPE_WORKFLOW_EXECUTION_SIGNALED': add('signals')
    elif t == 'EVENT_TYPE_START_CHILD_WORKFLOW_EXECUTION_INITIATED': add('child workflows (x2)', 2)
    elif t == 'EVENT_TYPE_WORKFLOW_EXECUTION_UPDATE_ACCEPTED': add('updates')
"""

ACTIONS_OUT = """
== batch-s20b   (module 19: 20 parallel activities)
workflow start         1
activity attempts      20
total                  21   (68 events in history)

== batch-sd2    (module 19: 3 activities interrupted by shutdownNow)
workflow start         1
activity attempts      6
total                  7   (17 events in history)

== support-7001 (module 17: AI agent waiting for a manager)
workflow start         1
activity attempts      6
timers                 1
signals                1
total                  9   (47 events in history)
"""
