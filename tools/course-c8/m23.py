M = dict(
n=23, t="Monitoring, backup i upgrade'y", short="Monitoring i backup", track="Operacje i jakość",
intro="Jak utrzymywać Camundę 8 przy życiu: metryki i health checki, co alarmować, logi, spójne kopie zapasowe brokerów i magazynu drugorzędnego, cykl wydań i bezpieczna ścieżka aktualizacji.",
lessons=[
("Co mierzyć", r"""
<p>Każdy komponent klastra wystawia metryki w formacie Prometheusa i endpointy zdrowia przez Spring Boot Actuator na porcie zarządczym (domyślnie 9600): <code>/actuator/prometheus</code> dla metryk i <code>/actuator/health</code> z wariantami liveness i readiness dla Kubernetesa. Camunda udostępnia gotowe dashboardy Grafany, od których warto zacząć zamiast budować własne od zera.</p>
<p>Metryk są setki. Na początek wystarczy pilnować kilku grup, bo to one mówią, czy procesy idą do przodu:</p>
<table>
<thead><tr><th>Obszar</th><th>Na co patrzeć</th><th>Co znaczy wzrost</th></tr></thead>
<tbody>
<tr><td>Przepustowość</td><td>przetworzone rekordy i utworzone instancje na sekundę</td><td>więcej ruchu; spadek przy stałym ruchu to problem</td></tr>
<tr><td>Backpressure</td><td>liczba odrzuconych żądań</td><td>broker nie nadąża, klienci dostają <code>RESOURCE_EXHAUSTED</code></td></tr>
<tr><td>Opóźnienie eksportu</td><td>różnica między ostatnim zapisanym a ostatnim wyeksportowanym rekordem</td><td>Operate i Tasklist pokazują coraz starsze dane</td></tr>
<tr><td>Dysk brokera</td><td>zajętość i tempo przyrostu</td><td>log nie jest kompaktowany, zwykle przez zablokowany eksport</td></tr>
<tr><td>Zdrowie partycji</td><td>lider i followerzy każdej partycji, stan zdrowia</td><td>partycja bez lidera nie przetwarza niczego</td></tr>
<tr><td>Workery</td><td>aktywowane, zakończone i nieudane joby, czas obsługi</td><td>wolny system zewnętrzny albo błąd w kodzie</td></tr>
</tbody>
</table>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Metryki workerów są po twojej stronie</b></div><p>Starter Spring Boot wystawia metryki workerów przez Micrometer w twojej aplikacji. Klaster widzi joby, ale nie wie, ile czasu twój kod czeka na system zewnętrzny. Te dwie perspektywy razem pokazują, gdzie naprawdę jest wąskie gardło.</p></aside>
"""),
("Alerty, które mają sens", r"""
<p>Dobry alert budzi kogoś tylko wtedy, gdy trzeba coś zrobić. Dla Camundy 8 sprawdza się krótka lista:</p>
<ol>
<li><strong>Partycja bez zdrowego lidera dłużej niż kilka minut.</strong> Część instancji stoi, a klienci dostają błędy.</li>
<li><strong>Dysk brokera powyżej progu, na przykład 80 procent.</strong> Po przekroczeniu progu wysokiego zapełnienia broker przestaje przyjmować nowe polecenia, żeby się nie zapchać.</li>
<li><strong>Opóźnienie eksportu rośnie stale przez kwadrans.</strong> Magazyn drugorzędny nie nadąża albo eksporter jest zablokowany, a log rośnie.</li>
<li><strong>Utrzymujący się backpressure.</strong> Pojedyncze odrzucenia są normalne, stały poziom znaczy za mało zasobów.</li>
<li><strong>Wzrost liczby incydentów.</strong> To alert biznesowy: proces się zatrzymuje, choć technicznie wszystko działa.</li>
</ol>
<p>Ostatni punkt łatwo przeoczyć, bo nie jest metryką infrastruktury. Liczbę otwartych incydentów można odczytać z API v2 albo z Operate. Nagły skok zwykle oznacza nowe wdrożenie z błędem albo awarię systemu, z którym rozmawiają workery.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Zatrzymany eksport zapycha dysk</b></div><p>Broker może skasować stare fragmenty logu dopiero wtedy, gdy wszystkie eksportery je przetworzyły. Gdy Elasticsearch leży przez kilka godzin, log brokera rośnie bez końca. Dlatego alert na opóźnienie eksportu jest tak samo ważny jak alert na dysk.</p></aside>
"""),
("Kopie zapasowe", r"""
<p>Stan Camundy 8 leży w dwóch miejscach: w logu i stanie brokerów (dane główne) oraz w magazynie drugorzędnym (dane do wyszukiwania dla Operate, Tasklist i API). Kopia zapasowa musi obejmować oba i musi być spójna, czyli wykonana w taki sposób, żeby po odtworzeniu obie części pasowały do siebie.</p>
<p>Camunda ma do tego API kopii zapasowych: wywołujesz utworzenie kopii z identyfikatorem, brokery zapisują swoje dane do magazynu obiektowego (S3, GCS, Azure Blob), a komponenty z danymi drugorzędnymi tworzą snapshoty w swoim magazynie. Dokładna kolejność kroków jest opisana w dokumentacji dla twojej wersji i trzeba jej przestrzegać co do joty, bo odwrócenie kolejności daje kopię, która wygląda dobrze, ale po odtworzeniu się nie zgadza.</p>
<p>Elementy spoza klastra orkiestracji (baza Web Modelera, baza Management Identity, Keycloak) mają własne kopie, robione narzędziami tych baz.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Odtworzenie jako ćwiczenie kwartalne</b></div><p>W jednym zespole odtworzenie kopii na środowisko testowe było zadaniem w kalendarzu raz na kwartał. Za drugim razem wyszło, że zmieniona polityka retencji w magazynie obiektowym kasowała fragmenty kopii po 30 dniach. Bez ćwiczenia dowiedzieliby się o tym przy awarii.</p></aside>
"""),
("Cykl wydań i okno wsparcia", r"""
<p>Camunda 8 wydaje wersję minor dwa razy w roku, w kwietniu i październiku. Każda wersja jest utrzymywana przez około 18 miesięcy, więc wspierane są jednocześnie trzy ostatnie wersje. Dla przykładu 8.8 ma wsparcie do 13 kwietnia 2027, 8.9 do 12 października 2027, a 8.10 do 11 kwietnia 2028. W tym czasie wychodzą wersje patch z poprawkami błędów i bezpieczeństwa.</p>
<p>Plan, który się sprawdza: aktualizować patche regularnie, na przykład co miesiąc, a minora raz w roku, przeskakując na wersję, która jest już kilka miesięcy na rynku i ma kilka wydań poprawkowych. Tak nigdy nie wypada się z okna wsparcia, a jednocześnie nie jest się pierwszym, który trafia na nowe błędy.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Skrypty SQL między wersjami</b></div><p>W C7 upgrade oznaczał skrypty migracji schematu bazy i nową wersję biblioteki silnika w aplikacji. W C8 aktualizuje się kontenery klastra, a dane brokerów migrują się same przy starcie nowej wersji. Za to trzeba pilnować zgodności klienta, magazynu drugorzędnego i charta.</p></aside>
"""),
("Bezpieczny upgrade", r"""
<p>Upgrade wersji minor to zaplanowana operacja, nie zmiana jednej liczby w pliku values:</p>
<ol>
<li><strong>Przeczytaj uwagi do wydania i przewodnik aktualizacji.</strong> Szukaj usunięć i zmian zachowania, na przykład w 8.10 usunięto API v1 Operate i Tasklist, ZeebeClient i Zeebe Process Test.</li>
<li><strong>Sprawdź zgodność zależności.</strong> Wersje Javy, Elasticsearch lub OpenSearch, charta, Helma i startera w aplikacjach muszą być na liście wspieranych.</li>
<li><strong>Nie przeskakuj wersji minor.</strong> Z 8.8 na 8.10 idzie się przez 8.9, bo migracje danych są pisane dla sąsiednich wersji.</li>
<li><strong>Zrób kopię zapasową tuż przed aktualizacją.</strong> Powrót do starszej wersji po migracji danych nie jest wspierany, jedyną drogą wstecz jest odtworzenie kopii.</li>
<li><strong>Przećwicz na środowisku z danymi podobnymi do produkcyjnych.</strong> Uruchom testy procesów i sprawdź, czy workery i integracje działają.</li>
<li><strong>Zaktualizuj klientów w aplikacjach.</strong> Klient może być starszy od klastra w ramach zasad zgodności, ale nowe funkcje wymagają nowego klienta.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Usunięte API to najczęstsza niespodzianka</b></div><p>Aplikacje, które latami wołały API v1 Operate albo używały ZeebeClient, przestają działać po aktualizacji do 8.10. Wyszukaj w kodzie odwołania do usuniętych interfejsów, zanim zaplanujesz okno serwisowe.</p></aside>
"""),
],
quiz=[
("Gdzie komponent klastra wystawia metryki Prometheusa?", ["Na porcie 26500", "Na porcie zarządczym, /actuator/prometheus", "W Operate", "W logu brokera"], 1, "Domyślny port zarządczy to 9600."),
("Rośnie opóźnienie eksportu. Jaki jest skutek uboczny dla brokera?", ["Żaden", "Log nie jest kompaktowany i dysk się zapełnia", "Spada liczba partycji", "Wyłącza się gRPC"], 1, "Broker czyści log dopiero po eksporcie."),
("Co obejmuje spójna kopia zapasowa klastra orkiestracji?", ["Tylko brokery", "Tylko Elasticsearch", "Dane brokerów i magazyn drugorzędny wykonane we właściwej kolejności", "Tylko modele BPMN"], 2, "Obie części muszą do siebie pasować po odtworzeniu."),
("Jak długo utrzymywana jest wersja minor Camundy 8?", ["6 miesięcy", "Około 18 miesięcy", "5 lat", "Do następnej wersji"], 1, "Na przykład 8.10: od października 2026 do kwietnia 2028."),
("Jak zaktualizować z 8.8 do 8.10?", ["Bezpośrednio", "Przez 8.9", "Przez reinstalację", "Nie da się"], 1, "Wersji minor się nie przeskakuje."),
("Jaka jest droga powrotu po nieudanym upgradzie z migracją danych?", ["helm rollback", "Odtworzenie kopii zapasowej", "Restart brokerów", "Usunięcie partycji"], 1, "Downgrade danych nie jest wspierany."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm23_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
