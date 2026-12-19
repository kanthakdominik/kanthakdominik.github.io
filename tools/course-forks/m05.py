import os, runpy
here = os.path.dirname(os.path.abspath(__file__))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm05_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=5, t="Kod: migracja na Operaton", short="Kod na Operaton", track="Kod i modele",
intro="Operaton udostępnia receptę OpenRewrite, która w kilkadziesiąt sekund przepisuje zależności, pakiety, właściwości i pliki ServiceLoadera. Ten moduł uruchamia ją na aplikacji zamówień: najpierw na sucho, potem naprawdę, czyta wynik plik po pliku i poprawia to, czego recepta nie zrobiła albo zrobiła po swojemu. Na końcu aplikacja buduje się na Operatonie 2.2.3, przechodzi testy i działa na bazie Camundy.",
lessons=[
("Recepta i dwa sposoby jej uruchomienia", r"""
<p>OpenRewrite to narzędzie do automatycznej refaktoryzacji kodu: parsuje źródła Javy, pliki Maven, YAML i XML, a potem stosuje do nich recepty, czyli opisane zmiany. Operaton utrzymuje własny zestaw recept w repozytorium <code>operaton/migrate-from-camunda-recipe</code>, publikowany w Maven Central jako <code>org.operaton:migrate-camunda-recipe</code>. Najważniejsze są trzy recepty zbiorcze:</p>
<table>
<thead><tr><th>Recepta</th><th>Dla kogo</th><th>Co zawiera</th></tr></thead>
<tbody>
<tr><td><code>org.operaton.rewrite.MigrateFromCamunda</code></td><td>Każdy projekt</td><td>Zależności, pakiety, typy, stałe i metody z „Camunda” w nazwie, deskryptory XML, pliki ServiceLoadera, przestarzałe API</td></tr>
<tr><td><code>org.operaton.rewrite.spring.MigrateSpringBootApplication</code></td><td>Aplikacje Spring Boot</td><td>Wszystko powyżej plus zmiana prefiksu właściwości <code>camunda.bpm</code> → <code>operaton.bpm</code></td></tr>
<tr><td><code>org.operaton.rewrite.quarkus.MigrateQuarkusApplication</code></td><td>Aplikacje Quarkus</td><td>Wszystko z pierwszej plus konfiguracja Quarkusa</td></tr>
</tbody>
</table>
<p>Receptę można uruchomić na dwa sposoby. Pierwszy to dopisanie wtyczki <code>rewrite-maven-plugin</code> do <code>pom.xml</code> i polecenie <code>mvn rewrite:run</code>. Drugi, wygodniejszy przy jednorazowej migracji, nie wymaga zmian w projekcie: współrzędne recepty i jej nazwę podaje się w linii poleceń. Zawsze warto zacząć od trybu <code>dryRun</code>, który niczego nie zmienia, a zapisuje planowane zmiany jako łatkę:</p>
""" + code('text', C['DRYRUN']) + r"""
<p>Recepta w wersji 1.0.1 przygotowała łatkę na 220 linii. Już na tym etapie widać dwie rzeczy, do których wrócimy: plik w <code>META-INF/services</code> zostanie przeniesiony pod nową nazwę, a nowe zależności dostaną wersję z linii 1.0.</p>
""" + frame('tip', 'Wskazówka', 'Czysta gałąź przed receptą', r"""<p>Uruchamiaj receptę na czystym drzewie roboczym, na osobnej gałęzi. Recepta zmienia pliki w miejscu, więc <code>git diff</code> jest najlepszym sposobem, żeby przeczytać, co zrobiła, a <code>git checkout .</code> najszybszym, żeby zacząć od nowa.</p>""") + r"""
"""),
("Przebieg na aplikacji zamówień", r"""
<p>Po suchym przebiegu uruchamiamy receptę naprawdę, tym samym poleceniem z celem <code>run</code>. Na aplikacji zamówień trwa to około 50 sekund, z czego większość to parsowanie źródeł. Recepta wypisuje, który jej element zmienił który plik:</p>
""" + code('text', C['RUN_LOG']) + r"""
<p>Dziesięć plików zmienionych, jeden przeniesiony. Warto przeczytać zmiany w trzech grupach, bo każda wymaga innego sprawdzenia:</p>
""" + code('diff', C['JAVA_DIFF']) + r"""
<ol>
<li><strong>Kod Javy.</strong> W każdym pliku zmieniły się tylko importy, z <code>org.camunda.bpm</code> na <code>org.operaton.bpm</code> i z <code>org.camunda.spin</code> na <code>org.operaton.spin</code>. Dotyczy to także klas wewnętrznych w <code>AuditPlugin</code>. Kod metod jest nietknięty, bo API zostało to samo.</li>
<li><strong>Konfiguracja.</strong> Prefiks w <code>application.yaml</code> zmienił się na <code>operaton.bpm</code>, a pakiety w <code>camunda.cfg.xml</code> na nowe. Sama nazwa pliku <code>camunda.cfg.xml</code> została, bo test wskazuje go po nazwie.</li>
<li><strong>Pliki zasobów.</strong> Plik ServiceLoadera ma nową nazwę <code>org.operaton.spin.spi.DataFormatConfigurator</code>. Jego treść to nazwa naszej klasy <code>shop.JsonConfigurator</code>, która nie zmieniła pakietu, więc jest poprawna.</li>
</ol>
""" + frame('c7', 'Operaton', 'Znany problem z plikami ServiceLoadera', r"""<p>Dokumentacja recepty opisuje przypadek, w którym plik ServiceLoadera zawiera nazwę klasy z pakietu Camundy, na przykład wbudowanego dostawcy formatu danych. Wtedy recepta zmienia nazwę pliku, ale nie jego treść, i klasa nie zostanie znaleziona. Po każdym przebiegu szukaj w logu ostrzeżeń od <code>RenameServiceLoader</code> i otwórz każdy przeniesiony plik.</p>""") + r"""
"""),
("Wersje, których recepta nie zgadnie", r"""
<p>Najważniejsza zmiana w <code>pom.xml</code> wygląda niewinnie, ale ma dwa problemy:</p>
""" + code('diff', C['POM_DIFF']) + r"""
<ol>
<li><strong>Wersja 1.0.3 na sztywno.</strong> Recepta 1.0.1 wpisuje wersję BOM z linii 1.0, która w grudniu 2026 roku jest już bez wsparcia. Zamiast <code>${camunda.version}</code> pojawia się stała liczba, więc wersję trzeba ustawić ręcznie na tę, na którą migrujesz.</li>
<li><strong>Osierocona właściwość.</strong> <code>camunda.version</code> zostaje w sekcji <code>properties</code> z wartością 7.24.0, choć nic jej już nie używa. To nie psuje budowania, ale myli każdego, kto za rok otworzy ten plik. Zamień ją na <code>operaton.version</code> i użyj w BOM.</li>
</ol>
<p>Po podniesieniu BOM do 2.2.3, a Spring Boota do 4.1.4 (moduł 4), kod główny się kompiluje, ale testy nie:</p>
""" + code('text', C['TEST_ERR']) + r"""
<p>Klasy do atrap w testach, <code>Mocks</code> i <code>MockExpressionManager</code>, w Operatonie zmieniły pakiet: z <code>engine.test.mock</code> na <code>engine.impl.mock</code>. Recepta w głównej gałęzi repozytorium już to obsługuje, ale wydana wersja 1.0.1 jeszcze nie. Poprawka jest ręczna i dotyczy dwóch miejsc:</p>
""" + code('diff', C['MOCK_FIX']) + frame('c7', 'Operaton 1.x', 'Rozszerzenie JUnit 5 w innym artefakcie', r"""<p>Jeśli migrujesz najpierw na linię 1.x, trafisz na jeszcze jeden błąd. Recepta zamienia <code>camunda-bpm-junit5</code> na <code>operaton-bpm-junit5</code>, ale w Operatonie 1.1.5 ten artefakt nie zawiera klasy <code>ProcessEngineExtension</code>:</p>""" + code('text', C['TEST_ERR_1x']) + r"""<p>W linii 1.x rozszerzenie jest w artefakcie silnika z klasyfikatorem <code>junit5</code>. W 2.2.3 <code>operaton-bpm-junit5</code> zależy już od niego sam i ten problem znika:</p>""" + code('xml', C['JUNIT_1x'])) + r"""
"""),
("Prefiks operaton.bpm i konfiguracja poza repozytorium", r"""
<p>Recepta dla Spring Boota zmienia prefiks właściwości w plikach <code>application*.yaml</code> i <code>application*.properties</code>. Co się stanie, jeśli jakaś właściwość zostanie ze starym prefiksem? Sprawdziliśmy to, uruchamiając zmigrowaną aplikację na pustej bazie z dawnym plikiem konfiguracji:</p>
""" + code('text', C['PREFIX_EXP']) + r"""
<p>Aplikacja wystartowała bez ostrzeżenia, ale konto administratora nie powstało. Spring Boot nie zgłasza nieznanych właściwości, a Operaton czyta tylko <code>operaton.bpm.*</code>. Ten sam los spotka każdą inną właściwość: liczbę wątków job executora, poziom historii, ustawienia autoryzacji. Na bazie z danymi z Camundy konto administratora już istnieje, więc problem łatwo przeoczyć w teście na kopii produkcji.</p>
<table>
<thead><tr><th>Gdzie jeszcze szukać starego prefiksu</th><th>Postać</th><th>Czy recepta to widzi</th></tr></thead>
<tbody>
<tr><td>Pliki <code>application*.yaml</code> w repozytorium</td><td><code>camunda.bpm.job-execution...</code></td><td>Tak</td></tr>
<tr><td>Zmienne środowiskowe w Docker Compose, Helm, Kubernetes</td><td><code>CAMUNDA_BPM_ADMIN_USER_ID</code></td><td>Nie</td></tr>
<tr><td>Zewnętrzna konfiguracja: Config Server, Vault, ConfigMap</td><td><code>camunda.bpm.*</code></td><td>Nie</td></tr>
<tr><td>Parametry uruchomienia w skryptach</td><td><code>--camunda.bpm.database.schema-update=false</code></td><td>Nie</td></tr>
<tr><td>Adnotacje i kod czytający właściwości</td><td><code>@Value("${camunda.bpm...}")</code></td><td>Nie zawsze</td></tr>
</tbody>
</table>
""" + frame('warn', 'Uwaga', 'Zmienne środowiskowe to też właściwości', r"""<p>Spring Boot zamienia zmienną <code>CAMUNDA_BPM_DATABASE_SCHEMA_UPDATE</code> na właściwość <code>camunda.bpm.database.schema-update</code>. Po migracji na Operaton taka zmienna w manifeście wdrożenia przestaje działać, a silnik wraca do wartości domyślnej. Przejrzyj wszystkie manifesty wdrożeń i zamień <code>CAMUNDA_BPM_</code> na <code>OPERATON_BPM_</code>.</p>""") + r"""
"""),
("Zielony build i lista kontrolna", r"""
<p>Po dwóch ręcznych poprawkach, wersji BOM i pakietu atrap, build przechodzi:</p>
""" + code('text', C['GREEN']) + r"""
<p>Cała migracja kodu aplikacji zamówień na Operaton to 23 zmienione linie w dziewięciu plikach i jeden przeniesiony plik. Recepta zrobiła około 90% pracy. Pozostałe 10% to miejsca, w których wiedza o konkretnej wersji Operatona jest ważniejsza niż mechaniczne przepisanie nazw. Aplikacja zbudowana w ten sposób wystartowała na bazie Camundy 7.24, dokończyła zamówienie zaczęte przez Camundę, a konfigurator JSON z pliku ServiceLoadera zadziałał, co widać w logu po linii <code>JSON configurator applied</code>.</p>
<p>Ta sama kolejność sprawdzi się w każdym projekcie:</p>
<ol>
<li><strong>Gałąź i czyste drzewo.</strong> Osobna gałąź, brak niezatwierdzonych zmian.</li>
<li><strong>Suchy przebieg.</strong> <code>dryRun</code> i przeczytanie łatki, szczególnie pliku <code>pom.xml</code> i przeniesionych plików.</li>
<li><strong>Przebieg właściwy i commit.</strong> Wynik recepty jako osobny commit, bez ręcznych poprawek.</li>
<li><strong>Wersje.</strong> BOM na docelową wersję, usunięcie osieroconych właściwości, Spring Boot zgodny z linią Operatona.</li>
<li><strong>Kompilacja i testy.</strong> Poprawki pakietów, których recepta nie zna, każda jako osobny, opisany commit.</li>
<li><strong>Pliki ServiceLoadera.</strong> Otwarcie każdego przeniesionego pliku i sprawdzenie treści.</li>
<li><strong>Konfiguracja poza repozytorium.</strong> Zmienne środowiskowe i zewnętrzne źródła konfiguracji z prefiksem <code>camunda.bpm</code>.</li>
<li><strong>Start na kopii bazy produkcyjnej.</strong> Logi startu, test jednego pełnego przejścia procesu, sprawdzenie, że pluginy i konfiguratory się wykonały.</li>
</ol>
"""),
],
quiz=[
("Którą receptę Operatona wybrać dla aplikacji Spring Boot?", ["MigrateFromCamunda", "spring.MigrateSpringBootApplication", "quarkus.MigrateQuarkusApplication", "ChangePackage"], 1, "Zawiera wszystko z MigrateFromCamunda plus zmianę prefiksu właściwości."),
("Co robi tryb dryRun?", ["Uruchamia aplikację", "Zapisuje planowane zmiany jako łatkę, niczego nie zmieniając", "Kompiluje projekt", "Wysyła raport do Operatona"], 1, "Łatka trafia do target/rewrite/rewrite.patch."),
("Jaką wersję BOM wpisała recepta 1.0.1?", ["${camunda.version}", "1.0.3 na sztywno", "2.2.3", "Najnowszą z Maven Central"], 1, "Wersję trzeba ręcznie ustawić na docelową."),
("Dlaczego testy się nie skompilowały po migracji na 2.2.3?", ["Brak JUnit", "Mocks i MockExpressionManager są w Operatonie w pakiecie engine.impl.mock", "Zła wersja Javy", "Recepta usunęła testy"], 1, "Poprawka jest w głównej gałęzi recepty, ale nie w wydaniu 1.0.1."),
("Co się stało po uruchomieniu Operatona z właściwościami camunda.bpm na pustej bazie?", ["Błąd startu", "Start bez ostrzeżenia, konto administratora nie powstało", "Ostrzeżenie w logu", "Operaton przepisał właściwości"], 1, "Właściwości ze starym prefiksem są po cichu ignorowane."),
("Czego recepta nie zmieni?", ["Importów w Javie", "Zmiennych środowiskowych CAMUNDA_BPM_* w manifestach wdrożeń", "application.yaml", "camunda.cfg.xml"], 1, "Manifesty Docker, Helm i Kubernetes trzeba przejrzeć ręcznie."),
("W którym artefakcie jest ProcessEngineExtension w Operatonie 1.1.5?", ["operaton-bpm-junit5", "operaton-engine z klasyfikatorem junit5", "operaton-bpm-assert", "operaton-test"], 1, "W 2.2.3 operaton-bpm-junit5 sam zależy od tego artefaktu."),
],
)
