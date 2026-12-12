import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm09_code.py'))
code = C['code']

M = dict(
n=9, t="Workflow podrzędne, continue-as-new i limity historii", short="Podrzędne i limity", track="Model programowania",
intro="Jak dzielić duże procesy: workflow podrzędne z polityką zamknięcia rodzica, continue-as-new dla procesów trwających bez końca i twarde limity, które Temporal nakłada na historię i dane. Limit historii sprawdziliśmy na drugim serwerze z obniżonymi progami, aż do przerwania workflow, a limit rozmiaru danych aktywnością zwracającą 3 MB.",
lessons=[
("Workflow podrzędny", r"""
<p>Workflow może uruchamiać inne workflow jako podrzędne (child workflows). Z punktu widzenia kodu wygląda to prawie jak wywołanie aktywności: stub tworzy się z interfejsu, a wywołanie zwraca wynik. Różnica polega na tym, że po drugiej stronie jest pełnoprawny workflow z własną historią, własnym identyfikatorem i wszystkimi możliwościami, czyli timerami, sygnałami i własnymi aktywnościami.</p>
""" + code('java', C['CHILD']) + code('text', C['CHILD_RUN']) + r"""
<p>Rodzic uruchomił trzy wysyłki równolegle w jednym zadaniu workflow (zdarzenia 5–7), a po około 2,8 sekundy miał wszystkie trzy wyniki. W historii rodzica każde dziecko to tylko kilka zdarzeń: zainicjowanie, start i zakończenie. Cała praca dziecka, z timerem i ewentualnymi aktywnościami, jest w jego własnej historii pod identyfikatorem <code>ship-A1</code>.</p>
<table>
<thead><tr><th></th><th>Aktywność</th><th>Workflow podrzędny</th></tr></thead>
<tbody>
<tr><td>Co wykonuje</td><td>Dowolny kod, wywołania zewnętrzne</td><td>Kod workflow, z determinizmem i odtwarzaniem</td></tr>
<tr><td>Własna historia</td><td>Nie</td><td>Tak, osobny identyfikator i historia</td></tr>
<tr><td>Może czekać dni, przyjmować sygnały</td><td>Nie (tylko asynchroniczne zakończenie)</td><td>Tak</td></tr>
<tr><td>Koszt w historii rodzica</td><td>Trzy zdarzenia</td><td>Kilka zdarzeń, niezależnie od tego, ile dziecko zrobi</td></tr>
<tr><td>Typowe użycie</td><td>Pojedyncze wywołanie API lub zapis</td><td>Podproces z własną logiką, podział dużej pracy, inna kolejka lub zespół</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Workflow podrzędny to call activity</b></div><p>Odpowiednikiem jest wywołanie innego procesu (call activity), a uruchomienie wielu dzieci w pętli to call activity z wieloinstancyjnością równoległą. Identyfikator dziecka nadaje się tu sam, najlepiej z klucza biznesowego, więc dziecko można później znaleźć i wysłać mu sygnał bez znajomości rodzica.</p></aside>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Nie dziel na dzieci bez powodu</b></div><p>Workflow podrzędny nie służy do porządkowania kodu; do tego wystarczą zwykłe metody i klasy w obrębie jednego workflow. Sięgaj po dzieci, gdy potrzebujesz osobnej historii (duża praca), osobnego cyklu życia, innej kolejki zadań albo możliwości adresowania podprocesu z zewnątrz.</p></aside>
"""),
("Polityka zamknięcia rodzica", r"""
<p>Co ma się stać z dziećmi, gdy rodzic się zakończy, zostanie przerwany albo przekroczy limit czasu? Decyduje o tym polityka zamknięcia rodzica, ustawiana osobno dla każdego dziecka:</p>
""" + code('java', C['CLOSE']) + code('text', C['CLOSE_RUN']) + r"""
<table>
<thead><tr><th><code>ParentClosePolicy</code></th><th>Co dzieje się z dzieckiem po zamknięciu rodzica</th></tr></thead>
<tbody>
<tr><td><code>TERMINATE</code> (domyślna)</td><td>Serwer przerywa dziecko z powodem „by parent close policy”</td></tr>
<tr><td><code>REQUEST_CANCEL</code></td><td>Dziecko dostaje prośbę o anulowanie i może posprzątać</td></tr>
<tr><td><code>ABANDON</code></td><td>Dziecko działa dalej niezależnie od rodzica</td></tr>
</tbody>
</table>
<p>Eksperyment pokazał obie skrajności. Po przerwaniu <code>batch-2</code> dziecko <code>ship-B-slow</code> z domyślną polityką zostało przerwane przez serwer, a <code>ship-keep-slow</code> z polityką <code>ABANDON</code> dalej czekało na swój timer. Polityka działa tylko po zamknięciu rodzica; jeśli rodzic po prostu nie czeka na wynik dziecka, a sam trwa dalej, dziecko i tak działa normalnie.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b><code>ABANDON</code> wymaga, żeby dziecko faktycznie wystartowało</b></div><p>Jeśli rodzic chce uruchomić dziecko „w tle” i zakończyć się od razu, musi przed zakończeniem poczekać przynajmniej na start dziecka, czyli na <code>Workflow.getWorkflowExecution(child).get()</code>. Inaczej rodzic może się zakończyć, zanim serwer zdąży utworzyć dziecko, i dziecko w ogóle nie powstanie.</p></aside>
"""),
("Limity historii", r"""
<p>Historia workflow jest odtwarzana przy każdym wypadnięciu z pamięci podręcznej, więc nie może rosnąć bez końca. Serwer ma dla niej trzy progi, osobno dla liczby zdarzeń i dla rozmiaru w bajtach. Wartości domyślne odczytaliśmy z kodu serwera 1.32.3:</p>
<table>
<thead><tr><th>Próg</th><th>Liczba zdarzeń</th><th>Rozmiar</th><th>Co się dzieje</th></tr></thead>
<tbody>
<tr><td>Sugestia continue-as-new</td><td>4096</td><td>4 MB</td><td>Worker dostaje w zadaniu flagę <code>suggestContinueAsNew</code></td></tr>
<tr><td>Ostrzeżenie</td><td>10 240</td><td>10 MB</td><td>Serwer zapisuje ostrzeżenie w logach</td></tr>
<tr><td>Błąd</td><td>51 200</td><td>50 MB</td><td>Serwer przerywa workflow</td></tr>
</tbody>
</table>
<p>Te liczby wydają się duże, ale łatwo do nich dojść. Każda aktywność to co najmniej sześć zdarzeń, licząc zadanie workflow, które po niej następuje. Workflow przetwarzający 10 000 pozycji po jednej aktywności na pozycję przekroczy próg błędu. Podobnie workflow encji, który żyje latami i dostaje sygnał co kilka minut.</p>
<p>Oprócz historii serwer ogranicza liczbę rzeczy w toku w jednym wykonaniu: domyślnie najwyżej 2000 oczekujących aktywności, 2000 oczekujących workflow podrzędnych i 2000 oczekujących sygnałów do innych workflow, a łączna liczba sygnałów przyjętych przez jedno wykonanie to 10 000.</p>
"""),
("Continue-as-new", r"""
<p>Continue-as-new kończy bieżący przebieg workflow i natychmiast zaczyna nowy, z tym samym identyfikatorem, ale z nową, pustą historią. Stan, który ma przetrwać, przekazuje się jako argument nowego przebiegu. To podstawowe narzędzie dla procesów, które trwają bez końca: subskrypcji, kont, urządzeń, cyklicznych rozliczeń.</p>
""" + code('java', C['CAN']) + code('text', C['CAN_RUN']) + r"""
<ol>
<li>Każdy przebieg obsłużył trzy „miesiące”, po czym wywołał <code>Workflow.continueAsNew</code> z aktualnym stanem. Przed wywołaniem historia miała 18 zdarzeń, a po zapisaniu końcowego <code>WorkflowExecutionContinuedAsNew</code> 20.</li>
<li>Nowy przebieg zaczął się od zdarzenia 1, a w jego <code>WorkflowExecutionStarted</code> serwer zapisał, z którego przebiegu powstał i że inicjatorem był sam workflow.</li>
<li>Sygnał <code>cancel</code> wysłany na identyfikator <code>sub-anna</code> trafił do bieżącego przebiegu, bez znajomości runId.</li>
<li>Lista wykonań pokazuje cały łańcuch: dwa przebiegi w stanie <em>ContinuedAsNew</em> i ostatni <em>Completed</em>.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Handlery w chwili continue-as-new</b></div><p>Stan pól workflow nie przechodzi do nowego przebiegu, tylko argument. Jeśli w chwili <code>continueAsNew</code> handler sygnału lub update jeszcze działa, na przykład czeka na aktywność, zostanie ucięty, a klient update dostanie błąd. Przed wywołaniem trzeba więc poczekać na zakończenie handlerów przez <code>Workflow.await(Workflow::isEveryHandlerFinished)</code>, a dane zebrane z sygnałów, które nie zostały jeszcze przetworzone, przekazać w argumencie.</p></aside>
"""),
("Sugestia i twardy limit w praktyce", r"""
<p>Zamiast liczyć zdarzenia samemu, workflow może zapytać serwer, czy pora na continue-as-new. Serwer ustawia flagę w każdym zadaniu workflow po przekroczeniu progu sugestii, a SDK udostępnia ją przez <code>Workflow.getInfo().isContinueAsNewSuggested()</code>. Żeby nie czekać na tysiące zdarzeń, uruchomiliśmy drugi serwer deweloperski z obniżonymi progami: sugestia po 100 zdarzeniach, błąd po 200.</p>
""" + code('text', C['LIMIT_SERVER']) + code('java', C['LOOPER']) + code('text', C['LIMIT_RUN']) + r"""
<p>Pierwszy workflow zareagował na sugestię przy 103 zdarzeniach i zakończył się normalnie; w prawdziwym kodzie w tym miejscu byłoby <code>continueAsNew</code>. Drugi zignorował sugestię i pętlił dalej. Gdy historia doszła do 200 zdarzeń, serwer odrzucił kolejne zadanie z przyczyną <code>FORCE_CLOSE_COMMAND</code> i przerwał workflow z powodem „Workflow history count exceeds limit.”. Przerwanie to stan końcowy, bez kompensacji i bez wyniku.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Każda pętla bez znanego końca potrzebuje continue-as-new</b></div><p>Jeśli workflow ma pętlę, której liczby obrotów nie znasz z góry, na przykład obsługę sygnałów albo cykliczne rozliczenia, sprawdzaj <code>isContinueAsNewSuggested()</code> w każdym obrocie i przy sugestii przechodź do nowego przebiegu. To tani bezpiecznik, który chroni przed przerwaniem workflow po latach działania.</p></aside>
"""),
("Limity rozmiaru danych", r"""
<p>Drugi rodzaj limitu dotyczy pojedynczych danych. Każdy argument, wynik, sygnał i szczegóły heartbeatu to payload, a serwer domyślnie odrzuca payload większy niż 2 MB i ostrzega powyżej 512 KB. Java SDK sprawdza ten limit sam, zanim cokolwiek wyśle:</p>
""" + code('text', C['BLOB']) + r"""
<p>Aktywność wykonała się poprawnie, ale jej wyniku o rozmiarze 3 145 764 bajtów nie dało się zapisać. SDK zgłosiło błąd <code>PayloadsTooLarge</code> zamiast wyniku, obie próby skończyły się tak samo, a workflow, który nie łapał błędu, zakończył się stanem <em>Failed</em>.</p>
<table>
<thead><tr><th>Dane</th><th>Gdzie je trzymać</th></tr></thead>
<tbody>
<tr><td>Identyfikatory, kwoty, statusy, małe obiekty</td><td>W argumentach i wynikach, bez ograniczeń</td></tr>
<tr><td>Pliki, raporty, duże listy</td><td>W magazynie obiektów albo bazie; przez Temporal przechodzi tylko odnośnik lub klucz</td></tr>
<tr><td>Wynik dużego przetwarzania</td><td>Podsumowanie w wyniku, szczegóły zapisane przez aktywność gdzie indziej</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Małe payloady też się sumują</b></div><p>Wszystkie payloady zostają w historii, więc liczą się do limitu 50 MB na historię. Workflow, który w pętli przekazuje między aktywnościami listę po kilkaset kilobajtów, dojdzie do limitu historii szybciej niż do limitu liczby zdarzeń. Reguła jest ta sama: przez Temporal przekazuj klucze, a nie dane.</p></aside>
"""),
],
quiz=[
("Czym workflow podrzędny różni się od aktywności?", ["Niczym", "Ma własną historię i identyfikator, może czekać i przyjmować sygnały", "Jest szybszy", "Nie może zwracać wyniku"], 1, "Jego praca nie obciąża historii rodzica."),
("Co się stało z dzieckiem z domyślną polityką po przerwaniu rodzica?", ["Działało dalej", "Zostało przerwane z powodem by parent close policy", "Dostało sygnał", "Zakończyło się sukcesem"], 1, "Domyślna polityka to TERMINATE."),
("Po ilu zdarzeniach serwer domyślnie przerywa workflow?", ["4096", "51 200", "10 240", "Nigdy"], 1, "Przy 4096 tylko sugeruje continue-as-new, przy 10 240 ostrzega."),
("Co robi Workflow.continueAsNew?", ["Restartuje workera", "Kończy przebieg i zaczyna nowy z tym samym identyfikatorem i pustą historią", "Tworzy workflow podrzędny", "Kopiuje historię"], 1, "Stan przekazuje się w argumencie."),
("Jak sygnał trafił do bieżącego przebiegu sub-anna?", ["Trzeba było podać runId", "Wystarczył identyfikator workflow", "Przez zapytanie", "Nie trafił"], 1, "Sygnał na identyfikator idzie do bieżącego przebiegu łańcucha."),
("Co się stało z workflow, który zignorował sugestię continue-as-new?", ["Nic", "Po przekroczeniu limitu serwer go przerwał", "Serwer sam wykonał continue-as-new", "Workflow zwolnił"], 1, "Powód: Workflow history count exceeds limit."),
("Jaki jest domyślny limit pojedynczego payloadu?", ["64 KB", "2 MB", "50 MB", "Brak limitu"], 1, "SDK zgłosiło PayloadsTooLarge przy 3 MB."),
],
)
