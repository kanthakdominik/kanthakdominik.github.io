import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


PS = """
$ docker exec tdev ps aux
PID   USER     COMMAND
    1 temporal temporal server start-dev --ip 0.0.0.0
"""

CLUSTER = """
$ temporal operator cluster describe --detail
  ClusterName  PersistenceStore  VisibilityStore  HistoryShardCount
  active       sqlite            sqlite           1

$ temporal operator cluster system
  ServerVersion  SupportsSchedules  UpsertMemo  EagerWorkflowStart
  1.32.3         true               true        true
"""

NAMESPACES = """
$ temporal operator namespace create -n shop --retention 72h
Namespace shop successfully registered.

$ temporal operator namespace list
  NamespaceInfo.Name                    default
  Config.WorkflowExecutionRetentionTtl  24h0m0s
  NamespaceInfo.Name                    temporal-system
  Config.WorkflowExecutionRetentionTtl  168h0m0s
  NamespaceInfo.Name                    shop
  Config.WorkflowExecutionRetentionTtl  72h0m0s
"""

NO_WORKER = """
# no worker is running
$ temporal workflow start --type OrderWorkflow --task-queue orders \\
      --workflow-id order-1002 --input '"1002"'
Running execution:
  WorkflowId  order-1002

$ temporal task-queue describe --task-queue orders
  TaskQueueType  ApproximateBacklogCount  ApproximateBacklogAge
  workflow                             1  2.09s
  activity                             0  0s

$ temporal workflow show -w order-1002
    1  WorkflowExecutionStarted
    2  WorkflowTaskScheduled

# a worker starts and picks up the waiting task
charge 1002
ship 1002
   17  TimerStarted
"""

POLLERS = """
$ temporal task-queue describe --task-queue orders
Pollers:
  TaskQueueType  Identity  LastAccessTime  RatePerSecond
  workflow       1344@vm   3 minutes ago          100000
  activity       1344@vm   3 minutes ago          100000
"""
