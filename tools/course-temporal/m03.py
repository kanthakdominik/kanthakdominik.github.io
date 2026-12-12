import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm03_code.py'))
code = C['code']

M = dict(
n=3, t="Uruchomienie", short="Uruchomienie", track="Podstawy",
intro="Jak uruchomić Temporal lokalnie: serwer deweloperski z CLI, serwer z PostgreSQL w Docker Compose, Web UI, pierwszy projekt w czystej Javie i ten sam projekt w Spring Boot 4. Wszystkie pliki i polecenia zostały sprawdzone na serwerze 1.32.3.",
lessons=[
("Sposoby uruchomienia", r"""
<p>Serwer Temporal można uruchomić na kilka sposobów, od pojedynczego polecenia na laptopie po klaster na Kubernetesie. Kod workflow i workerów jest za każdym razem ten sam; zmienia się tylko adres serwera i trwałość danych.</p>
<table>
<thead><tr><th>Sposób</th><th>Do czego</th><th>Dane</th></tr></thead>
<tbody>
<tr><td><code>temporal server start-dev</code></td><td>Praca lokalna, testy ręczne, nauka</td><td>W pamięci albo w pliku SQLite</td></tr>
<tr><td>Docker Compose z PostgreSQL</td><td>Środowisko zbliżone do produkcji na jednej maszynie</td><td>PostgreSQL w wolumenie</td></tr>
<tr><td>Helm na Kubernetesie</td><td>Produkcja we własnej infrastrukturze (moduł 18)</td><td>Zewnętrzna baza</td></tr>
<tr><td>Temporal Cloud</td><td>Produkcja bez utrzymywania serwera (moduł 20)</td><td>U dostawcy</td></tr>
</tbody>
</table>
<p>W tym kursie większość przykładów działa na serwerze deweloperskim, bo startuje w sekundę i nie wymaga konfiguracji. Compose przydaje się, gdy chcesz zobaczyć prawdziwą bazę, sprawdzić zachowanie po restarcie albo przećwiczyć aktualizację schematu.</p>
"""),
("Serwer deweloperski", r"""
<p>CLI <code>temporal</code> to jeden plik wykonywalny, który zawiera narzędzie wiersza poleceń, kompletny serwer i Web UI. Polecenie <code>start-dev</code> uruchamia wszystkie usługi serwera w jednym procesie z bazą SQLite:</p>
""" + code('text', C['DEV']) + r"""
<table>
<thead><tr><th>Opcja</th><th>Co robi</th></tr></thead>
<tbody>
<tr><td><code>--db-filename</code></td><td>Zapisuje dane w pliku SQLite, więc przeżywają restart; bez niej wszystko jest w pamięci</td></tr>
<tr><td><code>--namespace</code></td><td>Tworzy przy starcie dodatkowe przestrzenie nazw (można powtórzyć)</td></tr>
<tr><td><code>--port</code>, <code>--ui-port</code></td><td>Zmienia port gRPC (domyślnie 7233) i port Web UI (domyślnie 8233)</td></tr>
<tr><td><code>--search-attribute</code></td><td>Rejestruje własne atrybuty wyszukiwania (moduł 16)</td></tr>
<tr><td><code>--headless</code></td><td>Uruchamia serwer bez Web UI</td></tr>
<tr><td><code>--ip</code></td><td>Adres, na którym serwer nasłuchuje; w Dockerze trzeba podać <code>0.0.0.0</code></td></tr>
</tbody>
</table>
<p>To samo CLI służy do rozmowy z każdym serwerem, nie tylko z deweloperskim. Domyślnie łączy się z <code>localhost:7233</code>; inny adres podaje się opcją <code>--address</code> albo zmienną <code>TEMPORAL_ADDRESS</code>.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Serwer deweloperski nie jest do produkcji</b></div><p>Jeden proces, jeden shard i SQLite wystarczą na laptopie, ale nie dają ani wydajności, ani odporności na awarię. Nawet z <code>--db-filename</code> to wciąż narzędzie do nauki i testów.</p></aside>
"""),
("Docker Compose z PostgreSQL", r"""
<p>Oficjalne repozytorium przykładów Compose Temporala w chwili pisania wciąż używało obrazu <code>auto-setup</code> w wersji 1.29.1, a dla serwera 1.32 takiego obrazu już nie ma. Poniższy plik składa środowisko z obrazów 1.32.3: PostgreSQL, jednorazowy kontener zakładający schematy, serwer, jednorazowy kontener rejestrujący przestrzeń nazw i Web UI.</p>
""" + code('yaml', C['COMPOSE']) + r"""
<p>Serwer wymaga pliku dynamicznej konfiguracji, czyli ustawień, które czyta ponownie w trakcie działania. Bez niego kończy pracę z błędem <code>stat /etc/temporal/config/dynamicconfig/docker.yaml: no such file or directory</code>. Na początek wystarczy krótki plik:</p>
""" + code('yaml', C['DYNCFG']) + r"""
<ol>
<li><b>Dwie bazy.</b> <code>temporal-sql-tool</code> tworzy bazę <code>temporal</code> dla stanu wykonań i <code>temporal_visibility</code> dla wyszukiwania, a potem dochodzi do najnowszej wersji schematu skryptami z obrazu admin-tools.</li>
<li><b>Konfiguracja przez zmienne.</b> Obraz serwera 1.32 ma wbudowany szablon konfiguracji, który czyta zmienne środowiskowe, takie jak <code>DB</code>, <code>POSTGRES_SEEDS</code> i <code>NUM_HISTORY_SHARDS</code> (domyślnie 4).</li>
<li><b>Kolejność.</b> Warunki <code>depends_on</code> pilnują, by serwer ruszył dopiero po schematach, a przestrzeń nazw i UI dopiero po zdrowym serwerze.</li>
</ol>
""" + code('text', C['COMPOSE_RUN']) + r"""
<p>Web UI tego środowiska działa na porcie 8080. Zamówienie, które czekało na trzydniowym timerze, przetrwało restart serwera, bo jego stan leży w PostgreSQL, a nie w pamięci procesu.</p>
"""),
("Web UI", r"""
<p>Web UI to podstawowe narzędzie do zaglądania w wykonania. Na serwerze deweloperskim jest pod adresem <code>http://localhost:8233</code>, w Compose pod <code>http://localhost:8080</code>. Najczęściej używane widoki:</p>
<table>
<thead><tr><th>Widok</th><th>Co pokazuje</th><th>Kiedy się przydaje</th></tr></thead>
<tbody>
<tr><td>Lista wykonań</td><td>Wykonania w przestrzeni nazw z filtrem po statusie, typie, czasie i atrybutach</td><td>„Które zamówienia z dzisiaj się nie udały?”</td></tr>
<tr><td>Historia wykonania</td><td>Wszystkie zdarzenia jako oś czasu, tabela albo surowy JSON, z argumentami i wynikami</td><td>Zrozumienie, co i kiedy się stało</td></tr>
<tr><td>Oczekujące aktywności</td><td>Aktywności w toku z numerem próby i ostatnim błędem</td><td>Szukanie, dlaczego wykonanie stoi</td></tr>
<tr><td>Stos wywołań</td><td>Miejsce w kodzie workflow, w którym wykonanie teraz czeka</td><td>Debugowanie długo czekających wykonań</td></tr>
<tr><td>Workery</td><td>Kto czyta z kolejki zadań i kiedy pytał ostatnio</td><td>Sprawdzenie, czy w ogóle jakiś worker działa</td></tr>
</tbody>
</table>
<p>Z Web UI można też wysłać sygnał, anulować albo zakończyć wykonanie i zresetować je do wcześniejszego punktu historii. Te same operacje ma CLI, które lepiej nadaje się do skryptów i operacji na wielu wykonaniach naraz (moduł 20).</p>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Cockpit i Operate bez diagramu</b></div><p>Web UI pełni rolę Cockpitu z Camundy 7 albo Operate z Camundy 8, ale zamiast tokena na diagramie pokazuje historię zdarzeń i stos wywołań kodu. Dla programisty to często więcej informacji, dla analityka mniej.</p></aside>
"""),
("Pierwszy projekt w Javie", r"""
<p>Do pracy z Temporalem w Javie wystarczy jedna zależność: <code>temporal-sdk</code>. Druga, <code>temporal-testing</code>, przyda się w module 12. SDK loguje przez SLF4J, więc warto dodać którąś implementację, żeby widzieć komunikaty workera:</p>
""" + code('xml', C['POM']) + r"""
<p>Najprostszy program łączy w sobie workera i klienta. W prawdziwym systemie to zwykle osobne procesy, ale do nauki jeden plik jest wygodniejszy:</p>
""" + code('java', C['MAIN']) + r"""
<ol>
<li><code>WorkflowServiceStubs</code> to połączenie gRPC z serwerem. <code>newLocalServiceStubs()</code> łączy się z <code>localhost:7233</code>.</li>
<li><code>WorkflowClient</code> to punkt wejścia do wszystkich operacji klienta w jednej przestrzeni nazw.</li>
<li><code>WorkerFactory</code> tworzy workery i zarządza ich wspólnymi zasobami, na przykład pamięcią podręczną wykonań. Dopiero <code>factory.start()</code> rozpoczyna pytanie o zadania.</li>
<li>Identyfikator workflow ustawiamy sami. Dzięki temu <code>order-1001</code> da się znaleźć w Web UI i CLI, a drugi start z tym samym identyfikatorem w trakcie wykonania kończy się wyjątkiem <code>WorkflowExecutionAlreadyStarted</code>.</li>
</ol>
"""),
("Spring Boot", r"""
<p>Temporal ma oficjalny starter Spring Boot. Sprawdziliśmy go w wersji 1.42.0 ze Spring Boot 4.0.10: aplikacja wystartowała, a workery zarejestrowały się same.</p>
""" + code('xml', C['BOOT_POM']) + code('yaml', C['BOOT_YAML']) + r"""
<p>Zamiast ręcznie rejestrować klasy, oznaczasz je adnotacjami. Implementacja aktywności jest zwykłym beanem Springa, więc może korzystać z repozytoriów, klientów HTTP i konfiguracji aplikacji. Implementacja workflow beanem nie jest, bo SDK tworzy jej nową instancję dla każdego wykonania.</p>
""" + code('java', C['BOOT_CODE']) + code('text', C['BOOT_LOG']) + r"""
<p>Przy pierwszej próbie trafiliśmy na pułapkę wartą zapamiętania. <code>CommandLineRunner</code> startował workflow i od razu czekał na jego wynik. Aplikacja się zawiesiła, a wykonanie stało na drugim zdarzeniu historii bez żadnego workera w kolejce. Starter uruchamia workery dopiero po zakończeniu startu aplikacji, czyli po wszystkich runnerach, więc runner czekał na workera, który czekał na runnera.</p>
""" + code('java', C['BOOT_TRAP']) + r"""
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Nie czekaj na wynik workflow w trakcie startu aplikacji</b></div><p>Start workflow w runnerze, w metodzie <code>@PostConstruct</code> albo w konstruktorze beana zawsze rób asynchronicznie przez <code>WorkflowClient.start</code>. Na wynik czekaj później, na przykład w obsłudze żądania HTTP.</p></aside>
<p>Moduł 13 wraca do startera szczegółowo: wiele kolejek i workerów, opcje workerów w konfiguracji, testy w kontekście Springa i metryki.</p>
"""),
],
quiz=[
("Co robi polecenie temporal server start-dev?", ["Instaluje Temporal na Kubernetesie", "Uruchamia cały serwer z Web UI w jednym procesie z bazą SQLite", "Łączy się z Temporal Cloud", "Tworzy projekt Java"], 1, "To narzędzie do pracy lokalnej, nie do produkcji."),
("Jak sprawić, by dane serwera deweloperskiego przetrwały restart?", ["Nie da się", "Opcją --db-filename", "Opcją --headless", "Zmienną TEMPORAL_ADDRESS"], 1, "Bez niej dane są w pamięci."),
("Po co w Compose kontener temporal-schema?", ["Uruchamia Web UI", "Tworzy bazy temporal i temporal_visibility i aktualizuje ich schematy, potem kończy pracę", "Rejestruje workery", "Robi kopię zapasową"], 1, "Serwer startuje dopiero po jego udanym zakończeniu."),
("Co się stało po restarcie serwera w Compose?", ["Czekające zamówienie zniknęło", "Zamówienie przetrwało z tą samą historią 17 zdarzeń", "Historia zaczęła się od nowa", "Serwer nie wystartował"], 1, "Stan leży w PostgreSQL."),
("Kiedy worker zaczyna pytać o zadania w czystej Javie?", ["Po newWorker", "Po factory.start()", "Po registerWorkflowImplementationTypes", "Od razu po utworzeniu klienta"], 1, "Wcześniej tylko konfigurujemy workera."),
("Dlaczego aplikacja Spring Boot zawiesiła się przy starcie?", ["Zła wersja startera", "Runner czekał na wynik workflow, a starter uruchamia workery dopiero po runnerach", "Brak przestrzeni nazw", "Zły port"], 1, "Rozwiązaniem jest WorkflowClient.start, który wraca od razu."),
("Czym w starterze Spring Boot jest implementacja aktywności?", ["Statyczną klasą", "Zwykłym beanem Springa oznaczonym @ActivityImpl", "Wątkiem", "Plikiem YAML"], 1, "Implementacja workflow nie jest beanem, bo powstaje nowa dla każdego wykonania."),
],
)
