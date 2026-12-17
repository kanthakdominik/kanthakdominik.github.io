import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


ENV = """
CAMUNDA_DATA_SECONDARYSTORAGE_TYPE=rdbms
CAMUNDA_DATA_SECONDARYSTORAGE_RDBMS_URL=jdbc:h2:mem:camunda;DB_CLOSE_DELAY=-1
CAMUNDA_DATA_SECONDARYSTORAGE_RDBMS_USERNAME=sa
CAMUNDA_DATA_SECONDARYSTORAGE_RDBMS_PASSWORD=
CAMUNDA_SECURITY_INITIALIZATION_USERS_0_USERNAME=demo
CAMUNDA_SECURITY_INITIALIZATION_USERS_0_PASSWORD=demo
CAMUNDA_SECURITY_INITIALIZATION_USERS_0_NAME=Demo User
CAMUNDA_SECURITY_INITIALIZATION_USERS_0_EMAIL=demo@example.com
CAMUNDA_SECURITY_INITIALIZATION_DEFAULTROLES_ADMIN_USERS_0=demo
"""

RUN = """
$ docker run -d --name c8 -p 8080:8080 -p 26500:26500 -p 9600:9600 \\
    --env-file c8.env camunda/camunda:8.10.0
$ docker logs c8 | grep "Started Camunda"
Started Camunda using profiles: operate,tasklist,broker,admin,consolidated-auth
$ curl -s -o /dev/null -w "%{http_code}\\n" localhost:9600/actuator/health/readiness
200
"""

TOPOLOGY = """
$ curl -s -u demo:demo localhost:8080/v2/topology
{
    "brokers": [
        {
            "nodeId": 0,
            "host": "172.17.0.2",
            "port": 26501,
            "partitions": [
                { "partitionId": 1, "role": "leader", "health": "healthy", "state": "active" }
            ],
            "version": "8.10.0"
        }
    ],
    "clusterSize": 1,
    "partitionsCount": 1,
    "replicationFactor": 1,
    "gatewayVersion": "8.10.0"
}
"""

ENDPOINTS = """
$ for p in /operate /tasklist /admin /swagger-ui/index.html /v2/topology; do
    printf "%s " $p; curl -s -o /dev/null -w "%{http_code}\\n" localhost:8080$p; done
/operate 200
/tasklist 200
/admin 200
/swagger-ui/index.html 200
/v2/topology 401
$ docker stats --no-stream --format '{{.MemUsage}}' c8
645.2MiB / 15.71GiB
"""

LAG_PY = """
import json, time, urllib.request, base64
AUTH = 'Basic ' + base64.b64encode(b'demo:demo').decode()

def call(method, path, body=None):
    req = urllib.request.Request('http://localhost:8080' + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={'Authorization': AUTH, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req) as r:
        return json.load(r)

for run in range(3):
    t0 = time.time()
    pi = call('POST', '/v2/process-instances', {'processDefinitionId': 'hello', 'variables': {'run': run}})
    t1 = time.time()
    key = pi['processInstanceKey']
    polls = 0
    while True:
        polls += 1
        res = call('POST', '/v2/process-instances/search', {'filter': {'processInstanceKey': key}})
        if res['items']:
            break
        time.sleep(0.05)
    t2 = time.time()
    print(f"run {run}: create {int((t1-t0)*1000)} ms, key {key}, "
          f"visible in search after {int((t2-t1)*1000)} ms ({polls} queries), state {res['items'][0]['state']}")
"""

LAG_OUT = """
run 0: create 263 ms, key 2251799813685326, visible in search after 434 ms (2 queries), state ACTIVE
run 1: create 105 ms, key 2251799813685333, visible in search after 675 ms (5 queries), state ACTIVE
run 2: create 101 ms, key 2251799813685340, visible in search after 975 ms (7 queries), state ACTIVE
"""

LICENSE = """
WARN io.camunda.service.license.CamundaLicense - No license detected when one is expected.
     Please provide a license through the CAMUNDA_LICENSE_KEY environment variable.
"""

ES_DEFAULT = """
# without any configuration the image expects Elasticsearch
WARN io.camunda.search.connect.es.ElasticsearchConnector - Username and/or password for are empty.
$ curl -s -o /dev/null -w "%{http_code}\\n" localhost:9600/actuator/health/readiness
000        # still not ready after 182 s

# with the RDBMS settings from c8.env (H2 in memory)
INFO io.camunda.db.rdbms.LiquibaseSchemaManager - [RDBMS Schema] Running Liquibase migration with prefix ''.
ready after 16 s
"""

PL = [
r"""
<h3>Sprawdźmy to na działającym klastrze</h3>
<p>Rozdzielenie zapisu i odczytu łatwo zobaczyć samemu. Poniższy skrypt uruchamia instancję prostego procesu przez REST API v2, a potem od razu szuka jej przez API wyszukiwania i liczy, po ilu zapytaniach się pojawi. Proces ma jedno zadanie serwisowe bez workera, więc instancja zostaje aktywna:</p>
""" + code('python', LAG_PY) + code('text', LAG_OUT) + r"""
<ol>
<li><strong>Start instancji trwa około 100 ms.</strong> Silnik potwierdza zapis od razu, gdy zdarzenie trafi do logu partycji, i zwraca klucz instancji.</li>
<li><strong>Wyszukiwanie najpierw nic nie znajduje.</strong> W każdym przebiegu pierwsze zapytanie zwróciło pustą listę, a instancja pojawiła się dopiero po 0,4–1 sekundy.</li>
<li><strong>Opóźnienie nie jest stałe.</strong> Zależy od tego, kiedy eksporter przeniesie zdarzenia do magazynu odczytu, więc kod nie może zakładać konkretnej wartości.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Nie czytaj zaraz po zapisie</b></div><p>Kod, który tworzy instancję i od razu jej szuka, zadziała na wolnym komputerze programisty i zawiedzie pod obciążeniem. Klucz z odpowiedzi na start wystarcza do dalszych operacji. Jeśli naprawdę musisz poczekać na dane w wyszukiwaniu, ponawiaj zapytanie z limitem czasu, tak jak skrypt powyżej.</p></aside>
""",
r"""
<h3>Cała platforma w jednym kontenerze</h3>
<p>Do nauki wystarczy jeden obraz <code>camunda/camunda:8.10.0</code>. Zawiera Orchestration Cluster, czyli silnik, Operate, Tasklist, Admin i REST API. Kurs uruchamia go z małym plikiem konfiguracji, który ustawia magazyn danych i użytkownika <code>demo</code>; szczegóły tych ustawień omawia moduł 3:</p>
""" + code('text', RUN) + r"""
<p>Lista profili w logu to ta sama lista komponentów co w tabeli wyżej: <code>broker</code> to Zeebe, a <code>operate</code>, <code>tasklist</code> i <code>admin</code> to aplikacje webowe. Wszystkie działają w jednym procesie Javy i dzielą port 8080. Endpoint topologii pokazuje silnik od środka:</p>
""" + code('text', TOPOLOGY) + r"""
<table>
<thead><tr><th>Pole</th><th>Wartość lokalnie</th><th>Co znaczy</th></tr></thead>
<tbody>
<tr><td><code>clusterSize</code></td><td>1</td><td>Liczba brokerów; na produkcji zwykle 3 albo więcej</td></tr>
<tr><td><code>partitionsCount</code></td><td>1</td><td>Na ile niezależnych logów dzieli się praca; więcej partycji to więcej równoległości</td></tr>
<tr><td><code>replicationFactor</code></td><td>1</td><td>Ile kopii ma każda partycja; przy 1 awaria brokera oznacza utratę dostępności</td></tr>
<tr><td><code>role</code></td><td>leader</td><td>Broker, który przyjmuje zapisy dla partycji; pozostałe kopie są followerami</td></tr>
</tbody>
</table>
""" + code('text', ENDPOINTS) + r"""
<p>Aplikacje webowe odpowiadają od razu, a REST API bez logowania zwraca 401. Cały klaster po starcie zajmował około 650 MB pamięci, co pozwala uruchamiać go na laptopie obok IDE.</p>
""",
r"""
<h3>Self-Managed na własnym komputerze</h3>
<p>Lokalny klaster z kursu to właśnie Self-Managed. Działa bez licencji, ale przy każdym starcie zapisuje w logu ostrzeżenie, które na produkcji byłoby sygnałem do działania:</p>
""" + code('text', LICENSE) + r"""
<p>Druga rzecz, którą Self-Managed zostawia Tobie, to magazyn danych do odczytu. Obraz bez konfiguracji oczekuje Elasticsearcha i bez niego nie osiąga gotowości. Z relacyjną bazą H2 w pamięci, dostępną od 8.9 do celów deweloperskich, ten sam obraz był gotowy po 16 sekundach:</p>
""" + code('text', ES_DEFAULT) + r"""
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>H2 tylko do nauki</b></div><p>H2 w pamięci znika razem z kontenerem i nie nadaje się do niczego poza nauką i testami. Na serwerach Self-Managed wybierasz Elasticsearch, OpenSearch albo jedną z obsługiwanych baz relacyjnych, a decyzja wpływa na to, czy możesz używać Optimize, który relacyjnych baz nie obsługuje.</p></aside>
""",
r"""
<h3>Wersja widoczna w klastrze</h3>
<p>Wersję platformy najłatwiej sprawdzić w odpowiedzi endpointu topologii z poprzedniej lekcji. Pola <code>version</code> brokera i <code>gatewayVersion</code> pokazały 8.10.0, a log startu zawiera linię <code>Starting broker 0 version 8.10.0</code>. W klastrze z kilkoma brokerami podczas aktualizacji kroczącej przez chwilę widać różne wersje na różnych węzłach, dlatego przed kolejnym krokiem aktualizacji warto sprawdzić, czy wszystkie wróciły do tej samej.</p>
<table>
<thead><tr><th>Skąd</th><th>Co pokazuje</th></tr></thead>
<tbody>
<tr><td><code>GET /v2/topology</code></td><td>Wersję każdego brokera i bramy, role i zdrowie partycji</td></tr>
<tr><td>Log startu</td><td>Wersję brokera i aktywne profile</td></tr>
<tr><td><code>:9600/actuator/health</code></td><td>Zdrowie brokera i każdej partycji, bez logowania, dla sond Kubernetesa</td></tr>
</tbody>
</table>
""",
r"""
<h3>Środowisko kursu</h3>
<p>Wszystkie przykłady w rozbudowanych lekcjach powstały na jednym lokalnym klastrze uruchomionym z obrazu <code>camunda/camunda:8.10.0</code> i tego pliku konfiguracji. Wyniki w lekcjach pochodzą z prawdziwych uruchomień, więc identyfikatory, klucze i czasy u Ciebie będą inne, ale zachowanie powinno być takie samo:</p>
""" + code('properties', ENV) + r"""
<ol>
<li><strong>Zapisz plik jako <code>c8.env</code></strong> i uruchom kontener poleceniem z lekcji 2.</li>
<li><strong>Zaloguj się jako demo/demo</strong> w Operate, Tasklist i Admin pod <code>localhost:8080</code>.</li>
<li><strong>Do REST API używaj tego samego użytkownika</strong> przez Basic Auth, jak w skrypcie z lekcji 1.</li>
<li><strong>Restart kontenera czyści dane</strong>, bo H2 działa w pamięci. To wygodne do ćwiczeń, ale pamiętaj o tym, gdy coś nagle zniknie.</li>
</ol>
""",
]

EN = [
r"""
<h3>Let us check it on a running cluster</h3>
<p>The split between writing and reading is easy to see for yourself. The script below starts an instance of a simple process through REST API v2, then immediately looks for it through the search API and counts how many queries it takes to appear. The process has one service task with no worker, so the instance stays active:</p>
""" + code('python', LAG_PY) + code('text', LAG_OUT) + r"""
<ol>
<li><strong>Starting an instance takes about 100 ms.</strong> The engine confirms the write as soon as the event is in the partition log and returns the instance key.</li>
<li><strong>The search first finds nothing.</strong> In every run the first query returned an empty list, and the instance appeared only after 0.4–1 second.</li>
<li><strong>The delay is not constant.</strong> It depends on when the exporter moves events to the read store, so code must not assume any specific value.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>Do not read right after writing</b></div><p>Code that creates an instance and searches for it straight away will work on a developer's idle laptop and fail under load. The key from the start response is enough for further operations. If you really must wait for the data in search, retry the query with a time limit, as the script above does.</p></aside>
""",
r"""
<h3>The whole platform in one container</h3>
<p>For learning, a single <code>camunda/camunda:8.10.0</code> image is enough. It contains the Orchestration Cluster: the engine, Operate, Tasklist, Admin and the REST API. The course runs it with a small configuration file that sets the data store and a <code>demo</code> user; module 3 explains these settings:</p>
""" + code('text', RUN) + r"""
<p>The list of profiles in the log is the same list of components as in the table above: <code>broker</code> is Zeebe, and <code>operate</code>, <code>tasklist</code> and <code>admin</code> are the web applications. They all run in one Java process and share port 8080. The topology endpoint shows the engine from the inside:</p>
""" + code('text', TOPOLOGY) + r"""
<table>
<thead><tr><th>Field</th><th>Local value</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td><code>clusterSize</code></td><td>1</td><td>Number of brokers; usually 3 or more in production</td></tr>
<tr><td><code>partitionsCount</code></td><td>1</td><td>How many independent logs the work is split into; more partitions mean more parallelism</td></tr>
<tr><td><code>replicationFactor</code></td><td>1</td><td>How many copies each partition has; with 1, a broker failure means loss of availability</td></tr>
<tr><td><code>role</code></td><td>leader</td><td>The broker that accepts writes for the partition; the other copies are followers</td></tr>
</tbody>
</table>
""" + code('text', ENDPOINTS) + r"""
<p>The web applications answer at once, and the REST API returns 401 without a login. After startup the whole cluster used about 650 MB of memory, so you can run it on a laptop next to your IDE.</p>
""",
r"""
<h3>Self-Managed on your own computer</h3>
<p>The local cluster from this course is exactly Self-Managed. It runs without a licence, but on every start it writes a warning to the log that in production would be a call to action:</p>
""" + code('text', LICENSE) + r"""
<p>The second thing Self-Managed leaves to you is the read data store. Without configuration the image expects Elasticsearch and does not become ready without it. With an in-memory H2 relational database, available since 8.9 for development, the same image was ready after 16 seconds:</p>
""" + code('text', ES_DEFAULT) + r"""
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>H2 only for learning</b></div><p>In-memory H2 disappears with the container and is good for nothing beyond learning and tests. On Self-Managed servers you choose Elasticsearch, OpenSearch or one of the supported relational databases, and the choice affects whether you can use Optimize, which does not support relational databases.</p></aside>
""",
r"""
<h3>The version as the cluster reports it</h3>
<p>The easiest way to check the platform version is the topology endpoint response from the previous lesson. The broker's <code>version</code> and the <code>gatewayVersion</code> fields showed 8.10.0, and the startup log contains the line <code>Starting broker 0 version 8.10.0</code>. In a cluster with several brokers, during a rolling upgrade you briefly see different versions on different nodes, so before the next upgrade step it is worth checking that all of them are back on the same one.</p>
<table>
<thead><tr><th>Where</th><th>What it shows</th></tr></thead>
<tbody>
<tr><td><code>GET /v2/topology</code></td><td>The version of every broker and gateway, partition roles and health</td></tr>
<tr><td>Startup log</td><td>The broker version and active profiles</td></tr>
<tr><td><code>:9600/actuator/health</code></td><td>Health of the broker and every partition, without login, for Kubernetes probes</td></tr>
</tbody>
</table>
""",
r"""
<h3>The course environment</h3>
<p>All examples in the expanded lessons were made on one local cluster started from the <code>camunda/camunda:8.10.0</code> image with this configuration file. The results in the lessons come from real runs, so ids, keys and timings will differ for you, but the behaviour should be the same:</p>
""" + code('properties', ENV) + r"""
<ol>
<li><strong>Save the file as <code>c8.env</code></strong> and start the container with the command from lesson 2.</li>
<li><strong>Log in as demo/demo</strong> in Operate, Tasklist and Admin at <code>localhost:8080</code>.</li>
<li><strong>Use the same user for the REST API</strong> with Basic Auth, as in the script from lesson 1.</li>
<li><strong>Restarting the container wipes the data</strong>, because H2 runs in memory. That is handy for exercises, but remember it when something suddenly disappears.</li>
</ol>
""",
]
