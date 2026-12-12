import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm08_code.py'))
code = C['code']

M = dict(
n=8, t="Czas", short="Czas", track="Model programowania",
intro="Czas w Temporalu działa na dwa sposoby: wewnątrz workflow przez trwałe timery, które mogą czekać miesiącami bez zajmowania workera, i z zewnątrz przez harmonogramy, które uruchamiają workflow cyklicznie. Pokazujemy wyścig aktywności z terminem i jej anulowanie, limity czasu całego workflow oraz harmonogram z pomijaniem nakładających się uruchomień, wstrzymaniem, ręcznym uruchomieniem i uzupełnianiem wstecz.",
lessons=[
("Trwałe timery", r"""
<p>Timer w workflow to nie wątek, który śpi w pamięci workera. To zdarzenie <code>TimerStarted</code> w historii i wpis na serwerze, który w odpowiednim momencie zapisze <code>TimerFired</code> i zaplanuje zadanie workflow. Do tego czasu workflow nie zajmuje żadnych zasobów workera: może wypaść z pamięci podręcznej, worker może zostać zrestartowany albo wdrożony od nowa, a timer i tak zadziała. Widzieliśmy to w module 3, gdzie czekający workflow przetrwał restart całego serwera.</p>
""" + code('java', C['TIMERS']) + r"""
<table>
<thead><tr><th>Sposób</th><th>Zachowanie</th><th>Kiedy</th></tr></thead>
<tbody>
<tr><td><code>Workflow.sleep(d)</code></td><td>Blokuje bieżący wątek workflow do końca timera</td><td>Prosta przerwa, na przykład „wyślij przypomnienie za 3 dni”</td></tr>
<tr><td><code>Workflow.newTimer(d)</code></td><td>Zwraca <code>Promise</code>, kod idzie dalej</td><td>Wyścig z czymś innym, wiele terminów naraz</td></tr>
<tr><td><code>Workflow.await(d, warunek)</code></td><td>Czeka na warunek albo koniec czasu</td><td>Termin na sygnał lub decyzję (moduł 7)</td></tr>
</tbody>
</table>
<p>Timery nie mają praktycznego górnego limitu. Workflow czekający 30 dni na odnowienie subskrypcji to zwykły przypadek, a koszt takiego oczekiwania to kilka zdarzeń w historii. Milion czekających workflow to milion wpisów w bazie serwera, a nie milion wątków.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Timer to pośrednie zdarzenie czasowe</b></div><p><code>Workflow.sleep</code> odpowiada pośredniemu zdarzeniu typu timer, a <code>Workflow.await</code> z limitem to zdarzenie brzegowe typu timer na zadaniu, które czeka na wiadomość. Czas podaje się jako <code>Duration</code> w kodzie, zamiast wyrażenia ISO 8601 w modelu, więc może zależeć od danych wejściowych lub wyniku aktywności bez żadnej dodatkowej składni.</p></aside>
"""),
("Wyścig z terminem i anulowanie", r"""
<p>Częsty wzorzec to „poczekaj na wynik, ale nie dłużej niż”. Workflow pyta zewnętrzny system o wycenę, a jeśli ta nie przyjdzie w ciągu 4 sekund, kontynuuje bez niej i anuluje niepotrzebną już aktywność. Do tego służą trzy elementy: <code>Async.function</code>, który uruchamia aktywność bez czekania, <code>Promise.anyOf</code>, który czeka na pierwszy z kilku wyników, i <code>CancellationScope</code>, który pozwala anulować wszystko, co w nim uruchomiono.</p>
""" + code('java', C['RACE']) + code('text', C['RACE_RUN']) + r"""
<p>Dla aktywności trwającej 2 sekundy wygrała aktywność. Dla 8 sekund wygrał timer, a historia pokazuje dokładnie, co się stało:</p>
<ol>
<li>W pierwszym zadaniu workflow zaplanował aktywność i timer (zdarzenia 5 i 6).</li>
<li>Po 4 sekundach timer się skończył. Workflow w kolejnym zadaniu wywołał <code>scope.cancel()</code>, co zapisało <code>ActivityTaskCancelRequested</code>.</li>
<li>Aktywność dowiedziała się o anulowaniu przy najbliższym heartbeacie, który dotarł do serwera, w naszym logu po piątej sekundzie, posprzątała i rzuciła wyjątek.</li>
<li>Serwer zapisał <code>ActivityTaskCanceled</code>, a workflow dostał <code>ActivityFailure</code> z przyczyną <code>CanceledFailure</code>.</li>
</ol>
<p>Ciekawostką jest zdarzenie 12. <code>ActivityTaskStarted</code> pojawiło się w historii dopiero po prośbie o anulowanie, choć ma czas 13:06:32. Serwer zapisuje start aktywności dopiero przy jej zakończeniu, żeby ponawiane próby nie produkowały zdarzeń; widzieliśmy to samo przy ponowieniach w module 6.</p>
<table>
<thead><tr><th><code>ActivityCancellationType</code></th><th>Co robi workflow po <code>cancel()</code></th></tr></thead>
<tbody>
<tr><td><code>TRY_CANCEL</code> (domyślny)</td><td>Wysyła prośbę o anulowanie i od razu dostaje <code>CanceledFailure</code>, nie czekając na aktywność</td></tr>
<tr><td><code>WAIT_CANCELLATION_COMPLETED</code></td><td>Czeka, aż aktywność potwierdzi anulowanie albo się zakończy; użyliśmy go, żeby zobaczyć sprzątanie</td></tr>
<tr><td><code>ABANDON</code></td><td>Nie wysyła prośby, po prostu przestaje czekać na wynik</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Anulowanie wymaga heartbeatu</b></div><p>Aktywność dowiaduje się o anulowaniu tylko z odpowiedzi na heartbeat. Aktywność bez heartbeatu wykona się do końca, a jej wynik zostanie zignorowany. Długie aktywności, które mają się dać przerwać, muszą więc wysyłać heartbeat i mieć ustawiony <code>heartbeatTimeout</code>.</p></aside>
"""),
("Limity czasu workflow", r"""
<p>Całe wykonanie workflow też może mieć limity czasu, ustawiane w <code>WorkflowOptions</code> albo opcjami CLI przy starcie:</p>
<table>
<thead><tr><th>Limit</th><th>Co mierzy</th><th>Domyślnie</th></tr></thead>
<tbody>
<tr><td><code>workflowExecutionTimeout</code></td><td>Całe wykonanie, łącznie z ponowieniami workflow i continue-as-new (moduł 9)</td><td>Bez limitu</td></tr>
<tr><td><code>workflowRunTimeout</code></td><td>Jeden przebieg (run), czyli od startu do continue-as-new albo końca</td><td>Bez limitu</td></tr>
<tr><td><code>workflowTaskTimeout</code></td><td>Jedno zadanie workflow na workerze</td><td>10 s</td></tr>
</tbody>
</table>
""" + code('text', C['WF_TIMEOUT']) + r"""
<p>Po 5 sekundach serwer zakończył workflow zdarzeniem <code>WorkflowExecutionTimedOut</code>, choć jego timer miał jeszcze 15 sekund. Stan <em>TimedOut</em> to stan końcowy, osobny od <em>Failed</em> i <em>Completed</em>, a kod workflow nie dostaje żadnej szansy na reakcję.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Termin biznesowy wyrażaj timerem, a nie limitem workflow</b></div><p>Limit workflow ucina wykonanie bez sprzątania: bez kompensacji, bez powiadomienia, bez zapisu powodu. Jeśli proces ma termin, na przykład wniosek wygasa po 14 dniach, zaprogramuj go jako timer w kodzie, który po upływie czasu wykona właściwe kroki. Limity workflow zostaw jako bezpiecznik przed wykonaniami, które z powodu błędu trwałyby wiecznie.</p></aside>
"""),
("Harmonogramy", r"""
<p>Timery działają wewnątrz jednego wykonania. Do cyklicznego uruchamiania workflow, na przykład raportu każdej nocy, służą harmonogramy (Schedules). Harmonogram to osobny obiekt na serwerze, który według specyfikacji czasu uruchamia nowe wykonania wskazanego workflow.</p>
""" + code('text', C['SCHED_CLI']) + r"""
<p>Identyfikator każdego wykonania powstaje z identyfikatora podanego w harmonogramie i zaplanowanego czasu, na przykład <code>report-2026-12-12T13:07:30Z</code>. Dzięki temu dwa uruchomienia nigdy nie kolidują, a po identyfikatorze widać, którego terminu dotyczy. Wykonania mają też automatycznie atrybut wyszukiwania <code>TemporalScheduledById</code>, po którym znaleźliśmy je w liście.</p>
<p>Ten sam harmonogram w Javie, tym razem z wyrażeniem cron w strefie czasowej:</p>
""" + code('java', C['SCHED_JAVA']) + code('text', C['SCHED_JAVA_OUT']) + r"""
<p>Kod uruchomiliśmy w sobotę 12 grudnia, więc pierwsze wykonanie wypada w poniedziałek 14 grudnia o 2:30 czasu warszawskiego, czyli 1:30 UTC. Strefa czasowa w harmonogramie sprawia, że po zmianie czasu na letni raport dalej uruchomi się o 2:30 lokalnie.</p>
<table>
<thead><tr><th>Specyfikacja</th><th>Przykład</th><th>Uwagi</th></tr></thead>
<tbody>
<tr><td>Interwał</td><td><code>--interval 10s</code>, <code>--interval 1h/15m</code></td><td>Co stały odstęp; po ukośniku przesunięcie</td></tr>
<tr><td>Cron</td><td><code>--cron "30 2 * * MON-FRI"</code></td><td>Klasyczna składnia pięciu pól</td></tr>
<tr><td>Kalendarz</td><td><code>--calendar '{"dayOfWeek":"Fri","hour":"17"}'</code></td><td>Czytelniejszy zapis dla złożonych reguł</td></tr>
<tr><td>Strefa czasowa i rozrzut</td><td><code>--time-zone Europe/Warsaw</code>, <code>--jitter 5m</code></td><td>Rozrzut losowo przesuwa start, żeby tysiące harmonogramów nie ruszały w tej samej sekundzie</td></tr>
</tbody>
</table>
"""),
("Nakładanie się i nadrabianie", r"""
<p>Co ma się stać, gdy przychodzi czas kolejnego uruchomienia, a poprzednie jeszcze trwa? Odpowiada na to polityka nakładania się. W naszym eksperymencie harmonogram co 10 sekund uruchamiał workflow trwający 25 sekund z polityką <code>Skip</code>:</p>
<table>
<thead><tr><th>Polityka</th><th>Gdy poprzednie wykonanie trwa</th></tr></thead>
<tbody>
<tr><td><code>Skip</code> (domyślna)</td><td>Nowe uruchomienie jest pomijane</td></tr>
<tr><td><code>BufferOne</code></td><td>Jedno uruchomienie czeka i startuje po zakończeniu poprzedniego, kolejne są pomijane</td></tr>
<tr><td><code>BufferAll</code></td><td>Wszystkie czekają w kolejce i startują po kolei</td></tr>
<tr><td><code>CancelOther</code></td><td>Poprzednie dostaje prośbę o anulowanie, nowe startuje po jego zakończeniu</td></tr>
<tr><td><code>TerminateOther</code></td><td>Poprzednie jest natychmiast przerywane, nowe startuje od razu</td></tr>
<tr><td><code>AllowAll</code></td><td>Wszystkie działają równolegle</td></tr>
</tbody>
</table>
<p>Druga ważna polityka to okno nadrabiania (<code>catchupWindow</code>). Jeśli serwer był niedostępny albo harmonogram nie mógł uruchomić workflow, po powrocie nadrobi tylko te terminy, które mieszczą się w oknie. Domyślne okno w naszym serwerze wynosiło 365 dni, co dla raportu co minutę oznaczałoby po dłuższej awarii lawinę zaległych uruchomień, ograniczoną tylko przez politykę nakładania się. Dla zadań, w których liczy się tylko najnowsze uruchomienie, warto ustawić okno krótkie, na przykład godzinę.</p>
<p>Opcja <code>--pause-on-failure</code> wstrzymuje harmonogram, gdy wykonanie zakończy się błędem, żeby kolejne uruchomienia nie powtarzały tego samego błędu, zanim ktoś go zbada.</p>
"""),
("Obsługa harmonogramów", r"""
<p>Harmonogram można w każdej chwili wstrzymać, uruchomić ręcznie, uzupełnić wstecz albo usunąć. Wszystkie te operacje sprawdziliśmy na tym samym harmonogramie:</p>
""" + code('text', C['SCHED_OPS']) + r"""
<ol>
<li><code>toggle --pause</code> wstrzymał harmonogram i zapisał powód w notatkach, widoczny potem w opisie i w Web UI.</li>
<li><code>trigger</code> uruchomił workflow od razu, mimo wstrzymania, z polityką <code>AllowAll</code>, bo poprzednie wykonanie jeszcze trwało.</li>
<li><code>backfill</code> wykonał wszystkie terminy z podanego zakresu, jakby harmonogram działał wtedy normalnie: siedem uruchomień od 13:04:00 do 13:05:00 włącznie, każde z identyfikatorem zawierającym swój termin.</li>
<li><code>delete</code> usunął harmonogram. Wykonania, które już wystartowały, działają dalej, bo są zwykłymi workflow.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Cron w opcjach workflow to starszy mechanizm</b></div><p><code>WorkflowOptions.setCronSchedule</code> nadal działa, ale jest starszym sposobem: cały cykl to jedno wykonanie, które po każdym przebiegu zaczyna się od nowa, bez możliwości wstrzymania, ręcznego uruchomienia czy uzupełnienia wstecz. W nowym kodzie używaj harmonogramów.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Harmonogram to startowe zdarzenie czasowe</b></div><p>W BPMN cykliczne uruchamianie procesu to startowe zdarzenie typu timer z cyklem w modelu. Harmonogram w Temporalu jest od modelu oddzielony: ten sam workflow może mieć kilka harmonogramów z różnymi argumentami, a każdy z nich da się wstrzymać i uzupełnić wstecz bez wdrażania nowej wersji.</p></aside>
"""),
],
quiz=[
("Co zajmuje workflow czekający 30 dni na timerze?", ["Wątek workera przez 30 dni", "Kilka zdarzeń w historii i wpis na serwerze, bez zasobów workera", "Połączenie gRPC", "Miejsce w pamięci podręcznej workera"], 1, "Worker może się w tym czasie restartować."),
("Która metoda nie blokuje wątku workflow?", ["Workflow.sleep", "Workflow.newTimer", "Thread.sleep", "Promise.get"], 1, "Zwraca Promise, który można połączyć z innymi."),
("Jak aktywność dowiaduje się, że workflow ją anulował?", ["Dostaje przerwanie wątku", "Z odpowiedzi na heartbeat", "Z zapytania", "Nie dowiaduje się"], 1, "Bez heartbeatu wykona się do końca."),
("Dlaczego ActivityTaskStarted pojawiło się w historii po ActivityTaskCancelRequested?", ["Błąd serwera", "Serwer zapisuje start aktywności dopiero przy jej zakończeniu", "Aktywność wystartowała po anulowaniu", "Zegar był przesunięty"], 1, "Dzięki temu ponowienia nie produkują zdarzeń."),
("Co się stało po przekroczeniu workflowExecutionTimeout?", ["Workflow dostał wyjątek i mógł posprzątać", "Serwer zakończył go stanem TimedOut bez udziału kodu", "Workflow się zrestartował", "Nic"], 1, "Dlatego terminy biznesowe wyraża się timerem."),
("Jak powstaje identyfikator wykonania uruchomionego przez harmonogram?", ["Losowo", "Z identyfikatora w harmonogramie i zaplanowanego czasu", "Z nazwy harmonogramu", "Z numeru kolejnego"], 1, "Na przykład report-2026-12-12T13:07:30Z."),
("Co robi polityka Skip?", ["Uruchamia wszystko równolegle", "Pomija uruchomienie, gdy poprzednie jeszcze trwa", "Przerywa poprzednie", "Kolejkuje wszystko"], 1, "W eksperymencie opis pokazał SkippedOverlap: 2."),
("Co robi backfill?", ["Usuwa stare wykonania", "Wykonuje terminy z podanego zakresu w przeszłości, jakby harmonogram wtedy działał", "Wstrzymuje harmonogram", "Zmienia strefę czasową"], 1, "Powstało siedem uruchomień z zakresu jednej minuty."),
],
)
