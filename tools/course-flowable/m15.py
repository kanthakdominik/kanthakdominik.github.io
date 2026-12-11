import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm15_code.py'))
code = C['code']

M = dict(
n=15, t="Testowanie", short="Testy", track="Operacje i jakość",
intro="Testy procesów, spraw, decyzji i zdarzeń we Flowable 8.0: rozszerzenie JUnit 5 bez Springa, testy ze Spring Boot i Mockito, podmiana kodu w modelu, sterowanie czasem i jobami, a na koniec testy CMMN, DMN i procesu czekającego na zdarzenie, bez brokera wiadomości.",
lessons=[
("Co testować w procesie", r"""
<p>Test procesu nie sprawdza, czy Flowable dobrze wykonuje BPMN. Sprawdza, czy twój model i twój kod razem robią to, co trzeba: czy dane wejściowe prowadzą właściwą ścieżką, czy zadania trafiają do właściwych grup, czy po błędzie i po upływie czasu dzieje się to, co ma się stać. Wszystkie przykłady w tym module używają jednego procesu zamówienia:</p>
""" + code('text', C['PROCESS']) + r"""
<table>
<thead><tr><th>Rodzaj testu</th><th>Co sprawdza</th><th>Czym</th></tr></thead>
<tbody>
<tr><td>Test klasy delegata</td><td>Logikę jednej klasy Java</td><td>Zwykły JUnit i Mockito, bez silnika</td></tr>
<tr><td>Test ścieżek procesu</td><td>Bramki, przypisania, zmienne na wyjściu</td><td>Silnik w pamięci, kod zewnętrzny podmieniony</td></tr>
<tr><td>Test czasu i błędów</td><td>Timery, ponowienia, ścieżki błędów</td><td>Ręczne wykonanie jobów albo przestawiony zegar</td></tr>
<tr><td>Test decyzji</td><td>Wiersze tabeli DMN</td><td>Serwis decyzji i ślad audytu</td></tr>
<tr><td>Test z prawdziwą infrastrukturą</td><td>Bazę, brokera, zewnętrzne API</td><td>Testcontainers, nieliczne i wolniejsze</td></tr>
</tbody>
</table>
<p>Flowable 8.0 wspiera już tylko JUnit 5. Klasy bazowe dla JUnit 3 i reguły dla JUnit 4, które można znaleźć w starszych przykładach w internecie, zostały usunięte. Do asercji służy zwykły AssertJ: Flowable w wersji open source nie ma własnej biblioteki asercji dla procesów, więc sprawdzasz stan zapytaniami do serwisów.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Zapytanie zawsze w obrębie instancji</b></div><p>Każde zapytanie w teście zawężaj do instancji, którą test uruchomił (<code>processInstanceId</code>). Zapytanie „ile jest zadań <code>pack</code>” działa, dopóki test jest sam, a zaczyna kłamać, gdy obok uruchomi się inny test na tej samej bazie.</p></aside>
"""),
("Testy bez Springa", r"""
<p>Najszybszy test to silnik w pamięci bez kontekstu Springa. Adnotacja <code>@FlowableTest</code> buduje silnik z pliku <code>flowable.cfg.xml</code> w zasobach testowych i wstrzykuje serwisy jako parametry metod testowych. Plik konfiguracji jest plikiem Springa XML, ale cały Spring nie startuje: służy tylko do opisania konfiguracji.</p>
""" + code('xml', C['CFG']) + r"""
<p>Wszystkie beany zdefiniowane w tym pliku są widoczne w wyrażeniach modelu. Próba przekazania ich przez właściwość <code>beans</code> konfiguracji nie zadziałała: silnik zbudowany z pliku XML podmienia tę mapę na widok wszystkich beanów z pliku. Wyrażenie <code>${stockService}</code> trafia więc do testowej klasy zamiast do prawdziwej usługi magazynu:</p>
""" + code('java', C['FAKE']) + code('java', C['STANDALONE']) + r"""
<ol>
<li>Adnotacja <code>@Deployment</code> wdraża wskazane pliki przed testem i usuwa wdrożenie razem ze wszystkimi instancjami po teście. Test bez tej adnotacji widział zero definicji.</li>
<li>Parametry metody (<code>RuntimeService</code>, <code>TaskService</code>, <code>ProcessEngine</code>, <code>FlowableTestHelper</code>) wypełnia rozszerzenie. Nie trzeba pól ani konstruktora.</li>
<li>Asynchroniczny wykonawca jest wyłączony w konfiguracji, więc joby czekają, aż test wykona je sam. Lekcja 5 pokazuje, jak.</li>
</ol>
<p>Ten rodzaj testu startuje w ułamku sekundy i dobrze nadaje się do sprawdzania wszystkich ścieżek modelu. Jego słabość to ręcznie utrzymywana lista beanów, która może rozjechać się z prawdziwą aplikacją.</p>
"""),
("Testy ze Spring Boot", r"""
<p>Test ze Spring Boot uruchamia całą aplikację z prawdziwymi beanami, automatycznym wdrożeniem z <code>processes/</code> i bazą H2 w pamięci. Kod, który rozmawia ze światem zewnętrznym, podmieniasz adnotacją <code>@MockitoBean</code> (w Spring Boot 4 zastąpiła ona dawne <code>@MockBean</code>). Prawdziwy delegat <code>StockService</code> zostaje, a w miejsce klienta magazynu, którego używa, wchodzi atrapa.</p>
""" + code('java', C['SPRING']) + r"""
<p>Ustawienie <code>flowable.async-executor-activate=false</code> wyłącza wykonawcę jobów, więc proces zatrzymuje się przed zadaniem asynchronicznym, a test decyduje, kiedy job wykonać. Bez tego wynik zależy od wyścigu między testem a wątkiem wykonawcy.</p>
<h4>Błąd techniczny w teście</h4>
<p>Wyjątek z kodu Java w części synchronicznej wraca do wywołującego, a transakcja jest wycofywana. Test może to sprawdzić wprost:</p>
""" + code('java', C['FAILURE']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Dane zostają między testami</b></div><p>Spring przechowuje kontekst między klasami testowymi, a z nim silnik i bazę w pamięci. Instancje uruchomione w jednym teście są widoczne w następnym. W naszym zestawie po teście timera jedna instancja zamówienia została w bazie i była widoczna w kolejnych testach:</p></aside>
""" + code('text', C['LEAK']) + r"""
<p>Są dwa sposoby, żeby testy sobie nie przeszkadzały. Pierwszy to zapytania zawężone do własnej instancji, jak w regule z pierwszej lekcji. Drugi to rozszerzenie <code>FlowableSpringExtension</code>, które dodaje do testów ze Springiem adnotację <code>@Deployment</code>. Model wdrożony w ten sposób znika po teście razem z instancjami:</p>
""" + code('java', C['EXT']) + r"""
"""),
("Podmiana kodu w modelu", r"""
<p>To, jak podmienić kod w teście, zależy od tego, jak model go wskazuje. Wyrażenia i <code>delegateExpression</code> wskazują beany, więc wystarczy podmienić bean: atrapą Mockito w teście ze Springiem albo klasą testową w pliku konfiguracji bez Springa. Atrybut <code>flowable:class</code> wskazuje klasę wprost, bez kontenera, i do niego potrzebne są narzędzia Flowable.</p>
<table>
<thead><tr><th>Jak model wskazuje kod</th><th>Jak podmienić w teście</th></tr></thead>
<tbody>
<tr><td><code>delegateExpression="${stockService}"</code></td><td>Bean o tej nazwie albo <code>@MockitoBean</code> na zależności</td></tr>
<tr><td><code>expression="${courier.book(orderId)}"</code></td><td>Tak samo: bean <code>courier</code></td></tr>
<tr><td><code>class="demo.SendInvoice"</code></td><td><code>@NoOpServiceTasks</code> albo <code>@MockServiceTask</code></td></tr>
<tr><td>Zewnętrzny worker</td><td>Nic do podmiany: test sam kończy job przez API</td></tr>
</tbody>
</table>
<p>Adnotacja <code>@NoOpServiceTasks</code> zamienia wskazane zadania serwisowe na puste. Pomocnik testu liczy, ile razy takie zadanie się wykonało, więc test sprawdza, że proces do niego doszedł:</p>
""" + code('java', C['NOOP']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Atrapę trzeba ustawić przed wdrożeniem</b></div><p>Silnik zamienia zadania na obiekty wykonawcze w chwili wdrożenia i trzyma je w pamięci podręcznej. Wywołanie tej samej podmiany z kodu, już po wdrożeniu przez <code>@Deployment</code>, nic nie dało i wykonała się prawdziwa klasa:</p></aside>
""" + code('text', C['NOOP_LATE']) + r"""
<p>Wniosek dla modelowania jest prosty: wyrażenia i <code>delegateExpression</code> są nie tylko wygodniejsze w Springu, ale też dużo łatwiejsze w testach. Atrybut <code>flowable:class</code> warto zostawić dla klas bez zależności, których nie trzeba podmieniać.</p>
"""),
("Czas i joby w testach", r"""
<p>Proces zamówienia ma dwa miejsca, na które test musi poczekać: zadanie asynchroniczne „Book courier” i timer 48 godzin. Nie ma sensu czekać naprawdę. Są dwie strategie, a każda ma swoje miejsce.</p>
<h4>Wykonawca wyłączony, joby ręcznie</h4>
<p>Przy wyłączonym wykonawcy test znajduje job i wykonuje go metodą <code>executeJob</code>, jak w lekcji 3. Timer najpierw przenosi się do jobów gotowych do wykonania, bez czekania na jego termin:</p>
""" + code('java', C['TIMER_MOVE']) + r"""
<p>To podejście jest szybkie i deterministyczne. Nie sprawdza jednak, czy termin timera jest właściwy, dlatego warto dodać asercję na <code>getDuedate()</code>. W teście termin wypadł około 48 godzin od chwili startu.</p>
<h4>Wykonawca włączony, zegar przestawiony</h4>
<p>Druga strategia zostawia wykonawcę włączonego i przestawia zegar silnika. Timer staje się wtedy wymagalny, a wykonawca wykonuje go sam, tak jak w produkcji. Pomocnik <code>JobTestHelper</code> czeka, aż w bazie nie będzie już nic do zrobienia.</p>
""" + code('java', C['CLOCK']) + code('text', C['CLOCK_LOG']) + r"""
<ol>
<li>Wykonawca szuka wymagalnych timerów co 10 sekund, więc z domyślnymi ustawieniami każdy test z timerem trwał prawie 10 sekund. Ustawienie <code>default-timer-job-acquire-wait-time</code> skróciło to do ułamka sekundy.</li>
<li>Zegar silnika jest wspólny dla całego kontekstu. Przywróć go po teście, inaczej następne testy będą żyły dwie doby w przyszłości.</li>
<li>Pomocnik ma limit czasu. Gdy job ciągle się nie udaje i jest ponawiany, test kończy się błędem po upływie limitu, a nie wisi w nieskończoność.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Ręczne joby do logiki, wykonawca do integracji</b></div><p>Większość testów ścieżek pisz z wyłączonym wykonawcą i ręcznym wykonaniem jobów. Kilka testów z włączonym wykonawcą i przestawionym zegarem sprawdzi, że całość działa tak jak w produkcji: wątki, transakcje, ponowienia.</p></aside>
"""),
("Testy spraw, decyzji i zdarzeń", r"""
<p>Silniki spraw i decyzji mają swoje odpowiedniki <code>@FlowableTest</code> (<code>@FlowableCmmnTest</code> i <code>@CmmnDeployment</code>, <code>@FlowableDmnTest</code> i <code>@DmnDeployment</code>), ale w aplikacji Spring Boot najprościej testować je tak samo jak procesy: przez serwisy z kontekstu.</p>
<h4>Sprawa CMMN</h4>
<p>W sprawie liczy się stan elementów planu, a nie pozycja tokenu. Test reklamacji z modułu 9 sprawdza stany po każdym kroku. Element zakończony znika z zapytania o bieżące elementy, chyba że dodasz <code>includeEnded()</code>:</p>
""" + code('java', C['CMMN_TEST']) + r"""
<h4>Decyzja DMN</h4>
<p>Test tabeli decyzyjnej pokazaliśmy w module 11. Warto go tu przypomnieć z jednego powodu: <code>execute()</code> przy błędzie w komórce zwraca pustą listę, więc test musi sprawdzać <code>isFailed()</code> w śladzie audytu. W naszym zestawie decyzja dla Polski i 3 kg zwróciła paczkomat i koszt 12.0, bez błędu. Najwygodniej pisać takie testy jako testy sparametryzowane, wiersz na przypadek.</p>
<h4>Proces czekający na zdarzenie</h4>
<p>Proces z modułu 12 czekał na płatność z Kafki. W teście nie potrzebujesz brokera. Kanał przychodzący może używać dowolnego adaptera wskazanego wyrażeniem, więc test rejestruje własny adapter, przez który sam wysyła wiadomości:</p>
""" + code('java', C['ADAPTER']) + code('java', C['EVENT_TEST']) + r"""
<p>Przez adapter przechodzi cała ścieżka rejestru zdarzeń: odczyt JSON, rozpoznanie zdarzenia po polu <code>type</code>, korelacja i przepisanie pól do zmiennych. Płatność za inne zamówienie została pominięta, a właściwa przesunęła proces dalej. Nie sprawdzasz w ten sposób samej konfiguracji Kafki, więc jeden test z Testcontainers dla kanału produkcyjnego nadal ma sens.</p>
"""),
],
quiz=[
("Których wersji JUnit używa się z Flowable 8.0?", ["JUnit 3, 4 i 5", "Tylko JUnit 4", "Tylko JUnit 5", "Żadnej, Flowable ma własny runner"], 2, "Klasy dla JUnit 3 i 4 usunięto w wersji 8.0."),
("Jak w teście bez Springa podmienić bean używany w ${stockService}?", ["Właściwością beans w konfiguracji", "Definicją beana o tej nazwie w flowable.cfg.xml", "Adnotacją @MockitoBean", "Nie da się"], 1, "Silnik z pliku XML widzi wszystkie beany z pliku; mapa beans nie zadziałała."),
("Co robi @Deployment po zakończeniu testu?", ["Nic", "Usuwa wdrożenie razem z instancjami", "Zawiesza definicję", "Tworzy nową wersję"], 1, "Test bez adnotacji widział zero definicji."),
("Dlaczego w testach ze Springiem warto wyłączyć wykonawcę jobów?", ["Bo jest wolny", "Żeby test sam decydował, kiedy wykonać job, bez wyścigu z wątkiem wykonawcy", "Bo bez tego timery nie działają", "Bo zabrania tego Spring"], 1, "Wyłączony wykonawca czyni test deterministycznym."),
("Co się stało, gdy podmianę zadania na puste dodano w kodzie po wdrożeniu?", ["Zadziałała", "Nic, wykonała się prawdziwa klasa", "Proces się zawiesił", "Wdrożenie się powtórzyło"], 1, "Zachowanie zadań powstaje przy wdrożeniu, więc atrapa musi być ustawiona wcześniej."),
("Dlaczego test z timerem i włączonym wykonawcą trwał prawie 10 sekund?", ["Bo H2 jest wolne", "Bo wykonawca szuka wymagalnych timerów co 10 sekund", "Bo timer ma 10 sekund opóźnienia", "Bo Spring startuje 10 sekund"], 1, "default-timer-job-acquire-wait-time=200ms skróciło test do ułamka sekundy."),
("Jak przetestować proces czekający na zdarzenie z Kafki bez brokera?", ["Nie da się", "Kanałem z własnym adapterem testowym, który wywołuje eventReceived", "Przez runtimeService.trigger", "Ustawiając zmienną paidAmount"], 1, "Przez adapter przechodzi cała ścieżka: JSON, rozpoznanie, korelacja, zmienne."),
],
)
