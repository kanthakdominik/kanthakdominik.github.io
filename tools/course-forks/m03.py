import os, runpy
here = os.path.dirname(os.path.abspath(__file__))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm03_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=3, t="Inwentaryzacja systemu na Camundzie 7", short="Inwentaryzacja", track="Przygotowanie",
intro="Automat zmieni nazwy pakietów w kodzie Javy, ale nie wie, co jeszcze w systemie zależy od Camundy: pliki w META-INF, konfiguracja, skrypty w modelach, zmienne zapisane w bazie z nazwami klas, klienci REST w innych repozytoriach. Ten moduł buduje krótki skrypt inwentaryzacji i zestaw zapytań SQL, uruchamia je na aplikacji zamówień i jej bazie, a na końcu zamienia wyniki w listę ryzyk, z której korzystają kolejne moduły.",
lessons=[
("Co spisać przed migracją", r"""
<p>Inwentaryzacja to odpowiedź na jedno pytanie: które miejsca w systemie przestaną działać, gdy pakiety <code>org.camunda</code> znikną z classpath, a silnik zacznie się nazywać inaczej. Najlepiej robić ją narzędziem, a nie z pamięci, bo najgroźniejsze są miejsca, o których nikt w zespole już nie pamięta. Spisujemy sześć kategorii:</p>
<table>
<thead><tr><th>Kategoria</th><th>Co sprawdzamy</th><th>Kto to przepisze</th></tr></thead>
<tbody>
<tr><td>Zależności</td><td>Artefakty <code>org.camunda</code> w <code>pom.xml</code> i Gradle, także rozszerzenia społeczności</td><td>Recepta, z wyjątkami</td></tr>
<tr><td>Kod Javy</td><td>Importy według pakietów, szczególnie API wewnętrzne <code>impl</code></td><td>Recepta, ale API wewnętrzne może się różnić</td></tr>
<tr><td>Pliki poza Javą</td><td><code>META-INF/services</code>, <code>processes.xml</code>, <code>bpm-platform.xml</code>, <code>camunda.cfg.xml</code>, właściwości Spring Boota</td><td>Częściowo recepta, częściowo ręcznie</td></tr>
<tr><td>Modele</td><td>Atrybuty <code>camunda:</code>, skrypty, odwołania do klas</td><td>Zwykle bez zmian, ale skrypty wymagają sprawdzenia</td></tr>
<tr><td>Klienci zewnętrzni</td><td>Workery zadań zewnętrznych, wywołania <code>/engine-rest</code>, frontend</td><td>Ręcznie, często w innych repozytoriach</td></tr>
<tr><td>Baza danych</td><td>Wersja schematu, trwające instancje, zadania, zmienne z nazwami klas, obce tabele</td><td>Nikt, to trzeba zaplanować</td></tr>
</tbody>
</table>
<p>Dwie ostatnie kategorie są najczęściej pomijane, bo nie widać ich w repozytorium aplikacji. Worker w Pythonie albo aplikacja React wołająca REST Camundy mogą leżeć w zupełnie innym miejscu, a dane w bazie żyją dłużej niż kod, który je zapisał.</p>
""" + frame('tip', 'Wskazówka', 'Inwentaryzacja to także dokumentacja', r"""<p>Wynik inwentaryzacji przydaje się nie tylko do migracji. To pierwszy od lat aktualny opis tego, jak system korzysta z silnika. Zapisz go w repozytorium obok kodu i aktualizuj przy następnych zmianach.</p>""") + r"""
"""),
("Zależności i importy", r"""
<p>Skrypt inwentaryzacji jest celowo prosty: to kilka poleceń <code>grep</code> i <code>find</code>, które da się uruchomić w każdym repozytorium bez instalowania czegokolwiek. Pełny skrypt wygląda tak:</p>
""" + code('bash', C['SCRIPT']) + r"""
<p>Uruchomiony na aplikacji zamówień, w dwóch pierwszych sekcjach pokazuje zależności i importy:</p>
""" + code('text', C['OUT_CODE']) + r"""
<ol>
<li><strong>Zależności.</strong> Osiem artefaktów, w tym BOM. Każdy z nich ma odpowiednik w obu forkach, ale nie zawsze pod oczywistą nazwą: w module 5 zobaczymy, że w Operatonie rozszerzenie JUnit 5 jest w innym artefakcie niż w Camundzie. Jeśli w tej sekcji pojawią się rozszerzenia społeczności, na przykład <code>camunda-platform-7-mockito</code> albo <code>camunda-process-test-coverage</code>, zaznacz je osobno, bo recepty forków ich nie przepisują.</li>
<li><strong>Importy.</strong> Liczba importów według pakietów pokazuje, jak głęboko kod sięga w silnik. Pakiety <code>engine</code>, <code>delegate</code>, <code>runtime</code> i <code>variable</code> to publiczne API, którego forki pilnują. Pakiety testowe to osobna grupa, bo w forkach są w innych artefaktach.</li>
<li><strong>Wersja w zmiennej.</strong> BOM używa właściwości <code>${camunda.version}</code>. To ważne, bo recepty traktują wersję różnie: jedna wpisuje ją na sztywno, druga zmienia nazwę właściwości. Moduły 5 i 6 pokazują oba przypadki.</li>
</ol>
"""),
("API wewnętrzne i pliki poza Javą", r"""
<p>Kolejne sekcje wyniku dotyczą miejsc, w których migracja najczęściej się sypie: klas z pakietów wewnętrznych i plików, których narzędzie do refaktoryzacji Javy nie czyta jak kodu.</p>
""" + code('text', C['OUT_REST']) + r"""
<p>Plik <code>AuditPlugin.java</code> używa klas z pakietów <code>impl</code>: <code>AbstractProcessEnginePlugin</code>, <code>ProcessEngineConfigurationImpl</code> i obsługi zdarzeń historii. W Camundzie 7 to był powszechny sposób rozszerzania silnika, ale formalnie nie było to publiczne API. Forki mają prawo je zmieniać i robią to: Operaton 2.1 usunął statyczne pola <code>INSTANCE</code> z kilku klas wewnętrznych, a Operaton 2.2 zmienił zachowanie <code>Context.getProcessEngineConfiguration()</code> w ramach adnotacji nullability. Każdy plik z tej sekcji trzeba po migracji przejrzeć ręcznie i przetestować.</p>
<table>
<thead><tr><th>Plik</th><th>Dlaczego jest ryzykowny</th><th>Co się z nim dzieje w migracji</th></tr></thead>
<tbody>
<tr><td><code>META-INF/services/org.camunda.spin.spi.DataFormatConfigurator</code></td><td>Nazwa pliku jest nazwą interfejsu, a interfejs zmienia pakiet</td><td>Operaton zmienia nazwę pliku, CIB seven nie; w obu przypadkach błąd nie zatrzymuje startu</td></tr>
<tr><td><code>application.yaml</code> z <code>camunda.bpm</code></td><td>Właściwości bez pasującego prefiksu są po cichu ignorowane</td><td>Operaton wymaga <code>operaton.bpm</code>, CIB seven zostawia <code>camunda.bpm</code></td></tr>
<tr><td><code>camunda.cfg.xml</code> w testach</td><td>Nazwy klas w XML</td><td>Obie recepty zmieniają pakiety w plikach XML</td></tr>
</tbody>
</table>
""" + frame('warn', 'Uwaga', 'Ciche błędy są najgorsze', r"""<p>Nieprzemianowany plik w <code>META-INF/services</code> albo właściwość ze starym prefiksem nie powodują błędu startu. Aplikacja wstaje, a konfiguracja po prostu nie działa. W laboratorium nasz konfigurator JSON po migracji na CIB seven przestał się wykonywać i nic o tym nie powiedziało. Dlatego inwentaryzacja wypisuje te pliki osobno, a moduł 11 pokazuje, jak je sprawdzić testem.</p>""") + r"""
"""),
("Modele procesów", r"""
<p>Piąta sekcja wyniku liczy atrybuty <code>camunda:</code> w każdym pliku BPMN, DMN i CMMN oraz wypisuje skrypty i odwołania do klas:</p>
""" + code('text', "== 5. Process models\n./src/main/resources/order.bpmn: camunda:asyncBefore×1 camunda:candidateGroups×1\n    camunda:delegateExpression×1 camunda:historyTimeToLive×1 camunda:topic×1 camunda:type×1") + r"""
<p>Dla migracji na fork ta sekcja przynosi zwykle dobrą wiadomość: oba forki czytają przestrzeń nazw <code>camunda:</code>, więc modele zostają bez zmian. Sprawdziliśmy to na żywo: definicja procesu wdrożona przez Camundę działała dalej na Operatonie i na CIB seven, a ten sam plik wdrożony od nowa nie stworzył nowej wersji. Są jednak trzy rzeczy, które warto w modelach wyłapać:</p>
<ol>
<li><strong>Skrypty.</strong> Atrybut <code>scriptFormat</code> mówi, w jakim języku jest skrypt. JavaScript w Camundzie 7 na Javie 17 i 21 nie działa bez dodatkowego silnika skryptów, a forki przeszły na GraalJS w nowszych wersjach. CIB seven 3.0 zmienia też typ liczb w skryptach JavaScript i domyślnie blokuje część wyrażeń. Każdy skrypt w modelu to pozycja do testu.</li>
<li><strong>Odwołania do klas.</strong> <code>camunda:class</code> z nazwą klasy z pakietu <code>org.camunda</code> przestanie działać po migracji, bo takiej klasy już nie będzie. To rzadkie, ale zdarza się przy wbudowanych listenerach albo klasach z rozszerzeń.</li>
<li><strong>Zasoby zewnętrzne.</strong> <code>camunda:resource</code> wskazuje plik skryptu albo formularza. Te pliki trzeba przenieść razem z modelem.</li>
</ol>
""" + frame('c7', 'Operaton', 'Dwie przestrzenie nazw', r"""<p>Operaton ma własną przestrzeń <code>http://operaton.org/schema/1.0/bpmn</code>, ale czyta też <code>camunda:</code>. Przepisywanie modeli nie jest potrzebne do migracji. Moduł 7 pokazuje, kiedy warto to zrobić i co wtedy dzieje się z modelerem.</p>""") + r"""
"""),
("Baza danych i dane w ruchu", r"""
<p>Kod można przepisać w jeden dzień, ale dane w bazie zostają. Drugi element inwentaryzacji to kilka zapytań SQL, które pokazują, co nowy silnik zastanie w bazie w chwili przełączenia:</p>
""" + code('sql', C['SQL']) + r"""
<p>Na bazie aplikacji zamówień, w stanie tuż przed migracją, wynik wygląda tak:</p>
""" + code('text', C['OUT_SQL']) + r"""
<ol>
<li><strong>Wersja schematu 7.24.0.</strong> To warunek wstępny obu forków. Starsza baza wymaga najpierw aktualizacji w obrębie Camundy 7, co omawia moduł 4.</li>
<li><strong>Trzy zadania czekają.</strong> Dwa timery i jedna kontynuacja asynchroniczna zostaną wykonane już przez nowy silnik, w jego wątkach i z jego klasami. Jeśli handler zadania zależy od kodu, który migracja zmieniła, tu wyjdzie błąd.</li>
<li><strong>Zmienne <code>serializable</code> z nazwą klasy.</strong> Trzy zmienne typu <code>shop.Order</code> zapisane serializacją Javy. Nasza klasa leży w pakiecie aplikacji, więc migracja jej nie zmienia, ale gdyby była w pakiecie <code>org.camunda</code>, nowy silnik nie odczytałby zmiennej. Moduł 9 sprawdza ten przypadek na żywo.</li>
<li><strong>Brak obcych tabel.</strong> Ostatnie zapytanie pokazuje tabele bez prefiksu <code>ACT_</code>. W naszej bazie przed migracją nie ma żadnej, po starcie CIB seven 2.2 pojawiło się ich dziewięć. Warto znać stan wyjściowy, żeby po migracji wiedzieć, co dodał nowy silnik.</li>
</ol>
"""),
("Lista ryzyk z inwentaryzacji", r"""
<p>Ostatni krok zamienia wyniki skryptu i zapytań w listę ryzyk. Każda pozycja dostaje ocenę i moduł kursu, który ją rozwiązuje. Dla aplikacji zamówień lista wygląda tak:</p>
<table>
<thead><tr><th>Pozycja</th><th>Ryzyko</th><th>Dlaczego</th><th>Moduł</th></tr></thead>
<tbody>
<tr><td>8 zależności <code>org.camunda</code></td><td>Niskie</td><td>Recepty mają mapowanie, trzeba sprawdzić wersje i artefakty testowe</td><td>5, 6</td></tr>
<tr><td>Importy z publicznego API</td><td>Niskie</td><td>Zmiana pakietu robiona automatycznie</td><td>5, 6</td></tr>
<tr><td><code>AuditPlugin</code> z klasami <code>impl</code></td><td>Średnie</td><td>API wewnętrzne może się różnić między forkami i wersjami</td><td>5, 6, 11</td></tr>
<tr><td>Plik w <code>META-INF/services</code></td><td>Wysokie</td><td>Cichy błąd, konfigurator przestaje działać bez komunikatu</td><td>5, 6, 11</td></tr>
<tr><td><code>application.yaml</code> z prefiksem <code>camunda.bpm</code></td><td>Średnie</td><td>W Operatonie stare właściwości są ignorowane</td><td>5, 7</td></tr>
<tr><td>Model <code>order.bpmn</code></td><td>Niskie</td><td>Tylko standardowe atrybuty, bez skryptów</td><td>7</td></tr>
<tr><td><code>ShipWorker</code> z klientem zadań zewnętrznych</td><td>Średnie</td><td>Klient może zostać na starej bibliotece, trzeba zdecydować</td><td>10</td></tr>
<tr><td>3 trwające instancje, 3 zadania</td><td>Średnie</td><td>Muszą zostać dokończone przez nowy silnik</td><td>8, 9</td></tr>
<tr><td>Zmienne z serializacją Javy</td><td>Średnie</td><td>Nazwy klas w bazie</td><td>9</td></tr>
<tr><td>Testy z <code>camunda-bpm-assert</code></td><td>Średnie</td><td>Artefakty testowe forków są inaczej podzielone</td><td>11</td></tr>
</tbody>
</table>
<p>W prawdziwym systemie lista będzie dłuższa, ale schemat zostaje: pozycje o wysokim ryzyku to te, które psują się po cichu, a nie te, które dają błąd kompilacji. Błąd kompilacji jest najlepszym, co może się zdarzyć w migracji, bo widać go od razu.</p>
""" + frame('prod', 'Z życia projektu', 'Szukaj poza repozytorium', r"""<p>Zapytaj zespoły, które integrują się z procesem, czy wołają REST silnika. Przejrzyj konfigurację bramki API albo logi dostępu pod kątem ścieżki <code>/engine-rest</code>. Klient, o którym nikt nie wiedział, ujawnia się zwykle w pierwszej godzinie po przełączeniu, gdy zmienia się adres albo uwierzytelnianie.</p>""") + r"""
"""),
],
quiz=[
("Którą kategorię inwentaryzacji najczęściej się pomija?", ["Zależności Maven", "Klientów zewnętrznych i dane w bazie", "Importy", "Testy"], 1, "Nie widać ich w repozytorium aplikacji."),
("Dlaczego klasy z pakietów impl są ryzykowne?", ["Są płatne", "To API wewnętrzne, które forki mogą zmieniać", "Nie kompilują się na Javie 21", "Recepty je usuwają"], 1, "Operaton 2.1 i 2.2 zmieniły już część API wewnętrznego."),
("Co się dzieje, gdy plik w META-INF/services ma starą nazwę interfejsu?", ["Aplikacja nie wstaje", "Klasa nie jest ładowana i nic o tym nie mówi", "Recepta zgłasza błąd", "Silnik przechodzi w tryb awaryjny"], 1, "To cichy błąd."),
("Czy modele BPMN z atrybutami camunda: trzeba przepisać przy migracji na fork?", ["Tak, zawsze", "Nie, oba forki czytają przestrzeń camunda:", "Tylko w CIB seven", "Tylko pliki DMN"], 1, "Modele zostają bez zmian; uwagę wymagają skrypty i odwołania do klas."),
("Co mówi kolumna TEXT2_ w ACT_RU_VARIABLE dla zmiennej serializable?", ["Rozmiar", "Nazwę klasy obiektu", "Datę zapisu", "Właściciela"], 1, "Dla serializacji Javy to nazwa klasy, np. shop.Order."),
("Które pozycje dostają wysokie ryzyko?", ["Te, które dają błąd kompilacji", "Te, które psują się po cichu", "Zależności z BOM", "Modele bez skryptów"], 1, "Błąd kompilacji widać od razu, cichy błąd nie."),
],
)
