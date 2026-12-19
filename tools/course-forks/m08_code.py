# Real outputs from the module 8 lab (19.12.2026): PostgreSQL 16, Camunda 7.24.0, Operaton 2.2.3, CIB seven 2.2.0 / 3.0.0

FRESH = """
# three empty databases, each created by its own engine with schema-update: true
                     Camunda 7.24.0    Operaton 2.2.3    CIB seven 3.0.0
tables                    49                49                49
columns in ACT_*         681               681               681
indexes                  281               281               283
act_ge_schema_log    0  7.24.0         0  7.25.0         0  3.0.0
installation id      camunda.installation.id   operaton.installation.id   camunda.installation.id

$ diff columns_c7.txt columns_operaton.txt       # name, type, length, nullable of every column
$ diff columns_c7.txt columns_cibseven.txt
$ diff indexes_c7.txt indexes_cibseven.txt
> CREATE INDEX act_idx_hi_job_log_deployment ON public.act_hi_job_log USING btree (deployment_id_)
> CREATE INDEX act_idx_task_parent_task_id ON public.act_ru_task USING btree (parent_task_id_)
"""

OP_SCRIPT = """
-- postgres_engine_7.24_to_7.25.sql (Operaton 2.2.3, inside operaton-engine.jar)
insert into ACT_GE_SCHEMA_LOG
values ('1400', CURRENT_TIMESTAMP, '7.25.0');
"""

CIB_SCRIPTS = """
-- CIB seven 3.0.0, inside cibseven-engine.jar, run in this order
postgres_engine_7.24_to_2.1.sql       insert ('1400', '2.1.0')
postgres_engine_2.1_to_2.2.sql        insert ('1500', '2.2.0') + 9 tables: MOD_* (modeler), CHAT_MESSAGES
postgres_engine_2.2_to_3.0.sql        insert ('1600', '3.0.0') + 2 indexes:
    create index ACT_IDX_TASK_PARENT_TASK_ID on ACT_RU_TASK(PARENT_TASK_ID_);
    create index ACT_IDX_HI_JOB_LOG_DEPLOYMENT on ACT_HI_JOB_LOG(DEPLOYMENT_ID_);
postgres_extensions_2.2_to_3.0.sql    6 more tables (MOD_FOLDERS, NOTIF_*, CHAT_PRESENCE ...)
                                      + ACT_GE_PROPERTY webclient.extensions.version = 3.0.0
"""

CIB_RUN = """
$ for f in engine_7.24_to_2.1 engine_2.1_to_2.2 engine_2.2_to_3.0 extensions_2.2_to_3.0; do
    psql -d orders -v ON_ERROR_STOP=1 -1 -q -f postgres_$f.sql; done
.0405 s
.0561 s
.0436 s
.0664 s

orders=# select * from act_ge_schema_log order by id_;
 id_  |         timestamp_         | version_
------+----------------------------+----------
 0    | 2026-12-19 14:44:54.335139 | 7.24.0
 1400 | 2026-12-19 15:33:11.39352  | 2.1.0
 1500 | 2026-12-19 15:33:11.433235 | 2.2.0
 1600 | 2026-12-19 15:33:11.496652 | 3.0.0
tables: 49 -> 64
"""

COLLISION = """
# a database already upgraded with Operaton's 7.24_to_7.25, then CIB seven's first script
$ psql -d orders -v ON_ERROR_STOP=1 -1 -f postgres_engine_7.24_to_2.1.sql
psql:postgres_engine_7.24_to_2.1.sql:19: ERROR:  duplicate key value violates unique constraint "act_ge_schema_log_pkey"
DETAIL:  Key (id_)=(1400) already exists.
"""

AUTO_FIRST = """
# CIB seven 2.2.0 started on the Camunda database with schema-update: true, scripts run afterwards
orders=# select count(*) from information_schema.tables where table_schema='public';
 58          -- 49 + chat_messages, mod_diagram_usage, mod_element_templates, mod_form_usage,
             --      mod_forms, mod_processes_diagrams, mod_processes_diagrams_aud, mod_revinfo, mod_user_sessions
orders=# select * from act_ge_schema_log;
 0 | 2026-12-19 14:44:54.335139 | 7.24.0          -- no entry: schema-update creates tables, it does not upgrade

$ psql -d orders -v ON_ERROR_STOP=1 -q -f postgres_engine_2.1_to_2.2.sql      # without -1
NOTICE:  relation "mod_forms" already exists, skipping
NOTICE:  relation "mod_form_usage" already exists, skipping
psql:postgres_engine_2.1_to_2.2.sql:129: ERROR:  relation "chat_messages" already exists
orders=# select id_, version_ from act_ge_schema_log order by id_;
 0    | 7.24.0
 1400 | 2.1.0
 1500 | 2.2.0           -- the log says 2.2.0, but the script stopped halfway

$ psql -d orders2 -v ON_ERROR_STOP=1 -1 -q -f postgres_engine_2.1_to_2.2.sql   # the same, with -1
psql:postgres_engine_2.1_to_2.2.sql:129: ERROR:  relation "chat_messages" already exists
orders2=# select id_, version_ from act_ge_schema_log order by id_;
 0    | 7.24.0
 1400 | 2.1.0           -- rolled back as a whole
"""

INDEX = """
orders=# select pg_size_pretty(pg_total_relation_size('act_hi_job_log')), count(*) from act_hi_job_log;
 1320 MB | 3000013
orders=# \\timing on
orders=# create index ACT_IDX_HI_JOB_LOG_DEPLOYMENT on ACT_HI_JOB_LOG(DEPLOYMENT_ID_);
Time: 1470.503 ms (00:01.471)
orders=# drop index ACT_IDX_HI_JOB_LOG_DEPLOYMENT;
orders=# create index concurrently ACT_IDX_HI_JOB_LOG_DEPLOYMENT on ACT_HI_JOB_LOG(DEPLOYMENT_ID_);
Time: 1959.714 ms (00:01.960)
"""

LIQUIBASE = """
# 1. the schema is managed with Camunda's changelog (camunda-engine 7.24.0)
$ liquibase --changelog-file=org/camunda/bpm/engine/db/liquibase/camunda-changelog.xml update
Run:                         18
Liquibase: Update has been successful. Rows affected: 35
orders=# select filename from databasechangelog limit 1;
 org/camunda/bpm/engine/db/liquibase/camunda-changelog.xml

# 2a. Operaton 2.2.3: its own changelog on that database
$ liquibase --changelog-file=org/operaton/bpm/engine/db/liquibase/operaton-changelog.xml update
Running Changeset: org/operaton/bpm/engine/db/liquibase/operaton-changelog.xml::7.16.0-baseline::Camunda
Unexpected error running Liquibase: Migration failed for changeset
  org/operaton/bpm/engine/db/liquibase/operaton-changelog.xml::7.16.0-baseline::Camunda:
     Reason: liquibase.exception.DatabaseException: ERROR: relation "act_ge_property" already exists

$ liquibase --changelog-file=org/operaton/bpm/engine/db/liquibase/operaton-changelog.xml changelog-sync-to-tag --tag=7.24.0
Liquibase command 'changelog-sync-to-tag' was executed successfully.
$ liquibase --changelog-file=org/operaton/bpm/engine/db/liquibase/operaton-changelog.xml update
Running Changeset: org/operaton/bpm/engine/db/liquibase/operaton-changelog.xml::7.24-to-7.25::Operaton
Running Changeset: org/operaton/bpm/engine/db/liquibase/operaton-changelog.xml::7.25.0-tag::Operaton
Run:                          2

# 2b. CIB seven 3.0.0: its changelog keeps the file name camunda-changelog.xml
$ liquibase --changelog-file=org/cibseven/bpm/engine/db/liquibase/camunda-changelog.xml update
Running Changeset: org/cibseven/bpm/engine/db/liquibase/camunda-changelog.xml::2.2-to-3.0::CIB
Running Changeset: org/cibseven/bpm/engine/db/liquibase/camunda-changelog.xml::2.2-to-3.0-extensions::CIB
Running Changeset: org/cibseven/bpm/engine/db/liquibase/camunda-changelog.xml::3.0.0-tag::CIB
Run:                         25
Liquibase: Update has been successful. Rows affected: 30
"""

ROLLBACK = """
# Operaton 2.2.3 after its script (schema_log 7.25.0): order W-301 started and left at "Approve order"
{"id":"6743c3d7-...","engine":"org.operaton.bpm.engine.impl.persistence.entity"}
# stop Operaton, start the old Camunda 7.24.0 jar on the same database
up after 5.65 s
W-301 complete approve: 204
W-201 complete approve: 204
SHIP W-301
SHIP W-201
 business_key_ |  state_
---------------+-----------
 W-301         | COMPLETED
 W-201         | COMPLETED

# the same after CIB seven 3.0.0 and all four scripts (schema_log 3.0.0, 64 tables): W-401 from CIB seven
W-401 complete approve: 204
SHIP W-401
 W-401         | COMPLETED
"""
