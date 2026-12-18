import html, re


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


def extra(h):
    """Reading minutes of an addition (same formula as the Camunda 8 course, no minimum)."""
    if not h:
        return 0
    words = len(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).split())
    return round(words / 90 + h.count('<pre>') * 1.5)


LP_PY = """
def fetch(worker, topic, lock=10000, max=1, timeout=None, vars=None):
    b = {"workerId": worker, "maxTasks": max,
         "topics": [{"topicName": topic, "lockDuration": lock}]}
    if vars is not None: b["topics"][0]["variables"] = vars
    if timeout: b["asyncResponseTimeout"] = timeout
    return call("POST", "/external-task/fetchAndLock", b)

# a long poll waits in a thread, then the instance is started
"""

LP_OUT = """
1 long poll: workerId=w1 lockExpirationTime=2026-12-18T07:21:58.445+0000 retries=None
  vars=['amount', 'orderId', 'secret']                   (no "variables" filter = all variables)
long poll delivery after start (ms): [20, 17, 22, 21, 17, 21]
1 empty long poll after 3000 ms -> 200 []
"""

LOCK_OUT = """
2 A fetched b1d6cc0d vars=['amount']          (lockDuration 2000, variables ["amount"])
2 B immediately -> 0 tasks
2 B after lock expiry -> ['b1d6cc0d'] same=True
2 A completes late -> 400 External Task b1d6cc0d-... cannot be completed by worker 'workerA'.
                          It is locked by worker 'workerB'.
2 A extendLock     -> 400 The lock of the External Task ... cannot be extended by worker 'workerA''.
                          It is locked by worker 'workerB'.
2 B completes       -> 204
2 B completes again -> 404 External task with id b1d6cc0d-... does not exist
2 A completes after its lock expired, nobody refetched -> 204
"""

CLIENT_JAVA = """
ExternalTaskClient client = ExternalTaskClient.create()
    .baseUrl("http://localhost:8097/engine-rest").workerId("java-client-1")
    .asyncResponseTimeout(10000).build();

client.subscribe("charge").lockDuration(3000).handler((task, service) -> {
    int n = calls.incrementAndGet();
    log(... "handler call " + n + " retries=" + task.getRetries() + ...);
    if (n <= 2) throw new IllegalStateException("boom " + n);
    service.complete(task, Map.of("paid", true));
}).open();
"""

CLIENT_OUT = """
TASK/CLIENT-01025 Discovered data format: ...JacksonJsonDataFormat[name = application/json]
TASK/CLIENT-01025 Discovered data format: ...SerializableDataFormat[name = application/x-java-serialized-object]
TASK/CLIENT-01025 Discovered data format: ...DomXmlDataFormat[name = application/xml]
M08   1294 ms handler call 1 task=f1e718d3 retries=null vars=[amount, orderId] thread=TopicSubscriptionManager
ERROR TASK/CLIENT-03002 Exception while executing external task handler 'charge'.
M08  11334 ms handler call 2 task=f1e718d3 retries=null vars=[amount, orderId] thread=TopicSubscriptionManager
ERROR TASK/CLIENT-03002 Exception while executing external task handler 'charge'.
...
M08 B 500 tasks completed by the Java client (one subscription, defaults) in 8691 ms
"""

ERR_OUT = """
4 attempt 0: retries seen by worker=None -> failure(retries=2, retryTimeout=1000) 204
4 fetch 1: no task (retry timeout running)
4 attempt 1: retries seen by worker=2    -> failure(retries=1) 204
4 fetch 2: no task (retry timeout running)
4 attempt 2: retries seen by worker=1    -> failure(retries=0) 204
4 incidents: [('failedExternalTask', 'x', 'ERP down #2')]
4 PUT /external-task/{id}/retries {"retries":1} -> 204; fetchable again: 1

4 bpmnError CARD_DECLINED, no catching event in the model -> 204;
  instance state=COMPLETED activities=['s', 'x']           (the user task after x never started)
4 unlock -> 204; other worker gets it: True
"""

TP_OUT = """
500 external tasks, fetch maxTasks=50, complete one by one, 1 Python thread:   7.34 s
500 external tasks, Java client, one subscription with defaults:              8.69 s
compare (module 7): 400 async JavaDelegate jobs x 100 ms on 10 threads:       6.4 s
"""

PL = [
# 1 Wzorzec external task
f"""
<h3>Long polling w praktyce</h3>
<p>Worker w tym module to kilka funkcji w Pythonie wołających REST, bez żadnej biblioteki Camundy. Pierwszy test sprawdza, jak szybko czekające zapytanie <code>fetchAndLock</code> dostaje nowe zadanie:</p>
{code("python", LP_PY)}
{code("text", LP_OUT)}
<p>Zadanie dotarło do workera 17–22 ms po starcie instancji. Silnik w tej samej aplikacji powiadamia czekające zapytania od razu po zatwierdzeniu transakcji, więc long polling daje opóźnienie porównywalne z kontynuacją asynchroniczną z modułu 7. Puste zapytanie wróciło po zadanym czasie z pustą listą i kodem 200, bez błędu.</p>
<p>Warto zwrócić uwagę na listę zmiennych. Zapytanie bez filtra <code>variables</code> dostało wszystkie zmienne instancji, łącznie z <code>secret</code>. Worker w innym zespole albo w innym języku widzi więc wszystko, co proces trzyma, chyba że każde zapytanie wymienia potrzebne zmienne.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Zawsze podawaj listę zmiennych</b></div><p>Filtr <code>variables</code> zmniejsza odpowiedź i ogranicza to, co trafia do workera. Pusta lista oznacza „żadnych zmiennych”, a brak pola oznacza „wszystkie”.</p></aside>
""",
# 2 Fetch & lock przez REST
f"""
<h3>Blokada wygasa, zadanie przechodzi do innego workera</h3>
{code("text", LOCK_OUT)}
<p>Ten zapis pokazuje całą semantykę blokady. Dopóki trwa, drugi worker nic nie dostaje. Po jej wygaśnięciu to samo zadanie trafiło do workera B, a spóźniony worker A nie mógł go już ukończyć ani przedłużyć blokady: silnik odpowiedział 400 z nazwą obecnego właściciela. Ponowne ukończenie przez B dało 404, bo zadania już nie ma.</p>
<p>Ostatnia linia jest najważniejsza dla projektowania workerów. Jeśli blokada wygasła, ale nikt w tym czasie nie pobrał zadania, spóźnione ukończenie przeszło bez problemu. Silnik sprawdza tylko, czy zadanie nie jest zablokowane przez kogoś innego. Worker, który przekroczył <code>lockDuration</code>, czasem więc „zdąży”, a czasem jego praca zostanie wykonana drugi raz przez innego workera, i nie da się tego przewidzieć z góry.</p>
<table><thead><tr><th>Stan</th><th>complete od A</th></tr></thead><tbody>
<tr><td>blokada A wygasła, nikt nie pobrał</td><td>204</td></tr>
<tr><td>blokada A wygasła, pobrał B</td><td>400, „locked by worker 'workerB'”; extendLock też 400</td></tr>
<tr><td>zadanie ukończone</td><td>404</td></tr>
</tbody></table>
""",
# 3 Klient Java i Spring Boot
f"""
<h3>Wyjątek w handlerze klienta Java</h3>
<p>Klient <code>camunda-external-task-client</code> uruchomiłem w aplikacji laboratorium, z blokadą 3 s i long pollingiem 10 s. Handler rzuca wyjątek przy pierwszych dwóch wywołaniach:</p>
{code("java", CLIENT_JAVA)}
{code("text", CLIENT_OUT)}
<p>Wyjątek w handlerze nie robi nic poza wpisem ERROR w logu klienta. Klient nie wywołuje <code>handleFailure</code>, więc liczba ponowień pozostaje <code>null</code>, incydent nie powstaje, a zadanie wraca dopiero po wygaśnięciu blokady. Druga próba przyszła po 10 sekundach, a nie po trzech: blokada wygasła w trakcie trwającego long pollingu, a wygaśnięcie blokady nie budzi czekających zapytań tak jak nowe zadanie. Handler bez własnego <code>try/catch</code> daje więc nieskończoną pętlę bez incydentu, w rytmie dłuższego z dwóch czasów.</p>
<p>Klient wykonuje handlery jednej subskrypcji w jednym wątku <code>TopicSubscriptionManager</code>. 500 prostych zadań zajęło mu 8,7 s. Do większej przepustowości potrzeba kilku instancji klienta albo własnej puli wątków w handlerze.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Każdy handler potrzebuje catch</b></div><p>Łap wyjątki w handlerze i wołaj <code>handleFailure</code> z malejącą liczbą ponowień albo <code>handleBpmnError</code>. Tylko wtedy błąd pojawi się w Cockpicie jako incydent.</p></aside>
""",
# 4 Błędy, retry i idempotencja
f"""
<h3>Ponowienia liczone przez workera i błąd BPMN bez odbiorcy</h3>
{code("text", ERR_OUT)}
<p>Przebieg ponowień potwierdza zasady z tabeli: przy pierwszej próbie worker widzi <code>retries=None</code> i sam decyduje o liczbie prób, a po <code>retryTimeout</code> zadanie nie jest wydawane. Po zgłoszeniu <code>retries=0</code> powstał incydent <code>failedExternalTask</code> z komunikatem ostatniego błędu, a <code>PUT .../retries</code> przywrócił zadanie do puli.</p>
<p>Groźniejszy jest drugi wynik. Worker zgłosił błąd BPMN <code>CARD_DECLINED</code>, a w modelu nie było zdarzenia, które by go złapało. Silnik nie utworzył incydentu ani nie zgłosił błędu wywołującemu, tylko zakończył instancję jako COMPLETED. Zadanie użytkownika za zadaniem zewnętrznym nigdy nie powstało. Z punktu widzenia raportów proces skończył się poprawnie.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Kod błędu musi mieć odbiorcę</b></div><p>Każdy kod, który worker może zgłosić przez <code>handleBpmnError</code>, powinien mieć zdarzenie brzegowe albo podproces zdarzeniowy w modelu. Warto to sprawdzać testem: dla każdego kodu z listy workera instancja powinna trafić na ścieżkę obsługi, a nie zakończyć się.</p></aside>
""",
# 5 External task vs JavaDelegate
f"""
<h3>Przepustowość w tym samym laboratorium</h3>
{code("text", TP_OUT)}
<p>Jeden wątek workera w Pythonie, pobierający po 50 zadań i kończący je pojedynczo przez REST, przerobił 500 zadań w 7,3 s, czyli około 15 ms na zadanie, prawie w całości na dwa wywołania HTTP i zapis w bazie. Klient Java z domyślnymi ustawieniami był w podobnym rzędzie. To mniej niż delegat na dziesięciu wątkach job executora, ale external task skaluje się inaczej: kolejny worker to kolejny proces, który nie zabiera wątków ani połączeń aplikacji z silnikiem.</p>
<table><thead><tr><th>Cecha</th><th>Co pokazało laboratorium</th></tr></thead><tbody>
<tr><td>Opóźnienie dostarczenia</td><td>17–22 ms przy long pollingu, podobnie jak kontynuacja asynchroniczna</td></tr>
<tr><td>Błąd w kodzie workera</td><td>bez <code>handleFailure</code> brak incydentu i pętla w rytmie blokady</td></tr>
<tr><td>Błąd BPMN bez odbiorcy</td><td>instancja kończy się jako COMPLETED</td></tr>
<tr><td>Spóźniony worker</td><td>czasem kończy zadanie, czasem dostaje 400; praca może się powtórzyć</td></tr>
</tbody></table>
""",
]

EN = [
# 1
f"""
<h3>Long polling in practice</h3>
<p>The worker in this module is a few Python functions calling REST, without any Camunda library. The first test checks how fast a waiting <code>fetchAndLock</code> request gets a new task:</p>
{code("python", LP_PY)}
{code("text", LP_OUT)}
<p>The task reached the worker 17–22 ms after the instance started. The engine in the same application notifies waiting requests right after the transaction commits, so long polling gives a latency comparable to the asynchronous continuation in module 7. An empty request returned after the given time with an empty list and status 200, without error.</p>
<p>Note the list of variables. A request without a <code>variables</code> filter received all instance variables, including <code>secret</code>. A worker in another team or another language therefore sees everything the process holds, unless every request names the variables it needs.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Always give a variable list</b></div><p>The <code>variables</code> filter shrinks the response and limits what reaches the worker. An empty list means "no variables", and a missing field means "all of them".</p></aside>
""",
# 2
f"""
<h3>The lock expires and the task moves to another worker</h3>
{code("text", LOCK_OUT)}
<p>This log shows the whole lock semantics. While the lock lasts, the second worker gets nothing. After it expired, the same task went to worker B, and the late worker A could neither complete it nor extend the lock: the engine answered 400 with the name of the current owner. Completing again from B gave 404, because the task no longer exists.</p>
<p>The last line matters most for worker design. If the lock expired but nobody fetched the task in the meantime, the late completion went through without trouble. The engine only checks that the task is not locked by someone else. A worker that exceeded <code>lockDuration</code> therefore sometimes "makes it", and sometimes its work is done a second time by another worker, and you cannot tell in advance which.</p>
<table><thead><tr><th>State</th><th>complete from A</th></tr></thead><tbody>
<tr><td>A's lock expired, nobody fetched</td><td>204</td></tr>
<tr><td>A's lock expired, B fetched</td><td>400, "locked by worker 'workerB'"; extendLock also 400</td></tr>
<tr><td>task completed</td><td>404</td></tr>
</tbody></table>
""",
# 3
f"""
<h3>An exception in a Java client handler</h3>
<p>I ran the <code>camunda-external-task-client</code> inside the lab application, with a 3 s lock and 10 s long polling. The handler throws on the first two calls:</p>
{code("java", CLIENT_JAVA)}
{code("text", CLIENT_OUT)}
<p>An exception in the handler does nothing beyond an ERROR entry in the client log. The client does not call <code>handleFailure</code>, so the retries stay <code>null</code>, no incident appears, and the task returns only after the lock expires. The second attempt came after 10 seconds, not three: the lock expired during an ongoing long poll, and a lock expiry does not wake waiting requests the way a new task does. A handler without its own <code>try/catch</code> therefore gives an endless loop without an incident, at the pace of the longer of the two times.</p>
<p>The client runs the handlers of one subscription in a single <code>TopicSubscriptionManager</code> thread. It took 8.7 s for 500 simple tasks. For more throughput you need several client instances or your own thread pool in the handler.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Every handler needs a catch</b></div><p>Catch exceptions in the handler and call <code>handleFailure</code> with decreasing retries or <code>handleBpmnError</code>. Only then does the error show up in Cockpit as an incident.</p></aside>
""",
# 4
f"""
<h3>Retries counted by the worker and a BPMN error with no receiver</h3>
{code("text", ERR_OUT)}
<p>The retry run confirms the rules in the table: on the first attempt the worker sees <code>retries=None</code> and decides the number of attempts itself, and during <code>retryTimeout</code> the task is not handed out. After reporting <code>retries=0</code>, a <code>failedExternalTask</code> incident appeared with the last error message, and <code>PUT .../retries</code> returned the task to the pool.</p>
<p>The second result is more dangerous. The worker reported the BPMN error <code>CARD_DECLINED</code>, and the model had no event to catch it. The engine created no incident and reported no error to the caller; it just ended the instance as COMPLETED. The user task after the external task was never created. As far as reports are concerned, the process ended correctly.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>An error code needs a receiver</b></div><p>Every code a worker may report through <code>handleBpmnError</code> should have a boundary event or an event subprocess in the model. A test is a good check: for every code on the worker's list, the instance should reach the handling path, not end.</p></aside>
""",
# 5
f"""
<h3>Throughput in the same lab</h3>
{code("text", TP_OUT)}
<p>One Python worker thread, fetching 50 tasks at a time and completing them one by one over REST, processed 500 tasks in 7.3 s, about 15 ms per task, almost all of it for two HTTP calls and the database write. The Java client with default settings was in the same range. That is less than a delegate on ten job executor threads, but an external task scales differently: another worker is another process, which takes no threads or connections from the application with the engine.</p>
<table><thead><tr><th>Property</th><th>What the lab showed</th></tr></thead><tbody>
<tr><td>Delivery latency</td><td>17–22 ms with long polling, similar to an asynchronous continuation</td></tr>
<tr><td>An error in worker code</td><td>without <code>handleFailure</code> no incident and a loop at the lock's pace</td></tr>
<tr><td>A BPMN error with no receiver</td><td>the instance ends as COMPLETED</td></tr>
<tr><td>A late worker</td><td>sometimes completes the task, sometimes gets 400; work may be repeated</td></tr>
</tbody></table>
""",
]
