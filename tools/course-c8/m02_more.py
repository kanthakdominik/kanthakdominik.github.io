import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


PG_RUN = """
$ docker network create c8net
$ docker run -d --name c8pg --network c8net -e POSTGRES_USER=camunda \\
    -e POSTGRES_PASSWORD=camunda -e POSTGRES_DB=camunda postgres:17
# pg.env = c8.env from module 1 with three lines changed:
CAMUNDA_DATA_SECONDARYSTORAGE_RDBMS_URL=jdbc:postgresql://c8pg:5432/camunda
CAMUNDA_DATA_SECONDARYSTORAGE_RDBMS_USERNAME=camunda
CAMUNDA_DATA_SECONDARYSTORAGE_RDBMS_PASSWORD=camunda
$ docker run -d --name c8 --network c8net -p 8080:8080 -p 9600:9600 \\
    --env-file pg.env camunda/camunda:8.10.0
ready after 16 s
$ docker exec c8pg psql -U camunda -tc "select count(*) from information_schema.tables
    where table_schema='public'"
    53
"""

PG_ROWS = """
$ psql -c "select * from exporter_position"
 partition_id |   exporter    | last_exported_position |       last_updated
--------------+---------------+------------------------+---------------------------
            1 | RdbmsExporter |                    208 | 2026-12-17 17:06:31.18462

$ psql -c "select process_instance_key, process_definition_id, state from process_instance"
 process_instance_key | process_definition_id | state
----------------------+-----------------------+--------
     2251799813685326 | hello                 | ACTIVE
     2251799813685333 | hello                 | ACTIVE
     2251799813685340 | hello                 | ACTIVE

$ psql -c "select flow_node_id, type, state from flow_node_instance limit 2"
 flow_node_id |     type     |   state
--------------+--------------+-----------
 start        | START_EVENT  | COMPLETED
 work         | SERVICE_TASK | ACTIVE

$ psql -c "select job_key, type, state, retries from job"
     job_key      | type |  state  | retries
------------------+------+---------+---------
 2251799813685332 | work | CREATED |       3
 ...
"""

PARTS_PY = """
import json, urllib.request, base64
AUTH = "Basic " + base64.b64encode(b"demo:demo").decode()

def post(path, body):
    req = urllib.request.Request("http://localhost:8080" + path, json.dumps(body).encode(),
        {"Content-Type": "application/json", "Authorization": AUTH})
    return json.load(urllib.request.urlopen(req))

for i in range(9):
    key = int(post("/v2/process-instances", {"processDefinitionId": "hello"})["processInstanceKey"])
    print(f"instance {i+1}: key {key}  partition {key >> 51}")
"""

PARTS_OUT = """
instance 1: key 2251799813685344  partition 1
instance 2: key 4503599627370499  partition 2
instance 3: key 6755399441055765  partition 3
instance 4: key 2251799813685350  partition 1
instance 5: key 4503599627370505  partition 2
instance 6: key 6755399441055771  partition 3
instance 7: key 2251799813685356  partition 1
instance 8: key 4503599627370511  partition 2
instance 9: key 6755399441055777  partition 3
"""

FORBIDDEN = """
# right after the cluster reported ready, every third request failed:
{"title":"FORBIDDEN","status":403,
 "detail":"Command 'CREATE' rejected with code 'FORBIDDEN': Insufficient permissions to perform
  operation 'CREATE_PROCESS_INSTANCE' on resource 'PROCESS_DEFINITION', required resource
  identifiers are one of '[*, hello]'"}

# broker log a few seconds later:
INFO CommandRedistributionScheduler - Retrying to distribute retriable command
     2251799813685252 (TENANT.CREATE) to partition 2 (Cycle: #1)
"""

NODE_ENV = """
# node1.env (node0 and node2 differ only in NODEID and ADVERTISEDHOST)
CAMUNDA_CLUSTER_SIZE=3
CAMUNDA_CLUSTER_REPLICATIONFACTOR=3
CAMUNDA_CLUSTER_PARTITIONCOUNT=3
CAMUNDA_CLUSTER_NODEID=1
CAMUNDA_CLUSTER_INITIALCONTACTPOINTS=c8-0:26502,c8-1:26502,c8-2:26502
CAMUNDA_CLUSTER_NETWORK_HOST=0.0.0.0
CAMUNDA_CLUSTER_NETWORK_ADVERTISEDHOST=c8-1
"""

CLUSTER_TOPO = """
clusterSize 3, partitionsCount 3, replicationFactor 3   (all three ready after 45 s)
node 0 c8-0  partition 1 leader    partition 2 follower  partition 3 follower
node 1 c8-1  partition 1 follower  partition 2 leader    partition 3 follower
node 2 c8-2  partition 1 follower  partition 2 follower  partition 3 leader
"""

FAILOVER_PY = """
import json, time, urllib.request, urllib.error, collections
BODY = json.dumps({"processDefinitionId": "hello"}).encode()
per_second = collections.defaultdict(collections.Counter)
t0 = time.time()
while time.time() - t0 < 45:
    req = urllib.request.Request("http://localhost:8081/v2/process-instances", BODY,
                                 {"Content-Type": "application/json"})
    sec = int(time.time() - t0)
    try:
        key = int(json.load(urllib.request.urlopen(req, timeout=10))["processInstanceKey"])
        per_second[sec][f"p{key >> 51}"] += 1          # which partition took it
    except urllib.error.HTTPError as e:
        per_second[sec][f"HTTP {e.code} {json.loads(e.read())['title']}"] += 1
for sec in sorted(per_second):
    print(f"{sec:3d} s  " + ", ".join(f"{k}: {v}" for k, v in sorted(per_second[sec].items())))
"""

FAILOVER_OUT = """
  8 s  p1: 14, p2: 13, p3: 14
  9 s  p1: 10, p2: 11, p3: 11
        <- docker kill c8-0 (leader of partition 1)
 10 s  HTTP 502 ABORTED: 1, p2: 4, p3: 3
 11 s  p2: 1, p3: 1
 12 s  p2: 1, p3: 1
 13 s  p2: 1, p3: 1
 14 s  p2: 1, p3: 1
 15 s  p1: 6, p2: 6, p3: 7
 16 s  p1: 15, p2: 14, p3: 14
 17 s  p1: 15, p2: 15, p3: 15

ABORTED -> Expected to handle request, but the connection was cut prematurely with the broker;
           the request may or may not have been accepted, and may not be safe to retry.

$ curl -s localhost:8081/v2/topology      # after the failover
node 1 c8-1  partition 1 leader    partition 2 leader    partition 3 follower
node 2 c8-2  partition 1 follower  partition 2 follower  partition 3 leader
"""

QUORUM_OUT = """
$ docker kill c8-2          # second of three brokers gone
$ curl -s -H 'Content-Type: application/json' -d '{"processDefinitionId":"hello"}' \\
    localhost:8081/v2/process-instances
{"title":"RESOURCE_EXHAUSTED","status":503,
 "detail":"Expected to handle request, but all retries have been exhausted"}   [1.01 s]
$ curl -s localhost:8081/v2/topology
node 1  partition 1 follower  partition 2 follower  partition 3 follower
$ curl -s -o /dev/null -w "%{http_code}" localhost:9601/actuator/health/readiness
200
$ docker start c8-0
first successful create 14 s after the restart
"""

DB_DOWN_OPEN = """
# open API for the experiment (never in production):
CAMUNDA_SECURITY_AUTHENTICATION_UNPROTECTEDAPI=true
CAMUNDA_SECURITY_AUTHORIZATIONS_ENABLED=false

$ docker stop c8pg                                   # 17:10:23
POST /v2/process-instances   200  0.20 s   key 2251799813685326
POST /v2/process-instances   200  0.05 s   key 2251799813685333
POST /v2/process-instances   200  0.03 s   key 2251799813685340
POST /v2/process-instances   200  0.03 s   key 2251799813685347
POST /v2/process-instances   200  0.04 s   key 2251799813685354
POST /v2/process-instances/search
  500  30.11 s  {"title":"INTERNAL","detail":"The search server was unable to process the request"}

$ docker start c8pg                                  # 17:11:17
17:11:19 rows in process_instance: 0
17:11:23 rows in process_instance: 0
17:11:25 rows in process_instance: 5
POST /v2/process-instances/search  ->  5 items, all ACTIVE
"""

DB_DOWN_AUTH = """
# the same experiment with basic authentication (user demo)
$ docker stop c8pg
POST /v2/process-instances           401  30.03 s
POST /v2/process-instances/search    401  30.01 s
GET  :9600/actuator/health           DOWN  (rdbmsStatus took 30003 ms to respond)
GET  :9600/actuator/health/readiness 200
$ docker start c8pg
GET  /v2/topology                    200   3 s after the database came back
"""

VAR_STORE = """
$ psql -c "select var_name, length(var_value) preview, length(var_full_value) full_len,
           is_preview from variable where var_name='pdf'"
 var_name | preview | full_len | is_preview
----------+---------+----------+------------
 pdf      |    8191 |  1048578 | t
 pdf      |    8191 |  3145730 | t
"""

FLOOD_PY = """
import json, sys, time, urllib.request, urllib.error, collections
from concurrent.futures import ThreadPoolExecutor
N, THREADS = int(sys.argv[1]), int(sys.argv[2])
BODY = json.dumps({"processDefinitionId": "hello"}).encode()
codes = collections.Counter()

def create(_):
    req = urllib.request.Request("http://localhost:8080/v2/process-instances", BODY,
                                 {"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=60).read(); return 200
    except urllib.error.HTTPError as e:
        return e.code

start = time.time()
with ThreadPoolExecutor(THREADS) as pool:
    codes.update(pool.map(create, range(N)))
took = time.time() - start
print(f"{N} requests, {THREADS} threads, {took:.1f} s, {codes[200]/took:.0f} creates/s")
for code, n in sorted(codes.items()): print(f"  HTTP {code}: {n}")
"""

FLOOD_OUT = """
$ python3 flood.py 5000 8
5000 requests, 8 threads, 9.2 s, 542 creates/s
  HTTP 200: 5000
$ python3 flood.py 5000 200
5000 requests, 200 threads, 5.3 s, 285 creates/s
  HTTP 200: 1514
  HTTP 503: 3486
  503: {"title":"RESOURCE_EXHAUSTED","status":503,
        "detail":"Expected to handle request, but all retries have been exhausted"}
"""

POLITE_PY = """
def create(_):
    delay, retries = 0.05, 0
    while True:
        req = urllib.request.Request(URL, BODY, {"Content-Type": "application/json"})
        try:
            urllib.request.urlopen(req, timeout=60).read()
            return retries
        except urllib.error.HTTPError as e:
            if e.code != 503:
                raise
            retries += 1
            time.sleep(delay + random.uniform(0, delay))   # wait with random jitter
            delay = min(delay * 2, 2.0)                      # double up to 2 s
"""

POLITE_OUT = """
$ python3 polite.py 10000 200
10000 instances created in 36.0 s (277/s), retries: 11926, max for one request: 14
$ python3 polite.py 10000 16
10000 instances created in 20.7 s (482/s), retries: 0, max for one request: 0
"""

METRICS = """
$ curl -s localhost:9600/actuator/prometheus | grep -E "dropped_request|received_request|requests_limit"
zeebe_backpressure_requests_limit{partition="1"} 56.0
zeebe_dropped_request_count_total{partition="1"} 24650.0
zeebe_received_request_count_total{partition="1"} 53932.0
"""

BIG_VARS = """
$ for mb in 1 3 5; do python3 -c "import json; print(json.dumps({'processDefinitionId':'hello',
    'variables':{'pdf':'x'*($mb*1024*1024)}}))" > big.json
  curl -s -H 'Content-Type: application/json' --data-binary @big.json \\
    localhost:8080/v2/process-instances; done
1 MB: {"processInstanceKey":"2251799813861017", ...}                     [200 0.10 s]
3 MB: {"processInstanceKey":"2251799813861024", ...}                     [200 0.15 s]
5 MB: {"title":"INVALID_ARGUMENT","status":400,
       "detail":"Request size is above configured maxMessageSize."}     [400 0.05 s]
"""

PL = [
# 1 ─ Orchestration Cluster z lotu ptaka
r"""
<h3>Zajrzyjmy do magazynu odczytu</h3>
<p>Podział na silnik i secondary storage najlepiej widać, gdy magazyn odczytu jest zwykłą bazą, do której można zajrzeć. W module 1 klaster trzymał dane w H2 w pamięci. Tym razem podłączamy go do PostgreSQL w osobnym kontenerze. Zmieniają się tylko trzy linie konfiguracji, a po starcie Camunda sama zakłada schemat:</p>
""" + code('text', PG_RUN) + r"""
<p>Pięćdziesiąt trzy tabele brzmią groźnie, ale układają się w kilka czytelnych grup. Każda odpowiada temu, co widać w aplikacjach webowych albo w wynikach wyszukiwania REST API:</p>
<table>
<thead><tr><th>Grupa</th><th>Przykładowe tabele</th><th>Kto z nich korzysta</th></tr></thead>
<tbody>
<tr><td>Definicje</td><td><code>process_definition</code>, <code>decision_definition</code>, <code>form</code>, <code>deployed_resource</code></td><td>Operate (lista procesów), wyszukiwanie definicji</td></tr>
<tr><td>Wykonanie</td><td><code>process_instance</code>, <code>flow_node_instance</code>, <code>variable</code>, <code>job</code>, <code>incident</code></td><td>Operate, wyszukiwanie instancji i incydentów</td></tr>
<tr><td>Zadania ludzi</td><td><code>user_task</code>, <code>candidate_user</code>, <code>candidate_group</code></td><td>Tasklist, wyszukiwanie zadań</td></tr>
<tr><td>Tożsamość</td><td><code>user_</code>, <code>roles</code>, <code>group_</code>, <code>authorizations</code>, <code>tenant</code></td><td>Admin, logowanie</td></tr>
<tr><td>Techniczne</td><td><code>exporter_position</code>, <code>databasechangelog</code>, <code>web_session</code></td><td>eksporter, migracje schematu, sesje przeglądarki</td></tr>
</tbody>
</table>
<p>Po uruchomieniu trzech instancji procesu <code>hello</code> z modułu 1 tabele wyglądają tak:</p>
""" + code('text', PG_ROWS) + r"""
<p>Każda instancja ma swój wiersz, każdy przebyty węzeł swój wpis w <code>flow_node_instance</code>, a zadanie serwisowe czeka jako job w stanie <code>CREATED</code> z trzema próbami. Tabela <code>exporter_position</code> mówi, do którego miejsca logu partycji 1 eksporter już doszedł. To jedyne miejsce, w którym obie strony się spotykają: silnik zapisuje log, eksporter czyta go od tej pozycji i zamienia zdarzenia na wiersze.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Tabele są do czytania przez Camundę, nie przez Ciebie</b></div><p>Kusi, żeby raporty budować wprost na tych tabelach. Ich układ jest jednak wewnętrzną sprawą Camundy i zmienia się między wersjami, o czym świadczy choćby tabela <code>databasechangelog</code> z migracjami Liquibase. Raporty i integracje opieraj na REST API albo na własnym eksporterze, a bazę traktuj jak pamięć podręczną Operate i Tasklist.</p></aside>
""",
# 2 ─ Partycje i log zdarzeń
r"""
<h3>Trzy partycje na jednym brokerze</h3>
<p>Liczbę partycji ustawia jedna zmienna, <code>CAMUNDA_CLUSTER_PARTITIONCOUNT=3</code>. Po starcie topologia pokazuje jednego brokera, który jest liderem wszystkich trzech partycji. Żeby zobaczyć, gdzie trafiają instancje, wystarczy klucz z odpowiedzi: górne bity klucza Zeebe to numer partycji, więc przesunięcie o 51 bitów w prawo go odsłania.</p>
""" + code('python', PARTS_PY) + code('text', PARTS_OUT) + r"""
<ol>
<li><strong>Rozkład jest ściśle po kolei.</strong> Gateway kieruje kolejne polecenia utworzenia instancji na partycje 1, 2, 3, 1, 2, 3 i tak dalej, bez patrzenia na zmienne czy definicję procesu.</li>
<li><strong>Klucz niesie adres.</strong> Każdy klucz z partycji 1 zaczyna się od 2251799…, z partycji 2 od 4503599…, z partycji 3 od 6755399…. Gdy później zakończysz joba albo zmienisz zmienną, gateway z samego klucza wie, do którego brokera wysłać polecenie.</li>
<li><strong>Definicja procesu jest wszędzie.</strong> Wdrożenie trafiło na partycję 1, a mimo to instancje na partycjach 2 i 3 startują. Wdrożenia są rozsyłane do wszystkich partycji, bo każda musi umieć wykonać proces samodzielnie.</li>
</ol>
<p>To rozsyłanie ma jednak swoją cenę, którą zobaczyliśmy przy pierwszym uruchomieniu. Zaraz po tym, jak klaster zgłosił gotowość, co trzecie żądanie kończyło się błędem uprawnień, choć użytkownik <code>demo</code> jest administratorem:</p>
""" + code('text', FORBIDDEN) + r"""
<p>Użytkownicy, role i uprawnienia też są danymi silnika. Powstają na partycji 1 i są rozsyłane do pozostałych, tak samo jak wdrożenia. Partycja 2 startowała dłużej, nie dostała tych danych za pierwszym razem i do czasu ponowienia odrzucała polecenia jako niedozwolone. Po około 20 sekundach rozsyłanie się powtórzyło i wszystkie dziewięć prób przeszło.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Gotowość klastra to nie gotowość wszystkich danych</b></div><p>Skrypty testowe i potoki CI często startują klaster i od razu uruchamiają procesy. Przy wielu partycjach pierwsze sekundy mogą przynieść błędy, które później nie wracają. Zamiast stałego <code>sleep</code> dodaj krótką pętlę rozgrzewającą: kilka utworzeń instancji z ponowieniem, aż wszystkie partycje odpowiedzą poprawnie.</p></aside>
""",
# 3 ─ Replikacja i odporność na awarie
r"""
<h3>Klaster trzech brokerów i awaria lidera</h3>
<p>Ten sam obraz uruchomiony trzy razy tworzy prawdziwy klaster. Każdy węzeł dostaje swój numer, adres, pod którym widzą go inni, i listę punktów kontaktowych. Wszystkie trzy korzystają z tego samego PostgreSQL jako magazynu odczytu:</p>
""" + code('text', NODE_ENV) + code('text', CLUSTER_TOPO) + r"""
<p>Liderzy rozłożyli się równo: każdy broker prowadzi jedną partycję i jest followerem dwóch pozostałych. Teraz skrypt tworzy instancje w pętli przez węzeł <code>c8-1</code> i co sekundę zapisuje, które partycje je przyjęły. W dziesiątej sekundzie zabijamy węzeł <code>c8-0</code>, lidera partycji 1:</p>
""" + code('python', FAILOVER_PY) + code('text', FAILOVER_OUT) + r"""
<ol>
<li><strong>Dokładnie jedno żądanie dostało błąd.</strong> To polecenie, które było w drodze do zabitego brokera. Odpowiedź <code>ABORTED</code> uczciwie mówi, że nie wiadomo, czy zostało przyjęte.</li>
<li><strong>Przez pięć sekund partycja 1 milczała.</strong> Pozostałe partycje przyjmowały instancje, a gateway przekierowywał na nie żądania przeznaczone dla partycji 1. Dlatego w tych sekundach widać po jednym utworzeniu na partycjach 2 i 3, a nie same błędy.</li>
<li><strong>Nowy lider pojawił się po około pięciu sekundach.</strong> Log węzła <code>c8-1</code> pokazuje „Transition to LEADER” o 17:14:46, pięć sekund po zabiciu <code>c8-0</code>. Od piętnastej sekundy wszystkie trzy partycje znów przyjmują instancje.</li>
<li><strong>Topologia nie pokazuje martwego węzła.</strong> Lista brokerów skurczyła się do dwóch, a <code>c8-1</code> jest teraz liderem dwóch partycji.</li>
</ol>
<p>Co się stanie, gdy padnie drugi broker? Na każdej partycji zostaje jedna kopia z trzech, więc nie ma większości i nie można wybrać lidera:</p>
""" + code('text', QUORUM_OUT) + r"""
<p>Ostatni węzeł przechodzi w stan follower dla wszystkich partycji i odrzuca każde polecenie tym samym kodem 503 <code>RESOURCE_EXHAUSTED</code>, którym sygnalizuje przeciążenie. Sonda gotowości wciąż zwraca 200, bo proces działa i odpowiada. Po ponownym uruchomieniu jednego brokera większość wraca, a pierwsze żądanie przeszło po 14 sekundach.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>503 nie mówi, co się stało</b></div><p>Utrata większości i zwykłe przeciążenie wyglądają dla klienta identycznie. Jeśli Twoja aplikacja dostaje 503 dłużej niż kilka sekund, nie zwiększaj tempa ponowień, tylko sprawdź topologię klastra. Monitoring powinien alarmować o partycji bez lidera, bo sonda gotowości tego nie wykryje.</p></aside>
""",
# 4 ─ Eksportery i secondary storage
r"""
<h3>Co się dzieje, gdy magazyn odczytu pada</h3>
<p>Skoro silnik nie czyta z secondary storage, powinien działać także wtedy, gdy baza odczytu jest niedostępna. Sprawdzimy to, zatrzymując kontener PostgreSQL. Żeby oddzielić silnik od logowania, w pierwszej próbie API jest otwarte, bez uwierzytelniania:</p>
""" + code('text', DB_DOWN_OPEN) + r"""
<p>Zapis działa dalej, i to bez spowolnienia: pięć instancji powstało w czasie od 30 do 200 milisekund każda. Wyszukiwanie czekało 30 sekund na połączenie z bazą i zwróciło błąd 500. Zdarzenia nie zginęły, tylko czekały w logu partycji. Gdy baza wróciła, eksporter po kilku sekundach podjął pracę od zapisanej pozycji i wszystkie pięć instancji pojawiło się w wynikach.</p>
<p>Druga próba, z normalnym logowaniem użytkownika <code>demo</code>, kończy się zupełnie inaczej:</p>
""" + code('text', DB_DOWN_AUTH) + r"""
<table>
<thead><tr><th>Operacja</th><th>API otwarte</th><th>Logowanie podstawowe</th></tr></thead>
<tbody>
<tr><td>Utworzenie instancji</td><td>działa, 30–200 ms</td><td>401 po 30 s</td></tr>
<tr><td>Wyszukiwanie</td><td>500 po 30 s</td><td>401 po 30 s</td></tr>
<tr><td>Ogólny stan <code>/actuator/health</code></td><td colspan="2">DOWN, wskaźnik bazy odpowiada po 30 s</td></tr>
<tr><td>Sonda gotowości</td><td colspan="2">200</td></tr>
<tr><td>Po powrocie bazy</td><td>eksport nadrabia zaległości w kilka sekund</td><td>API odpowiada po 3 s</td></tr>
</tbody>
</table>
<p>Przyczyna jest w tabelach z pierwszej lekcji. Użytkownicy i ich hasła są w tabeli <code>user_</code> magazynu odczytu, więc sprawdzenie loginu wymaga bazy. Silnik wciąż by przyjął polecenie, ale żądanie nie dochodzi do niego, bo odpada na uwierzytelnianiu.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Secondary storage jest na ścieżce krytycznej logowania</b></div><p>Przy logowaniu podstawowym albo sesjach przeglądarki awaria bazy odczytu zatrzymuje całe API, a nie tylko wyszukiwanie. Na produkcji magazyn odczytu potrzebuje więc tej samej dostępności co silnik. Logowanie przez zewnętrznego dostawcę OIDC opiera się na tokenach i nie potrzebuje tabeli użytkowników przy każdym żądaniu, co omawia moduł o bezpieczeństwie.</p></aside>
""",
# 5 ─ Backpressure i przepustowość
r"""
<h3>Backpressure na żywo</h3>
<p>Backpressure najłatwiej zobaczyć na jednym brokerze z jedną partycją. Skrypt wysyła zadaną liczbę żądań utworzenia instancji z zadanej liczby wątków i liczy kody odpowiedzi. Nic nie ponawia, więc widać surową reakcję klastra:</p>
""" + code('python', FLOOD_PY) + code('text', FLOOD_OUT) + r"""
<p>Osiem wątków utworzyło wszystkie instancje z prędkością 542 na sekundę. Dwieście wątków zostało w większości odrzuconych, a co ważniejsze, klaster utworzył w tym czasie prawie dwa razy mniej instancji na sekundę. Więcej równoległości dało mniej pracy, bo partycja traciła czas na przyjmowanie i odrzucanie żądań. Licznik odrzuceń widać w metrykach brokera:</p>
""" + code('text', METRICS) + r"""
<p>Wartość <code>zeebe_backpressure_requests_limit</code> to bieżący limit żądań w toku, który broker dopasowuje do zmierzonego opóźnienia. Przy 56 równoległych poleceniach na partycję dwieście wątków musiało dostawać odmowy. Teraz ta sama praca z ponowieniem po rosnącym odstępie z losowym rozrzutem:</p>
""" + code('python', POLITE_PY) + code('text', POLITE_OUT) + r"""
<table>
<thead><tr><th>Wariant</th><th>Utworzone</th><th>Czas</th><th>Ponowienia</th></tr></thead>
<tbody>
<tr><td>200 wątków bez ponowień</td><td>30% żądań</td><td>5,3 s na 5000</td><td>—</td></tr>
<tr><td>200 wątków z ponowieniem</td><td>100%</td><td>36,0 s na 10 000</td><td>11 926</td></tr>
<tr><td>16 wątków z ponowieniem</td><td>100%</td><td>20,7 s na 10 000</td><td>0</td></tr>
</tbody>
</table>
<p>Ponowienie z odstępem sprawia, że nic nie ginie. Najszybszy był jednak wariant z szesnastoma wątkami, który ani razu nie dotknął limitu. Rozsądna liczba równoległych żądań jest lepsza od dużej liczby uratowanej ponowieniami.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Zmierz, zanim ustawisz pulę</b></div><p>Zanim ustawisz liczbę wątków importu albo workera, puść krótki pomiar jak powyżej na środowisku testowym o tej samej wielkości co produkcja. Liczba, przy której odrzucenia zaczynają rosnąć, jest górną granicą. Na produkcji zostaw zapas, bo klaster obsługuje jednocześnie inne aplikacje.</p></aside>
""",
# 6 ─ Co architektura oznacza dla Twoich aplikacji
r"""
<h3>Limit rozmiaru sprawdzony w praktyce</h3>
<p>Ostatnia zasada z tabeli dotyczy rozmiaru danych. Sprawdźmy, gdzie leży granica, wysyłając przy starcie instancji jedną zmienną tekstową o rozmiarze 1, 3 i 5 MB:</p>
""" + code('text', BIG_VARS) + r"""
<p>Granica leży między 3 a 5 MB i wynika z domyślnego limitu wiadomości silnika, który wynosi 4 MB na całe polecenie. Odmowa jest natychmiastowa i czytelna. Gorzej z tym, co przeszło. Zmienna 3 MB trafiła do logu, będzie kopiowana przy replikacji na każdy broker, zapisywana w migawkach stanu i eksportowana do magazynu odczytu:</p>
""" + code('text', VAR_STORE) + r"""
<p>Magazyn odczytu trzyma krótki podgląd, 8191 znaków, do szybkich list w Operate, a obok pełną wartość. Ten sam tekst istnieje więc w kilku kopiach w kilku miejscach. Kilka takich instancji niczego nie zepsuje. Kilka tysięcy dziennie wyraźnie spowolni partycję i powiększy bazę.</p>
<h3>Co pokazały eksperymenty tego modułu</h3>
<table>
<thead><tr><th>Eksperyment</th><th>Wynik</th><th>Zasada dla aplikacji</th></tr></thead>
<tbody>
<tr><td>Trzy partycje, dziewięć instancji</td><td>rozkład 1, 2, 3 po kolei; klucz niesie numer partycji</td><td>Skala bierze się z wielu instancji, nie z jednej dużej.</td></tr>
<tr><td>Start klastra z wieloma partycjami</td><td>pierwsze sekundy z błędami 403 na jednej partycji</td><td>Rozgrzewka z ponowieniem w testach i CI.</td></tr>
<tr><td>Zabicie lidera</td><td>jeden błąd ABORTED, 5 s przerwy na partycji</td><td>Ponawiaj, a workery i wywołania rób idempotentne.</td></tr>
<tr><td>Utrata większości</td><td>503 na wszystko, gotowość nadal 200</td><td>Monitoruj liderów partycji, nie tylko sondy.</td></tr>
<tr><td>Awaria bazy odczytu</td><td>zapis działa, wyszukiwanie nie; z logowaniem podstawowym nic nie działa</td><td>Magazyn odczytu wymaga wysokiej dostępności.</td></tr>
<tr><td>Zalew żądaniami</td><td>więcej wątków, mniej instancji na sekundę</td><td>Ogranicz równoległość, ponawiaj z odstępem.</td></tr>
<tr><td>Zmienna 5 MB</td><td>400 <code>maxMessageSize</code></td><td>Dokumenty poza silnikiem, w procesie tylko odwołanie.</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Inne awarie, inne objawy</b></div><p>W C7 awaria bazy zatrzymywała wszystko naraz, bo silnik, historia i logowanie korzystały z jednej bazy. W C8 awarie są częściowe: może działać zapis bez odczytu, część partycji bez reszty albo silnik bez logowania. Dlatego monitoring C8 musi patrzeć na każdy z tych elementów osobno, a zespół utrzymania powinien przećwiczyć każdy z tych scenariuszy, zanim zdarzy się na produkcji.</p></aside>
""",
]

EN = [
# 1
r"""
<h3>A look inside the read store</h3>
<p>The split between the engine and secondary storage is easiest to see when the read store is an ordinary database you can query. In module 1 the cluster kept its data in in-memory H2. This time we connect it to PostgreSQL in a separate container. Only three configuration lines change, and Camunda creates the schema by itself on startup:</p>
""" + code('text', PG_RUN) + r"""
<p>Fifty-three tables sound intimidating, but they fall into a few clear groups. Each one matches something you see in the web applications or in REST API search results:</p>
<table>
<thead><tr><th>Group</th><th>Example tables</th><th>Who uses them</th></tr></thead>
<tbody>
<tr><td>Definitions</td><td><code>process_definition</code>, <code>decision_definition</code>, <code>form</code>, <code>deployed_resource</code></td><td>Operate (process list), definition search</td></tr>
<tr><td>Execution</td><td><code>process_instance</code>, <code>flow_node_instance</code>, <code>variable</code>, <code>job</code>, <code>incident</code></td><td>Operate, instance and incident search</td></tr>
<tr><td>Human tasks</td><td><code>user_task</code>, <code>candidate_user</code>, <code>candidate_group</code></td><td>Tasklist, task search</td></tr>
<tr><td>Identity</td><td><code>user_</code>, <code>roles</code>, <code>group_</code>, <code>authorizations</code>, <code>tenant</code></td><td>Admin, login</td></tr>
<tr><td>Technical</td><td><code>exporter_position</code>, <code>databasechangelog</code>, <code>web_session</code></td><td>the exporter, schema migrations, browser sessions</td></tr>
</tbody>
</table>
<p>After starting three instances of the <code>hello</code> process from module 1, the tables look like this:</p>
""" + code('text', PG_ROWS) + r"""
<p>Each instance has its own row, each node it passed has an entry in <code>flow_node_instance</code>, and the service task waits as a job in state <code>CREATED</code> with three retries. The <code>exporter_position</code> table records how far into the log of partition 1 the exporter has got. It is the only place where the two sides meet: the engine writes the log, and the exporter reads it from that position and turns events into rows.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>These tables are for Camunda to read, not you</b></div><p>It is tempting to build reports straight on these tables. Their layout is Camunda's internal business, though, and it changes between versions, as the <code>databasechangelog</code> table with its Liquibase migrations shows. Base reports and integrations on the REST API or on a custom exporter, and treat the database as a cache for Operate and Tasklist.</p></aside>
""",
# 2
r"""
<h3>Three partitions on one broker</h3>
<p>One variable sets the number of partitions: <code>CAMUNDA_CLUSTER_PARTITIONCOUNT=3</code>. After startup the topology shows a single broker leading all three partitions. To see where instances land, the key in the response is enough: the top bits of a Zeebe key hold the partition number, so a right shift by 51 bits reveals it.</p>
""" + code('python', PARTS_PY) + code('text', PARTS_OUT) + r"""
<ol>
<li><strong>Distribution is strictly round-robin.</strong> The gateway sends consecutive create commands to partitions 1, 2, 3, 1, 2, 3 and so on, without looking at variables or the process definition.</li>
<li><strong>The key carries an address.</strong> Every key from partition 1 starts with 2251799…, from partition 2 with 4503599…, from partition 3 with 6755399…. When you later complete a job or change a variable, the gateway knows from the key alone which broker to send the command to.</li>
<li><strong>The process definition is everywhere.</strong> The deployment went to partition 1, yet instances on partitions 2 and 3 start. Deployments are distributed to all partitions, because each must be able to run the process on its own.</li>
</ol>
<p>That distribution has a cost, which showed up on the first run. Right after the cluster reported ready, every third request failed with a permission error, even though the user <code>demo</code> is an administrator:</p>
""" + code('text', FORBIDDEN) + r"""
<p>Users, roles and permissions are engine data too. They are created on partition 1 and distributed to the others, just like deployments. Partition 2 took longer to start, missed that data the first time, and rejected commands as forbidden until the retry. After about 20 seconds the distribution was repeated and all nine attempts went through.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A ready cluster does not mean all data is ready</b></div><p>Test scripts and CI pipelines often start a cluster and immediately run processes. With several partitions the first seconds can bring errors that never come back later. Instead of a fixed <code>sleep</code>, add a short warm-up loop: a few instance creations with retry until every partition answers correctly.</p></aside>
""",
# 3
r"""
<h3>A three-broker cluster and a leader failure</h3>
<p>The same image started three times forms a real cluster. Each node gets its number, the address the others see it under, and a list of contact points. All three use the same PostgreSQL as their read store:</p>
""" + code('text', NODE_ENV) + code('text', CLUSTER_TOPO) + r"""
<p>Leaders are spread evenly: each broker leads one partition and follows the other two. Now a script creates instances in a loop through node <code>c8-1</code> and records every second which partitions accepted them. In the tenth second we kill node <code>c8-0</code>, the leader of partition 1:</p>
""" + code('python', FAILOVER_PY) + code('text', FAILOVER_OUT) + r"""
<ol>
<li><strong>Exactly one request got an error.</strong> It was the command on its way to the killed broker. The <code>ABORTED</code> response honestly says nobody knows whether it was accepted.</li>
<li><strong>Partition 1 was silent for five seconds.</strong> The other partitions kept accepting instances, and the gateway redirected requests meant for partition 1 to them. That is why those seconds show one creation each on partitions 2 and 3 rather than errors.</li>
<li><strong>A new leader appeared after about five seconds.</strong> The log of <code>c8-1</code> shows “Transition to LEADER” at 17:14:46, five seconds after <code>c8-0</code> was killed. From second fifteen all three partitions accept instances again.</li>
<li><strong>The topology does not show the dead node.</strong> The broker list shrank to two, and <code>c8-1</code> now leads two partitions.</li>
</ol>
<p>What happens when a second broker fails? Each partition is left with one copy out of three, so there is no majority and no leader can be elected:</p>
""" + code('text', QUORUM_OUT) + r"""
<p>The last node becomes a follower for every partition and rejects every command with the same 503 <code>RESOURCE_EXHAUSTED</code> it uses for overload. The readiness probe still returns 200, because the process is alive and answering. After one broker was restarted, the majority came back and the first request went through 14 seconds later.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A 503 does not say what happened</b></div><p>Loss of majority and plain overload look identical to the client. If your application gets 503 for more than a few seconds, do not retry faster; check the cluster topology. Monitoring should alert on a partition without a leader, because the readiness probe will not catch it.</p></aside>
""",
# 4
r"""
<h3>What happens when the read store goes down</h3>
<p>Since the engine does not read from secondary storage, it should keep working when the read database is unavailable. We test that by stopping the PostgreSQL container. To separate the engine from login, the first attempt uses an open API without authentication:</p>
""" + code('text', DB_DOWN_OPEN) + r"""
<p>Writes keep working, with no slowdown: five instances were created in 30 to 200 milliseconds each. The search waited 30 seconds for a database connection and returned a 500 error. No events were lost; they waited in the partition log. When the database came back, the exporter resumed after a few seconds from its stored position and all five instances appeared in the results.</p>
<p>The second attempt, with normal login as user <code>demo</code>, ends quite differently:</p>
""" + code('text', DB_DOWN_AUTH) + r"""
<table>
<thead><tr><th>Operation</th><th>Open API</th><th>Basic authentication</th></tr></thead>
<tbody>
<tr><td>Create instance</td><td>works, 30–200 ms</td><td>401 after 30 s</td></tr>
<tr><td>Search</td><td>500 after 30 s</td><td>401 after 30 s</td></tr>
<tr><td>Overall <code>/actuator/health</code></td><td colspan="2">DOWN, the database indicator answers after 30 s</td></tr>
<tr><td>Readiness probe</td><td colspan="2">200</td></tr>
<tr><td>After the database returns</td><td>export catches up in a few seconds</td><td>API answers after 3 s</td></tr>
</tbody>
</table>
<p>The reason is in the tables from the first lesson. Users and their passwords live in the <code>user_</code> table of the read store, so checking a login needs the database. The engine would still accept the command, but the request never reaches it because it fails at authentication.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Secondary storage is on the critical path of login</b></div><p>With basic authentication or browser sessions, a read-store outage stops the whole API, not just search. In production the read store therefore needs the same availability as the engine. Login through an external OIDC provider relies on tokens and does not need the user table on every request; the security module covers it.</p></aside>
""",
# 5
r"""
<h3>Backpressure live</h3>
<p>Backpressure is easiest to see on one broker with one partition. The script sends a given number of create requests from a given number of threads and counts the response codes. It retries nothing, so you see the cluster's raw reaction:</p>
""" + code('python', FLOOD_PY) + code('text', FLOOD_OUT) + r"""
<p>Eight threads created every instance at 542 per second. Two hundred threads were mostly rejected, and more importantly the cluster created almost half as many instances per second in that time. More parallelism produced less work, because the partition spent its time accepting and rejecting requests. The rejection counter is visible in the broker metrics:</p>
""" + code('text', METRICS) + r"""
<p>The value <code>zeebe_backpressure_requests_limit</code> is the current limit of in-flight requests, which the broker adjusts to the measured latency. At 56 concurrent commands per partition, two hundred threads had to be refused. Now the same work with retries after a growing, randomised delay:</p>
""" + code('python', POLITE_PY) + code('text', POLITE_OUT) + r"""
<table>
<thead><tr><th>Variant</th><th>Created</th><th>Time</th><th>Retries</th></tr></thead>
<tbody>
<tr><td>200 threads, no retries</td><td>30% of requests</td><td>5.3 s for 5000</td><td>—</td></tr>
<tr><td>200 threads with retries</td><td>100%</td><td>36.0 s for 10,000</td><td>11,926</td></tr>
<tr><td>16 threads with retries</td><td>100%</td><td>20.7 s for 10,000</td><td>0</td></tr>
</tbody>
</table>
<p>Retrying with a delay means nothing is lost. The fastest variant, though, was sixteen threads, which never hit the limit at all. A sensible number of parallel requests beats a large number rescued by retries.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Measure before you size a pool</b></div><p>Before you set the thread count of an import or a worker, run a short measurement like the one above on a test environment the same size as production. The count at which rejections start to rise is the upper bound. Leave headroom in production, because the cluster serves other applications at the same time.</p></aside>
""",
# 6
r"""
<h3>The size limit tested in practice</h3>
<p>The last rule in the table is about data size. Let us find the boundary by sending one text variable of 1, 3 and 5 MB when starting an instance:</p>
""" + code('text', BIG_VARS) + r"""
<p>The boundary lies between 3 and 5 MB and comes from the engine's default message limit of 4 MB for the whole command. The rejection is immediate and clear. What got through is the bigger problem. The 3 MB variable went into the log; it will be copied to every broker during replication, written into state snapshots, and exported to the read store:</p>
""" + code('text', VAR_STORE) + r"""
<p>The read store keeps a short preview of 8191 characters for quick lists in Operate, and the full value next to it. The same text therefore exists in several copies in several places. A few such instances break nothing. A few thousand a day will noticeably slow the partition down and grow the database.</p>
<h3>What this module's experiments showed</h3>
<table>
<thead><tr><th>Experiment</th><th>Result</th><th>Rule for applications</th></tr></thead>
<tbody>
<tr><td>Three partitions, nine instances</td><td>round-robin 1, 2, 3; the key carries the partition number</td><td>Scale comes from many instances, not one big one.</td></tr>
<tr><td>Starting a cluster with several partitions</td><td>first seconds with 403 errors on one partition</td><td>Warm up with retries in tests and CI.</td></tr>
<tr><td>Killing a leader</td><td>one ABORTED error, 5 s pause on the partition</td><td>Retry, and make workers and calls idempotent.</td></tr>
<tr><td>Loss of majority</td><td>503 for everything, readiness still 200</td><td>Monitor partition leaders, not just probes.</td></tr>
<tr><td>Read-store outage</td><td>writes work, search does not; with basic auth nothing works</td><td>The read store needs high availability.</td></tr>
<tr><td>Request flood</td><td>more threads, fewer instances per second</td><td>Limit parallelism, retry with a delay.</td></tr>
<tr><td>5 MB variable</td><td>400 <code>maxMessageSize</code></td><td>Documents outside the engine, only a reference in the process.</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>Different failures, different symptoms</b></div><p>In C7 a database outage stopped everything at once, because the engine, history and login shared one database. In C8 failures are partial: writes can work without reads, some partitions without the rest, or the engine without login. That is why C8 monitoring has to watch each of these parts separately, and the operations team should rehearse each scenario before it happens in production.</p></aside>
""",
]
