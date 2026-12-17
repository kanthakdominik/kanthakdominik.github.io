import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm21_code.py'))
code = C['code']

M = dict(
n=21, t="Lekcje z praktyki", short="Lekcje z praktyki", track="Produkcja i na koniec",
intro="Każdy moduł tego kursu powstał na działającym silniku i prawie każdy przyniósł zachowanie, którego nie było w dokumentacji albo które działało inaczej, niż sugeruje nazwa. Ten moduł zbiera je w jednym miejscu, pogrupowane według etapu pracy: modelowanie, dane i wykonanie, czas i komunikacja, zmiany i produkcja. Na koniec składamy z nich konfigurację startową usługi i listę kontrolną, a ostatnia lekcja podsumowuje cały kurs.",
lessons=[
("Pułapki modelowania", r"""
<p>Te problemy wychodzą przy budowaniu albo przy pierwszym uruchomieniu modelu. Większość z nich daje czytelny błąd, ale kilka przechodzi po cichu:</p>
<table>
<thead><tr><th>Co zrobiliśmy</th><th>Co się stało</th><th>Moduł</th></tr></thead>
<tbody>
<tr><td>Bramka XOR bez przepływu domyślnego, żaden warunek nie pasuje</td><td>400 „XOR split could not find at least one valid outgoing connection”, instancja zostaje na liście</td><td>6</td></tr>
<tr><td>Bramka złożona (complex)</td><td>Budowanie pada z „Split has no type”</td><td>6</td></tr>
<tr><td>Opis zadania z <code>#{employee}</code> wewnątrz tekstu</td><td>Generator robi z całości odwołanie do zmiennej, tekst ginie</td><td>7</td></tr>
<tr><td><code>skip</code> zadania bez <code>Skippable</code></td><td>Działa, proces idzie dalej z pustymi wynikami</td><td>7</td></tr>
<tr><td><code>timeDuration</code> równe „3 seconds”</td><td>500 „Error parsing time string”; pusta zmienna odpala timer od razu</td><td>8</td></tr>
<tr><td>Zmienna celu zdarzenia wiadomości oznaczona jako internal</td><td>Błąd kompilacji wygenerowanego kodu</td><td>10</td></tr>
<tr><td>Trzy zadania o tej samej nazwie</td><td>Kolizja wygenerowanych ścieżek REST, budowanie pada</td><td>20</td></tr>
<tr><td>Zmienna używana w mapowaniu bez deklaracji</td><td>Budowanie pada z <code>ClassNotFoundException: Double</code></td><td>20</td></tr>
<tr><td>Atrybuty <code>camunda:</code> w modelu</td><td><code>camunda:class</code> daje błąd budowania, <code>camunda:assignee</code> jest po cichu ignorowany</td><td>20</td></tr>
</tbody>
</table>
<p>Wspólny wniosek: generator kodu sprawdza strukturę modelu, ale nie treść wyrażeń i nie sens przydziałów. Warunek w JUEL przeszedł kompilację w module 20, a pusty przydział zadania nie dał nawet ostrzeżenia. Dlatego każdy model potrzebuje testu, który przejdzie przez każdą gałąź, tak jak w module 17.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Model buduje się, więc jeszcze nic nie wiadomo</b></div><p>Kompilacja BPMN do Javy łapie literówki w skryptach i brakujące zmienne, co jest dużą zaletą w porównaniu z silnikami interpretującymi model. Nie łapie wyrażeń w obcych językach, przydziałów ani zmiennych, które kiedyś wypełniał ktoś inny. Pierwsze uruchomienie każdej gałęzi musi się odbyć w teście, a nie u klienta.</p></aside>
"""),
("Pułapki danych i wykonania", r"""
<p>Ta grupa dotyczy tego, co dzieje się z instancjami i ich zmiennymi w czasie działania. Część z tych zachowań jest zamierzona, ale łatwo je przeoczyć:</p>
<table>
<thead><tr><th>Sytuacja</th><th>Zachowanie</th><th>Moduł</th></tr></thead>
<tbody>
<tr><td>Wyjątek w skrypcie przy starcie, domyślna konfiguracja</td><td>@Retry na wygenerowanym endpoincie: jedno żądanie, cztery instancje w błędzie</td><td>4</td></tr>
<tr><td>PATCH zmiennej wyjściowej</td><td>Ignorowany; PUT zastępuje cały model i zeruje pominięte pola</td><td>4</td></tr>
<tr><td>Zmiana zmiennej po aktywacji zadania</td><td>Zadanie zachowuje parametry i przydział z chwili aktywacji</td><td>4</td></tr>
<tr><td><code>businessKey</code> przy starcie</td><td>Zapisany, ale GET po kluczu nie działa; duplikat klucza daje 500</td><td>4, 13</td></tr>
<tr><td>Dwie repliki zmieniają tę samą instancję</td><td>Bez blokady optymistycznej zmiany giną po cichu</td><td>13</td></tr>
<tr><td>Zakończona instancja</td><td>Znika z tabeli stanu i z endpointów, historia tylko w Data Index</td><td>13, 14</td></tr>
<tr><td>Mutacja <code>ProcessInstanceUpdateVariables</code> z jedną zmienną</td><td>Zastępuje wszystkie zmienne, a Data Index dalej pokazuje stare wartości</td><td>14</td></tr>
<tr><td>Reguła Drools zmienia pole, które sama sprawdza</td><td>Pętla: 26 sekund i przepełnienie liczby całkowitej</td><td>12</td></tr>
<tr><td>Brak wejścia DMN albo zły typ</td><td>Brak wejścia daje 500, zły typ daje po cichu null</td><td>11</td></tr>
</tbody>
</table>
<div class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Ciche zachowania są groźniejsze od błędów</b></div><p>Błąd 500 z <code>failedNodeId</code> od razu widać w logu i w metrykach. Zgubiona aktualizacja, wartość null z DMN albo rozjazd między instancją a Data Index nie dają żadnego sygnału. Dla nich potrzebne są testy z asercjami na zmiennych i porównania między stanem instancji a historią.</p></div>
"""),
("Pułapki czasu, komunikacji i operacji", r"""
<p>Najdroższe problemy wychodzą dopiero po restarcie, przy awarii albo przy zmianie wersji. W kursie wywoływaliśmy je celowo:</p>
<table>
<thead><tr><th>Sytuacja</th><th>Zachowanie</th><th>Moduł</th></tr></thead>
<tbody>
<tr><td>Restart z samym <code>persistence-jdbc</code></td><td>Instancje wracają, timery giną i instancja czeka w nieskończoność; zadania znikają z nowego API</td><td>7, 8</td></tr>
<tr><td>Kalendarz biznesowy z cyklicznym timerem startowym</td><td>Pętla: 37 tysięcy instancji w 8 sekund</td><td>8</td></tr>
<tr><td>Błąd zadania po timerze z wbudowanymi jobami</td><td>Jedno ponowienie, potem instancja w błędzie, z której retrigger daje NPE</td><td>9</td></tr>
<tr><td>Zwykły JSON zamiast CloudEvent w Kafce</td><td>Kanał się zatrzymuje, kolejne wiadomości czekają; pomaga dead letter queue</td><td>10</td></tr>
<tr><td>Wiadomość bez korelacji</td><td>Trafia do wszystkich czekających instancji</td><td>10</td></tr>
<tr><td>Podniesienie <code>drools:version</code></td><td>Stare instancje znikają z API, choć leżą w bazie</td><td>16</td></tr>
<tr><td>Migracja w ramach tego samego identyfikatora</td><td>Odpowiedź o sukcesie bez żadnej zmiany</td><td>16</td></tr>
<tr><td>Dodatek z metrykami w usłudze z Quarkus REST</td><td>Kolizja z klasycznym RESTEasy, budowanie pada</td><td>18</td></tr>
<tr><td>Usługa za OIDC bez <code>kogito.security.auth.enabled</code></td><td>Zalogowany użytkownik działa w zadaniach jako ktokolwiek</td><td>19</td></tr>
</tbody>
</table>
<p>Te problemy łączy jedno: każdy z nich zależy od kombinacji dodatków. Trwałość bez dodatku jobów, jobsy bez Data Index, OIDC bez właściwości Kogito. Apache KIE składa się z klocków i nie ostrzega, gdy brakuje drugiej połowy pary. Konfigurację warto więc sprawdzić scenariuszem awarii: restart w trakcie timera, zatrzymana baza, dwie repliki, wiadomość w złym formacie.</p>
"""),
("Konfiguracja startowa i lista kontrolna", r"""
<p>Z ustawień, które w kursie okazały się potrzebne, można złożyć punkt wyjścia dla nowej usługi z procesami. Każda linia ma za sobą konkretny eksperyment:</p>
""" + code('properties', C['PROPS']) + r"""
<p>Do tego dochodzi zestaw dodatków, które razem dają spójną całość: trwałość JDBC, magazyn zadań JPA (moduł 7), wbudowane joby z JPA (moduł 8), Data Index w architekturze compact albo jako osobna usługa (moduł 14), zarządzanie procesami i obsługa wyjątków REST (moduł 4). Lista kontrolna przed pierwszym wdrożeniem:</p>
<ol>
<li><strong>Każda gałąź każdego procesu ma test.</strong> Kompilacja nie sprawdza wyrażeń ani przydziałów.</li>
<li><strong>Nazwy zadań i węzłów są stabilne.</strong> Zmiana identyfikatora węzła psuje czekające instancje, a nazwa zadania jest częścią REST.</li>
<li><strong>Trwałość obejmuje stan, zadania i timery.</strong> Sprawdzone restartem usługi w trakcie timera i przy otwartym zadaniu.</li>
<li><strong>Blokada optymistyczna jest włączona, jeśli działa więcej niż jedna replika.</strong></li>
<li><strong>Tożsamość pochodzi z tokenu.</strong> Sprawdzone tokenem użytkownika bez roli.</li>
<li><strong>Operacje administracyjne mają osobną rolę</strong>, a każde uprawnienie z metodami ma parę dla pozostałych metod.</li>
<li><strong>Metryki błędów mają alert</strong>, a wyjątki nie niosą zmiennych danych w komunikacie.</li>
<li><strong>Plan zmiany modelu jest gotowy przed pierwszą zmianą.</strong> Wiadomo, co się stanie z czekającymi instancjami i czy potrzebny jest plan migracji.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Więcej decyzji po Twojej stronie</b></div><p>W Camundzie 8 większość tych punktów załatwia platforma: wersje działają obok siebie, Operate pokazuje incydenty, Identity pilnuje dostępu. W Apache KIE dostajesz silnik w swojej usłudze i za każdy z tych punktów odpowiadasz sam. To cena za lekkość, licencję Apache 2.0 i procesy kompilowane razem z kodem.</p></aside>
"""),
("Podsumowanie kursu", r"""
<p>Kurs zaczął się od pytania, czym jest dziś jBPM, i od odpowiedzi, że to już nie serwer z Business Central, tylko silnik kompilowany do usług Quarkusa i Spring Boota w projekcie Apache KIE. Po drodze przeszliśmy całą drogę procesu:</p>
<table>
<thead><tr><th>Ścieżka</th><th>Moduły</th><th>Najważniejsze, czego się nauczyliśmy</th></tr></thead>
<tbody>
<tr><td>Podstawy</td><td>1–4</td><td>Proces staje się klasą Javy i REST API, zmienne są typowanym modelem</td></tr>
<tr><td>Modelowanie i wykonanie</td><td>5–10</td><td>Beany jako zadania, nowe API zadań, timery, błędy, kompensacja, CloudEvents w Kafce</td></tr>
<tr><td>Reguły i decyzje</td><td>11–12</td><td>DMN i Drools w tej samej usłudze co proces</td></tr>
<tr><td>Dane i operacje</td><td>13–15</td><td>Stan w PostgreSQL, historia w Data Index, operacje w konsoli</td></tr>
<tr><td>Zmiany i testy</td><td>16–17</td><td>Jedna definicja na identyfikator, migracja z planem, testy JUnit</td></tr>
<tr><td>Produkcja i na koniec</td><td>18–21</td><td>Obraz, metryki, logi, OIDC z tożsamością w zadaniach, porównanie i migracje</td></tr>
</tbody>
</table>
<p>Wszystkie wyniki w lekcjach pochodzą z uruchomień na Apache KIE 10.2.0 z Quarkusem 3.27.2. Projekt rozwija się szybko: wersja 10.3.0 ma usunąć ostatnie zależności niezgodne z polityką licencyjną Apache, co ma znaczenie dla wyjścia projektu z inkubatora. Przy kolejnych wersjach warto wrócić do tabel z pułapkami i sprawdzić, które z nich zostały naprawione.</p>
<p>Najlepszym źródłem do dalszej nauki są przykłady z repozytorium <code>incubator-kie-kogito-examples</code> na gałęzi odpowiadającej Twojej wersji. Każdy przykład to działający projekt z testami, a ich kod mówi o zachowaniu silnika więcej niż dokumentacja.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Sprawdzaj na silniku</b></div><p>Ten kurs powstał z zasady, że każde twierdzenie o silniku trzeba sprawdzić uruchomieniem. Prawie każdy moduł pokazał, że to było potrzebne. Zabierz tę zasadę do swojego projektu: zanim zaufasz opisowi zachowania Apache KIE, zbuduj mały proces, który je sprawdza.</p></aside>
"""),
],
quiz=[
("Czego nie sprawdza kompilacja BPMN do Javy?", ["Literówek w skryptach Java", "Wyrażeń w obcych językach i sensu przydziałów", "Brakujących zmiennych w skryptach", "Struktury bramek"], 1, "Warunek JUEL i camunda:assignee przeszły kompilację."),
("Co zrobił @Retry na wygenerowanym endpoincie przy wyjątku w skrypcie?", ["Nic", "Utworzył cztery instancje w błędzie z jednego żądania", "Naprawił błąd", "Zwrócił 400"], 1, "kogito.faultToleranceEnabled=false to usuwa."),
("Co dzieje się z timerami po restarcie przy samym persistence-jdbc?", ["Wracają", "Giną, a instancja czeka w nieskończoność", "Odpalają od razu", "Przenoszą się do Data Index"], 1, "Potrzebny jest dodatek wbudowanych jobów z JPA."),
("Co robi mutacja ProcessInstanceUpdateVariables z jedną zmienną?", ["Zmienia jedną zmienną", "Zastępuje wszystkie zmienne", "Nic", "Tworzy nową instancję"], 1, "Data Index dalej pokazuje stare wartości."),
("Co łączy pułapki operacyjne z modułu 21?", ["Błędy w Quarkusie", "Zależą od kombinacji dodatków, a silnik nie ostrzega o brakującej parze", "Dotyczą tylko Kafki", "Występują tylko w trybie dev"], 1, "Trwałość bez jobów, OIDC bez właściwości Kogito."),
("Dlaczego nazwy zadań powinny być stabilne?", ["Ze względów estetycznych", "Nazwa zadania jest częścią wygenerowanego REST, a identyfikator węzła trzyma czekające instancje", "Data Index ich wymaga", "Nie powinny"], 1, "Zmiana identyfikatora węzła dała 400 Unknown node id."),
("Jakie jest najlepsze źródło wiedzy o zachowaniu konkretnej wersji Apache KIE?", ["Stare artykuły o jBPM 7", "Przykłady z incubator-kie-kogito-examples na gałęzi tej wersji i własne eksperymenty", "Dokumentacja Camundy", "Forum Flowable"], 1, "Działający kod mówi więcej niż opis."),
],
)
