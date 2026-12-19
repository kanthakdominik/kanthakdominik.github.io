import os, runpy
here = os.path.dirname(os.path.abspath(__file__))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm10_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=10, t="REST, klienci i aplikacje webowe", short="REST i webapps", track="Dane i przełączenie",
intro="Wszystko, co rozmawia z silnikiem z zewnątrz, czyli workery, front-endy, integracje i ludzie w Cockpicie, widzi fork przez REST API i aplikacje webowe. Ten moduł porównuje odpowiedzi REST trzech silników, podłącza do forków niezmienione klienty z Camundy, w Javie i w JavaScripcie, i przechodzi po aplikacjach webowych, które w każdym forku wyglądają już inaczej.",
lessons=[
("/engine-rest: te same ścieżki, dwa nowe pola", r"""
<p>REST API to umowa między silnikiem a wszystkim dookoła, więc sprawdziliśmy je mechanicznie. Skrypt wywołał 25 typowych zapytań na kopii tej samej bazy w Camundzie, Operatonie i CIB seven i zapisał kod odpowiedzi oraz klucze JSON każdego wyniku. Potem porównaliśmy pliki:</p>
""" + code('text', C['REST_KEYS']) + r"""
<p>CIB seven odpowiada identycznie jak Camunda. Operaton też, z jednym wyjątkiem: pole <code>camundaFormRef</code>, czyli odwołanie do formularza Camunda Forms, nazywa się teraz <code>operatonFormRef</code>. Przegląd obiektów DTO w kodzie źródłowym REST pokazał, że to jedyne takie zmiany w publicznym API:</p>
""" + code('text', C['REST_DTO']) + r"""
<p>Klient, który czyta <code>camundaFormRef</code>, na przykład własna lista zadań z formularzami Camunda Forms, dostanie po przełączeniu na Operatona po prostu brak pola, bez błędu. Ścieżki, parametry, kody odpowiedzi i format zmiennych są wszędzie te same, więc zwykły worker, integracja czy skrypt operacyjny działa bez zmian.</p>
""" + frame('warn', 'Uwaga', 'Domyślnie bez uwierzytelnienia, tak jak w Camundzie', r"""<p>Forki przejęły też domyślną konfigurację REST w Spring Boocie, łącznie z brakiem uwierzytelnienia:</p>""" + code('text', C['AUTH']) + r"""<p>Anonimowe wdrożenie przez REST to w praktyce zdalne wykonanie kodu (moduł 16 kursu C7). Jeśli w Camundzie był włączony filtr uwierzytelnienia, po migracji sprawdź, czy jego klasa i rejestracja przeszły razem z kodem; konta i hasła z tabel <code>ACT_ID_*</code> działają w forku bez zmian.</p>""") + r"""
"""),
("Klient Java external task bez zmian", r"""
<p>Workery często są osobnymi aplikacjami, wdrażanymi niezależnie od silnika. Gdyby każdy musiał przejść migrację razem z silnikiem, przełączenie stałoby się dużym, skoordynowanym wydaniem. Sprawdziliśmy więc, czy klient z Camundy 7.24 obsłuży fork bez żadnej zmiany:</p>
""" + code('java', C['JAVA_CLIENT']) + code('text', C['JAVA_RUN']) + r"""
<p>Ten sam niezmieniony klient obsłużył oba forki: pobrał zadania, także te utworzone wcześniej przez Camundę, odczytał zmienną serializowaną Javą jako obiekt <code>shop.Order</code> i zakończył zadania ze zmienną wynikową. Klient rozmawia z silnikiem wyłącznie przez REST, więc nazwy pakietów po stronie silnika go nie dotyczą.</p>
<table>
<thead><tr><th>Podejście</th><th>Kiedy ma sens</th></tr></thead>
<tbody>
<tr><td>Workery zostają przy kliencie Camundy</td><td>Na czas przełączenia i krótko po nim; workery można migrować później, po jednym</td></tr>
<tr><td>Workery przechodzą na klienta forka (<code>operaton-external-task-client</code>, <code>cibseven-external-task-client</code>)</td><td>Docelowo, bo klient Camundy 7.24 nie dostaje już poprawek; recepty z modułów 5 i 6 robią tę zamianę automatycznie</td></tr>
</tbody>
</table>
"""),
("Klient JavaScript i inne klienty REST", r"""
<p>Dla Node.js Camunda wydawała pakiet <code>camunda-external-task-client-js</code>. Ostatnia wersja, 3.1.0, pochodzi z kwietnia 2024 roku. W npm nie znaleźliśmy oficjalnego odpowiednika od Operatona ani od CIB seven, więc sprawdziliśmy, czy stary pakiet wystarczy:</p>
""" + code('javascript', C['JS_CLIENT']) + r"""
<p>Działa z oboma forkami, z tego samego powodu co klient Java: to tylko REST. Ponieważ nikt go już nie rozwija, warto mieć plan na dłuższy okres, na przykład własny cienki klient na <code>fetchAndLock</code> i <code>complete</code>, który ma kilkadziesiąt linii.</p>
<p>Zostają klienty wygenerowane z OpenAPI i ręcznie pisane integracje. Tu trzy rzeczy do sprawdzenia:</p>
<ol>
<li><strong>Pola z nazwą silnika.</strong> Przy Operatonie każde użycie <code>camundaFormRef</code> trzeba zamienić na <code>operatonFormRef</code>, a klasy wygenerowane z opisu API Camundy wygenerować ponownie.</li>
<li><strong>Adres bazowy.</strong> <code>/engine-rest</code> zostaje, ale jeśli klient woła też ścieżki aplikacji webowych, na przykład <code>/camunda/api/...</code>, to w Operatonie są pod <code>/operaton/api/...</code>.</li>
<li><strong>Uwierzytelnienie.</strong> Te same konta i hasła, bo tabele tożsamości są wspólne; sprawdziliśmy to na koncie utworzonym przez Camundę, którego hasło Operaton zweryfikował przez <code>/identity/verify</code>.</li>
</ol>
"""),
("Aplikacje webowe w każdym forku", r"""
<p>Tu forki rozeszły się najbardziej. W Camundzie Cockpit, Tasklist i Admin mieszkają pod <code>/camunda/app/</code>. W forkach wygląda to tak:</p>
<table>
<thead><tr><th>Silnik</th><th>Klasyczne aplikacje</th><th>Nowy interfejs</th></tr></thead>
<tbody>
<tr><td>Camunda 7.24</td><td><code>/camunda/app/{cockpit,tasklist,admin}/</code></td><td>Brak</td></tr>
<tr><td>Operaton 2.2</td><td><code>/operaton/app/{cockpit,tasklist,admin}/</code></td><td>webapps-neo, podgląd techniczny: osobny starter i właściwość <code>operaton.bpm.webapp.neo.enabled</code></td></tr>
<tr><td>CIB seven 2.2</td><td><code>/camunda/app/...</code> z nazwą CIB seven</td><td>Klient webowy pod <code>/webapp/</code></td></tr>
<tr><td>CIB seven 3.0</td><td>Usunięte</td><td>Tylko klient webowy pod <code>/webapp/</code></td></tr>
</tbody>
</table>
<p>Nowy interfejs Operatona sprawdziliśmy, dodając jego starter obok klasycznego:</p>
""" + code('text', C['NEO']) + r"""
<p>Po włączeniu webapps-neo przejmuje korzeń aplikacji i odpowiada na każdą ścieżkę, której nie obsługuje nic innego, nawet na stare <code>/camunda/app/...</code>. Klasyczny Cockpit działa obok bez zmian. Przy aplikacji, która ma pod <code>/</code> własne strony albo kontrolery, trzeba to uwzględnić, a ścieżkę nowego interfejsu można zmienić właściwością <code>operaton.bpm.webapp.neo.application-path</code>.</p>
""" + code('text', C['CIB_WEB']) + r"""
<p>W CIB seven 3.0 nie ma już klasycznych aplikacji, więc zakładki, linki w mailach z powiadomieniami, reguły w reverse proxy i ingress, które wskazują na <code>/camunda/app/</code>, przestaną działać w dniu przejścia na 3.0. W 2.2 obie wersje działają obok siebie, co daje czas, żeby przyzwyczaić ludzi do nowego interfejsu.</p>
"""),
("Wtyczki, formularze i lista kontrolna", r"""
<p>Rozszerzenia aplikacji webowych to część, której żadna recepta nie przeniesie w całości. Wtyczki Cockpitu i Tasklisty po stronie serwera rejestrują się przez ServiceLoadera, a interfejsy zmieniły pakiet: w Operatonie <code>org.operaton.bpm.cockpit.plugin.spi.CockpitPlugin</code>, w CIB seven <code>org.cibseven.bpm.cockpit.plugin.spi.CockpitPlugin</code>. Kod Javy przepisze recepta, plik w <code>META-INF/services</code> trzeba sprawdzić tak jak w modułach 5 i 6. Część kliencka wtyczek, czyli JavaScript ładowany przez Cockpit, korzysta z punktów rozszerzeń, które w klasycznych aplikacjach Operatona nadal istnieją, ale w nowym interfejsie Operatona i w kliencie webowym CIB seven działa to inaczej i wymaga osobnej oceny.</p>
<table>
<thead><tr><th>Element</th><th>Operaton 2.2 (klasyczne)</th><th>CIB seven 2.2</th><th>CIB seven 3.0</th></tr></thead>
<tbody>
<tr><td>Ścieżki w linkach i proxy</td><td>Zmiana na <code>/operaton/app/</code></td><td>Bez zmian</td><td>Zmiana na <code>/webapp/</code></td></tr>
<tr><td>Wtyczki Cockpitu po stronie serwera</td><td>Nowy pakiet SPI i nazwa pliku usług</td><td>Nowy pakiet SPI i nazwa pliku usług</td><td>Do przeniesienia na klienta webowego</td></tr>
<tr><td>Formularze embedded w Tasklist</td><td>Tasklist jak w Camundzie</td><td>Tasklist jak w Camundzie</td><td>Do sprawdzenia w kliencie webowym</td></tr>
<tr><td>Pole <code>camundaFormRef</code> w REST</td><td>Teraz <code>operatonFormRef</code></td><td>Bez zmian</td><td>Bez zmian</td></tr>
</tbody>
</table>
<p>Lista kontrolna tej części migracji:</p>
<ol>
<li><strong>Spis klientów REST.</strong> Workery, front-endy, integracje, skrypty operacyjne, z adresami i używanymi polami (moduł 3).</li>
<li><strong>Workery na starym kliencie.</strong> Mogą zostać na czas przełączenia; migracja na klienta forka po kolei, później.</li>
<li><strong>Pola z nazwą silnika.</strong> Przy Operatonie <code>camundaFormRef</code> → <code>operatonFormRef</code>.</li>
<li><strong>Ścieżki aplikacji webowych.</strong> Zakładki, linki w powiadomieniach, reverse proxy, ingress, monitorowanie dostępności.</li>
<li><strong>Uwierzytelnienie REST.</strong> Ten sam poziom ochrony co przed migracją, sprawdzony anonimowym zapytaniem.</li>
<li><strong>Wtyczki i formularze.</strong> Osobna ocena dla każdego rozszerzenia, szczególnie przed przejściem na CIB seven 3.0.</li>
</ol>
"""),
],
quiz=[
("Czym różnią się odpowiedzi /engine-rest w CIB seven 3.0 od Camundy 7.24 w 25 typowych zapytaniach?", ["Inne ścieżki", "Niczym", "Nowy format zmiennych", "Inne kody błędów"], 1, "Pliki z kluczami JSON były identyczne."),
("Które pole REST zmieniło nazwę w Operatonie?", ["businessKey", "camundaFormRef → operatonFormRef", "processDefinitionId", "tenantId"], 1, "Plus operatonIntegration w danych telemetrii."),
("Czy klient external task z Camundy 7.24 obsłużył fork bez zmian?", ["Nie, wymaga nowych pakietów", "Tak, oba forki, łącznie ze zmienną serializowaną Javą", "Tylko Operatona", "Tylko po zmianie adresu na /operaton-rest"], 1, "Klient rozmawia z silnikiem wyłącznie przez REST."),
("Dlaczego docelowo warto przejść na klienta forka?", ["Stary klient nie działa", "Klient Camundy 7.24 nie dostaje już poprawek", "Fork blokuje stare klienty", "Jest szybszy"], 1, "Na czas przełączenia stary klient wystarczy."),
("Co się dzieje po włączeniu webapps-neo w Operatonie 2.2.3?", ["Klasyczny Cockpit znika", "Nowy interfejs przejmuje korzeń aplikacji, klasyczny działa obok", "Trzeba zmienić bazę", "REST przestaje działać"], 1, "Odpowiada nawet na ścieżki /camunda/app/..."),
("Co z /camunda/app/cockpit w CIB seven 3.0?", ["Działa", "404, zostaje tylko klient webowy pod /webapp/", "Przekierowuje do /operaton/app", "Wymaga licencji"], 1, "Klasyczne aplikacje zostały usunięte w 3.0."),
("Czy REST forków jest domyślnie chroniony uwierzytelnieniem w Spring Boocie?", ["Tak, zawsze", "Nie, tak jak w Camundzie anonimowe zapytania i wdrożenia przechodzą", "Tylko w CIB seven", "Tylko w Operatonie"], 1, "Ochronę trzeba włączyć samodzielnie."),
],
)
