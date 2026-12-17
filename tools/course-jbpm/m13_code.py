import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


POM = """
<dependency>
  <groupId>org.kie</groupId>
  <artifactId>kie-addons-quarkus-persistence-jdbc</artifactId>
</dependency>
<dependency>
  <groupId>io.quarkus</groupId>
  <artifactId>quarkus-jdbc-postgresql</artifactId>
</dependency>
<dependency>
  <groupId>io.quarkus</groupId>
  <artifactId>quarkus-agroal</artifactId>
</dependency>
"""

PROPS = """
kogito.persistence.type=jdbc
kie.flyway.enabled=true

quarkus.datasource.db-kind=postgresql
quarkus.datasource.username=kogito
quarkus.datasource.password=kogito
quarkus.datasource.jdbc.url=jdbc:postgresql://localhost:5432/pers
"""

FLYWAY = """
Schema history table "public"."kie_flyway_history_runtime_persistence" does not exist yet
Successfully validated 4 migrations (execution time 00:00.017s)
Migrating schema "public" to version "1.35.0 - create runtime PostgreSQL"
Migrating schema "public" to version "10.0.0 - add business key PostgreSQL"
Migrating schema "public" to version "10.0.1 - alter correlation PostgreSQL"
...
pers-jbpm 1.0 on JVM (powered by Quarkus 3.27.2) started in 2.051s.
"""

TABLES = """
$ psql -U kogito -d pers -c '\\dt'
 Schema |                  Name                  | Type  | Owner
--------+----------------------------------------+-------+--------
 public | business_key_mapping                   | table | kogito
 public | correlation_instances                  | table | kogito
 public | event_types                            | table | kogito
 public | kie_flyway_history_runtime_persistence | table | kogito
 public | process_instances                      | table | kogito
"""

DDL = """
CREATE TABLE process_instances
(
    id              character(36)     NOT NULL,
    payload         bytea             NOT NULL,
    process_id      character varying NOT NULL,
    version         bigint,
    process_version character varying,
    CONSTRAINT process_instances_pkey PRIMARY KEY (id)
);
"""

ROWS = """
$ curl -s ... -d '{"orderId":"S-1","customer":"anna"}' localhost:8080/shop
$ curl -s ... -d '{"orderId":"S-2","customer":"jan"}' 'localhost:8080/shop?businessKey=S-2'

pers=# select id, process_id, process_version, version, length(payload) bytes
         from process_instances;
                  id                  | process_id | process_version | version | bytes
--------------------------------------+------------+-----------------+---------+-------
 9be4b811-ea52-4900-a764-d3c8413c29ed | shop       | 1.0             |       0 |   528
 0273b7ef-4054-4047-845f-53b16b3c6939 | shop       | 1.0             |       0 |   532

pers=# select * from event_types;
         process_instance_id          | event_type
--------------------------------------+------------
 9be4b811-ea52-4900-a764-d3c8413c29ed | paid
 0273b7ef-4054-4047-845f-53b16b3c6939 | paid
"""

PAYLOAD = """
pers=# select encode(payload, 'escape') from process_instances where id = '0273b7ef-...';
..BPMN..shop.$0273b7ef-4054-4047-845f-53b16b3c6939*.S-2:.Shop order@...
..customer..java.lang.String.8./type.googleapis.com/google.protobuf.StringValue....jan
..orderId..java.lang.String.8./type.googleapis.com/google.protobuf.StringValue....S-2
..status..java.lang.String.?./type.googleapis.com/google.protobuf.StringValue....registered
..wait.S.Qtype.googleapis.com/org.jbpm.flow.serialization.protobuf.EventNodeInstanceContent ...
"""

LIFE = """
# restart usługi
$ curl -s localhost:8080/shop
[{"id":"0273b7ef-...","orderId":"S-2","customer":"jan","status":"registered",...},
 {"id":"9be4b811-...","orderId":"S-1","customer":"anna","status":"registered",...}]

# sygnał paid do S-1: instancja czeka teraz na zadanie Ship
$ curl -s -X POST localhost:8080/shop/9be4b811-.../paid
pers=# select version, length(payload) from process_instances where id = '9be4b811-...';
0|1029
pers=# select * from event_types;
0273b7ef-4054-4047-845f-53b16b3c6939|paid

# zakończenie zadania Ship: instancja się kończy
$ curl -s -X POST -d '{}' 'localhost:8080/shop/9be4b811-.../Ship/2db79776-...?user=clerk'
pers=# select id, version from process_instances;
0273b7ef-4054-4047-845f-53b16b3c6939|0
$ curl -s -w ' %{http_code}' localhost:8080/shop/9be4b811-...
 404
"""
LIFE_EN = LIFE.replace('# restart usługi', '# restart the service').replace('# sygnał paid do S-1: instancja czeka teraz na zadanie Ship', '# signal paid to S-1: the instance now waits for the Ship task').replace('# zakończenie zadania Ship: instancja się kończy', '# complete the Ship task: the instance ends')

BKEY = """
pers=# select process_instance_id from business_key_mapping where business_key = 'S-2';
0273b7ef-4054-4047-845f-53b16b3c6939

$ curl -s localhost:8080/shop/S-2
{"message":"Invalid UUID string: S-2"}                                  # HTTP 400

$ curl -s ... -d '{"orderId":"S-2c"}' 'localhost:8080/shop?businessKey=S-2'   # HTTP 500
ERROR ... Error inserting process instance id: 9a6bd6ab-..., processId: shop
          processVersion: 1.0 business key: S-2
Caused by: org.postgresql.util.PSQLException: ERROR: duplicate key value violates
          unique constraint "business_key_mapping_pkey"
"""

ADDONS = """
<!-- zadania użytkownika (moduł 7) -->
<dependency>
  <groupId>org.jbpm</groupId>
  <artifactId>jbpm-addons-quarkus-usertask-storage-jpa</artifactId>
</dependency>

<!-- timery (moduł 8), wersje z kogito-apps-bom -->
<dependency>
  <groupId>org.kie</groupId>
  <artifactId>kogito-addons-quarkus-embedded-jobs</artifactId>
</dependency>
<dependency>
  <groupId>org.kie</groupId>
  <artifactId>kogito-addons-quarkus-embedded-jobs-jpa</artifactId>
</dependency>
"""
ADDONS_EN = ADDONS.replace('zadania użytkownika (moduł 7)', 'user tasks (module 7)').replace('timery (moduł 8), wersje z kogito-apps-bom', 'timers (module 8), versions from kogito-apps-bom')

RACE = """
# race.sh: nowa instancja, potem jednocześnie
#   PATCH {"note":"from A"}     na węźle :8080
#   PATCH {"customer":"from B"} na węźle :8081
# i odczyt instancji; 30 powtórzeń

200 200 {"id":"e5808fea-...","note":"from A","orderId":"R-1","customer":"from B",...}
200 200 {"id":"822370a2-...","note":null,"orderId":"R-2","customer":"from B",...}
200 500 {"id":"9782792b-...","note":"from A","orderId":"R-3","customer":null,...}
...
$ awk '{print $1,$2}' race1.txt | sort | uniq -c
     14 200 200
     12 200 500
      4 500 200
# z 14 par "200 200" w 10 jedna zmiana zniknęła

Caused by: org.postgresql.util.PSQLException: ERROR: duplicate key value violates
          unique constraint "event_types_pk"
"""
RACE_EN = RACE.replace('# race.sh: nowa instancja, potem jednocześnie', '# race.sh: a new instance, then at the same time').replace('na węźle', 'on node  ').replace('# i odczyt instancji; 30 powtórzeń', '# and read the instance back; 30 rounds').replace('# z 14 par "200 200" w 10 jedna zmiana zniknęła', '# in 10 of the 14 "200 200" pairs one change disappeared')

LOCK = """
$ java -Dkogito.persistence.optimistic.lock=true -jar target/quarkus-app/quarkus-run.jar
$ java -Dkogito.persistence.optimistic.lock=true -Dquarkus.http.port=8081 -jar ...
$ bash race.sh 30 > race2.txt; awk '{print $1,$2}' race2.txt | sort | uniq -c
      3 200 200
     21 200 500
      6 500 200
# zgubionych zmian przy "200 200": 0

ERROR ... org.kie.kogito.process.ProcessInstanceOptimisticLockingException:
          Process instance with id '...' updated or deleted by ot...

pers=# select version, count(*) from process_instances group by 1;
0|31      <- instancje z pierwszej próby, bez blokady
2|27
3|3
"""
LOCK_EN = LOCK.replace('# zgubionych zmian przy "200 200": 0', '# lost changes among "200 200": 0').replace('<- instancje z pierwszej próby, bez blokady', '<- instances from the first run, without the lock')

DOWN = """
$ docker stop kpg
$ curl -s -w ' %{http_code} %{time_total}' -d '{"orderId":"D-1"}' localhost:8080/shop
500 - Internal Server Error ...  500 0.125258

$ curl -s localhost:8080/q/health/ready                                # HTTP 503
{"status":"DOWN","checks":[
  {"name":"Processes","status":"UP","data":{"shop":"1.0"}},
  {"name":"Database connections health check","status":"DOWN",
   "data":{"<default>":"validation check failed for the default DataSource"}}]}

$ docker start kpg      # po 4 sekundach
$ curl -s -d '{"orderId":"D-2"}' localhost:8080/shop
{"id":"25fea542-...","note":null,"orderId":"D-2","customer":null,"status":"registered"}   # HTTP 201
$ curl -s localhost:8080/q/health/ready                                # HTTP 200
{"status":"UP", ...}
"""
DOWN_EN = DOWN.replace('# po 4 sekundach', '# after 4 seconds')
