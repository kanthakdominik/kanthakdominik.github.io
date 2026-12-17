import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


LEASE_PY = """
def activate(worker, timeout_ms, lease):
    s, b = post('/jobs/activation', {'type': 'm10-charge', 'worker': worker,
            'timeout': timeout_ms, 'maxJobsToActivate': 1,
            'requestTimeout': 2000, 'withLease': lease})
    return b['jobs'][0] if b['jobs'] else None

a = activate('worker-A', 2000, lease)          # A dostaje joba na 2 s
time.sleep(2.5)                                # A nie zdążył, timeout minął
b = activate('worker-B', 60000, lease)         # ten sam job trafia do B
post(f"/jobs/{a['jobKey']}/completion", {'variables': {'paidBy': 'A'},
     'jobLeaseToken': a.get('jobLeaseToken')})  # A kończy po czasie
post(f"/jobs/{b['jobKey']}/completion", {'variables': {'paidBy': 'B'},
     'jobLeaseToken': b.get('jobLeaseToken')})  # B kończy po swojemu
"""

LEASE_PY_EN = LEASE_PY.replace('# A dostaje joba na 2 s', '# A gets the job for 2 s') \
    .replace('# A nie zdążył, timeout minął', '# A did not make it, the timeout passed') \
    .replace('# ten sam job trafia do B', '# the same job goes to B') \
    .replace('# A kończy po czasie', '# A completes too late') \
    .replace('# B kończy po swojemu', '# B completes on its own')

LEASE_OUT = """
$ python3 lease.py plain
worker-A got job 2251799813736054 token None
worker-B got job 2251799813736054 token None
worker-A completes: 204
worker-B completes: 404 Command 'COMPLETE' rejected with code 'NOT_FOUND': Expected to
  complete job with key '2251799813736054', but no such job was found

$ python3 lease.py lease
worker-A got job 2251799813736073 token 14c21a04-d3c7-463a-b34b-d725ec8c6007
worker-B got job 2251799813736073 token 68cc97c5-a292-46b4-a8de-2fb4d4ba761f
worker-A completes: 409 Command 'COMPLETE' rejected with code 'INVALID_STATE': Expected to
  process job with key '2251799813736073', but the supplied lease token does not match.
  The job may have been re-activated by another worker.
worker-B completes: 204
"""

LEASE_YAML = """
camunda:
  client:
    worker:
      defaults:
        with-lease: true      # every worker of this application uses leases
"""

PATCH_TIMEOUT = """
$ curl -X PATCH localhost:8080/v2/jobs/2251799813735666 \\
    -H 'Content-Type: application/json' -d '{"changeset":{"timeout":30000}}'
204
"""

CHAIN_OUT = """
# polling (default), one instance at a time, 10 service tasks in a row
10 tasks one after another, single instance (ms): [1003, 1007, 1006, 1002, 1015, 1004, 1008, 1002, 997, 999] median 1004

# stream-enabled: true, the same process
10 tasks one after another, single instance (ms): [88, 78, 80, 84, 81, 84, 76, 102, 68, 125] median 84
"""

STREAM_YAML = """
camunda:
  client:
    worker:
      defaults:
        stream-enabled: true
"""

THREADS_YAML = """
camunda:
  client:
    execution-threads: 8          # threads that run handler methods (default 1)
    worker:
      defaults:
        max-jobs-active: 32       # jobs one worker holds at the same time (default)
"""

SLOW_JAVA = """
@JobWorker(type = "m10-slow")
public void slow() throws InterruptedException {
    Thread.sleep(200);            // a call to a slow external system
}
"""

PRIO_OUT = """
# 8 ordinary orders (vip=false), 2 VIP orders, 1 order without the variable,
# then 12 activations, one job each:
VIP1(p100) | VIP2(p100) | N1(p10) | N2(p10) | N3(p10) | N4(p10) | N5(p10) | N6(p10) |
N7(p10) | N8(p10) | NOVIP(p10) | none
"""

PRIO_ORDER = """
poll:   N1 VIP1 VIP2 N2 N3 N4 N5 N6 N7 N8
stream: N1 N2 N3 N4 N5 N6 N7 N8 VIP1 VIP2
"""

FORGET_JAVA = """
@JobWorker(type = "m10-forget", autoComplete = false, timeout = 5000)
public void forget(ActivatedJob job) {
    log.info("got job {} (retries {}), sending the request and returning",
             job.getKey(), job.getRetries());
    // no complete, no fail: the job is simply left as it is
}
"""

FORGET_OUT = """
18:25:58.222 [pool-2-thread-8] got job 2251799813769980 (retries 3), sending the request and returning
18:26:04.192 [pool-2-thread-1] got job 2251799813769980 (retries 3), sending the request and returning
18:26:09.219 [pool-2-thread-4] got job 2251799813769980 (retries 3), sending the request and returning
"""

JOBERR_JAVA = """
@JobWorker(type = "m10-ratelimit")
public void rateLimited(ActivatedJob job) {
    log.info("attempt with retries={}", job.getRetries());
    throw CamundaError.jobError("provider returned 429", Map.of("lastStatus", 429),
            job.getRetries() - 1, Duration.ofSeconds(2));
}

@JobWorker(type = "m10-lookup")
public void lookup(@Variable String customerId) {
    throw CamundaError.bpmnError("CUSTOMER_NOT_FOUND", "no customer " + customerId,
            Map.of("missingCustomer", customerId));
}
"""

JOBERR_OUT = """
18:25:58.244 [pool-2-thread-3] attempt with retries=3
18:26:01.183 [pool-2-thread-3] attempt with retries=2
18:26:04.193 [pool-2-thread-5] attempt with retries=1

incident t JOB_NO_RETRIES io.camunda.client.exception.JobError: provider returned 429
    at io.camunda.client.exception.CamundaError.jobError(CamundaError.java:150)
    ...
variable lastStatus = 429   (scope of the task, not of the process)

incident t UNHANDLED_ERROR_EVENT Expected to throw an error event with the code
  'CUSTOMER_NOT_FOUND' with message 'no customer C-404', but it was not caught.
  No error events are available in the scope.
process variables: customerId = "C-404"   (missingCustomer was not written)
"""

PL = [
# 1 lifecycle
f"""
<h3>Sprawdzone na klastrze: kto wygrywa po timeoucie</h3>
<p>Opis cyklu życia brzmi prosto, ale najciekawsze jest to, co dzieje się na styku dwóch workerów, gdy pierwszy nie zdążył przed timeoutem. Sprawdziłem to na lokalnym klastrze 8.10.13 krótkim skryptem w Pythonie, który rozmawia z REST API bez żadnej biblioteki. Proces ma jedno zadanie serwisowe typu <code>m10-charge</code>. Worker A dostaje joba z timeoutem 2 sekund, czeka 2,5 sekundy, potem joba bierze worker B, a na końcu obaj próbują go zakończyć, A pierwszy.</p>
{code('python', LEASE_PY)}
{code('text', LEASE_OUT)}
<p>Pierwszy przebieg (bez dzierżawy) pokazuje zachowanie, którego wielu zespołów się nie spodziewa. Silnik przyjął zakończenie od workera A, choć job formalnie należał już do B. Zmienna <code>paidBy</code> w procesie miała wartość <code>"A"</code>, a B, który właśnie wykonał tę samą pracę, dostał 404, bo joba już nie było. Polecenie zakończenia sprawdza tylko, czy job o danym kluczu istnieje i jest w stanie, który pozwala go zakończyć; nie sprawdza, kto go aktywował. To samo zobaczyłem w dwóch innych przypadkach: job, któremu worker zgłosił niepowodzenie z pozostałymi ponowieniami, dał się od razu zakończyć (204), bo wrócił do puli, a job z incydentem (ponowienia 0) odrzucił zakończenie kodem 409 <code>INVALID_STATE</code> z komunikatem „it is in state 'FAILED'”.</p>
<table><thead><tr><th>Sytuacja</th><th>Wynik zakończenia</th></tr></thead><tbody>
<tr><td>Worker kończy joba po upływie swojego timeoutu, zanim zrobi to drugi worker</td><td>204, wygrywa ten, kto pierwszy zgłosi</td></tr>
<tr><td>Drugi worker kończy tego samego joba chwilę później</td><td>404 <code>NOT_FOUND</code></td></tr>
<tr><td>Job po niepowodzeniu z pozostałymi ponowieniami, jeszcze nieaktywowany</td><td>204</td></tr>
<tr><td>Job z incydentem (ponowienia 0)</td><td>409 <code>INVALID_STATE</code></td></tr>
<tr><td>Job aktywowany z dzierżawą, zakończenie bez tokenu albo ze starym tokenem</td><td>409 <code>INVALID_STATE</code></td></tr>
</tbody></table>
<h3>Dzierżawa joba (with lease) w 8.10</h3>
<p>Wersja 8.10 dodała do aktywacji pole <code>withLease</code>. Każda aktywacja dostaje wtedy własny, nieprzezroczysty token <code>jobLeaseToken</code>, a polecenia zakończenia, niepowodzenia i rzucenia błędu muszą go przynieść. Drugi przebieg skryptu pokazuje różnicę: spóźniony worker A dostał 409 z wyraźnym komunikatem, że job mógł zostać aktywowany przez innego workera, a zakończenie B przeszło. Wynik procesu pochodzi więc od tego workera, który aktualnie trzyma joba, a nie od tego, który był szybszy przy zgłaszaniu. Zakończenie bez tokenu dla joba z dzierżawą też jest odrzucane.</p>
<p>Dzierżawa ma jedno ważne ograniczenie, które sprawdziłem osobno: job aktywowany raz z dzierżawą jest potem wydawany tylko workerom, które też proszą o dzierżawę. Zwykły worker tego samego typu, odpytujący bez <code>withLease</code>, dostał pustą listę, mimo że job czekał w puli po timeoucie. Dokumentacja API zaleca dlatego jednolitą flotę workerów dla danego typu joba. W starterze włącza się to jedną właściwością:</p>
{code('yaml', LEASE_YAML)}
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Dzierżawa nie cofa skutków podwójnej pracy</b></div><p>Token chroni tylko stan procesu: do procesu trafi wynik jednego workera. Jeśli obaj zdążyli obciążyć kartę klienta albo wysłać e-mail, dzierżawa tego nie odwróci. Idempotencja po stronie systemu zewnętrznego, na przykład klucz operacji równy kluczowi joba, nadal jest potrzebna.</p></aside>
<h3>Przedłużenie timeoutu w trakcie pracy</h3>
<p>Gdy worker wie, że tym razem praca potrwa dłużej, może przedłużyć swoją rezerwację, zamiast ustawiać wszystkim jobom długi timeout. Służy do tego <code>PATCH /v2/jobs/{{jobKey}}</code> ze zmianą <code>timeout</code>. W teście job z timeoutem 3 sekund dostał w ten sposób 30 sekund i drugi worker, który zapytał po 4 sekundach, nie dostał nic.</p>
{code('bash', PATCH_TIMEOUT)}
<p>W wyszukiwaniu jobów (<code>POST /v2/jobs/search</code>) job, któremu minął timeout, ma stan <code>TIMED_OUT</code>, a pole <code>worker</code> pokazuje ostatniego workera. To szybki sposób, żeby po fakcie sprawdzić, czy podwójne wykonanie mogło się zdarzyć.</p>
""",
# 2 polling vs streaming
f"""
<h3>Pomiar: ile kosztuje odpytywanie</h3>
<p>Tabela wyżej mówi, że streaming ma minimalne opóźnienie, ale warto wiedzieć, o jakich liczbach mowa. Zbudowałem proces z dziesięcioma zadaniami serwisowymi jedno po drugim, każde obsługiwane przez pusty worker w aplikacji Spring Boot (starter 8.10.13), i mierzyłem czas trwania instancji z pól <code>startDate</code> i <code>endDate</code> w Operate. Najpierw z domyślnym odpytywaniem, potem z jedną zmienioną właściwością.</p>
{code('yaml', STREAM_YAML)}
{code('text', CHAIN_OUT)}
<p>Różnica jest dwunastokrotna i ma proste wyjaśnienie. Domyślne <code>poll-interval</code> w starterze to 100 ms: gdy worker skończy joba i nie ma kolejnych, następne pytanie wysyła najpóźniej po tym czasie, a nowy job pojawia się dopiero po zakończeniu poprzedniego zadania. Dziesięć zadań to dziesięć takich przerw, stąd równa sekunda. Przy streamingu job trafia do workera zaraz po utworzeniu, więc jedno zadanie kosztuje około 8 ms.</p>
<p>Pod obciążeniem różnica maleje, bo przy wielu instancjach worker prawie zawsze ma coś do zrobienia i nie czeka na pytanie. Przy 50 instancjach startowanych naraz mediana czasu trwania wyniosła 2,2–2,3 s przy odpytywaniu i 1,4–1,5 s przy streamingu.</p>
<table><thead><tr><th>Scenariusz</th><th>Odpytywanie</th><th>Streaming</th></tr></thead><tbody>
<tr><td>Jedna instancja, 10 zadań po kolei</td><td>ok. 1000 ms</td><td>ok. 84 ms</td></tr>
<tr><td>50 instancji naraz, mediana instancji</td><td>2,2–2,3 s</td><td>1,4–1,5 s</td></tr>
</tbody></table>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Proces z wieloma krótkimi krokami</b></div><p>Jeśli proces ma kilkanaście automatycznych zadań, a klient czeka na wynik (na przykład z <code>awaitCompletion</code>), sam interwał odpytywania potrafi dodać sekundę lub dwie. To pierwszy przypadek, w którym streaming realnie się opłaca.</p></aside>
<h3>Restart workera i pięć minut ciszy</h3>
<p>Przy tych pomiarach trafiłem na zjawisko, które łatwo pomylić z awarią. Po zatrzymaniu jednej aplikacji z workerami i uruchomieniu drugiej kilka sekund później 8 ze 100 nowych instancji stanęło. Ich joby w wyszukiwaniu nie miały workera, żadna aplikacja ich nie logowała, a po dokładnie pięciu minutach (domyślny timeout) wszystkie osiem zostało wykonanych przez nową aplikację. Powtórzyłem to z nazwanymi workerami (<code>camunda.client.worker.defaults.name</code>), żeby wykluczyć pomyłkę: joby utworzone około 9 sekund po zatrzymaniu aplikacji A zakończyły się dokładnie 5 minut i 1 sekundę po utworzeniu.</p>
<p>Wyjaśnienie jest zgodne z tym, jak działa długie odpytywanie: zapytanie o joby czeka na serwerze do <code>request-timeout</code> (domyślnie 10 s). Zapytanie zatrzymanej aplikacji nie zostało od razu porzucone, więc gdy pojawiły się nowe joby, silnik aktywował część z nich dla zapytania, na które nikt już nie czekał. Takie joby wracają do puli dopiero po swoim timeoucie.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Wdrożenie, po którym część spraw „zawisła”</b></div><p>Przy wdrożeniach typu rolling, gdy stare repliki znikają, a ruch trwa, niewielka część jobów może czekać pełny timeout. Przy domyślnych 5 minutach to zwykle nieszkodliwe. Przy timeoucie ustawionym na godzinę, „bo czasem długo trwa”, sprawy po każdym wdrożeniu czekają godzinę. To kolejny powód, by timeout dopasować do realnego czasu pracy i przedłużać go dla wyjątków, zamiast ustawiać go bardzo długo dla wszystkich.</p></aside>
""",
# 3 concurrency
f"""
<h3>Pomiar: wątki ważniejsze niż max-jobs-active</h3>
<p>W starterze łatwo przeoczyć ustawienie, które decyduje o przepustowości bardziej niż <code>max-jobs-active</code>. Metody workerów wykonuje pula wątków o rozmiarze <code>camunda.client.execution-threads</code>, a jej domyślna wartość w 8.10.13 to <b>1</b>. Worker może więc trzymać 32 joby, ale wykonuje je po jednym. Sprawdziłem to workerem, który symuluje wolne wywołanie zewnętrzne trwające 200 ms, i 100 instancjami startowanymi naraz.</p>
{code('java', SLOW_JAVA)}
{code('yaml', THREADS_YAML)}
<table><thead><tr><th>Ustawienia</th><th>100 instancji, czas całkowity</th><th>Mediana instancji</th></tr></thead><tbody>
<tr><td>domyślne: 1 wątek, max-jobs-active 32</td><td>21,0 s</td><td>10,4 s</td></tr>
<tr><td>8 wątków, max-jobs-active 32</td><td>3,5 s</td><td>1,6 s</td></tr>
<tr><td>32 wątki, max-jobs-active 32</td><td>1,5 s</td><td>0,6–0,7 s</td></tr>
<tr><td>32 wątki, max-jobs-active 4</td><td>6,8 s</td><td>3,4 s</td></tr>
</tbody></table>
<p>Wynik z domyślnymi ustawieniami to niemal dokładnie 100 × 200 ms: pozostałe joby czekały w buforze klienta na jedyny wątek. Osiem wątków dało sześciokrotne przyspieszenie, 32 wątki czternastokrotne. Ostatni wiersz pokazuje drugą stronę: przy 32 wątkach, ale limicie 4 aktywnych jobów, worker wykonuje co najwyżej cztery naraz, więc większość wątków stoi bezczynnie. Oba ustawienia trzeba więc dobierać razem: <code>max-jobs-active</code> mówi, ile pracy worker bierze, a liczba wątków, ile naraz potrafi wykonać.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Joby w buforze też mają timeout</b></div><p>Przy jednym wątku i 32 aktywnych jobach ostatni job czeka w kliencie na swoją kolej. Jeśli praca jest wolna (na przykład 15 s na job), 32 × 15 s to 8 minut, czyli więcej niż domyślny timeout. Część jobów wygaśnie, zanim worker w ogóle je zacznie, i trafi do innej repliki, a potem zostanie wykonana dwa razy. Przy wolnej pracy zmniejsz <code>max-jobs-active</code> albo zwiększ liczbę wątków.</p></aside>
<p>Pula wątków jest wspólna dla wszystkich workerów aplikacji. Jeden wolny typ joba z dużym <code>max-jobs-active</code> potrafi więc zablokować inne typy, które czekają na te same wątki. Dla workerów, które głównie czekają na sieć, rozsądny punkt wyjścia to kilka do kilkunastu wątków; dla pracy obciążającej procesor nie więcej wątków niż rdzeni, a resztę skalowania robią repliki.</p>
""",
# 4 priorities
f"""
<h3>Sprawdzone na klastrze: kolejność według priorytetu</h3>
<p>Wdrożyłem proces z priorytetem <code>= if vip then 100 else 10</code>, uruchomiłem 8 zwykłych instancji, potem 2 instancje VIP i jedną bez zmiennej <code>vip</code>, a następnie pobierałem joby przez REST po jednym. Silnik wydał najpierw oba joby VIP, mimo że powstały później, a potem resztę w kolejności utworzenia. Pole <code>priority</code> jest widoczne zarówno w aktywowanym jobie, jak i w wyszukiwaniu jobów.</p>
{code('text', PRIO_OUT)}
<p>Instancja bez zmiennej <code>vip</code> nie wywołała incydentu: <code>if null then ... else ...</code> wybiera gałąź <code>else</code>, tak jak w module o FEEL. Inne przypadki brzegowe wypadają różnie i warto je znać, zanim priorytet zacznie zależeć od danych z zewnątrz.</p>
<table><thead><tr><th>Wartość priorytetu</th><th>Wynik</th></tr></thead><tbody>
<tr><td>literał <code>high</code> zamiast liczby</td><td>wdrożenie odrzucone: „Expected 'priority' to be a literal integer or a FEEL expression”</td></tr>
<tr><td>wyrażenie zwraca napis <code>"x"</code></td><td>incydent <code>EXTRACT_VALUE_ERROR</code>: oczekiwano NUMBER, otrzymano STRING</td></tr>
<tr><td>wyrażenie zwraca <code>null</code></td><td>incydent <code>EXTRACT_VALUE_ERROR</code>: oczekiwano NUMBER, otrzymano NULL</td></tr>
<tr><td>wyrażenie zwraca <code>50.7</code></td><td>incydent: oczekiwano liczby całkowitej w zakresie 32 bitów</td></tr>
<tr><td><code>101</code>, <code>500</code>, <code>-1</code>, <code>-5</code></td><td>przyjęte bez błędu</td></tr>
</tbody></table>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Zabezpiecz wyrażenie priorytetu</b></div><p>Incydent na priorytecie zatrzymuje sprawę, zanim ktokolwiek się nią zajmie, a priorytet to tylko kolejność. Lepiej napisać wyrażenie, które zawsze zwraca liczbę całkowitą, na przykład <code>= if customer.segment = "gold" then 80 else 20</code>, niż przekazywać do niego surową zmienną.</p></aside>
<h3>Streaming kontra odpytywanie: ta sama kolejka, inna kolejność</h3>
<p>Ostrzeżenie o streamingu sprawdziłem w aplikacji Spring Boot. Worker typu <code>m10-verify</code> pracuje 300 ms, aplikacja ma domyślny jeden wątek, a ja w ułamku sekundy tworzę 8 zwykłych instancji i 2 VIP. Przy odpytywaniu VIP-y zostały obsłużone zaraz po pierwszym jobie, który worker już miał w ręku. Przy streamingu, gdzie joby trafiają do workera w chwili utworzenia, kolejność odpowiada kolejności tworzenia i VIP-y były ostatnie.</p>
{code('text', PRIO_ORDER)}
<p>Priorytet działa tylko tam, gdzie joby rzeczywiście czekają w kolejce silnika. Jeśli wszystkie trafiają od razu do bufora workera, porządkowanie nie ma czego porządkować.</p>
""",
# 5 manual completion
f"""
<h3>Sprawdzone: zapomniane zakończenie</h3>
<p>Przy <code>autoComplete = false</code> najczęstszy błąd to ścieżka w kodzie, która nie kończy joba ani nie zgłasza niepowodzenia, na przykład wczesny <code>return</code>. Sprawdziłem, co wtedy robi silnik, workerem, który tylko loguje i wraca, z timeoutem 5 s.</p>
{code('java', FORGET_JAVA)}
{code('text', FORGET_OUT)}
<p>Ten sam job wraca co 5–6 sekund (timeout plus czas do następnego pytania), a liczba ponowień cały czas wynosi 3. Timeout nie jest niepowodzeniem, więc ponowienia nie maleją i incydent nigdy nie powstanie. W Operate instancja wygląda na zwykłą aktywną sprawę, a worker w kółko wykonuje pracę. Taki błąd widać tylko w logach albo w metrykach workera.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Przy ręcznym kończeniu każda ścieżka musi coś zgłosić</b></div><p>Kod z <code>autoComplete = false</code> pisz tak, aby każde wyjście z metody kończyło się zakończeniem, niepowodzeniem albo błędem BPMN, najlepiej w <code>try/finally</code>. Inaczej job krąży bez końca, a z dużym timeoutem sprawa po prostu stoi.</p></aside>
<h3>Sprawdzone: jobError i bpmnError bez przechwycenia</h3>
<p>Drugą parę workerów napisałem z automatycznym kończeniem i wyjątkami z klasy <code>CamundaError</code>. Pierwszy symuluje dostawcę, który odpowiada 429, i sam zmniejsza liczbę ponowień z odstępem 2 s. Drugi rzuca błąd biznesowy, którego proces nie przechwytuje, bo zadanie nie ma zdarzenia granicznego.</p>
{code('java', JOBERR_JAVA)}
{code('text', JOBERR_OUT)}
<p>Przebieg potwierdza kilka rzeczy naraz. Kolejne próby przychodziły co około 3 sekundy (2 s odstępu plus odpytywanie), z ponowieniami 3, 2 i 1, a po ostatniej powstał incydent <code>JOB_NO_RETRIES</code> z pełnym stosem wywołań w komunikacie. Zmienne przekazane w <code>jobError</code> zostały zapisane w zakresie zadania, a nie procesu, więc następny krok procesu ich nie zobaczy. Błąd BPMN bez przechwytującego zdarzenia dał incydent <code>UNHANDLED_ERROR_EVENT</code>, a zmienna <code>missingCustomer</code> nie trafiła do procesu w ogóle.</p>
<table><thead><tr><th>Co rzuca worker</th><th>Co dzieje się w procesie</th></tr></thead><tbody>
<tr><td>zwykły wyjątek</td><td>niepowodzenie, ponowienia minus 1, bez odstępu; na końcu incydent ze stosem</td></tr>
<tr><td><code>jobError(msg, vars, retries, backoff)</code></td><td>niepowodzenie z podanymi ponowieniami i odstępem; zmienne w zakresie zadania</td></tr>
<tr><td><code>bpmnError(code, msg, vars)</code> z przechwyceniem</td><td>przejście ścieżką zdarzenia błędu, zmienne dostępne</td></tr>
<tr><td><code>bpmnError</code> bez przechwycenia</td><td>incydent <code>UNHANDLED_ERROR_EVENT</code>, zmienne odrzucone</td></tr>
<tr><td>nic, przy <code>autoComplete = false</code></td><td>job wraca po timeoucie bez końca, bez incydentu</td></tr>
</tbody></table>
""",
]

EN = [
# 1
f"""
<h3>Checked on a cluster: who wins after a timeout</h3>
<p>The lifecycle description sounds simple, but the most interesting part is what happens between two workers when the first one did not make it before the timeout. I checked it on a local 8.10.13 cluster with a short Python script that talks to the REST API without any library. The process has one service task of type <code>m10-charge</code>. Worker A gets the job with a 2-second timeout, waits 2.5 seconds, then worker B takes the job, and finally both try to complete it, A first.</p>
{code('python', LEASE_PY_EN)}
{code('text', LEASE_OUT)}
<p>The first run (without a lease) shows behaviour many teams do not expect. The engine accepted the completion from worker A, even though the job formally belonged to B already. The variable <code>paidBy</code> in the process had the value <code>"A"</code>, and B, which had just done the same work, got 404 because the job no longer existed. The complete command only checks whether a job with that key exists and is in a state that allows completion; it does not check who activated it. I saw the same in two other cases: a job that a worker had failed with retries left could be completed straight away (204), because it was back in the pool, while a job with an incident (retries 0) rejected completion with 409 <code>INVALID_STATE</code> and the message "it is in state 'FAILED'".</p>
<table><thead><tr><th>Situation</th><th>Completion result</th></tr></thead><tbody>
<tr><td>A worker completes the job after its own timeout, before the second worker does</td><td>204, whoever reports first wins</td></tr>
<tr><td>The second worker completes the same job a moment later</td><td>404 <code>NOT_FOUND</code></td></tr>
<tr><td>A job failed with retries left, not activated yet</td><td>204</td></tr>
<tr><td>A job with an incident (retries 0)</td><td>409 <code>INVALID_STATE</code></td></tr>
<tr><td>A job activated with a lease, completed without a token or with an old token</td><td>409 <code>INVALID_STATE</code></td></tr>
</tbody></table>
<h3>Job leases (with lease) in 8.10</h3>
<p>Version 8.10 added the <code>withLease</code> field to activation. Each activation then gets its own opaque <code>jobLeaseToken</code>, and the complete, fail and throw-error commands must bring it. The second run of the script shows the difference: the late worker A got 409 with a clear message that the job may have been activated by another worker, and B's completion went through. The process result therefore comes from the worker that currently holds the job, not from the one that was quicker to report. Completing a leased job without a token is rejected too.</p>
<p>Leases have one important limitation, which I checked separately: a job activated once with a lease is from then on handed only to workers that also ask for a lease. A plain worker of the same type, polling without <code>withLease</code>, got an empty list even though the job was waiting in the pool after its timeout. The API documentation therefore recommends a uniform fleet of workers for a given job type. In the starter it is switched on with a single property:</p>
{code('yaml', LEASE_YAML)}
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A lease does not undo double work</b></div><p>The token protects only the process state: the result of one worker reaches the process. If both managed to charge the customer's card or send an email, the lease will not reverse it. Idempotency on the side of the external system, for example an operation key equal to the job key, is still needed.</p></aside>
<h3>Extending the timeout during the work</h3>
<p>When a worker knows that this time the work will take longer, it can extend its reservation instead of giving all jobs a long timeout. This is what <code>PATCH /v2/jobs/{{jobKey}}</code> with a <code>timeout</code> change is for. In the test a job with a 3-second timeout got 30 seconds this way, and a second worker that asked after 4 seconds got nothing.</p>
{code('bash', PATCH_TIMEOUT)}
<p>In job search (<code>POST /v2/jobs/search</code>) a job whose timeout passed has the state <code>TIMED_OUT</code>, and the <code>worker</code> field shows the last worker. It is a quick way to check after the fact whether a double execution could have happened.</p>
""",
# 2
f"""
<h3>Measurement: what polling costs</h3>
<p>The table above says streaming has minimal latency, but it is worth knowing which numbers we are talking about. I built a process with ten service tasks one after another, each handled by an empty worker in a Spring Boot application (starter 8.10.13), and measured the instance duration from the <code>startDate</code> and <code>endDate</code> fields in Operate. First with the default polling, then with one property changed.</p>
{code('yaml', STREAM_YAML)}
{code('text', CHAIN_OUT)}
<p>The difference is twelvefold and has a simple explanation. The default <code>poll-interval</code> in the starter is 100 ms: when the worker finishes a job and there are no more, it sends the next request at the latest after that time, and a new job appears only after the previous task completes. Ten tasks mean ten such gaps, hence an even second. With streaming the job reaches the worker right after it is created, so one task costs about 8 ms.</p>
<p>Under load the difference shrinks, because with many instances the worker almost always has something to do and does not wait for a request. With 50 instances started at once the median duration was 2.2–2.3 s with polling and 1.4–1.5 s with streaming.</p>
<table><thead><tr><th>Scenario</th><th>Polling</th><th>Streaming</th></tr></thead><tbody>
<tr><td>One instance, 10 tasks in a row</td><td>about 1000 ms</td><td>about 84 ms</td></tr>
<tr><td>50 instances at once, instance median</td><td>2.2–2.3 s</td><td>1.4–1.5 s</td></tr>
</tbody></table>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A process with many short steps</b></div><p>If a process has a dozen automated tasks and the client waits for the result (for example with <code>awaitCompletion</code>), the polling interval alone can add a second or two. This is the first case where streaming really pays off.</p></aside>
<h3>A worker restart and five minutes of silence</h3>
<p>During these measurements I ran into something that is easy to mistake for an outage. After stopping one worker application and starting another a few seconds later, 8 out of 100 new instances stalled. Their jobs had no worker in search, no application logged them, and after exactly five minutes (the default timeout) all eight were executed by the new application. I repeated it with named workers (<code>camunda.client.worker.defaults.name</code>) to rule out a mistake: jobs created about 9 seconds after application A stopped completed exactly 5 minutes and 1 second after they were created.</p>
<p>The explanation fits how long polling works: a job request waits on the server for up to <code>request-timeout</code> (10 s by default). The stopped application's request was not dropped straight away, so when new jobs appeared, the engine activated some of them for a request that nobody was waiting for any more. Such jobs return to the pool only after their timeout.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>A deployment after which some cases "hung"</b></div><p>With rolling deployments, when old replicas disappear while traffic continues, a small share of jobs can wait the full timeout. With the default 5 minutes this is usually harmless. With a timeout set to an hour "because it sometimes takes long", cases wait an hour after every deployment. It is one more reason to fit the timeout to the real working time and extend it for exceptions, instead of setting it very long for everyone.</p></aside>
""",
# 3
f"""
<h3>Measurement: threads matter more than max-jobs-active</h3>
<p>In the starter it is easy to miss the setting that decides throughput more than <code>max-jobs-active</code>. Worker methods are run by a thread pool of size <code>camunda.client.execution-threads</code>, and its default value in 8.10.13 is <b>1</b>. A worker can therefore hold 32 jobs but runs them one at a time. I checked this with a worker that simulates a slow external call lasting 200 ms and 100 instances started at once.</p>
{code('java', SLOW_JAVA)}
{code('yaml', THREADS_YAML)}
<table><thead><tr><th>Settings</th><th>100 instances, total time</th><th>Instance median</th></tr></thead><tbody>
<tr><td>default: 1 thread, max-jobs-active 32</td><td>21.0 s</td><td>10.4 s</td></tr>
<tr><td>8 threads, max-jobs-active 32</td><td>3.5 s</td><td>1.6 s</td></tr>
<tr><td>32 threads, max-jobs-active 32</td><td>1.5 s</td><td>0.6–0.7 s</td></tr>
<tr><td>32 threads, max-jobs-active 4</td><td>6.8 s</td><td>3.4 s</td></tr>
</tbody></table>
<p>The result with default settings is almost exactly 100 × 200 ms: the remaining jobs waited in the client's buffer for the only thread. Eight threads gave a sixfold speed-up, 32 threads a fourteenfold one. The last row shows the other side: with 32 threads but a limit of 4 active jobs, the worker runs at most four at a time, so most threads sit idle. Both settings must be chosen together: <code>max-jobs-active</code> says how much work the worker takes, and the number of threads how much of it it can run at once.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Jobs in the buffer have a timeout too</b></div><p>With one thread and 32 active jobs, the last job waits in the client for its turn. If the work is slow (say 15 s per job), 32 × 15 s is 8 minutes, more than the default timeout. Some jobs expire before the worker even starts them, go to another replica, and are then executed twice. For slow work, lower <code>max-jobs-active</code> or raise the number of threads.</p></aside>
<p>The thread pool is shared by all workers of the application. One slow job type with a large <code>max-jobs-active</code> can therefore block other types that wait for the same threads. For workers that mostly wait for the network, a sensible starting point is a few to a dozen or so threads; for CPU-heavy work no more threads than cores, and replicas do the rest of the scaling.</p>
""",
# 4
f"""
<h3>Checked on a cluster: order by priority</h3>
<p>I deployed a process with the priority <code>= if vip then 100 else 10</code>, started 8 ordinary instances, then 2 VIP instances and one without the <code>vip</code> variable, and then fetched the jobs over REST one at a time. The engine handed out both VIP jobs first, even though they were created later, and then the rest in creation order. The <code>priority</code> field is visible both in the activated job and in job search.</p>
{code('text', PRIO_OUT)}
<p>The instance without the <code>vip</code> variable did not cause an incident: <code>if null then ... else ...</code> takes the <code>else</code> branch, just like in the FEEL module. Other edge cases turn out differently and are worth knowing before the priority starts depending on data from outside.</p>
<table><thead><tr><th>Priority value</th><th>Result</th></tr></thead><tbody>
<tr><td>the literal <code>high</code> instead of a number</td><td>deployment rejected: "Expected 'priority' to be a literal integer or a FEEL expression"</td></tr>
<tr><td>the expression returns the string <code>"x"</code></td><td>incident <code>EXTRACT_VALUE_ERROR</code>: expected NUMBER, got STRING</td></tr>
<tr><td>the expression returns <code>null</code></td><td>incident <code>EXTRACT_VALUE_ERROR</code>: expected NUMBER, got NULL</td></tr>
<tr><td>the expression returns <code>50.7</code></td><td>incident: expected an integer within the 32-bit range</td></tr>
<tr><td><code>101</code>, <code>500</code>, <code>-1</code>, <code>-5</code></td><td>accepted without an error</td></tr>
</tbody></table>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Make the priority expression safe</b></div><p>An incident on the priority stops the case before anyone works on it, and the priority is only about order. It is better to write an expression that always returns an integer, for example <code>= if customer.segment = "gold" then 80 else 20</code>, than to pass a raw variable into it.</p></aside>
<h3>Streaming versus polling: the same queue, a different order</h3>
<p>I checked the streaming warning in a Spring Boot application. A worker of type <code>m10-verify</code> works for 300 ms, the application has the default single thread, and within a fraction of a second I create 8 ordinary instances and 2 VIP ones. With polling the VIPs were handled right after the first job the worker already had in hand. With streaming, where jobs reach the worker the moment they are created, the order matches creation order and the VIPs came last.</p>
{code('text', PRIO_ORDER)}
<p>Priority works only where jobs actually wait in the engine's queue. If they all go straight into the worker's buffer, there is nothing left to sort.</p>
""",
# 5
f"""
<h3>Checked: a forgotten completion</h3>
<p>With <code>autoComplete = false</code> the most common bug is a code path that neither completes the job nor reports a failure, for example an early <code>return</code>. I checked what the engine does then with a worker that only logs and returns, with a 5 s timeout.</p>
{code('java', FORGET_JAVA)}
{code('text', FORGET_OUT)}
<p>The same job comes back every 5–6 seconds (the timeout plus the time to the next request), and the retry count stays at 3 the whole time. A timeout is not a failure, so retries do not go down and an incident is never created. In Operate the instance looks like an ordinary active case, while the worker keeps doing the work over and over. Such a bug is visible only in logs or in worker metrics.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>With manual completion every path must report something</b></div><p>Write code with <code>autoComplete = false</code> so that every exit from the method ends with a completion, a failure or a BPMN error, ideally in <code>try/finally</code>. Otherwise the job circulates forever, and with a long timeout the case simply stands still.</p></aside>
<h3>Checked: jobError and an uncaught bpmnError</h3>
<p>I wrote the second pair of workers with automatic completion and exceptions from the <code>CamundaError</code> class. The first simulates a provider that answers 429 and lowers the retry count itself with a 2 s back-off. The second throws a business error that the process does not catch, because the task has no boundary event.</p>
{code('java', JOBERR_JAVA)}
{code('text', JOBERR_OUT)}
<p>The run confirms several things at once. The attempts came about 3 seconds apart (2 s back-off plus polling), with retries 3, 2 and 1, and after the last one a <code>JOB_NO_RETRIES</code> incident appeared with the full stack trace in its message. The variables passed in <code>jobError</code> were stored in the task's scope, not the process's, so the next step of the process will not see them. A BPMN error without a catching event produced an <code>UNHANDLED_ERROR_EVENT</code> incident, and the <code>missingCustomer</code> variable did not reach the process at all.</p>
<table><thead><tr><th>What the worker throws</th><th>What happens in the process</th></tr></thead><tbody>
<tr><td>an ordinary exception</td><td>failure, retries minus 1, no back-off; finally an incident with the stack trace</td></tr>
<tr><td><code>jobError(msg, vars, retries, backoff)</code></td><td>failure with the given retries and back-off; variables in the task scope</td></tr>
<tr><td><code>bpmnError(code, msg, vars)</code> with a catch</td><td>the error event path is taken, variables available</td></tr>
<tr><td><code>bpmnError</code> without a catch</td><td>incident <code>UNHANDLED_ERROR_EVENT</code>, variables dropped</td></tr>
<tr><td>nothing, with <code>autoComplete = false</code></td><td>the job returns after the timeout forever, no incident</td></tr>
</tbody></table>
""",
]
