import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm02_code.py'))
code = C['code']

M = dict(
n=2, t="Architektura", short="Architektura", track="Podstawy",
intro="Z czego składa się system z Temporalem: serwer z czterema usługami i bazą danych, workery w Twojej aplikacji, przestrzenie nazw, kolejki zadań i dwa rodzaje zadań, którymi serwer rozmawia z workerami. Wszystkie wyjścia pochodzą z serwera 1.32.3.",
lessons=[
("Serwer i workery", r"""
<p>Każdy system z Temporalem ma dwie połowy. <strong>Serwer Temporal</strong> (w dokumentacji często „Temporal Service”) przechowuje historie wykonań, kolejki zadań i timery, ale nie wykonuje żadnego Twojego kodu. <strong>Workery</strong> to procesy Twojej aplikacji, które łączą się z serwerem, pobierają zadania, wykonują kod workflow i aktywności, a wyniki odsyłają z powrotem. Trzecim uczestnikiem jest <strong>klient</strong>: dowolny kod, który uruchamia workflow, wysyła do niego sygnały albo pyta o wynik.</p>
<p>Wszystkie połączenia idą w jedną stronę: worker i klient łączą się z serwerem przez gRPC, domyślnie na porcie 7233. Serwer nigdy nie łączy się z workerem. Worker pyta o pracę długim zapytaniem (long poll), które serwer trzyma otwarte do chwili, aż pojawi się zadanie albo minie limit czasu.</p>
<ol>
<li>Workery mogą stać za zaporą i w dowolnej sieci, bo wystarczy im wyjście do serwera.</li>
<li>Skalowanie workerów to po prostu uruchomienie kolejnej instancji aplikacji. Serwer sam rozdzieli zadania między wszystkich, którzy pytają.</li>
<li>Gdy żaden worker nie działa, nic się nie gubi. Zadania czekają w kolejce, a timery odliczają dalej.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Jak job worker w Camundzie 8</b></div><p>Ten układ zna każdy, kto pisał job workery dla Zeebe albo workery zewnętrzne w Camundzie 7 i Flowable: silnik trzyma stan, worker przychodzi po pracę. Różnica polega na tym, że w Temporal po pracę przychodzi także kod samego procesu, a nie tylko kod zadań.</p></aside>
"""),
("Cztery usługi serwera", r"""
<p>Serwer Temporal to w rzeczywistości cztery usługi, które w produkcji można uruchamiać i skalować osobno. Na serwerze deweloperskim działają razem w jednym procesie:</p>
""" + code('text', C['PS']) + r"""
<table>
<thead><tr><th>Usługa</th><th>Za co odpowiada</th></tr></thead>
<tbody>
<tr><td>Frontend</td><td>Brama API: przyjmuje wszystkie wywołania gRPC od klientów i workerów, sprawdza uprawnienia i limity, kieruje je dalej</td></tr>
<tr><td>History</td><td>Serce systemu: przechowuje i zmienia stan każdego wykonania, dopisuje zdarzenia do historii, pilnuje timerów</td></tr>
<tr><td>Matching</td><td>Kolejki zadań: przyjmuje zadania od History i oddaje je workerom, które o nie pytają</td></tr>
<tr><td>Worker (wewnętrzna)</td><td>Zadania systemowe samego serwera, na przykład harmonogramy i operacje wsadowe; to nie jest Twój worker</td></tr>
</tbody>
</table>
<p>Usługa History dzieli wszystkie wykonania na <strong>shardy</strong>. Każde wykonanie należy na stałe do jednego shardu, a shardy rozkładają się na instancje usługi History. Liczbę shardów ustala się przy tworzeniu klastra i później nie da się jej zmienić, więc to jedna z niewielu decyzji, które trzeba podjąć z góry. Serwer deweloperski ma jeden shard:</p>
""" + code('text', C['CLUSTER']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Nazwa „worker” znaczy dwie rzeczy</b></div><p>Wewnętrzna usługa Worker serwera i Twój worker w aplikacji to zupełnie różne rzeczy. W kursie „worker” zawsze oznacza Twój proces, a usługę serwera nazywamy pełną nazwą.</p></aside>
"""),
("Baza danych i visibility", r"""
<p>Serwer zapisuje dane w dwóch magazynach. <strong>Persistence store</strong> trzyma stan wykonań, historie, kolejki i timery; to on decyduje o trwałości. <strong>Visibility store</strong> trzyma uproszczony opis wykonań do wyszukiwania: listy w Web UI, zapytania typu „wszystkie zamówienia z błędem z ostatniej godziny” i atrybuty wyszukiwania z modułu 16.</p>
<table>
<thead><tr><th>Magazyn</th><th>Możliwe bazy</th><th>Uwagi</th></tr></thead>
<tbody>
<tr><td>Persistence</td><td>PostgreSQL, MySQL, Cassandra, SQLite</td><td>SQLite tylko do pracy lokalnej</td></tr>
<tr><td>Visibility</td><td>PostgreSQL, MySQL, SQLite, Elasticsearch, OpenSearch</td><td>Zwykle ta sama baza SQL albo osobny klaster wyszukiwania przy dużym ruchu</td></tr>
</tbody>
</table>
<p>Serwer deweloperski używa SQLite dla obu magazynów i domyślnie trzyma dane w pamięci, więc po restarcie wszystko znika. W module 3 uruchomimy serwer z PostgreSQL w Docker Compose, który zachowuje dane.</p>
<p>Historia zakończonego wykonania nie żyje wiecznie. Każda przestrzeń nazw ma <strong>okres retencji</strong>: po zakończeniu wykonania serwer trzyma jego historię jeszcze przez ten czas, a potem ją usuwa. Trwające wykonania nie podlegają retencji, mogą działać latami.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Runtime i historia</b></div><p>Podobny podział znasz z Camundy 7 i Flowable: tabele runtime dla trwających instancji i tabele historii do zapytań. W Camundzie 8 odpowiada mu podział na stan w Zeebe i dane w Elasticsearch lub bazie SQL dla Operate.</p></aside>
"""),
("Przestrzenie nazw", r"""
<p>Przestrzeń nazw (namespace) to jednostka izolacji na serwerze. Wykonania, kolejki zadań, harmonogramy i atrybuty wyszukiwania należą do jednej przestrzeni i nie widzą się nawzajem. Identyfikator workflow musi być unikalny tylko w swojej przestrzeni. Każdy klient i worker łączy się z jedną przestrzenią; bez ustawienia jest to <code>default</code>.</p>
""" + code('text', C['NAMESPACES']) + r"""
<p>Przestrzeń <code>temporal-system</code> należy do samego serwera i trzyma jego wewnętrzne wykonania. Swoje przestrzenie zwykle dzieli się według zespołów albo dziedzin i środowisk, na przykład <code>shop-prod</code> i <code>shop-test</code>. W Temporal Cloud przestrzeń nazw to też jednostka rozliczeń i uprawnień.</p>
<table>
<thead><tr><th>Ustawienie przestrzeni</th><th>Co robi</th></tr></thead>
<tbody>
<tr><td>Retencja</td><td>Jak długo trzymać historię zakończonych wykonań</td></tr>
<tr><td>Archiwizacja</td><td>Opcjonalne przenoszenie historii do tańszego magazynu po retencji</td></tr>
<tr><td>Atrybuty wyszukiwania</td><td>Własne pola do wyszukiwania wykonań (moduł 16)</td></tr>
<tr><td>Replikacja</td><td>Kopia przestrzeni w innym klastrze lub regionie</td></tr>
</tbody>
</table>
"""),
("Kolejki zadań", r"""
<p>Kolejka zadań (task queue) to nazwany kanał między serwerem a workerami. Nie trzeba jej zakładać: powstaje w chwili, gdy ktoś coś do niej wyśle albo zacznie z niej czytać. Workflow startuje zawsze na konkretnej kolejce, a worker przy starcie deklaruje, z których kolejek czyta i jakie typy workflow oraz aktywności umie wykonać.</p>
<p>Najlepiej widać to, gdy żaden worker nie działa. Workflow wystartował, ale jego historia zatrzymała się na drugim zdarzeniu, a w kolejce czeka jedno zadanie. Gdy worker ruszył, zabrał zadanie i wykonanie poszło dalej, aż do timera:</p>
""" + code('text', C['NO_WORKER']) + r"""
<p>Opis kolejki pokazuje też, kto z niej czyta. Każdy worker pyta osobno o zadania workflow i o zadania aktywności, więc w opisie pojawia się dwa razy:</p>
""" + code('text', C['POLLERS']) + r"""
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Nazwa kolejki to kontrakt</b></div><p>Literówka w nazwie kolejki nie daje błędu. Workflow startuje i czeka w kolejce, z której nikt nie czyta. Nazwy kolejek trzymaj w jednej stałej współdzielonej przez klienta i workera, a w monitoringu pilnuj wieku najstarszego zadania w kolejce.</p></aside>
"""),
("Zadania workflow i zadania aktywności", r"""
<p>Przez kolejkę płyną dwa rodzaje zadań, które odpowiadają dwóm rodzajom kodu z modułu 1.</p>
<table>
<thead><tr><th>Cecha</th><th>Zadanie workflow</th><th>Zadanie aktywności</th></tr></thead>
<tbody>
<tr><td>Co zleca</td><td>„Posuń workflow o krok”: wykonaj kod do najbliższego miejsca, w którym trzeba poczekać</td><td>„Wykonaj tę jedną aktywność z tymi argumentami”</td></tr>
<tr><td>Co worker odsyła</td><td>Listę poleceń: zaplanuj aktywność, uruchom timer, zakończ workflow</td><td>Wynik albo błąd</td></tr>
<tr><td>Czas trwania</td><td>Milisekundy; kod workflow nie robi nic wolnego</td><td>Dowolny, od milisekund do godzin</td></tr>
<tr><td>Ponowienia</td><td>Automatycznie, aż się uda</td><td>Według polityki ponowień (moduł 6)</td></tr>
</tbody>
</table>
<p>Polecenia odesłane przez workera serwer zamienia w zdarzenia historii. Polecenie „zaplanuj aktywność” staje się zdarzeniem <code>ActivityTaskScheduled</code>, a serwer wstawia zadanie aktywności do kolejki. Wynik aktywności staje się zdarzeniem <code>ActivityTaskCompleted</code>, po którym serwer planuje kolejne zadanie workflow. Tak powstało 17 zdarzeń z modułu 1.</p>
<p>Gdyby worker przy każdym zadaniu workflow odtwarzał cały kod od początku, długie procesy byłyby wolne. Dlatego worker trzyma ostatnio używane wykonania w pamięci podręcznej (w Java SDK domyślnie 600) i dostaje kolejne zadania tego samego wykonania przez osobną, „lepką” kolejkę. Pełne odtwarzanie z historii zdarza się dopiero, gdy wykonanie wypadnie z pamięci albo worker się zrestartuje.</p>
"""),
],
quiz=[
("Kto wykonuje kod workflow i aktywności?", ["Usługa History", "Workery w Twojej aplikacji", "Usługa Matching", "Baza danych"], 1, "Serwer przechowuje stan i kolejki, ale nie uruchamia Twojego kodu."),
("W którą stronę idą połączenia między workerem a serwerem?", ["Serwer łączy się z workerem", "Worker łączy się z serwerem i pyta o zadania długim zapytaniem", "Przez kolejkę Kafka", "Przez wspólną bazę"], 1, "Dlatego workery mogą stać za zaporą."),
("Która usługa serwera przechowuje i zmienia stan wykonań?", ["Frontend", "History", "Matching", "Worker"], 1, "Frontend to brama API, Matching obsługuje kolejki."),
("Co trzeba wiedzieć o liczbie shardów historii?", ["Można ją zmieniać w każdej chwili", "Ustala się ją przy tworzeniu klastra i nie da się jej później zmienić", "Zawsze wynosi 1", "Zależy od liczby workerów"], 1, "Serwer deweloperski ma jeden shard."),
("Co dzieje się z historią zakończonego wykonania?", ["Jest trzymana wiecznie", "Jest usuwana po okresie retencji przestrzeni nazw", "Jest usuwana od razu", "Trafia do workera"], 1, "Trwające wykonania nie podlegają retencji."),
("Co się stało, gdy workflow wystartował, a żaden worker nie działał?", ["Start się nie udał", "Zadanie czekało w kolejce, a po starcie workera wykonanie poszło dalej", "Serwer wykonał kod sam", "Workflow zakończył się błędem"], 1, "Historia miała 2 zdarzenia, a kolejka jedno zadanie w backlogu."),
("Co worker odsyła po wykonaniu zadania workflow?", ["Wynik aktywności", "Listę poleceń, które serwer zamienia w zdarzenia historii", "Cały stan pamięci", "Nic"], 1, "Na przykład zaplanuj aktywność albo uruchom timer."),
],
)
