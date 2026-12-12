import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm07_code.py'))
code = C['code']

M = dict(
n=7, t="Sygnały, zapytania i update", short="Sygnały i update", track="Model programowania",
intro="Workflow, który tylko wykonuje aktywności, to połowa możliwości. Ten moduł pokazuje, jak rozmawiać z trwającym wykonaniem: sygnały wnoszą zdarzenia z zewnątrz, zapytania odczytują stan, a update zmienia stan i zwraca wynik. Na końcu budujemy zadanie dla człowieka z eskalacją i koszyk uruchamiany przez update-with-start.",
lessons=[
("Trzy rodzaje wiadomości", r"""
<p>Workflow w Temporalu nie jest zamkniętym programem, który dostaje dane na starcie i oddaje wynik na końcu. W trakcie wykonania może przyjmować wiadomości z zewnątrz. Są trzy ich rodzaje, a każdy deklaruje się jako metodę interfejsu workflow z odpowiednią adnotacją:</p>
""" + code('java', C['IFACE']) + r"""
<table>
<thead><tr><th></th><th>Sygnał</th><th>Zapytanie</th><th>Update</th></tr></thead>
<tbody>
<tr><td>Adnotacja</td><td><code>@SignalMethod</code></td><td><code>@QueryMethod</code></td><td><code>@UpdateMethod</code></td></tr>
<tr><td>Zmienia stan workflow</td><td>Tak</td><td>Nie, tylko czyta</td><td>Tak</td></tr>
<tr><td>Zwraca wynik</td><td>Nie, metoda jest <code>void</code></td><td>Tak</td><td>Tak</td></tr>
<tr><td>Klient czeka na workera</td><td>Nie, tylko na zapis w historii</td><td>Tak</td><td>Tak</td></tr>
<tr><td>Ślad w historii</td><td><code>WorkflowExecutionSignaled</code></td><td>Brak</td><td><code>UpdateAccepted</code> i <code>UpdateCompleted</code></td></tr>
<tr><td>Walidacja przed przyjęciem</td><td>Nie</td><td>Nie dotyczy</td><td>Tak, <code>@UpdateValidatorMethod</code></td></tr>
<tr><td>Może wywołać aktywność albo czekać</td><td>Tak</td><td>Nie</td><td>Tak</td></tr>
</tbody>
</table>
"""),
("Sygnały", r"""
<p>Sygnał to zdarzenie z zewnątrz, które workflow ma wziąć pod uwagę: decyzja przełożonego, wpłata, anulowanie zamówienia. Metoda sygnału zwykle tylko zapisuje dane w polu workflow, a główna metoda czeka na zmianę tego pola przez <code>Workflow.await</code>:</p>
""" + code('java', C['IMPL']) + r"""
<p><code>Workflow.await(Duration, warunek)</code> to jedno z najważniejszych narzędzi w Temporalu. Czeka, aż warunek stanie się prawdziwy albo minie czas, i zwraca, która z tych rzeczy nastąpiła. Pod spodem tworzy trwały timer, a warunek sprawdza po każdym zdarzeniu, które obudzi workflow, na przykład po sygnale.</p>
""" + code('text', C['SIGNAL_RUN']) + r"""
<p>Klient dostaje odpowiedź od razu, gdy serwer zapisze sygnał w historii, bez czekania na workera. To oznacza, że sygnał można wysłać nawet wtedy, gdy żaden worker nie działa. Sprawdziliśmy to: workflow <code>expense-19</code> dostał sygnał, zanim jakikolwiek worker wykonał jego pierwsze zadanie.</p>
""" + code('text', C['BUFFERED']) + r"""
<p>Gdy worker wystartował po 40 sekundach, w pierwszym zadaniu workflow zobaczył od razu i start, i sygnał. Handler sygnału ustawił decyzję, zanim główna metoda doszła do <code>Workflow.await</code>, więc warunek był spełniony od początku i w historii nie ma nawet timera.</p>
<p>Często nie wiadomo, czy workflow, do którego chcemy wysłać sygnał, już istnieje. Na to jest signal-with-start: jedno wywołanie, które uruchamia workflow, jeśli nie działa, i w każdym przypadku dostarcza sygnał.</p>
""" + code('java', C['SWS']) + code('text', C['SWS_CLI']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Sygnał to korelacja wiadomości bez klucza korelacji</b></div><p>W Camundzie wiadomość musi trafić na proces stojący na odpowiednim zdarzeniu. Jeśli przyjdzie za wcześnie, w Camundzie 7 korelacja kończy się błędem, a w Camundzie 8 wiadomość poczeka tylko wtedy, gdy ma ustawiony czas życia. W Temporalu sygnał adresuje się identyfikatorem workflow i trafia do historii niezależnie od tego, w którym miejscu jest kod. Workflow może go obsłużyć teraz albo dopiero wtedy, gdy dojdzie do odpowiedniego kroku.</p></aside>
"""),
("Zapytania", r"""
<p>Zapytanie odczytuje stan trwającego (albo zakończonego) workflow. Metoda zapytania dostaje dostęp do pól workflow i zwraca dowolny obiekt, tu rekord <code>Status</code>:</p>
""" + code('text', C['QUERY_RUN']) + r"""
<p>Zapytanie działa inaczej niż sygnał. Serwer nie zapisuje go w historii, tylko przekazuje workerowi, który wykonuje metodę zapytania na aktualnym stanie workflow (w razie potrzeby najpierw odtwarza go z historii) i odsyła wynik. Z tego wynikają trzy konsekwencje:</p>
<ol>
<li>Zapytanie wymaga działającego workera. Dla <code>expense-19</code>, gdy żaden worker nie działał, CLI czekało 30 sekund i zwróciło błąd <code>query timed out before a worker could process it</code>.</li>
<li>Zapytanie działa także na zakończonym workflow, dopóki obowiązuje retencja: worker odtwarza historię i wykonuje metodę na stanie końcowym. Tak powstał drugi wynik dla <code>expense-17</code>, ze stanem <code>PAID</code>.</li>
<li>Metoda zapytania nie może zmieniać stanu, wywoływać aktywności ani czekać. Jest wykonywana poza normalnym przebiegiem workflow i nic, co by zrobiła, nie trafiłoby do historii.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Zapytanie do podglądu, wyszukiwanie do list</b></div><p>Zapytanie dobrze nadaje się do pokazania szczegółów jednego wykonania, na przykład na stronie wniosku. Do list i filtrów, takich jak „wszystkie wnioski czekające dłużej niż dzień”, służą atrybuty wyszukiwania (moduł 16), bo zapytanie trzeba by wysłać do każdego workflow osobno.</p></aside>
"""),
("Update", r"""
<p>Update łączy cechy sygnału i zapytania: zmienia stan workflow i zwraca wynik. Przed sygnałem ma dwie przewagi. Klient od razu wie, czy zmiana się udała i jaki jest nowy stan, a workflow może zmianę odrzucić w walidatorze, zanim cokolwiek trafi do historii.</p>
""" + code('java', C['UPDATE']) + code('text', C['UPDATE_RUN']) + r"""
<p>Walidator dla kwoty <code>-5</code> rzucił wyjątek, więc update został odrzucony i klient dostał błąd z treścią wyjątku. Update na 450 przeszedł i zwrócił nową kwotę. Najciekawsze jest to, czego nie widać w historii:</p>
""" + code('text', C['UPDATE_HIST']) + r"""
<p>Odrzucony update nie zostawił żadnego śladu. Walidator wykonuje się w zadaniu workflow, którego serwer nie zapisuje, jeśli update zostanie odrzucony, więc historia nie puchnie od nieudanych prób. Przyjęty update ma dwa zdarzenia: <code>UpdateAccepted</code> po walidacji i <code>UpdateCompleted</code> z wynikiem. Między nimi handler może wykonywać aktywności i czekać, a klient czeka na wynik.</p>
<table>
<thead><tr><th>Etap (<code>WorkflowUpdateStage</code>)</th><th>Co znaczy</th></tr></thead>
<tbody>
<tr><td><code>ADMITTED</code></td><td>Serwer przyjął żądanie, workflow jeszcze go nie widział</td></tr>
<tr><td><code>ACCEPTED</code></td><td>Walidator przeszedł, handler działa; tu wraca <code>startUpdate</code> i CLI <code>update start</code></td></tr>
<tr><td><code>COMPLETED</code></td><td>Handler zakończył się wynikiem albo błędem; tu wraca <code>executeUpdate</code> i <code>update execute</code></td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Walidator musi być deterministyczny i tylko czytać</b></div><p>Walidator nie może zmieniać stanu ani wywoływać aktywności. Wolno mu tylko sprawdzić argumenty i bieżący stan workflow, a odrzucić update rzucając wyjątek. Update do zakończonego workflow zawsze dostaje błąd <code>workflow execution already completed</code>.</p></aside>
"""),
("Update-with-start", r"""
<p>Typowy przypadek to koszyk w sklepie: pierwsze dodanie produktu powinno utworzyć workflow koszyka, a kolejne trafiać do istniejącego. Każde dodanie powinno też od razu zwrócić liczbę produktów. Sam update tego nie załatwi, bo wymaga istniejącego workflow. Signal-with-start nie zwraca wyniku. Rozwiązaniem jest update-with-start.</p>
""" + code('java', C['CART']) + code('java', C['CART_CLIENT']) + code('text', C['CART_RUN']) + r"""
<ol>
<li>Pierwsze wywołanie nie zastało workflow <code>cart-anna</code>, więc go uruchomiło, a update <code>addItem("book")</code> wykonał się w pierwszym zadaniu workflow, razem ze startem.</li>
<li>Drugie wywołanie zastało działający workflow. Polityka <code>USE_EXISTING</code> sprawiła, że zamiast błędu update trafił do istniejącego wykonania.</li>
<li>Oba wywołania wróciły z wynikiem, a lista wykonań pokazuje jedno wykonanie, które obsłużyło oba produkty.</li>
</ol>
<p>Polityka konfliktu identyfikatora jest tu obowiązkowa: bez <code>USE_EXISTING</code> drugie wywołanie zakończyłoby się błędem, bo workflow o tym identyfikatorze już działa.</p>
<p>W metodzie <code>run</code> warto zwrócić uwagę na <code>Workflow.await(Workflow::isEveryHandlerFinished)</code>. Jeśli workflow zakończy się, gdy jakiś handler update albo sygnału jeszcze działa, na przykład czeka na aktywność, klient tego update dostanie błąd. Ta linia czeka, aż wszystkie handlery skończą, zanim metoda główna zwróci wynik.</p>
"""),
("Zadanie dla człowieka", r"""
<p>Temporal nie ma wbudowanych zadań użytkownika ani listy zadań jak Tasklist w Camundzie. Zadanie dla człowieka buduje się z poznanych elementów: workflow czeka na sygnał albo update z decyzją, zapytanie pokazuje stan, a timer pilnuje terminu. Nasz <code>ExpenseWorkflow</code> to kompletny przykład z eskalacją. Wniosek <code>expense-20</code> miał termin 5 sekund:</p>
""" + code('text', C['ESCALATE']) + r"""
<ol>
<li><code>Workflow.await</code> z limitem 5 sekund utworzył timer. Nikt nie podjął decyzji, więc timer się skończył i <code>await</code> zwrócił <code>false</code>.</li>
<li>Workflow zmienił stan na <code>ESCALATED</code>, zapisał to w logu i wywołał aktywność przypomnienia dla przełożonego. Zapytanie od razu pokazało nowy stan.</li>
<li>Drugi <code>Workflow.await</code> czekał już bez limitu. Sygnał <code>reject</code> od dyrektora finansowego zakończył wniosek.</li>
</ol>
<table>
<thead><tr><th>Element zadania</th><th>W Temporalu</th></tr></thead>
<tbody>
<tr><td>Utworzenie zadania</td><td>Aktywność, która zapisuje zadanie w Twojej aplikacji albo wysyła powiadomienie</td></tr>
<tr><td>Lista zadań</td><td>Twoja aplikacja albo wyszukiwanie po atrybutach (moduł 16)</td></tr>
<tr><td>Szczegóły zadania</td><td>Zapytanie</td></tr>
<tr><td>Decyzja</td><td>Sygnał, a jeśli użytkownik ma od razu zobaczyć błąd walidacji, update z walidatorem</td></tr>
<tr><td>Termin i eskalacja</td><td><code>Workflow.await</code> z limitem czasu albo osobny timer</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Zadanie użytkownika z boundary timerem</b></div><p>W BPMN ten sam proces to zadanie użytkownika z nieprzerywającym zdarzeniem brzegowym typu timer, które uruchamia przypomnienie. Silnik daje do tego gotową listę zadań, przypisania i formularze. W Temporalu wszystko to piszesz sam, za to logika eskalacji jest zwykłym kodem, który łatwo przetestować i rozbudować, na przykład o kilka poziomów przypomnień w pętli.</p></aside>
"""),
],
quiz=[
("Który rodzaj wiadomości nie zostawia śladu w historii?", ["Sygnał", "Zapytanie", "Przyjęty update", "Żaden"], 1, "Zapytanie tylko czyta stan i nie jest zapisywane."),
("Na co czeka klient wysyłający sygnał?", ["Na wynik handlera", "Tylko na zapis sygnału w historii", "Na zakończenie workflow", "Na workera"], 1, "Dlatego sygnał można wysłać nawet bez działającego workera."),
("Co się stało z sygnałem wysłanym do workflow, gdy żaden worker nie działał?", ["Przepadł", "Został zapisany w historii i obsłużony, gdy worker wystartował", "Serwer zwrócił błąd", "Workflow się zakończył"], 1, "Warunek był spełniony od razu, więc nie powstał nawet timer."),
("Co zwraca Workflow.await(Duration, warunek)?", ["Nic", "true, gdy warunek się spełnił, false, gdy minął czas", "Liczbę sprawdzeń warunku", "Wyjątek po czasie"], 1, "Pod spodem tworzy trwały timer."),
("Co się stało z zapytaniem, gdy nie działał żaden worker?", ["Serwer odpowiedział sam", "Po 30 sekundach przyszedł błąd query timed out", "Zwróciło null", "Zostało zapisane w historii"], 1, "Zapytanie wykonuje worker."),
("Co zostaje w historii po update odrzuconym przez walidator?", ["UpdateRejected", "Nic", "UpdateAccepted i UpdateFailed", "WorkflowTaskFailed"], 1, "Zadanie workflow z odrzuconym update nie jest zapisywane."),
("Po co w update-with-start polityka USE_EXISTING?", ["Żeby utworzyć nowe wykonanie przy każdym wywołaniu", "Żeby kolejne wywołania trafiały do działającego workflow zamiast kończyć się błędem", "Żeby wyłączyć walidator", "Żeby workflow nigdy się nie kończył"], 1, "Bez niej drugie dodanie produktu zwróciłoby błąd."),
("Czym w Temporalu buduje się termin zadania dla człowieka?", ["Specjalnym typem zadania", "Workflow.await z limitem czasu albo timerem", "Zapytaniem", "Aktywnością lokalną"], 1, "Po upływie czasu workflow może eskalować."),
],
)
