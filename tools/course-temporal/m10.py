import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm10_code.py'))
code = C['code']

M = dict(
n=10, t="Błędy i saga", short="Błędy i saga", track="Model programowania",
intro="Ostatni moduł ścieżki o modelu programowania zbiera wszystko o błędach: rodzaje błędów i to, jak docierają do klienta, kiedy workflow kończy się stanem Failed, a kiedy tylko ponawia zadanie, sagę z kompensacjami w odwrotnej kolejności, sprzątanie po anulowaniu i reset wykonania po poprawce kodu. Każdy scenariusz uruchomiliśmy na rezerwacji podróży.",
lessons=[
("Rodzaje błędów", r"""
<p>Wszystkie błędy, które przechodzą przez Temporal, są podklasami <code>TemporalFailure</code>. Dzięki temu błąd powstały w aktywności w Javie może dotrzeć do workflow, a stamtąd do klienta w Pythonie, z zachowaną treścią, typem i łańcuchem przyczyn.</p>
<table>
<thead><tr><th>Klasa</th><th>Skąd się bierze</th></tr></thead>
<tbody>
<tr><td><code>ApplicationFailure</code></td><td>Błąd biznesowy rzucony przez Twój kod, z typem i opcjonalną flagą nieponawialności; zwykłe wyjątki z aktywności też są do niego zamieniane</td></tr>
<tr><td><code>ActivityFailure</code></td><td>Opakowanie ostatecznego błędu aktywności w workflow; przyczyna w <code>getCause()</code></td></tr>
<tr><td><code>ChildWorkflowFailure</code></td><td>Opakowanie błędu workflow podrzędnego</td></tr>
<tr><td><code>TimeoutFailure</code></td><td>Przekroczony limit czasu, z jego typem (<code>START_TO_CLOSE</code>, <code>HEARTBEAT</code> i inne)</td></tr>
<tr><td><code>CanceledFailure</code></td><td>Anulowanie: aktywności, timera, workflow podrzędnego albo całego workflow</td></tr>
<tr><td><code>TerminatedFailure</code></td><td>Przerwanie wykonania z zewnątrz</td></tr>
</tbody>
</table>
<p>Po stronie klienta nieudany workflow objawia się wyjątkiem <code>WorkflowFailedException</code>, a w nim przyczyną, która zakończyła workflow:</p>
""" + code('java', C['APP_FAIL']) + code('text', C['APP_FAIL_OUT']) + r"""
<p>Metadane mówią, jakim zdarzeniem zakończyło się wykonanie i dlaczego nie było ponowień: <code>RETRY_STATE_RETRY_POLICY_NOT_SET</code>, bo workflow, w przeciwieństwie do aktywności, domyślnie nie ma polityki ponowień. Można ją ustawić w <code>WorkflowOptions</code>, ale rzadko się to robi, bo ponowienie workflow oznacza wykonanie wszystkiego od początku.</p>
"""),
("Kiedy workflow kończy się błędem", r"""
<p>Moduły 4 i 5 pokazały, że wyjątek w kodzie workflow zwykle nie kończy wykonania, tylko powoduje ponawianie zadania. Pełna reguła jest taka:</p>
<table>
<thead><tr><th>Co rzuca kod workflow</th><th>Skutek</th></tr></thead>
<tbody>
<tr><td><code>ApplicationFailure</code> lub inna <code>TemporalFailure</code>, na przykład niezłapany <code>ActivityFailure</code></td><td>Workflow kończy się stanem <em>Failed</em></td></tr>
<tr><td>Każdy inny wyjątek (<code>NullPointerException</code>, <code>IllegalStateException</code>, <code>NonDeterministicException</code>)</td><td>Zadanie workflow kończy się błędem i jest ponawiane, workflow zostaje <em>Running</em></td></tr>
<tr><td>Wyjątek z listy <code>setFailWorkflowExceptionTypes</code></td><td>Workflow kończy się stanem <em>Failed</em></td></tr>
</tbody>
</table>
""" + code('text', C['NPE']) + r"""
<p>Domyślne zachowanie wynika z założenia, że zwykły wyjątek w workflow to błąd w kodzie, a nie w danych. Ponawianie daje czas na wdrożenie poprawki, po której wykonanie pójdzie dalej bez utraty stanu. Jeśli dla jakiegoś typu wyjątku wolisz od razu zakończyć workflow, na przykład dla błędów walidacji z bibliotek, dopisz go do <code>setFailWorkflowExceptionTypes</code> przy rejestracji, tak jak zrobiliśmy z <code>NullPointerException</code> dla <code>npe-2</code>.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Błąd biznesowy sygnalizuj przez <code>ApplicationFailure</code></b></div><p>Gdy workflow ma się zakończyć niepowodzeniem z powodów biznesowych, na przykład nieprawidłowa faktura albo brak zgody klienta, rzuć <code>ApplicationFailure</code> z czytelnym typem. Typ trafia do historii i do klienta, a w Web UI i w wyszukiwaniu odróżnia błędy biznesowe od technicznych.</p></aside>
"""),
("Saga", r"""
<p>Rezerwacja podróży składa się z trzech kroków w trzech systemach: lot, hotel, samochód. Nie da się ich objąć jedną transakcją, więc jeśli trzeci krok się nie uda, dwa pierwsze trzeba odwołać osobnymi operacjami. To jest saga: każdy udany krok rejestruje swoją kompensację, a przy błędzie kompensacje wykonują się w odwrotnej kolejności. Java SDK ma do tego gotową klasę <code>Saga</code>:</p>
""" + code('java', C['SAGA']) + code('text', C['SAGA_RUN']) + r"""
<ol>
<li>Lot i hotel zostały zarezerwowane, a po każdej rezerwacji saga zapamiętała odpowiednią kompensację.</li>
<li>Samochód zakończył się błędem nieponawialnym <code>NoCarAvailable</code>, więc workflow dostał <code>ActivityFailure</code>.</li>
<li><code>saga.compensate()</code> wywołał <code>cancelHotel</code>, a potem <code>cancelFlight</code>, czyli w odwrotnej kolejności niż rezerwacje.</li>
<li>Workflow rzucił własny błąd <code>TripFailed</code> z pierwotną przyczyną w łańcuchu, więc klient wie, że podróż nie została zarezerwowana i dlaczego.</li>
</ol>
<table>
<thead><tr><th>Opcja <code>Saga.Options</code></th><th>Znaczenie</th></tr></thead>
<tbody>
<tr><td><code>setParallelCompensation(true)</code></td><td>Kompensacje uruchamiają się równolegle zamiast po kolei</td></tr>
<tr><td><code>setContinueWithError(true)</code></td><td>Błąd jednej kompensacji nie zatrzymuje pozostałych</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Kompensacja też musi być idempotentna i ponawialna</b></div><p>Kompensacje to zwykłe aktywności, więc mogą się wykonać więcej niż raz i mogą zawieść. Daj im hojną politykę ponowień, bo kompensacja, która się poddała, zostawia system w niespójnym stanie. Rejestruj kompensację po udanym kroku; jeśli krok mógł się udać częściowo, na przykład rezerwacja przeszła, ale odpowiedź zginęła, rejestruj ją przed wywołaniem.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Kompensacja bez zdarzeń kompensacyjnych</b></div><p>W BPMN sagę modeluje się zadaniami z dołączonymi zdarzeniami brzegowymi kompensacji i zdarzeniem rzucającym kompensację. Silnik pamięta, które zadania się zakończyły, i uruchamia ich handlery. W Temporalu tę samą pamięć daje zwykła lista w obiekcie <code>Saga</code>, a kolejność i warunki kompensacji to po prostu kod.</p></aside>
"""),
("Anulowanie i sprzątanie", r"""
<p>Workflow można zatrzymać z zewnątrz na dwa sposoby. Anulowanie (<code>cancel</code>) to prośba: workflow dostaje <code>CanceledFailure</code> w miejscu, gdzie akurat czeka, i może zareagować. Przerwanie (<code>terminate</code>) kończy wykonanie natychmiast, bez udziału kodu.</p>
""" + code('text', C['CANCEL_RUN']) + r"""
<p>Workflow czekał na timer przed rezerwacją samochodu, gdy przyszła prośba o anulowanie. Timer został anulowany, <code>Workflow.sleep</code> rzucił <code>CanceledFailure</code>, a blok <code>catch</code> uruchomił kompensacje. Kluczowe jest to, że kompensacje działały w <code>Workflow.newDetachedCancellationScope</code>. Zwykły kod po anulowaniu workflow jest anulowany razem z nim, więc aktywności <code>cancelHotel</code> i <code>cancelFlight</code> uruchomione bez odłączonego zakresu też zostałyby od razu anulowane.</p>
<table>
<thead><tr><th></th><th><code>cancel</code></th><th><code>terminate</code></th></tr></thead>
<tbody>
<tr><td>Kod workflow się dowiaduje</td><td>Tak, przez <code>CanceledFailure</code></td><td>Nie</td></tr>
<tr><td>Może posprzątać</td><td>Tak, w odłączonym zakresie</td><td>Nie</td></tr>
<tr><td>Stan końcowy</td><td><em>Canceled</em> (albo inny, jeśli workflow tak zdecyduje)</td><td><em>Terminated</em></td></tr>
<tr><td>Kiedy</td><td>Zwykłe wycofanie procesu przez użytkownika lub system</td><td>Ostateczność: zawieszony workflow, błędne wdrożenie, porządki</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Domyślnie anuluj, przerywaj tylko w ostateczności</b></div><p>Przerwanie zostawia zewnętrzne systemy w takim stanie, w jakim je zastało: z rezerwacjami, blokadami i otwartymi zadaniami. Anulowanie daje workflow szansę, żeby je posprzątać. Narzędzia operacyjne i skrypty powinny domyślnie używać anulowania.</p></aside>
"""),
("Reset po poprawce", r"""
<p>Czasem workflow zakończy się błędem z powodu usterki, którą da się naprawić: zbyt restrykcyjnej walidacji, złej konfiguracji, błędu w aktywności. Po wdrożeniu poprawki nie trzeba uruchamiać procesu od nowa z ręcznie odtworzonymi danymi. Wystarczy reset: serwer tworzy nowy przebieg z historią skopiowaną do wskazanego miejsca i kontynuuje od niego z aktualnym kodem.</p>
""" + code('text', C['RESET_RUN']) + r"""
<ol>
<li>Pierwszy przebieg zakończył się błędem, bo aktywność hotelowa przyjmowała najwyżej 14 nocy. Saga odwołała lot.</li>
<li>Po poprawce aktywności wykonaliśmy reset do pierwszego zadania workflow z podanym powodem.</li>
<li>Serwer utworzył nowy przebieg. Skopiował historię do zdarzenia 3, a w miejscu zdarzenia 4 zapisał nieudane zadanie z przyczyną <code>RESET_WORKFLOW</code> i odnośnikiem do starego przebiegu.</li>
<li>Nowy przebieg wykonał wszystko od początku z poprawionym kodem i zakończył się sukcesem. Stary przebieg został w historii w stanie <em>Failed</em>.</li>
</ol>
<table>
<thead><tr><th><code>--type</code></th><th>Dokąd cofa</th></tr></thead>
<tbody>
<tr><td><code>FirstWorkflowTask</code></td><td>Do pierwszego zadania workflow, czyli prawie od początku, z tymi samymi danymi wejściowymi</td></tr>
<tr><td><code>LastWorkflowTask</code></td><td>Do ostatniego zakończonego zadania workflow</td></tr>
<tr><td><code>LastContinuedAsNew</code></td><td>Do początku ostatniego przebiegu po continue-as-new</td></tr>
<tr><td><code>--event-id N</code></td><td>Do konkretnego zdarzenia zakończenia zadania workflow</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Reset powtarza efekty uboczne</b></div><p>Aktywności po punkcie resetu wykonają się jeszcze raz. W naszym przykładzie lot został zarezerwowany drugi raz, co było poprawne, bo pierwsza rezerwacja została odwołana przez sagę. W ogólnym przypadku przed resetem sprawdź, które aktywności się powtórzą i czy są idempotentne. Reset działa też dla wielu wykonań naraz: <code>temporal workflow reset</code> zamiast <code>-w</code> przyjmuje zapytanie <code>--query</code>.</p></aside>
"""),
("Strategie obsługi błędów", r"""
<p>Na koniec ścieżki zestawienie możliwych reakcji na błąd, od najbliższej źródła do najdalszej. Dobra obsługa błędów zwykle łączy kilka z nich.</p>
<table>
<thead><tr><th>Strategia</th><th>Gdzie</th><th>Kiedy</th></tr></thead>
<tbody>
<tr><td>Ponowienie aktywności</td><td>Polityka ponowień aktywności (moduł 6)</td><td>Błędy przejściowe: sieć, przeciążenie, chwilowa niedostępność</td></tr>
<tr><td>Błąd nieponawialny i inna ścieżka</td><td><code>catch (ActivityFailure)</code> w workflow</td><td>Odmowa biznesowa, po której jest alternatywa: inna karta, inny dostawca</td></tr>
<tr><td>Kompensacja</td><td>Saga w workflow</td><td>Częściowo wykonana operacja w wielu systemach</td></tr>
<tr><td>Czekanie na człowieka</td><td>Sygnał lub update z decyzją (moduł 7)</td><td>Błąd wymaga oceny: ponów, pomiń, anuluj</td></tr>
<tr><td>Zakończenie błędem</td><td><code>ApplicationFailure</code></td><td>Proces nie może się udać i to jest jego właściwy wynik</td></tr>
<tr><td>Poprawka i kontynuacja</td><td>Zadanie workflow ponawiane do wdrożenia poprawki, reset</td><td>Błąd w kodzie</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Incydent, błąd BPMN i eskalacja w jednym języku</b></div><p>W Camundzie te strategie mają różne mechanizmy: ponowienia jobów i incydenty, zdarzenia błędu BPMN, kompensacje, zadania dla operatora w Cockpicie lub Operate. W Temporalu wszystkie wyraża się tym samym kodem: pętlą, wyjątkiem, listą kompensacji, sygnałem. Za to nie ma gotowego widoku incydentów; jego rolę pełnią Web UI, wyszukiwanie po stanach i metryki (moduł 19).</p></aside>
"""),
],
quiz=[
("Jaki wyjątek dostaje klient, gdy workflow zakończy się błędem?", ["ActivityFailure", "WorkflowFailedException z przyczyną w łańcuchu", "RuntimeException", "TimeoutException"], 1, "Przyczyną było ApplicationFailure typu InvalidInvoice."),
("Co się dzieje, gdy kod workflow rzuci NullPointerException przy domyślnej konfiguracji?", ["Workflow kończy się stanem Failed", "Zadanie workflow jest ponawiane, a workflow zostaje Running", "Workflow jest anulowany", "Serwer go przerywa"], 1, "Chyba że NPE jest na liście setFailWorkflowExceptionTypes."),
("W jakiej kolejności saga wykonała kompensacje?", ["W kolejności rezerwacji", "W odwrotnej kolejności: najpierw hotel, potem lot", "Losowo", "Równolegle"], 1, "Równoległość włącza setParallelCompensation(true)."),
("Dlaczego kompensacje uruchamia się w newDetachedCancellationScope?", ["Dla wydajności", "Bo po anulowaniu workflow zwykły kod jest anulowany razem z nim", "Bo tak wymaga Saga", "Żeby działały na innym workerze"], 1, "Bez odłączonego zakresu kompensacje zostałyby od razu anulowane."),
("Czym różni się cancel od terminate?", ["Niczym", "Cancel daje workflow szansę na reakcję, terminate kończy bez udziału kodu", "Terminate jest wolniejszy", "Cancel usuwa historię"], 1, "Domyślnie należy anulować."),
("Co robi reset workflow?", ["Usuwa workflow", "Tworzy nowy przebieg z historią do wskazanego miejsca i kontynuuje z aktualnym kodem", "Restartuje serwer", "Cofa zmiany w zewnętrznych systemach"], 1, "Stary przebieg zostaje w stanie Failed."),
("Na co uważać przy resecie?", ["Na nic", "Aktywności po punkcie resetu wykonają się ponownie", "Reset gubi dane wejściowe", "Reset działa tylko na zakończonych workflow"], 1, "Muszą więc być idempotentne."),
],
)
