import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm05_code.py'))
code = C['code']

M = dict(
n=5, t="Determinizm i odtwarzanie", short="Determinizm", track="Model programowania",
intro="Najważniejsza zasada Temporala od środka: worker odtwarza kod workflow z historii, więc ten kod musi za każdym razem podejmować te same decyzje. Na żywym serwerze zabijamy workera w połowie wykonania, oglądamy odtwarzanie, cichy błąd z losowym UUID, NonDeterministicException po zmianie kodu i detektor zakleszczeń.",
lessons=[
("Polecenia i zdarzenia", r"""
<p>W module 4 widzieliśmy, że kod workflow nie wykonuje aktywności sam, tylko odsyła serwerowi polecenia, a serwer zapisuje ich skutki jako zdarzenia w historii. Ta para, polecenia wysyłane przez kod i zdarzenia zapisywane przez serwer, jest kluczem do zrozumienia całego modelu programowania.</p>
<table>
<thead><tr><th>Kod workflow wywołuje</th><th>Worker wysyła polecenie</th><th>W historii pojawia się</th></tr></thead>
<tbody>
<tr><td><code>activities.fetch(...)</code></td><td><code>ScheduleActivityTask</code></td><td><code>ActivityTaskScheduled</code>, potem <code>ActivityTaskCompleted</code> z wynikiem</td></tr>
<tr><td><code>Workflow.sleep(...)</code></td><td><code>StartTimer</code></td><td><code>TimerStarted</code>, potem <code>TimerFired</code></td></tr>
<tr><td>Uruchomienie workflow podrzędnego</td><td><code>StartChildWorkflowExecution</code></td><td><code>StartChildWorkflowExecutionInitiated</code> i kolejne</td></tr>
<tr><td><code>Workflow.sideEffect(...)</code></td><td><code>RecordMarker</code></td><td><code>MarkerRecorded</code> z wartością</td></tr>
<tr><td><code>return</code> z metody workflow</td><td><code>CompleteWorkflowExecution</code></td><td><code>WorkflowExecutionCompleted</code></td></tr>
</tbody>
</table>
<p>Gdy worker ma wykonanie w pamięci podręcznej, po prostu kontynuuje kod od miejsca, w którym ten czekał. Gdy go nie ma, bo worker wystartował od nowa, wykonanie wypadło z pamięci albo trafiło do innej maszyny, worker uruchamia metodę workflow od początku i przechodzi przez historię. Każde polecenie, które kod wygeneruje, porównuje z kolejnym zdarzeniem. Jeśli się zgadzają, nie wysyła polecenia ponownie, tylko oddaje kodowi wynik zapisany w historii. Dopiero gdy historia się kończy, kod zaczyna naprawdę wysyłać nowe polecenia.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Ten sam kod z tą samą historią musi wygenerować te same polecenia w tej samej kolejności</b></div><p>To jest cała definicja determinizmu w Temporalu. Kod może liczyć, co chce, i trzymać dowolne zmienne, ale każda decyzja, która wpływa na polecenia, musi zależeć wyłącznie od danych wejściowych i od wyników zapisanych w historii.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Silnik BPMN zapisuje pozycję tokenu, Temporal zapisuje historię</b></div><p>Camunda czy Flowable po restarcie czytają z bazy, na którym elemencie stoi token i jakie są zmienne, i nie uruchamiają ponownie niczego, co już było. Temporal nie przechowuje pozycji w kodzie, bo kod Javy nie ma czegoś takiego jak identyfikator elementu. Zamiast tego odtwarza drogę do tego miejsca. Koszt tej różnicy to wymóg determinizmu, którego w BPMN nie ma.</p></aside>
"""),
("Odtwarzanie na żywo", r"""
<p>Żeby zobaczyć odtwarzanie, potrzebny jest workflow, który zaczyna pracę na jednym workerze, a kończy na innym. Poniższy workflow wywołuje aktywność <code>fetch</code>, śpi 8 sekund i wywołuje <code>render</code>. Wypisuje przy tym, czy jest w trakcie odtwarzania, oraz dwa losowe identyfikatory, do których wrócimy w następnej lekcji.</p>
""" + code('java', C['V1']) + r"""
<p>Eksperyment składa się z trzech kroków.</p>
<ol>
<li>Uruchamiamy workflow i pierwszego workera. Worker wykonuje <code>fetch</code>, dochodzi do <code>Workflow.sleep</code> i wysyła polecenie timera.</li>
<li>Zanim timer się skończy, zabijamy proces workera. Na serwerze workflow czeka na timer i nic nie wie o tym, że worker zniknął.</li>
<li>Uruchamiamy drugiego workera, czyli nowy proces z pustą pamięcią podręczną. Gdy timer się kończy, serwer daje mu zadanie workflow razem z całą historią.</li>
</ol>
""" + code('text', C['RUN1']) + code('text', C['RUN2']) + r"""
<p>Drugi worker wykonał metodę <code>build</code> od pierwszej linii, co widać po komunikacie <code>WF start</code> z <code>replaying=true</code>. Nie wykonał jednak ponownie aktywności <code>fetch</code>: w jego logu nie ma linii <code>ACT fetch</code>, bo polecenie zgodziło się ze zdarzeniem w historii i wynik przyszedł z niej. Po dojściu do końca historii kod przestał odtwarzać (<code>replaying=false</code>) i dopiero wtedy naprawdę zaplanował <code>render</code>.</p>
<p>W historii widać jeszcze jeden szczegół. Pierwszy worker zarejestrował dla tego wykonania własną kolejkę „lepką” (<em>sticky</em>), żeby kolejne zadania trafiały do niego, skoro ma wykonanie w pamięci. Serwer wysłał więc zadanie po timerze właśnie tam:</p>
""" + code('text', C['STICKY']) + r"""
<p>Nikt nie odebrał zadania z kolejki martwego workera, więc po 5 sekundach serwer zapisał <code>WorkflowTaskTimedOut</code> typu <code>SCHEDULE_TO_START</code> i przeniósł zadanie na zwykłą kolejkę <code>reports</code>, gdzie czekał drugi worker. To normalny mechanizm i nie wymaga żadnej reakcji, ale tłumaczy, skąd po restartach workerów biorą się w historii takie zdarzenia i kilkusekundowe opóźnienia.</p>
"""),
("Cichy błąd: losowość i czas", r"""
<p>Wróćmy do dwóch identyfikatorów z poprzedniej lekcji. <code>token</code> powstał przez <code>UUID.randomUUID()</code>, a <code>safe</code> przez <code>Workflow.randomUUID()</code>. Porównajmy ich wartości w obu procesach:</p>
<table>
<thead><tr><th></th><th>Worker 1</th><th>Worker 2 (odtwarzanie)</th></tr></thead>
<tbody>
<tr><td><code>token</code> z <code>UUID.randomUUID()</code></td><td><code>4f2b3eca</code></td><td><code>f905e93a</code></td></tr>
<tr><td><code>safe</code> z <code>Workflow.randomUUID()</code></td><td><code>43631bec</code></td><td><code>43631bec</code></td></tr>
</tbody>
</table>
<p>Zwykły <code>UUID.randomUUID()</code> dał przy odtwarzaniu inną wartość, a aktywność <code>render</code> dostała token, którego nie było przy pierwszym wykonaniu. Nie pojawił się żaden błąd, bo argumenty aktywności nie są sprawdzane podczas odtwarzania; wykonanie po prostu zakończyło się sukcesem z innymi danymi, niż zakładał autor. Wersja z <code>Workflow.randomUUID()</code> jest deterministyczna: generator jest zasiewany tak, że przy każdym odtworzeniu daje te same wartości.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Niedeterminizm nie zawsze kończy się wyjątkiem</b></div><p>SDK wykrywa tylko rozbieżności w poleceniach: inny typ aktywności, inna kolejność, timer zamiast aktywności. Gdy zmieniają się tylko wartości, kod idzie dalej z błędnymi danymi. Takie błędy pojawiają się rzadko, bo wymagają odtworzenia, i są bardzo trudne do znalezienia później.</p></aside>
<p>Dlatego w kodzie workflow zamiast zwykłych narzędzi Javy używa się ich odpowiedników z klasy <code>Workflow</code>:</p>
<table>
<thead><tr><th>Nie używaj w workflow</th><th>Zamiast tego</th><th>Dlaczego</th></tr></thead>
<tbody>
<tr><td><code>System.currentTimeMillis()</code>, <code>Instant.now()</code></td><td><code>Workflow.currentTimeMillis()</code></td><td>Zwraca czas zadania workflow zapisany w historii, taki sam przy odtwarzaniu</td></tr>
<tr><td><code>UUID.randomUUID()</code>, <code>new Random()</code></td><td><code>Workflow.randomUUID()</code>, <code>Workflow.newRandom()</code></td><td>Deterministycznie zasiane generatory</td></tr>
<tr><td><code>Thread.sleep()</code></td><td><code>Workflow.sleep()</code></td><td>Trwały timer na serwerze zamiast blokowania wątku</td></tr>
<tr><td><code>new Thread()</code>, <code>ExecutorService</code>, <code>CompletableFuture</code></td><td><code>Async.function()</code>, <code>Promise</code></td><td>Wątki workflow są przełączane przez SDK w ustalonej kolejności</td></tr>
<tr><td>HTTP, baza danych, pliki, zmienne środowiskowe</td><td>Aktywność albo <code>Workflow.sideEffect()</code></td><td>Wynik trafia do historii i przy odtwarzaniu jest z niej czytany</td></tr>
<tr><td>Modyfikowalne pola statyczne, singletony z konfiguracją</td><td>Dane wejściowe workflow albo aktywność</td><td>Mogą mieć inną wartość w innym procesie albo po wdrożeniu</td></tr>
</tbody>
</table>
"""),
("Zmiana kodu: NonDeterministicException", r"""
<p>Druga, częstsza przyczyna niedeterminizmu to zmiana kodu, gdy w toku są wykonania zaczęte starą wersją. Załóżmy, że ktoś dodał na początku workflow aktywność audytu i wdrożył nową wersję, gdy nasz workflow spał na timerze:</p>
""" + code('java', C['V2']) + code('text', C['NDE']) + r"""
<p>Nowy kod przy pierwszym poleceniu chce zaplanować aktywność <code>Audit</code>, a w historii na pozycji 5 stoi zaplanowana aktywność <code>Fetch</code>. SDK nie może pogodzić tych dwóch rzeczywistości: nie wie, czy audyt powinien się teraz wykonać, ani co zrobić z wynikiem <code>Fetch</code>. Zgłasza więc <code>NonDeterministicException</code>, a serwer zapisuje <code>WorkflowTaskFailed</code>.</p>
""" + code('text', C['NDE_HIST']) + r"""
<p>Podobnie jak przy brakującym limicie czasu z modułu 4, workflow nie kończy się błędem, tylko zostaje w stanie <em>Running</em>, a worker ponawia zadanie. Wystarczy przywrócić starą wersję kodu, żeby wykonanie poszło dalej. To jest celowe: błędne wdrożenie nie niszczy trwających procesów.</p>
<table>
<thead><tr><th>Zmiana w kodzie workflow</th><th>Bezpieczna dla trwających wykonań?</th></tr></thead>
<tbody>
<tr><td>Dodanie, usunięcie lub przestawienie aktywności, timera albo workflow podrzędnego przed miejscem, w którym wykonanie stoi</td><td>Nie, daje <code>NonDeterministicException</code></td></tr>
<tr><td>Zmiana typu aktywności (na przykład zmiana nazwy metody bez <code>@ActivityMethod</code>)</td><td>Nie</td></tr>
<tr><td>Zmiana argumentów aktywności lub jej opcji</td><td>Nie wywoła wyjątku, ale stare wykonania przy odtwarzaniu policzą coś innego niż przy pierwszym przebiegu</td></tr>
<tr><td>Zmiana implementacji aktywności</td><td>Tak, aktywności nie są odtwarzane</td></tr>
<tr><td>Zmiana logiki za miejscem, w którym stoją wszystkie trwające wykonania</td><td>Tak, ale trudno to zagwarantować</td></tr>
</tbody>
</table>
<p>Prawidłowe sposoby wprowadzania takich zmian, czyli <code>Workflow.getVersion</code> i Worker Versioning, są tematem modułu 11, a automatyczne wykrywanie problemu przez odtworzenie zapisanych historii w teście to część modułu 12.</p>
"""),
("Wątki workflow i detektor zakleszczeń", r"""
<p>Kod workflow wykonuje się w specjalnych wątkach zarządzanych przez SDK. W danym wykonaniu w danej chwili działa zawsze tylko jeden z nich, a przełączenie następuje wyłącznie wtedy, gdy kod oddaje sterowanie, czyli czeka na wynik aktywności, timer, <code>Promise</code> albo <code>Workflow.await</code>. Dzięki temu nawet kod z kilkoma równoległymi gałęziami wykonuje się przy każdym odtworzeniu w tej samej kolejności.</p>
<p>Konsekwencją jest zakaz blokowania wątku workflow. SDK pilnuje tego detektorem zakleszczeń: jeśli wątek workflow nie odda sterowania przez ponad sekundę, zadanie workflow kończy się błędem.</p>
""" + code('java', C['BLOCK']) + code('text', C['BLOCK_LOG']) + r"""
<p>Ten sam efekt dają długie obliczenia, synchroniczne wywołania HTTP albo czekanie na blokadę z <code>java.util.concurrent</code>. Podczas pracy lokalnej często wywołuje go też debuger: zatrzymanie na breakpoincie w kodzie workflow na dłużej niż sekundę daje ten sam błąd. Dlatego przy debugowaniu ustawia się zmienną środowiskową <code>TEMPORAL_DEBUG=true</code>, która wyłącza detektor, a limit można też zmienić opcją workera <code>setDefaultDeadlockDetectionTimeout</code>.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Kod workflow tylko decyduje, aktywności pracują</b></div><p>Wszystko, co trwa, blokuje albo dotyka świata zewnętrznego, przenieś do aktywności. Kod workflow powinien w każdym zadaniu wykonać się w milisekundach: przeczytać wyniki, podjąć decyzję i oddać polecenia.</p></aside>
"""),
("Logi i efekty uboczne", r"""
<p>Odtwarzanie oznacza, że każda linia kodu workflow może się wykonać wiele razy. Dla <code>System.out.println</code> widzieliśmy to w lekcji 2: drugi worker ponownie wypisał komunikat <code>WF start</code>. W prawdziwej aplikacji prowadzi to do zdublowanych wpisów w logach przy każdym restarcie albo wypadnięciu wykonania z pamięci.</p>
<p>Logger z <code>Workflow.getLogger</code> jest świadomy odtwarzania. W naszym eksperymencie pierwszy worker zapisał linię <code>WF logger: start q4</code>, a drugi, który przechodził przez ten sam kod w trybie odtwarzania, nie zapisał jej wcale. Do logowania w kodzie workflow zawsze używa się więc tego loggera.</p>
<p>Gdy kod workflow potrzebuje pojedynczej wartości spoza historii, a pisanie dla niej osobnej aktywności byłoby przesadą, służą do tego dwie metody:</p>
""" + code('java', C['SIDE']) + r"""
<table>
<thead><tr><th>Metoda</th><th>Jak działa</th><th>Kiedy</th></tr></thead>
<tbody>
<tr><td><code>Workflow.sideEffect</code></td><td>Przy pierwszym wykonaniu oblicza wartość i zapisuje ją w zdarzeniu <code>MarkerRecorded</code>; przy odtwarzaniu tylko czyta ją z historii</td><td>Krótka, lokalna operacja, która nie może się nie udać, na przykład odczyt zmiennej środowiskowej</td></tr>
<tr><td><code>Workflow.mutableSideEffect</code></td><td>Oblicza wartość przy każdym przejściu, ale zapisuje znacznik tylko wtedy, gdy wartość się zmieniła</td><td>Wartość, która może się zmieniać w czasie życia workflow, na przykład limit z konfiguracji</td></tr>
<tr><td>Aktywność</td><td>Pełne ponowienia, limity czasu, osobny worker</td><td>Wszystko, co może się nie udać albo trwa dłużej</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b><code>sideEffect</code> nie jest tańszą aktywnością</b></div><p>Funkcja w <code>sideEffect</code> wykonuje się w wątku workflow, więc podlega detektorowi zakleszczeń i nie ma ponowień. Wyjątek w niej kończy zadanie workflow błędem. Do wywołań sieciowych zawsze używaj aktywności.</p></aside>
"""),
],
quiz=[
("Co worker robi z wykonaniem, którego nie ma w pamięci podręcznej?", ["Zaczyna workflow od nowa z nową historią", "Uruchamia metodę workflow od początku i odtwarza ją na podstawie historii", "Pobiera z serwera zapisany stan zmiennych", "Zgłasza błąd"], 1, "Wyniki aktywności przychodzą wtedy z historii."),
("Dlaczego drugi worker nie wykonał ponownie aktywności fetch?", ["Bo aktywność była w pamięci podręcznej", "Bo polecenie zgodziło się ze zdarzeniem w historii i wynik został z niej odczytany", "Bo fetch nie ma limitu czasu", "Bo serwer zablokował powtórzenie"], 1, "Nowe polecenia wysyłane są dopiero po końcu historii."),
("Skąd w historii zdarzenie WorkflowTaskTimedOut typu SCHEDULE_TO_START po restarcie workera?", ["Z błędu w kodzie", "Zadanie trafiło na lepką kolejkę martwego workera i po kilku sekundach serwer przeniósł je na zwykłą kolejkę", "Z braku limitu czasu aktywności", "Z awarii serwera"], 1, "To normalny mechanizm, bez potrzeby interwencji."),
("Co się stało z wartością UUID.randomUUID() przy odtwarzaniu?", ["Została taka sama", "Zmieniła się, a wykonanie zakończyło się bez błędu z innymi danymi", "Pojawił się NonDeterministicException", "Worker się zawiesił"], 1, "Argumenty aktywności nie są porównywane z historią."),
("Którą metodą pobierać bieżący czas w kodzie workflow?", ["System.currentTimeMillis()", "Workflow.currentTimeMillis()", "Instant.now()", "new Date()"], 1, "Zwraca czas zapisany w historii."),
("Co się stało z workflow po wdrożeniu kodu z nową aktywnością na początku?", ["Zakończył się stanem Failed", "Zadanie workflow skończyło się NonDeterministicException, a workflow został w stanie Running", "Wykonał nową aktywność i poszedł dalej", "Zaczął się od nowa"], 1, "Powrót do starej wersji pozwala mu iść dalej."),
("Po jakim czasie bez oddania sterowania SDK uznaje wątek workflow za zakleszczony?", ["100 ms", "Ponad 1 sekundę", "10 sekund", "Nigdy"], 1, "Wtedy zgłasza PotentialDeadlockException."),
("Dlaczego w kodzie workflow należy używać loggera z Workflow.getLogger?", ["Jest szybszy", "Nie zapisuje logów podczas odtwarzania, więc wpisy się nie dublują", "Zapisuje logi w historii", "Jest wymagany przez serwer"], 1, "System.out wypisał komunikat ponownie w drugim workerze."),
],
)
