import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm21_code.py'))
code = C['code']

M = dict(
n=21, t="Temporal a BPMN", short="Temporal a BPMN", track="Na koniec",
intro="Jeśli znasz Camundę albo Flowable, przez cały kurs w ramkach „W BPMN” porównywaliśmy pojedyncze mechanizmy. Ten moduł zbiera te porównania w jedną mapę pojęć, a potem sprawdza ją w praktyce: typowy proces zamówienia z bramką, zadaniem użytkownika z timerem brzegowym, równoległym wykonaniem i kompensacją zapisaliśmy jako workflow Temporala i uruchomiliśmy w trzech wariantach. Na koniec połączyliśmy oba światy: proces BPMN działający na Flowable 8.0.0 przekazuje jeden krok do workflow Temporala przez zadanie zewnętrznego workera.",
lessons=[
("Mapa pojęć", r"""
<p>Silnik BPMN wykonuje model: diagram jest programem, a kod aplikacji podpina się pod wybrane elementy. Temporal wykonuje kod: program jest workflow, a silnik dba o to, żeby przetrwał awarie. Mimo tej różnicy prawie każdy element BPMN ma odpowiednik, często w postaci zwykłej konstrukcji języka:</p>
<table>
<thead><tr><th>BPMN (Camunda, Flowable)</th><th>Temporal</th><th>Moduł</th></tr></thead>
<tbody>
<tr><td>Definicja procesu, wersja wdrożenia</td><td>Typ workflow, czyli klasa w kodzie workera; wersje przez <code>getVersion</code> lub Worker Versioning</td><td>4, 11</td></tr>
<tr><td>Instancja procesu, klucz biznesowy</td><td>Wykonanie workflow, identyfikator workflow</td><td>4</td></tr>
<tr><td>Zmienne procesu</td><td>Pola obiektu workflow; na zewnątrz przez zapytania i atrybuty wyszukiwania</td><td>7, 16</td></tr>
<tr><td>Zadanie serwisowe, job worker, external task</td><td>Aktywność</td><td>6</td></tr>
<tr><td>Bramka wyłączna</td><td><code>if</code>, <code>switch</code></td><td>4</td></tr>
<tr><td>Bramka równoległa</td><td><code>Async.function</code> i <code>Promise.allOf</code></td><td>6</td></tr>
<tr><td>Bramka oparta na zdarzeniach</td><td><code>Workflow.await</code> z warunkiem i limitem czasu, <code>Promise.anyOf</code></td><td>7, 8</td></tr>
<tr><td>Zdarzenie timera, timer brzegowy</td><td><code>Workflow.sleep</code>, <code>Workflow.await(Duration, ...)</code></td><td>8</td></tr>
<tr><td>Zdarzenie wiadomości</td><td>Sygnał albo aktualizacja</td><td>7</td></tr>
<tr><td>Zadanie użytkownika</td><td>Oczekiwanie na aktualizację z walidatorem; lista zadań przez atrybuty wyszukiwania</td><td>7, 21</td></tr>
<tr><td>Podproces, call activity</td><td>Metoda w kodzie albo workflow dziecko</td><td>9</td></tr>
<tr><td>Zdarzenie błędu brzegowe</td><td><code>try</code>/<code>catch</code> na <code>ActivityFailure</code> lub <code>ApplicationFailure</code></td><td>10</td></tr>
<tr><td>Kompensacja</td><td><code>Saga</code></td><td>10</td></tr>
<tr><td>Incydent, ponawianie zadań</td><td>Polityka ponowień aktywności; błąd zadania workflow ponawiany do poprawki kodu</td><td>6, 10</td></tr>
<tr><td>Modyfikacja instancji, migracja</td><td>Reset do wybranego zdarzenia; brak migracji działających instancji</td><td>10, 11</td></tr>
<tr><td>Cockpit, Operate</td><td>Web UI i CLI</td><td>3</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Mapa pojęć to nie tłumacz</b></div><p>Tabela pomaga przenieść intuicje, ale workflow nie powinien naśladować diagramu element po elemencie. W kodzie łatwo wyrazić rzeczy, które w BPMN są trudne: pętle z warunkami, obliczenia na kolekcjach, dynamiczną liczbę równoległych gałęzi. Z drugiej strony rzeczy oczywiste w BPMN, jak widoczny dla biznesu przebieg albo lista zadań, w Temporalu trzeba zbudować samemu.</p></aside>
"""),
("Proces zamówienia w kodzie", r"""
<p>Za przykład wzięliśmy proces, który pojawia się w wielu firmach i który łatwo narysować w BPMN: rezerwacja towaru, bramka sprawdzająca kwotę, akceptacja kierownika z timerem brzegowym i eskalacją, równoległa wysyłka i faktura oraz kompensacja rezerwacji przy odrzuceniu. Timery skróciliśmy do 30 sekund, żeby dało się przejść wszystkie ścieżki w jednym eksperymencie:</p>
""" + code('java', C['ORDER']) + r"""
<p>Każdy fragment kodu odpowiada jednemu elementowi diagramu, a komentarze to nazwy tych elementów. Uruchomiliśmy trzy zamówienia: małe, które omija akceptację, duże zaakceptowane przez kierownika i duże, na które nikt nie odpowiedział:</p>
""" + code('text', C['RUNS']) + code('text', C['HIST_C']) + r"""
<ol>
<li><strong>Bramka to zwykły warunek.</strong> Zamówienie za 300 przeszło od rezerwacji prosto do wysyłki, a w historii nie ma śladu bramki, bo decyzja zapadła w kodzie przy odtwarzaniu.</li>
<li><strong>Timer brzegowy to oczekiwanie z limitem.</strong> Po 30 sekundach bez decyzji <code>TimerFired</code> uruchomił eskalację, a po kolejnych 30 workflow odrzucił zamówienie.</li>
<li><strong>Kompensacja działa jak w BPMN.</strong> Odrzucenie wywołało <code>Release</code> dla rezerwacji zapisanej wcześniej w sadze. Gdyby kroków z kompensacją było więcej, wykonałyby się w odwrotnej kolejności.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Ten sam proces w modelu</b></div><p>W Camundzie lub Flowable ten proces to około dwunastu elementów na diagramie i kilka klas z kodem zadań. Analityk przeczyta diagram bez znajomości Javy, a Operate czy Flowable Hub pokażą, gdzie stoi każda instancja. W Temporalu cały proces to 30 linii, które można testować jednostkowo z pomijaniem czasu z modułu 12, ale analityk musi czytać kod albo historię zdarzeń.</p></aside>
"""),
("Zadania użytkownika", r"""
<p>Temporal nie ma listy zadań ani formularzy. Zadanie użytkownika buduje się z trzech elementów, które znamy z wcześniejszych modułów: oczekiwania w workflow, aktualizacji, przez którą człowiek przekazuje decyzję, i atrybutu wyszukiwania, po którym aplikacja znajduje otwarte zadania. Walidator aktualizacji przejmuje rolę reguł przypisania i uprawnień:</p>
""" + code('java', C['TASK_API']) + code('text', C['TASK_CLI']) + r"""
<p>Lista zadań to zapytanie o workflow z atrybutem <code>OrderStatus='AWAITING_APPROVAL'</code>. Aplikacja z interfejsem dla kierowników wykonuje to samo zapytanie przez API widoczności i pokazuje wynik. Decyzja urzędniczki Oli została odrzucona przez walidator, zanim cokolwiek trafiło do historii, a decyzja kierowniczki Marty została zapisana:</p>
""" + code('text', C['HIST_B']) + r"""
<p>Przyjęcie aktualizacji odwołało timer brzegowy, dokładnie tak, jak przerywające zdarzenie brzegowe w BPMN kończy oczekiwanie. Ostatni wariant to odrzucenie przez kierownika, które uruchamia kompensację:</p>
""" + code('text', C['REJECT']) + r"""
<table>
<thead><tr><th>Funkcja listy zadań w BPMN</th><th>Jak zbudować w Temporalu</th></tr></thead>
<tbody>
<tr><td>Lista zadań i filtry</td><td>Atrybuty wyszukiwania (status, przypisana osoba, termin) i zapytania widoczności</td></tr>
<tr><td>Przypisanie i grupy kandydatów</td><td>Dane w atrybutach i walidator aktualizacji sprawdzający rolę</td></tr>
<tr><td>Formularz</td><td>Własny interfejs; dane wejściowe przez zapytanie, wynik przez aktualizację</td></tr>
<tr><td>Termin i eskalacja</td><td><code>Workflow.await</code> z limitem czasu i dalszy kod</td></tr>
<tr><td>Historia, kto zatwierdził</td><td>Zdarzenie <code>WorkflowExecutionUpdateAccepted</code> z argumentami w historii</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Walidator to nie uwierzytelnienie</b></div><p>Pole <code>role</code> w naszym przykładzie podaje wywołujący, więc każdy może wpisać „manager”. W prawdziwej aplikacji rolę ustala warstwa, która uwierzytelnia użytkownika, a do Temporala trafia tylko wywołanie z zaufanego backendu. Walidator sprawdza reguły biznesowe, autoryzacja serwera z modułu 20 sprawdza, kto w ogóle może wysłać aktualizację.</p></aside>
"""),
("Czego Temporal nie ma", r"""
<p>Po tym, co zbudowaliśmy, łatwo uznać, że Temporal zastępuje silnik BPMN. Tak nie jest: oba narzędzia są dobre w czymś innym. Poniższe porównanie opiera się na tym, co sprawdziliśmy w trzech kursach na tej stronie:</p>
<table>
<thead><tr><th>Potrzeba</th><th>Silnik BPMN</th><th>Temporal</th></tr></thead>
<tbody>
<tr><td>Proces czytelny dla biznesu</td><td>Diagram jest dokumentacją i programem jednocześnie</td><td>Kod i historia zdarzeń; diagram trzeba utrzymywać osobno</td></tr>
<tr><td>Reguły decyzyjne</td><td>DMN, tabele edytowane bez wdrożenia kodu</td><td>Kod albo zewnętrzny silnik reguł wywoływany z aktywności</td></tr>
<tr><td>Zadania ludzkie</td><td>Tasklist, formularze, przypisania</td><td>Do zbudowania z aktualizacji i atrybutów</td></tr>
<tr><td>Złożona logika i pętle</td><td>Możliwe, ale diagram szybko staje się nieczytelny</td><td>Naturalne, to zwykły kod</td></tr>
<tr><td>Testy</td><td>Testy procesu z silnikiem w pamięci</td><td>Testy jednostkowe z pomijaniem czasu i odtwarzanie historii z produkcji</td></tr>
<tr><td>Zmiana działających instancji</td><td>Migracja instancji do nowej wersji, modyfikacja tokenów</td><td>Wersjonowanie w kodzie, reset; brak migracji</td></tr>
<tr><td>Skala i opóźnienia</td><td>Zależna od silnika; Zeebe skaluje się partycjami</td><td>Skalowanie przez shardy history i liczbę workerów</td></tr>
<tr><td>Języki</td><td>Głównie Java, inne przez REST lub klienty</td><td>Siedem SDK z tym samym modelem</td></tr>
</tbody>
</table>
<p>Z tej tabeli wynikają dwa typowe wybory. Proces, w którym kluczowa jest widoczność dla biznesu, zadania ludzi i często zmieniane reguły, lepiej pasuje do silnika BPMN. Proces techniczny, długi, z dużą liczbą wywołań usług, złożoną logiką i wysokimi wymaganiami co do niezawodności, lepiej pasuje do Temporala. Wiele firm ma oba rodzaje i nie musi wybierać jednego narzędzia dla wszystkiego.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Kod w BPMN też istnieje</b></div><p>Camunda 7 i Flowable pozwalają wywołać dowolny kod Javy z zadania serwisowego, a Camunda 8 wywołuje job workery w każdym języku. Granica nie przebiega więc między „modelem” a „kodem”, tylko między tym, kto prowadzi przebieg. W BPMN przebieg prowadzi diagram, a kod wykonuje kroki. W Temporalu przebieg prowadzi kod, a silnik zapewnia mu trwałość.</p></aside>
"""),
("Współistnienie i migracja", r"""
<p>Najprostszy sposób połączenia obu światów to oddanie jednego kroku procesu BPMN do Temporala. Proces w Flowable 8.0.0 ma zadanie zewnętrznego workera z tematem <code>temporal-order</code>, które znamy z kursu Flowable. Most w Javie pobiera takie zadania przez REST, dla każdego uruchamia workflow z poprzednich lekcji, czeka na wynik i zamyka zadanie z wynikiem jako zmienną procesu:</p>
""" + code('xml', C['BPMN_XML']) + code('java', C['BRIDGE']) + code('text', C['BRIDGE_OUT']) + r"""
<p>Oba procesy przeszły dalej do zadania użytkownika w Flowable, a wynik workflow, łącznie z nazwiskiem osoby zatwierdzającej, trafił do zmiennych procesu. Identyfikator workflow pochodzi z identyfikatora instancji procesu, a polityka <code>USE_EXISTING</code> sprawia, że ponowne pobranie tego samego zadania, na przykład po restarcie mostu i wygaśnięciu blokady, nie uruchomi drugiego workflow. Sprawdziliśmy to osobno, startując ten sam identyfikator z dwóch klientów:</p>
""" + code('text', C['ATTACH']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Blokada zadania krótsza niż workflow</b></div><p>Nasz most czeka na wynik w trakcie blokady zadania ustawionej na 10 minut. Workflow, który czeka na człowieka dwa dni, przekroczy każdą rozsądną blokadę, a Flowable wyda zadanie ponownie. Dla długich workflow lepszy jest wzorzec asynchroniczny: most uruchamia workflow i od razu zamyka zadanie, proces BPMN czeka na zdarzeniu odbioru wiadomości, a ostatnia aktywność workflow koreluje tę wiadomość przez REST silnika BPMN.</p></aside>
<p>Pełna migracja procesu z BPMN do Temporala przebiega zwykle w kilku krokach:</p>
<ol>
<li><strong>Wybierz proces, nie platformę.</strong> Zacznij od procesu technicznego z małą liczbą zadań ludzkich, w którym diagram i tak czytają tylko programiści.</li>
<li><strong>Przenieś kroki jako aktywności.</strong> Kod delegatów i job workerów zwykle da się użyć prawie bez zmian jako implementacje aktywności; zmienia się tylko sposób wywołania.</li>
<li><strong>Zapisz przebieg w kodzie.</strong> Według mapy pojęć z pierwszej lekcji, ale bez kopiowania każdego elementu; uprość to, co w BPMN było obejściem ograniczeń notacji.</li>
<li><strong>Nowe instancje w Temporalu, stare do końca w BPMN.</strong> Działających instancji nie da się przenieść, więc oba systemy działają równolegle, aż stare instancje się zakończą.</li>
<li><strong>Odtwórz widoczność.</strong> Atrybuty wyszukiwania, metryki i ewentualny własny widok dla biznesu muszą być gotowe, zanim wyłączysz Operate lub Cockpit dla tego procesu.</li>
</ol>
"""),
],
quiz=[
("Czym w Temporalu jest bramka wyłączna?", ["Osobnym zdarzeniem w historii", "Zwykłym warunkiem w kodzie workflow", "Aktywnością", "Sygnałem"], 1, "W historii zamówienia za 300 nie było śladu bramki."),
("Jak zapisaliśmy timer brzegowy na zadaniu akceptacji?", ["Workflow.sleep", "Workflow.await z limitem czasu i warunkiem", "Harmonogram", "Aktywność z heartbeatem"], 1, "Po 30 s bez decyzji TimerFired uruchomił eskalację."),
("Co się stało z timerem, gdy kierowniczka zatwierdziła zamówienie?", ["Odpalił mimo to", "Został odwołany (TimerCanceled)", "Został przesunięty", "Nic"], 1, "Tak jak przerywające zdarzenie brzegowe w BPMN."),
("Co zostawiła w historii decyzja odrzucona przez walidator?", ["UpdateRejected", "Nic", "WorkflowTaskFailed", "Sygnał"], 1, "Walidator działa przed zapisem do historii."),
("Jak zbudowaliśmy listę zadań?", ["Wbudowanym Tasklistem", "Zapytaniem o workflow z atrybutem OrderStatus='AWAITING_APPROVAL'", "Tabelą w bazie Temporala", "Kolejką zadań"], 1, "Aplikacja wykonuje to samo zapytanie przez API widoczności."),
("Po co most używa WorkflowIdConflictPolicy USE_EXISTING?", ["Żeby przyspieszyć start", "Żeby ponowne pobranie tego samego zadania nie uruchomiło drugiego workflow", "Żeby ominąć limity", "Żeby usunąć stary workflow"], 1, "Dwa klienty z tym samym identyfikatorem dostały wynik jednego wykonania."),
("Co z działającymi instancjami przy migracji procesu z BPMN do Temporala?", ["Przenosi się je narzędziem", "Kończą się w silniku BPMN, a nowe startują w Temporalu", "Są tracone", "Temporal je importuje"], 1, "Oba systemy działają równolegle, aż stare instancje się zakończą."),
],
)
