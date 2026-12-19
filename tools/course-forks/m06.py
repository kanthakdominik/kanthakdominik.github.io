import os, runpy
here = os.path.dirname(os.path.abspath(__file__))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm06_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=6, t="Kod: migracja na CIB seven", short="Kod na CIB seven", track="Kod i modele",
intro="CIB seven daje do migracji jedną receptę OpenRewrite zapisaną w pliku YAML. Działa inaczej niż recepta Operatona: nie jest artefaktem w Maven Central, nie zmienia prefiksu właściwości i ma własne przyzwyczajenia przy wyborze starterów. Ten moduł uruchamia ją na tej samej aplikacji zamówień, czyta znaczniki, które zostawia w pom.xml, poprawia startery pod wybraną linię CIB seven i dochodzi do zielonego builda na wersji 2.2.0.",
lessons=[
("Jedna recepta w jednym pliku YAML", r"""
<p>Recepta CIB seven mieszka w repozytorium <code>cibseven/cibseven-migration</code> jako plik <code>replace-camunda-with-cibseven.yml</code>. To deklaratywna recepta OpenRewrite: nie zawiera kodu, tylko listę wbudowanych recept z parametrami. Ma około 2100 linii, ale jej budowa jest prosta i warto ją raz przejrzeć, zanim się ją uruchomi:</p>
""" + code('yaml', C['RECIPE_HEAD']) + r"""
<table>
<thead><tr><th>Część pliku</th><th>Co robi</th><th>Na co uważać</th></tr></thead>
<tbody>
<tr><td>Właściwości Maven</td><td>Zmienia <code>camunda.version</code> na <code>cibseven.version</code> i wpisuje 2.2.0, podobnie dla kilku innych nazw właściwości</td><td>Wersja jest stała. Jeśli celujesz w 3.0, trzeba ją zmienić ręcznie</td></tr>
<tr><td><code>spring.version</code></td><td>Ustawia 7.0.6, czyli Spring Framework 7</td><td>Dotyczy projektów, które ustawiają tę właściwość same. Spring 7 to świat Spring Boota 4, więc w aplikacji na Boocie 3.5 taka zmiana jest błędem</td></tr>
<tr><td>Zależności</td><td>191 par „stary artefakt → nowy” dla zależności i tyle samo dla <code>dependencyManagement</code></td><td>Startery Spring Boota zamieniane są na warianty z sufiksem <code>-4</code> (lekcja 3)</td></tr>
<tr><td>Pakiety i typy</td><td><code>ChangePackage</code> i <code>ChangeType</code> z <code>org.camunda</code> na <code>org.cibseven</code>, rekurencyjnie, plus kilka wyjątków dla rozszerzeń społeczności (mockito, process test coverage)</td><td>Dotyczy też Twoich klas, jeśli ktoś kiedyś umieścił je w pakiecie <code>org.camunda...</code></td></tr>
<tr><td>XML i YAML</td><td><code>FindAndReplace</code> wyrażeniem <code>org\.camunda(?!\.feel)</code> we wszystkich plikach <code>*.xml</code>, <code>*.yml</code>, <code>*.yaml</code></td><td>Silnik FEEL zostaje w pakiecie <code>org.camunda.feel</code>, bo CIB seven używa go bez zmiany nazwy. Każdy inny napis <code>org.camunda</code> w tych plikach zostanie zamieniony, także w komentarzach</td></tr>
<tr><td>META-INF/services</td><td>Zmienia treść wszystkich plików i nazwę dwóch konkretnych: dostawcy silnika dla REST i resolvera EL aplikacji procesowej</td><td>Inne pliki, na przykład konfigurator Spin, zostają pod starą nazwą (lekcja 4)</td></tr>
</tbody>
</table>
""" + frame('c7', 'CIB seven', 'Czego w tej recepcie nie ma', r"""<p>Recepta nie dotyka prefiksu właściwości Spring Boota. To akurat dobrze: CIB seven nadal czyta <code>camunda.bpm.*</code>, bo stała <code>CamundaBpmProperties.PREFIX</code> nie zmieniła wartości. W Operatonie zmiana prefiksu była obowiązkowa, tutaj byłaby błędem.</p>""") + r"""
"""),
("Uruchomienie i znaczniki w pom.xml", r"""
<p>README projektu podaje polecenie z adresem pliku na GitHub Pages. Druga możliwość to pobrana kopia pliku. Oba warianty działają, ale kopia musi leżeć poza katalogiem projektu, o czym za chwilę:</p>
""" + code('text', C['RUN_CMD']) + r"""
<p>Na aplikacji zamówień recepta pracowała 25 sekund, o połowę krócej niż recepta Operatona. Wynik w logu wygląda znajomo:</p>
""" + code('text', C['RUN_LOG']) + r"""
<p>Pierwsza linia logu to ostrzeżenie o nieudanym pobraniu <code>camunda-bom:2.2.0</code>. Recepta zmienia grupę i artefakt BOM w dwóch krokach, a pomiędzy nimi próbuje pobrać pośrednią, nieistniejącą kombinację. Ślad tego zostaje w samym <code>pom.xml</code>:</p>
""" + code('diff', C['POM_MARKERS']) + r"""
<p>Napisy w postaci <code>&lt;!--~~(...)~~&gt;--&gt;</code> to znaczniki OpenRewrite. Są komentarzami XML, więc Maven je ignoruje i build się od nich nie psuje. Mówią jednak dwie rzeczy: przy BOM, że recepta nie mogła rozwiązać zależności w trakcie pracy, a przy każdej zależności bez wersji, że w chwili przepisywania nie znała jej wersji z BOM. Końcowe współrzędne są poprawne. Znaczniki trzeba usunąć ręcznie, bo inaczej zostaną w repozytorium na zawsze.</p>
""" + frame('warn', 'Uwaga', 'Kopia recepty w projekcie przepisze samą siebie', r"""<p>README pokazuje też konfigurację wtyczki z <code>${project.basedir}/replace-camunda-with-cibseven.yml</code>. Jeśli tak zrobisz, recepta potraktuje swój plik jak każdy inny plik YAML w projekcie:</p>""" + code('text', C['SELF_REWRITE']) + r"""<p>W pliku recepty wszystkie <code>org.camunda</code> zamieniły się na <code>org.cibseven</code>, więc drugie uruchomienie nie miałoby już czego szukać. Trzymaj kopię w <code>/tmp</code> albo w osobnym repozytorium narzędzi, nigdy w migrowanym projekcie.</p>""") + r"""
"""),
("Startery z sufiksem -4 i wybór linii", r"""
<p>Recepta zamienia startery Spring Boota na warianty z sufiksem <code>-4</code>, czyli przeznaczone dla Spring Boota 4. W wersji 2.2.0 CIB seven wydaje dwa komplety starterów, bo ta linia obsługuje oba Booty. Aplikacja zamówień stoi na Spring Boocie 3.5.8 i po samej recepcie kompiluje się, ale nie wstaje:</p>
""" + code('text', """$ java -jar target/orders-1.0.jar
Exception in thread "main" java.lang.NoClassDefFoundError:
  org/springframework/boot/web/servlet/support/ApplicationServletEnvironment
...
Caused by: java.lang.ClassNotFoundException:
  org.springframework.boot.web.servlet.support.ApplicationServletEnvironment""") + r"""
<p>Kompilacja przechodzi, bo nasz kod nie używa klas, które się zmieniły. Błąd wychodzi dopiero przy starcie, gdy starter dla Boota 4 sięga po klasę, która w Boocie 3.5 leży w innym pakiecie. Właściwy starter zależy od tego, na jaką linię CIB seven migrujesz:</p>
<table>
<thead><tr><th>Linia CIB seven</th><th>Spring Boot aplikacji</th><th>Startery</th><th>Uwagi</th></tr></thead>
<tbody>
<tr><td>2.1.x</td><td>3.5</td><td>Bez sufiksu</td><td>Oparta na Camundzie 7.24, wsparcie do maja 2027</td></tr>
<tr><td>2.2.x</td><td>3.5</td><td>Bez sufiksu, recepta wymaga poprawki</td><td>Najkrótsza droga z Camundy 7.24 na Boocie 3.5, wsparcie do listopada 2027</td></tr>
<tr><td>2.2.x</td><td>4.0</td><td>Z sufiksem <code>-4</code>, tak jak wpisuje recepta</td><td>Jedyny przypadek, w którym wynik recepty jest od razu właściwy</td></tr>
<tr><td>3.0.x</td><td>4.1</td><td>Bez sufiksu, ale ciągną Spring Boota 4</td><td>Linia <code>-4</code> zniknęła, bo Boot 3 nie jest już obsługiwany. Do tego Jackson 3, json-path 3.0.0, brak starych webapps (moduł 4)</td></tr>
</tbody>
</table>
<p>W naszym laboratorium wybraliśmy wariant drugi: CIB seven 2.2.0 na tym samym Spring Boocie 3.5.8. Wymagał usunięcia sufiksu z dwóch starterów, <code>rest</code> i <code>webapp</code>. Migracja na 3.0 jest osobnym krokiem i najlepiej zrobić ją dopiero po przełączeniu produkcji na fork, tak jak opisuje moduł 4.</p>
""" + frame('c7', 'CIB seven 3.0', 'Ten sam kod, inne wymagania', r"""<p>Na wersji 3.0.0 z Spring Boot 4.1.4 aplikacja zamówień wymagała jeszcze dwóch zmian: właściwości <code>&lt;json-path.version&gt;3.0.0&lt;/json-path.version&gt;</code>, bo bez niej start kończy się błędem <code>SPIN/JACKSON-JSON-01018</code>, oraz przepisania konfiguratora JSON na Jacksona 3, w którym nie ma już <code>registerModule</code> na gotowym obiekcie i mapper trzeba przebudować metodą <code>rebuild()</code>.</p>""") + r"""
"""),
("Czego recepta nie robi", r"""
<p>Po poprawce starterów aplikacja startuje i obsługuje zamówienia. Dwie rzeczy nie działają jednak tak, jak przed migracją, i obie są ciche.</p>
<h3>Plik ServiceLoadera konfiguratora Spin</h3>
<p>Recepta zmieniła interfejs, który implementuje nasz <code>JsonConfigurator</code>, ale nie zmieniła nazwy pliku, w którym jest on zarejestrowany. ServiceLoader szuka pliku nazwanego jak nowy interfejs, nie znajduje go i konfigurator po prostu się nie ładuje:</p>
""" + code('text', C['SERVICES']) + r"""
<p>Bez konfiguratora JSON nie ma modułu dat Javy w mapperze Spin, więc pierwsza zmienna z datą w formacie JSON zakończy się błędem albo zapisze się inaczej niż wcześniej. Taka usterka wychodzi zwykle dopiero na produkcji. Sprawdź katalog <code>META-INF/services</code> w każdym module i zmień nazwę każdego pliku, który zaczyna się od <code>org.camunda</code>.</p>
<h3>Sekret klienta webowego</h3>
<p>Starter <code>webapp</code> w CIB seven 2.2 zawiera nowy klient webowy, który przy starcie wymaga sekretu do podpisywania tokenów JWT. Bez niego aplikacja nie wstaje:</p>
""" + code('text', C['JWT']) + r"""
<p>Sekret musi mieć co najmniej 155 znaków i być poprawnym tekstem base64. Nie wpisuj go do <code>application.yaml</code> w repozytorium: przekaż go zmienną środowiskową albo z magazynu sekretów, tak samo jak hasło do bazy. Jeśli wszystkie instancje aplikacji mają dzielić sesje użytkowników, muszą mieć ten sam sekret.</p>
<h3>Rozmiar artefaktu</h3>
""" + code('text', C['SIZES']) + r"""
<p>Aplikacja na CIB seven 2.2.0 waży prawie dwa razy tyle co na Camundzie. Lista bibliotek w JAR-ze pokazuje, skąd ta różnica: klient webowy przynosi Hibernate (12 MB), własny webjar (11,9 MB), Spring Data JPA oraz sterowniki JDBC do Oracle, DB2 i MySQL, razem ponad 16 MB, nawet jeśli aplikacja używa tylko PostgreSQL. Na 3.0.0 jest mniej, bo zniknęły stare webapps. Przy wdrożeniach w kontenerach to więcej miejsca w rejestrze i dłuższe pobieranie obrazu, warto to uwzględnić w planie.</p>
"""),
("Zielony build i porównanie recept", r"""
<p>Ręczne poprawki po commicie z wynikiem recepty to usunięcie znaczników, dwa startery bez sufiksu, przeniesiony plik ServiceLoadera i jedna linia z sekretem:</p>
""" + code('text', C['GREEN']) + r"""
<p>Aplikacja zbudowana w ten sposób wystartowała na bazie Camundy 7.24, dokończyła zamówienie W-201 zaczęte przez Camundę, a w logu pojawiła się linia <code>JSON configurator applied</code>. Przy <code>schema-update: true</code> CIB seven 2.2 dołożył jednak do bazy dziewięć tabel klienta webowego i modelera, o czym więcej w module 8.</p>
<table>
<thead><tr><th>Cecha</th><th>Recepta Operatona</th><th>Recepta CIB seven</th></tr></thead>
<tbody>
<tr><td>Forma</td><td>Artefakt w Maven Central, wersjonowany (1.0.1)</td><td>Jeden plik YAML, wersja tylko w historii repozytorium</td></tr>
<tr><td>Czas na aplikacji zamówień</td><td>Około 50 s</td><td>Około 25 s</td></tr>
<tr><td>Wersja silnika po recepcie</td><td>BOM 1.0.3 na sztywno, właściwość <code>camunda.version</code> zostaje</td><td><code>cibseven.version</code> 2.2.0, właściwość przemianowana</td></tr>
<tr><td>Startery Spring Boota</td><td>Pasują do wybranej linii</td><td>Zawsze <code>-4</code>, poprawka dla Boota 3.5 i dla 3.0</td></tr>
<tr><td>Prefiks właściwości</td><td><code>camunda.bpm</code> → <code>operaton.bpm</code> (konieczne)</td><td>Bez zmian (poprawnie)</td></tr>
<tr><td>Pliki ServiceLoadera</td><td>Nazwa zmieniona, treść czasem nie</td><td>Treść zmieniona, nazwa tylko dla dwóch plików</td></tr>
<tr><td>Ślady w plikach</td><td>Brak</td><td>Znaczniki <code>~~(...)~~</code> w <code>pom.xml</code></td></tr>
<tr><td>Testy</td><td>Ręczna poprawka pakietu atrap</td><td>Przeszły bez zmian</td></tr>
</tbody>
</table>
<p>Lista kontrolna z modułu 5 pasuje także tutaj, z trzema dodatkami dla CIB seven:</p>
<ol>
<li><strong>Kopia recepty poza projektem.</strong> Adres z GitHub Pages albo plik w <code>/tmp</code>, nigdy w katalogu migrowanej aplikacji.</li>
<li><strong>Startery pod wybraną linię.</strong> Sufiks <code>-4</code> tylko dla 2.2 na Boocie 4.0; usunięcie znaczników OpenRewrite z <code>pom.xml</code>.</li>
<li><strong>Sekret klienta webowego i pliki usług.</strong> <code>jwtSecret</code> z magazynu sekretów i ręczna zmiana nazwy każdego pliku <code>META-INF/services/org.camunda.*</code>.</li>
</ol>
"""),
],
quiz=[
("W jakiej formie CIB seven udostępnia receptę migracji?", ["Artefakt w Maven Central", "Jeden plik YAML z deklaratywną receptą", "Wtyczka do IntelliJ", "Skrypt w Pythonie"], 1, "Plik replace-camunda-with-cibseven.yml w repozytorium cibseven-migration."),
("Dlaczego recepta CIB seven nie zmienia prefiksu camunda.bpm?", ["To błąd recepty", "CIB seven nadal czyta camunda.bpm.*", "Prefiks zmienia się w osobnej recepcie", "Spring Boot zmienia go sam"], 1, "Stała CamundaBpmProperties.PREFIX ma w CIB seven tę samą wartość."),
("Czym są napisy <!--~~(...)~~>--> w pom.xml po recepcie?", ["Błędami składni psującymi build", "Znacznikami OpenRewrite w komentarzach XML, do ręcznego usunięcia", "Instrukcjami dla Mavena", "Nowymi zależnościami"], 1, "Maven je ignoruje, ale nie powinny zostać w repozytorium."),
("Co się stało z aplikacją na Spring Boot 3.5 ze starterami -4?", ["Nie skompilowała się", "Skompilowała się, a start skończył się NoClassDefFoundError", "Działała poprawnie", "Maven odmówił pobrania"], 1, "Startery -4 są dla Spring Boota 4."),
("Dlaczego nie trzymać kopii recepty w katalogu projektu?", ["Jest za duża", "Recepta przepisze swój własny plik YAML", "Maven jej nie znajdzie", "Git jej nie przyjmie"], 1, "FindAndReplace działa na wszystkich plikach *.yml w projekcie."),
("Co się stanie, jeśli plik META-INF/services konfiguratora Spin zostanie pod starą nazwą?", ["Błąd startu", "Konfigurator po cichu się nie załaduje", "Ostrzeżenie w logu", "CIB seven zmieni nazwę sam"], 1, "ServiceLoader szuka pliku nazwanego jak nowy interfejs."),
("Jakiego sekretu wymaga klient webowy CIB seven 2.2?", ["Hasła administratora", "jwtSecret, co najmniej 155 znaków base64", "Klucza licencyjnego", "Certyfikatu TLS"], 1, "Bez niego aplikacja nie startuje."),
],
)
