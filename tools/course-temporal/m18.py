import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm18_code.py'))
code = C['code']

M = dict(
n=18, t="Temporal u siebie", short="Temporal u siebie", track="Produkcja",
intro="Serwer deweloperski z modułu 3 to cały Temporal w jednym procesie z SQLite. W produkcji te same usługi działają osobno, w kilku kopiach, na prawdziwej bazie, a ty odpowiadasz za ich konfigurację i aktualizacje. Zbudowaliśmy klaster z czterema osobnymi usługami na PostgreSQL w wersji 1.31.4, rozłożyliśmy shardy na dwa hosty historii, spróbowaliśmy zmienić liczbę shardów i zaktualizowaliśmy klaster do 1.32.3 w trakcie działania dwudziestu workflow. Na koniec przeglądamy oficjalny chart Helm dla Kubernetesa.",
lessons=[
("Usługi serwera", r"""
<p>Serwer Temporala to jeden plik wykonywalny, który może uruchomić cztery usługi naraz albo tylko wybrane. W produkcji każda działa osobno, bo ma inny profil obciążenia i skaluje się niezależnie:</p>
<table>
<thead><tr><th>Usługa</th><th>Port gRPC</th><th>Rola</th></tr></thead>
<tbody>
<tr><td>frontend</td><td>7233</td><td>Brama API: przyjmuje wywołania klientów i workerów, sprawdza limity i uprawnienia, kieruje dalej</td></tr>
<tr><td>history</td><td>7234</td><td>Właściciel stanu: zapisuje zdarzenia, prowadzi timery i kolejki zadań wewnętrznych, podzielony na shardy</td></tr>
<tr><td>matching</td><td>7235</td><td>Kolejki zadań: dopasowuje zadania do pollerów workerów, obsługuje priorytety i partycje z modułu 15</td></tr>
<tr><td>worker</td><td>7239</td><td>Wewnętrzne workflow systemowe: harmonogramy, operacje wsadowe, czyszczenie, replikacja</td></tr>
</tbody>
</table>
<p>Obraz <code>temporalio/server</code> wybiera usługi zmienną <code>TEMPORAL_SERVICES</code>, a resztę konfiguracji bierze ze zmiennych środowiskowych wbudowanego szablonu. Rozbiliśmy klaster z modułu 3 na cztery kontenery, które dzielą tę samą bazę:</p>
""" + code('yaml', C['COMPOSE']) + code('text', C['GOSSIP']) + r"""
<p>Usługi znajdują się nawzajem bez żadnej konfiguracji adresów. Każda przy starcie zapisuje się w tabeli członkostwa w bazie, a potem wymienia informacje z pozostałymi protokołem plotkowania. Narzędzie <code>tdbg</code> z obrazu <code>admin-tools</code> pokazuje ten stan.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Wszystkie usługi naraz przy pierwszym starcie</b></div><p>Przy pierwszym uruchomieniu kontener usługi worker się wyłączył, a przy aktualizacji to samo spotkało jedną z dwóch kopii history:</p>""" + code('text', C['RACE']) + r"""<p>Każda usługa przy starcie zapisuje metadane klastra z kontrolą wersji. Gdy kilka startuje w tej samej chwili na pustej bazie albo po zmianie wersji, jedna przegrywa wyścig i kończy pracę. Ponowne uruchomienie wystarczyło, a w Kubernetesie zrobi to sam restart poda. Warto jednak wiedzieć, skąd ten błąd, zanim zacznie się szukać problemu z bazą.</p></aside>
"""),
("Baza i widoczność", r"""
<p>Temporal potrzebuje dwóch magazynów. Magazyn domyślny przechowuje historie, stan wykonań, timery i zadania. Magazyn widoczności przechowuje to, czego potrzebuje lista workflow i zapytania z modułu 16. Mogą leżeć w tej samej instancji bazy, ale zawsze jako dwie osobne bazy:</p>
<table>
<thead><tr><th>Magazyn</th><th>Obsługiwane bazy</th><th>Uwagi</th></tr></thead>
<tbody>
<tr><td>Domyślny</td><td>PostgreSQL, MySQL, Cassandra, SQLite</td><td>SQLite tylko do pracy lokalnej. Cassandra dla bardzo dużej skali, SQL dla większości instalacji</td></tr>
<tr><td>Widoczność</td><td>PostgreSQL, MySQL, SQLite, Elasticsearch lub OpenSearch</td><td>SQL wystarcza w typowych instalacjach; Elasticsearch przy dużej liczbie wykonań i złożonych zapytaniach</td></tr>
</tbody>
</table>
<p>Schematy baz zakłada i aktualizuje narzędzie <code>temporal-sql-tool</code> z obrazu <code>admin-tools</code>, tak jak w module 3. Wersja schematu jest zapisana w tabeli <code>schema_version</code> każdej bazy:</p>
""" + code('text', C['SCHEMA']) + r"""
<p>Serwer 1.31.4 pracował ze schematem 1.19 bazy głównej i 1.14 bazy widoczności. Kolumna <code>min_compatible_version</code> mówi, od jakiej wersji schematu kod potrafi z nim pracować. Instancja serwera odmówi startu, jeśli schemat jest starszy, niż wymaga jej kod, dlatego schemat zawsze aktualizuje się przed serwerem.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Jedna baza silnika kontra dwie</b></div><p>Camunda 7 trzymała wszystko w jednej bazie relacyjnej, z historią w tabelach <code>ACT_HI_*</code> obok tabel wykonania. Camunda 8 rozdziela stan silnika, który żyje w Zeebe, od danych do wyszukiwania w Elasticsearch lub OpenSearch. Temporal jest bliżej tego drugiego podziału, ale pozwala zostać przy samym PostgreSQL dla obu magazynów, co dla wielu zespołów oznacza jedną technologię mniej do utrzymania.</p></aside>
"""),
("Shardy historii", r"""
<p>Usługa history dzieli wszystkie wykonania na shardy. Każde wykonanie trafia do jednego sharda wyliczonego z przestrzeni nazw i identyfikatora workflow, a każdy shard w danej chwili ma dokładnie jednego właściciela wśród hostów history. Dzięki temu zapisy do jednego wykonania nie wymagają koordynacji między hostami. Uruchomiliśmy drugą kopię history i sprawdziliśmy, kto jest właścicielem pierwszych shardów oraz jak rozłożyło się 20 workflow w bazie:</p>
""" + code('text', C['SHARDS']) + r"""
<p>Szesnaście shardów rozdzieliło się między dwa hosty w proporcji 9 do 7, a wykonania w bazie są rozrzucone po shardach według identyfikatorów. Gdy host history znika, jego shardy przejmują pozostałe, a gdy dochodzi nowy, część shardów do niego przechodzi. Liczba shardów wyznacza więc górną granicę skalowania: hostów history nie ma sensu mieć więcej niż shardów.</p>
<p>Spróbowaliśmy zmienić liczbę shardów z 16 na 8 w działającym klastrze:</p>
""" + code('text', C['SHARD_TRAP']) + r"""
<p>Serwer zignorował nową wartość z ostrzeżeniem i dalej pracował z 16 shardami zapisanymi w metadanych klastra. Zmiana nie jest możliwa, bo przypisanie wykonań do shardów zależy od ich liczby, a zmiana oznaczałaby przeniesienie wszystkich danych.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Liczbę shardów wybierz raz, z zapasem</b></div><p>Serwer deweloperski ma 1 shard, nasz Compose miał 4, a chart Helm domyślnie ustawia 512. Zbyt mała liczba ogranicza skalowanie na zawsze, zbyt duża tylko nieco zwiększa narzut przy małym ruchu. Dla produkcji wybierz wartość, która wystarczy przy wielokrotnie większym ruchu niż dzisiejszy; jedynym sposobem zmiany jest nowy klaster i migracja.</p></aside>
"""),
("Aktualizacja serwera", r"""
<p>Dokumentacja serwera opisuje aktualizację jako proces w dwóch krokach, powtarzany dla każdej wersji minor po kolei: najpierw schemat bazy narzędziami nowej wersji, potem pliki wykonywalne, usługa po usłudze. Przechodzenie o kilka wersji naraz nie jest blokowane, ale nie jest ścieżką testowaną. Sprawdziliśmy to na klastrze z 20 workflow, z których każdy czekał 150 sekund na timer:</p>
""" + code('text', C['UPGRADE']) + r"""
<ol>
<li><strong>Schemat przed serwerem.</strong> Narzędzie z wersji 1.32.3 nie znalazło żadnych zmian, bo między 1.31 a 1.32 schemat się nie zmienił. Uruchomienie kroku i tak jest konieczne, bo przy innych wersjach zmiany są, a stare serwery pracują poprawnie z nowszym schematem.</li>
<li><strong>Usługa po usłudze.</strong> Każdy kontener został odtworzony z nowym obrazem, a pozostałe w tym czasie działały. Przy co najmniej dwóch kopiach każdej usługi klienci nie zauważą przerwy; u nas frontend miał jedną kopię, więc przez kilka sekund był niedostępny, a SDK ponowiło wywołania.</li>
<li><strong>Workflow nie zauważyły zmiany.</strong> Timery ustawione na 1.31.4 odpaliły na 1.32.3 dokładnie o czasie, a wszystkie 20 workflow się zakończyło. Worker aplikacji działał przez cały czas bez restartu.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Wycofanie zmienia tylko pliki wykonywalne</b></div><p>Narzędzia schematu działają tylko do przodu. Jeśli nowa wersja sprawia problemy, wraca się do poprzedniej wersji serwera, zostawiając schemat w nowej wersji, i to również o jedną wersję minor naraz. Zgodność obowiązuje między sąsiednimi wersjami minor, dlatego przed aktualizacją produkcji przećwicz cały proces na kopii, łącznie z wycofaniem.</p></aside>
"""),
("Kubernetes i chart Helm", r"""
<p>Oficjalny chart Helm jest w repozytorium <code>temporalio/helm-charts</code>. Wersja 1.9.0 z 8 grudnia 2026 roku instaluje serwer 1.32.3. Od wersji 1.0 chart instaluje wyłącznie komponenty Temporala: cztery usługi, Web UI i admin-tools. Bazy danych, Elasticsearch, Prometheusa i Grafanę trzeba dostarczyć samemu, co jest zmianą względem starszych wersji, które instalowały je jako zależności:</p>
""" + code('text', C['HELM_CMD']) + code('yaml', C['HELM_VALUES']) + r"""
<p>Konfiguracja magazynów ma format pliku konfiguracyjnego serwera, uzupełniony o kilka pól, które interpretuje tylko chart. <code>createDatabase</code> i <code>manageSchema</code> decydują, czy chart utworzy bazy i uruchomi narzędzie schematu, a <code>existingSecret</code> wskazuje sekret Kubernetesa z hasłem.</p>
<table>
<thead><tr><th>Decyzja</th><th>Zalecenie</th></tr></thead>
<tbody>
<tr><td>Liczba kopii usług</td><td>Co najmniej dwie dla każdej usługi, żeby aktualizacja i awaria poda nie przerywały pracy</td></tr>
<tr><td>Liczba shardów</td><td>Ustalona przed pierwszą instalacją; domyślne 512 to rozsądny punkt wyjścia</td></tr>
<tr><td>Schemat</td><td><code>manageSchema</code> w chart albo osobny job w potoku wdrożeniowym, zawsze przed nowymi podami</td></tr>
<tr><td>Konfiguracja dynamiczna</td><td>Limity i przełączniki, jak <code>matching.enableFairness</code> z modułu 15, w ConfigMapie; serwer czyta je bez restartu</td></tr>
<tr><td>Retencja</td><td>Ustawiana dla każdej przestrzeni nazw; po jej upływie zakończone historie są usuwane z bazy</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Utrzymanie serwera to osobny produkt</b></div><p>Samodzielny Temporal oznacza odpowiedzialność za bazę, kopie zapasowe, aktualizacje co kilka miesięcy, monitoring i dyżury. Zanim zdecydujesz się na własną instalację, porównaj ten koszt z Temporal Cloud, o którym jest moduł 20. Dla zespołu bez doświadczenia w utrzymaniu baz danych pod obciążeniem chmura często wychodzi taniej.</p></aside>
"""),
],
quiz=[
("Która usługa jest właścicielem stanu wykonań i dzieli się na shardy?", ["frontend", "history", "matching", "worker"], 1, "Każdy shard ma jednego właściciela wśród hostów history."),
("Jak usługi w osobnych kontenerach znalazły się nawzajem?", ["Przez ręcznie wpisane adresy", "Przez tabelę członkostwa w bazie i protokół plotkowania", "Przez DNS Kubernetesa", "Przez Web UI"], 1, "tdbg membership list-gossip pokazuje stan."),
("Dlaczego kontener worker wyłączył się przy pierwszym starcie?", ["Brak pamięci", "Wyścig przy zapisie metadanych klastra, gdy wszystkie usługi startowały naraz", "Zła wersja bazy", "Brak przestrzeni nazw"], 1, "Ponowne uruchomienie wystarczyło."),
("Co się stało przy próbie zmiany liczby shardów z 16 na 8?", ["Klaster przebudował dane", "Serwer zignorował nową wartość z ostrzeżeniem i został przy 16", "Serwer się nie uruchomił", "Dane zostały utracone"], 1, "Liczby shardów nie da się zmienić po inicjalizacji."),
("W jakiej kolejności aktualizować?", ["Najpierw serwer, potem schemat", "Najpierw schemat narzędziami nowej wersji, potem usługi po kolei", "Wszystko naraz", "Tylko schemat"], 1, "Serwer nie wystartuje ze starszym schematem, niż wymaga."),
("Co z workflow czekającymi na timery w trakcie aktualizacji 1.31.4 → 1.32.3?", ["Przepadły", "Timery odpaliły o czasie na nowej wersji i wszystkie 20 się zakończyło", "Trzeba było je zrestartować", "Zakończyły się błędem"], 1, "Worker aplikacji działał bez restartu."),
("Co instaluje chart Helm 1.9.0?", ["Temporala razem z PostgreSQL i Elasticsearchem", "Tylko komponenty Temporala; bazy trzeba dostarczyć samemu", "Tylko Web UI", "Temporal Cloud"], 1, "Od wersji 1.0 chart nie ma zależności bazodanowych."),
],
)
