M = dict(
n=18, t="Operate: incydenty, modyfikacja, migracja i wstrzymywanie", short="Operate", track="Operacje i jakość",
intro="Codzienna praca z działającymi instancjami: co pokazuje Operate, jak szukać instancji, rozwiązywać incydenty, modyfikować i migrować instancje, wstrzymywać je i wykonywać operacje zbiorcze.",
lessons=[
("Co pokazuje Operate", r"""
<p><strong>Operate</strong> to okno na działające i zakończone instancje procesów. Czyta z secondary storage, więc pokazuje stan z niewielkim opóźnieniem, za to bez obciążania silnika.</p>
<p>Widok jednej instancji ma trzy części:</p>
<ul>
<li><strong>diagram</strong> z tokenami na aktywnych elementach, licznikami wykonanych elementów i oznaczeniem incydentów,</li>
<li><strong>historię instancji</strong>: drzewo instancji elementów, w tym każdej iteracji multi-instance i każdego podprocesu,</li>
<li><strong>zmienne</strong> w wybranym zakresie, z możliwością edycji, oraz incydenty z komunikatami.</li>
</ul>
<p>W 8.10 doszły: lista <strong>stanów oczekiwania</strong> (na co dokładnie czeka instancja: komunikat z jakim kluczem, timer na kiedy, zadanie użytkownika), wyszukiwanie po Business ID, wstrzymywanie i wznawianie instancji oraz widoczność agentów AI. Operate, Tasklist i Admin są w 8.10 jedną aplikacją frontendową.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Cockpit</b></div><p>Operate pełni rolę Cockpitu. Różnica: Cockpit czytał bezpośrednio z bazy silnika, a Operate z osobnego magazynu. Dlatego Operate nie spowalnia silnika nawet przy ciężkich zapytaniach, ale pokazuje zmiany po chwili.</p></aside>
"""),
("Szukanie instancji i incydentów", r"""
<p>Lista instancji ma filtry, które warto znać na pamięć:</p>
<table>
<thead><tr><th>Filtr</th><th>Przydaje się, gdy</th></tr></thead>
<tbody>
<tr><td>proces i wersja</td><td>sprawdzasz, ile instancji jest jeszcze na starej wersji</td></tr>
<tr><td>element (flow node)</td><td>chcesz zobaczyć wszystkie instancje czekające na danym kroku</td></tr>
<tr><td>stan: aktywne, z incydentami, zakończone, anulowane</td><td>szukasz problemów albo historii</td></tr>
<tr><td>zmienna o wartości</td><td>klient dzwoni z numerem zamówienia</td></tr>
<tr><td>Business ID</td><td>to samo, prościej, od 8.10</td></tr>
<tr><td>typ błędu incydentu</td><td>porządkujesz incydenty po awarii</td></tr>
</tbody>
</table>
<p>Widok incydentów grupuje je według procesu i komunikatu błędu, więc po awarii od razu widać, że 800 incydentów to w rzeczywistości jeden problem.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Zakładka z filtrem</b></div><p>Filtry są zapisywane w adresie strony. Zakładka w przeglądarce z filtrem „incydenty w procesie zamówień” to najprostszy dashboard dyżurnego.</p></aside>
"""),
("Modyfikacja i migracja instancji", r"""
<p>Gdy ponowienie nie wystarcza, bo instancja jest w złym miejscu albo zawinił sam model, Operate ma trzy narzędzia:</p>
<table>
<thead><tr><th>Operacja</th><th>Co robi</th><th>Uważaj na</th></tr></thead>
<tbody>
<tr><td><strong>Modyfikacja</strong></td><td>anuluje token na jednym elemencie i aktywuje inny albo dodaje token</td><td>pominięte kroki się nie wykonują; ich zmienne trzeba ustawić ręcznie</td></tr>
<tr><td><strong>Migracja</strong></td><td>przenosi instancje do innej wersji procesu z jawnym mapowaniem elementów</td><td>nie każdą zmianę da się zmigrować; niezmapowane instancje zostają i są raportowane</td></tr>
<tr><td><strong>Wstrzymanie</strong> (8.10)</td><td>zatrzymuje instancję, żaden element nie postępuje, aż do wznowienia</td><td>zaległe timery odpalają tuż po wznowieniu; komunikat opublikowany w czasie wstrzymania dociera tylko wtedy, gdy ma TTL dłuższy niż przerwa</td></tr>
</tbody>
</table>
<p>Migracja krok po kroku:</p>
<ol>
<li>wdróż poprawioną wersję, która zachowuje elementy z czekającymi instancjami albo ma dla nich odpowiedniki,</li>
<li>przefiltruj instancje starej wersji,</li>
<li>zmapuj elementy; Operate proponuje mapowanie po tych samych id,</li>
<li>uruchom i sprawdź kilka zmigrowanych instancji na nowym diagramie.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Anulować i uruchomić od nowa to zwykle gorszy wybór</b></div><p>Historia rozpada się na dwie instancje, wykonane kroki mogą się powtórzyć, a terminy liczą się od zera. Naprawa na miejscu zostawia historię w jednym miejscu i pokazuje audytorowi, co zmieniono.</p></aside>
"""),
("Operacje zbiorcze", r"""
<p>Każdą z operacji, takich jak ponowienie incydentu, anulowanie, migracja, modyfikacja, wstrzymanie czy usunięcie zakończonych instancji, można wykonać na wielu instancjach naraz, wybranych filtrem. Operate uruchamia wtedy <strong>operację wsadową</strong>, która działa w tle i raportuje postęp oraz pozycje, które się nie udały.</p>
<p>Ta sama funkcja jest w REST API, na przykład <code>POST /v2/process-instances/cancellation</code> czy <code>POST /v2/process-instances/migration</code> przyjmują filtr zamiast pojedynczego klucza, a postęp operacji można śledzić przez wyszukiwanie operacji wsadowych. Przydaje się to w skryptach i runbookach.</p>
<p>Dobra praktyka przy operacji zbiorczej:</p>
<ul>
<li>najpierw zawęź filtr i sprawdź liczbę instancji,</li>
<li>wykonaj operację na jednej instancji i obejrzyj wynik,</li>
<li>dopiero potem uruchom na całym zbiorze,</li>
<li>po zakończeniu przejrzyj pozycje nieudane.</li>
</ul>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Wstrzymanie zamiast tysiąca incydentów</b></div><p>Gdy partner logistyczny ogłosił dwudniową przerwę w API, zespół wstrzymał wszystkie instancje czekające przed krokiem „Zamów kuriera”. Po przerwie wznowił je jedną operacją. Bez wstrzymania każda instancja wyczerpałaby ponowienia i skończyła w incydencie.</p></aside>
"""),
("Uprawnienia i audyt w Operate", r"""
<p>Operate pozwala zmieniać działające procesy, więc dostęp do niego trzeba planować jak dostęp do produkcyjnej bazy danych. Autoryzacje w Admin (moduł 21) decydują, kto może czytać instancje których procesów, a kto może je modyfikować, migrować czy anulować.</p>
<table>
<thead><tr><th>Rola</th><th>Typowe uprawnienia</th></tr></thead>
<tbody>
<tr><td>Dyżurny zespołu</td><td>odczyt i ponawianie incydentów w procesach zespołu</td></tr>
<tr><td>Właściciel procesu</td><td>odczyt, edycja zmiennych, modyfikacja, migracja</td></tr>
<tr><td>Wsparcie biznesowe</td><td>tylko odczyt, często z ograniczeniem do wybranych procesów</td></tr>
</tbody>
</table>
<p>Od 8.9 klaster prowadzi <strong>dziennik audytu</strong>, w którym zapisuje operacje użytkowników, także te wykonywane w Operate. Odpowiada na pytanie, kto i kiedy zmienił zmienną albo przesunął token, co przy procesach regulowanych jest wymaganiem, a nie dodatkiem.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Zmienne wrażliwe</b></div><p>Wszystko, co jest w zmiennych, widzą osoby z dostępem do Operate. To kolejny powód, by trzymać dane wrażliwe poza procesem, a w zmiennych tylko odwołania.</p></aside>
"""),
],
quiz=[
("Skąd Operate czyta dane?", ["Z logu Zeebe", "Z secondary storage", "Z bazy aplikacji", "Z Optimize"], 1, "Dlatego nie obciąża silnika, ale pokazuje zmiany z opóźnieniem."),
("Co nowego pokazuje Operate w 8.10?", ["Diagramy CMMN", "Stany oczekiwania, Business ID i widoczność agentów", "Kod workerów", "Logi Kubernetesa"], 1, "Wersja 8.10 dodała m.in. wait states, wyszukiwanie po Business ID, wstrzymywanie i widok agentów."),
("Na co uważać przy modyfikacji, która pomija krok?", ["Na nic", "Pominięte kroki nie ustawią swoich zmiennych, trzeba je ustawić ręcznie", "Modyfikacja usuwa historię", "Instancja zmienia wersję"], 1, "Pominięty krok nie wykonuje się, więc jego wyniki nie powstają."),
("Kiedy użyć migracji instancji?", ["Gdy chcesz przenieść instancje na poprawioną wersję procesu", "Gdy worker jest wolny", "Gdy brakuje licencji", "Gdy instancja się zakończyła"], 0, "Migracja przenosi działające instancje z jawnym mapowaniem elementów."),
("Co dzieje się z timerami wstrzymanej instancji?", ["Są kasowane", "Są obsługiwane po wznowieniu", "Wykonują się normalnie mimo wstrzymania", "Zamieniają się w incydenty"], 1, "Wstrzymana instancja nie postępuje; zdarzenia z czasu wstrzymania obsługuje się po wznowieniu."),
("Co odpowiada na pytanie, kto zmienił zmienną w instancji?", ["Optimize", "Dziennik audytu (od 8.9)", "Logi workera", "Tasklist"], 1, "Dziennik audytu zapisuje operacje użytkowników."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm18_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
