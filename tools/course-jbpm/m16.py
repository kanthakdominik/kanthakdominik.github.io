import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm16_code.py'))
code = C['code']

M = dict(
n=16, t="Wersjonowanie i migracja instancji", short="Wersje i migracja", track="Zmiany i testy",
intro="Proces zmienia się szybciej niż kończą się jego instancje. W Camundzie każda zmiana modelu to nowa wersja obok starej, a stare instancje dokończą się na swojej. W Apache KIE model jest skompilowany do kodu usługi, więc po wdrożeniu nowej wersji starej po prostu nie ma. W tym module sprawdzamy na bazie PostgreSQL, co dzieje się z czekającymi instancjami po zmianie modelu, po zmianie identyfikatora węzła i po zmianie atrybutu wersji. Na koniec przenosimy instancje do nowej definicji dodatkiem migracji i planem, który mapuje węzły.",
lessons=[
("Jedna definicja w usłudze", r"""
<p>Proces <code>order</code> rejestruje zamówienie, czeka na sygnał <code>paid</code> i wysyła paczkę. Usługa ma trwałość JDBC z modułu 13, a model ma jawny atrybut wersji:</p>
""" + code('xml', C['PROC']) + r"""
""" + code('text', C['START']) + r"""
<p>Cztery instancje czekają na zdarzeniu <code>wait</code>. Teraz zmieniam model: po <em>Ship</em> dochodzi skrypt <em>Notify</em>, a identyfikatory pozostałych węzłów i atrybut wersji zostają bez zmian. Po przebudowie i restarcie wysyłam sygnał do A1:</p>
""" + code('text', C['NOTIFY']) + r"""
<p>Instancja rozpoczęta na starym modelu przeszła przez nowy węzeł. Usługa zna tylko jedną definicję procesu <code>order</code> i każdą wczytaną instancję wykonuje według niej, a stan instancji przechowuje tylko identyfikatory węzłów, na których stoją tokeny. Z tego mechanizmu wynikają pozostałe przypadki:</p>
<table>
<thead><tr><th>Zmiana w modelu</th><th>Co zrobi czekająca instancja</th></tr></thead>
<tbody>
<tr><td>Nowy węzeł za miejscem, w którym czeka</td><td>Przejdzie przez niego, jak A1</td></tr>
<tr><td>Nowy węzeł przed miejscem, w którym czeka</td><td>Nigdy go nie odwiedzi</td></tr>
<tr><td>Zmieniony warunek na bramce przed nią</td><td>Nic, decyzja już zapadła</td></tr>
<tr><td>Zmieniony warunek na bramce za nią</td><td>Oceni nowy warunek</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Wersje obok siebie</b></div><p>W Camundzie 7 i 8 każde wdrożenie zmienionego modelu tworzy nową wersję definicji, a działające instancje zostają na swojej. Zmiana zachowania starych instancji wymaga jawnej migracji. W Apache KIE domyślnie jest odwrotnie: nowy model obowiązuje od razu wszystkich, a pilnować trzeba tego, żeby stare instancje mogły go wykonać.</p></aside>
"""),
("Gdy węzeł zmienia identyfikator", r"""
<p>Najczęstsza niezgodność bierze się z edytora, który przy przerysowaniu elementu nadaje mu nowy identyfikator. Zasymulowałem to, zmieniając id zdarzenia z <code>wait</code> na <code>waitPay</code>, i wysłałem sygnał do instancji A2:</p>
""" + code('text', C['RENAMED']) + r"""
<ol>
<li><strong>Odczyt działa.</strong> Zmienne są w bloku stanu i nie zależą od węzłów, więc <code>GET</code> zwraca instancję jak zwykle.</li>
<li><strong>Każda akcja na instancji kończy się błędem.</strong> Stan wskazuje węzeł <code>wait</code>, którego w nowej definicji nie ma, więc silnik nie potrafi odtworzyć instancji.</li>
<li><strong>Instancja nie jest w stanie błędu.</strong> Nadal jest aktywna i czeka, tylko nie da się jej ruszyć. Bez monitoringu takich odpowiedzi 400 łatwo jej nie zauważyć.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Identyfikatory węzłów to kontrakt</b></div><p>Identyfikatory zdarzeń, zadań i bramek, na których mogą czekać instancje, traktuj jak nazwy kolumn w bazie. Nadawaj im czytelne wartości ręcznie, nie zmieniaj ich przy przeróbkach diagramu i sprawdzaj różnice identyfikatorów w przeglądzie kodu, zanim zmiana trafi na produkcję.</p></aside>
"""),
("Atrybut version i osierocone instancje", r"""
<p>Skoro model ma atrybut <code>drools:version</code>, kusi, żeby przy zmianie podbić go do 2.0. Przebudowałem usługę z modelem z <em>Notify</em> i wersją 2.0:</p>
""" + code('text', C['VERSION']) + r"""
<p>Trzy stare instancje zniknęły z listy, odczyt zwraca 404, a sygnał 412. Wiersze nadal są w bazie z wersją 1.0, ale usługa szuka tylko instancji bieżącej wersji. Po przywróceniu wersji 1.0 i kolejnym restarcie znów były widoczne, a niewidoczna stała się instancja B1.</p>
<p>Wersja przydaje się więc tylko wtedy, gdy instancje zostaną świadomie przeniesione. Dodatek migracji, opisany w następnej lekcji, ma do tego endpointy, ale przy tym samym identyfikatorze procesu dał mylące wyniki:</p>
""" + code('text', C['FALSE_OK']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Migracja raportuje sukces, którego nie było</b></div><p>Migracja zbiorcza policzyła jedną instancję, czyli B1, która już była w wersji 2.0. Migracja pojedynczej instancji A3 odpowiedziała <code>instance migrated</code>, a w bazie nic się nie zmieniło i instancja nadal zwracała 404. Wynik każdej migracji sprawdzaj w bazie albo odczytem instancji, a nie po treści odpowiedzi.</p></div>
<p>Wniosek: przy jednym identyfikatorze procesu nie zmieniaj atrybutu wersji, dopóki istnieją instancje poprzedniej. Zmiany zgodne wdrażaj w tej samej wersji, a niezgodne jako nowy proces, do którego instancje przenosi się migracją.</p>
"""),
("Migracja do nowej definicji", r"""
<p>Migrację instancji obsługuje osobny dodatek. Dodaje on endpointy do API zarządzania procesami, którego używaliśmy w poprzednich modułach, i czyta plany migracji z zasobów aplikacji:</p>
""" + code('xml', C['POM']) + r"""
<p>Nowy model wdrożyłem pod nowym identyfikatorem <code>orderv2</code>, obok starego procesu <code>order</code>. W nowym modelu zdarzenie ma id <code>waitPay</code>. Najpierw migracja bez planu:</p>
""" + code('text', C['MIG1']) + r"""
<p>Instancja przeszła do nowego procesu, ale dalej wskazuje węzeł <code>wait</code>, więc utknęła tak samo jak w lekcji 2. Silnik musi wiedzieć, który węzeł starego modelu odpowiada któremu w nowym. Mówi mu to plan migracji, plik JSON z rozszerzeniem <code>.mpf</code>:</p>
""" + code('text', C['MPF_PATH']) + r"""
""" + code('json', C['MPF']) + r"""
""" + code('text', C['MIG2']) + r"""
<ol>
<li><strong>Z planem instancja działa dalej.</strong> A4 po migracji przyjęła sygnał na nowym węźle i doszła do końca.</li>
<li><strong>Plan działa też wstecz.</strong> A3, przeniesiona wcześniej bez planu, ruszyła po dodaniu pliku. Plan stosuje się w chwili, gdy silnik wczytuje instancję, a nie w chwili wywołania endpointu.</li>
<li><strong>Endpoint zbiorczy przenosi wszystkie aktywne instancje procesu.</strong> Pojedynczy przydaje się do próby na jednej instancji przed migracją całości.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Plan migracji w API, nie w pliku</b></div><p>W Camundzie 7 plan migracji buduje się przez API albo w Cockpicie w wersji Enterprise, z mapowaniem aktywności, a silnik sprawdza go przed wykonaniem. W Camundzie 8 mapowanie elementów przekazuje się w poleceniu migracji. W Apache KIE plan jest plikiem w kodzie usługi, więc wchodzi na produkcję razem z nowym modelem i przechodzi przez przegląd kodu.</p></aside>
"""),
("Strategia zmian w praktyce", r"""
<p>Z eksperymentów wynikają trzy rodzaje zmian, a każdy wymaga innego postępowania:</p>
<table>
<thead><tr><th>Rodzaj zmiany</th><th>Przykład</th><th>Jak wdrożyć</th></tr></thead>
<tbody>
<tr><td>Zgodna</td><td>Nowy węzeł za miejscami oczekiwania, nowa zmienna, nowy warunek dalej w procesie</td><td>Ten sam id i ta sama wersja, zwykłe wdrożenie</td></tr>
<tr><td>Niezgodna, z mapowaniem</td><td>Zmieniony id węzła oczekiwania, nowe zadanie zamiast starego</td><td>Nowy id procesu, plan <code>.mpf</code>, migracja próbna jednej instancji, potem zbiorcza</td></tr>
<tr><td>Niezgodna, bez sensownego mapowania</td><td>Zupełnie inny przebieg procesu</td><td>Nowy id procesu bez migracji, stary zostaje w usłudze, aż jego instancje się skończą</td></tr>
</tbody>
</table>
<p>Kolejność kroków przy zmianie niezgodnej warto spisać, bo pomyłka w niej oznacza instancje, których nie da się ruszyć:</p>
<ol>
<li><strong>Zostaw stary proces w usłudze.</strong> Bez jego definicji instancje nie dadzą się wczytać ani przenieść.</li>
<li><strong>Dodaj nowy proces pod nowym id i plan migracji.</strong> Plan mapuje każdy węzeł, na którym mogą czekać instancje, a nowe instancje startują już w nowym procesie.</li>
<li><strong>Przenieś jedną instancję i ją sprawdź.</strong> Odczytaj ją z nowego endpointu i wykonaj na niej krok na środowisku testowym z kopią danych.</li>
<li><strong>Przenieś resztę i usuń stary proces później.</strong> Dopiero gdy zapytanie do bazy albo Data Indexu nie zwraca żadnej instancji starego procesu.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Każda zmiana modelu to pytanie o czekające instancje</b></div><p>Przy przeglądzie zmiany w pliku BPMN zadaj trzy pytania: czy zmienił się identyfikator któregoś węzła oczekiwania, czy zmienił się atrybut wersji i czy instancje w miejscach oczekiwania przejdą przez nową logikę tak, jak chcesz. Na pierwsze dwa odpowiada różnica w pliku, na trzecie tabela z lekcji 1.</p></aside>
"""),
],
quiz=[
("Co zrobiła instancja A1 po wdrożeniu modelu z nowym węzłem Notify za miejscem oczekiwania?", ["Dokończyła się na starym modelu", "Przeszła przez Notify", "Utknęła", "Dostała błąd 400"], 1, "Usługa zna tylko jedną definicję procesu order."),
("Co zwrócił sygnał po zmianie id zdarzenia z wait na waitPay?", ["200", "400 Unknown node id: [uuid=wait]", "404", "Instancja przeszła do błędu"], 1, "Odczyt instancji nadal działał."),
("Co stało się ze starymi instancjami po zmianie drools:version z 1.0 na 2.0?", ["Przeszły na 2.0", "Zniknęły z listy, GET 404, sygnał 412, wiersze zostały w bazie", "Zostały usunięte", "Działały jak wcześniej"], 1, "Po powrocie do 1.0 znów były widoczne."),
("Co pokazała migracja pojedynczej instancji przy tym samym id procesu?", ["Błąd", "instance migrated, choć w bazie nic się nie zmieniło", "Pustą odpowiedź", "Prośbę o plan"], 1, "Wynik migracji sprawdzaj w bazie albo odczytem."),
("Gdzie leży plan migracji .mpf?", ["W Data Indexie", "W src/main/resources/META-INF/migration-plan/", "W ciele żądania migrate", "W konsoli"], 1, "Wchodzi na produkcję razem z kodem usługi."),
("Kiedy silnik stosuje plan migracji?", ["Przy wywołaniu endpointu migrate", "Przy wczytaniu instancji", "Przy restarcie usługi", "Co godzinę"], 1, "Dlatego A3 ruszyła po dodaniu pliku."),
("Jak wdrożyć zmianę zgodną, na przykład węzeł za miejscami oczekiwania?", ["Nowy id i migracja", "Ten sam id i ta sama wersja", "Podbić wersję", "Usunąć stare instancje"], 1, "Czekające instancje przejdą przez nowy węzeł."),
],
)
