import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


POOL = """
@Configuration
public class FlowableExecutorConfig {

    @Bean
    @ProcessAsync                                   // org.flowable.spring.boot.process.ProcessAsync
    AsyncTaskExecutor flowableProcessExecutor() {
        ThreadPoolTaskExecutor executor = new ThreadPoolTaskExecutor();
        executor.setThreadNamePrefix("flowable-proc-");
        executor.setCorePoolSize(8);
        executor.setMaxPoolSize(8);
        executor.setQueueCapacity(200);
        executor.initialize();
        return executor;
    }
}
"""

POOL_LOG = """
no own pool:      async job ran on thread  task-1           (Spring's applicationTaskExecutor)
with @ProcessAsync: async job ran on thread flowable-proc-1
"""

EXEC_YAML = """
flowable:
  process:
    async:
      executor:
        default-async-job-acquire-wait-time: 10s      # how often to look for new async jobs
        default-timer-job-acquire-wait-time: 10s      # how often to look for due timers
        max-async-jobs-due-per-acquisition: 512       # jobs fetched in one pass
        async-job-lock-time: 1h                       # after this a locked job counts as abandoned
"""

NODES = """
# API nodes: serve users and REST, do not run jobs
flowable.async-executor-activate=false

# worker nodes: run jobs and timers
flowable.async-executor-activate=true
"""

SCHEMA_ERR = """
flowable.database-schema-update=false

empty database:
  JdbcSQLSyntaxErrorException: Table "ACT_GE_PROPERTY" not found (this database is empty)

schema from 7.2:
  FlowableWrongDbException: version mismatch: library version is '8.0.0.0',
  db version is 7.2.0.2 ...
"""

SCRIPTS = """
flowable-engine-8.0.0.jar
└── org/flowable/db/
    ├── create/   flowable.postgres.create.engine.sql, flowable.postgres.create.history.sql,
    │             also cockroachdb, db2, h2, hsql, mssql, mysql, oracle
    └── upgrade/  flowable.postgres.upgradestep.7202.to.8000.engine.sql
                  flowable.postgres.upgradestep.7202.to.8000.history.sql
                    alter table ACT_HI_PROCINST add column END_USER_ID_ varchar(255);
                    alter table ACT_HI_PROCINST add column STATE_ varchar(255);
"""

METRICS = """
@Configuration
public class FlowableMetrics {

    public FlowableMetrics(MeterRegistry registry, ManagementService managementService) {
        Gauge.builder("flowable.jobs.deadletter", managementService,
                        ms -> ms.createDeadLetterJobQuery().count())
                .description("Jobs that ran out of retries and wait for a person")
                .register(registry);
        Gauge.builder("flowable.jobs.timers.overdue", managementService,
                        ms -> ms.createTimerJobQuery().executable().count())
                .description("Timers that are due but not yet executed")
                .register(registry);
    }
}
"""

METRICS_LOG = """
attempt 1: Error while evaluating expression: ${threadProbe.record(fail)} ...
attempt 2: Error while evaluating expression: ${threadProbe.record(fail)} ...
attempt 3: Error while evaluating expression: ${threadProbe.record(fail)} ...
flowable.jobs.deadletter = 1.0
"""

UPGRADE = """
<parent>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-parent</artifactId>
  <version>4.0.10</version>
</parent>
...
<dependency>
  <groupId>org.flowable</groupId>
  <artifactId>flowable-spring-boot-starter-process</artifactId>
  <version>8.0.0</version>
</dependency>
<dependency>                                     <!-- needed by the Event Registry and JSON variables -->
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-jackson</artifactId>
</dependency>
"""

JACKSON2 = """
# temporary, while code still produces Jackson 2 JsonNode values
flowable.variable-json-mapper=jackson2
"""
