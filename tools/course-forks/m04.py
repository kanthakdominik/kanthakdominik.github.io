import os, runpy
here = os.path.dirname(os.path.abspath(__file__))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm04_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=4, t="Przed migracją: wersja, Java, Spring Boot", short="Przed migracją", track="Przygotowanie",
intro="Fork przejmuje Camundę 7.24 w konkretnym miejscu stosu technologicznego, a jego nowsze wersje idą dalej: Spring Boot 4, Jakarta EE 11, nowe wersje Javy i bibliotek. Ten moduł ustala warunki wstępne: od której wersji Camundy można zaczynać, które linie forków działają na jakim Spring Boocie i Javie, co dzieje się, gdy migrację forka połączysz z przejściem na Spring Boot 4, i jak przygotować plan wycofania. Wszystkie przejścia sprawdziliśmy na aplikacji zamówień.",
lessons=[
("Najpierw Camunda 7.24", r"""
<p>Oba forki zaczynają od tego samego punktu: kodu, schematu bazy i REST API Camundy 7.24. Dokumentacja Operatona mówi to wprost: najpierw zaktualizuj aplikację do 7.24, a dopiero potem przechodź na fork. Dzięki temu przejście na fork jest jednym krokiem, w którym zmienia się tylko kod, a nie także schemat bazy. Wersję schematu sprawdzisz jednym zapytaniem:</p>
""" + code('text', C['SCHEMA_CHECK']) + r"""
<p>Tabela <code>ACT_GE_SCHEMA_LOG</code> zapisuje każdą aktualizację schematu. Ostatni wiersz to wersja, na której baza jest dziś. Jeśli widzisz tam 7.22 albo 7.23, migracja ma dwa etapy, a pierwszy z nich odbywa się jeszcze całkowicie w świecie Camundy:</p>
<ol>
<li><strong>Aktualizacja bazy w obrębie Camundy 7.</strong> Skrypty <code>&lt;baza&gt;_engine_7.22_to_7.23.sql</code> i <code>&lt;baza&gt;_engine_7.23_to_7.24.sql</code> są w pakiecie skryptów SQL Camundy i w samym pliku JAR silnika. Uruchamia się je po kolei, bez przeskakiwania wersji, zgodnie z przewodnikiem aktualizacji Camundy 7.</li>
<li><strong>Aplikacja na 7.24.0.</strong> Podnosisz wersję Camundy w <code>pom.xml</code>, sprawdzasz notatki o zmianach dla każdej wersji pośredniej i uruchamiasz testy. To zwykła aktualizacja Camundy, bez forka.</li>
<li><strong>Dopiero potem fork.</strong> Gdy aplikacja działa na 7.24.0 w produkcji, migracja na fork zaczyna się od stanu, który oba projekty znają.</li>
</ol>
""" + frame('c7', 'CIB seven', 'Starsze linie oparte na starszych Camundach', r"""<p>CIB seven podaje w harmonogramie, na której wersji Camundy opiera się każda linia: 2.0.x na 7.23 (już bez wsparcia), 2.1.x na 7.24. Technicznie można by więc przejść z 7.23 prosto na CIB seven 2.0, ale ta linia skończyła się w listopadzie 2026 roku. Rozsądniej jest dojść do 7.24 w Camundzie i dopiero potem zmienić silnik.</p>""") + r"""
"""),
("Java i Spring Boot w każdej linii", r"""
<p>Camunda 7.24.0 Community Edition działa na Spring Boot 3.5 i Javie 17 lub 21. Forki w ciągu roku przesunęły ten punkt, więc pierwsze pytanie brzmi: czy możesz zmienić Spring Boota razem z silnikiem, czy musisz zostać na 3.5. Poniższa macierz zbiera dane z notatek do wydań i plików POM:</p>
<table>
<thead><tr><th>Silnik</th><th>Spring Boot</th><th>Java</th><th>Jackson w Spin</th><th>Wsparcie</th></tr></thead>
<tbody>
<tr><td>Camunda 7.24.0 CE</td><td>3.5</td><td>17, 21</td><td>2</td><td>Brak poprawek</td></tr>
<tr><td>Operaton 1.1.5</td><td>3.5</td><td>17, 21</td><td>2</td><td>Koniec wsparcia</td></tr>
<tr><td>Operaton 2.2.3</td><td>4.1</td><td>17, 21, 25</td><td>2</td><td>Utrzymywana</td></tr>
<tr><td>CIB seven 2.2.0</td><td>3.5 albo 4.0</td><td>tylko 21</td><td>2</td><td>Do listopada 2027</td></tr>
<tr><td>CIB seven 3.0.0</td><td>tylko 4.1</td><td>17 do 25</td><td>3</td><td>Do maja 2028</td></tr>
</tbody>
</table>
<ol>
<li><strong>Spring Boot 4 to Jakarta EE 11 i Spring Framework 7.</strong> Dla aplikacji, która już jest na Spring Boot 3 (a więc na pakietach <code>jakarta.*</code>), to zwykle mniejsza zmiana niż przejście z 2 na 3. Kłopoty robią biblioteki, które jeszcze nie wspierają Spring Boota 4, więc sprawdź je w inwentaryzacji.</li>
<li><strong>Java 21 w CIB seven 2.2.</strong> Ta linia wspiera tylko Javę 21, obrazy z Javą 17 zostały usunięte. Aplikacja na Javie 17 musi najpierw przejść na 21.</li>
<li><strong>Jackson 3 w CIB seven 3.0.</strong> To największa zmiana w kodzie: każda konfiguracja Jacksona w Spin, każda adnotacja Jacksona 2 na klasach zapisywanych jako zmienne JSON. Według notatek do wydania adnotacje Jacksona 2 na klasach zmiennych są w 3.0 ignorowane.</li>
</ol>
"""),
("Operaton 2.2 i Spring Boot 4 w jednym kroku", r"""
<p>Najkrótsza droga na utrzymywaną wersję Operatona prowadzi przez Spring Boot 4.1. Sprawdziliśmy, ile to kosztuje, na aplikacji zamówień, która była już przeniesiona na Operaton 1.1.5 (jak, pokazuje moduł 5). Zmiana w <code>pom.xml</code> to dwie liczby:</p>
""" + code('diff', C['OP_DIFF']) + r"""
<p>I to wystarczyło. Aplikacja się skompilowała, oba testy przeszły, a uruchomiona na tej samej bazie dokończyła zamówienie zaczęte jeszcze przez Camundę:</p>
""" + code('text', C['OP_RUN']) + r"""
<p>Dlaczego tak gładko? Operaton 2.2.3 nadal używa w module Spin Jacksona 2, a jego starter Spring Boota sam dociąga moduł <code>spring-boot-jackson2</code>, który w Spring Boot 4 zapewnia zgodność z Jacksonem 2. Nasz konfigurator JSON z modułem <code>JavaTimeModule</code> działa więc bez zmian, co widać po pierwszej linii logu. W prawdziwej aplikacji zmian będzie więcej, bo Spring Boot 4 zmienia też własne klasy i właściwości, ale ta część nie jest specyficzna dla forka.</p>
""" + frame('tip', 'Wskazówka', 'Dwa commity zamiast jednego', r"""<p>Nawet jeśli robisz oba kroki naraz, rozdziel je w historii: najpierw commit z przejściem na Operaton (pakiety, zależności), potem commit z podniesieniem Spring Boota i Operatona do 2.x. Gdy coś się zepsuje, od razu widać, która zmiana to spowodowała.</p>""") + r"""
"""),
("CIB seven 3.0 na Spring Boot 4.1", r"""
<p>CIB seven wymaga od wersji 3.0 Spring Boota 4.1, a dodatkowo przechodzi na Jackson 3. Przenieśliśmy aplikację zamówień z CIB seven 2.2.0 na 3.0.0, zmieniając wersję Spring Boota i silnika. Kompilacja się udała, ale start nie:</p>
""" + code('text', C['CIB_ERR']) + r"""
<p>Komunikat jest wyjątkowo dobry, bo od razu mówi, co zrobić. Moduł Spin w CIB seven 3.0 potrzebuje biblioteki <code>json-path</code> w wersji 3, a Spring Boot 4.1 zarządza wersją 2.10. Projekt z <code>spring-boot-starter-parent</code> rozwiązuje to jedną właściwością:</p>
""" + code('diff', C['CIB_POM']) + r"""
<p>Druga zmiana dotyczy kodu, który konfiguruje Jacksona. W Jacksonie 3 pakiety zmieniły się z <code>com.fasterxml.jackson</code> na <code>tools.jackson</code>, a obiekt mappera jest niezmienny, więc nie da się do niego dopisać modułu. Zamiast tego buduje się nowy mapper:</p>
""" + code('java', C['CIB_JACKSON2']) + code('java', C['CIB_JACKSON3']) + r"""
<p>Po tych dwóch zmianach aplikacja wystartowała i dokończyła trwające zamówienia. Zwróć uwagę na ostatnie dwie linie wyniku: stary Cockpit odpowiada kodem 404, bo w 3.0 został usunięty, a nowy webclient działa pod <code>/webapp/</code>.</p>
""" + code('text', C['CIB_RUN']) + frame('warn', 'Uwaga', 'Starter z sufiksem -4 w projekcie na Spring Boot 3.5', r"""<p>Recepta CIB seven (moduł 6) zamienia startery na wersje z sufiksem <code>-4</code>, przeznaczone dla Spring Boota 4, także w projekcie na Spring Boot 3.5. Taki projekt kompiluje się bez ostrzeżeń, a pada dopiero przy starcie:</p>""" + code('text', C['SB4_FAIL']) + r"""<p>W CIB seven 2.2 startery bez sufiksu są dla Spring Boota 3.5, a z sufiksem <code>-4</code> dla Spring Boota 4.0. W 3.0 sufiks zniknął, bo została tylko jedna linia Spring Boota.</p>""") + r"""
"""),
("Wybór ścieżki i plan wycofania", r"""
<p>Z poprzednich lekcji wynikają trzy rozsądne drogi z Camundy 7.24 na utrzymywaną wersję forka. Różnią się tym, kiedy płacisz za przejście na Spring Boot 4:</p>
<table>
<thead><tr><th>Droga</th><th>Kroki</th><th>Kiedy wybrać</th></tr></thead>
<tbody>
<tr><td>CIB seven bez zmiany Spring Boota</td><td>7.24 → CIB seven 2.2 (SB 3.5), później → 3.0 (SB 4.1)</td><td>Gdy Spring Boot 4 musi poczekać, a chcesz szybko dostawać poprawki</td></tr>
<tr><td>Operaton w jednym kroku</td><td>7.24 → Operaton 2.2 (SB 4.1)</td><td>Gdy Spring Boot 4 jest i tak w planie, a aplikacja jest mała lub dobrze przetestowana</td></tr>
<tr><td>Operaton przez 1.1.5</td><td>7.24 → Operaton 1.1.5 (SB 3.5) → 2.2 (SB 4.1)</td><td>Gdy chcesz rozdzielić zmianę silnika od zmiany stosu, a 1.1.5 ma być etapem na tygodnie, nie miesiące</td></tr>
</tbody>
</table>
<p>Niezależnie od drogi potrzebny jest plan wycofania. Ponieważ fork nie zmienia tabel, powrót na Camundę 7.24 jest technicznie możliwy, ale tylko pod warunkami, które trzeba znać przed przełączeniem:</p>
<ol>
<li><strong>Kopia bazy przed startem forka.</strong> To jedyny pewny punkt powrotu. Wszystko, co fork zapisze po starcie, zostanie utracone przy przywróceniu kopii, więc decyzja o powrocie musi zapaść szybko.</li>
<li><strong>Uwaga na automatyczne zmiany schematu.</strong> CIB seven 2.2 z <code>schema-update: true</code> tworzy własne tabele. Camunda ich nie użyje, ale nie przeszkadzają jej. Skrypty aktualizacji forków dopisują wiersze do <code>ACT_GE_SCHEMA_LOG</code>, a nowsze dodają indeksy. Moduł 8 pokazuje, jak kontrolować te zmiany.</li>
<li><strong>Stary artefakt gotowy do wdrożenia.</strong> Zbudowana wersja aplikacji na Camundzie 7.24 musi czekać w repozytorium artefaktów, a nie w historii Gita.</li>
<li><strong>Jasne kryterium powrotu.</strong> Na przykład: jeśli w ciągu dwóch godzin po przełączeniu pojawi się incydent, którego nie umiemy wyjaśnić, wracamy.</li>
</ol>
""" + frame('c7', 'Operaton i CIB seven', 'Ten sam numer wiersza, dwie różne wersje', r"""<p>Skrypt Operatona <code>postgres_engine_7.24_to_7.25.sql</code> i skrypt CIB seven <code>postgres_engine_7.24_to_2.1.sql</code> dopisują do <code>ACT_GE_SCHEMA_LOG</code> wiersz z tym samym identyfikatorem <code>1400</code>, raz z wersją 7.25.0, raz z 2.1.0. Baza, która przeszła skrypty jednego forka, nie przyjmie skryptu drugiego bez ręcznej poprawki. Na starcie forki są wymienne, ale ich schematy już zaczęły się rozchodzić.</p>""") + r"""
"""),
],
quiz=[
("Od której wersji Camundy 7 warto zaczynać migrację na fork?", ["7.20", "7.22", "7.24", "Dowolnej"], 2, "Oba forki przejmują Camundę 7.24; starszą bazę najpierw aktualizuje się w Camundzie."),
("Gdzie sprawdzisz wersję schematu bazy?", ["ACT_RU_EXECUTION", "ACT_GE_SCHEMA_LOG", "ACT_RE_DEPLOYMENT", "ACT_HI_OP_LOG"], 1, "Ostatni wiersz ACT_GE_SCHEMA_LOG to bieżąca wersja."),
("Którą Javę wspiera CIB seven 2.2?", ["Tylko 17", "Tylko 21", "17 i 21", "Od 11"], 1, "Obrazy z Javą 17 zostały usunięte w 2.2."),
("Co trzeba było zmienić, przenosząc aplikację z Operatona 1.1.5 na 2.2.3 ze Spring Boot 4.1?", ["Cały kod delegatów", "Tylko wersje Spring Boota i Operatona w pom.xml", "Modele BPMN", "Schemat bazy"], 1, "Spin Operatona nadal używa Jacksona 2, więc konfigurator działał bez zmian."),
("Dlaczego CIB seven 3.0 nie wystartował od razu na Spring Boot 4.1?", ["Brak licencji", "Spring Boot 4.1 zarządza json-path 2.10, a Spin potrzebuje 3.0", "Zły sterownik PostgreSQL", "Brak Javy 25"], 1, "Rozwiązanie: właściwość json-path.version = 3.0.0."),
("Co się dzieje w projekcie na Spring Boot 3.5 ze starterami CIB seven z sufiksem -4?", ["Nie kompiluje się", "Kompiluje się, pada przy starcie", "Działa poprawnie", "Recepta to wykrywa"], 1, "NoClassDefFoundError dopiero w czasie startu."),
("Dlaczego bazy nie da się swobodnie przenosić między forkami po skryptach aktualizacji?", ["Inne nazwy tabel", "Oba skrypty dopisują do ACT_GE_SCHEMA_LOG wiersz o tym samym identyfikatorze 1400", "Inne kodowanie", "Forki szyfrują dane"], 1, "Operaton zapisuje 7.25.0, CIB seven 2.1.0, oba z id 1400."),
],
)
