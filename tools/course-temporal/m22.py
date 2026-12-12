M = dict(
n=22, t="Lekcje z praktyki", short="Lekcje z praktyki", track="Na koniec",
intro="Podsumowanie kursu z perspektywy projektu: błędy, których skutki widzieliśmy w eksperymentach, wzorce, które raz za razem upraszczały pracę, lista kontrolna przed pierwszym wdrożeniem produkcyjnym i pytania kontrolne z całego kursu z odesłaniem do modułów. Każdy punkt opiera się na czymś, co sprawdziliśmy na serwerze 1.32.3 i Java SDK 1.42.0, a nie na ogólnych radach.",
lessons=[
("Typowe błędy", r"""
<p>Większość problemów z Temporalem nie bierze się z błędów serwera, tylko z kodu workflow napisanego tak, jakby był zwykłym kodem. Tabela zbiera błędy, które w kursie odtworzyliśmy na działającym systemie, razem z dokładnym objawem, po którym można je rozpoznać.</p>
<table>
<thead><tr><th>Błąd</th><th>Co się dzieje</th><th>Jak go uniknąć</th></tr></thead>
<tbody>
<tr><td>Losowość lub zegar systemowy w workflow</td><td><code>UUID.randomUUID()</code> dawało inną wartość przy odtwarzaniu, bez żadnego błędu; workflow działał dalej na innych danych</td><td><code>Workflow.randomUUID()</code>, <code>Workflow.currentTimeMillis()</code>, wszystko inne w aktywności (moduł 5)</td></tr>
<tr><td>Zmiana kolejności kroków bez wersjonowania</td><td>Wstawiona aktywność dała <code>NonDeterministicException</code> [TMPRL1100] w trwających wykonaniach</td><td><code>Workflow.getVersion</code> albo Worker Versioning (moduły 5 i 11)</td></tr>
<tr><td><code>Thread.sleep</code> w workflow</td><td><code>PotentialDeadlockException</code> [TMPRL1101] i ponawiane zadanie workflow</td><td><code>Workflow.sleep</code> (moduł 5)</td></tr>
<tr><td>Stub aktywności bez timeoutu</td><td><code>IllegalArgumentException</code> w zadaniu workflow; workflow wisi w stanie Running i jest ponawiany</td><td>Zawsze <code>startToCloseTimeout</code> lub <code>scheduleToCloseTimeout</code> (moduł 4)</td></tr>
<tr><td>Brak limitu ponowień tam, gdzie błąd jest trwały</td><td>Domyślna polityka ponawia bez końca co 100 sekund</td><td><code>setDoNotRetry</code>, nieponawialne <code>ApplicationFailure</code> albo limit prób (moduł 6)</td></tr>
<tr><td>Nieskończony workflow bez Continue-As-New</td><td>Od 4096 zdarzeń serwer sugeruje nowy przebieg, przy 51 200 kończy wykonanie</td><td><code>Workflow.continueAsNew</code>, sprawdzanie <code>isContinueAsNewSuggested</code> (moduł 9)</td></tr>
<tr><td>Duże dane w argumentach i wynikach</td><td>SDK odrzuca ładunek powyżej 2 MB [TMPRL1103], a historia rośnie z każdym krokiem</td><td>W historii identyfikatory, dokumenty w magazynie aplikacji (moduł 9)</td></tr>
<tr><td>Kodek tylko na części workerów</td><td>Worker bez kodeka nie odczytał danych i ponawiał zadanie workflow bez końca</td><td>Ten sam konwerter danych w każdym kliencie i workerze (moduł 16)</td></tr>
<tr><td>Typ prosty <code>int</code> w interfejsie aktywności</td><td>„Method probe produced no result” przy rejestracji</td><td>Typy obiektowe, na przykład <code>Integer</code> (moduł 15)</td></tr>
<tr><td>Auto-discovery w Spring Boot bez <code>register-activity-beans</code></td><td>Aktywności nie zarejestrowane, zadania czekały w stanie Scheduled bez błędu</td><td>Jawna rejestracja beanów aktywności (moduł 13)</td></tr>
<tr><td>Zbyt mała liczba shardów</td><td>Liczby nie da się zmienić po inicjalizacji klastra</td><td>Wartość z zapasem przed pierwszym startem (moduł 18)</td></tr>
<tr><td>Aktywności bez idempotencji</td><td><code>shutdownNow()</code> i każda awaria w trakcie kończą się ponowną próbą od początku</td><td>Klucz idempotencji w wywołaniu usługi (moduły 6 i 19)</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Najgroźniejsze błędy nie rzucają wyjątków</b></div><p>Niedeterminizm z <code>UUID.randomUUID()</code>, niezarejestrowane aktywności w Spring Boot i workflow czekający na sygnał, który nigdy nie przyjdzie, nie dają żadnego błędu. Widać je tylko w historii, w metrykach schedule-to-start i w liczbie workflow w stanie Running, dlatego te trzy rzeczy warto obserwować od pierwszego dnia.</p></aside>
"""),
("Wzorce, które działają", r"""
<p>Po drugiej stronie są decyzje, które w kursie raz za razem upraszczały pracę. Większość z nich wynika z jednej zasady: workflow koordynuje, aktywności działają.</p>
<ol>
<li><strong>Cienki workflow, grube aktywności.</strong> Workflow zawiera tylko decyzje, czekanie i kolejność. Wszystko, co dotyka sieci, plików, zegara albo losowości, jest w aktywnościach, które można ponawiać i testować osobno.</li>
<li><strong>Idempotencja w każdej aktywności.</strong> Aktywność może wykonać się więcej niż raz: po przekroczeniu timeoutu, po awarii workera, po twardym zatrzymaniu. Identyfikator workflow i aktywności to gotowy klucz idempotencji dla wywoływanej usługi.</li>
<li><strong>Identyfikator workflow z dziedziny.</strong> Numer zamówienia czy identyfikator instancji procesu jako identyfikator workflow daje deduplikację startów za darmo, co wykorzystał most z Flowable w module 21.</li>
<li><strong>Sygnały i aktualizacje zamiast odpytywania.</strong> Workflow czeka na zdarzenie z zewnątrz, zamiast budzić się timerem i sprawdzać. To tańsze w Temporal Cloud i prostsze w kodzie.</li>
<li><strong>Test odtwarzania w potoku.</strong> Historie z produkcji zapisane jako pliki JSON i <code>WorkflowReplayer</code> w testach wyłapują niedeterministyczne zmiany przed wdrożeniem, jak w module 12.</li>
<li><strong>Atrybuty wyszukiwania jako widok biznesowy.</strong> Status, klient i kwota w atrybutach pozwalają odpowiedzieć na pytania biznesu zapytaniem widoczności, bez budowania osobnej bazy raportowej.</li>
<li><strong>Jedna przestrzeń nazw na aplikację i środowisko.</strong> Limity, retencja, uprawnienia i koszty rozdzielają się wtedy naturalnie.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Wspólne z innymi silnikami</b></div><p>Idempotencja kroków, identyfikator biznesowy i testy każdej ścieżki to te same wzorce, które zamykały kursy Camundy i Flowable. Specyficzne dla Temporala są tylko determinizm kodu workflow i test odtwarzania, bo w silniku BPMN odpowiednikiem kodu workflow jest diagram, którego nie trzeba odtwarzać.</p></aside>
"""),
("Lista kontrolna przed produkcją", r"""
<p>Lista zbiera ustawienia i decyzje z modułów 11 do 20. Przejdź ją przed pierwszym wdrożeniem i po każdej większej zmianie. Każdy punkt to pytanie, na które powinna istnieć konkretna odpowiedź, a nie „domyślnie”.</p>
<table>
<thead><tr><th>Obszar</th><th>Co sprawdzić</th><th>Moduł</th></tr></thead>
<tbody>
<tr><td>Wersjonowanie</td><td>Wybrana strategia: <code>getVersion</code> czy Worker Versioning; zespół wie, kiedy usunąć stare gałęzie</td><td>11</td></tr>
<tr><td>Testy</td><td>Testy z pomijaniem czasu dla każdej ścieżki, test odtwarzania historii z produkcji w potoku</td><td>12</td></tr>
<tr><td>Timeouty i ponowienia</td><td>Każda aktywność ma świadomie dobrany timeout, politykę ponowień i listę błędów nieponawialnych</td><td>6, 10</td></tr>
<tr><td>Rozmiar historii</td><td>Workflow długowieczne mają Continue-As-New, ładunki są małe</td><td>9</td></tr>
<tr><td>Dane wrażliwe</td><td>Kodek szyfrujący we wszystkich klientach i workerach, serwer kodeka dla Web UI i CLI, atrybuty wyszukiwania bez danych osobowych</td><td>16</td></tr>
<tr><td>Serwer</td><td>Liczba shardów, baza i widoczność, co najmniej dwie kopie każdej usługi, przećwiczona aktualizacja z wycofaniem</td><td>18</td></tr>
<tr><td>Workery</td><td>Co najmniej dwa na kolejkę, autoskalowanie pollerów, łagodne zatrzymanie dłuższe niż typowa aktywność</td><td>19</td></tr>
<tr><td>Metryki i alarmy</td><td>Schedule-to-start, wolne sloty, <code>RESOURCE_EXHAUSTED</code>, liczba workflow w stanie Running i z błędami zadań</td><td>19, 20</td></tr>
<tr><td>Przestrzenie nazw</td><td>Retencja uzgodniona z zespołem i działem prawnym, limity tempa dopasowane do ruchu</td><td>20</td></tr>
<tr><td>Bezpieczeństwo</td><td>mTLS na frontendzie i między usługami, autoryzacja zamiast <code>noopAuthorizer</code>, albo Temporal Cloud z kluczami API</td><td>20</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Lista nie zastępuje próby</b></div><p>Najcenniejszy test przed produkcją to próba na kopii środowiska: zabicie workera w trakcie aktywności, restart usługi history, wdrożenie nowej wersji kodu przy trwających wykonaniach i aktualizacja serwera o jedną wersję. W kursie zrobiliśmy każdą z tych prób i każda pokazała coś, czego nie było w dokumentacji: wyścig przy starcie usług, opóźnienie kolejki sticky, ponowienia po twardym zatrzymaniu.</p></aside>
"""),
("Pytania kontrolne", r"""
<p>Pytania obejmują cały kurs. Spróbuj odpowiedzieć własnymi słowami, zanim spojrzysz na krótką odpowiedź. Jeśli odpowiedź nie jest oczywista, wróć do wskazanego modułu.</p>
<table>
<thead><tr><th>Pytanie</th><th>Krótka odpowiedź</th><th>Moduł</th></tr></thead>
<tbody>
<tr><td>Kto wykonuje kod workflow i aktywności?</td><td>Twoje workery; serwer przechowuje historię i kolejki</td><td>2</td></tr>
<tr><td>Jak workflow odzyskuje stan po restarcie workera?</td><td>Odtwarza kod od początku na podstawie historii zdarzeń</td><td>5</td></tr>
<tr><td>Czy nieudane próby aktywności są w historii?</td><td>Nie; jest jedno <code>ActivityTaskStarted</code> z numerem próby i ostatnim błędem</td><td>6</td></tr>
<tr><td>Czym różni się sygnał od aktualizacji?</td><td>Aktualizacja zwraca wynik i może być odrzucona przez walidator bez śladu w historii</td><td>7</td></tr>
<tr><td>Co się dzieje z dzieckiem po zakończeniu rodzica?</td><td>Domyślnie <code>TERMINATE</code>; z <code>ABANDON</code> żyje dalej</td><td>9</td></tr>
<tr><td>Jak wycofać skutki kroków po błędzie?</td><td><code>Saga</code> z kompensacjami w odwrotnej kolejności</td><td>10</td></tr>
<tr><td>Co zwraca <code>getVersion</code> dla starego wykonania?</td><td><code>DEFAULT_VERSION</code>, czyli -1</td><td>11</td></tr>
<tr><td>Jak przetestować trzy dni czekania?</td><td>Środowisko testowe z pomijaniem czasu; w kursie trwało to 703 ms</td><td>12</td></tr>
<tr><td>Kiedy użyć Nexus zamiast workflow dziecka?</td><td>Gdy wywołanie przekracza granicę przestrzeni nazw lub zespołu</td><td>14</td></tr>
<tr><td>Dlaczego priorytety wyglądały losowo na domyślnym serwerze?</td><td>Kolejka ma cztery partycje i każda szereguje osobno</td><td>15</td></tr>
<tr><td>Czego nie szyfruje kodek?</td><td>Atrybutów wyszukiwania</td><td>16</td></tr>
<tr><td>Dlaczego agent AI w Temporalu nie powtarza wywołań modelu po awarii?</td><td>Wywołania modelu i narzędzi są aktywnościami, a ich wyniki są w historii</td><td>17</td></tr>
<tr><td>Co jest górną granicą liczby hostów history?</td><td>Liczba shardów</td><td>18</td></tr>
<tr><td>Co oznacza zero wolnych slotów i zero pollerów?</td><td>Worker jest nasycony i przestał pobierać zadania</td><td>19</td></tr>
<tr><td>Co liczy się jako akcja w Temporal Cloud?</td><td>Start, każda próba aktywności, timer, sygnał, zapytanie, aktualizacja</td><td>20</td></tr>
<tr><td>Jak w Temporalu zbudować zadanie użytkownika?</td><td>Oczekiwanie na aktualizację z walidatorem i atrybut wyszukiwania jako lista zadań</td><td>21</td></tr>
</tbody>
</table>
<p>To koniec kursu. Najlepszym następnym krokiem jest mały, ale prawdziwy proces z własnej pracy, napisany jako workflow od pierwszego testu po wdrożenie na kopii produkcji, z listą kontrolną z poprzedniej lekcji. Dokumentacja Temporala, forum społeczności i kod źródłowy serwera oraz SDK na GitHubie odpowiedzą na resztę pytań, a porównanie z silnikami BPMN jest w kursach Camundy 7, Camundy 8 i Flowable na tej stronie.</p>
"""),
],
quiz=[
("Co się stało, gdy workflow użył UUID.randomUUID()?", ["NonDeterministicException", "Inna wartość przy odtwarzaniu, bez żadnego błędu", "Workflow się nie uruchomił", "Serwer odrzucił zadanie"], 1, "Dlatego ten błąd jest groźny: nic go nie zgłasza."),
("Jak domyślnie ponawiana jest aktywność?", ["3 razy", "Bez limitu prób, z odstępem rosnącym do 100 s", "Wcale", "Raz po minucie"], 1, "Trwałe błędy trzeba oznaczyć jako nieponawialne."),
("Od ilu zdarzeń serwer sugeruje Continue-As-New?", ["1000", "4096", "51 200", "10 000"], 1, "Przy 51 200 zdarzeniach serwer kończy wykonanie."),
("Co jest gotowym kluczem idempotencji dla aktywności?", ["Czas startu", "Identyfikator workflow i aktywności", "Nazwa kolejki", "Numer próby"], 1, "Pozwala usłudze rozpoznać powtórzone wywołanie."),
("Czego nie szyfruje kodek z modułu 16?", ["Argumentów", "Atrybutów wyszukiwania", "Wyników", "Memo"], 1, "Dlatego w atrybutach nie powinno być danych osobowych."),
("Co jest najcenniejszym testem przed produkcją według tej lekcji?", ["Liczba testów jednostkowych", "Próba awarii i wdrożenia na kopii środowiska", "Przegląd kodu", "Przejście listy kontrolnej"], 1, "Każda taka próba w kursie pokazała coś nowego."),
],
)
