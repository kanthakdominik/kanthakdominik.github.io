import os, runpy
here = os.path.dirname(os.path.abspath(__file__))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm07_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=7, t="Modele i konfiguracja", short="Modele i konfiguracja", track="Kod i modele",
intro="Pliki BPMN i DMN to ta część systemu, którą forki zostawiły w spokoju: oba czytają przestrzeń nazw camunda:, więc modele z Camundy wdrażają się bez zmian. Ten moduł sprawdza to na trzech silnikach jednocześnie, a potem szuka miejsc, w których spokój się kończy: własnej przestrzeni nazw Operatona, modelerów i API modelu, deskryptorów processes.xml oraz konfiguracji silnika.",
lessons=[
("Te same pliki na trzech silnikach", r"""
<p>Najprostszy test zgodności modeli to wdrożenie tych samych plików, bez żadnej zmiany, na Camundę i na oba forki. Przygotowaliśmy proces, który używa typowych rozszerzeń Camundy w jednym miejscu: czas życia historii, zadanie serwisowe z wyrażeniem i <code>asyncBefore</code>, zadanie użytkownika z przypisaniem, grupą kandydatów, kluczem formularza, odwołaniem do szablonu elementu z Modelera i mapowaniem wejścia. Do tego tabela decyzyjna DMN z polityką FIRST.</p>
""" + code('xml', C['TEST_FILE']) + r"""
<p>Skrypt testowy wdraża każdy plik osobno przez REST, uruchamia instancję z <code>amount = 600</code>, wykonuje zadanie asynchroniczne, czyta zadanie użytkownika, zmienne procesu i zmienne lokalne, a na koniec ewaluuje decyzję dla kwoty 1500. Każdy silnik pracował na własnej, pustej bazie PostgreSQL:</p>
""" + code('text', C['RUN_ALL']) + r"""
<p>Wyniki są identyczne co do znaku. Wszystkie rozszerzenia z przestrzeni <code>camunda:</code> zadziałały, a atrybuty dla narzędzi, czyli <code>modeler:executionPlatform</code> i <code>camunda:modelerTemplate</code>, zostały zignorowane tak samo jak w Camundzie. Dotyczy to także DMN: przestrzeń <code>http://camunda.org/schema/1.0/dmn</code> i silnik FEEL z pakietu <code>org.camunda.feel</code> działają w obu forkach.</p>
""" + frame('c7', 'Operaton i CIB seven', 'Dlaczego to działa', r"""<p>W Operatonie parser BPMN definiuje przestrzeń <code>operaton:</code> z alternatywną nazwą <code>camunda:</code>, więc każdy atrybut szuka najpierw pod nową, potem pod starą przestrzenią. CIB seven nie zmienił przestrzeni wcale, czyta tylko <code>camunda:</code>. Dzięki temu żadna z recept nie dotyka plików <code>.bpmn</code> i <code>.dmn</code>, a modele z repozytorium idą na fork w niezmienionej postaci.</p>""") + r"""
"""),
("Przestrzeń operaton: i drzwi w jedną stronę", r"""
<p>Operaton ma własną przestrzeń nazw, <code>http://operaton.org/schema/1.0/bpmn</code>, z tymi samymi atrybutami co <code>camunda:</code>. Ten sam proces zapisany z prefiksem <code>operaton:</code> zachowuje się tak:</p>
""" + code('text', C['OPERATON_FILE']) + r"""
<p>Operaton wdraża go bez problemu. Camunda i CIB seven odrzucają plik, ale komunikat błędu nie mówi nic o przestrzeni nazw: dla nich atrybutów <code>operaton:</code> po prostu nie ma, więc brakuje czasu życia historii i wyrażenia w zadaniu serwisowym. Model zapisany w przestrzeni Operatona to więc drzwi w jedną stronę. Dopóki zespół chce zachować możliwość powrotu na Camundę (moduł 4) albo uruchamiać te same modele na dwóch silnikach w czasie przełączenia, wszystkie pliki powinny zostać przy <code>camunda:</code>.</p>
<p>Ciekawszy jest plik, w którym obie przestrzenie występują jednocześnie, na przykład po ręcznej edycji albo po scaleniu dwóch gałęzi:</p>
""" + code('text', C['MIXED']) + r"""
<p>Camunda i CIB seven biorą <code>camunda:assignee</code>, Operaton bierze <code>operaton:assignee</code>. Żaden silnik nie ostrzega. Najbardziej podstępny wariant wychodzi przy przełączeniu na tej samej bazie: definicja wdrożona wcześniej przez Camundę nie jest wdrażana ponownie, bo filtr duplikatów porównuje treść, a Operaton czyta te same bajty po swojemu:</p>
""" + code('text', C['SAME_BYTES']) + r"""
<p>Ta sama wersja 1 procesu <code>m7mixed</code>, wdrożona przez Camundę, przypisuje zadania innej osobie od chwili, gdy bazę przejął Operaton. Przed przełączeniem przeszukaj więc wszystkie modele, także te tylko w bazie, pod kątem <code>xmlns:operaton</code>. W bazie wystarczy zapytanie o <code>bytes_</code> w <code>act_ge_bytearray</code> dla zasobów <code>.bpmn</code>, przy czym kolumna jest binarna i trzeba ją najpierw zamienić na tekst funkcją <code>convert_from</code>.</p>
"""),
("Modelery i API modelu", r"""
<p>Pliki BPMN powstają w dwóch miejscach: w modelerze i w kodzie, który buduje albo zmienia modele przez API modelu. Oba miejsca zachowują się po migracji inaczej w każdym forku.</p>
<h3>API modelu</h3>
<p>Recepta Operatona zamienia metody budowniczego z <code>camundaAssignee</code> na <code>operatonAssignee</code> i podobnie we wszystkich pozostałych. Skutek widać w wygenerowanym pliku:</p>
""" + code('java', C['MODEL_API']) + code('text', C['MODEL_API_OUT']) + r"""
<p>Nowy model zbudowany w Operatonie dostaje przestrzeń <code>operaton:</code>, czyli trafia za drzwi w jedną stronę z poprzedniej lekcji. Ten sam kod, który edytuje istniejący plik, zapisuje zmianę w przestrzeni, którą plik już ma, więc pliki z Camundy zostają przy <code>camunda:</code>. Metoda <code>getOperatonAssignee()</code> czyta obie przestrzenie i w pliku mieszanym zwraca wartość z <code>operaton:</code>, tak jak silnik. CIB seven zostawił w API stare nazwy metod i przestrzeń <code>camunda:</code>, więc tu nic się nie zmienia.</p>
<h3>Modelery</h3>
<table>
<thead><tr><th>Narzędzie</th><th>Stan w grudniu 2026</th><th>Co zapisuje</th></tr></thead>
<tbody>
<tr><td>Camunda Modeler (desktop)</td><td>Nadal obsługuje platformę Camunda 7, którą Camunda wspiera w wersji Enterprise</td><td><code>camunda:</code>, czytane przez oba forki</td></tr>
<tr><td>Operaton Modeler</td><td>Pochodna Fluxnova Modelera, wersja 1.0.0 w przygotowaniu, jeszcze niewydana</td><td>Przy zapisie zamienia <code>camunda:</code> na <code>operaton:</code> w BPMN, DMN i CMMN</td></tr>
<tr><td>Modeler w kliencie webowym CIB seven</td><td>Część klienta webowego od 2.2</td><td>Przestrzeń, którą czyta CIB seven</td></tr>
</tbody>
</table>
""" + frame('warn', 'Uwaga', 'Jedna zasada dla całego zespołu', r"""<p>Jeśli część zespołu przejdzie na Operaton Modeler, a część zostanie przy Camunda Modelerze, pliki w repozytorium zaczną zmieniać przestrzeń przy każdej edycji, a diff pokaże zmianę w każdej linii. Ustal jedno narzędzie i jedną przestrzeń na czas migracji, a zmianę na <code>operaton:</code>, jeśli w ogóle, zrób osobnym commitem po zamknięciu drogi powrotu.</p>""") + r"""
"""),
("Deskryptory i ponowne wdrożenie", r"""
<p>Aplikacje procesowe w stylu klasycznym, ale też aplikacje Spring Boot z adnotacją <code>@EnableProcessApplication</code>, mają plik <code>META-INF/processes.xml</code>. Serwer z silnikiem współdzielonym, na przykład Tomcat albo WildFly, ma do tego <code>bpm-platform.xml</code>. Oba pliki mają własne przestrzenie nazw i tu forki się różnią:</p>
<table>
<thead><tr><th>Deskryptor</th><th>Camunda 7 i CIB seven</th><th>Operaton</th></tr></thead>
<tbody>
<tr><td><code>processes.xml</code></td><td><code>http://www.camunda.org/schema/1.0/ProcessApplication</code></td><td><code>http://www.operaton.org/schema/1.0/ProcessApplication</code></td></tr>
<tr><td><code>bpm-platform.xml</code></td><td><code>http://www.camunda.org/schema/1.0/BpmPlatform</code></td><td><code>http://www.operaton.org/schema/1.0/BpmPlatform</code></td></tr>
</tbody>
</table>
<p>Parser Operatona sprawdza deskryptor schematem XSD i nie ma tu nazwy alternatywnej, jak w BPMN. Aplikacja zamówień z adnotacją <code>@EnableProcessApplication</code> i starym deskryptorem nie wstaje:</p>
""" + code('text', C['PROCESSES_XML']) + r"""
<p>To dobry rodzaj błędu: głośny i przy starcie. Recepta Operatona 1.0.1 zmienia tę przestrzeń w plikach, które widzi w projekcie, więc problem dotyczy głównie deskryptorów spoza repozytorium aplikacji, na przykład <code>bpm-platform.xml</code> w obrazie serwera albo w repozytorium infrastruktury. W CIB seven oba deskryptory zostają bez zmian.</p>
<h3>Co się stanie z wdrożeniami przy starcie forka</h3>
<p>Aplikacja Spring Boot przy starcie wdraża procesy z <code>src/main/resources</code>. Na bazie z Camundy fork porównuje je z ostatnim wdrożeniem o tej samej nazwie i przy niezmienionej treści nie tworzy nowej wersji: w naszym teście <code>order</code> został w wersji 1, a wdrożenia przez REST z filtrem duplikatów zwróciły pustą listę nowych definicji. Wersje procesów i ich historia ciągną się więc dalej bez przerwy, a trwające instancje zostają na swoich definicjach.</p>
"""),
("Konfiguracja silnika i lista kontrolna", r"""
<p>Konfiguracja silnika w Spring Boocie ma po migracji trzy postaci, zależnie od forka. Moduły 5 i 6 pokazały, skąd się biorą różnice; tutaj zebrane w jednym miejscu:</p>
<table>
<thead><tr><th>Element</th><th>Camunda 7.24</th><th>Operaton 2.2</th><th>CIB seven 2.2 / 3.0</th></tr></thead>
<tbody>
<tr><td>Prefiks właściwości</td><td><code>camunda.bpm</code></td><td><code>operaton.bpm</code></td><td><code>camunda.bpm</code></td></tr>
<tr><td>Zmienne środowiskowe</td><td><code>CAMUNDA_BPM_*</code></td><td><code>OPERATON_BPM_*</code></td><td><code>CAMUNDA_BPM_*</code></td></tr>
<tr><td>Właściwości ogólne silnika</td><td colspan="3"><code>generic-properties.properties</code>: te same nazwy pól konfiguracji, na przykład <code>javaSerializationFormatEnabled</code></td></tr>
<tr><td>Dodatkowe wymagane</td><td>Brak</td><td>Brak</td><td><code>cibseven.webclient.authentication.jwtSecret</code></td></tr>
<tr><td>Ścieżka webapps</td><td><code>/camunda/app/</code></td><td><code>/operaton/app/</code></td><td>2.2: <code>/camunda/app/</code> i <code>/webapp/</code>; 3.0: tylko <code>/webapp/</code></td></tr>
</tbody>
</table>
<p>Najszybszy sposób, żeby sprawdzić, czy silnik po migracji dostał całą konfigurację, to porównanie linii <code>ENGINE-12003</code> z logu startu. Wypisuje ona wszystkie wtyczki silnika, także te z autokonfiguracji Spring Boota:</p>
""" + code('text', C['PLUGINS']) + r"""
<p>Lista ma tę samą długość i kolejność, różnią się tylko przedrostki nazw. Własna wtyczka <code>AuditPlugin</code> jest na swoim miejscu we wszystkich trzech. Gdyby czegoś brakowało, na przykład wtyczki od autoryzacji albo od Spin, to znak, że jakaś zależność albo właściwość nie przeszła migracji.</p>
<p>Lista kontrolna modeli i konfiguracji przed przełączeniem:</p>
<ol>
<li><strong>Modele bez zmian.</strong> Pliki BPMN i DMN zostają w przestrzeni <code>camunda:</code>; żadna recepta ich nie dotyka i nie powinna.</li>
<li><strong>Brak przestrzeni operaton: w plikach i w bazie.</strong> Wyszukanie <code>xmlns:operaton</code> w repozytorium i w zasobach wdrożeń.</li>
<li><strong>Jedno narzędzie do modelowania.</strong> Wspólna decyzja zespołu, co najmniej do zamknięcia drogi powrotu.</li>
<li><strong>Kod budujący modele.</strong> Przy Operatonie świadomość, że nowe modele z API dostaną <code>operaton:</code>.</li>
<li><strong>Deskryptory.</strong> <code>processes.xml</code> i <code>bpm-platform.xml</code> w przestrzeni właściwej dla forka, także poza repozytorium aplikacji.</li>
<li><strong>Linia ENGINE-12003.</strong> Ta sama lista wtyczek co na Camundzie, z nowymi przedrostkami.</li>
</ol>
"""),
],
quiz=[
("Czy pliki BPMN z przestrzenią camunda: trzeba zmieniać przy migracji na Operaton lub CIB seven?", ["Tak, w obu forkach", "Nie, oba forki je czytają", "Tylko w CIB seven", "Tylko w Operatonie"], 1, "Operaton traktuje camunda: jako nazwę alternatywną, CIB seven czyta tylko camunda:."),
("Co zrobi Camunda 7 z plikiem zapisanym w przestrzeni operaton:?", ["Wdroży go", "Odrzuci z błędem o TTL i brakującym wyrażeniu", "Zamieni przestrzeń", "Wdroży z ostrzeżeniem"], 1, "Atrybutów operaton: dla Camundy po prostu nie ma."),
("Który atrybut weźmie Operaton z camunda:assignee=\"anna\" operaton:assignee=\"olaf\"?", ["anna", "olaf", "Żaden, błąd wdrożenia", "Ten, który stoi pierwszy"], 1, "Operaton szuka najpierw w swojej przestrzeni, bez ostrzeżenia."),
("Dlaczego plik mieszany jest groźny przy przełączeniu na tej samej bazie?", ["Fork usuwa jego definicję", "Definicja z Camundy nie jest wdrażana ponownie, a fork czyta te same bajty inaczej", "Instancje się zatrzymują", "Baza odrzuca zapytania"], 1, "Ta sama wersja procesu zaczyna działać inaczej."),
("Jaką przestrzeń dostanie nowy model zbudowany API modelu Operatona?", ["camunda:", "operaton:", "Bez rozszerzeń", "Zależy od Modelera"], 1, "Przy edycji istniejącego pliku zostaje przestrzeń, którą plik już ma."),
("Co się stało z aplikacją Operaton i processes.xml w przestrzeni Camundy?", ["Wystartowała bez wdrożenia", "Nie wystartowała: cvc-elt.1.a", "Ostrzeżenie w logu", "Działała normalnie"], 1, "Deskryptor jest sprawdzany schematem XSD bez nazwy alternatywnej."),
("Po co porównywać linię ENGINE-12003 z logu startu?", ["Pokazuje wersję bazy", "Wypisuje wszystkie wtyczki silnika, więc widać brakującą konfigurację", "Pokazuje liczbę procesów", "Mierzy czas startu"], 1, "Na forkach lista ma tę samą długość, zmieniają się tylko przedrostki."),
],
)
