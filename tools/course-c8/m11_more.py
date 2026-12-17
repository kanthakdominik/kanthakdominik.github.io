import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


STARTER_FAIL = """
WARN Worker stockWorker#reserve failed to handle job ... sending fail command to broker   17:51:15.861
WARN Worker stockWorker#reserve failed to handle job ... sending fail command to broker   17:51:15.972
WARN Worker stockWorker#reserve failed to handle job ... sending fail command to broker   17:51:16.087
incident JOB_NO_RETRIES java.lang.IllegalStateException: ...
"""

HTTP_TABLE_PL = """
<table><thead><tr><th>Odpowiedź systemu zewnętrznego</th><th>Rodzaj</th><th>Co zgłasza worker</th></tr></thead><tbody>
<tr><td>timeout, 502, 503, 504, „connection refused”</td><td>chwilowa awaria</td><td>niepowodzenie z odstępem</td></tr>
<tr><td>429 Too Many Requests</td><td>chwilowa awaria</td><td>niepowodzenie z odstępem z nagłówka <code>Retry-After</code>, jeśli jest</td></tr>
<tr><td>404 klienta, 409 konflikt, 422 reguła biznesowa</td><td>przewidziany wynik</td><td>błąd BPMN z kodem, jeśli model ma na to ścieżkę</td></tr>
<tr><td>400 złe żądanie, 401, 403</td><td>problem do naprawy</td><td>niepowodzenie z ponowieniami 0, od razu incydent z czytelnym komunikatem</td></tr>
</tbody></table>
"""

HTTP_TABLE_EN = """
<table><thead><tr><th>External system's response</th><th>Kind</th><th>What the worker reports</th></tr></thead><tbody>
<tr><td>timeout, 502, 503, 504, "connection refused"</td><td>temporary outage</td><td>a failure with a back-off</td></tr>
<tr><td>429 Too Many Requests</td><td>temporary outage</td><td>a failure with the back-off from the <code>Retry-After</code> header, if present</td></tr>
<tr><td>404 for the customer, 409 conflict, 422 business rule</td><td>expected outcome</td><td>a BPMN error with a code, if the model has a path for it</td></tr>
<tr><td>400 bad request, 401, 403</td><td>a problem to fix</td><td>a failure with 0 retries, an incident straight away with a readable message</td></tr>
</tbody></table>
"""

BACKOFF_OUT = """
  0.1 s  activated, retries=3
  0.1 s  failed, retries left 2, backoff 2000 ms
  2.1 s  activated, retries=2
  2.1 s  failed, retries left 1, backoff 4000 ms
  6.2 s  activated, retries=1
  6.2 s  failed, retries left 0, backoff 0 ms
incident t JOB_NO_RETRIES payments:8443 connection refused
"""

RETRIES_XML = """
<zeebe:taskDefinition type="charge-card" retries="=maxRetries" />
"""

NEST_XML = """
<bpmn:subProcess id="sub">
  ... <bpmn:serviceTask id="t"> (type m11-pay) ...
</bpmn:subProcess>
<bpmn:boundaryEvent id="bSub" attachedToRef="sub">
  <bpmn:errorEventDefinition errorRef="eDecl" />        <!-- CARD_DECLINED -->
</bpmn:boundaryEvent>
<bpmn:subProcess id="evs" triggeredByEvent="true">
  <bpmn:startEvent id="evStart">
    <bpmn:errorEventDefinition />                         <!-- no code: catches everything -->
  </bpmn:startEvent> ...
</bpmn:subProcess>
"""

NEST_OUT = """
errorCode CARD_DECLINED:
  [('s','COMPLETED'), ('sub','TERMINATED'), ('t','TERMINATED'), ('bSub','COMPLETED'), ('eDeclined','COMPLETED')]
  reason "limit"  (scope 2251799813770637 = the boundary event bSub)

errorCode CARD_DECLINE (typo):
  [('s','COMPLETED'), ('sub','TERMINATED'), ('t','TERMINATED'), ('evs','COMPLETED'), ('evStart','COMPLETED'), ('evEnd','COMPLETED')]
  reason "limit"  (process scope)
"""

OUTMAP_XML = """
<bpmn:boundaryEvent id="b" attachedToRef="t">
  <bpmn:extensionElements>
    <zeebe:ioMapping>
      <zeebe:output source="=reason" target="declineReason" />
      <zeebe:output source="=errorCode" target="code" />
      <zeebe:output source="=errorMessage" target="msg" />
    </zeebe:ioMapping>
  </bpmn:extensionElements>
  <bpmn:errorEventDefinition />
</bpmn:boundaryEvent>
"""

OUTMAP_OUT = """
next task sees {'msg': None, 'code': None, 'declineReason': 'limit'}
"""

RESOLVE_OUT = """
$ curl -X POST localhost:8080/v2/incidents/2251799813771027/resolution
409 INVALID_STATE: Expected to resolve incident with key '2251799813771027', but job with
key '2251799813770892' has no retries left. Please update the job retries and retry
resolving the incident
"""

BATCH_SH = """
# 1) give the failed jobs new retries (batch operation UPDATE_JOB)
curl -H 'Content-Type: application/json' localhost:8080/v2/jobs/batch-update \\
  -d '{"filter":{"type":"m11-crm","state":"FAILED"},"changeset":{"retries":3}}'

# 2) resolve incidents of all matching instances (batch operation RESOLVE_INCIDENT)
curl -H 'Content-Type: application/json' localhost:8080/v2/process-instances/incident-resolution \\
  -d '{"filter":{"processDefinitionId":"m11-crm","hasIncident":true}}'
"""

BATCH_OUT = """
{"batchOperationKey":"2251799813771059","batchOperationType":"RESOLVE_INCIDENT"}
GET /v2/batch-operations/2251799813771059
  "state": "COMPLETED", "operationsTotalCount": 20, "operationsFailedCount": 0,
  "operationsCompletedCount": 20
activatable jobs 20, retries {1: 20}
10 of them fail again -> active incidents 10
"""

GLOBAL_OUT = """
$ curl "localhost:8080/v2/jobs/statistics/global?from=...&to=...&jobType=m11-crm"
{"created":{"count":20,"lastUpdatedAt":"2026-12-17T18:32:08.628Z"},
 "completed":{"count":10,"lastUpdatedAt":"2026-12-17T18:32:31.504Z"},
 "failed":{"count":30,"lastUpdatedAt":"2026-12-17T18:32:31.375Z"},
 "isIncomplete":false}
"""

BYERR_OUT = """
$ curl -d '{}' localhost:8080/v2/incidents/statistics/process-instances-by-error
6 | Connection refused: crm:8443
1 | CRM rejected update for customer G-7
1 | CRM rejected update for customer G-8
1 | CRM rejected update for customer G-9
"""

PROM_OUT = """
$ curl -s localhost:9600/actuator/prometheus | grep -v '^#' | grep 'pending_incidents\\|job_events_total.*m1[01]-'
zeebe_pending_incidents{partition="1",...} 29.0
zeebe_job_events_total{action="created",type="m11-crm",...} 31.0
zeebe_job_events_total{action="failed",type="m11-crm",...} 41.0
zeebe_job_events_total{action="completed",type="m11-crm",...} 20.0
zeebe_job_events_total{action="timed out",type="m10-forget",...} 12.0
"""

PL = [
# 1
f"""
<h3>Sprawdzone: trzy ponowienia bez odstępu</h3>
<p>Co się dzieje, gdy kłopot trafi do workera jako zwykły wyjątek, widać na przebiegu z modułu o starterze. Worker rzucał wyjątek, starter za każdym razem zgłaszał niepowodzenie bez odstępu, a zadanie miało domyślne 3 ponowienia.</p>
{code('text', STARTER_FAIL)}
<p>Trzy próby zmieściły się w 226 ms. Gdyby to była chwilowa awaria, nie miałaby szansy minąć; gdyby to był wynik biznesowy, jak odrzucona karta, trzy próby dałyby trzy takie same odpowiedzi. W obu przypadkach kończy się to incydentem, który ktoś musi rozwiązać ręcznie, a klient nie dostaje informacji, że ma podać inną kartę.</p>
<h3>Rozdzielanie odpowiedzi HTTP</h3>
<p>Większość workerów woła usługi przez HTTP, więc dobrze jest raz uzgodnić w zespole, jak kod odpowiedzi przekłada się na rodzaj kłopotu. Poniższa tabela to rozsądny punkt wyjścia, który trzeba dopasować do konkretnego API.</p>
{HTTP_TABLE_PL}
<p>Ostatni wiersz bywa najbardziej zaskakujący. Odpowiedź 401 albo 400 nie zmieni się po minucie, więc ponowienia tylko opóźniają incydent i zaśmiecają logi. Worker może wtedy od razu zgłosić niepowodzenie z liczbą ponowień 0: incydent powstanie natychmiast, z komunikatem, który mówi, co naprawić.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Jedna klasa do tłumaczenia wyjątków</b></div><p>Zamiast rozstrzygać to w każdym workerze osobno, napisz jedną klasę, która zamienia wyjątki klienta HTTP na <code>CamundaError.jobError</code> albo <code>CamundaError.bpmnError</code>. Workery rzucają wtedy zwykłe wyjątki, a polityka jest w jednym miejscu i da się ją przetestować.</p></aside>
""",
# 2
f"""
<h3>Sprawdzone: odstępy w praktyce</h3>
<p>Żeby zobaczyć odstęp z bliska, napisałem worker w Pythonie, który odpytuje o joba co 200 ms i za każdym razem zgłasza niepowodzenie: pierwsze z odstępem 2 s, drugie z odstępem 4 s, trzecie bez odstępu.</p>
{code('text', BACKOFF_OUT)}
<p>Job wracał dokładnie po zadanym czasie, a w międzyczasie żadne zapytanie go nie dostawało. Odstęp nie jest więc wskazówką dla workera, tylko stanem w silniku: job po prostu nie jest wydawany. Po ostatnim niepowodzeniu z ponowieniami 0 powstał incydent z komunikatem przekazanym przez worker.</p>
<h3>Atrybut retries: co przyjmuje</h3>
<p>Liczba ponowień w modelu nie musi być stałą. Sprawdziłem kilka wartości atrybutu <code>retries</code>:</p>
{code('xml', RETRIES_XML)}
<table><thead><tr><th>Wartość retries</th><th>Wdrożenie</th><th>W trakcie działania</th></tr></thead><tbody>
<tr><td><code>=maxRetries</code> przy zmiennej 7</td><td>przyjęte</td><td>job ma 7 ponowień</td></tr>
<tr><td><code>0</code></td><td>przyjęte</td><td>job powstaje z ponowieniami 0, worker go dostaje; pierwsze niepowodzenie to incydent</td></tr>
<tr><td><code>-1</code></td><td>przyjęte</td><td>job z ponowieniami -1, nadal wydawany workerom</td></tr>
<tr><td><code>abc</code></td><td>przyjęte</td><td>incydent <code>EXTRACT_VALUE_ERROR</code>: oczekiwano NUMBER, otrzymano STRING</td></tr>
</tbody></table>
<p>Wyrażenie FEEL przydaje się, gdy liczba prób zależy od danych, na przykład klient z umową premium dostaje więcej prób automatycznych, zanim sprawa trafi do człowieka. Wartości 0 i ujemne warto traktować jako błąd w modelu: walidacja ich nie odrzuca, a ich zachowanie jest mało czytelne dla kogoś, kto czyta diagram.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Worker może zignorować model</b></div><p>Liczba z modelu to tylko wartość startowa. Przy każdym niepowodzeniu worker sam podaje, ile ponowień zostało, i nic nie stoi na przeszkodzie, by podał więcej niż było. Jeśli w modelu stoi 3, a worker zawsze zgłasza <code>retries: 5</code>, job będzie ponawiany bez końca. Licz zawsze od <code>job.getRetries() - 1</code>.</p></aside>
""",
# 3
f"""
<h3>Sprawdzone: gdzie trafia błąd i jego zmienne</h3>
<p>Kolejność szukania przechwytującego zdarzenia sprawdziłem na procesie, w którym zadanie siedzi w podprocesie. Podproces ma zdarzenie brzegowe dla kodu <code>CARD_DECLINED</code>, a proces ma podproces zdarzeniowy z błędem bez kodu. Worker rzucał błąd przez REST (<code>POST /v2/jobs/{{key}}/error</code>) ze zmienną <code>reason</code>, raz z poprawnym kodem, raz z literówką.</p>
{code('xml', NEST_XML)}
{code('text', NEST_OUT)}
<p>Poprawny kod złapało zdarzenie brzegowe podprocesu, zgodnie z kolejnością z listy wyżej. Literówka nie dała incydentu, którego można by się spodziewać, tylko trafiła do podprocesu zdarzeniowego bez kodu: proces zakończył się „poprawnie”, ale zupełnie inną ścieżką. Zdarzenie bez kodu ukrywa więc literówki w kodach błędów. Warto go używać świadomie, jako ostatniej siatki bezpieczeństwa, i logować w nim kod, który faktycznie przyszedł.</p>
<p>Drugie spostrzeżenie dotyczy zmiennych. Zmienna <code>reason</code> przekazana z błędem przy zdarzeniu brzegowym trafiła do zakresu samego zdarzenia, a nie procesu, więc dalsza część procesu jej nie widzi. Przy podprocesie zdarzeniowym ta sama zmienna znalazła się w zakresie procesu.</p>
<h3>Mapowanie wyjścia na zdarzeniu błędu</h3>
<p>Żeby zachować dane z błędu przy zdarzeniu brzegowym, trzeba je przenieść mapowaniem wyjścia. Sprawdziłem też, czy kod i komunikat błędu są dostępne jako zmienne.</p>
{code('xml', OUTMAP_XML)}
{code('text', OUTMAP_OUT)}
<p>Mapowanie <code>reason</code> zadziałało, ale <code>errorCode</code> i <code>errorMessage</code> dały <code>null</code>: kod i komunikat błędu nie są zmiennymi procesu. Jeśli dalsza ścieżka potrzebuje wiedzieć, co dokładnie się stało, worker musi przekazać to w zmiennych błędu, na przykład <code>Map.of("declineReason", "limit")</code>, a zdarzenie musi je zmapować.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>errorCodeVariable i errorMessageVariable</b></div><p>W C7 zdarzenie przechwytujące błąd miało atrybuty <code>camunda:errorCodeVariable</code> i <code>camunda:errorMessageVariable</code>, które zapisywały kod i komunikat do zmiennych. Przy migracji trzeba je zastąpić zmiennymi przekazywanymi z błędem przez worker i mapowaniem wyjścia.</p></aside>
""",
# 4
f"""
<h3>Sprawdzone: rozwiązywanie incydentów przez API</h3>
<p>Kroki opisane wyżej mają w REST API swoje odpowiedniki i kilka zachowań, które warto znać, zanim rozwiąże się 800 incydentów naraz. Najpierw pojedynczy incydent joba bez nadania ponowień:</p>
{code('text', RESOLVE_OUT)}
<p>Silnik odmawia i mówi wprost, co zrobić. Po <code>PATCH /v2/jobs/{{key}}</code> z <code>changeset.retries</code> równym 3 rozwiązanie przeszło, a job wrócił z 3 ponowieniami. Inaczej jest z incydentem wyrażenia: rozwiązanie bez naprawy przyczyny przeszło (204), ale silnik od razu utworzył nowy incydent z nowym kluczem; stary ma stan <code>RESOLVED</code>. Dopiero ustawienie brakującej zmiennej przez <code>PUT /v2/element-instances/{{processInstanceKey}}/variables</code> i ponowne rozwiązanie pozwoliło instancji przejść przez bramkę.</p>
<h3>Operacje zbiorcze</h3>
<p>Na poranek po awarii API ma operacje zbiorcze. Utworzyłem 20 instancji, których joby skończyły się incydentem „Connection refused: crm:8443”, i rozwiązałem je jednym wywołaniem.</p>
{code('bash', BATCH_SH)}
{code('text', BATCH_OUT)}
<p>Zbiorcze rozwiązanie incydentów nie wymaga wcześniejszego nadania ponowień: samo ustawia jobom <b>1</b> ponowienie. Tak samo zachowało się rozwiązanie wszystkich incydentów jednej instancji (<code>POST /v2/process-instances/{{key}}/incident-resolution</code>), które też jest operacją zbiorczą. Co ciekawe, ponowienia ustawione wcześniej zbiorczo na 3 zostały po rozwiązaniu nadpisane na 1. Jeśli więc CRM wciąż nie działa, każdy job ma jedną próbę i incydent wraca od razu: w teście 10 z 20 jobów, które znów zgłosiły niepowodzenie, natychmiast dało 10 nowych incydentów.</p>
<table><thead><tr><th>Operacja</th><th>Ponowienia joba po niej</th></tr></thead><tbody>
<tr><td><code>POST /v2/incidents/{{key}}/resolution</code> bez wcześniejszego PATCH</td><td>odrzucone, 409</td></tr>
<tr><td>PATCH retries 3, potem rozwiązanie pojedyncze</td><td>3</td></tr>
<tr><td><code>POST /v2/process-instances/incident-resolution</code> (filtr)</td><td>1</td></tr>
<tr><td><code>POST /v2/process-instances/{{key}}/incident-resolution</code></td><td>1</td></tr>
</tbody></table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Zbiorcze rozwiązanie to jedna próba</b></div><p>Operacja zbiorcza daje każdemu jobowi jedną szansę. Przed jej uruchomieniem sprawdź, że system zależny naprawdę działa, na przykład rozwiązując najpierw jeden incydent i patrząc, czy sprawa przeszła dalej.</p></aside>
""",
# 5
f"""
<h3>Sprawdzone: statystyki jobów i incydentów</h3>
<p>Zapytania o statystyki z 8.10 sprawdziłem na tym samym procesie z CRM. Statystyka globalna dla typu joba w przedziale czasu zwraca liczbę utworzonych, zakończonych i nieudanych jobów, każdą z czasem ostatniej zmiany:</p>
{code('text', GLOBAL_OUT)}
<p>Liczba niepowodzeń większa niż liczba jobów to normalny obraz przy ponowieniach: jeden job może zawieść kilka razy. Do alertu lepiej nadaje się stosunek niepowodzeń do zakończeń w ostatnich minutach niż sama liczba.</p>
<p>Drugie przydatne zapytanie grupuje aktywne incydenty według komunikatu. Tu widać, dlaczego komunikat niepowodzenia ma znaczenie także dla monitoringu: sześć incydentów z jednakowym komunikatem trafiło do jednej grupy, a trzy z identyfikatorem klienta w treści dały trzy osobne grupy po jednym.</p>
{code('text', BYERR_OUT)}
<p>Na tej grupie można potem oprzeć operację zbiorczą, bo filtr instancji ma pola <code>errorMessage</code> i <code>incidentErrorHashCode</code>. Stały komunikat z identyfikatorem w zmiennych lub logach jest więc wygodniejszy niż komunikat z identyfikatorem w treści.</p>
<h3>Metryki klastra</h3>
<p>Na porcie zarządzania (9600) klaster wystawia metryki Prometheus. Dwie z nich wystarczą na pierwszy alert:</p>
{code('text', PROM_OUT)}
<p><code>zeebe_pending_incidents</code> to liczba otwartych incydentów na partycji. <code>zeebe_job_events_total</code> liczy zdarzenia jobów według typu i akcji. Szczególnie cenna jest akcja <code>timed out</code>: job <code>m10-forget</code> z poprzedniego modułu, którego worker nigdy nie kończył, nie dał żadnego incydentu, ale tu widać 12 timeoutów. Rosnąca liczba timeoutów dla typu joba to sygnał zapomnianego zakończenia albo zbyt krótkiego timeoutu, czyli błędów, których Operate nie pokaże.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Trzy alerty na start</b></div><p>Zespół, który nie ma jeszcze żadnego monitoringu procesów, dobrze zaczyna od trzech reguł: wzrost <code>zeebe_pending_incidents</code> w ciągu 15 minut, udział <code>failed</code> wśród zdarzeń joba danego typu powyżej ustalonego progu i każdy przyrost <code>timed out</code>. Reszta przychodzi z doświadczeniem.</p></aside>
""",
]

EN = [
# 1
f"""
<h3>Checked: three retries without a back-off</h3>
<p>What happens when trouble reaches the worker as an ordinary exception can be seen in a run from the starter module. The worker threw an exception, the starter reported a failure without a back-off each time, and the task had the default 3 retries.</p>
{code('text', STARTER_FAIL)}
<p>Three attempts fitted into 226 ms. Had it been a temporary outage, it would have had no chance to pass; had it been a business outcome such as a declined card, three attempts would have given three identical answers. In both cases it ends with an incident that someone has to resolve by hand, and the customer is never told to provide another card.</p>
<h3>Sorting HTTP responses</h3>
<p>Most workers call services over HTTP, so it is good to agree once in the team how a response code maps to a kind of trouble. The table below is a sensible starting point, to be adjusted to the specific API.</p>
{HTTP_TABLE_EN}
<p>The last row is often the most surprising. A 401 or 400 answer will not change in a minute, so retries only delay the incident and clutter the logs. The worker can report a failure with 0 retries straight away: the incident appears immediately, with a message that says what to fix.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>One class to translate exceptions</b></div><p>Instead of deciding this in every worker separately, write one class that turns HTTP client exceptions into <code>CamundaError.jobError</code> or <code>CamundaError.bpmnError</code>. Workers then throw ordinary exceptions, and the policy is in one place and can be tested.</p></aside>
""",
# 2
f"""
<h3>Checked: back-offs in practice</h3>
<p>To see a back-off up close, I wrote a worker in Python that polls for the job every 200 ms and reports a failure each time: the first with a 2 s back-off, the second with a 4 s back-off, the third without one.</p>
{code('text', BACKOFF_OUT)}
<p>The job came back exactly after the given time, and in between no request received it. A back-off is therefore not a hint for the worker but a state in the engine: the job is simply not handed out. After the last failure with 0 retries an incident appeared with the message the worker passed.</p>
<h3>The retries attribute: what it accepts</h3>
<p>The number of retries in the model does not have to be a constant. I checked a few values of the <code>retries</code> attribute:</p>
{code('xml', RETRIES_XML)}
<table><thead><tr><th>retries value</th><th>Deployment</th><th>At runtime</th></tr></thead><tbody>
<tr><td><code>=maxRetries</code> with the variable set to 7</td><td>accepted</td><td>the job has 7 retries</td></tr>
<tr><td><code>0</code></td><td>accepted</td><td>the job is created with 0 retries and the worker gets it; the first failure is an incident</td></tr>
<tr><td><code>-1</code></td><td>accepted</td><td>a job with -1 retries, still handed to workers</td></tr>
<tr><td><code>abc</code></td><td>accepted</td><td>incident <code>EXTRACT_VALUE_ERROR</code>: expected NUMBER, got STRING</td></tr>
</tbody></table>
<p>A FEEL expression is useful when the number of attempts depends on data, for example a customer with a premium contract gets more automatic attempts before the case goes to a person. Treat 0 and negative values as a modelling mistake: validation does not reject them, and their behaviour is unclear to someone reading the diagram.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The worker can ignore the model</b></div><p>The number in the model is only the starting value. On every failure the worker itself says how many retries are left, and nothing stops it from giving more than there were. If the model says 3 and the worker always reports <code>retries: 5</code>, the job will be retried forever. Always count from <code>job.getRetries() - 1</code>.</p></aside>
""",
# 3
f"""
<h3>Checked: where an error and its variables end up</h3>
<p>I checked the order of searching for a catching event on a process where the task sits in a sub-process. The sub-process has a boundary event for the code <code>CARD_DECLINED</code>, and the process has an event sub-process with an error without a code. The worker threw the error over REST (<code>POST /v2/jobs/{{key}}/error</code>) with a variable <code>reason</code>, once with the correct code and once with a typo.</p>
{code('xml', NEST_XML)}
{code('text', NEST_OUT)}
<p>The correct code was caught by the sub-process's boundary event, in line with the order listed above. The typo did not produce the incident you might expect; it went to the event sub-process without a code: the process ended "successfully", but along a completely different path. An event without a code therefore hides typos in error codes. Use it deliberately, as the last safety net, and log the code that actually arrived.</p>
<p>The second observation is about variables. The variable <code>reason</code> passed with the error at the boundary event landed in the scope of the event itself, not the process, so the rest of the process cannot see it. With the event sub-process the same variable ended up in the process scope.</p>
<h3>Output mapping on the error event</h3>
<p>To keep data from the error at a boundary event, you have to move it with an output mapping. I also checked whether the error code and message are available as variables.</p>
{code('xml', OUTMAP_XML)}
{code('text', OUTMAP_OUT)}
<p>The <code>reason</code> mapping worked, but <code>errorCode</code> and <code>errorMessage</code> gave <code>null</code>: the error code and message are not process variables. If the following path needs to know exactly what happened, the worker must pass it in the error's variables, for example <code>Map.of("declineReason", "limit")</code>, and the event must map them.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>errorCodeVariable and errorMessageVariable</b></div><p>In C7 an error catch event had the attributes <code>camunda:errorCodeVariable</code> and <code>camunda:errorMessageVariable</code>, which stored the code and message in variables. In a migration they have to be replaced with variables passed with the error by the worker and an output mapping.</p></aside>
""",
# 4
f"""
<h3>Checked: resolving incidents over the API</h3>
<p>The steps described above have their counterparts in the REST API, plus a few behaviours worth knowing before you resolve 800 incidents at once. First a single job incident without new retries:</p>
{code('text', RESOLVE_OUT)}
<p>The engine refuses and says plainly what to do. After <code>PATCH /v2/jobs/{{key}}</code> with <code>changeset.retries</code> set to 3, resolution went through and the job came back with 3 retries. An expression incident is different: resolving it without fixing the cause went through (204), but the engine immediately created a new incident with a new key; the old one has the state <code>RESOLVED</code>. Only setting the missing variable with <code>PUT /v2/element-instances/{{processInstanceKey}}/variables</code> and resolving again let the instance pass the gateway.</p>
<h3>Batch operations</h3>
<p>For the morning after an outage the API has batch operations. I created 20 instances whose jobs ended in the incident "Connection refused: crm:8443" and resolved them with one call.</p>
{code('bash', BATCH_SH)}
{code('text', BATCH_OUT)}
<p>Batch incident resolution does not require new retries beforehand: it sets the jobs to <b>1</b> retry by itself. Resolving all incidents of one instance (<code>POST /v2/process-instances/{{key}}/incident-resolution</code>), which is also a batch operation, behaved the same way. Interestingly, retries previously set to 3 in a batch were overwritten to 1 by the resolution. So if the CRM is still down, each job has one attempt and the incident comes back at once: in the test, 10 of the 20 jobs that failed again immediately produced 10 new incidents.</p>
<table><thead><tr><th>Operation</th><th>Job retries afterwards</th></tr></thead><tbody>
<tr><td><code>POST /v2/incidents/{{key}}/resolution</code> without a PATCH first</td><td>rejected, 409</td></tr>
<tr><td>PATCH retries 3, then a single resolution</td><td>3</td></tr>
<tr><td><code>POST /v2/process-instances/incident-resolution</code> (filter)</td><td>1</td></tr>
<tr><td><code>POST /v2/process-instances/{{key}}/incident-resolution</code></td><td>1</td></tr>
</tbody></table>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A batch resolution is one attempt</b></div><p>A batch operation gives each job one chance. Before running it, check that the dependent system really works, for example by resolving one incident first and seeing whether the case moved on.</p></aside>
""",
# 5
f"""
<h3>Checked: job and incident statistics</h3>
<p>I checked the 8.10 statistics queries on the same CRM process. The global statistics for a job type in a time range return the number of created, completed and failed jobs, each with the time of its last change:</p>
{code('text', GLOBAL_OUT)}
<p>More failures than jobs is the normal picture with retries: one job can fail several times. For an alert, the ratio of failures to completions in the last few minutes works better than the raw count.</p>
<p>The second useful query groups active incidents by message. It shows why the failure message matters for monitoring too: six incidents with an identical message went into one group, while three with the customer id in the text produced three separate groups of one.</p>
{code('text', BYERR_OUT)}
<p>A batch operation can then be based on that group, because the instance filter has the fields <code>errorMessage</code> and <code>incidentErrorHashCode</code>. A fixed message with the id in variables or logs is therefore more convenient than a message with the id in its text.</p>
<h3>Cluster metrics</h3>
<p>On the management port (9600) the cluster exposes Prometheus metrics. Two of them are enough for a first alert:</p>
{code('text', PROM_OUT)}
<p><code>zeebe_pending_incidents</code> is the number of open incidents per partition. <code>zeebe_job_events_total</code> counts job events by type and action. The <code>timed out</code> action is especially valuable: the <code>m10-forget</code> job from the previous module, whose worker never completed it, produced no incident, but here it shows 12 timeouts. A rising number of timeouts for a job type is a sign of a forgotten completion or a timeout that is too short, in other words of bugs that Operate will not show.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Three alerts to start with</b></div><p>A team that has no process monitoring yet starts well with three rules: a rise in <code>zeebe_pending_incidents</code> within 15 minutes, a share of <code>failed</code> among job events of a given type above an agreed threshold, and any increase in <code>timed out</code>. The rest comes with experience.</p></aside>
""",
]
