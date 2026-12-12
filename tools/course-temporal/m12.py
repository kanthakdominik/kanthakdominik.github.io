import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm12_code.py'))
code = C['code']

M = dict(
n=12, t="Testy", short="Testy", track="Zmiany i testy",
intro="Kod workflow to zwykła Java, więc testuje się go zwykłym JUnitem, z jedną supermocą: serwer testowy przeskakuje czas, dzięki czemu workflow czekający trzy dni kończy się w ułamku sekundy. Piszemy testy workflow z zamockowanymi aktywnościami, testy aktywności z heartbeatem i testy odtwarzania na prawdziwych historiach z modułu 11. Wszystkie siedem testów przeszło w jednym uruchomieniu Mavena.",
lessons=[
("Rodzaje testów", r"""
<p>Temporal daje cztery poziomy testów, każdy z innym narzędziem z biblioteki <code>temporal-testing</code>:</p>
<table>
<thead><tr><th>Poziom</th><th>Narzędzie</th><th>Co sprawdza</th></tr></thead>
<tbody>
<tr><td>Aktywność</td><td><code>TestActivityEnvironment</code></td><td>Logikę aktywności, heartbeat, anulowanie, błędy, bez serwera</td></tr>
<tr><td>Workflow</td><td><code>TestWorkflowEnvironment</code> lub <code>TestWorkflowExtension</code></td><td>Logikę workflow z zamockowanymi aktywnościami, z przeskakiwaniem czasu</td></tr>
<tr><td>Odtwarzanie</td><td><code>WorkflowReplayer</code></td><td>Czy nowy kod jest zgodny z historiami starych wykonań</td></tr>
<tr><td>Integracja</td><td>Serwer deweloperski lub zewnętrzny</td><td>Całość z prawdziwymi aktywnościami i zależnościami</td></tr>
</tbody>
</table>
<p>Do projektu wystarczą trzy zależności testowe. Mockito nie jest wymagane, ale wygodnie zastępuje aktywności w testach workflow:</p>
""" + code('xml', C['POM']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Test procesu bez modelera</b></div><p>W Camundzie test procesu to wdrożenie modelu na silnik testowy, a potem sterowanie tokenem: zakończ zadanie, przesuń timer, sprawdź, gdzie stoi instancja. W Temporalu test workflow wygląda jak test każdej innej klasy Javy: wywołujesz metody, mockujesz zależności i sprawdzasz wynik. Przeskakiwanie czasu zastępuje ręczne wyzwalanie timerów.</p></aside>
"""),
("Test workflow z zamockowanymi aktywnościami", r"""
<p>Rozszerzenie JUnit 5 <code>TestWorkflowExtension</code> tworzy dla każdego testu świeży serwer testowy w pamięci, workera i klienta, a potem wstrzykuje je jako parametry metody testowej. Testujemy <code>ExpenseWorkflow</code> z modułu 7, czyli wniosek z eskalacją po upływie terminu:</p>
""" + code('java', C['WF_TEST']) + r"""
<ol>
<li><code>setDoNotStart(true)</code> sprawia, że worker nie startuje od razu, więc każdy test może zarejestrować własne implementacje aktywności, a potem wywołać <code>env.start()</code>.</li>
<li>Aktywności zastępuje mock z Mockito. Opcja <code>withoutAnnotations()</code> jest potrzebna, bo klasa mocka dziedziczy adnotacje interfejsu w sposób, który myli rejestrację aktywności w SDK.</li>
<li>Test uruchamia workflow z terminem 600 sekund, przesuwa czas o 601 sekund przez <code>env.sleep</code> i sprawdza zapytaniem, że wniosek jest eskalowany, a Mockito potwierdza wywołanie przypomnienia.</li>
<li>Sygnał <code>approve</code> kończy wniosek, a test sprawdza wynik z kwotą zwróconą przez mock aktywności płatności.</li>
</ol>
<p>Drugi test sprawdza walidator update. Odrzucony update przychodzi do klienta jako <code>WorkflowUpdateException</code>, z przyczyną zawierającą komunikat walidatora:</p>
""" + code('text', 'TEST update rejected: message=\'amount must be positive\', type=\'java.lang.IllegalArgumentException\', nonRetryable=false') + r"""
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Testuj zachowanie, nie kolejność wywołań</b></div><p>Sprawdzaj wynik workflow, stan widoczny przez zapytania i to, czy kluczowe aktywności zostały wywołane z właściwymi argumentami. Unikaj sprawdzania dokładnej sekwencji wszystkich wywołań, bo każda drobna zmiana kodu będzie wtedy wymagała poprawiania testów.</p></aside>
"""),
("Przeskakiwanie czasu", r"""
<p>Serwer testowy w pamięci ma własny zegar. Gdy wszystkie wykonania czekają tylko na timery, a nic innego się nie dzieje, przesuwa zegar od razu do najbliższego timera. Dzieje się to automatycznie, gdy test czeka na wynik workflow, a <code>env.sleep</code> pozwala przesunąć czas o konkretną wartość, żeby sprawdzić stan w połowie.</p>
""" + code('java', C['TIME_TEST']) + code('text', C['TIME_OUT']) + r"""
<p>Workflow śpiący trzy dni zakończył się po 703 milisekundach, z czego większość to start serwera testowego. Test eskalacji przesunął zegar workflow o 10 minut w 154 milisekundy. Kod workflow nie wie, że czas jest symulowany: <code>Workflow.currentTimeMillis()</code> zwraca czas z zegara serwera testowego, a <code>env.currentTimeMillis()</code> pozwala odczytać go w teście.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Czas nie przeskakuje, gdy coś trwa</b></div><p>Zegar przesuwa się tylko wtedy, gdy nic nie jest w toku. Prawdziwa aktywność, która śpi 5 sekund, zajmie w teście 5 sekund, a czas workflow w tym czasie też płynie normalnie. Dlatego w testach workflow aktywności się mockuje, a długie aktywności testuje osobno.</p></aside>
"""),
("Testy aktywności", r"""
<p>Aktywność to zwykła klasa, więc jej logikę można testować bez żadnych narzędzi Temporala. <code>TestActivityEnvironment</code> przydaje się, gdy aktywność korzysta z kontekstu wykonania: heartbeatu, szczegółów poprzedniej próby, informacji o próbie albo anulowania. Testujemy aktywności z modułu 6:</p>
""" + code('java', C['ACT_TEST']) + code('text', C['ACT_OUT']) + r"""
<p>Pierwszy test symuluje drugą próbę importu: ustawia szczegóły heartbeatu na 7, jakby poprzednia próba doszła do siódmego wiersza, i sprawdza, że aktywność wznowiła pracę od wiersza 8 i wysłała heartbeat po każdym kolejnym wierszu. Drugi test sprawdza, że odmowa karty jest błędem nieponawialnym z właściwym typem. W obu przypadkach aktywność wywołuje się przez stub, więc wyjątki przychodzą opakowane w <code>ActivityFailure</code>, tak jak w workflow.</p>
<table>
<thead><tr><th>Metoda <code>TestActivityEnvironment</code></th><th>Do czego</th></tr></thead>
<tbody>
<tr><td><code>setHeartbeatDetails(x)</code></td><td>Symuluje szczegóły z poprzedniej próby</td></tr>
<tr><td><code>setActivityHeartbeatListener(...)</code></td><td>Zbiera heartbeaty wysyłane przez aktywność</td></tr>
<tr><td><code>requestCancelActivity()</code></td><td>Symuluje anulowanie; najbliższy heartbeat rzuci wyjątek</td></tr>
</tbody>
</table>
"""),
("Testy odtwarzania", r"""
<p>Testy workflow sprawdzają, czy nowy kod działa poprawnie dla nowych wykonań. Nie sprawdzają, czy poradzi sobie z wykonaniami, które już trwają. Do tego służą testy odtwarzania: bierzesz historie prawdziwych wykonań zapisane z produkcji lub środowiska testowego i odtwarzasz je na nowym kodzie. Jeśli kod wygeneruje inne polecenia niż w historii, test się nie powiedzie.</p>
""" + code('text', C['EXPORT']) + code('java', C['REPLAY_TEST']) + code('text', C['REPLAY_OUT']) + r"""
<p>Historia <code>o-old</code> powstała na kodzie V1, a <code>o-new</code> na kodzie z łatką. Obie odtwarzają się poprawnie na kodzie z łatką <code>getVersion</code>. Na kodzie V2 bez łatki historia <code>o-old</code> daje <code>NonDeterministicException</code>: w zdarzeniu 11 jest timer, a kod chce w tym miejscu zaplanować aktywność <code>fraudCheck</code>. To dokładnie ten błąd, który na produkcji zatrzymałby każde czekające zamówienie, a tu zatrzymał tylko build.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Zbieraj historie automatycznie i odtwarzaj je w CI</b></div><p>Najskuteczniejszy układ to zadanie, które regularnie pobiera historie losowej próbki wykonań każdego typu z produkcji i zapisuje je jako zasoby testowe, oraz test, który odtwarza je wszystkie przy każdym buildzie. Wtedy każda niezgodna zmiana zostanie wykryta przed wdrożeniem, także taka, o której autor nie pomyślał.</p></aside>
"""),
("Środowiska testowe i uruchomienie", r"""
<p>Serwer testowy w pamięci to tylko jedna z opcji. To samo rozszerzenie może pracować z prawdziwym serwerem:</p>
""" + code('java', C['ENVS']) + r"""
<table>
<thead><tr><th>Środowisko</th><th>Zalety</th><th>Wady</th></tr></thead>
<tbody>
<tr><td>Serwer testowy w pamięci</td><td>Szybki, bez zależności, przeskakiwanie czasu</td><td>Implementacja uproszczona, nie wszystkie nowe funkcje serwera są obsługiwane</td></tr>
<tr><td>Serwer deweloperski</td><td>Prawdziwy serwer, pełna zgodność</td><td>Wolniejszy start, czas płynie naprawdę</td></tr>
<tr><td>Serwer zewnętrzny</td><td>Testy na tej samej konfiguracji co środowisko docelowe</td><td>Wymaga infrastruktury, testy mogą się nawzajem zakłócać</td></tr>
</tbody>
</table>
<p>Wszystkie testy z tego modułu uruchomiliśmy razem:</p>
""" + code('text', C['MVN']) + r"""
<p>Siedem testów, w tym workflow z trzydniowym timerem i workflow z dziesięciominutowym terminem, zajęło łącznie niecałe 8 sekund. Testy workflow są więc na tyle szybkie, że można je uruchamiać przy każdej zmianie, tak jak zwykłe testy jednostkowe.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Test nie zastąpi odtwarzania</b></div><p>Zielone testy workflow nie gwarantują, że wdrożenie nie zepsuje trwających wykonań. To są dwa różne pytania: czy nowy kod jest poprawny i czy jest zgodny ze starym. Na pierwsze odpowiadają testy workflow, na drugie tylko testy odtwarzania albo Worker Versioning z przypinaniem.</p></aside>
"""),
],
quiz=[
("Które narzędzie sprawdza zgodność nowego kodu ze starymi historiami?", ["TestActivityEnvironment", "WorkflowReplayer", "TestWorkflowExtension", "Mockito"], 1, "Odtwarza historię na nowym kodzie."),
("Po co setDoNotStart(true) w TestWorkflowExtension?", ["Żeby wyłączyć przeskakiwanie czasu", "Żeby każdy test mógł zarejestrować własne aktywności przed env.start()", "Żeby nie tworzyć klienta", "Żeby użyć serwera zewnętrznego"], 1, "Na przykład mocki z różnymi odpowiedziami."),
("Dlaczego mock aktywności tworzy się z withoutAnnotations()?", ["Dla szybkości", "Bo adnotacje dziedziczone przez klasę mocka mylą rejestrację aktywności w SDK", "Bo Mockito tego wymaga zawsze", "Żeby aktywność była lokalna"], 1, "To zalecany sposób mockowania aktywności."),
("Ile trwał test workflow śpiącego trzy dni?", ["Trzy dni", "Około 700 ms", "Minutę", "Nie da się go przetestować"], 1, "Serwer testowy przeskoczył czas."),
("Kiedy czas w serwerze testowym nie przeskakuje?", ["Nigdy nie przeskakuje", "Gdy coś jest w toku, na przykład prawdziwa aktywność", "W testach aktywności", "Po północy"], 1, "Dlatego aktywności w testach workflow się mockuje."),
("Co pokazał test odtwarzania historii o-old na kodzie bez łatki?", ["Przeszedł", "NonDeterministicException: timer w historii, a kod chce zaplanować aktywność", "Błąd sieci", "Brak historii"], 1, "Ten sam błąd na produkcji zatrzymałby czekające zamówienia."),
("Skąd brać historie do testów odtwarzania?", ["Pisać je ręcznie", "Eksportować z prawdziwych wykonań, np. temporal workflow show -o json", "Generować losowo", "Z Web UI jako zrzuty ekranu"], 1, "Najlepiej automatycznie, regularną próbkę z produkcji."),
],
)
