import os, runpy
here = os.path.dirname(os.path.abspath(__file__))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm12_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=12, t="Utrzymanie forka", short="Utrzymanie", track="Po migracji",
intro="Migracja kończy się w dniu przełączenia, a utrzymanie dopiero się zaczyna. Ten moduł pokazuje, skąd brać poprawki w każdym z forków i co dostaje użytkownik bez umowy, jak wygląda aktualizacja w obrębie linii na prawdziwej bazie, co jest w oficjalnych obrazach i dystrybucji Run oraz na co patrzeć, żeby wiedzieć, czy projekt, na którym stoi system, ma się dobrze.",
lessons=[
("Linie wydań: co dostaje społeczność", r"""
<p>Oba forki wydają nowe wersje regularnie, ale w zupełnie innym rytmie i na innych zasadach. To najważniejsza różnica dla utrzymania, a łatwo ją przeoczyć przy wyborze, bo widać ją dopiero w kalendarzu wydań.</p>
<table>
<thead><tr><th></th><th>Operaton</th><th>CIB seven</th></tr></thead>
<tbody>
<tr><td>Rytm</td><td>Wydanie poprawkowe co miesiąc (2.2.0 w październiku 2026, 2.2.3 18 grudnia)</td><td>Wydanie główne dwa razy w roku, w maju i listopadzie (2.2.0 31 maja, 3.0.0 20 listopada 2026)</td></tr>
<tr><td>Poprawki dla wszystkich</td><td>Tak: każde wydanie w Maven Central i Docker Hub</td><td>Nie: 2.2.1 do 2.2.6 i 3.0.1 wyszły jako Community+ i Enterprise</td></tr>
<tr><td>Skąd poprawki</td><td>Maven Central</td><td><code>artifacts.cibseven.org</code>, repozytoria wymagające danych logowania</td></tr>
<tr><td>Wspierane linie</td><td>Tylko najnowsza (2.2.x); 2.1.x i 1.1.x zakończone</td><td>3.0.x najnowsza, 2.2.x i 2.1.x w utrzymaniu (do 2027), 2.0.x zakończona</td></tr>
</tbody>
</table>
<p>W praktyce oznacza to dwie różne strategie. Użytkownik Operatona dostaje poprawki bezpieczeństwa za darmo, ale tylko w najnowszej linii, więc musi nadążać za nią i co kilka miesięcy przechodzić na kolejną wersję minor, czasem razem z nowym Spring Bootem (2.0 przyniosło Spring Boota 4). Użytkownik CIB seven bez umowy dostaje nowe wersje dwa razy w roku i między nimi nie ma poprawek. Długie wsparcie starszych linii istnieje, ale za danymi logowania do repozytorium Community+ albo Enterprise, których warunków publiczna dokumentacja nie opisuje.</p>
""" + code('text', C['TAGS']) + r"""
<p>Ta sama różnica widać w obrazach w Docker Hub: Operaton ma znacznik dla każdej poprawki i każdej wersji Javy, CIB seven tylko dla wydań głównych. Przy planowaniu warto zapisać w dokumentacji systemu, która ścieżka obowiązuje: albo regularne przejścia na nowe wersje minor, albo umowa, która daje poprawki dla linii, na której system stoi.</p>
""" + frame('warn', 'Uwaga', 'Ta sama sytuacja co przy Camundzie 7', r"""<p>Ostatnie lata Camundy 7 Community wyglądały podobnie do modelu CIB seven: wydania minor dla wszystkich, poprawki tylko w wersji Enterprise (moduł 1 kursu C7). Kto migruje z Camundy, bo skończyły się poprawki, powinien świadomie wybrać, czy chce znów tego samego układu.</p>""") + r"""
"""),
("Aktualizacja poprawkowa w praktyce", r"""
<p>Najczęstsza czynność utrzymaniowa to aktualizacja w obrębie linii, na przykład z Operatona 2.2.2 na 2.2.3. Sprawdziliśmy ją na kopii bazy z modułu 4: Run 2.2.2 przejął bazę po Camundzie, dokończyliśmy na nim jedno zadanie, potem zatrzymaliśmy go i uruchomiliśmy 2.2.3 na tej samej bazie.</p>
""" + code('text', C['PATCH_RUN']) + r"""
<p>Przerwa trwała 14 sekund, schemat się nie zmienił, a zadania utworzone przez trzy różne silniki (Camunda, 2.2.2 i 2.2.3) czekały w tej samej kolejce. Wydania poprawkowe nie mają skryptów bazy, więc przy kilku węzłach można je też wymieniać po kolei, bez przerwy dla użytkowników, tak jak przy wydaniach poprawkowych Camundy 7.</p>
<p>Ciekawsze jest to, co się zmieniło w środku. Porównaliśmy listy bibliotek obu dystrybucji:</p>
""" + code('text', C['PATCH_LIBS']) + r"""
<p>Wydanie poprawkowe silnika to w dużej części nowe wersje bibliotek zewnętrznych, w tym Spring Boota, Springa i Tomcata. W aplikacji z silnikiem osadzonym to samo dzieje się dopiero wtedy, gdy podniesiemy razem wersję forka i Spring Boota. Sam BOM forka nie zmieni wersji Spring Boota, który przychodzi z rodzica projektu.</p>
<ol>
<li><strong>Przeczytaj informacje o wydaniu.</strong> Szukaj zmian zachowania i nowych domyślnych ustawień, nie tylko listy poprawek.</li>
<li><strong>Podnieś razem fork i Spring Boota.</strong> W wersji, z którą fork był testowany (u Operatona 2.2.3 to Spring Boot 4.1.4).</li>
<li><strong>Uruchom testy i porównaj wyniki.</strong> Skrypt z modułu 11 nadaje się do tego bez zmian.</li>
<li><strong>Sprawdź skrypty bazy.</strong> W obrębie linii nie powinno ich być; jeśli są, postępuj jak w module 8.</li>
<li><strong>Wymieniaj węzły po kolei.</strong> Przy jednym węźle przerwa to czas startu aplikacji.</li>
</ol>
"""),
("Obrazy i dystrybucja Run", r"""
<p>Oficjalny obraz Camundy 7 zniknął z Docker Hub, a oba forki mają własne. W laboratorium nie było Dockera, więc odczytaliśmy konfigurację obrazów przez API rejestru, rozpakowaliśmy ich warstwy i uruchomiliśmy znalezioną w nich dystrybucję Run zwykłą Javą:</p>
""" + code('text', C['IMAGES']) + r"""
<p>Oba obrazy wyglądają jak obraz Camundy, z którego wyrosły: Alpine, <code>tini</code> jako proces startowy, użytkownik bez uprawnień administratora i te same zmienne <code>DB_URL</code>, <code>DB_USERNAME</code>, <code>DB_PASSWORD</code>. Kto uruchamiał Camundę Run w kontenerze, zmieni głównie nazwę obrazu. CIB seven zostawił nawet użytkownika <code>camunda</code> i katalog <code>/camunda</code>, co ułatwia przeniesienie wolumenów i skryptów.</p>
<p>Różnice są w dodatkach. Obraz CIB seven jest większy głównie przez biblioteki konektora AI i serwera MCP (217 MB), włączane zmienną <code>AI_AGENT_ENABLED</code>. Operaton ma osobne znaczniki dla Javy 17, 21 i 25, a domyślny obraz działa na Javie 17. Do metryk Operaton dołącza agenta JMX Prometheus, a CIB seven agenta OpenTelemetry.</p>
""" + frame('c7', 'Operaton i CIB seven', 'Run nie ma Twojego kodu', r"""<p>Run to gotowy silnik bez kodu aplikacji. Delegaty Java, listenery i własne wtyczki trzeba do niego dołożyć jako JAR w <code>configuration/userlib</code> albo przenieść do zewnętrznych workerów. Jeśli system na Camundzie 7 był aplikacją Spring Boot z osadzonym silnikiem, naturalną drogą jest ta sama aplikacja na forku (moduły 5 i 6), a nie Run.</p>""") + r"""
"""),
("Run na bazie po Camundzie: domyślne ustawienia", r"""
<p>Dystrybucja Run ma dwa tryby: domyślny, pomyślany do wypróbowania, i produkcyjny, włączany flagą <code>--production</code>. Uruchomiliśmy oba forki w trybie domyślnym na kopii bazy po Camundzie, tak jak mógłby to zrobić ktoś, kto tylko chce sprawdzić, czy fork wstanie na jego danych:</p>
""" + code('text', C['RUN_DEFAULT']) + r"""
<p>W obu forkach tryb domyślny wdraża do bazy przykładową aplikację z fakturami i uruchamia osiem jej instancji. Na kopii to tylko śmieci, ale na bazie produkcyjnej byłyby to obce definicje i instancje widoczne w Cockpicie i w raportach. W CIB seven tryb domyślny ma też uwierzytelnianie <code>pseudo</code>, które przepuszcza żądanie bez hasła i z błędnym hasłem, oraz tworzy piętnaście tabel klienta webowego bez wpisu w dzienniku schematu (to samo widzieliśmy w module 8). Tryb produkcyjny wygląda zupełnie inaczej:</p>
""" + code('text', C['RUN_PROD']) + r"""
<p>Hasło użytkownika <code>demo</code> z tabel Camundy działa w obu forkach, a anonimowe żądanie dostaje 401. Plik <code>production.yml</code> włącza też autoryzacje, politykę haseł i kontrolę typów przy deserializacji, z pustymi listami <code>deserialization-allowed-packages</code> i <code>deserialization-allowed-classes</code>. Jeśli system ma zmienne Java z Camundy (moduł 9), te listy trzeba świadomie wypełnić albo najpierw przekonwertować zmienne na JSON.</p>
""" + frame('tip', 'Dobra praktyka', 'Zawsze z --production i własnym plikiem', r"""<p>Na każdej bazie z prawdziwymi danymi uruchamiaj Run z flagą <code>--production</code> i własną kopią <code>production.yml</code>. W CIB seven ustaw stały <code>jwtSecret</code> klienta webowego: tryb domyślny zapisuje losowy klucz w katalogu <code>configuration/userlib</code>, który w kontenerze bez wolumenu powstaje od nowa przy każdym starcie, a każda replika ma wtedy inny klucz.</p>""") + r"""
"""),
("Monitoring, bezpieczeństwo i kondycja projektu", r"""
<p>Monitoring po migracji wygląda prawie tak samo jak na Camundzie. Oba forki mają w Run punkt <code>/actuator/health</code> z grupami <code>liveness</code> i <code>readiness</code> dla sond Kubernetesa, ten sam REST metryk (<code>/engine-rest/metrics</code>), te same tabele incydentów i te same zapytania o zadania z wyczerpanymi próbami. Zmieniają się nazwy w logach (<code>org.operaton.bpm</code>, <code>org.cibseven.bpm</code>), więc filtry i alerty oparte na nazwach loggerów trzeba poprawić razem z kodem. Kody komunikatów, takie jak <code>ENGINE-14006</code>, zostały takie same.</p>
<p>Śledzenie bezpieczeństwa wymaga dwóch źródeł. Pierwsze to biuletyny forka: oba przyjmują zgłoszenia przez GitHub Security Advisories i tam je publikują. Drugie to biblioteki zewnętrzne, które przy forku są ważniejsze niż sam silnik, bo to w nich najczęściej pojawiają się podatności. Pomaga w tym lista składników dołączona do dystrybucji:</p>
""" + code('text', C['SBOM']) + r"""
<p>Taki plik można podać skanerowi podatności zamiast budować własną listę. W aplikacji z silnikiem osadzonym tę samą listę wygeneruje wtyczka CycloneDX do Mavena.</p>
<table>
<thead><tr><th>Sygnał</th><th>Operaton (grudzień 2026)</th><th>CIB seven (grudzień 2026)</th></tr></thead>
<tbody>
<tr><td>Kto rozwija</td><td>Społeczność wolontariuszy, 18 osób w ostatnich 6 miesiącach</td><td>Firma CIB software GmbH, 18 osób, prawie wszystkie z cib.de</td></tr>
<tr><td>Aktywność</td><td>505 commitów ludzi i 477 botów w 6 miesięcy</td><td>262 commity w 6 miesięcy</td></tr>
<tr><td>Obietnica w polityce bezpieczeństwa</td><td>Bez gwarantowanych terminów, poprawki dla najnowszej wersji</td><td>Odesłanie do przewodnika; długie wsparcie w ofercie firmy</td></tr>
<tr><td>Wsparcie komercyjne</td><td>W dokumentach projektu nie znaleźliśmy oferty</td><td>Enterprise i Community+ od CIB</td></tr>
</tbody>
</table>
<p>Te liczby to zdjęcie z jednego dnia. Warto je sprawdzać co kwartał razem z przeglądem zależności: rytm wydań, czas reakcji na zgłoszenia bezpieczeństwa, liczba aktywnych osób spoza jednej firmy. Spadek któregoś z nich to sygnał, żeby wcześniej wrócić do planu przejścia na Camundę 8 albo inny silnik, o czym mówi następny moduł.</p>
"""),
],
quiz=[
("Skąd użytkownik CIB seven bez umowy bierze poprawki między wydaniami głównymi?", ["Z Maven Central", "Nie ma ich: wersje poprawkowe wychodzą jako Community+ i Enterprise", "Z Docker Hub", "Z GitHub Releases"], 1, "Publicznie wychodzą tylko wydania z maja i listopada."),
("Którą linię Operatona projekt utrzymuje?", ["Wszystkie od 1.0", "Tylko najnowszą (2.2.x)", "1.1.x i 2.2.x", "Tylko wersje LTS"], 1, "2.1.x i 1.1.x mają status end of life."),
("Co zmieniła aktualizacja Operatona 2.2.2 → 2.2.3 w bazie?", ["Dodała tabele", "Nic: dziennik schematu bez nowego wpisu", "Wymagała skryptu", "Zmieniła indeksy"], 1, "Przerwa trwała 14 s, zadania czekały dalej."),
("Co było dużą częścią zmian w wydaniu poprawkowym 2.2.3?", ["Nowe tabele", "49 nowych wersji bibliotek zewnętrznych, w tym Spring Boot i Tomcat", "Nowy modeler", "Zmiana API REST"], 1, "Przy silniku osadzonym trzeba podnieść też Spring Boota."),
("Co robi Run obu forków w trybie domyślnym na Twojej bazie?", ["Nic", "Wdraża przykładową aplikację z fakturami i uruchamia jej instancje", "Czyści historię", "Odmawia startu"], 1, "Na bazie z prawdziwymi danymi uruchamiaj --production."),
("Jak zachowuje się REST CIB seven Run w trybie domyślnym (auth: pseudo)?", ["Wymaga poprawnego hasła", "Przepuszcza żądanie bez hasła i z błędnym hasłem", "Wymaga tokenu JWT", "Wyłącza REST"], 1, "W trybie --production anonimowe żądanie dostaje 401."),
("Co trzeba poprawić w monitoringu po migracji?", ["Kody ENGINE-", "Filtry oparte na nazwach loggerów (org.camunda → org.operaton / org.cibseven)", "Sondy actuatora", "REST metryk"], 1, "Kody komunikatów zostały takie same."),
],
)
