M = dict(
n=2, t="Architektura: klaster, Zeebe i magazyn danych", short="Architektura", track="Fundamenty",
intro="Jak zbudowany jest Orchestration Cluster, jak Zeebe zapisuje i replikuje stan, skąd Operate i Tasklist biorą dane i co z tego wynika dla Twoich aplikacji.",
lessons=[
("Orchestration Cluster z lotu ptaka", r"""
<p>Od wersji 8.8 rdzeń Camundy 8 jest dostarczany jako jedna aplikacja, <strong>Orchestration Cluster</strong>, w jednym obrazie Dockera <code>camunda/camunda</code>. W środku działają silnik Zeebe, aplikacje webowe Operate, Tasklist i Admin oraz Orchestration Cluster REST API. Wcześniej były to osobne aplikacje z osobnymi obrazami i osobnymi API, co mocno komplikowało instalację.</p>
<p>Każdy węzeł klastra może pełnić dwie role:</p>
<ul>
<li><strong>broker</strong> przechowuje partycje i wykonuje procesy,</li>
<li><strong>gateway</strong> przyjmuje żądania klientów (REST albo gRPC) i przekazuje je do brokera, który odpowiada za właściwą partycję.</li>
</ul>
<p>Na małej instalacji obie role działają w tym samym procesie. Na dużej można je rozdzielić, ale dla aplikacji nie ma to znaczenia: klient zawsze rozmawia z adresem klastra i nie musi wiedzieć, który broker zrobi resztę.</p>
<p>Obok silnika działa drugi świat: <strong>secondary storage</strong>. To baza, z której czytają Operate, Tasklist, Admin i zapytania wyszukujące REST API. Silnik do niej nie zagląda przy wykonywaniu procesów; tylko ją zasila.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Jedna baza do wszystkiego</b></div><p>W C7 ta sama relacyjna baza służyła do wykonywania procesów, do zapytań aplikacji i do historii. W C8 zapis (log Zeebe) i odczyt (secondary storage) to dwa osobne magazyny. To podział znany jako CQRS i jest kluczem do skalowania, ale oznacza też, że świeżo zapisany stan pojawia się w wyszukiwaniu z krótkim opóźnieniem.</p></aside>
"""),
("Partycje i log zdarzeń", r"""
<p>Zeebe dzieli swój stan na <strong>partycje</strong>. Każda partycja to niezależny log tylko do dopisywania: każde polecenie, na przykład „utwórz instancję” albo „zakończ joba”, jest najpierw zapisywane w logu, a dopiero potem przetwarzane. Wynikiem przetwarzania są kolejne rekordy, zdarzenia, które opisują, co się stało. Na podstawie logu każdy broker buduje aktualny stan w lokalnej bazie klucz-wartość RocksDB.</p>
<p>Instancja procesu żyje na jednej partycji przez całe swoje życie. Nowe instancje są rozkładane na partycje po kolei, więc przy wielu partycjach praca rozkłada się równomiernie. Liczba partycji to podstawowy parametr skalowania: więcej partycji oznacza więcej równoległego przetwarzania, o ile jest dość brokerów, by je obsłużyć.</p>
<p>Kroki przetwarzania jednego polecenia wyglądają tak:</p>
<ol>
<li>Gateway przyjmuje żądanie i ustala partycję docelową.</li>
<li>Broker-lider tej partycji dopisuje polecenie do logu.</li>
<li>Po replikacji na większość brokerów polecenie jest przetwarzane, a wynikowe zdarzenia trafiają do logu.</li>
<li>Klient dostaje odpowiedź, a eksporter przekazuje rekordy do secondary storage.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Liczby partycji nie zmienia się lekko</b></div><p>Liczbę partycji ustala się przy zakładaniu klastra. Planując produkcję, dobierz ją z zapasem na wzrost; zmiana później wymaga przemyślanej procedury, a w niektórych scenariuszach, na przykład przy migracji historii z C7, partycje muszą się zgadzać z konfiguracją docelową.</p></aside>
"""),
("Replikacja i odporność na awarie", r"""
<p>Każda partycja ma kilka kopii na różnych brokerach. Ich liczbę określa <strong>współczynnik replikacji</strong>, zwykle 3. Spośród kopii jedna jest liderem, który przyjmuje polecenia, a pozostałe są obserwatorami nadążającymi za logiem. Uzgadnianie, który zapis jest ostateczny i kto jest liderem, odbywa się według protokołu <strong>Raft</strong>.</p>
<p>Polecenie uznaje się za zatwierdzone, gdy zapisała je większość kopii. Przy współczynniku 3 wystarczą dwie. Jeśli broker-lider przestaje działać, pozostałe kopie wybierają nowego lidera i przetwarzanie trwa dalej, zwykle po kilku sekundach przerwy. Klient może w tym czasie dostać błąd i musi ponowić żądanie.</p>
<table>
<thead><tr><th>Brokery</th><th>Replikacja</th><th>Ile awarii przetrwa partycja</th></tr></thead>
<tbody>
<tr><td>1</td><td>1</td><td>żadnej (tylko do nauki)</td></tr>
<tr><td>3</td><td>3</td><td>jedną</td></tr>
<tr><td>5</td><td>3</td><td>jedną na partycję, a obciążenie rozkłada się na więcej węzłów</td></tr>
</tbody>
</table>
<p>Ponieważ większość musi się zgodzić, liczba kopii jest zawsze nieparzysta, a dodanie czwartej nie zwiększa odporności. Większe instalacje zwiększają raczej liczbę brokerów i partycji niż współczynnik replikacji.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Klient zawsze musi umieć ponowić</b></div><p>Zmiana lidera, aktualizacja klastra czy chwilowe przeciążenie powodują krótkie błędy po stronie klienta. Biblioteki Camundy mają wbudowane ponowienia dla wielu przypadków, ale własne wywołania REST powinny też je mieć.</p></aside>
"""),
("Eksportery i secondary storage", r"""
<p>Rekordy z logu nie nadają się do wyszukiwania: są ułożone w kolejności zdarzeń, a nie według instancji czy zadań. Dlatego każdy broker ma <strong>eksportery</strong>, które czytają log i zapisują dane w postaci wygodnej do zapytań w secondary storage.</p>
<p>W wersji 8.10 secondary storage może być:</p>
<ul>
<li><strong>Elasticsearch</strong> albo <strong>OpenSearch</strong>, czyli tradycyjny wybór, wymagany też przez Optimize,</li>
<li><strong>relacyjną bazą danych</strong>, obsługiwaną od 8.9: PostgreSQL, MySQL, MariaDB, Microsoft SQL Server albo Oracle; H2 tylko do programowania.</li>
</ul>
<p>Klaster może też działać bez secondary storage. Wtedy procesy się wykonują, ale nie ma Operate, Tasklist, Admin, wyszukiwania przez API ani konektorów przychodzących. To tryb dla bardzo specyficznych zastosowań, na przykład czysto technicznej orkiestracji z własnym monitoringiem.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Optimize nie działa na relacyjnej bazie</b></div><p>Jeśli organizacja chce korzystać z Optimize, potrzebuje Elasticsearcha albo OpenSearcha. Wybór relacyjnej bazy jako secondary storage upraszcza utrzymanie, ale zamyka tę drogę, więc decyzję trzeba podjąć razem z biznesem, a nie tylko w zespole platformowym.</p></aside>
<p>Opóźnienie eksportu jest zwykle niewielkie, ale istnieje. Jeśli aplikacja tworzy instancję i od razu ją wyszukuje, może jej jeszcze nie znaleźć. Wynik polecenia, takiego jak utworzenie instancji, zawiera jednak klucz instancji, więc rzadko trzeba wyszukiwać to, co się właśnie zrobiło.</p>
"""),
("Backpressure i przepustowość", r"""
<p>Każda partycja przetwarza polecenia po kolei. Gdy przychodzi ich więcej, niż partycja nadąża przetworzyć, kolejka rośnie, a czas odpowiedzi się wydłuża. Zamiast pozwolić, by klaster się zadławił, Zeebe stosuje <strong>backpressure</strong>: odrzuca część nowych żądań z błędem oznaczającym przeciążenie, dopóki opóźnienie nie spadnie.</p>
<p>Odrzucenie nie oznacza utraty danych. Żądanie nie zostało przyjęte, więc klient może je bezpiecznie ponowić po chwili. Kłopot pojawia się wtedy, gdy wszyscy klienci ponawiają natychmiast i bez przerwy: obciążenie rośnie, zamiast spadać.</p>
<ul>
<li>Ponawiaj z rosnącym odstępem, a nie w ciasnej pętli.</li>
<li>Ograniczaj liczbę równoległych jobów w workerach, zamiast zwiększać ją w nieskończoność.</li>
<li>Obserwuj metrykę odrzuconych żądań; sporadyczne odrzucenia są normalne, stałe oznaczają, że klaster jest za mały.</li>
</ul>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Jednorazowy import miliona instancji</b></div><p>Typowa sytuacja: migracja danych startuje milion instancji z jednego skryptu. Po kilku minutach klaster odrzuca większość żądań, a skrypt raportuje błędy. Rozwiązaniem nie jest większy klaster na jeden dzień, tylko skrypt, który ogranicza tempo i ponawia z odstępem. Klaster przetwarza wtedy tyle, ile może, i import kończy się bez ani jednego zgubionego rekordu.</p></aside>
"""),
("Co architektura oznacza dla Twoich aplikacji", r"""
<p>Z poprzednich lekcji wynika kilka zasad, które warto mieć z tyłu głowy przy każdym projekcie z Camundą 8.</p>
<table>
<thead><tr><th>Cecha architektury</th><th>Konsekwencja dla aplikacji</th></tr></thead>
<tbody>
<tr><td>Silnik jest zdalny</td><td>Każde wywołanie może się nie udać; klienci ponawiają, a workery są idempotentne.</td></tr>
<tr><td>Zapis i odczyt są rozdzielone</td><td>Wyniki wyszukiwania są ostatecznie spójne; klucze z odpowiedzi poleceń są natychmiastowe.</td></tr>
<tr><td>Instancja żyje na jednej partycji</td><td>Pojedyncza ogromna instancja nie skorzysta z wielu partycji; skala bierze się z wielu instancji.</td></tr>
<tr><td>Stan jest w logu</td><td>Rozmiar zmiennych wpływa na wydajność całej partycji; duże dane trzymaj poza silnikiem.</td></tr>
<tr><td>Backpressure chroni klaster</td><td>Obsługuj błędy przeciążenia jako normalną sytuację, nie wyjątek.</td></tr>
</tbody>
</table>
<p>Te zasady nie są uciążliwe, gdy zna się je od początku. Większość problemów w projektach z Camundą 8 bierze się z przeniesienia nawyków z bazy relacyjnej: oczekiwania, że wszystko jest od razu widoczne, że transakcja obejmuje wszystko i że zmienne mogą być dowolnie duże.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Limit rozmiaru zmiennych</b></div><p>Dane jednej instancji procesu mogą mieć łącznie do około 4 MB. To dużo jak na kilka pól biznesowych i mało jak na dokument PDF. Dokumenty trzymaj w magazynie plików, a w procesie tylko odwołanie do nich.</p></aside>
"""),
],
quiz=[
("Co zawiera jeden obraz camunda/camunda od wersji 8.8?", ["Tylko silnik Zeebe", "Orchestration Cluster: Zeebe, Operate, Tasklist, Admin i REST API", "Hub, Optimize i konektory", "Elasticsearch i Zeebe"], 1, "Rdzeń platformy jest jedną aplikacją; Hub, Optimize i konektory działają obok klastra."),
("Do czego służy gateway w klastrze Zeebe?", ["Przechowuje partycje", "Przyjmuje żądania klientów i kieruje je do brokera właściwej partycji", "Eksportuje dane do Elasticsearcha", "Rysuje diagramy BPMN"], 1, "Gateway to punkt wejścia; brokery przechowują partycje i wykonują procesy."),
("Kiedy polecenie w Zeebe jest uznane za zatwierdzone przy współczynniku replikacji 3?", ["Gdy zapisze je lider", "Gdy zapiszą je wszystkie trzy kopie", "Gdy zapisze je większość, czyli dwie kopie", "Gdy trafi do Elasticsearcha"], 2, "Raft wymaga zgody większości, więc przy trzech kopiach wystarczą dwie."),
("Skąd Operate i Tasklist czytają dane?", ["Bezpośrednio z logu partycji", "Z RocksDB na brokerach", "Z secondary storage zasilanego przez eksportery", "Z bazy aplikacji klienta"], 2, "Aplikacje webowe i zapytania wyszukujące czytają z secondary storage."),
("Która opcja secondary storage wyklucza użycie Optimize?", ["Elasticsearch", "OpenSearch", "Relacyjna baza danych", "Żadna"], 2, "Optimize wymaga Elasticsearcha albo OpenSearcha."),
("Co powinien zrobić klient, który dostał błąd przeciążenia (backpressure)?", ["Natychmiast ponowić w pętli", "Uznać dane za utracone", "Ponowić po chwili, z rosnącym odstępem", "Zrestartować klaster"], 2, "Odrzucone żądanie nie zostało przyjęte, więc bezpiecznie je ponowić, ale z odstępem, by nie pogłębiać przeciążenia."),
("Dlaczego aplikacja może nie znaleźć instancji, którą właśnie utworzyła?", ["Bo instancja startuje dopiero po minucie", "Bo wyszukiwanie czyta z secondary storage, do którego dane trafiają z opóźnieniem", "Bo wyszukiwanie wymaga uprawnień administratora", "Bo instancje są widoczne tylko w Operate"], 1, "Zapis i odczyt są rozdzielone; klucz instancji jest jednak od razu w odpowiedzi polecenia."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm02_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
