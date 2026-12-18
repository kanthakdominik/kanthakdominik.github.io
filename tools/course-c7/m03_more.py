import html, re


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


def extra(h):
    """Reading minutes of an addition (same formula as the Camunda 8 course, no minimum)."""
    if not h:
        return 0
    words = len(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).split())
    return round(words / 90 + h.count('<pre>') * 1.5)


TX_JAVA = """
// 1) every service call is its own transaction
rs.startProcessInstanceByKey("m03two", tag + "-NOTX");
throw new IllegalStateException("after start");

// 2) the same call inside a Spring transaction
tx.executeWithoutResult(s -> {
    rs.startProcessInstanceByKey("m03two", tag + "-TX");
    throw new IllegalStateException("after start");
});
"""

TX_OUT = """
M03 A engine=default sameRuntimeService=true class=RuntimeServiceImpl
M03 B no tx: exception 'after start'
M03 B with TransactionTemplate: exception 'after start'
M03 B instances R22627-NOTX=1 R22627-TX=0
"""

START_OUT = """
M03 C two starts with the same business key -> 2 instances
M03 C startBeforeActivity(second): tasks=[second] variables={
  amount => Value '1500' of type 'PrimitiveValueType[integer]', isTransient=false
}
M03 C 200 starts in 1053 ms
"""

START_JAVA = """
ProcessInstanceWithVariables pw = rs.createProcessInstanceByKey("m03two")
    .businessKey(tag + "-MID")
    .setVariable("amount", 1500)
    .startBeforeActivity("second")      // skip "first"
    .executeWithVariablesInReturn();
"""

QUERY_OUT = """
M03 D singleResult on 2: ProcessEngineException: Query return 2 results instead of max 1
M03 D variableValueEquals(amount, 1500 Integer)=2 (1500L Long)=0 ("1500" String)=0
M03 D tasks with amount > 1900 (processVariableValueGreaterThan)=9
M03 D listPage(0,5) of 204 tasks -> 5
"""

TREE_JAVA = """
Bpmn.createExecutableProcess("m03tree").camundaHistoryTimeToLive(1).startEvent()
  .parallelGateway("fork")
    .userTask("a").endEvent("ea")
  .moveToNode("fork")
    .subProcess("sp").embeddedSubProcess()
       .startEvent("sps").userTask("b").endEvent("spe").subProcessDone()
    .endEvent("eb")
  .moveToNode("fork")
    .userTask("c").boundaryEvent("t").timerWithDuration("PT1H").endEvent("et")
  .moveToActivity("c").endEvent("ec").done();
"""

TREE_OUT = """
M03 E tasks=[a, b, c]
M03 E execution 8d521b3c parent=-        activity=null concurrent=false scope=true
M03 E execution 8d52424f parent=8d521b3c activity=a    concurrent=true  scope=false
M03 E execution 8d524250 parent=8d521b3c activity=null concurrent=true  scope=false
M03 E execution 8d526961 parent=8d521b3c activity=null concurrent=true  scope=false
M03 E execution 8d526964 parent=8d524250 activity=b    concurrent=false scope=true
M03 E execution 8d52de99 parent=8d526961 activity=c    concurrent=false scope=true

M03 E m03tree:1:8c84b8b8-... (processDefinition)
M03 E   sp (subProcess)
M03 E     b (userTask)
M03 E   c (userTask)
M03 E   a (userTask)
"""

REST_VARS = """
POST /engine-rest/process-definition/key/m03two/start
{"variables":{"a":{"value":1500}, "b":{"value":1500,"type":"Long"},
 "c":{"value":"2026-12-18T10:00:00.000+0100","type":"Date"},
 "d":{"value":15.5}, "e":{"value":true}, "f":{"value":"x"}}}

GET /process-instance/{id}/variables
  a Integer 1500
  b Long    1500
  c Date    2026-12-18T09:00:00.000+0000
  d Double  15.5
  e Boolean True
  f String  x

"c": {"value":"2026-12-18T10:00:00","type":"Date"}
-> 400 InvalidRequestException: Cannot convert value '2026-12-18T10:00:00' of type 'Date' to java type java.util.Date
"c": {"value":"1","type":"Money"}
-> 400 InvalidRequestException: Unsupported value type 'Money'
"""

REST_ERR = """
POST /task/{id}/complete            -> 204
POST /task/{id}/complete  (again)   -> 500 RestException: Cannot complete task ...: Cannot find task with id ...
GET  /task/{id}                     -> 404 InvalidRequestException: No matching task with id ...
POST /message {"messageName":"Paid"}, 2 waiting   -> 400 MismatchingMessageCorrelationException: ENGINE-13031 ...
POST /message {"messageName":"Paid"}, 1 waiting   -> 204
POST /message {"messageName":"Unknown"}           -> 400 ... No process definition or execution matches the parameters
POST /process-definition/key/nope/start           -> 404 No matching process definition with key: nope
GET  /user                                        -> 200 [{"id":"demo","firstName":"Demo",...}]   (no login)
"""

EXC_OUT = """
M03 F complete twice: NullValueException: Cannot find task with id 8c8d6b50-...: task is null
M03 F correlate with 2 waiting: MismatchingMessageCorrelationException: ENGINE-13031 Cannot correlate
      a message with name 'Paid' to a single execution. 2 executions match the correlation keys: ...
M03 F correlate with 0 waiting: MismatchingMessageCorrelationException: Cannot correlate message
      'Unknown': No process definition or execution matches the parameters
M03 F correlateAll -> 1
M03 F complete on suspended: SuspendedEntityInteractionException: ENGINE-03043 task with id '8d62e440-...' is suspended.
M03 F start unknown key: NullValueException: no processes deployed with key 'nope': processDefinition is null
"""

OL_JAVA = """
// T1: update counter, then wait 1.5 s before commit
tx.executeWithoutResult(s -> {
    rs.setVariable(pi, "counter", 1);
    t1Updated.countDown(); t2Started.await(); Thread.sleep(1500);
});
// T2: starts after T1's update, reads and writes the same variable
tx.execute(s -> {
    Object before = rs.getVariable(pi, "counter");
    t2Started.countDown();
    rs.setVariable(pi, "counter", 2);
    return "T2 committed (read " + before + ")";
});
"""

OL_OUT = """
M03 F T1 committed
M03 F T2 OptimisticLockingException: ENGINE-03005 Execution of 'UPDATE VariableInstanceEntity[8d675114-...]'
      failed. Entity was updated by another transaction concurrently.
M03 F counter now 1
"""

PL = [
# 1 ProcessEngine i serwisy
f"""
<h3>Serwis to cienka warstwa, transakcja należy do wołającego</h3>
<p>W laboratorium dopisałem do aplikacji klasę <code>M03Runner</code>, która po starcie wykonuje kolejne doświadczenia z Java API i wypisuje wyniki z przedrostkiem <code>M03</code>. Pierwsze dwa pokazują, czym jest serwis i gdzie kończy się transakcja:</p>
{code("java", TX_JAVA)}
{code("text", TX_OUT)}
<p>Wstrzyknięty bean <code>RuntimeService</code> to dokładnie ten sam obiekt, który zwraca <code>engine.getRuntimeService()</code>. Serwis niczego nie przechowuje; każde wywołanie tworzy komendę, wykonuje ją i zatwierdza. Stąd różnica w wynikach. Bez transakcji Springa start został zatwierdzony od razu, więc wyjątek rzucony linijkę niżej nic już nie zmienił i instancja <code>-NOTX</code> istnieje. W <code>TransactionTemplate</code> silnik dołączył do transakcji wołającego, a wyjątek wycofał ją razem ze startem.</p>
<table><thead><tr><th>Wywołanie</th><th>Gdzie kończy się transakcja</th><th>Skutek wyjątku po starcie</th></tr></thead><tbody>
<tr><td>serwis bez transakcji wokół</td><td>na końcu wywołania serwisu</td><td>instancja zostaje</td></tr>
<tr><td>serwis w <code>@Transactional</code> lub <code>TransactionTemplate</code></td><td>na końcu metody wołającej</td><td>instancja znika razem z resztą</td></tr>
</tbody></table>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Zapis biznesowy i start procesu razem</b></div><p>Jeśli zapisujesz zamówienie w tej samej bazie co silnik, obejmij zapis i start procesu jedną transakcją Springa. Albo powstanie jedno i drugie, albo nic. Przy osobnych bazach ta gwarancja znika i trzeba myśleć o idempotencji, do czego wrócimy w module o transakcjach.</p></aside>
""",
# 2 Startowanie instancji i business key
f"""
<h3>Business key nie jest unikalny</h3>
<p>Dwa starty z tym samym kluczem biznesowym przeszły bez błędu i dały dwie instancje. Silnik traktuje business key jak zwykłą, indeksowaną kolumnę, a nie jak identyfikator. Jeśli w Twojej domenie zamówienie może mieć tylko jeden proces, musisz to sprawdzić sam, na przykład zapytaniem przed startem albo unikalnym indeksem we własnej tabeli.</p>
{code("java", START_JAVA)}
{code("text", START_OUT)}
<p>Builder <code>createProcessInstanceByKey</code> z <code>startBeforeActivity</code> zaczął proces od razu od zadania <code>second</code>, pomijając <code>first</code>. To przydaje się w testach i przy ręcznym odtwarzaniu instancji, ale w kodzie produkcyjnym ukrywa przed modelem fakt, że ktoś ominął krok. Odpowiedź z <code>executeWithVariablesInReturn</code> zawiera zmienne z typem, więc widać, że 1500 zapisało się jako Integer.</p>
<p>Ostatnia linia to prosta miara: 200 startów procesu z zadaniem użytkownika w jednym wątku zajęło nieco ponad sekundę na PostgreSQL w kontenerze, czyli około 5 ms na start z zapisem do bazy. Dokładne liczby zależą od bazy i sieci, ale rząd wielkości pomaga ocenić, czy masowy import jest problemem.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Klucz a typ zmiennej</b></div><p>Liczba podana w Javie jako <code>1500</code> jest typu Integer, a <code>1500L</code> typu Long. Ma to znaczenie przy zapytaniach, co pokazuje następna lekcja.</p></aside>
""",
# 3 Query API
f"""
<h3>Pułapki zapytań w liczbach</h3>
<p>Po 200 startach z różnymi kwotami sprawdziłem kilka zapytań, które często pojawiają się w kodzie:</p>
{code("text", QUERY_OUT)}
<p>Wyniki prowadzą do trzech reguł.</p>
<ol>
<li><code>singleResult()</code> nie zwraca pierwszego wyniku, tylko rzuca wyjątek, gdy pasuje więcej niż jeden. Przy business key, który nie jest unikalny, to częsty błąd w kodzie, który przez miesiące działał na danych testowych.</li>
<li>Porównanie zmiennej uwzględnia typ. Zmienna zapisana jako Integer 1500 nie pasuje ani do Long 1500, ani do napisu „1500”. Wynik 0 nie oznacza błędu, tylko inny typ, więc łatwo go przeoczyć. Najprościej trzymać się jednego typu dla danej zmiennej w całym projekcie.</li>
<li>Stronicowanie przez <code>listPage</code> jest konieczne przy listach dla użytkowników. Zwykłe <code>list()</code> na 204 zadaniach działa, ale na setkach tysięcy wczytałoby wszystko do pamięci.</li>
</ol>
<p>Warunek <code>processVariableValueGreaterThan("amount", 1900)</code> zwrócił 9 zadań, czyli instancje z kwotami od 1910 do 1990. Takie zapytania wymagają złączenia z tabelą zmiennych, więc przy dużych tabelach ACT_RU_VARIABLE warto je mierzyć, zanim trafią na ekran listy zadań.</p>
""",
# 4 Drzewo egzekucji i activity instances
f"""
<h3>Sześć wykonań dla trzech tokenów</h3>
<p>Proces testowy ma bramkę równoległą z trzema gałęziami: zwykłe zadanie <code>a</code>, podproces z zadaniem <code>b</code> i zadanie <code>c</code> z timerem brzegowym. Model zbudowałem w Javie fluent API, bez Modelera:</p>
{code("java", TREE_JAVA)}
{code("text", TREE_OUT)}
<p>Trzy aktywne zadania to sześć wierszy w ACT_RU_EXECUTION. Korzeń to sama instancja procesu. Pod nim są trzy wykonania równoległe (concurrent), po jednym na gałąź. Gałąź <code>a</code> kończy się na tym poziomie, bo zwykłe zadanie nie potrzebuje własnego zakresu. Gałęzie <code>b</code> i <code>c</code> mają jeszcze jedno wykonanie z <code>scope=true</code>: podproces, bo ma własny zakres zmiennych, oraz zadanie <code>c</code>, bo timer brzegowy musi mieć wykonanie, do którego się przypnie. Wykonania równoległe nad nimi mają <code>activity=null</code>.</p>
<p>Drzewo activity instances pokazuje to samo bez szczegółów implementacji: proces, w nim podproces z <code>b</code> oraz zadania <code>c</code> i <code>a</code>. To drzewo widzisz w Cockpicie i to drzewo podajesz przy modyfikacji instancji. Liczenie wierszy w ACT_RU_EXECUTION jako miary liczby tokenów prowadzi do błędnych wniosków.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>W raportach używaj activity instances</b></div><p>Zapytania o executions mają sens przy korelacji i debugowaniu silnika. Do raportów o tym, gdzie stoją instancje, używaj <code>getActivityInstance</code> albo historii aktywności.</p></aside>
""",
# 5 REST API
f"""
<h3>Typy zmiennych w REST</h3>
<p>REST wymaga podania typu zmiennej albo zgaduje go z JSON. Sprawdziłem, co zapisuje się bez typu i jakie formaty dat przyjmuje:</p>
{code("text", REST_VARS)}
<p>Liczba całkowita bez typu staje się Integer, ułamek Double, a napis String. Data musi mieć milisekundy i strefę w formacie <code>yyyy-MM-dd'T'HH:mm:ss.SSSZ</code>; zapis ISO bez nich kończy się błędem 400. Silnik przechowuje datę jako chwilę w czasie i zwraca ją w strefie serwera, tutaj UTC, więc 10:00 w strefie +0100 wróciło jako 09:00.</p>

<h3>Kody odpowiedzi nie zawsze są spójne</h3>
{code("text", REST_ERR)}
<p>Większość błędów ma sensowne kody: brak definicji 404, niejednoznaczna korelacja 400. Wyjątkiem jest ponowne ukończenie zadania, które zwraca 500, chociaż to błąd klienta. Klient REST powinien więc rozpoznawać typ i treść błędu, a nie tylko kod. Ostatnia linia przypomina rzecz z modułu 1: <code>/engine-rest</code> w starterze nie wymaga logowania i zwraca listę użytkowników każdemu, kto ma dostęp do portu.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Włącz uwierzytelnianie</b></div><p>Przed wystawieniem REST poza localhost dodaj filtr uwierzytelniania (w Spring Boot rejestruje się <code>ProcessEngineAuthenticationFilter</code> albo używa Spring Security) i włącz autoryzacje. Moduł o bezpieczeństwie pokazuje to krok po kroku.</p></aside>
""",
# 6 Wyjątki silnika
f"""
<h3>Wyjątki wywołane na żywo</h3>
<p>Każdy wiersz poniżej to prawdziwe wywołanie Java API w laboratorium:</p>
{code("text", EXC_OUT)}
<p>Warto zwrócić uwagę na dwie rzeczy. Brak obiektu sygnalizuje <code>NullValueException</code>, a nie osobny „NotFound”, więc łapanie po klasie wymaga znajomości tej nazwy. Korelacja komunikatu rzuca ten sam <code>MismatchingMessageCorrelationException</code> zarówno przy braku pasującej instancji, jak i przy dwóch pasujących instancjach; rozróżnić je można tylko po treści. Gdy komunikat ma trafić do wszystkich pasujących instancji, użyj <code>correlateAll</code>.</p>

<h3>OptimisticLockingException w dwóch transakcjach</h3>
<p>Konflikt współbieżny łatwo wywołać celowo. Dwie transakcje zmieniają tę samą zmienną; pierwsza robi zmianę i czeka półtorej sekundy przed zatwierdzeniem, druga zaczyna po jej zmianie:</p>
{code("java", OL_JAVA)}
{code("text", OL_OUT)}
<p>Druga transakcja czekała na blokadę wiersza w PostgreSQL, a po zatwierdzeniu pierwszej jej <code>UPDATE ... WHERE REV_ = 1</code> nie trafił w żaden wiersz, bo rewizja już wzrosła. Silnik zgłosił to jako <code>OptimisticLockingException</code> i wycofał całą transakcję. Wygrała pierwsza wartość. W kodzie wywołującym silnik z API (kontroler, konsument kolejki) taki wyjątek trzeba złapać i ponowić całą operację od odczytu; w zadaniach job executora silnik robi to sam.</p>
""",
]

EN = [
# 1
f"""
<h3>A service is a thin layer; the transaction belongs to the caller</h3>
<p>In the lab I added a class <code>M03Runner</code> to the application. After startup it runs a series of Java API experiments and prints the results with an <code>M03</code> prefix. The first two show what a service is and where the transaction ends:</p>
{code("java", TX_JAVA)}
{code("text", TX_OUT)}
<p>The injected <code>RuntimeService</code> bean is exactly the same object that <code>engine.getRuntimeService()</code> returns. A service holds no state; each call creates a command, executes it and commits. Hence the difference in results. Without a Spring transaction the start was committed at once, so the exception thrown a line later changed nothing and the <code>-NOTX</code> instance exists. Inside <code>TransactionTemplate</code> the engine joined the caller's transaction, and the exception rolled it back together with the start.</p>
<table><thead><tr><th>Call</th><th>Where the transaction ends</th><th>Effect of an exception after the start</th></tr></thead><tbody>
<tr><td>service with no transaction around it</td><td>at the end of the service call</td><td>the instance stays</td></tr>
<tr><td>service in <code>@Transactional</code> or <code>TransactionTemplate</code></td><td>at the end of the calling method</td><td>the instance disappears with the rest</td></tr>
</tbody></table>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Business write and process start together</b></div><p>If you store the order in the same database as the engine, wrap the write and the process start in one Spring transaction. Either both happen or neither does. With separate databases this guarantee is gone and you need to think about idempotency, which we come back to in the module on transactions.</p></aside>
""",
# 2
f"""
<h3>The business key is not unique</h3>
<p>Two starts with the same business key went through without error and gave two instances. The engine treats the business key as an ordinary indexed column, not as an identifier. If in your domain an order may have only one process, you must check it yourself, for example with a query before the start or a unique index in your own table.</p>
{code("java", START_JAVA)}
{code("text", START_OUT)}
<p>The <code>createProcessInstanceByKey</code> builder with <code>startBeforeActivity</code> started the process directly at task <code>second</code>, skipping <code>first</code>. This is handy in tests and when recreating instances by hand, but in production code it hides from the model the fact that someone skipped a step. The response from <code>executeWithVariablesInReturn</code> contains typed variables, so you can see that 1500 was stored as an Integer.</p>
<p>The last line is a simple measure: 200 starts of a process with a user task in one thread took just over a second on PostgreSQL in a container, about 5 ms per start including the database write. Exact numbers depend on the database and the network, but the order of magnitude helps judge whether a bulk import is a problem.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Keys and variable types</b></div><p>A number written in Java as <code>1500</code> is an Integer, and <code>1500L</code> is a Long. This matters in queries, as the next lesson shows.</p></aside>
""",
# 3
f"""
<h3>Query pitfalls in numbers</h3>
<p>After the 200 starts with different amounts I checked a few queries that often appear in code:</p>
{code("text", QUERY_OUT)}
<p>The results lead to three rules.</p>
<ol>
<li><code>singleResult()</code> does not return the first result; it throws when more than one matches. With a business key that is not unique, this is a common bug in code that worked for months on test data.</li>
<li>Variable comparison takes the type into account. A variable stored as Integer 1500 matches neither Long 1500 nor the string "1500". A result of 0 is not an error, just a different type, so it is easy to miss. The simplest approach is to keep one type per variable across the whole project.</li>
<li>Paging with <code>listPage</code> is a must for user-facing lists. A plain <code>list()</code> on 204 tasks works, but on hundreds of thousands it would load everything into memory.</li>
</ol>
<p>The condition <code>processVariableValueGreaterThan("amount", 1900)</code> returned 9 tasks, the instances with amounts from 1910 to 1990. Such queries need a join with the variable table, so with large ACT_RU_VARIABLE tables measure them before they reach a task list screen.</p>
""",
# 4
f"""
<h3>Six executions for three tokens</h3>
<p>The test process has a parallel gateway with three branches: a plain task <code>a</code>, a subprocess with task <code>b</code>, and task <code>c</code> with a boundary timer. I built the model in Java with the fluent API, without the Modeler:</p>
{code("java", TREE_JAVA)}
{code("text", TREE_OUT)}
<p>Three active tasks are six rows in ACT_RU_EXECUTION. The root is the process instance itself. Under it are three concurrent executions, one per branch. Branch <code>a</code> ends at that level, because a plain task needs no scope of its own. Branches <code>b</code> and <code>c</code> have one more execution with <code>scope=true</code>: the subprocess, because it has its own variable scope, and task <code>c</code>, because the boundary timer needs an execution to attach to. The concurrent executions above them have <code>activity=null</code>.</p>
<p>The activity instance tree shows the same thing without implementation details: the process, inside it the subprocess with <code>b</code>, and tasks <code>c</code> and <code>a</code>. This is the tree you see in Cockpit and the tree you refer to when modifying an instance. Counting rows in ACT_RU_EXECUTION as a measure of tokens leads to wrong conclusions.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Use activity instances in reports</b></div><p>Execution queries make sense for correlation and for debugging the engine. For reports on where instances stand, use <code>getActivityInstance</code> or the activity history.</p></aside>
""",
# 5
f"""
<h3>Variable types in REST</h3>
<p>REST needs the variable type or guesses it from JSON. I checked what is stored without a type and which date formats are accepted:</p>
{code("text", REST_VARS)}
<p>An integer without a type becomes an Integer, a fraction a Double and text a String. A date must have milliseconds and a zone in the format <code>yyyy-MM-dd'T'HH:mm:ss.SSSZ</code>; ISO without them ends with a 400 error. The engine stores a date as a point in time and returns it in the server's zone, here UTC, so 10:00 at +0100 came back as 09:00.</p>

<h3>Response codes are not always consistent</h3>
{code("text", REST_ERR)}
<p>Most errors have sensible codes: a missing definition 404, an ambiguous correlation 400. The exception is completing a task a second time, which returns 500 although it is a client error. A REST client should therefore recognise the error type and message, not just the code. The last line repeats a point from module 1: <code>/engine-rest</code> in the starter requires no login and returns the user list to anyone who can reach the port.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Turn on authentication</b></div><p>Before exposing REST beyond localhost, add an authentication filter (in Spring Boot you register <code>ProcessEngineAuthenticationFilter</code> or use Spring Security) and enable authorizations. The security module shows this step by step.</p></aside>
""",
# 6
f"""
<h3>Exceptions triggered live</h3>
<p>Each line below is a real Java API call in the lab:</p>
{code("text", EXC_OUT)}
<p>Two things are worth noting. A missing object is signalled by <code>NullValueException</code>, not a separate "NotFound", so catching by class requires knowing that name. Message correlation throws the same <code>MismatchingMessageCorrelationException</code> for zero and for two matching instances; only the message tells them apart. When a message should reach all matching instances, use <code>correlateAll</code>.</p>

<h3>OptimisticLockingException in two transactions</h3>
<p>A concurrency conflict is easy to trigger on purpose. Two transactions change the same variable; the first makes its change and waits a second and a half before committing, the second starts after that change:</p>
{code("java", OL_JAVA)}
{code("text", OL_OUT)}
<p>The second transaction waited for the row lock in PostgreSQL, and after the first one committed, its <code>UPDATE ... WHERE REV_ = 1</code> matched no row, because the revision had already increased. The engine reported this as <code>OptimisticLockingException</code> and rolled back the whole transaction. The first value won. In code that calls the engine through the API (a controller, a queue consumer) you must catch this exception and retry the whole operation from the read; in job executor jobs the engine does it for you.</p>
""",
]
