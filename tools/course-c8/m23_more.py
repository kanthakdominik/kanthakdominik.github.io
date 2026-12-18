import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


METRICS_OUT = """
$ curl -s localhost:9600/actuator/prometheus | grep -E '^(zeebe_health|zeebe_log_appender_last_committed_position|zeebe_exporter_last_(updated_)?exported_position|zeebe_backpressure_requests_limit|zeebe_pending_incidents|disk_free_bytes)'
disk_free_bytes{path="/usr/local/camunda/."}                                   3.820394496E10
zeebe_backpressure_requests_limit{partition="1"}                               100.0
zeebe_exporter_last_exported_position{exporter="rdbms",partition="1"}          1528.0
zeebe_exporter_last_updated_exported_position{exporter="rdbms",partition="1"}  1528.0
zeebe_health{partition="1"}                                                    1.0
zeebe_log_appender_last_committed_position{partition="1"}                      1528.0
zeebe_pending_incidents{partition="1"}                                         0.0
"""

ACTUATOR_OUT = """
$ curl -s localhost:9600/actuator/health/readiness
{"status":"UP","components":{"brokerReady":{"status":"UP"},"nodeIdProviderReady":{"status":"UP"},
 "readinessState":{"status":"UP"},"schemaReadinessCheck":{"status":"UP"}}}
$ curl -s localhost:9600/actuator/partitions
{"1":{"role":"LEADER","processedPosition":232,"streamProcessorPhase":"PROCESSING",
      "exporterPhase":"EXPORTING","exportedPosition":248, "health":{"status":"HEALTHY", ...}}}
"""

PROMQL = """
# export really persisted? (lag in log positions)
zeebe_log_appender_last_committed_position
  - on(partition) zeebe_exporter_last_updated_exported_position  > 10000
# or the persisted position is missing altogether
absent(zeebe_exporter_last_updated_exported_position)
# partition unhealthy
min by (partition) (zeebe_health) < 1
"""

MISMATCH_OUT = """
health: UP, partition HEALTHY, readiness UP
zeebe_log_appender_last_committed_position   2212
zeebe_exporter_last_exported_position        2212     <- looks perfect
zeebe_exporter_last_updated_exported_position   (missing)
zeebe_rdbms_exporter_flush_latency_seconds_count  0
search for instances: 0

ERROR DefaultExecutionQueue - Error while executing queue (69 items)
ExporterPositionMismatchException: Exporter position mismatch for partition 1:
expected 1458 but found -1 in the database.
"""

DISK_OUT = """
WARN  Out of disk space. Current available 38202691584 bytes. Minimum needed 42949672960 bytes.

POST /v2/deployments          503 RESOURCE_EXHAUSTED "Cannot accept requests for partition 1. Broker is out of disk space"
POST /v2/process-instances    503 RESOURCE_EXHAUSTED "Expected to handle request, but all retries have been exhausted"
POST /v2/jobs/activation      503 RESOURCE_EXHAUSTED "... at least one broker returned 'RESOURCE_EXHAUSTED'"
POST /v2/process-definitions/search   200

zeebe_health            0.0
/actuator/health        DOWN
/actuator/health/readiness   UP
/actuator/health/liveness    UP
"""

BACKUP_ENV = """
CAMUNDA_DATA_PRIMARYSTORAGE_BACKUP_STORE=FILESYSTEM          # S3, GCS, AZURE in production
CAMUNDA_DATA_PRIMARYSTORAGE_BACKUP_FILESYSTEM_BASEPATH=/backup
"""

BACKUP_OUT = """
$ curl -XPOST -H 'Content-Type: application/json' -d '{"backupId":100}' localhost:9600/actuator/backupRuntime
{"backupId":100,"message":"A backup with id 100 has been scheduled.
 Use GET actuator/backups/100 to monitor the status."}                       [202]
$ curl localhost:9600/actuator/backupRuntime/100
{"backupId":100,"state":"COMPLETED","details":[{"partitionId":1,"state":"COMPLETED",
 "snapshotId":"93-1-232-248-0-66919059","checkpointPosition":249,"brokerVersion":"8.10.13"}]}
$ curl -XPOST ... -d '{"backupId":50}'
{"message":"Requested backup has ID 50. The latest backup has ID 100. The backup ID must be greater
 than the ID of previous backups that are completed, failed, or deleted."}  [409]
"""

RESTORE_OUT = """
$ docker run --rm -v c8data2:/usr/local/camunda/data -v ./bk:/backup --env-file bk.env \\
    --entrypoint /usr/local/camunda/bin/restore camunda/camunda:8.10.13 --backupId=100
INFO RestoreManager - Successfully restored partition 1 from PartitionRestore[backupIds=[100], ...]
INFO RestoreApp - Successfully restored physical tenants [default]          (6 s)

after starting the cluster on the restored volume:
jobs available: 5  [n = 1, 2, 3, 4, 5]        <- instances 6-10 came after the backup
search for instances: 0
ExporterPositionMismatchException: ... expected 248 but found -1 in the database.
"""

CONT_ENV = """
CAMUNDA_DATA_PRIMARYSTORAGE_BACKUP_CONTINUOUS=true
CAMUNDA_DATA_PRIMARYSTORAGE_BACKUP_SCHEDULE=PT30S           # PT1H is a sensible production value
CAMUNDA_DATA_PRIMARYSTORAGE_BACKUP_CHECKPOINTINTERVAL=PT5S  # marker checkpoints between backups
"""

CONT_OUT = """
03:12:14  pg_dump of the database   (exporter_position = 272, instances 1-5)
03:12:14  five more instances (6-10), the scheduler keeps taking backups (ids = epoch milliseconds)
--- cluster and database lost; database restored from the dump, empty broker volume ---
$ .../bin/restore            (no arguments)
INFO RestoreManager - Successfully restored partition 1 from
     PartitionRestore[backupIds=[1797563516831, 1797563546953], checkpointPosition=OptionalLong[364]]
after start:  search 10 instances, jobs 10, no position mismatch
"""

TAGS_OUT = """
$ git ls-remote --tags https://github.com/camunda/camunda.git | grep -E 'refs/tags/8\\.(8|9|10)\\.[0-9]+$'
8.8.0   2025-10-09  ...  8.8.50   2026-12-15
8.9.0   2026-04-07  ...  8.9.31   2026-12-01
8.10.0  2026-09-29  ...  8.10.13  2026-12-01
"""

UPGRADE_OUT = """
8.9.31 on PostgreSQL: 5 instances, one job activated (key 2251799813685323), stop
8.10.13 on the same volume and database: ready after 11 s
  Migrating partition group directory from 'raft-partition' to 'default'
  [RDBMS Schema] Running Liquibase migration          (44 -> 53 tables)
  Starting processing 23 migration tasks
POST /v2/jobs/2251799813685323/completion            204
GET  /actuator/upgradeReadiness
{"upgradeable":true,"physicalTenants":{"default":{
  "rdbmsSchemaMigrated":{"state":"MIGRATED","detail":"schema version 8.10.13 matches the application version"},
  "brokerVersionMigrated":{"state":"MIGRATED","detail":"every broker is running 8.10.13"},
  "exporterMigrated":{"state":"MIGRATED"},"rocksDbMigrated":{"state":"MIGRATED"}}}}
"""

DOWN_OUT = """
back to 8.9.31 on the migrated data:
  UnexpectedVersion: Topology file /usr/local/camunda/data/.topology.meta had version '2',
  but expected version '1'                                       -> exit after 9 s

8.8.50 (Elasticsearch) straight to 8.10.13:
  IncompatibleVersionException: Schema is not compatible with current version:
  SkippedMinorVersion[from=8.8.50, to=8.10.13]                    -> exit
then 8.9.31 on the same volume:  Topology file ... had version '2', but expected version '1'
then 8.8.50 again:               the same
"""

PL = [
# 1
f"""
<h3>Metryki na żywym klastrze</h3>
<p>Lokalny klaster 8.10.13 wystawia na porcie 9600 aż 528 różnych nazw metryk. Ten krótki wycinek wystarcza, żeby odpowiedzieć na pytanie, czy wszystko działa:</p>
{code("text", METRICS_OUT)}
<p>Dwie pozycje eksportu wyglądają na duplikat, ale nim nie są. <code>last_exported_position</code> to rekord, który eksporter dostał do ręki. <code>last_updated_exported_position</code> to pozycja, którą eksporter potwierdził po zapisaniu danych w magazynie drugorzędnym. Tylko ta druga mówi, że dane naprawdę są w bazie, i tylko ona pozwala brokerowi skrócić log. W lekcji o alertach zobaczysz, dlaczego ta różnica jest ważna.</p>
<p>Oprócz metryk warto znać kilka endpointów Actuatora, które przydają się przy diagnozie:</p>
{code("text", ACTUATOR_OUT)}
<p>Endpoint <code>/actuator/partitions</code> pokazuje rolę brokera w każdej partycji oraz pozycje przetwarzania i eksportu bez przekopywania się przez metryki. Lista <code>/actuator</code> zawiera też <code>backupRuntime</code>, <code>exporters</code> i <code>upgradeReadiness</code>, które wykorzystamy w dalszych lekcjach.</p>
""",
# 2
f"""
<h3>Gdy zdrowie kłamie: eksporter, który nic nie zapisuje</h3>
<p>Na lokalnym klastrze z bazą H2 w pamięci zrestartowałem kontener. Broker pamiętał, dokąd już eksportował, a świeża baza była pusta. Tak wyglądał klaster po restarcie, po utworzeniu dziesięciu nowych instancji:</p>
{code("text", MISMATCH_OUT)}
<p>Zdrowie klastra jest zielone, gotowość też, a metryka <code>last_exported_position</code> równa się pozycji zatwierdzonej, więc prosty alert na różnicę między nimi niczego nie zauważy. Wyszukiwanie zwraca zero instancji, a eksporter co pół sekundy zgłasza ten sam błąd. Zdradzają to dwie rzeczy: metryka potwierdzonej pozycji zniknęła, a licznik udanych zapisów do bazy stoi w miejscu. Dlatego alert na opóźnienie eksportu warto budować na potwierdzonej pozycji:</p>
{code("text", PROMQL)}
<h3>Pełny dysk: broker odmawia, a gotowość jest zielona</h3>
<p>Drugi eksperyment symulował pełny dysk. Ustawiłem próg wolnego miejsca dla przetwarzania na 40 GB przy 38 GB wolnego miejsca w kontenerze:</p>
{code("text", DISK_OUT)}
<p>Broker natychmiast przestał przyjmować wdrożenia, nowe instancje, a nawet aktywację jobów. Odczyt z magazynu drugorzędnego dalej działał. Metryka <code>zeebe_health</code> spadła do zera i ogólne zdrowie pokazało DOWN, ale sondy gotowości i żywotności dla Kubernetesa zostały zielone. Kubernetes nie zrestartuje takiego poda, i dobrze, bo restart nie zwolni miejsca. Ten stan musi więc złapać alert, a nie sonda.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Odrzucenia z powodu dysku wyglądają jak backpressure</b></div><p>Klient dostaje ten sam kod <code>RESOURCE_EXHAUSTED</code> co przy przeciążeniu. Worker z ponawianiem będzie więc próbował w nieskończoność. Zanim zaczniesz dodawać zasoby, sprawdź komunikat odpowiedzi i metrykę <code>disk_free_bytes</code>.</p></aside>
""",
# 3
f"""
<h3>Kopia brokera i odtworzenie, krok po kroku</h3>
<p>Kopie zapasowe brokera wymagają magazynu kopii. Do eksperymentu wystarczył system plików, w produkcji używa się S3, GCS albo Azure Blob:</p>
{code("bash", BACKUP_ENV)}
{code("text", BACKUP_OUT)}
<p>Kopia małego klastra była gotowa w ułamku sekundy i zajęła 129 MB, bo zawiera wstępnie zaalokowane segmenty logu. Identyfikator każdej kolejnej kopii musi być większy od poprzedniego. Komunikat w odpowiedzi odsyła do <code>actuator/backups/100</code>, ale ten adres zwraca 404: działa <code>actuator/backupRuntime/100</code>.</p>
<p>Odtworzenie robi osobna aplikacja <code>restore</code> z tego samego obrazu, uruchomiona na pustym wolumenie, gdy klaster jest zatrzymany. Po kopii utworzyłem jeszcze pięć instancji i odtworzyłem tylko brokera:</p>
{code("text", RESTORE_OUT)}
<p>Broker wrócił do stanu z chwili kopii, więc pięć późniejszych instancji przepadło. Wyszukiwanie pokazało jednak zero instancji, bo baza drugorzędna była pusta, a broker oczekiwał w niej pozycji 248. To jest właśnie niespójna kopia: każda część osobno jest poprawna, razem nie działają.</p>
<h3>Kopia ciągła z bazą relacyjną</h3>
<p>Przy magazynie drugorzędnym w bazie relacyjnej 8.10 rozwiązuje ten problem kopią ciągłą. Broker sam robi kopie według harmonogramu i wstawia punkty kontrolne do logu:</p>
{code("bash", CONT_ENV)}
{code("text", CONT_OUT)}
<p>Bazę zrzuciłem narzędziem <code>pg_dump</code> w dowolnej chwili, bez zatrzymywania czegokolwiek. Po odtworzeniu bazy aplikacja <code>restore</code> uruchomiona bez argumentów odczytała z niej pozycję eksportu i dobrała kopie brokera tak, żeby broker był co najmniej tak daleko jak baza. Po starcie eksporter dopisał do bazy brakujące instancje 6–10 i wszystko się zgadzało. Kolejność przestała mieć znaczenie, bo to broker dopasowuje się do bazy.</p>
""",
# 4
f"""
<h3>Jak często naprawdę wychodzą poprawki</h3>
<p>Tagi w repozytorium Camundy pokazują rytm wydań lepiej niż kalendarz:</p>
{code("text", TAGS_OUT)}
<p>Wersja 8.10 dostała trzynaście wydań poprawkowych w dziewięć tygodni, czyli mniej więcej jedno na tydzień. Wersja 8.8 po czternastu miesiącach ma ich pięćdziesiąt i dalej dostaje poprawki, mimo że wyszły już dwie nowsze wersje minor. Plan „patch co miesiąc” oznacza więc w praktyce przeskok o trzy lub cztery wydania poprawkowe naraz. To w porządku, bo w obrębie jednej wersji minor wydania poprawkowe można przeskakiwać, ale przed każdym przeskokiem warto przejrzeć uwagi do wydań w całym przeskakiwanym zakresie.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Przypinaj pełny numer obrazu</b></div><p>Tag <code>8.10</code> albo <code>latest</code> zmienia się co tydzień. W plikach values i Compose wpisuj pełną wersję, na przykład <code>8.10.13</code>, żeby aktualizacja była twoją decyzją, a nie skutkiem restartu poda.</p></aside>
""",
# 5
f"""
<h3>Upgrade 8.9 → 8.10 na prawdziwych danych</h3>
<p>Uruchomiłem 8.9.31 z bazą PostgreSQL i trwałym wolumenem, utworzyłem pięć instancji i aktywowałem jeden job. Potem zatrzymałem klaster i uruchomiłem 8.10.13 na tych samych danych:</p>
{code("text", UPGRADE_OUT)}
<p>Migracja zrobiła się sama przy starcie: zmieniła układ katalogów partycji, dodała dziewięć tabel w bazie i przekształciła stan silnika. Job aktywowany jeszcze przez starą wersję dał się zakończyć na nowej. Nowy endpoint <code>upgradeReadiness</code> zbiera stan wszystkich czterech migracji w jednym miejscu i dobrze nadaje się na ostatni krok listy kontrolnej po aktualizacji.</p>
<h3>Powrót w dół i przeskok wersji</h3>
<p>Dwa scenariusze, przed którymi ostrzega dokumentacja, sprawdziłem do końca:</p>
{code("text", DOWN_OUT)}
<table>
<thead><tr><th>Scenariusz</th><th>Co się stało</th><th>Wniosek</th></tr></thead>
<tbody>
<tr><td>8.10 → 8.9 po migracji</td><td>stara wersja nie rozumie nowego pliku topologii i kończy pracę</td><td>jedyna droga wstecz to odtworzenie kopii</td></tr>
<tr><td>8.8 → 8.10 bez 8.9</td><td>8.10 wykrywa przeskok i odmawia startu</td><td>ochrona działa, ale za późno</td></tr>
<tr><td>po nieudanym przeskoku</td><td>8.10 zdążyła przepisać plik topologii, więc nie startuje już ani 8.8, ani 8.9</td><td>wolumen nadaje się tylko do odtworzenia z kopii</td></tr>
</tbody>
</table>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Jedna pomyłka w tagu obrazu</b></div><p>Taki przeskok zdarza się przy literówce w pliku values albo przy środowisku testowym, które długo nie było aktualizowane. Odmowa startu wygląda niewinnie, ale dane po niej są już zmienione. Kopia zapasowa zrobiona tuż przed aktualizacją jest więc konieczna, a nie tylko zalecana.</p></aside>
""",
]

EN = [
# 1
f"""
<h3>Metrics on a live cluster</h3>
<p>A local 8.10.13 cluster exposes no fewer than 528 distinct metric names on port 9600. This short excerpt is enough to answer whether everything is working:</p>
{code("text", METRICS_OUT)}
<p>The two export positions look like duplicates, but they are not. <code>last_exported_position</code> is the record the exporter has been handed. <code>last_updated_exported_position</code> is the position the exporter confirmed after writing the data to secondary storage. Only the second one says the data is really in the database, and only it lets the broker truncate its log. The alerts lesson shows why the difference matters.</p>
<p>Besides metrics, a few Actuator endpoints are useful for diagnosis:</p>
{code("text", ACTUATOR_OUT)}
<p>The <code>/actuator/partitions</code> endpoint shows the broker's role in each partition and the processing and export positions without digging through metrics. The <code>/actuator</code> listing also contains <code>backupRuntime</code>, <code>exporters</code> and <code>upgradeReadiness</code>, which the following lessons use.</p>
""",
# 2
f"""
<h3>When health lies: an exporter that writes nothing</h3>
<p>On the local cluster with an in-memory H2 database I restarted the container. The broker remembered how far it had exported, while the fresh database was empty. This is the cluster after the restart, once ten new instances had been created:</p>
{code("text", MISMATCH_OUT)}
<p>Cluster health is green, so is readiness, and <code>last_exported_position</code> equals the committed position, so a simple alert on the difference between them notices nothing. Search returns zero instances and the exporter reports the same error every half second. Two things give it away: the confirmed-position metric has disappeared and the counter of successful database writes is not moving. That is why an export-lag alert should be built on the confirmed position:</p>
{code("text", PROMQL)}
<h3>A full disk: the broker refuses, readiness stays green</h3>
<p>The second experiment simulated a full disk. I set the free-space threshold for processing to 40 GB while the container had 38 GB free:</p>
{code("text", DISK_OUT)}
<p>The broker immediately stopped accepting deployments, new instances and even job activation. Reading from secondary storage still worked. The <code>zeebe_health</code> metric dropped to zero and overall health showed DOWN, but the Kubernetes readiness and liveness probes stayed green. Kubernetes will not restart such a pod, which is right, because a restart frees no space. This state has to be caught by an alert, not by a probe.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Disk rejections look like backpressure</b></div><p>The client gets the same <code>RESOURCE_EXHAUSTED</code> code as under overload, so a worker with retries will keep trying forever. Before you add resources, check the response message and the <code>disk_free_bytes</code> metric.</p></aside>
""",
# 3
f"""
<h3>A broker backup and a restore, step by step</h3>
<p>Broker backups need a backup store. A file system was enough for the experiment; production uses S3, GCS or Azure Blob:</p>
{code("bash", BACKUP_ENV)}
{code("text", BACKUP_OUT)}
<p>The backup of a small cluster was ready in a fraction of a second and took 129 MB, because it contains pre-allocated log segments. Each new backup ID must be greater than the previous one. The response message points to <code>actuator/backups/100</code>, but that address returns 404; <code>actuator/backupRuntime/100</code> is the one that works.</p>
<p>A restore is done by a separate <code>restore</code> application from the same image, run on an empty volume while the cluster is stopped. After the backup I created five more instances and restored only the broker:</p>
{code("text", RESTORE_OUT)}
<p>The broker went back to the state at the time of the backup, so the five later instances were lost. Search, however, showed zero instances, because the secondary database was empty while the broker expected position 248 in it. That is an inconsistent backup: each part is correct on its own, and together they do not work.</p>
<h3>Continuous backup with a relational database</h3>
<p>With secondary storage in a relational database, 8.10 solves this with continuous backup. The broker takes backups on a schedule and writes checkpoints into the log:</p>
{code("bash", CONT_ENV)}
{code("text", CONT_OUT)}
<p>I dumped the database with <code>pg_dump</code> at an arbitrary moment, without stopping anything. After the database was restored, the <code>restore</code> application, run without arguments, read the export position from it and picked broker backups so that the broker was at least as far ahead as the database. After the start the exporter wrote the missing instances 6–10 into the database and everything matched. The order no longer matters, because the broker adapts to the database.</p>
""",
# 4
f"""
<h3>How often patches really come out</h3>
<p>The tags in the Camunda repository show the release rhythm better than a calendar does:</p>
{code("text", TAGS_OUT)}
<p>Version 8.10 got thirteen patch releases in nine weeks, roughly one a week. Version 8.8 has fifty after fourteen months and still gets fixes, even though two newer minor versions are out. A "patch every month" plan therefore means jumping three or four patch releases at a time in practice. That is fine, because patch releases within one minor version can be skipped, but before each jump read the release notes across the whole skipped range.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Pin the full image version</b></div><p>The <code>8.10</code> or <code>latest</code> tag changes every week. Put the full version, for example <code>8.10.13</code>, in values and Compose files, so an upgrade is your decision rather than a side effect of a pod restart.</p></aside>
""",
# 5
f"""
<h3>An 8.9 → 8.10 upgrade on real data</h3>
<p>I ran 8.9.31 with PostgreSQL and a persistent volume, created five instances and activated one job. Then I stopped the cluster and started 8.10.13 on the same data:</p>
{code("text", UPGRADE_OUT)}
<p>The migration ran by itself at startup: it changed the partition directory layout, added nine tables to the database and converted the engine state. A job activated by the old version could be completed on the new one. The new <code>upgradeReadiness</code> endpoint gathers the state of all four migrations in one place and makes a good last step for a post-upgrade checklist.</p>
<h3>Going back down and skipping a version</h3>
<p>I tested the two scenarios the documentation warns about all the way through:</p>
{code("text", DOWN_OUT)}
<table>
<thead><tr><th>Scenario</th><th>What happened</th><th>Lesson</th></tr></thead>
<tbody>
<tr><td>8.10 → 8.9 after migration</td><td>the old version does not understand the new topology file and exits</td><td>the only way back is restoring a backup</td></tr>
<tr><td>8.8 → 8.10 without 8.9</td><td>8.10 detects the skip and refuses to start</td><td>the protection works, but too late</td></tr>
<tr><td>after the failed skip</td><td>8.10 had already rewritten the topology file, so neither 8.8 nor 8.9 starts any more</td><td>the volume is only good for a restore from backup</td></tr>
</tbody>
</table>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>One typo in an image tag</b></div><p>Such a skip happens through a typo in a values file or a test environment that has not been upgraded for a long time. The refusal to start looks harmless, but the data has already been changed. A backup taken right before the upgrade is therefore mandatory, not just recommended.</p></aside>
""",
]
