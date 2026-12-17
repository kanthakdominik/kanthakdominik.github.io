M = dict(
n=1, t="Dlaczego Camunda 8", short="Dlaczego Camunda 8", track="Fundamenty",
intro="Skąd wzięła się Camunda 8, czym różni się od poprzedniej wersji, z czego składa się platforma w wersji 8.10 i jak jest wydawana. Ten moduł daje mapę, do której odwołują się wszystkie następne.",
lessons=[
("Od biblioteki do platformy", r"""
<p>Camunda 7 była biblioteką Javy. Silnik działał w tym samym procesie co aplikacja, a cały stan, czyli instancje, zmienne, zadania i historia, trzymał w relacyjnej bazie danych. Ten model jest prosty do zrozumienia i bardzo wygodny w małej skali: kod biznesowy i silnik dzielą transakcję, a wyjątek wycofuje wszystko naraz. Ma jednak twardy sufit. Wszystkie węzły silnika współdzielą jedną bazę, więc to ona decyduje o przepustowości, a każda kolejna instancja procesu to kolejne wiersze w tych samych tabelach.</p>
<p><strong>Camunda 8</strong> odwraca ten układ. Silnikiem jest <strong>Zeebe</strong>, osobny, rozproszony system, z którym aplikacja rozmawia przez sieć. Zeebe nie trzyma stanu w relacyjnej bazie, tylko w <em>logu zdarzeń</em>: każda zmiana jest dopisywana na koniec logu, a log jest podzielony na partycje i replikowany między węzłami. Dzięki temu silnik skaluje się poziomo, przez dokładanie węzłów i partycji, a awaria jednego węzła nie zatrzymuje procesów.</p>
<p>Ta zmiana ma konsekwencje, które przewijają się przez cały kurs:</p>
<ul>
<li><strong>Kod nie działa wewnątrz silnika.</strong> Zadania serwisowe obsługują <em>job workery</em>, czyli kod w Twojej aplikacji, który pobiera pracę z silnika i zgłasza jej wynik.</li>
<li><strong>Nie ma wspólnej transakcji.</strong> Zapis w Twojej bazie i zakończenie zadania w silniku to dwa osobne kroki, więc kod musi być odporny na powtórzenia.</li>
<li><strong>Odczyt jest oddzielony od zapisu.</strong> Silnik wykonuje procesy, a dane do wyszukiwania i aplikacji webowych trafiają do osobnego magazynu z niewielkim opóźnieniem.</li>
<li><strong>Jeden język wyrażeń.</strong> Warunki, mapowania i właściwości dynamiczne pisze się w FEEL, a nie w JUEL.</li>
</ul>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Ta sama notacja, inny silnik</b></div><p>Modele BPMN wyglądają w obu wersjach podobnie i większość elementów przechodzi bez zmian. Różnica leży w tym, co dzieje się pod modelem: w C7 delegat wykonuje się w wątku silnika, a w C8 silnik tylko tworzy joba i czeka, aż ktoś go wykona. Kto to zrozumie na początku, uniknie większości nieporozumień przy przejściu.</p></aside>
<p>Pierwsza wersja Camundy 8, 8.0, ukazała się w kwietniu 2022 roku. Od tamtej pory platforma bardzo urosła: doszły konektory, REST API, formularze, agenci AI, relacyjne bazy jako magazyn danych i nowe narzędzia do modelowania. Ten kurs opisuje stan z wersji 8.10, wydanej w październiku 2026 roku.</p>
"""),
("Co składa się na platformę w 8.10", r"""
<p>Camunda 8 to nie jeden program, tylko kilka komponentów, które razem tworzą platformę. Warto od razu poznać ich nazwy, bo pojawiają się w dokumentacji, w Helm chartach i w komunikatach błędów.</p>
<table>
<thead><tr><th>Komponent</th><th>Do czego służy</th></tr></thead>
<tbody>
<tr><td><strong>Orchestration Cluster</strong></td><td>Rdzeń platformy, dostarczany od 8.8 jako jedna aplikacja: silnik Zeebe, Operate, Tasklist, Admin i REST API.</td></tr>
<tr><td>Zeebe</td><td>Silnik wykonujący procesy BPMN i decyzje DMN.</td></tr>
<tr><td>Operate</td><td>Podgląd instancji procesów, incydenty i naprawy.</td></tr>
<tr><td>Tasklist</td><td>Lista zadań dla ludzi i formularze.</td></tr>
<tr><td>Admin</td><td>Użytkownicy, grupy, role, tenanci i uprawnienia wewnątrz klastra.</td></tr>
<tr><td><strong>Camunda Hub</strong></td><td>Od 8.10 przeglądarkowe miejsce do modelowania, współpracy, testowania i zarządzania środowiskami; zastąpił Web Modeler i Console.</td></tr>
<tr><td>Desktop Modeler</td><td>Darmowa aplikacja desktopowa do BPMN, DMN i formularzy.</td></tr>
<tr><td>Connectors</td><td>Osobne środowisko uruchomieniowe gotowych integracji, takich jak REST, Kafka czy e-mail.</td></tr>
<tr><td>Optimize</td><td>Raporty, dashboardy i analiza procesów.</td></tr>
<tr><td>Management Identity</td><td>Tożsamość i dostęp dla komponentów poza klastrem, takich jak Hub i Optimize.</td></tr>
</tbody>
</table>
<p>Przy tej liczbie komponentów łatwo się zgubić, dlatego przydaje się prosty podział. <strong>W klastrze</strong> jest wszystko, co potrzebne, by procesy działały i by ludzie mogli je obsługiwać. <strong>Wokół klastra</strong> są narzędzia do projektowania (Hub, Modeler), integracji (konektory) i analizy (Optimize). Klaster może działać bez nich, one bez klastra nie mają sensu.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Stare nazwy w starych materiałach</b></div><p>W artykułach sprzed 8.8 Operate, Tasklist i Identity występują jako osobne aplikacje z osobnymi API, a modelowanie w przeglądarce nazywa się Web Modeler. Te informacje bywają nadal prawdziwe co do idei, ale nazwy, obrazy Dockera i ścieżki API się zmieniły. Przy każdym znalezionym przykładzie sprawdź, której wersji dotyczy.</p></aside>
"""),
("SaaS czy Self-Managed", r"""
<p>Camundę 8 można używać na dwa sposoby. W modelu <strong>SaaS</strong> klastry prowadzi Camunda: tworzysz je w Hubie, dostajesz adresy i poświadczenia, a aktualizacje, kopie zapasowe i skalowanie są po stronie dostawcy. W modelu <strong>Self-Managed</strong> uruchamiasz platformę na własnej infrastrukturze, zwykle na Kubernetesie z oficjalnym chartem Helm, i sam odpowiadasz za utrzymanie.</p>
<table>
<thead><tr><th>Pytanie</th><th>SaaS</th><th>Self-Managed</th></tr></thead>
<tbody>
<tr><td>Kto utrzymuje klaster?</td><td>Camunda</td><td>Twój zespół</td></tr>
<tr><td>Gdzie są dane?</td><td>W regionie chmury wybranym przy zakładaniu klastra</td><td>Tam, gdzie je postawisz</td></tr>
<tr><td>Kiedy pasuje?</td><td>Gdy liczy się szybki start i brak zespołu platformowego</td><td>Gdy wymagania prawne, sieciowe albo koszty przemawiają za własną infrastrukturą</td></tr>
<tr><td>Licencja na produkcję</td><td>Subskrypcja</td><td>Od wersji 8.6 licencja enterprise</td></tr>
</tbody>
</table>
<p>Do nauki i programowania lokalnie nie potrzebujesz licencji: Self-Managed można uruchomić na własnym komputerze bez opłat. Licencja enterprise jest potrzebna dopiero przy użyciu produkcyjnym.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Licencja to decyzja architektoniczna</b></div><p>Zespoły, które znają Camundę 7 Community Edition, często zakładają, że Camunda 8 też jest „darmowa na produkcji”. Od 8.6 tak nie jest. Sprawdź warunki licencji na początku projektu, a nie tydzień przed wdrożeniem.</p></aside>
<p>W tym kursie przykłady działają lokalnie, w modelu Self-Managed. Wszystko, czego się nauczysz o modelowaniu, workerach i API, działa tak samo w SaaS; różnią się adresy, sposób uwierzytelniania i to, kto odpowiada za utrzymanie.</p>
"""),
("Jak wydawana jest Camunda 8", r"""
<p>Camunda 8 ma stały rytm: nowa wersja minor ukazuje się co pół roku, w kwietniu i w październiku. Każda wersja jest utrzymywana przez 18 miesięcy, więc w danym momencie wspierane są trzy kolejne wersje.</p>
<table>
<thead><tr><th>Wersja</th><th>Wydana</th><th>Utrzymywana do</th></tr></thead>
<tbody>
<tr><td>8.8</td><td>październik 2025</td><td>kwiecień 2027</td></tr>
<tr><td>8.9</td><td>kwiecień 2026</td><td>październik 2027</td></tr>
<tr><td>8.10</td><td>październik 2026</td><td>kwiecień 2028</td></tr>
</tbody>
</table>
<p>W Self-Managed aktualizuje się <strong>o jedną wersję minor na raz</strong>: z 8.8 na 8.9, potem z 8.9 na 8.10. Przeskoczenie wersji nie jest wspierane, bo każda aktualizacja może migrować dane w magazynie i zmieniać konfigurację. Wersje patch, takie jak 8.10.1 czy 8.10.2, zawierają poprawki i warto je instalować na bieżąco.</p>
<p>Kilka wersji przyniosło zmiany, które warto znać, bo tłumaczą wygląd dzisiejszej platformy:</p>
<ul>
<li><strong>8.6</strong>: listenery wykonania, tagi wersji, pierwsze REST API klastra, Camunda 8 Run i nowa licencja Self-Managed.</li>
<li><strong>8.7</strong>: podprocesy ad hoc, które później stały się podstawą agentów AI.</li>
<li><strong>8.8</strong>: Orchestration Cluster jako jedna aplikacja, REST API jako domyślny protokół, CamundaClient zamiast ZeebeClient.</li>
<li><strong>8.9</strong>: relacyjne bazy danych jako secondary storage, dziennik audytu, zdarzenia warunkowe.</li>
<li><strong>8.10</strong>: Camunda Hub, Business ID, wstrzymywanie instancji, natywne szablony agentów AI, usunięcie ZeebeClient i Zeebe Process Test.</li>
</ul>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Planuj aktualizacje jak sprint, nie jak awarię</b></div><p>Półroczny rytm oznacza, że projekt trwający dwa lata przejdzie co najmniej trzy aktualizacje. Zespoły, które wpisują je do kalendarza i ćwiczą na środowisku testowym, przechodzą je w kilka dni. Zespoły, które odkładają je do końca wsparcia, robią potem kilka skoków naraz pod presją.</p></aside>
"""),
("Jak korzystać z tego kursu", r"""
<p>Kurs ma 26 modułów ułożonych w sześć ścieżek. Pierwsze trzy moduły dają fundament i warto przejść je po kolei. Dalej możesz wybierać: osoba modelująca procesy skorzysta najbardziej z modułów 4–8 i 13–17, programista z 9–12, 19 i 20, a osoba odpowiedzialna za platformę z 18 i 21–24.</p>
<p>W lekcjach pojawiają się cztery rodzaje ramek:</p>
<ul>
<li><strong>W Camunda 7</strong> pokazuje, jak to samo działało w poprzedniej wersji. Jeśli jej nie znasz, możesz je pomijać.</li>
<li><strong>Wskazówka</strong> to praktyczna rada, która oszczędza czas.</li>
<li><strong>Uwaga</strong> ostrzega przed pułapką, w którą łatwo wpaść.</li>
<li><strong>Z życia projektu</strong> opisuje sytuację z prawdziwych wdrożeń.</li>
</ul>
<p>Każdy moduł kończy się quizem. Zalicza go co najmniej 70% poprawnych odpowiedzi, a postęp zapisuje się w tej przeglądarce. Przykłady kodu są w Javie z Spring Boot, bo to najczęstszy stos w projektach z Camundą, ale idee przenoszą się na inne języki.</p>
<p><strong>Czego potrzebujesz:</strong> Javy 17 lub nowszej, Mavena albo Gradle, Dockera (przyda się do testów i do Docker Compose) oraz Desktop Modelera. Konto SaaS nie jest wymagane.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Kurs i baza wiedzy się uzupełniają</b></div><p>Kurs prowadzi krok po kroku i sprawdza zrozumienie quizami. Baza wiedzy na tej samej stronie jest referencją: gdy w pracy potrzebujesz szybko sprawdzić szczegół, na przykład ścieżkę REST API albo typ incydentu, szukaj tam, w rozdziałach Camundy 8 i w ściągawkach.</p></aside>
"""),
],
quiz=[
("Gdzie Zeebe trzyma główny stan instancji procesów?", ["W relacyjnej bazie danych współdzielonej przez węzły", "W replikowanym logu zdarzeń podzielonym na partycje", "W pamięci aplikacji, która uruchomiła proces", "W Elasticsearchu"], 1, "Stan główny to log tylko do dopisywania na każdej partycji, replikowany między brokerami. Elasticsearch, OpenSearch albo relacyjna baza to secondary storage do odczytu."),
("Co oznacza brak wspólnej transakcji między workerem a silnikiem?", ["Że workery nie mogą korzystać z bazy danych", "Że zapis w Twojej bazie i zakończenie joba to dwa osobne kroki, więc kod musi znosić powtórzenia", "Że silnik nie gwarantuje wykonania zadania", "Że każde zadanie trzeba oznaczyć jako asynchroniczne"], 1, "Zakończenie joba może się nie udać po tym, jak Twoja transakcja już się zatwierdziła. Silnik wtedy ponowi joba, dlatego workery powinny być idempotentne."),
("Który komponent od 8.10 zastępuje Web Modeler i Console?", ["Desktop Modeler", "Admin", "Camunda Hub", "Management Identity"], 2, "Camunda Hub łączy modelowanie w przeglądarce, współpracę i zarządzanie środowiskami."),
("Co jest potrzebne, by używać Camundy 8 Self-Managed na produkcji (od 8.6)?", ["Nic, edycja Self-Managed jest darmowa także na produkcji", "Licencja enterprise", "Konto SaaS", "Zgoda na wysyłanie telemetrii"], 1, "Do nauki i programowania lokalnie licencja nie jest potrzebna, ale użycie produkcyjne Self-Managed wymaga od 8.6 licencji enterprise."),
("Jak aktualizuje się Self-Managed z 8.8 do 8.10?", ["Bezpośrednio, jednym krokiem", "Przez 8.9: o jedną wersję minor na raz", "Tylko przez reinstalację z eksportem danych", "Wymaga to zawsze wsparcia Camundy"], 1, "Wspierana ścieżka to jedna wersja minor na raz, bo każda aktualizacja może migrować dane i konfigurację."),
("Jak długo utrzymywana jest każda wersja minor Camundy 8?", ["6 miesięcy", "12 miesięcy", "18 miesięcy", "36 miesięcy"], 2, "Wersje wychodzą co pół roku i każda jest utrzymywana 18 miesięcy, więc wspierane są jednocześnie trzy wersje."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm01_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
