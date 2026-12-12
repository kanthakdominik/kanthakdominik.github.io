import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


COMPOSE = """
x-server: &server
  image: temporalio/server:${TEMPORAL_VERSION}          # .env: TEMPORAL_VERSION=1.31.4
  depends_on:
    temporal-schema: { condition: service_completed_successfully }
  environment: &env
    DB: postgres12
    DB_PORT: "5432"
    POSTGRES_USER: temporal
    POSTGRES_PWD: temporal
    POSTGRES_SEEDS: postgresql
    NUM_HISTORY_SHARDS: "16"
    DYNAMIC_CONFIG_FILE_PATH: /etc/temporal/config/dynamicconfig/development.yaml
  volumes:
    - ./dynamicconfig:/etc/temporal/config/dynamicconfig

services:
  # postgresql and temporal-schema as in module 3
  frontend:
    <<: *server
    environment: { <<: *env, TEMPORAL_SERVICES: frontend }
    ports: [ "7235:7233" ]
  history:
    <<: *server
    environment: { <<: *env, TEMPORAL_SERVICES: history }
  matching:
    <<: *server
    environment: { <<: *env, TEMPORAL_SERVICES: matching }
  worker:
    <<: *server
    environment: { <<: *env, TEMPORAL_SERVICES: worker }
"""

GOSSIP = """
$ tdbg --address frontend:7233 membership list-gossip
  frontend  member_count 1   172.20.0.3:7233
  history   member_count 1   172.20.0.5:7234
  matching  member_count 1   172.20.0.4:7235
  worker    member_count 1   172.20.0.6:7239
"""

RACE = """
$ docker compose -p tself ps -a
worker            Exited (1)
worker-1  | {"level":"error","msg":"Failed to apply cluster metadata.","component":"metadata-initializer",...}
worker-1  | Unable to create server. Error: ... ApplyClusterMetadataConfigProvider ...:
            failed to initialize current cluster metadata

# the same during the upgrade, when two history instances started at once:
"error":"SaveClusterMetadata encountered version mismatch, expected 1 but got 2."
"""

SCHEMA = """
$ psql -d temporal -c "select db_name, curr_version, min_compatible_version from schema_version"
 db_name  | curr_version | min_compatible_version
----------+--------------+------------------------
 temporal | 1.19         | 1.0

$ psql -d temporal_visibility -c "select db_name, curr_version from schema_version"
       db_name       | curr_version
---------------------+--------------
 temporal_visibility | 1.14
"""

SHARDS = """
$ docker compose -p tself up -d --scale history=2
$ tdbg history-host describe --shard-id 1 ... --shard-id 8
shard 1  "shardsNumber":7  "address":"172.20.0.7:7234"
shard 2  "shardsNumber":9  "address":"172.20.0.5:7234"
shard 3  "shardsNumber":7  "address":"172.20.0.7:7234"
shard 4  "shardsNumber":7  "address":"172.20.0.7:7234"
shard 5  "shardsNumber":9  "address":"172.20.0.5:7234"
...

$ psql -d temporal -c "select shard_id, count(*) from executions group by shard_id"
 shard_id | count
----------+-------
        2 |     1
        3 |     4
        4 |     2
        6 |     2
        8 |     4
       ...
"""

SHARD_TRAP = """
$ SHARDS=8 docker compose -p tself up -d --no-deps history
{"level":"warn","msg":"Supplied configuration key/value mismatches persisted cluster metadata.
  Continuing with the persisted value as this value cannot be changed once initialized.",
  "component":"metadata-initializer","key":"persistence.numHistoryShards","ignored-value":8,"value":16}
"""

UPGRADE = """
# 1. 20 workflows, each waiting 150 s on a timer (server 1.31.4)
started 20

# 2. schema first, with the tools of the NEW version, old servers still running
$ docker run ... temporalio/admin-tools:1.32.3 temporal-sql-tool --db temporal update-schema -d .../temporal/versioned
DEBUG  found zero updates from current version 1.19
$ ... --db temporal_visibility update-schema -d .../visibility/versioned
DEBUG  found zero updates from current version 1.14

# 3. binaries, one service at a time (TEMPORAL_VERSION=1.32.3)
$ for s in history matching frontend worker; do docker compose up -d --no-deps $s; sleep 8; done
$ temporal operator cluster system
  ServerVersion  1.32.3

# 4. the timers fired on the new version
$ temporal workflow show -w reminder-7
    5  2026-12-12T14:22:24Z  TimerStarted
    6  2026-12-12T14:24:54Z  TimerFired
   ...
   16  2026-12-12T14:24:54Z  WorkflowExecutionCompleted
  Result  "reminder for customer-7 sent by reminder-7"
$ temporal workflow count --query "ExecutionStatus='Completed'"
Total: 20
"""

HELM_VALUES = """
server:
  config:
    persistence:
      defaultStore: default
      visibilityStore: visibility
      numHistoryShards: 512            # "cannot be changed after the initial deployment"
      datastores:
        default:
          sql:
            createDatabase: false      # Helm-only: should the chart create the database
            manageSchema: true         # Helm-only: should the chart run the schema tool
            pluginName: postgres12
            driverName: postgres12
            databaseName: temporal
            connectAddr: "postgres.example.com:5432"
            user: temporal
            existingSecret: temporal-db-secret
        visibility:
          sql:
            pluginName: postgres12
            databaseName: temporal_visibility
            # ...
"""

HELM_CMD = """
$ helm repo add temporal https://go.temporal.io/helm-charts
$ helm install temporal temporal/temporal --version 1.9.0 -f values-prod.yaml   # chart 1.9.0 = server 1.32.3
"""
