import html, os


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


DEV = """
# macOS: brew install temporal    Linux and Windows: a binary from temporal.download
$ temporal server start-dev --db-filename temporal.db
Temporal CLI 1.10.2 (Server 1.32.3, UI 2.56.4)

Temporal Server:      localhost:7233
Temporal UI:          http://localhost:8233
Temporal Metrics:     http://localhost:45505/metrics

# the same in Docker, without installing anything
$ docker run -d --name tdev -p 7233:7233 -p 8233:8233 \\
      temporalio/temporal:latest server start-dev --ip 0.0.0.0
"""

COMPOSE = r'''
services:
  postgresql:
    image: postgres:17-alpine
    environment:
      POSTGRES_USER: temporal
      POSTGRES_PASSWORD: temporal
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD", "pg_isready", "-U", "temporal"]
      interval: 2s
      retries: 30

  temporal-schema:                      # one-off: creates and upgrades both schemas
    image: temporalio/admin-tools:1.32.3
    depends_on:
      postgresql: { condition: service_healthy }
    environment:
      SQL_PLUGIN: postgres12
      SQL_HOST: postgresql
      SQL_PORT: "5432"
      SQL_USER: temporal
      SQL_PASSWORD: temporal
    entrypoint: ["sh", "-ec"]
    command:
      - |
        S=/etc/temporal/schema/postgresql/v12
        temporal-sql-tool --db temporal create-database || true
        temporal-sql-tool --db temporal setup-schema -v 0.0
        temporal-sql-tool --db temporal update-schema -d $$S/temporal/versioned
        temporal-sql-tool --db temporal_visibility create-database || true
        temporal-sql-tool --db temporal_visibility setup-schema -v 0.0
        temporal-sql-tool --db temporal_visibility update-schema -d $$S/visibility/versioned

  temporal:
    image: temporalio/server:1.32.3
    depends_on:
      temporal-schema: { condition: service_completed_successfully }
    environment:
      DB: postgres12
      DB_PORT: "5432"
      POSTGRES_USER: temporal
      POSTGRES_PWD: temporal
      POSTGRES_SEEDS: postgresql
      NUM_HISTORY_SHARDS: "4"
      DYNAMIC_CONFIG_FILE_PATH: /etc/temporal/config/dynamicconfig/development.yaml
    volumes:
      - ./dynamicconfig:/etc/temporal/config/dynamicconfig
    ports:
      - "7233:7233"
    healthcheck:
      test: ["CMD", "sh", "-c", "nc -z $$(hostname) 7233"]
      interval: 3s
      retries: 40

  temporal-namespace:                   # one-off: registers the default namespace
    image: temporalio/admin-tools:1.32.3
    depends_on:
      temporal: { condition: service_healthy }
    environment:
      TEMPORAL_ADDRESS: temporal:7233
    entrypoint: ["sh", "-c", "temporal operator namespace describe -n default || temporal operator namespace create -n default --retention 72h"]

  temporal-ui:
    image: temporalio/ui:2.56.4
    depends_on:
      temporal: { condition: service_healthy }
    environment:
      TEMPORAL_ADDRESS: temporal:7233
    ports:
      - "8080:8080"

volumes:
  pgdata:
'''

DYNCFG = """
# dynamicconfig/development.yaml: runtime settings of the server, read again while it runs
limit.maxIDLength:
  - value: 255
"""

COMPOSE_RUN = """
$ docker compose up -d
$ docker compose ps -a
SERVICE              STATUS
postgresql           Up 29 seconds (healthy)
temporal             Up 9 seconds (healthy)
temporal-namespace   Exited (0) 5 seconds ago
temporal-schema      Exited (0) 9 seconds ago
temporal-ui          Up 5 seconds

$ temporal operator cluster describe --detail
  ClusterName  PersistenceStore  VisibilityStore  HistoryShardCount
  active       postgres12        postgres12       4

$ docker compose restart temporal
$ temporal workflow describe -w order-1001
  WorkflowId            order-1001
  HistoryLength         17                 # the waiting order survived the restart
"""

POM = """
<dependencies>
  <dependency>
    <groupId>io.temporal</groupId>
    <artifactId>temporal-sdk</artifactId>
    <version>1.42.0</version>
  </dependency>
  <dependency>                                   <!-- the SDK logs through SLF4J -->
    <groupId>org.slf4j</groupId>
    <artifactId>slf4j-simple</artifactId>
    <version>2.0.17</version>
  </dependency>
  <dependency>
    <groupId>io.temporal</groupId>
    <artifactId>temporal-testing</artifactId>
    <version>1.42.0</version>
    <scope>test</scope>
  </dependency>
</dependencies>
"""

MAIN = """
public class Main {
    public static void main(String[] args) {
        WorkflowServiceStubs service = WorkflowServiceStubs.newLocalServiceStubs();   // localhost:7233
        WorkflowClient client = WorkflowClient.newInstance(service);                  // namespace default

        WorkerFactory factory = WorkerFactory.newInstance(client);
        Worker worker = factory.newWorker("orders");
        worker.registerWorkflowImplementationTypes(OrderWorkflowImpl.class);
        worker.registerActivitiesImplementations(new OrderActivitiesImpl());
        factory.start();                                                              // starts polling

        OrderWorkflow wf = client.newWorkflowStub(OrderWorkflow.class,
                WorkflowOptions.newBuilder()
                        .setTaskQueue("orders")
                        .setWorkflowId("order-1001")
                        .build());
        WorkflowClient.start(wf::process, "1001");
    }
}
"""

BOOT_POM = """
<parent>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-parent</artifactId>
  <version>4.0.10</version>
</parent>
...
<dependency>
  <groupId>io.temporal</groupId>
  <artifactId>temporal-spring-boot-starter</artifactId>
  <version>1.42.0</version>
</dependency>
"""

BOOT_YAML = """
spring:
  application:
    name: shop
  temporal:
    connection:
      target: localhost:7233
    namespace: default
    workers-auto-discovery:
      packages: demo          # finds @WorkflowImpl and @ActivityImpl classes
"""

BOOT_CODE = """
@WorkflowImpl(taskQueues = "orders")
public class OrderWorkflowImpl implements OrderWorkflow { ... }

@Component
@ActivityImpl(taskQueues = "orders")
public class OrderActivitiesImpl implements OrderActivities {
    // an ordinary Spring bean: inject repositories, HTTP clients, configuration
}
"""

BOOT_LOG = """
WorkersTemplate : Creating a worker with default settings for a task queue 'orders'
                  caused by an auto-discovered activity class class demo.OrderActivitiesImpl
WorkersTemplate : Registering auto-discovered activity bean 'orderActivitiesImpl' ...
WorkersTemplate : Registering auto-discovered workflow class class demo.OrderWorkflowImpl ...
demo.App        : Started App in 1.558 seconds
"""

BOOT_TRAP = """
@Bean
CommandLineRunner startOne(WorkflowClient client) {
    return args -> {
        OrderWorkflow wf = client.newWorkflowStub(OrderWorkflow.class, options);

        wf.process("2001");                       // WRONG: waits for a worker that has not started yet
        WorkflowClient.start(wf::process, "2001"); // OK: returns at once
    };
}
"""
