import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


H2_YAML = """
# configuration/application-h2.yaml from the official 8.10 Docker Compose files
camunda:
  system:
    cpu-thread-count: "3"
    io-thread-count: "3"
  security:
    authentication:
      method: "basic"
      unprotectedApi: true
    authorizations:
      enabled: false
    initialization:
      users:
        - username: "demo"
          password: "demo"
      defaultRoles.admin.users:
        - "demo"
  data:
    secondary-storage:
      type: rdbms
      rdbms:
        url: jdbc:h2:file:./camunda-data/h2db
        flushInterval: PT0.5S
  mcp:
    enabled: true
"""

COMPOSE_FILES = """
$ git clone --depth 1 https://github.com/camunda/camunda-distributions
$ cd camunda-distributions/docker-compose/versions/camunda-8.10
$ docker compose -f docker-compose.yaml config --images
camunda/camunda:8.10.13
camunda/connectors-bundle:8.10.11
$ docker compose -f docker-compose-full.yaml config --services
mailpit camunda-data-init elasticsearch orchestration connectors postgres keycloak
identity hub-db hub hub-websockets optimize
"""

COMPOSE_UP = """
$ docker compose up -d
 Container orchestration Healthy
 Container connectors Started
# both services healthy after 45 s
$ docker compose ps
SERVICE         STATUS                    PORTS
connectors      Up 22 seconds (healthy)   0.0.0.0:8086->8080/tcp
orchestration   Up 43 seconds (healthy)   0.0.0.0:8080->8080/tcp, 0.0.0.0:9600->9600/tcp,
                                          0.0.0.0:26500->26500/tcp
$ docker stats --no-stream --format '{{.Name}} {{.MemUsage}}'
connectors 360.8MiB / 512MiB
orchestration 540MiB / 1GiB
"""

COMPOSE_DOWN = """
$ # three instances of "order" exist: ACTIVE, COMPLETED, TERMINATED
$ docker compose down && docker compose up -d       # 26 s until ready again
$ curl -s -H 'Content-Type: application/json' \\
    -d '{"filter":{"processDefinitionId":"order"}}' localhost:8080/v2/process-instances/search
3 instances: ACTIVE, COMPLETED, TERMINATED
$ docker volume ls
local     camunda-810_camunda
local     camunda-810_camunda-data
"""

PING_TASK = """
<bpmn:serviceTask id="Ping" name="Ask for the topology">
  <bpmn:extensionElements>
    <zeebe:taskDefinition type="io.camunda:http-json:1" retries="1" />
    <zeebe:ioMapping>
      <zeebe:input source="noAuth" target="authentication.type" />
      <zeebe:input source="GET" target="method" />
      <zeebe:input source="http://orchestration:8080/v2/topology" target="url" />
    </zeebe:ioMapping>
    <zeebe:taskHeaders>
      <zeebe:header key="resultExpression"
        value="={brokers: count(response.body.brokers), version: response.body.gatewayVersion,
                 status: response.status}" />
    </zeebe:taskHeaders>
  </bpmn:extensionElements>
</bpmn:serviceTask>
"""

PING_LOG = """
connectors | JobWorkerManager : Starting job worker: HTTP REST with type io.camunda:http-json:1
connectors | SpringConnectorJobHandler : Received job: 2251799813685800 of type: io.camunda:http-json:1

$ curl -s -H 'Content-Type: application/json' \\
    -d '{"processDefinitionId":"ping","awaitCompletion":true,"requestTimeout":20000}' \\
    localhost:8080/v2/process-instances
{"processDefinitionId":"ping","processDefinitionVersion":1,
 "variables":{"brokers":1,"version":"8.10.13","status":200},
 "processInstanceKey":"2251799813685902", ...}          # answered after 0.13 s
"""

MODELER_HEADER = """
<bpmn:definitions ...
    xmlns:zeebe="http://camunda.org/schema/zeebe/1.0"
    xmlns:modeler="http://camunda.org/schema/modeler/1.0"
    modeler:executionPlatform="Camunda Cloud"
    modeler:executionPlatformVersion="8.10.0">
"""

DEPLOY_ERRORS = """
# service task without zeebe:taskDefinition
400 INVALID_ARGUMENT: 'notype.bpmn': - Element: ReserveStock
    - ERROR: Must have exactly one 'zeebe:taskDefinition' extension element

# isExecutable="false"
400 INVALID_ARGUMENT: 'notexec.bpmn': - Element: definitions
    - ERROR: Must contain at least one executable process

# flow f2 deleted, but the task still lists <bpmn:outgoing>f2</bpmn:outgoing>
400 INVALID_ARGUMENT: 'noflow.bpmn': Unable to find a model element instance for id f2
"""

ORDER_XML = """
<bpmn:process id="order" name="Przyjęcie zamówienia" isExecutable="true">
  <bpmn:startEvent id="start" name="Zamówienie przyszło">
    <bpmn:outgoing>f1</bpmn:outgoing>
  </bpmn:startEvent>
  <bpmn:serviceTask id="ReserveStock" name="Zarezerwuj towar">
    <bpmn:extensionElements>
      <zeebe:taskDefinition type="reserve-stock" retries="3" />
    </bpmn:extensionElements>
    <bpmn:incoming>f1</bpmn:incoming>
    <bpmn:outgoing>f2</bpmn:outgoing>
  </bpmn:serviceTask>
  <bpmn:endEvent id="end" name="Zamówienie przyjęte">
    <bpmn:incoming>f2</bpmn:incoming>
  </bpmn:endEvent>
  <bpmn:sequenceFlow id="f1" sourceRef="start" targetRef="ReserveStock" />
  <bpmn:sequenceFlow id="f2" sourceRef="ReserveStock" targetRef="end" />
</bpmn:process>
<bpmndi:BPMNDiagram id="d1">
  <bpmndi:BPMNPlane id="p1" bpmnElement="order">
    <bpmndi:BPMNShape id="s_task" bpmnElement="ReserveStock">
      <dc:Bounds x="240" y="80" width="100" height="80" />
    </bpmndi:BPMNShape>
    ...
"""

VERSIONS = """
$ curl -s -F resources=@order.bpmn localhost:8080/v2/deployments
{"deploymentKey":"2251799813685419", "deployments":[{"processDefinition":{
  "processDefinitionId":"order","processDefinitionVersion":1,
  "resourceName":"order.bpmn","processDefinitionKey":"2251799813685420"}}]}

# the same file again
processDefinitionVersion 1, processDefinitionKey 2251799813685420   (nothing new)
# task renamed to "Zarezerwuj towar w magazynie"
processDefinitionVersion 2, processDefinitionKey 2251799813685470
# experiment: job type as an expression, type="=jobType"
processDefinitionVersion 3, processDefinitionKey 2251799813685472   (deployed without complaint)
"""

LATEST_TRAP = """
$ curl -s -H 'Content-Type: application/json' \\
    -d '{"processDefinitionId":"order","variables":{"orderId":"A-1001"}}' \\
    localhost:8080/v2/process-instances
{"processDefinitionVersion":3,"processInstanceKey":"2251799813685520", ...}

$ curl -s ... localhost:8080/v2/incidents/search
EXTRACT_VALUE_ERROR | Expected result of the expression 'jobType' to be 'STRING', but was 'NULL'.
  [NO_VARIABLE_FOUND] No variable found with name 'jobType' | ReserveStock
"""

PINNED = """
# a chosen version by id + version number
-d '{"processDefinitionId":"order","processDefinitionVersion":2,"variables":{"orderId":"A-1002"}}'
-> version 2, instance 2251799813685527
# an exact deployed definition by its key
-d '{"processDefinitionKey":"2251799813685420","variables":{"orderId":"A-1003"}}'
-> version 1, instance 2251799813685534
"""

ACTIVATE = """
$ curl -s -H 'Content-Type: application/json' \\
    -d '{"type":"reserve-stock","worker":"curl","timeout":60000,"maxJobsToActivate":1}' \\
    localhost:8080/v2/jobs/activation
{"jobs":[{
  "type":"reserve-stock", "worker":"curl", "retries":3,
  "processDefinitionId":"order", "processDefinitionVersion":2, "elementId":"ReserveStock",
  "variables":{"orderId":"A-1002"},
  "jobKey":"2251799813685533", "processInstanceKey":"2251799813685527",
  "deadline":1797528217297, "customHeaders":{}, ...}]}

$ curl -s -o /dev/null -w "%{http_code}" -H 'Content-Type: application/json' \\
    -d '{"variables":{"reserved":true}}' localhost:8080/v2/jobs/2251799813685533/completion
204
$ # the same call a second time
404 NOT_FOUND: Expected to complete job with key '2251799813685533', but no such job was found
"""

AFTER = """
GET /v2/process-instances/2251799813685527   ->  COMPLETED  2026-12-17T17:22:42.715Z
POST /v2/variables/search                    ->  orderId "A-1002", reserved true
POST /v2/element-instances/search            ->  start START_EVENT COMPLETED
                                                 ReserveStock SERVICE_TASK COMPLETED
                                                 end END_EVENT COMPLETED
POST /v2/process-instances/2251799813685520/cancellation   ->  204, state TERMINATED
"""

TIMEOUT = """
# job timeout 5 s; nobody completes the job taken by worker-A
17:23:12 worker-A after 0.0 s: [('2251799813685540', 'A-1003')]
17:23:18 worker-B after 6.0 s: [('2251799813685540', 'A-1003')]
17:23:20 worker-C after 2.0 s: []          # "requestTimeout": 2000
"""

PL = [
# 1 ─ Camunda 8 Run
r"""
<h3>Co dokładnie startuje lokalnie</h3>
<p>Camunda 8 Run i oficjalny lekki zestaw Docker Compose uruchamiają ten sam rdzeń: Orchestration Cluster z magazynem odczytu w pliku H2 obok niego oraz osobny proces konektorów. Najlepiej widać to w pliku konfiguracji, który Camunda publikuje dla wersji 8.10 razem z plikami Compose. Najważniejsze ustawienia wyglądają tak:</p>
""" + code('yaml', H2_YAML) + r"""
<table>
<thead><tr><th>Ustawienie</th><th>Co oznacza lokalnie</th><th>Co by oznaczało na serwerze</th></tr></thead>
<tbody>
<tr><td><code>unprotectedApi: true</code></td><td>REST API działa bez hasła, więc <code>curl</code> i workery nie potrzebują poświadczeń</td><td>każdy, kto dosięgnie portu 8080, może wdrażać procesy i kończyć joby</td></tr>
<tr><td><code>authorizations.enabled: false</code></td><td>użytkownik <code>demo</code> może wszystko, nie trzeba nadawać uprawnień</td><td>brak podziału na role, każdy zalogowany widzi każdą instancję</td></tr>
<tr><td><code>jdbc:h2:file:./camunda-data/h2db</code></td><td>dane przeżywają restart, bo leżą w pliku</td><td>H2 nie jest wspieraną bazą produkcyjną</td></tr>
<tr><td><code>cpu-thread-count: "3"</code></td><td>silnik zajmuje kilka wątków, laptop zostaje używalny</td><td>wartość dobiera się do liczby rdzeni i partycji</td></tr>
<tr><td><code>mcp.enabled: true</code></td><td>klaster wystawia serwer MCP dla asystentów AI</td><td>decyzja zespołu bezpieczeństwa</td></tr>
</tbody>
</table>
<p>Zwróć uwagę na pierwszą parę. Logowanie podstawowe jest włączone, ale API jest otwarte, a uprawnienia wyłączone. Do aplikacji webowych logujesz się jako <code>demo</code> z hasłem <code>demo</code>, natomiast wywołania REST przechodzą bez żadnego nagłówka. Dzięki temu wszystkie przykłady <code>curl</code> w tym module nie mają opcji <code>-u</code>.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Lokalna konfiguracja nie nadaje się na wspólny serwer</b></div><p>Zespoły czasem stawiają Camunda 8 Run albo lekki Compose na maszynie testowej dostępnej dla wszystkich. Z ustawieniami jak wyżej każdy w sieci firmowej może wdrożyć proces albo anulować cudze instancje. Na wspólnym środowisku wyłącz <code>unprotectedApi</code> i włącz autoryzacje, co pokazuje moduł o bezpieczeństwie.</p></aside>
""",
# 2 ─ Docker Compose
r"""
<h3>Oficjalne pliki Compose dla 8.10 w praktyce</h3>
<p>Pliki Compose leżą w repozytorium <code>camunda/camunda-distributions</code>, w osobnym katalogu dla każdej wersji. W katalogu 8.10 są trzy zestawy: lekki, pełny i sam Hub. Polecenie <code>config</code> pokazuje, co który z nich uruchomi, zanim pobierzesz choć jeden obraz:</p>
""" + code('text', COMPOSE_FILES) + r"""
<p>Lekki zestaw to dwa kontenery, pełny to dwanaście usług, w tym Elasticsearch, PostgreSQL dla Keycloaka i Huba, Keycloak, Identity i Optimize. Wersje obrazów nie są takie same: rdzeń ma 8.10.13, konektory 8.10.11, a Hub i Identity jeszcze inne numery poprawek. Każdy komponent wydaje poprawki we własnym rytmie, a plik <code>.env</code> w katalogu wersji trzyma pasujący zestaw.</p>
""" + code('text', COMPOSE_UP) + r"""
<p>Lekki zestaw był gotowy po 45 sekundach, z czego większość to start rdzenia; konektory czekają, aż rdzeń zgłosi zdrowie. Plik Compose ogranicza pamięć do 1 GB dla rdzenia i 512 MB dla konektorów. Konektory mają własny port 8086, bo to osobna aplikacja Spring Boot, która łączy się z klastrem jak każdy inny worker. Widać to w prostym procesie z konektorem REST, który pyta klaster o jego własną topologię:</p>
""" + code('xml', PING_TASK) + code('text', PING_LOG) + r"""
<p>Rdzeń utworzył joba typu <code>io.camunda:http-json:1</code>, kontener konektorów go pobrał, wykonał żądanie HTTP i zwrócił wynik przetworzony wyrażeniem FEEL. Dane trwają w nazwanych wolumenach, więc zatrzymanie i ponowne uruchomienie zestawu ich nie kasuje:</p>
""" + code('text', COMPOSE_DOWN) + r"""
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Czysty start to <code>down -v</code></b></div><p>Gdy chcesz zacząć od zera, na przykład przed nagraniem demonstracji, użyj <code>docker compose down -v</code>. Opcja <code>-v</code> usuwa wolumeny z danymi H2 i stanem brokera. Bez niej stare instancje, wersje procesów i użytkownicy wracają po każdym starcie.</p></aside>
""",
# 3 ─ Desktop Modeler i Camunda Hub
r"""
<h3>Co Modeler zapisuje w pliku i co sprawdza silnik</h3>
<p>Wybór platformy i wersji przy tworzeniu diagramu nie jest tylko ustawieniem edytora. Trafia do pliku jako dwa atrybuty w elemencie <code>definitions</code>, obok przestrzeni nazw <code>zeebe</code>, w której zapisuje się wszystkie ustawienia wykonawcze:</p>
""" + code('xml', MODELER_HEADER) + r"""
<p>Nazwa „Camunda Cloud” to historyczne oznaczenie platformy Camunda 8, używane także dla instalacji Self-Managed. Po atrybucie <code>executionPlatformVersion</code> Modeler poznaje, które właściwości pokazać i którym zestawem reguł sprawdzać model. Silnik tych atrybutów nie czyta. Przy wdrożeniu sam waliduje model i odrzuca cały plik, gdy coś się nie zgadza. Tak wyglądały odpowiedzi klastra 8.10 na trzy celowo zepsute wersje procesu z tego modułu:</p>
""" + code('text', DEPLOY_ERRORS) + r"""
<ol>
<li><strong>Odpowiedź wskazuje plik i element.</strong> Przy wdrożeniu wielu plików naraz od razu wiadomo, który z nich zawinił; pozostałe też nie zostały wdrożone, bo wdrożenie jest niepodzielne.</li>
<li><strong>Brak definicji zadania jest błędem wdrożenia.</strong> Silnik nie przyjmie zadania serwisowego, które nie mówi, jaki rodzaj pracy utworzyć. Ten sam błąd Modeler pokazuje na czerwono jeszcze przed wdrożeniem.</li>
<li><strong>Uszkodzony XML daje mniej czytelne komunikaty.</strong> Odwołanie do nieistniejącego przepływu to „Unable to find a model element instance”, bez nazwy elementu, który się do niego odwołuje. Takie błędy powstają przy ręcznej edycji XML albo złym scalaniu w Git.</li>
</ol>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Pliki BPMN scalaj w Modelerze, nie w edytorze tekstu</b></div><p>Konflikt w pliku BPMN rozwiązany ręcznie łatwo zostawia osierocone odwołania <code>incoming</code> i <code>outgoing</code>. Bezpieczniej wybrać jedną wersję pliku, otworzyć ją w Modelerze i nanieść drugą zmianę na diagramie. Pomaga też potok CI, który wdraża modele na tymczasowy klaster albo uruchamia testy z modułu 20.</p></aside>
""",
# 4 ─ Pierwszy proces: model
r"""
<h3>Cały plik i to, czego w nim nie widać</h3>
<p>Plik z Modelera ma dwie części. Pierwsza opisuje proces, druga, <code>BPMNDiagram</code>, opisuje wyłącznie wygląd: współrzędne kształtów i punkty linii. Silnik wykonuje tylko pierwszą część, ale bez drugiej Operate nie narysuje diagramu.</p>
""" + code('xml', ORDER_XML) + r"""
<table>
<thead><tr><th>Element</th><th>Rola przy wykonaniu</th></tr></thead>
<tbody>
<tr><td><code>id="order"</code></td><td>id procesu, którym uruchamiasz instancje; zmiana id tworzy nowy, osobny proces</td></tr>
<tr><td><code>isExecutable="true"</code></td><td>bez tego silnik odrzuca plik, bo nie ma w nim nic do wykonania</td></tr>
<tr><td><code>id="ReserveStock"</code></td><td>id elementu widoczne w Operate, w incydentach i w odpowiedzi joba jako <code>elementId</code></td></tr>
<tr><td><code>type="reserve-stock"</code></td><td>nazwa rodzaju pracy, po której workery pobierają joby</td></tr>
<tr><td><code>retries="3"</code></td><td>ile razy worker może zgłosić błąd, zanim powstanie incydent</td></tr>
<tr><td><code>incoming</code>, <code>outgoing</code>, <code>sequenceFlow</code></td><td>połączenia; muszą się zgadzać po obu stronach</td></tr>
</tbody>
</table>
<p>Typ zadania nie musi być stałym tekstem. Atrybut zaczynający się od znaku równości jest wyrażeniem FEEL liczonym w chwili, gdy token dociera do zadania, więc <code>type="=jobType"</code> wybiera rodzaj pracy na podstawie zmiennej. Silnik przyjmuje taki model bez zastrzeżeń, bo w chwili wdrożenia nie wie, jakie zmienne będą miały instancje. Kłopot pojawia się dopiero przy wykonaniu, co pokazuje następna lekcja.</p>
""" + code('text', VERSIONS) + r"""
<p>Ponowne wdrożenie niezmienionego pliku nie tworzy nowej wersji; silnik porównuje treść i zwraca istniejącą definicję z tym samym kluczem. Każda zmiana, nawet sama nazwa zadania, daje nową wersję z nowym kluczem. Dzięki temu potok CI może wdrażać przy każdym przebiegu bez mnożenia wersji.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Wykrywanie duplikatów domyślnie</b></div><p>W C7 pomijanie niezmienionych zasobów trzeba było włączyć, na przykład opcją <code>enableDuplicateFiltering</code> przy wdrożeniu z kodu. W C8 silnik robi to zawsze, a wersja rośnie tylko wtedy, gdy zmieniła się treść pliku.</p></aside>
""",
# 5 ─ Pierwszy proces: wdrożenie i uruchomienie
r"""
<h3>Najnowsza wersja to ta, którą wdrożono ostatnio</h3>
<p>Po trzech wdrożeniach z poprzedniej lekcji uruchamiamy instancję tak, jak w większości przykładów, podając samo id procesu:</p>
""" + code('text', LATEST_TRAP) + r"""
<p>Instancja wystartowała z wersji 3, czyli z eksperymentu z typem zadania jako wyrażeniem, i od razu dostała incydent, bo nie ma zmiennej <code>jobType</code>. Samo id procesu oznacza zawsze najnowszą wersję, niezależnie od tego, czy była wdrożona celowo. Gdy trzeba trzymać się konkretnej wersji, podaj jej numer albo klucz definicji:</p>
""" + code('text', PINNED) + r"""
<h3>Worker ręcznie, czyli job z bliska</h3>
<p>Zanim moduł 9 pokaże workera w Spring Boot, warto raz obsłużyć joba ręcznie przez REST. Widać wtedy dokładnie, co worker dostaje i co odsyła:</p>
""" + code('text', ACTIVATE) + r"""
<ol>
<li><strong>Aktywacja zwraca joba razem ze zmiennymi.</strong> Worker dostaje klucz joba, kontekst (proces, wersja, element) i zmienne instancji, w tym <code>orderId</code>.</li>
<li><strong>Zakończenie odsyła nowe zmienne.</strong> Odpowiedź 204 nie ma treści; zmienna <code>reserved</code> trafia do instancji, a token idzie dalej.</li>
<li><strong>Drugie zakończenie dostaje 404.</strong> Job po zakończeniu przestaje istnieć. Worker, który ponawia zakończenie po błędzie sieci, musi traktować 404 jako sygnał, że praca już została zaliczona.</li>
</ol>
""" + code('text', AFTER) + r"""
<p>Aktywowany job jest zarezerwowany dla workera na czas <code>timeout</code>. Jeśli worker go nie zakończy, po tym czasie job wraca do puli. Aktywacja działa też jak długie odpytywanie: gdy nie ma pracy, żądanie czeka, aż się pojawi albo minie <code>requestTimeout</code>:</p>
""" + code('text', TIMEOUT) + r"""
<table>
<thead><tr><th>Parametr</th><th>Co zobaczyliśmy</th></tr></thead>
<tbody>
<tr><td><code>timeout</code> joba (5 s)</td><td>worker-B dostał tego samego joba, gdy worker-A go nie zakończył</td></tr>
<tr><td>długie odpytywanie</td><td>żądanie worker-B czekało 6 s i wróciło z jobem, zamiast od razu odpowiedzieć pustą listą</td></tr>
<tr><td><code>requestTimeout</code> (2 s)</td><td>worker-C dostał pustą listę po 2 s</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Za krótki timeout oznacza podwójną pracę</b></div><p>Jeśli praca trwa dłużej niż timeout joba, inny worker dostanie tego samego joba i wykona ją drugi raz, a zakończenie pierwszego workera skończy się błędem 404. Timeout ustawiaj z zapasem względem najdłuższego realnego czasu pracy, a samą pracę projektuj tak, żeby powtórzenie nie szkodziło.</p></aside>
""",
]

EN = [
# 1
r"""
<h3>What exactly starts locally</h3>
<p>Camunda 8 Run and the official lightweight Docker Compose set start the same core: the Orchestration Cluster with its read store in an H2 file next to it, plus a separate connectors process. The configuration file Camunda publishes for 8.10 alongside the Compose files shows it best. The key settings look like this:</p>
""" + code('yaml', H2_YAML) + r"""
<table>
<thead><tr><th>Setting</th><th>What it means locally</th><th>What it would mean on a server</th></tr></thead>
<tbody>
<tr><td><code>unprotectedApi: true</code></td><td>the REST API works without a password, so <code>curl</code> and workers need no credentials</td><td>anyone who can reach port 8080 can deploy processes and complete jobs</td></tr>
<tr><td><code>authorizations.enabled: false</code></td><td>user <code>demo</code> can do everything, no permissions to grant</td><td>no separation by role, every logged-in user sees every instance</td></tr>
<tr><td><code>jdbc:h2:file:./camunda-data/h2db</code></td><td>data survives a restart because it is in a file</td><td>H2 is not a supported production database</td></tr>
<tr><td><code>cpu-thread-count: "3"</code></td><td>the engine takes a few threads and the laptop stays usable</td><td>sized to the number of cores and partitions</td></tr>
<tr><td><code>mcp.enabled: true</code></td><td>the cluster exposes an MCP server for AI assistants</td><td>a decision for the security team</td></tr>
</tbody>
</table>
<p>Note the first pair. Basic login is on, but the API is open and authorizations are off. You log in to the web applications as <code>demo</code> with password <code>demo</code>, while REST calls go through without any header. That is why none of the <code>curl</code> examples in this module use <code>-u</code>.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The local configuration does not belong on a shared server</b></div><p>Teams sometimes put Camunda 8 Run or the lightweight Compose set on a test machine everyone can reach. With the settings above, anyone on the company network can deploy a process or cancel someone else's instances. On a shared environment, turn off <code>unprotectedApi</code> and turn on authorizations, as the security module shows.</p></aside>
""",
# 2
r"""
<h3>The official 8.10 Compose files in practice</h3>
<p>The Compose files live in the <code>camunda/camunda-distributions</code> repository, in a separate folder per version. The 8.10 folder has three sets: lightweight, full, and Hub on its own. The <code>config</code> command shows what each one will start before you pull a single image:</p>
""" + code('text', COMPOSE_FILES) + r"""
<p>The lightweight set is two containers; the full one is twelve services, including Elasticsearch, PostgreSQL for Keycloak and Hub, Keycloak, Identity and Optimize. Image versions differ: the core is 8.10.13, connectors 8.10.11, and Hub and Identity have other patch numbers again. Each component ships patches at its own pace, and the <code>.env</code> file in the version folder holds a matching set.</p>
""" + code('text', COMPOSE_UP) + r"""
<p>The lightweight set was ready after 45 seconds, mostly spent starting the core; connectors wait until the core reports healthy. The Compose file limits memory to 1 GB for the core and 512 MB for connectors. Connectors have their own port 8086 because they are a separate Spring Boot application that connects to the cluster like any other worker. A simple process with a REST connector that asks the cluster for its own topology shows this:</p>
""" + code('xml', PING_TASK) + code('text', PING_LOG) + r"""
<p>The core created a job of type <code>io.camunda:http-json:1</code>, the connectors container fetched it, made the HTTP request and returned the result shaped by a FEEL expression. Data lives in named volumes, so stopping and starting the set does not erase it:</p>
""" + code('text', COMPOSE_DOWN) + r"""
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A clean start is <code>down -v</code></b></div><p>When you want to start from scratch, for example before recording a demo, use <code>docker compose down -v</code>. The <code>-v</code> option removes the volumes with the H2 data and broker state. Without it, old instances, process versions and users come back on every start.</p></aside>
""",
# 3
r"""
<h3>What the Modeler writes to the file and what the engine checks</h3>
<p>Choosing a platform and version when you create a diagram is not just an editor setting. It goes into the file as two attributes on the <code>definitions</code> element, next to the <code>zeebe</code> namespace where all execution settings are stored:</p>
""" + code('xml', MODELER_HEADER) + r"""
<p>“Camunda Cloud” is the historical label of the Camunda 8 platform, used for Self-Managed installations as well. From <code>executionPlatformVersion</code> the Modeler knows which properties to show and which rule set to check the model against. The engine does not read these attributes. On deployment it validates the model itself and rejects the whole file when something is wrong. These were the 8.10 cluster's answers to three deliberately broken versions of this module's process:</p>
""" + code('text', DEPLOY_ERRORS) + r"""
<ol>
<li><strong>The answer names the file and the element.</strong> When deploying many files at once you know which one failed; the others were not deployed either, because a deployment is all or nothing.</li>
<li><strong>A missing task definition is a deployment error.</strong> The engine will not accept a service task that does not say what kind of work to create. The Modeler shows the same error in red before you deploy.</li>
<li><strong>Broken XML gives less readable messages.</strong> A reference to a missing flow is “Unable to find a model element instance”, without the name of the element that refers to it. Such errors come from hand-editing XML or a bad Git merge.</li>
</ol>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Merge BPMN files in the Modeler, not a text editor</b></div><p>A conflict in a BPMN file resolved by hand easily leaves orphaned <code>incoming</code> and <code>outgoing</code> references. It is safer to pick one version of the file, open it in the Modeler and redo the other change on the diagram. A CI pipeline that deploys models to a temporary cluster or runs the tests from module 20 helps too.</p></aside>
""",
# 4
r"""
<h3>The whole file and what you do not see in it</h3>
<p>A file from the Modeler has two parts. The first describes the process; the second, <code>BPMNDiagram</code>, describes only the look: shape coordinates and line points. The engine executes only the first part, but without the second Operate cannot draw the diagram.</p>
""" + code('xml', ORDER_XML) + r"""
<table>
<thead><tr><th>Element</th><th>Role at runtime</th></tr></thead>
<tbody>
<tr><td><code>id="order"</code></td><td>the process id you start instances with; changing it creates a new, separate process</td></tr>
<tr><td><code>isExecutable="true"</code></td><td>without it the engine rejects the file, as there is nothing to run</td></tr>
<tr><td><code>id="ReserveStock"</code></td><td>the element id seen in Operate, in incidents and in the job as <code>elementId</code></td></tr>
<tr><td><code>type="reserve-stock"</code></td><td>the name of the kind of work workers fetch jobs by</td></tr>
<tr><td><code>retries="3"</code></td><td>how many times a worker may report failure before an incident is raised</td></tr>
<tr><td><code>incoming</code>, <code>outgoing</code>, <code>sequenceFlow</code></td><td>connections; both sides must match</td></tr>
</tbody>
</table>
<p>The job type does not have to be fixed text. An attribute that starts with an equals sign is a FEEL expression evaluated when the token reaches the task, so <code>type="=jobType"</code> picks the kind of work from a variable. The engine accepts such a model without complaint, because at deployment time it cannot know what variables instances will have. The trouble only shows at runtime, as the next lesson demonstrates.</p>
""" + code('text', VERSIONS) + r"""
<p>Redeploying an unchanged file does not create a new version; the engine compares the content and returns the existing definition with the same key. Any change, even just a task name, gives a new version with a new key. A CI pipeline can therefore deploy on every run without multiplying versions.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>Duplicate detection by default</b></div><p>In C7 skipping unchanged resources had to be switched on, for example with <code>enableDuplicateFiltering</code> when deploying from code. In C8 the engine always does it, and the version only grows when the file content has changed.</p></aside>
""",
# 5
r"""
<h3>The latest version is the one deployed last</h3>
<p>After the three deployments from the previous lesson, we start an instance the way most examples do, with just the process id:</p>
""" + code('text', LATEST_TRAP) + r"""
<p>The instance started from version 3, the experiment with the job type as an expression, and immediately got an incident because there is no <code>jobType</code> variable. The process id alone always means the latest version, whether or not it was deployed on purpose. When you need to stick to a particular version, give its number or the definition key:</p>
""" + code('text', PINNED) + r"""
<h3>A worker by hand: a job up close</h3>
<p>Before module 9 shows a Spring Boot worker, it is worth handling a job by hand over REST once. You see exactly what a worker receives and what it sends back:</p>
""" + code('text', ACTIVATE) + r"""
<ol>
<li><strong>Activation returns the job with its variables.</strong> The worker gets the job key, the context (process, version, element) and the instance variables, including <code>orderId</code>.</li>
<li><strong>Completion sends new variables back.</strong> The 204 response has no body; the variable <code>reserved</code> goes into the instance and the token moves on.</li>
<li><strong>A second completion gets 404.</strong> Once completed, the job no longer exists. A worker that retries completion after a network error must treat 404 as a sign that the work has already been counted.</li>
</ol>
""" + code('text', AFTER) + r"""
<p>An activated job is reserved for the worker for the duration of <code>timeout</code>. If the worker does not complete it, the job returns to the pool after that time. Activation also works as long polling: when there is no work, the request waits until some appears or <code>requestTimeout</code> passes:</p>
""" + code('text', TIMEOUT) + r"""
<table>
<thead><tr><th>Parameter</th><th>What we saw</th></tr></thead>
<tbody>
<tr><td>job <code>timeout</code> (5 s)</td><td>worker-B got the same job because worker-A did not complete it</td></tr>
<tr><td>long polling</td><td>worker-B's request waited 6 s and returned with the job instead of answering with an empty list at once</td></tr>
<tr><td><code>requestTimeout</code> (2 s)</td><td>worker-C got an empty list after 2 s</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Too short a timeout means double work</b></div><p>If the work takes longer than the job timeout, another worker gets the same job and does the work a second time, and the first worker's completion fails with 404. Set the timeout with headroom over the longest real working time, and design the work so that a repeat does no harm.</p></aside>
""",
]
