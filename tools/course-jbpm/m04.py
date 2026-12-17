import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm04_code.py'))
code = C['code']

M = dict(
n=4, t="Pierwszy proces", short="Pierwszy proces", track="Podstawy",
intro="Proces powitania z modułu 3 kończył się od razu. Prawdziwy proces czeka: na człowieka, na odpowiedź innego systemu, na upływ czasu. W tym module budujemy proces zatwierdzania zamówienia z obiektem Javy jako zmienną, zadaniem użytkownika i bramką, a potem przechodzimy przez całe wygenerowane REST API: start, odczyt, zmianę zmiennych, ukończenie zadania i przerwanie instancji. Każde wywołanie wykonaliśmy na działającej usłudze, łącznie z tymi, które skończyły się błędem, bo to one najwięcej uczą.",
lessons=[
("Proces zatwierdzania zamówienia", r"""
<p>Proces ma pięć elementów: zdarzenie startowe, zadanie skryptowe liczące rabat, zadanie użytkownika „Approve order”, bramkę wykluczającą i dwa zdarzenia końcowe. Zamówienie jest zwykłą klasą Javy w źródłach usługi:</p>
""" + code('java', C['ORDER']) + r"""
<p>Zmienne procesu deklarujemy tak jak w module 3, ale z dwiema nowościami: typem jest nasza klasa, a każda zmienna dostaje znacznik (<code>customTags</code>), który mówi, jaką rolę gra w API:</p>
""" + code('xml', C['VARS']) + r"""
<p>Skrypt korzysta z obiektu <code>order</code> tak, jak z każdej zmiennej Javy. Znak <code>&gt;=</code> trzeba zapisać jako <code>&amp;gt;=</code>, bo skrypt jest zawartością elementu XML:</p>
""" + code('xml', C['SCRIPT']) + r"""
<p>Zadanie użytkownika ma specjalne wejścia: <code>TaskName</code> nadaje mu nazwę techniczną, a <code>ActorId</code> wskazuje właściciela. Wyrażenie <code>#{reviewer}</code> bierze go ze zmiennej procesu. Zwykłe wejścia i wyjścia przenoszą dane między procesem a zadaniem, a warunek na przepływie z bramki jest wyrażeniem Javy:</p>
""" + code('xml', C['USERTASK']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Zmienne z typem zamiast mapy</b></div><p>W Camundzie zmienne procesu to w praktyce mapa nazwa–wartość, do której można w każdej chwili dopisać nową zmienną. W jBPM zmienne są zadeklarowane w modelu, mają typy Javy i stają się polami wygenerowanych klas. Literówka w nazwie zmiennej w skrypcie zatrzymuje build, ale dodanie nowej zmiennej wymaga zmiany modelu.</p></aside>
"""),
("Zmienne jako model danych", r"""
<p>Z deklaracji zmiennych generator zbudował trzy klasy. Porównanie ich pól pokazuje, co robią znaczniki:</p>
""" + code('java', C['MODELS']) + r"""
<table>
<thead><tr><th>Znacznik</th><th>W danych startowych (POST)</th><th>W odpowiedziach</th><th>Przykład</th></tr></thead>
<tbody>
<tr><td><code>input</code></td><td>Tak</td><td>Nie</td><td><code>order</code>, <code>reviewer</code></td></tr>
<tr><td><code>output</code></td><td>Nie</td><td>Tak</td><td><code>discount</code>, <code>approved</code></td></tr>
<tr><td><code>internal</code></td><td>Nie</td><td>Nie, nie ma jej nawet w modelu</td><td><code>note</code></td></tr>
<tr><td>bez znacznika</td><td>Tak</td><td>Tak</td><td><code>name</code> i <code>greeting</code> z modułu 3</td></tr>
</tbody>
</table>
<p>Znaczniki to w praktyce kontrakt API procesu. Klient wysyła tylko dane wejściowe i dostaje tylko wynik, a zmienne robocze, takie jak <code>note</code>, nie wyciekają na zewnątrz. Próba wysłania zmiennej wyjściowej przy starcie nie kończy się błędem: pole <code>approved</code> w danych startowych zostało po cichu zignorowane, co widać w kolejnej lekcji.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Oznaczaj każdą zmienną</b></div><p>Zmienna bez znacznika jest jednocześnie wejściem i wyjściem, więc klient może ją ustawić przy starcie i zawsze ją widzi. Lepiej świadomie zdecydować dla każdej zmiennej, czy jest wejściem, wynikiem czy szczegółem wewnętrznym. Wtedy wygenerowane API mówi dokładnie to, co powinno.</p></aside>
"""),
("Start i odczyt instancji", r"""
<p>Uruchomiliśmy trzy instancje: zwykłą, z kluczem biznesowym i z dodatkowym polem <code>approved</code>, którego klient nie powinien ustawiać:</p>
""" + code('text', C['START']) + r"""
<ol>
<li><strong>Odpowiedź 201 z nagłówkiem <code>Location</code>.</strong> Adres nowej instancji wskazuje jej identyfikator, a ciało odpowiedzi zawiera już wynik pracy wykonanej do pierwszego stanu oczekiwania: rabat jest policzony, bo skrypt wykonał się w tym samym żądaniu.</li>
<li><strong>Klucz biznesowy jako parametr.</strong> <code>?businessKey=ORD-200</code> zapisuje własny identyfikator obok technicznego. Przydaje się w Data Index i w zdarzeniach, ale REST procesu nie pozwala po nim szukać.</li>
<li><strong>Zmienna wyjściowa w danych startowych została pominięta.</strong> Trzecia instancja ma <code>approved: null</code>, mimo że wysłaliśmy <code>true</code>.</li>
</ol>
<p>Odczyt działa na liście, na pojedynczej instancji i na zadaniach instancji:</p>
""" + code('text', C['READ']) + r"""
<p>Lista zadań zależy od użytkownika: <code>anna</code> widzi zadanie, <code>bob</code> dostaje pustą listę. Parametr <code>user</code> jest tu tylko deklaracją; w module 19 zastąpi go prawdziwa tożsamość z tokenu. Szukanie po kluczu biznesowym zwraca 404, bo ścieżka przyjmuje wyłącznie identyfikator instancji.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>REST procesu zna tylko aktywne instancje</b></div><p>Lista pod <code>/approval</code> zawiera instancje, które jeszcze trwają. Po zakończeniu albo przerwaniu instancja znika z tego API i odczyt zwraca 404. Historia, wyszukiwanie po kluczu biznesowym i przegląd zakończonych instancji to zadanie Data Index z modułu 14.</p></aside>
"""),
("Zmiana, ukończenie zadania i przerwanie", r"""
<p>Wygenerowane API pozwala zmieniać zmienne trwającej instancji na dwa sposoby. Sprawdziliśmy oba na instancji czekającej na zatwierdzenie:</p>
""" + code('text', C['CHANGE']) + r"""
<table>
<thead><tr><th>Wywołanie</th><th>Co się stało</th><th>Wniosek</th></tr></thead>
<tbody>
<tr><td><code>PATCH</code> z <code>discount</code></td><td>Rabat został 0,05</td><td>PATCH przyjmuje tylko zmienne wejściowe; zmiennej wyjściowej nie zmienisz z zewnątrz</td></tr>
<tr><td><code>PUT</code> z <code>reviewer</code> i <code>order</code></td><td>Rabat zmienił się na <code>null</code></td><td>PUT zastępuje cały model; czego nie ma w żądaniu, zostaje wyczyszczone</td></tr>
<tr><td>Lista zadań po PUT</td><td>Zadanie nadal należy do <code>anna</code>, ze starą kwotą</td><td>Zadanie skopiowało dane i właściciela w chwili aktywacji; zmiana zmiennych procesu go nie dotyka</td></tr>
</tbody>
</table>
<p>Zadanie kończy się wywołaniem <code>POST</code> na ścieżce z nazwą zadania i jego identyfikatorem, z wynikiem w ciele. Najpierw spróbowaliśmy jako <code>bob</code>, potem jako <code>anna</code>, a na koniec przerwaliśmy inną instancję:</p>
""" + code('text', C['COMPLETE']) + r"""
<p>Ukończenie zadania przez właściwą osobę przeprowadziło instancję przez bramkę do końca, więc kolejny odczyt zwrócił 404. <code>DELETE</code> przerywa instancję i zwraca jej ostatni stan. Natomiast próba ukończenia cudzego zadania skończyła się kodem 500, choć to błąd klienta, a nie serwera. Pomaga dodatek, który tłumaczy wyjątki silnika na kody HTTP:</p>
""" + code('xml', C['HANDLER']) + r"""
""" + code('text', C['FORBIDDEN']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>API zadań w dwóch miejscach</b></div><p>W Camundzie zadania obsługuje jedno ogólne API (REST silnika w C7, Tasklist API w C8). W jBPM każdy proces ma własne ścieżki do swoich zadań, z typowanymi danymi, a obok jest ogólne API <code>/usertasks</code>, wspólne dla wszystkich procesów usługi. Ogólnym API i cyklem życia zadań zajmiemy się w module 7.</p></aside>
"""),
("Gdy start się nie uda", r"""
<p>Na koniec wysłaliśmy żądanie startu bez żadnych danych. Skrypt dostał <code>null</code> zamiast zamówienia i rzucił wyjątek. Odpowiedź była zrozumiała, ale lista instancji już nie:</p>
""" + code('text', C['FAIL']) + r"""
<p>Jedno żądanie zostawiło cztery instancje. Powód znaleźliśmy w wygenerowanym zasobie:</p>
""" + code('java', C['RETRY']) + r"""
<ol>
<li><strong>Generator dodaje <code>@Retry</code>.</strong> Domyślnie SmallRye Fault Tolerance ponawia metodę trzy razy, więc wyjątek w procesie oznacza cztery próby startu.</li>
<li><strong>Każda próba tworzy nową instancję.</strong> Bez trwałości nie ma czego wycofać, więc wszystkie cztery zostały w pamięci w stanie błędu.</li>
<li><strong>Ponawianie ma sens dla błędów przejściowych.</strong> Konflikt zapisu w bazie przy równoległych żądaniach może się przy drugiej próbie udać. Błąd w danych albo w skrypcie nie uda się nigdy.</li>
</ol>
<p>Ponawianie wyłącza właściwość czytana przez generator przy budowaniu:</p>
""" + code('properties', C['RETRY_FIX']) + r"""
""" + code('text', C['RETRY_AFTER']) + r"""
<p>Po przebudowaniu w zasobie nie ma już <code>@Retry</code>, a nieudany start zostawia jedną instancję. Dodatek zarządzania z modułu 2 pokazuje przyczyny błędu pod <code>/management/.../error</code>; w module 15 nauczymy się takie instancje naprawiać i ponawiać.</p>
<table>
<thead><tr><th>Wywołanie</th><th>Kod</th><th>Znaczenie</th></tr></thead>
<tbody>
<tr><td><code>POST /approval</code></td><td>201</td><td>Instancja utworzona, ciało zawiera wynik do pierwszego stanu oczekiwania</td></tr>
<tr><td><code>GET /approval/{id}</code></td><td>200 / 404</td><td>Instancja aktywna albo nieznana, zakończona lub przerwana</td></tr>
<tr><td><code>PATCH</code>, <code>PUT</code></td><td>200</td><td>Zmiana części zmiennych wejściowych albo zastąpienie całego modelu</td></tr>
<tr><td><code>POST .../ApproveOrder/{taskId}?user=</code></td><td>200 / 403</td><td>Ukończenie zadania; 403 tylko z dodatkiem obsługi wyjątków (bez niego 500)</td></tr>
<tr><td><code>DELETE /approval/{id}</code></td><td>200</td><td>Przerwanie instancji</td></tr>
<tr><td>Błędne dane</td><td>400 / 500</td><td>400 przy złym typie w JSON, 500 z <code>failedNodeId</code> przy wyjątku w procesie</td></tr>
</tbody>
</table>
"""),
],
quiz=[
("Co robi znacznik output przy zmiennej procesu?", ["Zmienna jest przyjmowana przy starcie", "Zmienna jest zwracana w odpowiedziach, ale nie przyjmowana przy starcie", "Zmienna jest ukryta", "Zmienna jest zapisywana do pliku"], 1, "Dlatego approved wysłane przy starcie zostało zignorowane."),
("Czego nie ma w wygenerowanym modelu ApprovalModel?", ["order", "note, bo jest internal", "discount", "id"], 1, "Zmienne internal nie trafiają do modelu API."),
("Co zwrócił PUT bez pola discount?", ["Błąd 400", "Model z discount ustawionym na null", "Niezmieniony model", "Nową instancję"], 1, "PUT zastępuje cały model."),
("Co stało się z zadaniem po zmianie reviewer przez PUT?", ["Przeszło na boba", "Nadal należało do anny, bo właściciel ustalony był przy aktywacji", "Zostało anulowane", "Zostało ukończone"], 1, "Zadanie kopiuje dane w chwili aktywacji."),
("Jaki kod dostał bob, kończąc cudze zadanie bez dodatku obsługi wyjątków?", ["403", "500", "404", "200"], 1, "Dopiero kie-addons-quarkus-rest-exception-handler zamienia to na 403."),
("Dlaczego jedno nieudane żądanie startu zostawiło cztery instancje?", ["Klient wysłał je cztery razy", "Wygenerowany zasób ma @Retry, a każda próba tworzy nową instancję", "Tak działa bramka", "Błąd Data Index"], 1, "kogito.faultToleranceEnabled=false usuwa @Retry."),
("Co zwraca GET dla instancji zakończonej?", ["Jej końcowy stan", "404, bo REST procesu zna tylko aktywne instancje", "Pustą listę", "500"], 1, "Historię daje Data Index."),
],
)
