import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


DESCRIPTIVE = """
<!-- four small processes; none has a single zeebe: setting -->
undef.bpmn    <bpmn:task id="x" name="Porozmawiaj z klientem"/>
manual.bpmn   <bpmn:manualTask id="x" name="Zadzwoń"/>
dataobj.bpmn  <bpmn:task id="x"> + <bpmn:dataObjectReference/> + dataOutputAssociation
xor.bpmn      <bpmn:exclusiveGateway id="x"/> with two outgoing flows, no conditions
"""

DESCRIPTIVE_RUN = """
deploy   undef OK v1   manual OK v1   dataobj OK v1   xor OK v1

start    undef    COMPLETED  s COMPLETED, x COMPLETED, e COMPLETED
start    manual   COMPLETED  s COMPLETED, x COMPLETED, e COMPLETED
start    dataobj  COMPLETED  s COMPLETED, x COMPLETED, e COMPLETED
start    xor      ACTIVE, incident on x:
         CONDITION_ERROR Expected at least one condition to evaluate to true,
         or to have a default flow
"""

UNSUPPORTED = """
complex.bpmn      - Element: x
                  - ERROR: Elements of type 'ComplexGateway' are currently not supported.
                    Please refer to the documentation for a list of supported elements:
                    https://docs.camunda.io/docs/components/modeler/bpmn/bpmn-coverage/
transaction.bpmn  - Element: x
                  - ERROR: Elements of type 'Transaction' are currently not supported. ...
cancel.bpmn       - Element: e > cancelEventDefinition
                  - ERROR: Event definition of this type is not supported
                  - Element: e
                  - ERROR: End events must be one of: none, error, message, terminate,
                    signal, escalation or compensation
multiple.bpmn     - Element: s
                  - ERROR: Start event can't have more than one type
loop.bpmn         OK v1    (task with <bpmn:standardLoopCharacteristics/>)
"""

LOOP_RUN = """
start loop  ->  COMPLETED   s COMPLETED, x COMPLETED, e COMPLETED
                (the task ran once; the loop marker was ignored)
"""

MI_XML = """
<bpmn:serviceTask id="Check" name="Sprawdź pozycję">
  <bpmn:extensionElements>
    <zeebe:taskDefinition type="check-line" />
  </bpmn:extensionElements>
  <bpmn:multiInstanceLoopCharacteristics isSequential="true">
    <bpmn:extensionElements>
      <zeebe:loopCharacteristics inputCollection="=items" inputElement="item"
                                 outputCollection="results" outputElement="=ok" />
    </bpmn:extensionElements>
  </bpmn:multiInstanceLoopCharacteristics>
</bpmn:serviceTask>
"""

MI_RUN = """
start with {"items": ["SKU-1", "SKU-2", "SKU-3"]}
activation, maxJobsToActivate 5: 1 job [{'item': 'SKU-1', 'loopCounter': 1}]  -> ok: true
activation, maxJobsToActivate 5: 1 job [{'item': 'SKU-2', 'loopCounter': 2}]  -> ok: false
activation, maxJobsToActivate 5: 1 job [{'item': 'SKU-3', 'loopCounter': 3}]  -> ok: true
activation, maxJobsToActivate 5: 0 jobs
process variables:  items ["SKU-1","SKU-2","SKU-3"]   results [true,false,true]
"""

PAY_START = """
POST /v2/process-instances
{"processDefinitionId": "pay",
 "variables": {"order": {"id": "A-7", "total": 129.9, "customer": "Ola"}, "note": "x"}}

POST /v2/jobs/activation {"type": "charge-card", ...}
{"jobKey": "2251799813686509", "retries": 5,
 "customHeaders": {"provider": "acme-pay"},
 "variables": {"note": "x", "amount": 129.9,
               "order": {"id": "A-7", "total": 129.9, "customer": "Ola"}}}
"""

PAY_FAIL = """
POST /v2/jobs/2251799813686509/failure {"retries":4,"errorMessage":"acme-pay timeout","retryBackOff":3000}
activation after 3.8 s: 2251799813686509 retries 4   {'amount': 129.9}   <- "fetchVariable":["amount"]
failure retries=3 -> 204
activation after 0.0 s: 2251799813686509 retries 3
failure retries=2 -> 204   ...   failure retries=0 -> 204

POST /v2/incidents/search
2251799813686527 JOB_NO_RETRIES acme-pay timeout job 2251799813686509 ACTIVE
"""

PAY_FIX = """
PATCH /v2/jobs/2251799813686509            {"changeset":{"retries":2}}   -> 204
POST  /v2/incidents/2251799813686527/resolution                          -> 204
activation: 2251799813686509 retries 2
POST  /v2/jobs/2251799813686509/completion {"variables":{"paymentId":"PAY-881","fee":1.2}}

POST /v2/variables/search             name       value                                       process scope?
                                      note       "x"                                          yes
                                      order      {"id":"A-7","total":129.9,"customer":"Ola",
                                                  "paymentId":"PAY-881"}                      yes
                                      amount     129.9                                        no (task)
                                      fee        1.2                                          no (task)
                                      paymentId  "PAY-881"                                    no (task)
"""

VER_FILES = """
child-v1.bpmn   <zeebe:versionTag value="v1" />   task "Stara wersja"
child-v2.bpmn   <zeebe:versionTag value="v2" />   task "Nowa wersja"
child-v3.bpmn   no version tag                    task "Eksperyment"

parentLatest    <zeebe:calledElement processId="child" bindingType="latest" />
parentTag       <zeebe:calledElement processId="child" bindingType="versionTag" versionTag="v1" />
parentDep       <zeebe:calledElement processId="child" bindingType="deployment" />
"""

VER_RUN = """
deployment 1: child v1, parentLatest v1, parentTag v1
deployment 2: child v2, parentDep v1
deployment 3: child v3

start parentLatest, parentTag, parentDep
child instance v3 tag=None  parent=parentLatest
child instance v1 tag=v1    parent=parentTag
child instance v2 tag=v2    parent=parentDep
"""

PL = [
# 1 ─ Model wykonywalny a model opisowy
r"""
<h3>Co silnik zrobi z modelem opisowym</h3>
<p>Granicę między modelem opisowym a wykonywalnym najlepiej zobaczyć, wdrażając modele, które nie mają żadnej konfiguracji <code>zeebe:</code>. Przygotowaliśmy cztery małe procesy z elementami typowymi dla diagramów rysowanych do rozmowy z biznesem:</p>
""" + code('text', DESCRIPTIVE) + code('text', DESCRIPTIVE_RUN) + r"""
<ol>
<li><strong>Zadanie bez typu i zadanie ręczne przechodzą natychmiast.</strong> Silnik traktuje je jak punkty na drodze tokenu: wchodzi i od razu wychodzi. Nikt nie dzwoni do klienta i nikt nie czeka na rozmowę.</li>
<li><strong>Obiekt danych nic nie robi.</strong> Wdrożenie przechodzi, instancja kończy się, a obiekt danych i jego powiązanie są dla silnika tylko rysunkiem.</li>
<li><strong>Bramka bez warunków wdraża się, ale zatrzymuje instancję.</strong> Silnik nie wymaga warunków przy wdrożeniu. Gdy token dociera do bramki, żaden przepływ nie pasuje i powstaje incydent <code>CONDITION_ERROR</code>.</li>
</ol>
<p>To ważna obserwacja przy „utwardzaniu” modelu. Udane wdrożenie nie znaczy, że model jest gotowy do pracy. Diagram opisowy wdrożony bez zmian zachowa się tak, jakby połowa pracy została wykonana, bo zadania bez typu kończą się same.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Zadanie bez typu nie czeka na człowieka</b></div><p>Zadanie ręczne albo zwykłe zadanie w modelu wykonywalnym oznacza „nic nie rób”. Jeśli krok ma czekać na człowieka, musi być zadaniem użytkownika, a jeśli na system, zadaniem serwisowym z typem joba. Przy przeglądzie modelu przed wdrożeniem sprawdź każde zadanie bez typu i zdecyduj, czy ma zostać jako notatka na diagramie.</p></aside>
""",
# 2 ─ Co Zeebe wykonuje
r"""
<h3>Komunikaty dla nieobsługiwanych elementów</h3>
<p>Tabelę z tej lekcji sprawdziliśmy na klastrze 8.10, wdrażając po jednym małym procesie z każdym brakującym elementem. Tak odpowiedział silnik:</p>
""" + code('text', UNSUPPORTED) + r"""
<p>Bramka złożona i podproces transakcyjny dają czytelny komunikat z linkiem do listy obsługiwanych elementów. Zdarzenie anulowania i zdarzenie wielokrotne są odrzucane przez ogólniejsze reguły walidacji, ale też ze wskazaniem elementu. Jeden przypadek jest jednak inny niż reszta.</p>
""" + code('text', LOOP_RUN) + r"""
<p>Zadanie ze znacznikiem standardowej pętli wdrożyło się bez ostrzeżenia, a w czasie wykonania znacznik został pominięty: zadanie wykonało się raz i proces poszedł dalej. Na diagramie w Operate pętla nadal jest widoczna, więc czytelnik modelu spodziewa się powtórzeń, których nie ma.</p>
<table>
<thead><tr><th>Element</th><th>Przy wdrożeniu</th><th>W czasie wykonania</th></tr></thead>
<tbody>
<tr><td>bramka złożona</td><td>odrzucony z linkiem do listy</td><td>—</td></tr>
<tr><td>podproces transakcyjny</td><td>odrzucony z linkiem do listy</td><td>—</td></tr>
<tr><td>zdarzenie anulowania</td><td>odrzucony, „not supported”</td><td>—</td></tr>
<tr><td>zdarzenie wielokrotne</td><td>odrzucony, „more than one type”</td><td>—</td></tr>
<tr><td>standardowa pętla</td><td>przyjęty bez ostrzeżenia</td><td>znacznik pominięty, jedno wykonanie</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Pętla, która przestała się kręcić</b></div><p>Modele przenoszone z innych narzędzi czasem używają znacznika pętli. W C8 nie dostaniesz o tym błędu przy wdrożeniu, więc przy migracji przejrzyj modele pod kątem <code>standardLoopCharacteristics</code> i zamień je na multi-instance albo jawną pętlę z bramką, jak w następnej lekcji.</p></aside>
""",
# 3 ─ Zamienniki dla brakujących elementów
r"""
<h3>Pętla po liście jako sekwencyjne multi-instance</h3>
<p>Najczęstszy zamiennik standardowej pętli to sekwencyjne multi-instance. Kolekcja wejściowa mówi, po czym iterować, element wejściowy nadaje nazwę bieżącej pozycji, a kolekcja wyjściowa zbiera wyniki poszczególnych przebiegów:</p>
""" + code('xml', MI_XML) + r"""
<p>Uruchomiliśmy proces z trzema pozycjami i obsłużyliśmy joby ręcznie przez REST, prosząc za każdym razem o pięć jobów naraz:</p>
""" + code('text', MI_RUN) + r"""
<ol>
<li><strong>Przebiegi idą po kolei.</strong> Choć worker prosił o pięć jobów, dostawał zawsze jeden. Następny job powstaje dopiero po zakończeniu poprzedniego, bo tak działa tryb sekwencyjny.</li>
<li><strong>Każdy przebieg zna swoją pozycję.</strong> Zmienna <code>item</code> zawiera bieżący element listy, a <code>loopCounter</code> numer przebiegu liczony od 1.</li>
<li><strong>Wyniki trafiają do listy w kolejności pozycji.</strong> Zmienna <code>results</code> to <code>[true,false,true]</code>, czyli wynik dla SKU-2 jest na drugim miejscu, a lista jest dostępna w procesie po zakończeniu zadania.</li>
</ol>
<p>Wystarczy zmienić <code>isSequential</code> na <code>false</code>, a wszystkie trzy joby powstaną naraz i będą mogły być obsługiwane równolegle. Kolejność w <code>results</code> nadal odpowiada kolejności pozycji, a nie kolejności zakończenia.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Pętla z bramką, gdy nie znasz liczby powtórzeń</b></div><p>Multi-instance wymaga listy znanej na początku. Gdy liczba powtórzeń zależy od wyniku, na przykład „ponawiaj kontakt, aż klient odpowie”, narysuj jawną pętlę: zadanie, bramkę z warunkiem i przepływ z powrotem. Taka pętla jest widoczna w Operate jako kolejne przejścia przez te same elementy.</p></aside>
""",
# 4 ─ Zadanie serwisowe od środka
r"""
<h3>Zadanie serwisowe na działającym klastrze</h3>
<p>Proces <code>pay</code> zawiera dokładnie zadanie z listingu powyżej, a po nim drugie zadanie, które czeka, żeby instancja nie skończyła się od razu. Startujemy go z zamówieniem i jedną zmienną pomocniczą, a potem aktywujemy joba:</p>
""" + code('text', PAY_START) + r"""
<p>Nagłówek <code>provider</code> dociera do workera w <code>customHeaders</code>. Mapowanie wejścia dodało zmienną <code>amount</code>, ale bez ograniczenia worker widzi też wszystkie pozostałe zmienne procesu, w tym <code>note</code>. Teraz worker trzy razy zgłasza błąd bramki płatniczej, za pierwszym razem z odstępem trzech sekund:</p>
""" + code('text', PAY_FAIL) + r"""
<ol>
<li><strong>Liczbę prób ustala worker.</strong> Silnik nie odejmuje sam jednej próby; worker przy zgłoszeniu błędu podaje, ile prób zostaje. Biblioteki klienckie zwykle podają liczbę o jeden mniejszą.</li>
<li><strong>Odstęp opóźnia kolejną aktywację.</strong> Przy <code>retryBackOff</code> 3000 ms job był niewidoczny dla workerów przez trzy sekundy, a bez odstępu wrócił od razu.</li>
<li><strong>Job ma ten sam klucz przez wszystkie próby.</strong> To ułatwia śledzenie w logach i pozwala workerowi rozpoznać, że obsługuje powtórkę.</li>
<li><strong>Przy zerze powstaje incydent.</strong> Typ <code>JOB_NO_RETRIES</code>, a komunikat to tekst podany przez workera, więc warto, żeby był konkretny.</li>
</ol>
""" + code('text', PAY_FIX) + r"""
<p>Po naprawie przyczyny operator dodaje próby i rozwiązuje incydent; job wraca do puli i tym razem się udaje. Wynik pokazuje, jak działają mapowania. Mapowanie wyjścia wpisało <code>paymentId</code> do istniejącego obiektu <code>order</code>, nie gubiąc pozostałych pól. Zmienne zwrócone przez workera, <code>paymentId</code> i <code>fee</code>, oraz zmienna wejściowa <code>amount</code> zostały w zakresie zadania i nie są zmiennymi procesu.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Mapowanie wyjścia jako filtr</b></div><p>Gdy zadanie ma choć jedno mapowanie wyjścia, do procesu trafia tylko to, co ono wskazuje. Worker może zwracać pola pomocnicze, jak opłata czy surowa odpowiedź bramki, a proces dostaje tylko to, czego potrzebuje dalej. Bez mapowań wyjścia wszystkie zmienne z zakończenia joba trafiłyby do procesu.</p></aside>
""",
# 5 ─ Wersje procesów
r"""
<h3>Trzy sposoby wyboru wersji w call activity</h3>
<p>Wiązanie wersji najlepiej sprawdzić na procesie potomnym, który ma kilka wersji. Wdrożyliśmy trzy wersje procesu <code>child</code>, z czego dwie mają tag, oraz trzy procesy nadrzędne różniące się tylko sposobem wiązania:</p>
""" + code('text', VER_FILES) + r"""
<p>Kolejność wdrożeń ma znaczenie dla wiązania <code>deployment</code>, więc rozłożyliśmy pliki na trzy wdrożenia. Potem uruchomiliśmy po jednej instancji każdego procesu nadrzędnego:</p>
""" + code('text', VER_RUN) + r"""
<table>
<thead><tr><th>Wiązanie</th><th>Którą wersję wybrało</th><th>Kiedy go używać</th></tr></thead>
<tbody>
<tr><td><code>latest</code></td><td>v3, ostatnio wdrożony eksperyment</td><td>gdy proces potomny jest wspólną usługą i każda poprawka ma od razu działać wszędzie</td></tr>
<tr><td><code>versionTag</code></td><td>v1, ta z tagiem <code>v1</code>, choć są nowsze</td><td>gdy zespoły wydają procesy niezależnie i umawiają się na konkretne wydanie</td></tr>
<tr><td><code>deployment</code></td><td>v2, wdrożona razem z procesem nadrzędnym</td><td>gdy rodzic i dziecko są wydawane razem jako jedna paczka</td></tr>
</tbody>
</table>
<p>Wiązanie <code>latest</code> powtarza pułapkę z modułu 3: wersja 3 była eksperymentem, a mimo to od razu przejęła wszystkie nowe wywołania. Wiązania <code>versionTag</code> i <code>deployment</code> chronią proces nadrzędny przed cudzymi wdrożeniami, za cenę jawnego podnoszenia wersji, gdy chcemy nową.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Tag musi istnieć w chwili wywołania</b></div><p>Silnik szuka wersji z tagiem dopiero wtedy, gdy token dociera do call activity. Jeśli w klastrze nie ma wersji z takim tagiem, na przykład bo ktoś wdrożył rodzica przed dzieckiem albo pomylił tag, instancja dostanie w tym miejscu incydent <code>CALLED_ELEMENT_ERROR</code> z komunikatem „Expected to call process with BPMN process id 'child' and version tag 'v9', but no such process found”. Sprawdziliśmy to, wdrażając rodzica z tagiem <code>v9</code>. Wdrażaj proces potomny pierwszy albo w tym samym wdrożeniu.</p></aside>
""",
]

EN = [
# 1
r"""
<h3>What the engine does with a descriptive model</h3>
<p>The boundary between a descriptive and an executable model is easiest to see by deploying models with no <code>zeebe:</code> configuration at all. We prepared four small processes with elements typical of diagrams drawn for business conversations:</p>
""" + code('text', DESCRIPTIVE) + code('text', DESCRIPTIVE_RUN) + r"""
<ol>
<li><strong>A task without a type and a manual task pass instantly.</strong> The engine treats them as points on the token's path: it enters and leaves at once. Nobody calls the customer and nothing waits for the conversation.</li>
<li><strong>A data object does nothing.</strong> The deployment succeeds, the instance completes, and the data object with its association is just a drawing to the engine.</li>
<li><strong>A gateway without conditions deploys but stops the instance.</strong> The engine does not require conditions at deployment. When the token reaches the gateway, no flow matches and a <code>CONDITION_ERROR</code> incident is raised.</li>
</ol>
<p>This matters when you “harden” a model. A successful deployment does not mean the model is ready for work. A descriptive diagram deployed unchanged behaves as if half the work were done, because tasks without a type complete by themselves.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A task without a type does not wait for a person</b></div><p>A manual task or a plain task in an executable model means “do nothing”. If a step should wait for a person, it must be a user task; if it should wait for a system, a service task with a job type. When reviewing a model before deployment, check every task without a type and decide whether it should stay as a note on the diagram.</p></aside>
""",
# 2
r"""
<h3>Messages for unsupported elements</h3>
<p>We checked this lesson's table on an 8.10 cluster by deploying one small process for each missing element. This is how the engine answered:</p>
""" + code('text', UNSUPPORTED) + r"""
<p>The complex gateway and the transaction sub-process give a clear message with a link to the list of supported elements. The cancel event and the multiple event are rejected by more general validation rules, but still with the element named. One case, though, is unlike the rest.</p>
""" + code('text', LOOP_RUN) + r"""
<p>The task with a standard loop marker deployed without a warning, and at runtime the marker was skipped: the task ran once and the process moved on. In Operate's diagram the loop is still visible, so a reader of the model expects repetitions that never happen.</p>
<table>
<thead><tr><th>Element</th><th>At deployment</th><th>At runtime</th></tr></thead>
<tbody>
<tr><td>complex gateway</td><td>rejected with a link to the list</td><td>—</td></tr>
<tr><td>transaction sub-process</td><td>rejected with a link to the list</td><td>—</td></tr>
<tr><td>cancel event</td><td>rejected, “not supported”</td><td>—</td></tr>
<tr><td>multiple event</td><td>rejected, “more than one type”</td><td>—</td></tr>
<tr><td>standard loop</td><td>accepted without a warning</td><td>marker skipped, one execution</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>A loop that stopped looping</b></div><p>Models brought over from other tools sometimes use the loop marker. In C8 you get no deployment error for it, so during migration review models for <code>standardLoopCharacteristics</code> and replace them with multi-instance or an explicit loop with a gateway, as in the next lesson.</p></aside>
""",
# 3
r"""
<h3>A loop over a list as sequential multi-instance</h3>
<p>The most common replacement for the standard loop is sequential multi-instance. The input collection says what to iterate over, the input element names the current item, and the output collection gathers the results of each pass:</p>
""" + code('xml', MI_XML) + r"""
<p>We started the process with three items and handled the jobs by hand over REST, asking for five jobs at a time:</p>
""" + code('text', MI_RUN) + r"""
<ol>
<li><strong>Passes run one after another.</strong> Although the worker asked for five jobs, it always got one. The next job is created only when the previous one completes, because that is what sequential mode means.</li>
<li><strong>Each pass knows its item.</strong> The variable <code>item</code> holds the current list element and <code>loopCounter</code> the pass number counted from 1.</li>
<li><strong>Results go into the list in item order.</strong> The variable <code>results</code> is <code>[true,false,true]</code>, so the result for SKU-2 is in second place, and the list is available in the process once the task completes.</li>
</ol>
<p>Change <code>isSequential</code> to <code>false</code> and all three jobs are created at once and can be handled in parallel. The order in <code>results</code> still follows the item order, not the completion order.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A loop with a gateway when you do not know the count</b></div><p>Multi-instance needs a list known at the start. When the number of repetitions depends on a result, for example “keep contacting until the customer replies”, draw an explicit loop: a task, a gateway with a condition and a flow back. Operate shows such a loop as repeated passes through the same elements.</p></aside>
""",
# 4
r"""
<h3>A service task on a running cluster</h3>
<p>The <code>pay</code> process contains exactly the task from the listing above, followed by a second task that waits so the instance does not end at once. We start it with an order and one helper variable, then activate the job:</p>
""" + code('text', PAY_START) + r"""
<p>The <code>provider</code> header reaches the worker in <code>customHeaders</code>. The input mapping added the variable <code>amount</code>, but without a restriction the worker also sees every other process variable, including <code>note</code>. Now the worker reports a payment gateway failure three times, the first time with a three-second back-off:</p>
""" + code('text', PAY_FAIL) + r"""
<ol>
<li><strong>The worker decides the retry count.</strong> The engine does not subtract a retry by itself; when reporting a failure the worker says how many retries remain. Client libraries usually pass one less.</li>
<li><strong>The back-off delays the next activation.</strong> With <code>retryBackOff</code> 3000 ms the job was invisible to workers for three seconds; without a back-off it came back immediately.</li>
<li><strong>The job keeps the same key across all attempts.</strong> That makes tracing in logs easier and lets the worker recognise it is handling a repeat.</li>
<li><strong>At zero an incident is raised.</strong> Its type is <code>JOB_NO_RETRIES</code>, and the message is the text the worker sent, so make it specific.</li>
</ol>
""" + code('text', PAY_FIX) + r"""
<p>After fixing the cause, the operator adds retries and resolves the incident; the job returns to the pool and succeeds this time. The result shows how mappings work. The output mapping wrote <code>paymentId</code> into the existing <code>order</code> object without losing its other fields. The variables returned by the worker, <code>paymentId</code> and <code>fee</code>, and the input variable <code>amount</code> stayed in the task scope and are not process variables.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>An output mapping as a filter</b></div><p>Once a task has at least one output mapping, only what it names reaches the process. The worker can return helper fields such as a fee or the raw gateway response, and the process gets only what it needs next. Without output mappings, every variable from the job completion would land in the process.</p></aside>
""",
# 5
r"""
<h3>Three ways to choose a version in a call activity</h3>
<p>Version binding is best tested on a child process with several versions. We deployed three versions of the <code>child</code> process, two of them tagged, and three parent processes that differ only in their binding:</p>
""" + code('text', VER_FILES) + r"""
<p>The deployment order matters for the <code>deployment</code> binding, so the files went into three deployments. Then we started one instance of each parent:</p>
""" + code('text', VER_RUN) + r"""
<table>
<thead><tr><th>Binding</th><th>Which version it chose</th><th>When to use it</th></tr></thead>
<tbody>
<tr><td><code>latest</code></td><td>v3, the experiment deployed last</td><td>when the child is a shared service and every fix should apply everywhere at once</td></tr>
<tr><td><code>versionTag</code></td><td>v1, the one tagged <code>v1</code>, although newer ones exist</td><td>when teams release processes independently and agree on a specific release</td></tr>
<tr><td><code>deployment</code></td><td>v2, deployed together with the parent</td><td>when parent and child ship together as one package</td></tr>
</tbody>
</table>
<p>The <code>latest</code> binding repeats the trap from module 3: version 3 was an experiment, yet it immediately took over every new call. The <code>versionTag</code> and <code>deployment</code> bindings protect the parent from other people's deployments, at the price of bumping the version explicitly when you want a new one.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The tag must exist when the call happens</b></div><p>The engine looks for the tagged version only when the token reaches the call activity. If the cluster has no version with that tag, for example because the parent was deployed before the child or the tag was mistyped, the instance gets a <code>CALLED_ELEMENT_ERROR</code> incident at that point, with the message “Expected to call process with BPMN process id 'child' and version tag 'v9', but no such process found”; we checked by deploying a parent with tag <code>v9</code>. Deploy the child first or in the same deployment.</p></aside>
""",
]
