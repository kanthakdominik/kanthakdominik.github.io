import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm19_code.py'))
code = C['code']

M = dict(
n=19, t="Workery w produkcji", short="Workery w produkcji", track="Produkcja",
intro="Serwer niczego nie wykonuje: każdy krok workflow i każda aktywność działa w procesie workera. Dlatego to, ile pracy przechodzi przez system i jak szybko, zależy w dużej mierze od tego, jak skonfigurujesz workery. W tym module zmierzyliśmy na serwerze 1.32.3 i Java SDK 1.42.0, co się dzieje, gdy slotów jest za mało, jak autoskalowanie pollerów reaguje na nagły ruch, kiedy tuner oparty na zasobach pomaga, a kiedy przeszkadza, jakie metryki wystawia SDK i czym różni się łagodne zatrzymanie workera od natychmiastowego.",
lessons=[
("Sloty i pollery", r"""
<p>Worker ma dwa niezależne ograniczenia. <strong>Pollery</strong> to wątki, które trzymają otwarte długie zapytania do serwera i czekają na zadania z kolejki. <strong>Sloty</strong> to miejsca na zadania wykonywane w tej chwili: jedno zadanie workflow albo jedna aktywność zajmuje jeden slot do końca. Poller pobiera zadanie tylko wtedy, gdy jest wolny slot, więc pełne sloty zatrzymują pobieranie, a zadania czekają na serwerze. Domyślne wartości Java SDK odczytaliśmy z obiektu opcji:</p>
""" + code('text', C['DEFAULTS']) + r"""
<p>Żeby zobaczyć ograniczenie w działaniu, napisaliśmy workflow, który uruchamia równolegle zadaną liczbę aktywności, a każda z nich śpi sekundę. Ten sam workflow z dwudziestoma aktywnościami uruchomiliśmy na workerze z dwoma slotami i z dwudziestoma:</p>
""" + code('java', C['BATCH']) + code('text', C['SLOTS']) + r"""
<p>Kod aktywności się nie zmienił, a czas wykonania spadł z 11,5 do 2,5 sekundy. Różnicę widać w metryce <code>activity_schedule_to_start_latency</code>: to czas od zaplanowania aktywności w historii do jej pobrania przez workera. Przy dwóch slotach ostatnia aktywność czekała ponad 9 sekund, przy dwudziestu najdłuższe oczekiwanie wyniosło 84 milisekundy. Czas samego wykonania był w obu przypadkach taki sam, około sekundy.</p>
<p>W trakcie przebiegu z dwoma slotami i trzydziestoma aktywnościami zajrzeliśmy jednocześnie na kolejkę i do metryk workera:</p>
""" + code('text', C['BACKLOG']) + r"""
<ol>
<li><strong>Zaległości są widoczne na serwerze.</strong> Polecenie <code>task-queue describe</code> pokazało 24 zadania aktywności czekające od 6 sekund, przy tempie dodawania wyższym niż tempo wydawania.</li>
<li><strong>Worker przestaje pytać.</strong> Oba sloty były zajęte, a liczba pollerów aktywności spadła do zera. SDK nie pobiera zadania, którego nie miałoby gdzie wykonać, bo trzymałoby je bez postępu.</li>
<li><strong>Przyczynę widać dopiero w workerze.</strong> Sam serwer pokazuje kolejkę, ale nie mówi, dlaczego rośnie. Zero wolnych slotów przy niskim obciążeniu procesora oznacza za mało slotów; zero wolnych slotów przy procesorze na granicy oznacza za mało workerów.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>To samo pytanie co przy job workerach</b></div><p>W Camundzie 8 job worker ma <code>maxJobsActive</code>, a w Camundzie 7 i Flowable wykonawca zadań asynchronicznych ma pulę wątków i rozmiar pobieranej paczki. Pojęcia są inne, ale zasada ta sama: worker pobiera tyle, ile jest w stanie wykonać, a reszta czeka w silniku. Temporal dzieli to na pollery i sloty, osobno dla zadań workflow, aktywności, aktywności lokalnych i operacji Nexus.</p></aside>
"""),
("Autoskalowanie pollerów", r"""
<p>Stała liczba pollerów to kompromis. Za mało oznacza, że przy nagłym ruchu worker nie nadąża z pobieraniem, choć ma wolne sloty. Za dużo oznacza setki otwartych długich zapytań, które przez większość czasu wracają puste i obciążają serwer. Autoskalowanie pollerów, ogólnie dostępne od 30 października 2026 roku we wszystkich SDK, zmienia ich liczbę na podstawie odpowiedzi serwera: gdy na kolejce są zaległości, serwer podpowiada zwiększenie, a gdy zapytania wracają puste, worker je wygasza.</p>
""" + code('java', C['AUTO']) + r"""
<p>Domyślne wartości są takie same we wszystkich SDK: minimum 1, początkowo 5, maksimum 100. W eksperymencie ustawiliśmy start na 2 i górną granicę na 20, żeby zmiany było łatwo zauważyć, i wrzuciliśmy naraz 400 aktywności. Liczbę pollerów co kilka sekund odczytywaliśmy z metryki <code>num_pollers</code>:</p>
""" + code('text', C['AUTO_OUT']) + r"""
<table>
<thead><tr><th>Moment</th><th>Co się stało</th></tr></thead>
<tbody>
<tr><td>Bezczynność</td><td>Po dwa pollery każdego rodzaju, zgodnie z wartością początkową</td></tr>
<tr><td>Kilka sekund po starcie ruchu</td><td>Pollery aktywności wzrosły z 2 do 17, a chwilę później do górnej granicy 20</td></tr>
<tr><td>Po zakończeniu</td><td>Liczba trzymała się przez około pół minuty</td></tr>
<tr><td>Po minucie bez ruchu</td><td>Spadek do minimum 1, bo długie zapytania wracały puste</td></tr>
</tbody>
</table>
<p>Pollery workflow zostały prawie bez zmian, bo cały ruch był po stronie aktywności: jeden workflow i jego kilka zadań. Autoskalowanie działa dla każdego rodzaju pollerów osobno, więc nie trzeba zgadywać, który rodzaj ruchu przeważy.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Pollery automatycznie, sloty świadomie</b></div><p>Dokumentacja zaleca autoskalowanie pollerów jako domyślny wybór, a w Temporal Cloud obsługiwane wersje SDK używają go same dla każdego rodzaju pollerów, którego nie skonfigurujesz. Autoskalowanie nie zastępuje jednak decyzji o slotach: pollery decydują, jak szybko worker pobiera zadania, sloty decydują, ile naraz wykonuje.</p></aside>
"""),
("Tuner oparty na zasobach", r"""
<p>Stała liczba slotów zakłada, że wiesz, ile zadań maszyna udźwignie. Gdy aktywności bardzo różnią się zużyciem pamięci albo procesora, łatwo przesadzić w jedną lub drugą stronę. Tuner oparty na zasobach zastępuje stałe liczby regulatorem, który przydziela kolejne sloty, dopóki zużycie pamięci i procesora procesu jest poniżej celu:</p>
""" + code('java', C['RESOURCE']) + code('text', C['RESOURCE_DEFAULTS']) + r"""
<p>Tuner i stałe rozmiary wykluczają się: SDK odrzuca opcje, w których ustawiono oba. Gdy potrzebujesz stałych slotów dla zadań workflow i regulatora dla aktywności, służy do tego <code>CompositeTuner</code> z osobnym dostawcą slotów dla każdego rodzaju zadań. Uruchomiliśmy z tunerem ten sam test, co w poprzedniej lekcji, z 400 aktywnościami:</p>
""" + code('text', C['RESOURCE_OUT']) + r"""
<p>Wynik jest sześć razy gorszy niż przy stałych 200 slotach, choć procesor i pamięć były daleko od celu. Przyczyną jest <code>rampThrottle</code>: tuner dla aktywności zaczyna od jednego slotu i przydziela następny nie częściej niż co 50 milisekund, żeby zdążyć zobaczyć skutek poprzedniego. To daje najwyżej 20 nowych aktywności na sekundę, czyli dokładnie tyle, ile zajęło 400 aktywności: około 20 sekund.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Tuner zasobów nie jest do aktywności, które czekają</b></div><p>Nasze aktywności tylko spały, tak jak aktywność czekająca na odpowiedź zewnętrznego API. Takie zadania prawie nie zużywają zasobów, więc tuner nie ma czego mierzyć, a ostrożne przydzielanie slotów tylko spowalnia. Tuner zasobów sprawdza się przy aktywnościach, które naprawdę liczą albo przetwarzają duże dane w pamięci. Metryki <code>resource_slots_*</code> pokazują, co regulator widzi i jaką decyzję podejmuje.</p></aside>
"""),
("Metryki workera", r"""
<p>SDK mierzy wszystko, co dzieje się w workerze, ale niczego nie wystawia, dopóki nie podłączysz rejestru metryk. W Java SDK pomostem jest <code>MicrometerClientStatsReporter</code>, przekazywany przez zakres metryk w opcjach połączenia. W aplikacji Spring Boot z modułu 13 robi to starter po dodaniu Actuatora; w zwykłej aplikacji wystarczy kilkanaście linii:</p>
""" + code('java', C['METRICS']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Stary micrometer-core z SDK</b></div><p>Pierwsze uruchomienie skończyło się błędem klasy, bo <code>temporal-sdk</code> 1.42.0 wciąga <code>micrometer-core</code> 1.9.9, a rejestr Prometheusa w wersji 1.16.9 potrzebuje nowszego rdzenia:</p>""" + code('text', C['METRICS_TRAP']) + r"""<p>Pomogło jawne dodanie <code>micrometer-core</code> w tej samej wersji co rejestr. W Spring Boot problem nie występuje, bo wersje wyrównuje zarządzanie zależnościami Boota.</p></aside>
""" + code('text', C['METRICS_LIST']) + r"""
<p>Jeden worker po kilku testach wystawiał 1180 szeregów czasowych. Do codziennej pracy wystarczy kilka z nich, pogrupowanych według pytania, na które odpowiadają:</p>
<table>
<thead><tr><th>Pytanie</th><th>Metryka</th><th>Co oznacza zły wynik</th></tr></thead>
<tbody>
<tr><td>Czy zadania czekają na workera?</td><td><code>activity_schedule_to_start_latency</code>, <code>workflow_task_schedule_to_start_latency</code></td><td>Rosnący czas oznacza za mało slotów, pollerów albo workerów</td></tr>
<tr><td>Czy worker ma wolne miejsce?</td><td><code>worker_task_slots_available</code>, <code>worker_task_slots_used</code></td><td>Zero wolnych przez dłuższy czas to nasycenie; sprawdź procesor, zanim dodasz sloty</td></tr>
<tr><td>Czy worker pobiera zadania?</td><td><code>num_pollers</code>, <code>long_request_latency</code></td><td>Zero pollerów przy wolnych slotach oznacza problem z połączeniem</td></tr>
<tr><td>Czy kod workflow jest szybki?</td><td><code>workflow_task_execution_latency</code></td><td>Długie zadania workflow to ciężka logika w workflow albo duże historie przy odtwarzaniu</td></tr>
<tr><td>Czy pamięć podręczna działa?</td><td><code>sticky_cache_hit</code>, <code>sticky_cache_miss</code>, <code>sticky_cache_size</code></td><td>Dużo chybień oznacza częste pełne odtwarzanie historii; rozważ większą pamięć podręczną</td></tr>
<tr><td>Ile trwa cała aktywność?</td><td><code>activity_succeed_endtoend_latency</code></td><td>Od zaplanowania do sukcesu, łącznie z oczekiwaniem i ponowieniami</td></tr>
</tbody>
</table>
<p>Dokumentacja Temporala nie podaje progów alarmowych, bo zależą od rodzaju pracy. Rozsądny punkt wyjścia to alarm na czas schedule-to-start powyżej wartości, którą twoje procesy jeszcze tolerują, i na długotrwały brak wolnych slotów. Po stronie serwera warto obserwować zaległości kolejek, które pokazuje <code>task-queue describe</code>, oraz błędy <code>RESOURCE_EXHAUSTED</code> oznaczające przekroczenie limitów przestrzeni nazw.</p>
"""),
("Zatrzymywanie i wdrażanie", r"""
<p>Każde wdrożenie nowej wersji aplikacji zatrzymuje stare workery. Od sposobu zatrzymania zależy, czy aktywności w toku się dokończą, czy zostaną przerwane i powtórzone. Fabryka workerów ma dwie metody, które sprawdziliśmy na trzech aktywnościach trwających po 8 sekund, zatrzymując workera w ich trakcie:</p>
""" + code('java', C['SHUTDOWN']) + code('text', C['SHUTDOWN_OUT']) + r"""
<table>
<thead><tr><th></th><th><code>shutdown()</code></th><th><code>shutdownNow()</code></th></tr></thead>
<tbody>
<tr><td>Nowe zadania</td><td>Przestaje pobierać</td><td>Przestaje pobierać</td></tr>
<tr><td>Aktywności w toku</td><td>Dokończone, zatrzymanie trwało 7,5 s</td><td>Wątki przerwane, zatrzymanie trwało 0,3 s</td></tr>
<tr><td>Historia</td><td>Trzy aktywności zakończone sukcesem</td><td>Próba 1 nieudana z <code>InterruptedException</code>, aktywności czekają na próbę 2</td></tr>
<tr><td>Skutek dla workflow</td><td>Brak, następny worker tylko kończy workflow</td><td>Brak utraty danych, ale aktywności wykonają się ponownie od początku</td></tr>
</tbody>
</table>
<p>Po uruchomieniu nowego workera oba workflow zakończyły się poprawnie. Przerwane aktywności zostały ponowione zgodnie z polityką ponowień z modułu 6, więc nawet twarde zatrzymanie niczego nie gubi. Kosztem jest powtórzona praca, a dla aktywności bez idempotencji ryzyko podwójnego efektu.</p>
<ol>
<li><strong>Daj czas na łagodne zatrzymanie.</strong> W Kubernetesie <code>terminationGracePeriodSeconds</code> musi być dłuższy niż typowa aktywność, a aplikacja ma na sygnał zatrzymania wywołać <code>shutdown()</code> i czekać w <code>awaitTermination</code>.</li>
<li><strong>Długie aktywności wysyłają heartbeat.</strong> Aktywność trwająca godzinę nie zmieści się w żadnym okresie łaski. Z heartbeatem i zapisanym postępem nowy worker podejmie ją od miejsca przerwania, jak w module 6.</li>
<li><strong>Co najmniej dwa workery na kolejkę.</strong> Wtedy wdrożenie po kolei nie zostawia kolejki bez obsługi. Po zniknięciu workera zadania z jego kolejki sticky po 5 sekundach wracają na zwykłą kolejkę, co widzieliśmy w module 5.</li>
<li><strong>Zmiany kodu workflow wymagają wersjonowania.</strong> Nowy worker odtwarza historie zaczęte przez stary, więc obowiązują zasady z modułu 11: <code>getVersion</code> albo Worker Versioning.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Strojenie po jednej zmianie</b></div><p>Dokumentacja zaleca testy obciążeniowe w warunkach zbliżonych do produkcji i zmienianie jednego parametru naraz, z obserwacją metryk po każdej zmianie. Zacznij od domyślnych slotów i autoskalowania pollerów, znajdź wąskie gardło w metrykach, a dopiero potem zmieniaj sloty, liczbę workerów albo tuner.</p></aside>
"""),
],
quiz=[
("Co się dzieje, gdy wszystkie sloty aktywności workera są zajęte?", ["Worker pobiera zadania na zapas", "Worker przestaje pobierać zadania, a te czekają na serwerze", "Serwer odrzuca nowe aktywności", "Workflow kończy się błędem"], 1, "W eksperymencie liczba pollerów aktywności spadła do zera, a zaległości na kolejce wzrosły do 24."),
("Która metryka pokazuje, jak długo aktywność czekała na pobranie przez workera?", ["activity_execution_latency", "activity_schedule_to_start_latency", "sticky_cache_size", "num_pollers"], 1, "Przy dwóch slotach maksimum wyniosło 9,3 s, przy dwudziestu 84 ms."),
("Jakie są domyślne wartości autoskalowania pollerów?", ["min 5, start 5, max 5", "min 1, start 5, max 100", "min 0, start 10, max 200", "min 2, start 2, max 20"], 1, "Wartości są takie same we wszystkich SDK."),
("Kiedy autoskalowanie zmniejszyło liczbę pollerów w eksperymencie?", ["Natychmiast po zakończeniu pracy", "Po około minucie bez ruchu, gdy zapytania wracały puste", "Nigdy", "Po restarcie workera"], 1, "Przez około pół minuty po zakończeniu zostało 20 pollerów, potem spadek do 1."),
("Dlaczego tuner oparty na zasobach wykonał 400 śpiących aktywności w 19,5 s zamiast 3 s?", ["Brakowało pamięci", "Przydzielał nowy slot nie częściej niż co 50 ms", "Serwer ograniczał tempo", "Pollery były wyłączone"], 1, "rampThrottle 50 ms daje najwyżej 20 nowych aktywności na sekundę."),
("Co spowodowało błąd NoClassDefFoundError przy podłączaniu Prometheusa?", ["Brak Actuatora", "Stary micrometer-core 1.9.9 wciągany przez temporal-sdk", "Zła wersja serwera", "Brak portu 9464"], 1, "Jawna zależność micrometer-core 1.16.9 rozwiązała problem."),
("Czym różni się shutdownNow() od shutdown()?", ["Niczym", "Przerywa aktywności w toku, które potem są ponawiane; shutdown() je dokańcza", "Usuwa workflow", "Kończy workflow błędem"], 1, "Po shutdownNow aktywności miały próbę 2 z ostatnim błędem InterruptedException."),
],
)
