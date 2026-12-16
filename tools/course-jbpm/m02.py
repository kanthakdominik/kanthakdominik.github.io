import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm02_code.py'))
code = C['code']

M = dict(
n=2, t="Architektura", short="Architektura", track="Podstawy",
intro="W Apache KIE nie ma serwera procesów, do którego wdraża się modele. Silnik jest biblioteką wkompilowaną w każdą usługę, a wszystko, czego potrzebuje produkcja, czyli trwałość, zdarzenia, timery i przegląd instancji, dokłada się jako dodatki albo osobne usługi wspierające. Ten moduł rozkłada usługę z poprzedniego modułu na części: pokazuje, co powstaje przy budowaniu, co ginie po restarcie, jakie dodatki są do wyboru i jak złożyć całość na dwa sposoby, rozproszony i kompaktowy. Oba sprawdziliśmy na działającej usłudze z PostgreSQL.",
lessons=[
("Silnik bez serwera", r"""
<p>W poprzednim module usługa zamówień wystartowała jako zwykła aplikacja Quarkus. W jej procesie Javy działa wszystko naraz: silnik jBPM, definicje trzech procesów, reguły Drools, wygenerowane REST API i obsługa zadań użytkownika. Nie ma osobnego serwera, z którym usługa by się łączyła, i nie ma bazy, dopóki jej sami nie dodamy.</p>
<p>Najprościej zobaczyć konsekwencję tego układu, uruchamiając proces i restartując usługę. Zamówienie trafia do podprocesu z zadaniem użytkownika „Verify order” i tam czeka:</p>
""" + code('text', C['RESTART']) + r"""
<p>Po restarcie nie ma ani instancji, ani zadania. Domyślnie jBPM w Apache KIE trzyma wszystko w pamięci, a w logu startu widać to wprost: <code>Initializing InMemoryUsertaskInstances</code>. Do nauki i testów to wygodne, bo usługa startuje w sekundę i nie potrzebuje niczego obok. Na produkcji trzeba dodać trwałość, czym zajmiemy się w module 13.</p>
<table>
<thead><tr><th></th><th>Camunda 7</th><th>Camunda 8</th><th>jBPM w Apache KIE</th></tr></thead>
<tbody>
<tr><td>Gdzie działa silnik</td><td>W aplikacji albo na wspólnym serwerze</td><td>W osobnym klastrze Zeebe</td><td>W każdej usłudze, jako biblioteka</td></tr>
<tr><td>Skąd silnik zna proces</td><td>Wdrożenie pliku BPMN do bazy</td><td>Wdrożenie pliku BPMN do klastra</td><td>Klasa wygenerowana przy budowaniu</td></tr>
<tr><td>Gdzie jest stan instancji</td><td>Relacyjna baza silnika</td><td>Partycje Zeebe na dyskach brokerów</td><td>Domyślnie pamięć, po dodaniu dodatku baza</td></tr>
<tr><td>Ile procesów w jednej usłudze</td><td>Dowolnie wiele</td><td>Nie dotyczy, klaster jest wspólny</td><td>Tyle, ile ma usługa w swoich źródłach</td></tr>
</tbody>
</table>
<p>Ostatni wiersz jest najważniejszy dla projektowania. W Apache KIE proces należy do usługi tak jak jej klasy. Jeśli w firmie jest dziesięć procesów, zwykle jest kilka usług, a każda ma własny silnik, własne procesy i własną bazę. Nie ma jednego miejsca, w którym widać wszystkie instancje, i właśnie tę lukę wypełniają usługi wspierające z lekcji 4.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Najbliżej jest Camunda 7 osadzona w Spring Boot</b></div><p>Camunda 7 uruchomiona jako starter Spring Boot też działa w procesie aplikacji. Różnica polega na tym, że Camunda 7 zawsze ma bazę i wczytuje pliki BPMN przy starcie, a Kogito zamienia je w kod przy budowaniu i bez dodatku niczego nie zapisuje.</p></aside>
"""),
("Co powstaje przy budowaniu", r"""
<p>Kluczem do architektury Apache KIE jest generator kodu, który działa w czasie budowania Mavena. Czyta pliki BPMN, DMN i DRL z <code>src/main/resources</code> i zamienia je w źródła Javy w <code>target/generated-sources/kogito</code>. W przykładowej usłudze powstało 58 plików. Najważniejszy z nich to klasa procesu:</p>
""" + code('java', C['PROCESS_CLASS']) + r"""
<p>Ten fragment pokazuje, że proces nie jest już interpretowanym dokumentem XML. Każdy węzeł staje się wywołaniem fabryki, a zadanie skryptowe „Dump order” staje się zwykłą lambdą Javy z rzutowaniem zmiennych na ich typy. Podobnie zadanie serwisowe dostaje własną klasę obsługi:</p>
""" + code('java', C['HANDLER']) + r"""
<ol>
<li><strong>Błędy wychodzą przy kompilacji.</strong> Literówka w skrypcie, zła nazwa metody w zadaniu serwisowym albo zmienna o złym typie zatrzymują build, bo wygenerowany kod się nie kompiluje. W silnikach, które czytają BPMN w trakcie działania, takie błędy wychodzą dopiero przy wykonaniu.</li>
<li><strong>Usługi wstrzykuje CDI.</strong> Klasa obsługi dostaje <code>CalculationService</code> przez <code>@Inject</code>, więc zadanie serwisowe wywołuje zwykły bean aplikacji, bez rejestrowania delegatów ani workerów.</li>
<li><strong>Proces jest beanem.</strong> <code>OrdersProcess</code> ma adnotację <code>@Named("demo.orders")</code> i można go wstrzyknąć do własnego kodu, żeby uruchamiać instancje bez REST.</li>
<li><strong>Szybki start.</strong> Ponieważ cała analiza modelu odbyła się przy budowaniu, start usługi nie parsuje XML. To również warunek kompilacji do natywnego obrazu GraalVM.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Nie edytuj wygenerowanego kodu</b></div><p>Pliki w <code>target/generated-sources</code> powstają od nowa przy każdym buildzie. Warto je czytać, gdy coś działa inaczej, niż się spodziewasz, ale zmiany wprowadza się w modelu BPMN, w konfiguracji albo we własnych klasach, które wygenerowany kod wywołuje.</p></aside>
"""),
("Dodatki", r"""
<p>Wszystko ponad samo wykonywanie procesów w pamięci dokłada się jako dodatki (add-ons). Dodatek to zależność Mavena, która przy budowaniu zmienia generowany kod albo rejestruje dodatkowe beany, a konfiguruje się go w <code>application.properties</code>. Lista dodatków dla Quarkusa w <code>kogito-bom</code> 10.2.0 jest długa; najważniejsze grupy wyglądają tak:</p>
<table>
<thead><tr><th>Grupa</th><th>Przykładowe artefakty</th><th>Co daje</th><th>Moduł</th></tr></thead>
<tbody>
<tr><td>Trwałość</td><td><code>kie-addons-quarkus-persistence-jdbc</code>, <code>-postgresql</code>, <code>-mongodb</code>, <code>-infinispan</code>, <code>-filesystem</code></td><td>Zapis stanu instancji poza pamięcią</td><td>13</td></tr>
<tr><td>Zdarzenia</td><td><code>kie-addons-quarkus-events-process</code>, <code>-messaging</code></td><td>Publikowanie zdarzeń procesu, wiadomości BPMN przez Kafkę</td><td>10, 14</td></tr>
<tr><td>Timery</td><td><code>kogito-addons-quarkus-jobs-management</code>, <code>-embedded-jobs</code></td><td>Trwałe timery w Jobs Service lub w samej usłudze</td><td>8, 14</td></tr>
<tr><td>Przegląd</td><td><code>kogito-addons-quarkus-data-index-postgresql</code> i pokrewne</td><td>Data Index wbudowany w usługę</td><td>14</td></tr>
<tr><td>Zarządzanie</td><td><code>kie-addons-quarkus-process-management</code>, <code>-process-svg</code>, <code>-source-files</code>, <code>-process-instance-migration</code></td><td>REST do administracji, obrazek procesu, migracja instancji</td><td>15, 16</td></tr>
<tr><td>Zadania</td><td><code>jbpm-addons-quarkus-usertask-storage-jpa</code>, <code>-task-notification</code>, <code>-mail</code></td><td>Trwałe zadania użytkownika, powiadomienia</td><td>7</td></tr>
<tr><td>Monitoring</td><td><code>kie-addons-quarkus-monitoring-prometheus</code></td><td>Metryki procesów i decyzji</td><td>18</td></tr>
</tbody>
</table>
<p>Nasza usługa ma już jeden dodatek, <code>kie-addons-quarkus-process-management</code>. Nie napisaliśmy ani linijki kodu, a usługa dostała REST do zaglądania w definicje i instancje:</p>
""" + code('text', C['MANAGEMENT']) + r"""
<p>Ostatnie wywołanie pokazuje instancję podprocesu zatrzymaną na zadaniu „Verify order”: węzeł jest aktywny, obsługuje go handler <code>Human Task</code>, a właścicielem jest <code>john</code>. Z tego samego API korzysta Management Console, a w module 15 użyjemy go do ponawiania i pomijania węzłów.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Dodatek może wymagać konfiguracji, żeby usługa w ogóle wystartowała</b></div><p>Część dodatków wciąga kolejne rozszerzenia Quarkusa. Po dodaniu Data Index usługa zatrzymała się przy starcie z komunikatem <code>'quarkus.oidc.auth-server-url' property must be configured</code>, bo razem z nim przyszło rozszerzenie OIDC. Pomogło <code>quarkus.oidc.enabled=false</code>; bezpieczeństwem zajmiemy się w module 19. Po każdym nowym dodatku warto przejrzeć listę „Installed features” w logu startu.</p></aside>
"""),
("Usługi wspierające", r"""
<p>Skoro każda usługa ma własny silnik i własny stan, potrzebne są miejsca, które zbierają informacje ze wszystkich usług. Apache KIE ma do tego trzy usługi wspierające, wydawane jako obrazy kontenerów w tej samej wersji co biblioteki:</p>
<table>
<thead><tr><th>Usługa</th><th>Rola</th><th>Obraz 10.2.0</th></tr></thead>
<tbody>
<tr><td>Data Index</td><td>Model do odczytu: buduje ze zdarzeń bazę instancji, węzłów, zmiennych i zadań wszystkich usług i udostępnia ją przez GraphQL</td><td><code>apache/incubator-kie-kogito-data-index-postgresql</code></td></tr>
<tr><td>Jobs Service</td><td>Trwałe timery: usługa zgłasza zadanie na określony czas, a Jobs Service wywołuje ją z powrotem, gdy czas nadejdzie</td><td><code>apache/incubator-kie-kogito-jobs-service-postgresql</code></td></tr>
<tr><td>Management Console</td><td>Interfejs w przeglądarce do przeglądania i naprawiania instancji; czyta z Data Index, działa przez REST zarządzania usług</td><td><code>apache/incubator-kie-kogito-management-console</code></td></tr>
</tbody>
</table>
<p>W układzie rozproszonym usługi procesowe publikują zdarzenia, a Data Index je konsumuje. Przykład, od którego zaczęliśmy, ma w konfiguracji gotowe kanały do Kafki:</p>
""" + code('properties', C['TOPICS']) + r"""
<p>Każda zmiana stanu instancji, zadania albo zmiennej staje się zdarzeniem w formacie CloudEvents na jednym z tych tematów. Data Index buduje z nich swój widok, więc jest zawsze trochę opóźniony względem silnika. Usługa procesowa pozostaje jedynym źródłem prawdy: Data Index służy do wyszukiwania i przeglądu, a nie do podejmowania decyzji w procesie.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Ten sam podział co w Camundzie 8</b></div><p>Data Index pełni rolę podobną do Operate i Tasklist czytających z Elasticsearch albo z bazy wypełnianej przez eksporter Zeebe: silnik zapisuje swój stan, a osobny model do odczytu służy ludziom i zapytaniom. W Camundzie 7 nie było tego podziału, bo Cockpit czytał bezpośrednio z bazy silnika.</p></aside>
"""),
("Układ kompaktowy", r"""
<p>Kafka i trzy osobne usługi to sporo infrastruktury dla jednej czy dwóch usług procesowych. Dlatego Apache KIE ma też układ kompaktowy (compact architecture): Data Index i Jobs Service działają jako dodatki wewnątrz usługi procesowej, a wszystko korzysta z jednej bazy PostgreSQL, bez zdarzeń między usługami. Przerobiliśmy na niego usługę zamówień, dodając do <code>pom.xml</code>:</p>
""" + code('xml', C['COMPACT_POM']) + r"""
<p>i konfigurację, w której adresy Jobs Service i Data Index wskazują na samą usługę:</p>
""" + code('properties', C['COMPACT_PROPS']) + r"""
<p>Przy pierwszym starcie Flyway założył schemat, a usługa od razu odpowiadała na zapytania GraphQL o instancje, które przed chwilą uruchomiliśmy przez REST:</p>
""" + code('text', C['COMPACT_RUN']) + r"""
<p>W bazie powstało 31 tabel w dwóch grupach. Silnik zapisuje stan instancji jako binarny blok w kolumnie <code>payload</code> tabeli <code>process_instances</code>, którego nie da się sensownie odpytywać SQL-em. Data Index trzyma te same informacje rozpisane na kolumny w tabelach <code>processes</code>, <code>nodes</code> czy <code>tasks</code>, i to z nich korzysta GraphQL.</p>
<p>Restart usługi pokazał, że trwałość działa, ale nie dla wszystkiego:</p>
""" + code('text', C['COMPACT_RESTART']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Instancja wróciła, zadanie z nowego API nie</b></div><p>Instancja procesu przetrwała restart, bo zapisuje ją dodatek JDBC. Zadania użytkownika w nowym API <code>/usertasks</code> mają jednak osobny magazyn, domyślnie w pamięci, więc po restarcie lista była pusta, choć Data Index wciąż pokazywał zadanie jako zarezerwowane przez <code>john</code>. Trwałe zadania wymagają osobnego dodatku <code>jbpm-addons-quarkus-usertask-storage-jpa</code>; wrócimy do tego w modułach 7 i 13.</p></aside>
<table>
<thead><tr><th></th><th>Układ rozproszony</th><th>Układ kompaktowy</th></tr></thead>
<tbody>
<tr><td>Data Index i Jobs Service</td><td>Osobne usługi z własnymi bazami</td><td>Dodatki wewnątrz usługi procesowej</td></tr>
<tr><td>Komunikacja</td><td>Zdarzenia przez Kafkę albo HTTP</td><td>Wywołania w tym samym procesie, jedna baza</td></tr>
<tr><td>Widok wielu usług</td><td>Jeden Data Index dla wszystkich</td><td>Każda usługa widzi tylko siebie</td></tr>
<tr><td>Kiedy wybrać</td><td>Wiele usług procesowych, wspólna konsola, istniejąca Kafka</td><td>Jedna lub kilka usług, prostota, mały zespół</td></tr>
</tbody>
</table>
"""),
],
quiz=[
("Co stało się z instancjami po restarcie usługi bez dodatku trwałości?", ["Wróciły z pliku na dysku", "Zniknęły, bo domyślnie wszystko jest w pamięci", "Zostały przeniesione do Data Index", "Usługa odmówiła startu"], 1, "Bez dodatku trwałości jBPM w Apache KIE trzyma stan w pamięci."),
("Czym staje się zadanie skryptowe po budowaniu?", ["Tekstem interpretowanym w trakcie działania", "Lambdą Javy w wygenerowanej klasie procesu", "Osobnym plikiem JavaScript", "Regułą Drools"], 1, "Skrypt trafia do kodu jako lambda, więc błąd w nim zatrzymuje kompilację."),
("Jak dodaje się do usługi trwałość, zdarzenia czy REST zarządzania?", ["Przez instalację wtyczki na serwerze", "Przez dodanie zależności Mavena (dodatku) i konfigurację", "Przez edycję wygenerowanego kodu", "Przez Business Central"], 1, "Dodatki to zależności, które zmieniają generowany kod i rejestrują beany."),
("Do czego służy Data Index?", ["Do wykonywania procesów", "Do przeglądu i wyszukiwania instancji i zadań, przez GraphQL", "Do przechowywania plików BPMN", "Do uruchamiania timerów"], 1, "To model do odczytu budowany ze zdarzeń; źródłem prawdy pozostaje usługa."),
("Co wyróżnia układ kompaktowy?", ["Brak bazy danych", "Data Index i Jobs Service jako dodatki w usłudze, jedna baza, bez zdarzeń między usługami", "Wymaga Kafki", "Działa tylko na Spring Boot"], 1, "Wszystko działa w jednej usłudze i jednym PostgreSQL."),
("Gdzie silnik zapisuje stan instancji przy dodatku JDBC?", ["W tabeli tasks", "Jako binarny blok w kolumnie payload tabeli process_instances", "W pliku JSON", "W Kafce"], 1, "Rozpisane kolumny są w tabelach Data Index, nie w tabeli silnika."),
("Czego nie przywrócił sam dodatek JDBC po restarcie?", ["Instancji procesu", "Zadań w nowym API /usertasks", "Definicji procesów", "Konfiguracji"], 1, "Zadania mają osobny magazyn, domyślnie w pamięci."),
],
)
