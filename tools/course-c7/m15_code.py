import html, re


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


def extra(h):
    if not h:
        return 0
    words = len(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).split())
    return round(words / 90 + h.count('<pre>') * 1.5)


ROWS_OUT = """
process m15order1 (TTL P1D): start -> check (asyncBefore, sets score) -> approve (user task, managers) -> end
one instance: start with amount + customer, 2 updates of amount, claim by demo, complete with approved=true
(history level full, authenticated user demo)

history rows of that instance (by root_proc_inst_id_):
  procinst=1 actinst=4 taskinst=1 varinst=4 detail=6 identitylink=2 op_log=5 job_log=2      total=25
runtime rows after the end: executions=0 variables=0
"""

RT_OUT = """
end=Fri Dec 18 08:20:50 UTC 2026   removalTime=Sat Dec 19 08:20:50 UTC 2026   (TTL P1D)
removal_time_ on act_hi_actinst rows: [2026-12-19 08:20:50.886]     (the same value copied to every row)
removal time of a running instance: null
"""

CLEAN_JAVA = """
Job job = historyService.cleanUpHistoryAsync(true);   // true = immediately, ignore the batch window
"""

CLEAN_OUT = """
300 instances of m15order0 (TTL P0D) finished: 7500 history rows
history cleanup jobs before the call: 0            (no batch window configured -> no scheduled cleanup)
cleanUpHistoryAsync(true) -> job 0cf0cf78-... due=Fri Dec 18 08:21:40 UTC 2026
all P0D instances removed after 295 ms; the P1D instance is still there; rows of a removed instance = 0
cleanup job after the run: due=Fri Dec 18 08:21:40 UTC 2026 retries=3     (the job stays in ACT_RU_JOB)

an instance whose removal_time_ was cleared (as for instances finished before TTL existed):
  removalTime=null  -> cleanup never touches it
historyService.setRemovalTimeToHistoricProcessInstances().calculatedRemovalTime().byIds(pi).executeAsync()
  batch process-set-removal-time -> removalTime=Sat Dec 19 08:20:50 UTC 2026, act_hi_actinst updated as well
"""

HANDLER_JAVA = """
@Component
public static class Plugin extends AbstractProcessEnginePlugin {
  public void preInit(ProcessEngineConfigurationImpl cfg) {
    cfg.setHistoryEventHandler(new CompositeDbHistoryEventHandler(new HistoryEventHandler() {
      public void handleEvent(HistoryEvent h) {
        seen.merge(h.getClass().getSimpleName() + ":" + h.getEventType(), 1, Integer::sum);
        if (failHandler && "start".equals(h.getEventType())
            && h instanceof HistoricProcessInstanceEventEntity) throw new IllegalStateException("Kafka unavailable");
      }
      public void handleEvents(List<HistoryEvent> l) { l.forEach(this::handleEvent); }
    }));
  }
}
"""

HANDLER_OUT = """
events seen by the extra handler for the instance above (plus one more start):
  HistoricActivityInstanceEventEntity: start=7 end=6 update=3
  HistoricVariableUpdateEventEntity:   create=5 update=2
  HistoricTaskInstanceEventEntity:     create=2 update=1 complete=1
  HistoricIdentityLinkLogEventEntity:  add-identity-link=3
  HistoricJobLogEventEntity=4  UserOperationLogEntryEventEntity=10  HistoricProcessInstanceEventEntity: start=2 end=1

handler throws on process start:
  startProcessInstanceByKey -> IllegalStateException: Kafka unavailable
  instance exists? 0                  (the whole start was rolled back)
"""

SCHEMA_OUT = """
docker exec c7pg psql -U postgres -d c7
c7=# show transaction_isolation;            read committed
c7=# select * from act_ge_schema_log;       0 | 2026-12-18 03:50:22 | 7.24.0
c7=# select name_, value_ from act_ge_property;
  schema.version  fox            <- a legacy value from the camunda fox days, not the version
  schema.history  create(fox)
  historyLevel    3              (full)
  startup.lock / deployment.lock / history.cleanup.job.lock / installationId.lock   0
indexes on act_ tables: 281

managementService.getTableCount() after the whole course (largest):
  ACT_HI_ACTINST=15392 ACT_HI_JOB_LOG=9796 ACT_HI_PROCINST=5851 ACT_HI_TASKINST=4001 ACT_HI_DETAIL=3751
  ACT_RU_EXECUTION=2487 ACT_RU_TASK=2050
sizes: act_hi_actinst=24 MB, act_hi_job_log=8440 kB, act_hi_procinst=6560 kB, act_hi_detail=6512 kB,
       act_ge_bytearray=5120 kB, act_hi_varinst=4952 kB
"""

UPG_OUT = """
camunda-engine-7.24.0.jar: org/camunda/bpm/engine/db/upgrade/ holds 74 scripts for PostgreSQL alone
(the same scripts also under db/liquibase/upgrade/)

postgres_engine_7.20_to_7.21.sql:
  insert into ACT_GE_SCHEMA_LOG values ('1000', CURRENT_TIMESTAMP, '7.21.0');
  alter table ACT_RU_EXT_TASK add column CREATE_TIME_ timestamp;
  alter table ACT_RU_JOB add column ROOT_PROC_INST_ID_ varchar(64);
  create index ACT_IDX_JOB_ROOT_PROCINST on ACT_RU_JOB(ROOT_PROC_INST_ID_);
postgres_engine_7.21_to_7.22.sql:
  ... ('1100', ..., '7.22.0');
  alter table ACT_RU_TASK add column TASK_STATE_ varchar(64);
  alter table ACT_HI_TASKINST add column TASK_STATE_ varchar(64);
  alter table ACT_RU_JOB add column BATCH_ID_ varchar(64);
  alter table ACT_HI_JOB_LOG add column BATCH_ID_ varchar(64);
  alter table ACT_HI_PROCINST add RESTARTED_PROC_INST_ID_ varchar(64);
  create index ACT_IDX_HI_PRO_RST_PRO_INST_ID on ACT_HI_PROCINST(RESTARTED_PROC_INST_ID_);
postgres_engine_7.22_to_7.23.sql:
  ... ('1200', ..., '7.23.0');
  alter table ACT_HI_COMMENT add column REV_ integer not null default 1;
  alter table ACT_RU_EXECUTION add column PROC_DEF_KEY_ varchar(255);
postgres_engine_7.23_to_7.24.sql:
  insert into ACT_GE_SCHEMA_LOG values ('1300', CURRENT_TIMESTAMP, '7.24.0');      <- nothing else
"""

PERF_OUT = """
process m15simple: start -> user task -> end, history full, PostgreSQL 17 in a container
100 x (POST start with one variable, GET task, POST complete) through REST, one Python thread:
  run 1: 5281 ms   pg_stat_database: +820 inserted, +820 updated, +246 deleted tuples
  run 2: 4041 ms   pg_stat_database: +960 inserted, +960 updated, +288 deleted tuples
  -> roughly 8-10 inserted rows and as many updates per instance, 13-18 ms per REST call
"""
