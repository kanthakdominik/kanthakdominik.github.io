import html, re


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


def extra(h):
    """Reading minutes of an addition (same formula as the Camunda 8 course, no minimum)."""
    if not h:
        return 0
    words = len(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).split())
    return round(words / 90 + h.count('<pre>') * 1.5)


EXT_XML = """
<!-- typo.bpmn: one letter missing -->
<bpmn:userTask id="x" camunda:asignee="demo"/>
<!-- okassign.bpmn -->
<bpmn:userTask id="x" camunda:assignee="demo"/>
<!-- badns.bpmn: correct attributes, namespace ends with ...bpmnx -->
xmlns:camunda="http://camunda.org/schema/1.0/bpmnx"
"""

EXT_OUT = """
typo.bpmn:     200 deployment f5be8c80 defs typo v1
okassign.bpmn: 200 deployment f5c59163 defs okassign v1
badns.bpmn:    400 ParseException: ENGINE-09005 Could not parse BPMN process. Errors:
* ENGINE-12018 History Time To Live (TTL) cannot be null. ...

start typo     -> task x, assignee None
start okassign -> task x, assignee demo
"""

ASYNC_OUT = """
POST .../key/syncsvc/start {"fail": true}   -> 500 in 0.020 s
POST .../key/async/start   {"fail": true}   -> 200 in 0.031 s

DELEGATE x thread=http-nio-8097-exec-5   instance=f9292ed9...   (syncsvc)
DELEGATE x thread=camundaTaskExecutor-1  instance=f92d267e...   (async)
DELEGATE x thread=camundaTaskExecutor-2  instance=f92d267e...
DELEGATE x thread=camundaTaskExecutor-3  instance=f92d267e...

GET /job?processDefinitionKey=async       -> retries 0, "payment gateway down"
GET /incident?processDefinitionKeyIn=async -> failedJob, activity x, "payment gateway down"
"""

COVER_OUT = """
complex.bpmn:      400 ParseException: ... Invalid destination 'x' of sequence flow 'f1'
adhoc.bpmn:        400 ParseException: ... Invalid destination 'x' of sequence flow 'f1'
loop.bpmn:         200 deployment ... defs loop v1          (task executed once)
transaction.bpmn:  200 deployment ... defs transaction v1
inclusive.bpmn:    200 deployment ... defs inclusive v1
notexec.bpmn:      200 deployment ... (no new definitions)
nottl.bpmn:        400 ParseException: ... ENGINE-12018 History Time To Live (TTL) cannot be null
nodelegate.bpmn:   400 ParseException: ... One of the attributes 'class', 'delegateExpression',
                       'type', or 'expression' is mandatory on serviceTask
eventbased.bpmn:   400 ParseException: ... Event based gateway can only be connected to
                       elements of type intermediateCatchEvent
multiplestart.bpmn 200   message M1 -> 1 instance, signal S1 -> 0 instances
"""

JUEL_OUT = """
expression                                    variables                -> result
${amount > 1000}                              {"amount": 1500}         -> r = True (Boolean)
${amount > 1000}                              {}                       -> Cannot instantiate process definition
                                                                          juel1:1:...: Unknown property used in
                                                                          expression: ${amount > 1000}
${amount > 1000}                              {"amount": "1500"}       -> r = True (Boolean)
${amount > 1000}                              {"amount": "abc"}        -> Error while evaluating expression
${amount > 1000}                              {"amount": null}         -> r = False (Boolean)
${amount / 3}                                 {"amount": 10}           -> r = 3.3333333333333335 (Double)
${status == 'OK'}                             {"status": "ok"}         -> r = False (Boolean)
${execution.getVariable('amount') == null}    {}                       -> r = True (Boolean)
${empty items}                                {}                       -> Unknown property used in expression
${execution.hasVariable('items') and items.size() > 0}  {}             -> r = False (Boolean)
${customer.prop('name').stringValue()}        {"customer": Json}       -> r = 'ACME' (String)
${S(customer).prop('name').stringValue()}     {"customer": Json}       -> r = 'ACME' (String)
"""

JUEL_TASK = """
<bpmn:serviceTask id="x" camunda:expression="${amount > 1000}" camunda:resultVariable="r"/>

POST /engine-rest/process-definition/key/juel0/start
{"variables": {"amount": {"value": 1500, "type": "Integer"}}, "withVariablesInReturn": true}
"""

VER_OUT = """
1. first deploy
invoice.bpmn: 200 deployment 0c7e5e74 defs invoice v1
2. same file, no filtering
invoice.bpmn: 200 deployment 0c85ff97 defs invoice v2
3. same file, enable-duplicate-filtering=true
invoice.bpmn: 200 deployment 0c85ff97 (no new definitions)
4. changed task name, filtering
invoice.bpmn: 200 deployment 0c94ccaa defs invoice v3
5. back to the content of v1, filtering
invoice.bpmn: 200 deployment 0c9ce2fd defs invoice v4

GET /process-definition?key=invoice&sortBy=version
v1 versionTag=1.0   v2 versionTag=1.0   v3 versionTag=1.0   v4 versionTag=1.0
"""

CALL_OUT = """
child not deployed:
start parent  -> Cannot instantiate process definition parent:1:...: no processes deployed
                 with key 'child' ... processDefinition is null

child deployed once (version 1, versionTag 1.0):
start parent  (binding latest)                -> 200, instance 0f89a2b0...
start parentv (binding version, 99)           -> no processes deployed with key = 'child',
                                                 version = '99' and tenant-id = 'null'
start parentt (binding versionTag, "2.0")     -> no processes deployed with key = 'child',
                                                 versionTag = '2.0' and tenant-id = 'null'
"""

MI_XML = """
<bpmn:userTask id="x" name="Review" camunda:assignee="${reviewer}">
  <bpmn:multiInstanceLoopCharacteristics camunda:collection="${reviewers}"
                                         camunda:elementVariable="reviewer">
    <bpmn:completionCondition>${nrOfCompletedInstances >= 2}</bpmn:completionCondition>
  </bpmn:multiInstanceLoopCharacteristics>
</bpmn:userTask>
"""

MI_OUT = """
reviewers = ["anna","olek","ewa"] as type Json
mi  (collection ${reviewers})            -> ENGINE-02024 Expression '${reviewers}' didn't resolve
                                            to type 'Collection'.
mi2 (collection ${reviewers.elements()},
     assignee ${reviewer.stringValue()}) -> tasks anna, olek, ewa; 5 executions

reviewers = java.util.ArrayList (Object, serialized as JSON)
mi  -> tasks anna, olek, ewa

GET /process-instance/{id}/variables     -> ['reviewers']   (no nrOf... at instance level)

complete anna, complete olek             -> 204, 204
task count 0, history state COMPLETED
history tasks: anna completed, olek completed, ewa deleted
"""

PL = [
# 1 Rozszerzenia camunda: w XML
f"""
<h3>Literówka w atrybucie: sprawdzenie</h3>
<p>Atrybuty <code>camunda:</code> są dla parsera BPMN zwykłymi atrybutami z obcej przestrzeni nazw. Silnik czyta te, które zna, a resztę pomija bez słowa. Sprawdziłem to na trzech plikach: jednym z literówką w <code>assignee</code>, jednym poprawnym i jednym, w którym literówka jest w adresie przestrzeni nazw:</p>
{code("xml", EXT_XML)}
{code("text", EXT_OUT)}
<p>Plik z literówką wdrożył się bez żadnego ostrzeżenia, a zadanie trafiło do nikogo. W prawdziwym projekcie objawia się to tak, że zadania „giną”: nie ma ich na liście użytkownika, a jedyny ślad to puste pole assignee w Cockpicie. Ciekawszy jest trzeci przypadek. Zmiana jednej litery w adresie przestrzeni nazw sprawia, że parser przestaje widzieć wszystkie atrybuty Camundy naraz. Błąd, który dostaliśmy, dotyczy jednak czegoś innego: brakuje <code>historyTimeToLive</code>, bo ten atrybut też był w przestrzeni <code>camunda:</code>. Komunikat prowadzi więc w złą stronę.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Silnik nie waliduje rozszerzeń</b></div><p>Wdrożenie bez błędu nie znaczy, że silnik zrozumiał model. Modeler podpowiada poprawne nazwy w panelu właściwości, ale XML edytowany ręcznie albo generowany skryptem nie przechodzi żadnej kontroli. Dobrym zwyczajem jest test jednostkowy, który po starcie instancji sprawdza assignee albo grupę kandydatów pierwszego zadania.</p></aside>

<h3>asyncBefore zmienia wątek i transakcję</h3>
<p>Najważniejszym rozszerzeniem w praktyce jest <code>camunda:asyncBefore</code>. Ten sam delegat z modułu 1, który rzuca wyjątek przy zmiennej <code>fail</code>, wdrożyłem w dwóch procesach: zwykłym i z <code>asyncBefore="true"</code> na zadaniu serwisowym.</p>
{code("text", ASYNC_OUT)}
<p>Bez asynchroniczności klient dostał błąd 500, a instancji nie ma nigdzie. Z <code>asyncBefore</code> start zwrócił 200, bo transakcja startu kończy się na granicy przed zadaniem i zapisuje zadanie dla job executora. Delegat wykonał się trzy razy w wątkach <code>camundaTaskExecutor</code>, po czym silnik ustawił liczbę ponowień na 0 i założył incydent <code>failedJob</code>. Instancja żyje, czeka na naprawę i jest widoczna w Cockpicie. To jest zachowanie, którego zwykle oczekujemy od procesu biznesowego, i dlatego moduł 7 wraca do granic transakcji szczegółowo.</p>
<table><thead><tr><th>Ustawienie</th><th>Odpowiedź startu</th><th>Wątek delegata</th><th>Po błędzie</th></tr></thead><tbody>
<tr><td>bez async</td><td>500</td><td>wątek HTTP klienta</td><td>brak instancji, brak historii</td></tr>
<tr><td><code>asyncBefore="true"</code></td><td>200</td><td>job executor</td><td>3 próby, incydent, instancja czeka</td></tr>
</tbody></table>
""",
# 2 Pokrycie BPMN w C7
f"""
<h3>Co parser robi z nieobsługiwanymi elementami</h3>
<p>Lista obsługiwanych elementów to jedno, a zachowanie parsera przy elementach spoza listy to drugie. Wygenerowałem skryptem małe procesy, każdy z jednym badanym elementem między startem a końcem, i wdrożyłem je przez REST na 7.24.0:</p>
{code("text", COVER_OUT)}
<p>Wyniki dzielą się na trzy grupy, a każda wymaga innej czujności.</p>
<table><thead><tr><th>Grupa</th><th>Przykłady</th><th>Co widać</th></tr></thead><tbody>
<tr><td>Odrzucone z mylącym komunikatem</td><td>complex gateway, ad-hoc subprocess</td><td>Parser w ogóle nie tworzy elementu, więc skarży się na przepływ, który do niego prowadzi. Komunikat nie mówi, że element jest nieobsługiwany.</td></tr>
<tr><td>Przyjęte i pominięte</td><td>standardLoopCharacteristics</td><td>Wdrożenie przechodzi, a zadanie wykonuje się raz. Pętla narysowana w modelu po prostu nie działa.</td></tr>
<tr><td>Odrzucone z jasnym komunikatem</td><td>serviceTask bez implementacji, event-based gateway z zadaniem za sobą, brak TTL</td><td>Komunikat wskazuje element i brakujący atrybut.</td></tr>
</tbody></table>
<p>Dwie rzeczy warto zapamiętać osobno. Proces z <code>isExecutable="false"</code> wdraża się bez błędu, ale nie powstaje z niego żadna definicja, więc próba startu kończy się komunikatem o braku procesu. Zdarza się to przy diagramach skopiowanych z dokumentacji analityka. Druga rzecz to zdarzenie startowe z kilkoma definicjami naraz (message i signal). Silnik je przyjął, ale start zadziałał tylko przez komunikat M1; sygnał S1 nie uruchomił żadnej instancji. Zdarzenia typu multiple lepiej więc rozbić na osobne zdarzenia startowe.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Pętla standardowa</b></div><p>Jeśli zadanie ma się powtarzać, użyj multi-instance sekwencyjnego albo jawnej pętli z bramką XOR wracającą przed zadanie. Symbol pętli standardowej w C7 jest tylko rysunkiem.</p></aside>
""",
# 3 Wyrażenia JUEL
f"""
<h3>Jak JUEL traktuje typy i brakujące zmienne</h3>
<p>Żeby zobaczyć prawdziwe wyniki wyrażeń, użyłem zadania serwisowego z <code>camunda:expression</code> i <code>resultVariable</code>. Każde wyrażenie to osobny proces, uruchamiany z innymi zmiennymi, a wynik czytam z odpowiedzi startu dzięki <code>withVariablesInReturn</code>:</p>
{code("xml", JUEL_TASK)}
{code("text", JUEL_OUT)}
<p>Z tej tabeli wynikają cztery praktyczne reguły.</p>
<ol>
<li>Brakująca zmienna nie daje wartości null ani false, tylko wyjątek „Unknown property used in expression”. Przy starcie przez REST cała transakcja się wycofuje i instancja nie powstaje. Dotyczy to także <code>empty items</code>, które wygląda na bezpieczne sprawdzenie, a nie jest.</li>
<li>Zmienna istniejąca z wartością null zachowuje się inaczej: porównanie <code>null &gt; 1000</code> daje false. Granica przebiega więc między „nie ma zmiennej” a „zmienna jest pusta”.</li>
<li>JUEL przekształca typy. Napis „1500” został porównany z liczbą i dał true, a napis „abc” skończył się błędem dopiero przy wykonaniu. Dzielenie liczb całkowitych daje Double, a porównanie napisów rozróżnia wielkość liter.</li>
<li>Bezpieczne sprawdzanie zmiennej, której może nie być, robi się przez <code>execution.getVariable('x')</code> albo <code>execution.hasVariable('x')</code>. Operator <code>and</code> jest leniwy, więc <code>items.size()</code> nie zostało wywołane.</li>
</ol>
<p>Zmienne typu Json (Spin) dają się czytać metodami <code>prop()</code> i <code>stringValue()</code>, zarówno bezpośrednio, jak i przez funkcję <code>S()</code>. Wymaga to wtyczki <code>camunda-engine-plugin-spin</code>; bez niej wyrażenie nie zna tych metod.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Warunki na przepływach</b></div><p>Te same reguły obowiązują w warunkach bramek. Warunek <code>${{amount &gt; 1000}}</code> na przepływie zatrzyma instancję wyjątkiem, jeśli zmiennej <code>amount</code> nie ma. W Camundzie 8 FEEL zwraca w takiej sytuacji null, co prowadzi do innych błędów, więc przy migracji warto sprawdzić oba przypadki.</p></aside>
""",
# 4 Wdrożenia i wersjonowanie definicji
f"""
<h3>Filtrowanie duplikatów porównuje tylko z ostatnią wersją</h3>
<p>Sprawdziłem, kiedy wdrożenie tworzy nową wersję. Ten sam plik <code>invoice.bpmn</code> z <code>versionTag="1.0"</code> wdrażałem przez REST pięć razy, raz bez filtrowania, potem z <code>enable-duplicate-filtering=true</code>:</p>
{code("text", VER_OUT)}
<p>Bez filtrowania każde wdrożenie, nawet identycznego pliku, tworzy nową wersję. Z filtrowaniem silnik zwraca istniejące wdrożenie i nie zakłada definicji. Krok piąty jest najbardziej pouczający: zawartość identyczna z wersją 1 dała wersję 4, bo silnik porównuje zasób tylko z ostatnim wdrożeniem o tej samej nazwie, a nie z całą historią. Powrót do starej treści zawsze oznacza nową wersję.</p>
<p>Druga obserwacja dotyczy <code>versionTag</code>. Wszystkie cztery wersje mają tag „1.0”, bo silnik go nie pilnuje i nie wymaga, żeby był unikalny. Tag jest tylko etykietą, którą sami musimy zmieniać, a wiązanie call activity po tagu (lekcja 5) bierze najnowszą wersję z danym tagiem.</p>
<table><thead><tr><th>Sytuacja</th><th>Bez filtrowania</th><th>Z filtrowaniem</th></tr></thead><tbody>
<tr><td>Ten sam plik drugi raz</td><td>nowa wersja</td><td>istniejące wdrożenie</td></tr>
<tr><td>Zmieniona zawartość</td><td>nowa wersja</td><td>nowa wersja</td></tr>
<tr><td>Powrót do starszej zawartości</td><td>nowa wersja</td><td>nowa wersja</td></tr>
</tbody></table>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Wersje rosnące przy każdym restarcie</b></div><p>Aplikacja, która wdraża procesy przy starcie bez filtrowania, po kilku miesiącach ma setki wersji tej samej definicji. Starter Spring Boot domyślnie filtruje duplikaty, ale własny kod wdrożeniowy albo skrypt CI łatwo o tym zapomina.</p></aside>
""",
# 5 Call activity i multi-instance
f"""
<h3>Wiązanie wersji: błąd przy starcie, nie przy wdrożeniu</h3>
<p>Proces nadrzędny z call activity wdraża się nawet wtedy, gdy procesu podrzędnego nie ma. Problem wychodzi dopiero przy wykonaniu:</p>
{code("text", CALL_OUT)}
<p>Każdy z tych błędów cofnął transakcję startu, więc instancja nadrzędna w ogóle nie powstała. Gdyby przed call activity stał punkt asynchroniczny albo zadanie użytkownika, ten sam błąd skończyłby się incydentem w działającej instancji. Wiązanie <code>version</code> i <code>versionTag</code> trzeba więc traktować jako zależność wdrożeniową: proces podrzędny w wymaganej wersji musi trafić na serwer wcześniej albo w tym samym wdrożeniu.</p>

<h3>Kolekcja multi-instance musi być kolekcją Javy</h3>
<p>Typowa konfiguracja recenzji przez kilka osób z warunkiem zakończenia po dwóch akceptacjach:</p>
{code("xml", MI_XML)}
{code("text", MI_OUT)}
<p>Lista przekazana przez REST jako zmienna typu Json nie jest dla silnika kolekcją, więc start kończy się błędem ENGINE-02024. Są dwa wyjścia: wywołać na niej <code>elements()</code> i czytać elementy przez <code>stringValue()</code>, albo przekazać zwykłą listę Javy (zmienna Object, serializowana do JSON). Obie drogi dały trzy zadania naraz i pięć wykonań: instancję procesu, ciało multi-instance i trzy wykonania wewnętrzne.</p>
<p>Zmienne <code>nrOfInstances</code>, <code>nrOfCompletedInstances</code> i <code>nrOfActiveInstances</code> istnieją tylko na wykonaniu ciała multi-instance, więc odczyt zmiennych instancji procesu ich nie pokazuje. Warunek zakończenia zadziałał zgodnie z oczekiwaniem: po dwóch akceptacjach trzecie zadanie zostało usunięte, a w historii ma powód <code>deleted</code> zamiast <code>completed</code>. Raporty liczące zadania z historii powinny to rozróżniać.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Wyniki z równoległych instancji</b></div><p>W C7 nie ma odpowiednika <code>outputCollection</code> z Camundy 8. Wynik każdej recenzji zapisuj w zmiennej lokalnej i zbieraj w listenerze end albo w osobnej tabeli, bo zwykły zapis do zmiennej procesu nadpisuje się między instancjami.</p></aside>
""",
]

EN = [
# 1
f"""
<h3>A typo in an attribute: a check</h3>
<p>To the BPMN parser, <code>camunda:</code> attributes are ordinary attributes from a foreign namespace. The engine reads the ones it knows and silently skips the rest. I checked this with three files: one with a typo in <code>assignee</code>, one correct and one with a typo in the namespace URI:</p>
{code("xml", EXT_XML)}
{code("text", EXT_OUT)}
<p>The file with the typo deployed without any warning, and the task went to nobody. In a real project this shows up as tasks that "disappear": they are not on anyone's list, and the only trace is an empty assignee field in Cockpit. The third case is more interesting. Changing one letter in the namespace URI makes the parser blind to all Camunda attributes at once. The error we got is about something else, though: <code>historyTimeToLive</code> is missing, because that attribute was in the <code>camunda:</code> namespace too. The message points the wrong way.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The engine does not validate extensions</b></div><p>A deployment without errors does not mean the engine understood the model. The Modeler suggests correct names in the properties panel, but hand-edited or script-generated XML passes no check. A good habit is a unit test that starts an instance and checks the assignee or candidate group of the first task.</p></aside>

<h3>asyncBefore changes the thread and the transaction</h3>
<p>The most important extension in practice is <code>camunda:asyncBefore</code>. I deployed the delegate from module 1, which throws when the <code>fail</code> variable is set, in two processes: a plain one and one with <code>asyncBefore="true"</code> on the service task.</p>
{code("text", ASYNC_OUT)}
<p>Without asynchrony the client got a 500 error and the instance exists nowhere. With <code>asyncBefore</code> the start returned 200, because the start transaction ends at the boundary before the task and stores a job for the job executor. The delegate ran three times in <code>camundaTaskExecutor</code> threads, after which the engine set the retries to 0 and created a <code>failedJob</code> incident. The instance is alive, waits for a fix and is visible in Cockpit. That is the behaviour we usually expect from a business process, which is why module 7 covers transaction boundaries in detail.</p>
<table><thead><tr><th>Setting</th><th>Start response</th><th>Delegate thread</th><th>After the error</th></tr></thead><tbody>
<tr><td>no async</td><td>500</td><td>the client's HTTP thread</td><td>no instance, no history</td></tr>
<tr><td><code>asyncBefore="true"</code></td><td>200</td><td>job executor</td><td>3 attempts, incident, instance waits</td></tr>
</tbody></table>
""",
# 2
f"""
<h3>What the parser does with unsupported elements</h3>
<p>The list of supported elements is one thing; how the parser behaves with elements outside the list is another. I generated small processes with a script, each with one element under test between the start and the end, and deployed them through REST on 7.24.0:</p>
{code("text", COVER_OUT)}
<p>The results fall into three groups, and each needs a different kind of care.</p>
<table><thead><tr><th>Group</th><th>Examples</th><th>What you see</th></tr></thead><tbody>
<tr><td>Rejected with a misleading message</td><td>complex gateway, ad-hoc subprocess</td><td>The parser does not create the element at all, so it complains about the flow leading to it. The message does not say the element is unsupported.</td></tr>
<tr><td>Accepted and ignored</td><td>standardLoopCharacteristics</td><td>The deployment succeeds and the task runs once. The loop drawn in the model simply does nothing.</td></tr>
<tr><td>Rejected with a clear message</td><td>serviceTask with no implementation, event-based gateway followed by a task, missing TTL</td><td>The message names the element and the missing attribute.</td></tr>
</tbody></table>
<p>Two things are worth remembering separately. A process with <code>isExecutable="false"</code> deploys without error, but no definition is created from it, so a start fails with a message saying there is no such process. This happens with diagrams copied from an analyst's documentation. The second is a start event with several definitions at once (message and signal). The engine accepted it, but only message M1 started an instance; signal S1 started none. Multiple events are better split into separate start events.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The standard loop</b></div><p>If a task must repeat, use a sequential multi-instance or an explicit loop with an XOR gateway going back before the task. The standard loop marker in C7 is only a drawing.</p></aside>
""",
# 3
f"""
<h3>How JUEL treats types and missing variables</h3>
<p>To see real results of expressions I used a service task with <code>camunda:expression</code> and <code>resultVariable</code>. Each expression is a separate process started with different variables, and I read the result from the start response thanks to <code>withVariablesInReturn</code>:</p>
{code("xml", JUEL_TASK)}
{code("text", JUEL_OUT)}
<p>Four practical rules follow from this table.</p>
<ol>
<li>A missing variable gives neither null nor false, but the exception "Unknown property used in expression". When starting through REST the whole transaction rolls back and no instance is created. This also applies to <code>empty items</code>, which looks like a safe check and is not.</li>
<li>An existing variable whose value is null behaves differently: the comparison <code>null &gt; 1000</code> gives false. The line runs between "there is no variable" and "the variable is empty".</li>
<li>JUEL converts types. The string "1500" was compared with a number and gave true, while the string "abc" failed only at run time. Integer division gives a Double, and string comparison is case-sensitive.</li>
<li>A variable that may be missing is checked safely through <code>execution.getVariable('x')</code> or <code>execution.hasVariable('x')</code>. The <code>and</code> operator is lazy, so <code>items.size()</code> was never called.</li>
</ol>
<p>Json (Spin) variables can be read with <code>prop()</code> and <code>stringValue()</code>, both directly and through the <code>S()</code> function. This needs the <code>camunda-engine-plugin-spin</code> plugin; without it the expression does not know these methods.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Conditions on flows</b></div><p>The same rules apply to gateway conditions. The condition <code>${{amount &gt; 1000}}</code> on a flow stops the instance with an exception if the <code>amount</code> variable does not exist. In Camunda 8, FEEL returns null in that situation, which leads to other errors, so check both cases when migrating.</p></aside>
""",
# 4
f"""
<h3>Duplicate filtering compares only with the latest version</h3>
<p>I checked when a deployment creates a new version. I deployed the same <code>invoice.bpmn</code> file with <code>versionTag="1.0"</code> through REST five times, once without filtering, then with <code>enable-duplicate-filtering=true</code>:</p>
{code("text", VER_OUT)}
<p>Without filtering every deployment, even of an identical file, creates a new version. With filtering the engine returns the existing deployment and creates no definition. Step five is the most instructive: content identical to version 1 produced version 4, because the engine compares the resource only with the latest deployment of the same name, not with the whole history. Going back to old content always means a new version.</p>
<p>The second observation concerns <code>versionTag</code>. All four versions carry the tag "1.0", because the engine does not police it and does not require it to be unique. The tag is just a label we must change ourselves, and a call activity bound by tag (lesson 5) takes the latest version with that tag.</p>
<table><thead><tr><th>Situation</th><th>Without filtering</th><th>With filtering</th></tr></thead><tbody>
<tr><td>Same file a second time</td><td>new version</td><td>existing deployment</td></tr>
<tr><td>Changed content</td><td>new version</td><td>new version</td></tr>
<tr><td>Back to older content</td><td>new version</td><td>new version</td></tr>
</tbody></table>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Versions growing on every restart</b></div><p>An application that deploys processes at startup without filtering ends up with hundreds of versions of the same definition after a few months. The Spring Boot starter filters duplicates by default, but custom deployment code or a CI script easily forgets it.</p></aside>
""",
# 5
f"""
<h3>Version binding: an error at start, not at deployment</h3>
<p>A parent process with a call activity deploys even when the child process does not exist. The problem appears only at run time:</p>
{code("text", CALL_OUT)}
<p>Each of these errors rolled back the start transaction, so the parent instance was never created. If an asynchronous boundary or a user task stood before the call activity, the same error would end as an incident in a running instance. Binding by <code>version</code> or <code>versionTag</code> should therefore be treated as a deployment dependency: the child process in the required version must reach the server earlier or in the same deployment.</p>

<h3>The multi-instance collection must be a Java collection</h3>
<p>A typical configuration for a review by several people, with a completion condition after two approvals:</p>
{code("xml", MI_XML)}
{code("text", MI_OUT)}
<p>A list passed through REST as a Json variable is not a collection to the engine, so the start fails with ENGINE-02024. There are two ways out: call <code>elements()</code> on it and read the elements through <code>stringValue()</code>, or pass a plain Java list (an Object variable serialized as JSON). Both gave three tasks at once and five executions: the process instance, the multi-instance body and three inner executions.</p>
<p>The variables <code>nrOfInstances</code>, <code>nrOfCompletedInstances</code> and <code>nrOfActiveInstances</code> live only on the multi-instance body execution, so reading the process instance variables does not show them. The completion condition worked as expected: after two approvals the third task was removed, and in history its reason is <code>deleted</code> rather than <code>completed</code>. Reports that count tasks from history should tell these apart.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Results from parallel instances</b></div><p>C7 has no equivalent of Camunda 8's <code>outputCollection</code>. Store each review's result in a local variable and collect it in an end listener or a separate table, because a plain write to a process variable is overwritten between instances.</p></aside>
""",
]
