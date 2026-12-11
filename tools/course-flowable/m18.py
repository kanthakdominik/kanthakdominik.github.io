import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm18_code.py'))
code = C['code']

M = dict(
n=18, t="Produkcja", short="Produkcja", track="Operacje i jakość",
intro="Co trzeba ustawić, zanim Flowable trafi na produkcję: wykonawca jobów i jego pula wątków, klaster węzłów na wspólnej bazie, schemat bazy zarządzany przez administratora, monitorowanie przez Micrometer, przejście na wersję 8.0 i tabela typowych problemów z przyczynami.",
lessons=[
("Wykonawca jobów: wątki i pule", r"""
<p>Wszystko, co w Flowable dzieje się w tle, wykonuje wykonawca jobów (async executor): kontynuacje asynchroniczne, timery, ponowienia po błędzie, części partii z modułu 17 i czyszczenie historii z modułu 16. W pełnym starterze działają dwa niezależne wykonawcy, jeden dla procesów i jeden dla spraw CMMN. Od tego, jak są ustawione, zależy tempo całego systemu.</p>
<p>W module 8 obiecaliśmy sprawdzić, na jakich wątkach Flowable wykonuje joby. Aplikacja Spring Boot bez dodatkowych ustawień oddaje je wspólnej puli Springa, tej samej, z której korzystają metody <code>@Async</code> i inne zadania aplikacji. Własną pulę dla procesów podaje się jako bean oznaczony kwalifikatorem <code>@ProcessAsync</code>:</p>
""" + code('java', C['POOL']) + code('text', C['POOL_LOG']) + r"""
<p>Własna pula oddziela pracę silnika od reszty aplikacji. Gdy usługa zewnętrzna zwalnia i joby czekają na odpowiedź, zajmują tylko wątki Flowable, a nie wątki, których potrzebuje na przykład wysyłka raportów. Wielkość puli dobierz do tego, co robią zadania serwisowe: przy zadaniach czekających na sieć można mieć więcej wątków niż rdzeni, przy obliczeniach nie.</p>
<p>Wykonawca co jakiś czas pyta bazę o joby gotowe do wykonania. Najważniejsze ustawienia:</p>
""" + code('yaml', C['EXEC_YAML']) + r"""
<table>
<thead><tr><th>Ustawienie</th><th>Co zmienia</th><th>Kiedy zmieniać</th></tr></thead>
<tbody>
<tr><td><code>default-async-job-acquire-wait-time</code></td><td>Przerwę między zapytaniami o nowe joby, gdy poprzednie nic nie zwróciło</td><td>Skróć, gdy opóźnienie kroków asynchronicznych jest odczuwalne dla użytkowników</td></tr>
<tr><td><code>default-timer-job-acquire-wait-time</code></td><td>To samo dla timerów</td><td>W testach (moduł 15 pokazał 9,9 s zamiast 0,2 s); na produkcji zwykle zostaw</td></tr>
<tr><td><code>max-async-jobs-due-per-acquisition</code></td><td>Liczbę jobów pobieranych jednym zapytaniem</td><td>Zmniejsz, gdy jeden węzeł zabiera pracę pozostałym</td></tr>
<tr><td><code>async-job-lock-time</code></td><td>Czas, po którym zablokowany job uznaje się za porzucony i oddaje innym</td><td>Wydłuż, gdy pojedyncze joby trwają naprawdę długo</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Długi job blokuje wątek i transakcję</b></div><p>Job wykonuje się w transakcji bazy danych, która trwa do najbliższego stanu oczekiwania. Wywołanie usługi trwające minutę trzyma przez minutę wątek z puli i połączenie z bazą. Długie operacje lepiej oddać workerowi zewnętrznemu z modułu 13 albo podzielić granicami asynchronicznymi.</p></aside>
"""),
("Klaster i baza danych", r"""
<p>Flowable nie ma osobnego serwera klastra. Kilka instancji aplikacji wskazujących tę samą bazę danych to już klaster: wszystkie widzą te same procesy, a joby rozdzielają między siebie przez blokady w tabelach. Węzeł, który pobrał job, zapisuje w nim swoją nazwę i czas blokady. Jeśli węzeł padnie, po upływie czasu blokady job wraca do puli i wykonuje go ktoś inny.</p>
<p>Częsty podział ról wygląda tak: część węzłów obsługuje użytkowników i REST, a część wykonuje joby. Rozróżnia je jedno ustawienie:</p>
""" + code('properties', C['NODES']) + r"""
<p>Dzięki temu nagły napływ timerów nie spowalnia odpowiedzi dla użytkowników, a węzły robocze można skalować niezależnie. Węzeł bez wykonawcy nadal tworzy joby, na przykład przy starcie procesu z granicą asynchroniczną, tylko ich nie wykonuje.</p>
<ol>
<li><b>Pula połączeń z bazą.</b> Każdy wątek wykonawcy potrzebuje połączenia na czas joba. Pula połączeń musi pomieścić wątki wykonawców procesów i spraw, zapytania użytkowników i resztę aplikacji. Za mała pula objawia się wątkami czekającymi na połączenie, a nie błędem w Flowable.</li>
<li><b>Konflikty przy pobieraniu jobów.</b> Gdy wiele węzłów naraz pyta o te same joby, część prób kończy się konfliktem optymistycznej blokady. To normalne i niegroźne, ale przy dużej liczbie węzłów zużywa bazę. Ustawienie <code>global-acquire-lock-enabled</code> sprawia, że w danej chwili pobiera joby tylko jeden węzeł, a wykonują je wszystkie.</li>
<li><b>Zegar.</b> Timery porównują czas z bazy z czasem węzła. Węzły z rozjechanym zegarem wykonują timery za wcześnie albo za późno, więc synchronizacja czasu na serwerach jest obowiązkowa.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Ten sam model</b></div><p>Camunda 7 działa tak samo: wspólna baza, blokady jobów w tabeli, wyłączanie wykonawcy na węzłach API. Camunda 8 to inny świat: Zeebe ma własny klaster z partycjami i replikacją, a relacyjna baza nie jest wspólnym punktem.</p></aside>
"""),
("Schemat bazy na produkcji", r"""
<p>W poprzednich modułach silnik sam tworzył tabele przy starcie. Na produkcji uprawnienia do zmiany schematu ma zwykle tylko administrator bazy, a aplikacja łączy się kontem bez prawa do <code>CREATE TABLE</code>. Wtedy wyłącza się automatyczną aktualizację i silnik tylko sprawdza, czy schemat pasuje do biblioteki. Sprawdziliśmy oba przypadki, które się wtedy zdarzają:</p>
""" + code('text', C['SCHEMA_ERR']) + r"""
<p>Oba błędy pojawiają się przy starcie aplikacji, a nie w trakcie pracy, i to jest zaleta: aplikacja z niezgodnym schematem w ogóle nie wystartuje. Skrypty dla administratora są w samym pliku jar silnika, osobno dla każdej bazy, w wersji do utworzenia schematu od zera i do aktualizacji z wersji na wersję:</p>
""" + code('text', C['SCRIPTS']) + r"""
<table>
<thead><tr><th>Ustawienie <code>database-schema-update</code></th><th>Działanie</th><th>Gdzie używać</th></tr></thead>
<tbody>
<tr><td><code>true</code></td><td>Tworzy brakujące tabele i aktualizuje schemat do wersji biblioteki</td><td>Rozwój, testy, małe wdrożenia z kontem z pełnymi uprawnieniami</td></tr>
<tr><td><code>false</code></td><td>Tylko sprawdza wersję, przy niezgodności nie startuje</td><td>Produkcja ze schematem zarządzanym przez administratora</td></tr>
<tr><td><code>create-drop</code></td><td>Tworzy przy starcie, usuwa przy zamknięciu</td><td>Wyłącznie testy</td></tr>
</tbody>
</table>
<p>Jeśli zostajesz przy automatycznej aktualizacji na klastrze, kilka węzłów startujących naraz może próbować zmieniać schemat jednocześnie. Ustawienie <code>use-lock-for-database-schema-update</code> (domyślnie wyłączone) sprawia, że robi to tylko jeden, a pozostałe czekają na blokadę do czasu podanego w <code>schema-lock-wait-time</code>.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Aktualizacja schematu to osobny krok wdrożenia</b></div><p>Przy zmianie wersji Flowable najpierw administrator wykonuje skrypty aktualizacji na kopii bazy i mierzy czas, potem na produkcji, a dopiero potem startuje nowa wersja aplikacji. Skrypty historii przy dużych tabelach mogą trwać długo, bo dodają kolumny do tabel z milionami wierszy.</p></aside>
"""),
("Monitorowanie", r"""
<p>W module 14 widzieliśmy endpoint <code>/actuator/flowable</code> z informacjami o silniku. Do alarmów potrzebne są jednak liczby, które system monitoringu odczytuje regularnie. Flowable nie publikuje sam miar w Micrometer, ale wszystko, co ważne, da się policzyć zapytaniem do <code>ManagementService</code>. Obiecaliśmy to w module 14, oto dwie najważniejsze miary:</p>
""" + code('java', C['METRICS']) + r"""
<p>Test z zadaniem serwisowym, które zawsze rzuca wyjątek, po trzech próbach pokazał job w tabeli martwych jobów i miarę o wartości 1:</p>
""" + code('text', C['METRICS_LOG']) + r"""
<table>
<thead><tr><th>Co mierzyć</th><th>Skąd</th><th>Co znaczy wzrost</th></tr></thead>
<tbody>
<tr><td>Martwe joby</td><td><code>createDeadLetterJobQuery().count()</code></td><td>Instancje stoją i czekają na człowieka; alarm od pierwszego</td></tr>
<tr><td>Zaległe timery</td><td><code>createTimerJobQuery().executable().count()</code></td><td>Wykonawca nie nadąża albo nie działa na żadnym węźle</td></tr>
<tr><td>Joby czekające na wykonanie</td><td><code>createJobQuery().executable().count()</code></td><td>Za mało wątków albo wolna usługa zewnętrzna</td></tr>
<tr><td>Zadania użytkowników bez przypisania</td><td><code>taskService.createTaskQuery().taskUnassigned().count()</code></td><td>Problem organizacyjny, a nie techniczny</td></tr>
</tbody>
</table>
<p>Każdy odczyt miary to zapytanie do bazy. Przy kilku miarach i odczycie co 30 sekund to nic, ale nie warto liczyć w ten sposób dziesiątek kombinacji z filtrami po zmiennych. Rzeczy biznesowe, na przykład liczbę zamówień w danym kroku, lepiej liczyć z historii raz na kilka minut albo w hurtowni danych.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Pusta kolejka nie znaczy, że wszystko działa</b></div><p>Gdy wykonawca jest wyłączony na wszystkich węzłach, na przykład przez skopiowanie konfiguracji węzła API, nowe joby się nie pojawiają w martwych, a timery po prostu nie startują. Dlatego obok martwych jobów warto mierzyć zaległe timery: one rosną właśnie wtedy, gdy nikt nie pracuje.</p></aside>
"""),
("Przejście na wersję 8.0", r"""
<p>Kurs od początku używa Flowable 8.0.0. Projekty na wersji 7 przechodzą przez kilka zmian naraz, bo wersja 8 idzie za Spring Boot 4. Lista rzeczy, na które trafiliśmy w kolejnych modułach:</p>
<table>
<thead><tr><th>Zmiana</th><th>Co zrobić</th><th>Gdzie w kursie</th></tr></thead>
<tbody>
<tr><td>Spring Boot 4 i Spring 7</td><td>Najpierw podnieść aplikację na Spring Boot 4, potem Flowable</td><td>Moduł 14</td></tr>
<tr><td>Jackson 3 zamiast Jackson 2</td><td>Zmienne JSON to teraz <code>tools.jackson</code>; na czas przejścia jest przełącznik</td><td>Moduł 5</td></tr>
<tr><td>Brak startera Jacksona w zależnościach przechodnich</td><td>Dodać <code>spring-boot-starter-jackson</code></td><td>Moduł 12</td></tr>
<tr><td>Usunięte wsparcie JUnit 3 i 4</td><td>Przepisać testy na JUnit 5 i <code>@FlowableTest</code></td><td>Moduł 15</td></tr>
<tr><td><code>@MockBean</code> zastąpione przez <code>@MockitoBean</code></td><td>Zmienić adnotacje w testach</td><td>Moduł 15</td></tr>
<tr><td>Klient workerów zewnętrznych w wersji 2.0.0</td><td>Podnieść razem z silnikiem</td><td>Moduł 13</td></tr>
<tr><td>Schemat bazy 7.2.0.2 → 8.0.0.0</td><td>Wykonać skrypty aktualizacji</td><td>Lekcja 3 tego modułu</td></tr>
</tbody>
</table>
""" + code('xml', C['UPGRADE']) + r"""
<p>Najwięcej pracy zwykle daje Jackson. Kod, który wkłada do zmiennych obiekty <code>com.fasterxml.jackson.databind.JsonNode</code>, po przejściu przestaje działać, bo silnik oczekuje teraz typów z pakietu <code>tools.jackson</code>. Zanim przepiszesz cały kod, możesz zostawić stary format:</p>
""" + code('properties', C['JACKSON2']) + r"""
<ol>
<li>Przejdź na Java 17 lub nowszą i Spring Boot 4 bez zmiany Flowable, jeśli to możliwe, albo w jednej gałęzi razem z nim.</li>
<li>Podnieś Flowable do 8.0.0, włącz przełącznik Jacksona 2 i doprowadź testy do zielonego stanu.</li>
<li>Wykonaj skrypty aktualizacji na kopii produkcyjnej bazy i zmierz czas.</li>
<li>Wdróż, a potem stopniowo przepisz kod na Jackson 3 i usuń przełącznik.</li>
</ol>
"""),
("Typowe problemy", r"""
<p>Większość zgłoszeń z produkcji ma kilka powtarzających się przyczyn. Tabela zbiera objawy, które pojawiły się w kursie, razem z miejscem, gdzie je wyjaśniliśmy:</p>
<table>
<thead><tr><th>Objaw</th><th>Najczęstsza przyczyna</th><th>Co zrobić</th></tr></thead>
<tbody>
<tr><td>Instancja stoi, nic się nie dzieje</td><td>Job w martwych jobach po trzech nieudanych próbach</td><td>Poprawić przyczynę, przenieść job z powrotem (moduł 8, moduł 13)</td></tr>
<tr><td>Timery nie startują</td><td>Wykonawca wyłączony na wszystkich węzłach</td><td>Sprawdzić <code>async-executor-activate</code> na węzłach roboczych</td></tr>
<tr><td>Kroki asynchroniczne startują z opóźnieniem kilku sekund</td><td>Domyślna przerwa między pobraniami jobów</td><td>Skrócić czas oczekiwania wykonawcy</td></tr>
<tr><td>Zmiana jednego pliku podbiła wersje wszystkich procesów</td><td>Domyślny tryb automatycznego wdrażania</td><td>Tryb <code>single-resource</code> (moduł 14)</td></tr>
<tr><td>Stare instancje padają po wdrożeniu</td><td>Usunięty delegat lub bean używany przez starą wersję</td><td>Zostawić kod do końca starych instancji albo je zmigrować (moduł 17)</td></tr>
<tr><td>Zadania nie widać na liście kandydata</td><td>Wyłączony moduł IDM, zapytanie po użytkowniku zwraca zero bez błędu</td><td>Pytać po grupach albo podłączyć własne grupy (moduł 14)</td></tr>
<tr><td>Baza rośnie bez końca</td><td>Historia bez czyszczenia</td><td>Włączyć czyszczenie i dobrać poziom historii (moduł 16)</td></tr>
<tr><td>Aplikacja nie startuje po podniesieniu wersji</td><td>Schemat bazy w starej wersji przy wyłączonej aktualizacji</td><td>Skrypty aktualizacji przed wdrożeniem (lekcja 3)</td></tr>
<tr><td>Wyrażenie nie widzi zmiennej</td><td>Brak zmiennej rzuca wyjątek, a nie daje pustej wartości</td><td>Sprawdzać istnienie zmiennej (moduł 5)</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Najpierw martwe joby, potem logi</b></div><p>Przy zgłoszeniu „proces stanął” pierwsze pytanie brzmi: czy instancja ma martwy job? Komunikat wyjątku zapisany przy jobie zwykle od razu mówi, co się stało, a szukanie w logach kilku węzłów trwa znacznie dłużej.</p></aside>
"""),
],
quiz=[
("Na jakiej puli wątków aplikacja Spring Boot bez dodatkowych ustawień wykonywała joby Flowable?", ["Na własnej puli Flowable o nazwie flowable-async", "Na wspólnej puli Springa (wątek task-1)", "Na wątku żądania HTTP", "Na wirtualnych wątkach"], 1, "Własną pulę daje bean AsyncTaskExecutor z kwalifikatorem @ProcessAsync."),
("Co odróżnia węzeł API od węzła roboczego w klastrze Flowable?", ["Inna baza danych", "Wyłączony wykonawca jobów (async-executor-activate=false)", "Inna wersja Flowable", "Brak silnika CMMN"], 1, "Węzły dzielą bazę, a joby wykonują tylko te z włączonym wykonawcą."),
("Co się dzieje z jobem, gdy węzeł, który go pobrał, padnie?", ["Job ginie", "Po upływie czasu blokady wraca do puli i wykonuje go inny węzeł", "Instancja jest anulowana", "Job trafia od razu do martwych"], 1, "Czas blokady ustawia async-job-lock-time."),
("Co robi silnik przy database-schema-update=false i schemacie w wersji 7.2?", ["Aktualizuje schemat", "Nie startuje i zgłasza niezgodność wersji", "Działa w trybie zgodności", "Usuwa tabele"], 1, "W teście: FlowableWrongDbException, version mismatch."),
("Gdzie są skrypty SQL do aktualizacji schematu?", ["Trzeba je pobrać ze strony Flowable Enterprise", "W pliku jar silnika, w org/flowable/db/upgrade", "Generuje je Hibernate", "W obrazie Dockera"], 1, "Osobno dla każdej obsługiwanej bazy."),
("Dlaczego warto mierzyć zaległe timery obok martwych jobów?", ["Bo martwych jobów nie da się policzyć", "Bo przy wyłączonym wykonawcy martwych jobów nie przybywa, a zaległe timery rosną", "Bo timery są droższe", "Bo tak wymaga Micrometer"], 1, "Pusta kolejka martwych jobów nie znaczy, że ktoś pracuje."),
("Jak tymczasowo zachować stary format zmiennych JSON po przejściu na Flowable 8?", ["Zostać na Spring Boot 3", "flowable.variable-json-mapper=jackson2", "Wyłączyć zmienne JSON", "Nie da się"], 1, "To przełącznik na czas przejścia z Jackson 2 na Jackson 3."),
],
)
