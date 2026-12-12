import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm13_code.py'))
code = C['code']

M = dict(
n=13, t="Spring Boot", short="Spring Boot", track="Zmiany i testy",
intro="W module 3 uruchomiliśmy najprostszą aplikację ze starterem Spring Boot. Teraz budujemy coś bliższego prawdziwemu serwisowi: dwa workery na dwóch kolejkach skonfigurowane w YAML, aktywności korzystające z wstrzykiwanych beanów, kontroler REST, który uruchamia workflow, wysyła sygnały i zadaje zapytania, testy w kontekście Springa z serwerem testowym oraz metryki w Prometheusie. Wszystko działało na Spring Boot 4.0.10 i starterze 1.42.0, a po drodze trafiliśmy na dwie pułapki rejestracji, które zatrzymują workflow bez żadnego błędu.",
lessons=[
("Co daje starter", r"""
<p>Starter <code>temporal-spring-boot-starter</code> robi za ciebie to, co w czystej Javie piszesz ręcznie: tworzy połączenie z serwerem, klienta, fabrykę workerów i same workery, rejestruje w nich implementacje i uruchamia je, gdy kontekst Springa jest gotowy. Do projektu z tego modułu potrzebne są poniższe zależności. Actuator i Prometheus są potrzebne tylko do metryk, a <code>temporal-testing</code> tylko do testów:</p>
""" + code('xml', C['POM']) + r"""
<p>Po starcie aplikacji w kontekście Springa są gotowe beany, które można wstrzykiwać w dowolne miejsce:</p>
<table>
<thead><tr><th>Bean</th><th>Do czego służy</th></tr></thead>
<tbody>
<tr><td><code>WorkflowServiceStubs</code></td><td>Połączenie gRPC z serwerem, wspólne dla wszystkich klientów</td></tr>
<tr><td><code>WorkflowClient</code></td><td>Uruchamianie workflow, sygnały, zapytania, update, anulowanie</td></tr>
<tr><td><code>ScheduleClient</code></td><td>Harmonogramy z modułu 8</td></tr>
<tr><td><code>ActivityClient</code>, <code>NexusClient</code></td><td>Samodzielne aktywności i operacje Nexus z modułów 14 i 15</td></tr>
<tr><td><code>WorkerFactory</code> i kolekcja <code>Worker</code></td><td>Workery utworzone z konfiguracji; zwykle nie trzeba ich dotykać</td></tr>
<tr><td><code>TestWorkflowEnvironment</code></td><td>Tylko gdy włączony jest serwer testowy, o czym w lekcji 6</td></tr>
</tbody>
</table>
<p>Połączenie konfiguruje się w <code>spring.temporal.connection</code>. Lokalnie wystarcza <code>target</code>, a dla Temporal Cloud albo serwera z TLS dochodzi klucz API lub certyfikaty mTLS. Właściwość <code>start-workers: false</code> przydaje się w aplikacji, która tylko uruchamia workflow, a workery działają w innym serwisie:</p>
""" + code('yaml', C['CONN_YAML']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Silnik w aplikacji czy obok niej</b></div><p>Starter Camundy 7 osadzał cały silnik w aplikacji Spring Boot: silnik, baza i kod procesu żyły w jednym procesie. Starter Temporala niczego nie osadza. Serwer działa osobno, a aplikacja Spring Boot jest tylko klientem i workerem, bardzo podobnie jak aplikacja ze starterem Camundy 8, która łączy się z zewnętrznym klastrem Zeebe i obsługuje joby.</p></aside>
"""),
("Workery w YAML", r"""
<p>W module 3 starter sam wymyślał workery: znajdował klasy z adnotacjami i dla każdej nazwy kolejki tworzył workera z domyślnymi ustawieniami. W prawdziwym serwisie chcesz mieć nad tym kontrolę, bo różne kolejki potrzebują różnych limitów. Zamówienia mogą obsługiwać wiele zadań naraz, a płatności powinny iść wolniej, żeby nie przekroczyć limitu zewnętrznej bramki. Lista <code>spring.temporal.workers</code> opisuje każdego workera osobno:</p>
""" + code('yaml', C['YAML']) + r"""
<p>Worker <code>orders-worker</code> obsługuje kolejkę <code>orders</code> i dostaje 50 miejsc na zadania workflow oraz 20 na aktywności. Worker <code>payments-worker</code> obsługuje kolejkę <code>payments</code>, wykonuje najwyżej 5 aktywności naraz, a cała kolejka jest ograniczona do 10 aktywności na sekundę. Starter potwierdza konfigurację w logu przy starcie:</p>
""" + code('text', C['START_LOG']) + r"""
<p>Czy limity z YAML naprawdę trafiły do workerów, najłatwiej sprawdzić w metrykach, które omówimy w lekcji 7. Liczba wolnych miejsc w spoczynku odpowiada dokładnie temu, co ustawiliśmy, a tam, gdzie niczego nie ustawiliśmy, zostaje domyślne 200:</p>
""" + code('text', C['SLOTS']) + r"""
<table>
<thead><tr><th>Właściwość workera</th><th>Znaczenie</th></tr></thead>
<tbody>
<tr><td><code>name</code>, <code>task-queue</code></td><td>Nazwa, po której wskazują go adnotacje, i kolejka, którą obsługuje</td></tr>
<tr><td><code>workflow-classes</code>, <code>activity-beans</code></td><td>Jawna lista klas workflow i nazw beanów aktywności, bez adnotacji</td></tr>
<tr><td><code>capacity.max-concurrent-*</code></td><td>Liczba zadań workflow, aktywności, aktywności lokalnych i zadań Nexus wykonywanych naraz</td></tr>
<tr><td><code>capacity.*-pollers-configuration</code></td><td>Liczba pollerów, także automatyczne skalowanie z modułu 19</td></tr>
<tr><td><code>rate-limits</code></td><td>Limit aktywności na sekundę dla jednego workera albo dla całej kolejki</td></tr>
<tr><td><code>deployment-properties</code></td><td>Worker Versioning z modułu 11: nazwa wdrożenia, wersja, domyślne zachowanie</td></tr>
<tr><td><code>virtual-threads</code></td><td>Wykonywanie zadań na wątkach wirtualnych Javy 21</td></tr>
</tbody>
</table>
"""),
("Rejestracja: adnotacje, nazwy beanów i pułapka", r"""
<p>Workflow i aktywności można przypisać do workerów na dwa sposoby, a w jednej aplikacji wolno je łączyć. Pierwszy to adnotacje z nazwą workera z YAML, znajdowane przez automatyczne wyszukiwanie. Drugi to jawna lista w YAML, w której aktywność wskazuje się nazwą beana. Implementacja workflow w naszym serwisie korzysta z adnotacji i wysyła płatność na drugą kolejkę:</p>
""" + code('java', C['WF']) + code('java', C['ACTS']) + r"""
<p>Wysyłka ma adnotację <code>@ActivityImpl(workers = "orders-worker")</code> i jest znajdowana automatycznie. Płatności nie mają żadnej adnotacji Temporala: to zwykły bean o nazwie <code>paymentActivities</code>, który worker płatności dostaje, bo jest wpisany w jego <code>activity-beans</code>. Zamiast <code>workers</code> adnotacje przyjmują też <code>taskQueues</code>, jak w module 3, ale wtedy starter tworzy workera z domyślnymi ustawieniami, a nie tego z YAML.</p>
<p>Pierwsza wersja konfiguracji nie miała linii <code>register-activity-beans: true</code>. Aplikacja wystartowała bez ostrzeżeń, płatność się wykonała, a zamówienie utknęło:</p>
""" + code('yaml', C['TRAP_YAML']) + code('text', C['TRAP_OUT']) + r"""
<p>W logu startowym brakowało linii „Registering auto-discovered activity bean 'shippingActivitiesImpl'”. Właściwość <code>workflow-packages</code> mówi tylko, gdzie szukać klas workflow. Beany aktywności z adnotacją <code>@ActivityImpl</code> są rejestrowane dopiero po włączeniu <code>register-activity-beans</code>. Starsza właściwość <code>packages</code> z modułu 3 robiła obie rzeczy naraz i dlatego jest oznaczona jako przestarzała, z uzasadnieniem, że jej znaczenie wobec beanów aktywności jest niejasne. Po dodaniu linii i restarcie aplikacji zaplanowana aktywność <code>Ship</code> od razu trafiła do nowego workera, a zamówienie 3001 zakończyło się wynikiem <code>"acme/pay-3001/200, parcel-3001"</code>.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Brakujący worker nie jest błędem</b></div><p>Z punktu widzenia serwera aktywność bez workera to zadanie czekające w kolejce, na które jeszcze nikt nie przyszedł. Nie ma wyjątku ani incydentu, a domyślnie nie ma też limitu czasu oczekiwania. Po każdej zmianie konfiguracji czytaj linie <code>Registering</code> w logu startowym i miej alert na rosnący czas oczekiwania w kolejce, o którym w module 19.</p></aside>
"""),
("Aktywności są beanami, workflow nie", r"""
<p>Implementacja aktywności to zwykły bean Springa. Konstruktor dostaje <code>PaymentGateway</code>, a ta dostaje nazwę sprzedawcy z <code>application.yaml</code> przez <code>@Value</code>. W prawdziwym serwisie w tym miejscu są repozytoria, klienci HTTP, transakcje i wszystko, czego używa reszta aplikacji. Metoda aktywności wykonuje się w wątku workera Temporala, co widać w jej wydruku, ale nadal ma dostęp do całego kontekstu Springa:</p>
""" + code('text', C['CHARGE_LOG']) + r"""
<p>Implementacja workflow beanem nie jest i nie może nim być. Starter rejestruje klasę, a nie obiekt, bo SDK tworzy nowy obiekt workflow dla każdego wykonania i dla każdego odtwarzania historii. Gdyby workflow miał wstrzyknięte repozytorium, mógłby z niego czytać, a to złamałoby determinizm z modułu 5: przy odtwarzaniu baza mogłaby zwrócić coś innego niż za pierwszym razem.</p>
<ol>
<li>Wszystko, co dotyka świata zewnętrznego, umieść w aktywności, która jest beanem i może korzystać z wstrzykiwania.</li>
<li>Konfigurację, od której zależy logika workflow, na przykład próg kwoty wymagającej akceptacji, przekaż jako argument workflow albo pobierz aktywnością. Wtedy trafi do historii i przy odtwarzaniu będzie taka sama.</li>
<li>Opcje workflow, których nie da się ustawić w kodzie, na przykład typy wyjątków kończących workflow z modułu 10, ustawisz beanem <code>WorkflowImplementationOptionsCustomizer</code>.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Wstrzykiwanie kończy się na granicy aktywności</b></div><p>Jeśli w klasie workflow pojawia się <code>@Autowired</code>, <code>@Value</code> albo statyczny dostęp do kontekstu Springa, to prawie na pewno błąd projektu. Workflow decyduje, aktywności działają. Ta sama zasada ułatwia testy, bo workflow testuje się wtedy z samymi mockami aktywności.</p></aside>
"""),
("Klient w kontrolerze REST", r"""
<p><code>WorkflowClient</code> jest bezpieczny wątkowo i przeznaczony do współdzielenia, więc kontroler po prostu go wstrzykuje. Trzy endpointy odpowiadają trzem rodzajom komunikacji z workflow: uruchomieniu, sygnałowi i zapytaniu z modułu 7:</p>
""" + code('java', C['CTRL']) + r"""
<p>Kontroler buduje identyfikator workflow z identyfikatora zamówienia, więc do sygnału i zapytania wystarcza mu numer zamówienia z adresu. Stub tworzony z samego identyfikatora nie potrzebuje kolejki zadań, bo serwer wie, gdzie wykonanie żyje. Duże zamówienie czeka na akceptację, a po sygnale idzie dalej:</p>
""" + code('text', C['CURL']) + r"""
<ol>
<li><code>POST /orders/3002</code> wraca od razu z identyfikatorem uruchomienia, bo <code>WorkflowClient.start</code> nie czeka na wynik. Kontroler, który czekałby na wynik workflow czekającego na człowieka, blokowałby wątek serwera przez dwa dni.</li>
<li><code>GET</code> zwraca stan z zapytania, wyliczony przez workera z pamięci workflow, bez zapisu w historii.</li>
<li><code>POST /approve</code> wysyła sygnał. W historii pojawia się zdarzenie 6 <code>WorkflowExecutionSignaled</code>, a workflow obciąża kartę i wysyła paczkę.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Drugie kliknięcie</b></div><p>Gdy użytkownik wyśle to samo zamówienie dwa razy, drugie wywołanie <code>start</code> rzuci <code>WorkflowExecutionAlreadyStarted</code>, bo wykonanie o tym identyfikatorze już trwa. To dobra wiadomość, bo zamówienie nie zostanie zdublowane, ale wyjątek trzeba zamienić na sensowną odpowiedź HTTP, na przykład 409 albo 200 z istniejącym identyfikatorem, w <code>@ExceptionHandler</code> kontrolera.</p></aside>
"""),
("Testy w kontekście Springa", r"""
<p>Testy z modułu 12 nie potrzebowały Springa. Czasem chcesz jednak sprawdzić workflow razem z prawdziwą konfiguracją: tymi samymi workerami, beanami aktywności i wstrzykiwaniem. Starter potrafi wtedy podmienić połączenie z serwerem na serwer testowy w pamięci, z przeskakiwaniem czasu. Wystarczy jedna właściwość w profilu testowym:</p>
""" + code('yaml', C['TEST_YAML']) + code('java', C['TEST']) + code('text', C['TEST_OUT']) + r"""
<p>W kontekście testowym starter tworzy bean <code>TestWorkflowEnvironment</code>, a <code>WorkflowClient</code> łączy z nim zamiast z <code>localhost:7233</code>. Workery i rejestracje pochodzą z tego samego <code>application.yaml</code> co w produkcji. Zamiast prawdziwej bramki płatności test podstawia mocka z adnotacją <code>@MockitoBean</code>, pochodzącą ze Spring Framework, bo dawnego <code>@MockBean</code> w Spring Boot 4 już nie ma. Log potwierdza, że worker płatności zarejestrował klasę mocka. Dwa dni oczekiwania na akceptację minęły w 19 milisekund, a trzy testy razem ze startem kontekstu trwały około 6 sekund.</p>
<p>Mock trzeba podstawić pod tę samą nazwę beana, którą zna konfiguracja. Sprawdziliśmy, co się stanie, gdy zamockujemy po typie aktywność wysyłki, która jest rejestrowana przez adnotację:</p>
""" + code('text', C['MOCK_TRAP']) + r"""
<p>Klasa mocka nie ma adnotacji <code>@ActivityImpl</code>, więc automatyczne wyszukiwanie jej nie znalazło, a workflow czekał na aktywność <code>Ship</code>, aż skończył mu się minutowy limit wykonania. W teście objawia się to tak samo jak pułapka z lekcji 3: nikt nie odbiera zadania. Rozwiązania są dwa: wpisać ten bean w <code>activity-beans</code> w YAML, jak płatności, albo zarejestrować mocka ręcznie na workerze z <code>TestWorkflowEnvironment</code>.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Szum metryk przy przeskakiwaniu czasu</b></div><p>Jeśli w projekcie jest Micrometer, w logu testów z przeskakiwaniem czasu może pojawić się wyjątek <code>Timer measurements cannot be negative</code> z <code>MicrometerClientStatsReporter</code>. Raport metryk liczy opóźnienie aktywności z różnicy między zegarem serwera testowego a prawdziwym zegarem, i wychodzi mu wartość ujemna. Test nie jest przez to czerwony, a wyjątek dotyczy tylko metryki.</p></aside>
"""),
("Metryki i dostosowanie workerów", r"""
<p>Gdy w aplikacji jest Micrometer, starter sam podłącza do niego metryki SDK. Wystarczyło dodać Actuator i rejestr Prometheusa oraz udostępnić endpoint <code>prometheus</code>. Po kilku zamówieniach endpoint zwracał ponad 1800 linii metryk z prefiksem <code>temporal_</code>, każda z etykietami przestrzeni nazw, kolejki, typu workflow i typu aktywności:</p>
""" + code('text', C['PROM']) + r"""
<table>
<thead><tr><th>Metryka</th><th>Co mówi</th></tr></thead>
<tbody>
<tr><td><code>temporal_worker_task_slots_available</code> / <code>_used</code></td><td>Wolne i zajęte miejsca workera; stałe zero wolnych oznacza, że worker jest za mały</td></tr>
<tr><td><code>temporal_workflow_task_schedule_to_start_latency_seconds</code></td><td>Ile zadanie workflow czekało w kolejce na workera</td></tr>
<tr><td><code>temporal_activity_schedule_to_start_latency_seconds</code></td><td>To samo dla aktywności; najważniejszy sygnał braku workerów</td></tr>
<tr><td><code>temporal_activity_execution_latency_seconds</code></td><td>Czas wykonania jednej próby aktywności</td></tr>
<tr><td><code>temporal_workflow_completed_total</code>, <code>temporal_workflow_endtoend_latency_seconds</code></td><td>Zakończone workflow i ich czas od początku do końca</td></tr>
<tr><td><code>temporal_sticky_cache_size</code></td><td>Liczba workflow w pamięci podręcznej workera</td></tr>
</tbody>
</table>
<p>Ustawień, których nie ma w YAML, nie trzeba porzucać. Starter przed utworzeniem każdego obiektu opcji szuka beanów typu <code>TemporalOptionsCustomizer</code>: dla workerów, fabryki workerów, klienta, harmonogramów i implementacji workflow. Customizer workera dostaje nazwę workera i kolejkę, więc może zmienić jednego workera, a resztę zostawić:</p>
""" + code('java', C['CUSTOM']) + code('text', C['CUSTOM_OUT']) + r"""
<p>Customizer został wywołany raz dla każdego workera z YAML, a serwer widzi pollera kolejki płatności pod nową tożsamością. Kolumna <code>RatePerSecond</code> pokazuje limit 10 aktywności na sekundę z <code>rate-limits</code>, co potwierdza, że limit kolejki działa po stronie serwera, a nie tylko w workerze.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>YAML na liczby, kod na logikę</b></div><p>Limity, liczby pollerów i nazwy kolejek trzymaj w YAML, bo różnią się między środowiskami i zmienia się je bez kompilacji. Customizery zostaw dla rzeczy, które wymagają kodu: interceptorów, konwerterów danych, tożsamości wyliczanej w czasie startu. Konwertery danych i szyfrowanie omówimy w module 16.</p></aside>
"""),
],
quiz=[
("Czym jest aplikacja Spring Boot ze starterem Temporala wobec serwera?", ["Osadza serwer w sobie", "Jest klientem i workerem, serwer działa osobno", "Zastępuje serwer", "Jest tylko interfejsem webowym"], 1, "Podobnie jak aplikacja ze starterem Camundy 8."),
("Jak przypisać workflow do workera skonfigurowanego w YAML?", ["@WorkflowImpl(workers = \"orders-worker\")", "@Component", "@Service(\"orders\")", "Nie da się"], 0, "taskQueues zamiast workers tworzy workera z domyślnymi ustawieniami."),
("Dlaczego zamówienie 3001 utknęło w stanie SHIPPING?", ["Serwer był wyłączony", "Bez register-activity-beans: true bean wysyłki z @ActivityImpl nie został zarejestrowany", "Zły limit kolejki", "Brak sygnału"], 1, "workflow-packages dotyczy tylko klas workflow."),
("Dlaczego implementacja workflow nie jest beanem Springa?", ["Bo Spring tego nie obsługuje", "Bo SDK tworzy nowy obiekt dla każdego wykonania i odtwarzania, a wstrzyknięte zależności łamałyby determinizm", "Dla wydajności", "Bo musi być statyczna"], 1, "Zależności należą do aktywności."),
("Dlaczego kontroler używa WorkflowClient.start, a nie wywołania metody workflow?", ["Bo jest szybsze w CPU", "Bo nie czeka na wynik; workflow czekający na akceptację blokowałby wątek serwera przez dni", "Bo inaczej nie da się wysłać sygnału", "Bo tak wymaga Spring"], 1, "Wynik można odczytać później."),
("Co włącza spring.temporal.test-server.enabled?", ["Serwer deweloperski w Dockerze", "Serwer testowy w pamięci z przeskakiwaniem czasu i bean TestWorkflowEnvironment", "Tryb debugowania", "Testy obciążeniowe"], 1, "Klient łączy się z nim zamiast z localhost:7233."),
("Co się stało po zamockowaniu po typie aktywności rejestrowanej adnotacją?", ["Test przeszedł", "Mock nie został zarejestrowany i workflow przekroczył limit wykonania", "Spring nie wystartował", "Mock wywołano dwa razy"], 1, "Klasa mocka nie ma adnotacji @ActivityImpl."),
("Która metryka najszybciej pokaże brak workerów dla aktywności?", ["temporal_sticky_cache_size", "temporal_activity_schedule_to_start_latency_seconds", "temporal_workflow_completed_total", "temporal_request_total"], 1, "Rośnie, gdy zadania czekają w kolejce."),
],
)
