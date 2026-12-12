import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm04_code.py'))
code = C['code']

M = dict(
n=4, t="Pierwszy workflow", short="Pierwszy workflow", track="Podstawy",
intro="Budujemy kompletny workflow zamówienia w Javie: interfejs i implementację workflow, dwie aktywności, worker, start z kodu i z CLI, a na końcu czytamy historię zdarzeń i oglądamy pierwszy typowy błąd. Każde wyjście w tym module pochodzi z uruchomienia na serwerze 1.32.3 z Java SDK 1.42.0.",
lessons=[
("Interfejs i implementacja workflow", r"""
<p>Workflow w Java SDK składa się z dwóch części: interfejsu, który opisuje, jak workflow wygląda z zewnątrz, i klasy, która go implementuje. Klient zna tylko interfejs, worker zna implementację. Dzięki temu aplikacja, która uruchamia zamówienia, nie musi mieć w classpath kodu procesu, a jedynie jego kontrakt.</p>
<p>Dane wejściowe i wynik najwygodniej opisać rekordami Javy. Jeden parametr w postaci rekordu jest lepszy niż kilka osobnych argumentów, bo później można dodać do niego pole bez zmiany sygnatury metody, a to ma znaczenie przy wersjonowaniu (moduł 11).</p>
""" + code('java', C['RECORDS']) + code('java', C['WF_IFACE']) + r"""
<table>
<thead><tr><th>Element</th><th>Znaczenie</th></tr></thead>
<tbody>
<tr><td><code>@WorkflowInterface</code></td><td>Oznacza interfejs jako kontrakt workflow. SDK tworzy na jego podstawie zarówno stub po stronie klienta, jak i rejestrację po stronie workera.</td></tr>
<tr><td><code>@WorkflowMethod</code></td><td>Metoda, której wywołanie oznacza start wykonania. Interfejs ma dokładnie jedną taką metodę, a jej zakończenie kończy workflow.</td></tr>
<tr><td>Typ workflow</td><td>Nazwa, pod którą serwer zna workflow. Domyślnie jest to prosta nazwa interfejsu, tu <code>CheckoutWorkflow</code>; można ją zmienić atrybutem <code>name</code> adnotacji.</td></tr>
</tbody>
</table>
""" + code('java', C['WF_IMPL']) + r"""
<p>Implementacja wygląda jak zwykły kod sekwencyjny: pobierz płatność, wyślij potwierdzenie, zwróć wynik. Pole <code>payments</code> nie jest jednak prawdziwym obiektem z logiką płatności, tylko stubem. Wywołanie <code>payments.charge(...)</code> nie wykonuje niczego lokalnie: zapisuje w historii polecenie „zaplanuj aktywność Charge” i czeka, aż serwer odda jej wynik.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Interfejs workflow to odpowiednik klucza definicji procesu</b></div><p>Typ workflow pełni rolę <code>processDefinitionKey</code>, a metoda <code>@WorkflowMethod</code> to zdarzenie startowe z danymi wejściowymi. Różnica polega na tym, że nie wdrażasz żadnego pliku na serwer: definicją jest klasa zarejestrowana w workerze, a serwer o jej istnieniu dowiaduje się dopiero wtedy, gdy ktoś uruchomi workflow tego typu.</p></aside>
"""),
("Aktywności", r"""
<p>Wszystko, co dotyka świata zewnętrznego, czyli wywołanie API, zapis w bazie, wysłanie e-maila, należy do aktywności. Aktywność, podobnie jak workflow, ma interfejs i implementację, ale jej implementacja jest zwyczajnym kodem Javy bez żadnych ograniczeń: może używać wątków, zegara, losowości i dowolnych bibliotek.</p>
""" + code('java', C['ACT']) + r"""
<p>Każda metoda interfejsu to osobny typ aktywności. SDK nadaje mu nazwę z nazwy metody, zaczynając od wielkiej litery, więc <code>charge</code> staje się na serwerze typem <code>Charge</code>. Adnotacja <code>@ActivityMethod(name = ...)</code> pozwala nazwę zmienić; tutaj metoda Javy nazywa się <code>sendReceiptEmail</code>, a typ aktywności <code>SendReceipt</code>. Nazwa typu trafia do historii, więc zmiana nazwy metody bez tej adnotacji zmienia też typ, co ma znaczenie dla wykonań, które już trwają.</p>
<p>Implementacje rejestruje się w workerze. Workflow rejestruje się jako klasę, bo dla każdego wykonania worker tworzy nową instancję. Aktywności rejestruje się jako gotowy obiekt, który jest współdzielony przez wszystkie równoległe wywołania, dlatego musi być bezpieczny wątkowo.</p>
""" + code('java', C['WORKER']) + r"""
<p>Opcje przekazane do <code>newActivityStub</code> trafiają do historii razem z poleceniem zaplanowania. Tak wyglądają dwa zdarzenia <code>ActivityTaskScheduled</code> z naszego uruchomienia:</p>
""" + code('text', C['SCHEDULED']) + r"""
<p>Widać tu trzy rzeczy. Argumenty zapisują się w historii jako JSON. Ustawiony przez nas limit <code>startToCloseTimeout</code> wynosi 10 sekund. Polityka ponowień pojawiła się, choć jej nie ustawialiśmy: domyślnie aktywność ponawia się z odstępem 1 s, podwajanym aż do 100 s, bez limitu liczby prób. Moduł 6 omawia limity czasu i ponowienia dokładnie.</p>
"""),
("Dane wejściowe i wynik", r"""
<p>Wszystko, co przechodzi między klientem, serwerem, workflow i aktywnościami, jest serializowane do postaci payloadu. Domyślny konwerter danych Java SDK używa Jacksona i zapisuje obiekty jako JSON z oznaczeniem kodowania <code>json/plain</code>. Rekordy Javy działają bez żadnej dodatkowej konfiguracji.</p>
<ol>
<li>Klient serializuje <code>OrderRequest</code> do JSON i wysyła go w żądaniu startu. Ten JSON jest zapisany w zdarzeniu <code>WorkflowExecutionStarted</code>.</li>
<li>Worker odczytuje JSON z historii i deserializuje go z powrotem do rekordu, zanim wywoła metodę <code>checkout</code>.</li>
<li>Argumenty każdej aktywności i jej wynik przechodzą tę samą drogę i zostają w historii w zdarzeniach <code>ActivityTaskScheduled</code> i <code>ActivityTaskCompleted</code>.</li>
<li>Wynik workflow ląduje w zdarzeniu <code>WorkflowExecutionCompleted</code>, skąd klient go odczytuje i deserializuje do <code>OrderResult</code>.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Historia przechowuje dane w jawnej postaci</b></div><p>Każdy, kto ma dostęp do przestrzeni nazw, zobaczy w Web UI imię klienta i kwotę. Dane wrażliwe szyfruje się kodekiem po stronie klienta i workera, tak że serwer widzi tylko zaszyfrowane bajty (moduł 16). Warto też pamiętać o limitach rozmiaru: pojedynczy payload i cała historia mają górne granice, więc duże pliki przekazuje się przez odnośnik, a nie w treści.</p></aside>
<p>Ponieważ dane mają postać JSON, workflow napisany w Javie może uruchomić klient w Go, Pythonie albo z CLI, o ile przekaże pola o tych samych nazwach. Pokazuje to lekcja 5.</p>
"""),
("Start z kodu klienta", r"""
<p>Klient uruchamia workflow przez stub utworzony z interfejsu. Dwie opcje są praktycznie obowiązkowe: kolejka zadań, która musi się zgadzać z kolejką workera, i identyfikator workflow. Identyfikator warto budować z klucza biznesowego, na przykład numeru zamówienia, bo serwer pilnuje, by w danej przestrzeni nazw nie działały jednocześnie dwa wykonania o tym samym identyfikatorze.</p>
""" + code('java', C['CLIENT_SYNC']) + code('text', C['CLIENT_SYNC_OUT']) + r"""
<p>Wywołanie metody na stubie jest synchroniczne: klient wysyła żądanie startu i czeka na wynik. To wygodne w testach i krótkich procesach, ale workflow może trwać dni, więc w aplikacjach zwykle uruchamia się go asynchronicznie i po wynik wraca później.</p>
""" + code('java', C['CLIENT_ASYNC']) + code('text', C['CLIENT_ASYNC_OUT']) + r"""
<table>
<thead><tr><th>Sposób</th><th>Co zwraca</th><th>Kiedy</th></tr></thead>
<tbody>
<tr><td><code>wf.checkout(req)</code></td><td>Wynik workflow, po jego zakończeniu</td><td>Testy, skrypty, procesy trwające sekundy</td></tr>
<tr><td><code>WorkflowClient.start(wf::checkout, req)</code></td><td><code>WorkflowExecution</code> z identyfikatorem i runId, od razu</td><td>Zwykła aplikacja, obsługa żądań HTTP, start przy uruchomieniu aplikacji</td></tr>
<tr><td><code>newUntypedWorkflowStub(id).getResult(...)</code></td><td>Wynik wykonania o danym identyfikatorze</td><td>Odbiór wyniku w innym miejscu albo innym procesie</td></tr>
</tbody>
</table>
<p>Para identyfikator i runId opisuje jedno konkretne wykonanie. Identyfikator nadajesz sam, runId generuje serwer. Gdy próbujesz uruchomić workflow o identyfikatorze, który właśnie działa, Java SDK rzuca <code>WorkflowExecutionAlreadyStarted</code>. Gdy poprzednie wykonanie jest już zakończone, domyślna polityka pozwala użyć identyfikatora ponownie i powstaje nowe wykonanie z nowym runId. Tak stało się przy drugim uruchomieniu naszego programu:</p>
""" + code('text', C['REUSE']) + r"""
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Identyfikator workflow to klucz biznesowy, a nie losowy UUID</b></div><p>Jeśli identyfikatorem jest numer zamówienia, ponowione żądanie HTTP nie uruchomi drugiego procesu dla tego samego zamówienia, a każdy fragment systemu może odnaleźć workflow, znając tylko numer. Losowy UUID odbiera obie te korzyści.</p></aside>
"""),
("Start z CLI i historia", r"""
<p>Workflow nie musi być uruchamiany z Javy. CLI przyjmuje typ workflow, kolejkę zadań i dane wejściowe w postaci JSON. Worker z poprzednich lekcji podjął zadanie i dokończył zamówienie, choć nigdy nie widział obiektu Javy po stronie wywołującego:</p>
""" + code('text', C['CLI_START']) + r"""
<p>Najważniejszym narzędziem do rozumienia, co zrobił workflow, jest jego historia. Dla naszego zamówienia składa się z 17 zdarzeń:</p>
""" + code('text', C['HISTORY']) + r"""
<p>Historia ma powtarzalny rytm. Każdy postęp workflow to zadanie workflow, czyli trójka <em>Scheduled, Started, Completed</em>, w którym worker wykonuje kod aż do miejsca, gdzie musi na coś czekać, i odsyła polecenia. Każda aktywność to druga trójka zdarzeń. Po zakończeniu aktywności serwer planuje kolejne zadanie workflow, żeby kod mógł pójść dalej.</p>
<table>
<thead><tr><th>Zdarzenia</th><th>Co się stało</th></tr></thead>
<tbody>
<tr><td>1</td><td>Klient uruchomił workflow; zdarzenie zawiera dane wejściowe, typ i kolejkę</td></tr>
<tr><td>2–4</td><td>Pierwsze zadanie workflow: kod doszedł do <code>charge</code> i zwrócił polecenie zaplanowania aktywności</td></tr>
<tr><td>5–7</td><td>Aktywność <code>Charge</code>: zaplanowana, pobrana przez workera, zakończona z wynikiem <code>pay-anna-12900</code></td></tr>
<tr><td>8–10</td><td>Drugie zadanie workflow: kod dostał wynik i doszedł do <code>SendReceipt</code></td></tr>
<tr><td>11–13</td><td>Aktywność <code>SendReceipt</code></td></tr>
<tr><td>14–16</td><td>Trzecie zadanie workflow: metoda <code>checkout</code> zwróciła wynik</td></tr>
<tr><td>17</td><td>Workflow zakończony; zdarzenie zawiera <code>OrderResult</code> jako JSON</td></tr>
</tbody>
</table>
<p>Ta sama historia jest widoczna w Web UI pod adresem <code>http://localhost:8233</code>, gdzie po kliknięciu w zdarzenie widać jego payload. Moduł 5 pokazuje, jak worker po restarcie odtwarza kod na podstawie tych samych zdarzeń.</p>
"""),
("Pierwszy błąd: brak limitu czasu", r"""
<p>Najczęstszy błąd na początku to stub aktywności bez opcji. Kod się kompiluje i worker startuje bez problemu, a błąd ujawnia się dopiero, gdy workflow próbuje zaplanować aktywność:</p>
""" + code('java', C['NT_CODE']) + code('text', C['NT_LOG']) + r"""
<p>Zachowanie jest pouczające, bo pokazuje różnicę między dwoma rodzajami awarii w Temporalu. Wyjątek nie wystąpił w aktywności, tylko w kodzie workflow podczas zadania workflow. Serwer zapisał więc <code>WorkflowTaskFailed</code>, a workflow pozostał w stanie <em>Running</em>. Worker ponawia zadanie, co widać w logu jako <code>Attempt=2</code>, i będzie je ponawiał dalej.</p>
<table>
<thead><tr><th>Gdzie poleciał wyjątek</th><th>Co robi Temporal</th></tr></thead>
<tbody>
<tr><td>W aktywności</td><td>Ponawia aktywność według polityki ponowień; po wyczerpaniu prób oddaje błąd do kodu workflow</td></tr>
<tr><td>W kodzie workflow (zwykły wyjątek Javy)</td><td>Oznacza zadanie workflow jako nieudane i ponawia je; workflow czeka, aż wdrożysz poprawiony kod</td></tr>
<tr><td>W kodzie workflow (<code>ApplicationFailure</code>)</td><td>Kończy workflow ze stanem <em>Failed</em> (moduł 10)</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Workflow nie kończy się błędem, tylko czeka</b></div><p>Workflow z nieudanym zadaniem nie trafia do listy nieudanych. Ma stan <em>Running</em> i tylko w Web UI albo w historii widać, że stoi na <code>WorkflowTaskFailed</code>. To zamierzone: błąd w kodzie workflow traktuje się jak błąd wdrożenia, który poprawiasz i wdrażasz, a workflow po prostu idzie dalej. Wymaga to jednak monitorowania, o czym jest moduł 19.</p></aside>
<p>Poprawka jest prosta: każdy stub aktywności dostaje przynajmniej <code>startToCloseTimeout</code>. Domyślne opcje dla wszystkich aktywności można też ustawić raz, przez <code>WorkflowImplementationOptions</code> przy rejestracji workflow.</p>
"""),
],
quiz=[
("Ile metod @WorkflowMethod ma interfejs workflow?", ["Dowolnie wiele", "Dokładnie jedną", "Żadnej, wystarczy adnotacja na klasie", "Jedną na każdą aktywność"], 1, "Jej wywołanie startuje wykonanie, a jej zakończenie je kończy."),
("Jaki typ aktywności powstanie z metody charge bez dodatkowej adnotacji?", ["charge", "Charge", "PaymentActivities.charge", "chargeActivity"], 1, "SDK zaczyna nazwę metody od wielkiej litery."),
("Dlaczego aktywności rejestruje się jako obiekt, a workflow jako klasę?", ["Bez powodu", "Obiekt aktywności jest współdzielony przez wywołania, a dla każdego wykonania workflow powstaje nowa instancja", "Klasy aktywności są abstrakcyjne", "Tak wymaga Spring"], 1, "Dlatego implementacja aktywności musi być bezpieczna wątkowo."),
("W jakiej postaci domyślnie trafiają do historii argumenty i wyniki?", ["Jako serializacja binarna Javy", "Jako JSON z kodowaniem json/plain", "Zaszyfrowane", "Nie trafiają do historii"], 1, "Dlatego workflow w Javie można uruchomić z CLI albo z innego SDK."),
("Co się stanie przy próbie startu workflow o identyfikatorze, którego poprzednie wykonanie już się zakończyło?", ["Błąd WorkflowExecutionAlreadyStarted", "Domyślnie powstanie nowe wykonanie z nowym runId", "Serwer zwróci stary wynik", "Stare wykonanie zostanie wznowione"], 1, "Błąd dotyczy tylko wykonania, które wciąż trwa."),
("Ile zdarzeń miała historia zamówienia z dwiema aktywnościami?", ["5", "17", "3", "34"], 1, "Trzy zadania workflow i dwie aktywności po trzy zdarzenia, plus start i zakończenie."),
("Co się dzieje, gdy stub aktywności nie ma żadnego limitu czasu?", ["Workflow kończy się stanem Failed", "Zadanie workflow kończy się błędem i jest ponawiane, a workflow pozostaje w stanie Running", "Aktywność wykonuje się bez limitu", "Worker się nie uruchamia"], 1, "Wyjątek w kodzie workflow traktuje się jak błąd wdrożenia."),
],
)
