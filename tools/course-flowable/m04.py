import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm04_code.py'))
code = C['code']

M = dict(
n=4, t="Elementy BPMN i rozszerzenia flowable:", short="Elementy i rozszerzenia", track="BPMN w Flowable",
intro="Jak Flowable wykonuje zadania serwisowe, jak przekazać im parametry, jakie gotowe typy zadań daje silnik (HTTP, skrypt, shell, e-mail i inne) oraz które elementy BPMN obsługuje, a których nie. Każdy przykład z tego modułu został uruchomiony na Flowable 8.0.0.",
lessons=[
("Zadanie serwisowe na trzy sposoby", r"""
<p>Zadanie serwisowe to miejsce, w którym proces wywołuje kod. Flowable pozwala wskazać ten kod na trzy sposoby, a każdy ma inne właściwości. Wszystkie trzy to atrybuty z przestrzeni nazw <code>flowable:</code> na elemencie <code>serviceTask</code>:</p>
""" + code('xml', C['SVC_XML']) + r"""
<table>
<thead><tr><th>Atrybut</th><th>Co wskazuje</th><th>Kiedy pasuje</th></tr></thead>
<tbody>
<tr><td><code>flowable:class</code></td><td>Pełną nazwę klasy implementującej <code>JavaDelegate</code>; silnik sam tworzy jej obiekt</td><td>Proste delegaty bez zależności, aplikacje bez Springa</td></tr>
<tr><td><code>flowable:expression</code></td><td>Wyrażenie, zwykle wywołanie metody beana; wynik można zapisać do zmiennej przez <code>flowable:resultVariable</code></td><td>Wywołanie istniejącej usługi, która nie zna Flowable</td></tr>
<tr><td><code>flowable:delegateExpression</code></td><td>Wyrażenie, które zwraca obiekt <code>JavaDelegate</code>, najczęściej bean Springa</td><td>Delegaty z wstrzykniętymi zależnościami; najczęstszy wybór w Spring Boot</td></tr>
</tbody>
</table>
<p>Kod po stronie Javy wygląda tak:</p>
""" + code('java', C['SVC_JAVA']) + r"""
<p>Po wykonaniu tych trzech zadań dla zamówienia z <code>amount=21</code> proces ma zmienne <code>inStock=true</code>, <code>price=42</code> i <code>notified=true</code>. Wariant z <code>expression</code> jest najmniej inwazyjny: klasa <code>Pricing</code> nie wie nic o procesach, a silnik sam przekazuje argument i zapisuje wynik. Warianty z delegatem dają dostęp do całego wykonania, czyli do zmiennych, identyfikatorów i bieżącego elementu.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Jeden obiekt na zadanie, nie na instancję</b></div><p>Przy <code>flowable:class</code> silnik tworzy jeden obiekt klasy dla danego zadania w definicji i używa go dla wszystkich instancji, także równolegle. Bean Springa wskazany przez <code>delegateExpression</code> jest domyślnie singletonem. W obu przypadkach delegat nie może trzymać stanu w polach: wszystko, co dotyczy jednej instancji, czytaj ze zmiennych i zapisuj do zmiennych.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Te same trzy atrybuty</b></div><p>Camunda 7 ma dokładnie te same trzy sposoby, tylko z prefiksem <code>camunda:</code>. Przy przenoszeniu modeli zmiana prefiksu wystarcza w większości zadań serwisowych, ale interfejsy Javy różnią się pakietem: <code>org.flowable.engine.delegate.JavaDelegate</code> zamiast <code>org.camunda.bpm.engine.delegate.JavaDelegate</code>.</p></aside>
"""),
("Pola: parametry zadania w modelu", r"""
<p>Często ten sam delegat ma działać trochę inaczej w różnych miejscach procesu: raz wysłać przypomnienie mailem, raz SMS-em. Zamiast pisać dwie klasy, przekazuje się parametr w modelu. Flowable nazywa takie parametry <strong>polami</strong> i zapisuje je jako elementy <code>flowable:field</code>:</p>
""" + code('xml', C['FIELD_XML']) + r"""
<p>Pole może mieć stałą wartość (<code>stringValue</code>) albo wyrażenie (<code>expression</code>), które silnik oblicza przy każdym wykonaniu. Po stronie Javy pola trafiają do pól klasy o tych samych nazwach, przez setter albo bezpośrednio:</p>
""" + code('java', C['FIELD_JAVA']) + r"""
<p>Typem pola jest <code>org.flowable.common.engine.api.delegate.Expression</code>, a nie <code>String</code>. Dzięki temu ten sam kod obsłuży stałą i wyrażenie: <code>getValue(execution)</code> zwraca tekst albo wynik wyrażenia obliczony dla bieżącej instancji.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Pola a beany Springa</b></div><p>Silnik wstrzykuje pola w obiekt delegata. Przy <code>flowable:class</code> każde zadanie w modelu ma swój obiekt, więc to bezpieczne. Przy <code>delegateExpression</code> wskazującym singleton dwa zadania z różnymi wartościami pól nadpisywałyby sobie wzajemnie pola tego samego beana. W takim przypadku zamiast pól lepiej przekazać parametr przez zmienną albo argument metody w <code>flowable:expression</code>.</p></aside>
"""),
("Zadanie HTTP", r"""
<p>Wywołanie usługi REST to najczęstsza integracja w procesach. Flowable ma do tego gotowy typ zadania, który nie wymaga pisania kodu: <code>serviceTask</code> z atrybutem <code>flowable:type="http"</code>. Jego zachowanie opisują pola:</p>
""" + code('xml', C['HTTP_XML']) + r"""
<p>Zadanie HTTP jest w osobnym artefakcie, którego starter procesów nie dołącza. Bez niego model wdroży się poprawnie, ale wykonanie zadania się nie uda, więc dodaj zależność:</p>
""" + code('xml', C['HTTP_DEP']) + r"""
<p>Najważniejsze pola i to, co zostawiają w procesie:</p>
<table>
<thead><tr><th>Pole</th><th>Znaczenie</th></tr></thead>
<tbody>
<tr><td><code>requestMethod</code>, <code>requestUrl</code></td><td>Metoda i adres; adres może być wyrażeniem ze zmiennymi</td></tr>
<tr><td><code>requestHeaders</code>, <code>requestBody</code></td><td>Nagłówki (po jednym w linii) i treść żądania</td></tr>
<tr><td><code>responseVariableName</code></td><td>Zmienna, do której trafia treść odpowiedzi</td></tr>
<tr><td><code>saveResponseVariableAsJson</code></td><td>Zapisuje odpowiedź jako obiekt JSON zamiast tekstu, więc w wyrażeniach można sięgać do jej pól</td></tr>
<tr><td><code>saveResponseParameters</code></td><td>Zapisuje też status, nagłówki i powód: <code>httpResponseStatusCode</code>, <code>httpResponseHeaders</code>, <code>httpResponseReason</code></td></tr>
<tr><td><code>failStatusCodes</code>, <code>handleStatusCodes</code></td><td>Które statusy kończą zadanie wyjątkiem, a które zamieniają się w błąd BPMN do obsłużenia w modelu</td></tr>
<tr><td><code>ignoreException</code></td><td>Czy błąd połączenia ma przerwać zadanie, czy zostać zignorowany</td></tr>
</tbody>
</table>
<p>W naszym przykładzie usługa zwraca <code>{"sku":"A-1","qty":7}</code>, a po zadaniu proces ma zmienną <code>stockResponse</code> z tym obiektem oraz <code>httpResponseStatusCode=200</code>. Następna bramka może więc sprawdzić warunek <code>${stockResponse.qty &gt; 0}</code> bez żadnego kodu Javy.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Zadanie HTTP najlepiej działa asynchronicznie</b></div><p>Domyślnie zadanie HTTP wykonuje się w tej samej transakcji co poprzednie kroki, więc wolna albo niedostępna usługa wstrzymuje cały proces i może wycofać jego postęp. Oznaczenie zadania jako asynchronicznego (moduł 8) daje osobną transakcję i automatyczne ponowienia.</p></aside>
"""),
("Skrypt, shell i e-mail", r"""
<p>Trzy kolejne typy zadań przydają się rzadziej, ale warto wiedzieć, że istnieją i jakie mają ograniczenia:</p>
""" + code('xml', C['SCRIPT_XML']) + r"""
<p><strong>Zadanie skryptowe</strong> (<code>scriptTask</code>) wykonuje kod w języku obsługiwanym przez mechanizm JSR-223. Zmienne procesu są widoczne w skrypcie pod swoimi nazwami, a obiekt <code>execution</code> pozwala zapisać nowe. Java 21 nie ma już wbudowanego silnika JavaScript, więc język trzeba dołączyć samemu: dla Groovy wystarczy zależność <code>org.apache.groovy:groovy-jsr223</code>, której wersją zarządza Spring Boot.</p>
<p><strong>Zadanie shell</strong> (<code>flowable:type="shell"</code>) uruchamia polecenie systemu operacyjnego z argumentami <code>arg1</code>, <code>arg2</code> i tak dalej, a wynik może zapisać do zmiennej. Pamiętaj, że wynik zawiera znak końca linii, a samo zadanie wykonuje się na maszynie, na której działa silnik.</p>
<p><strong>Zadanie e-mail</strong> (<code>flowable:type="mail"</code>) wysyła wiadomość przez serwer SMTP ustawiony we właściwościach <code>flowable.mail.server.*</code> (domyślnie <code>localhost:1025</code>). Pola <code>to</code>, <code>subject</code>, <code>text</code> i <code>html</code> mogą zawierać wyrażenia.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Logika w kodzie, nie w modelu</b></div><p>Skrypty w modelu kuszą, bo zmianę widać od razu na diagramie. Po roku okazuje się jednak, że logika biznesowa jest rozproszona po kilkudziesięciu plikach BPMN, bez testów jednostkowych i bez podpowiedzi w IDE. Dobra zasada: skrypt tylko do prostych przekształceń danych, wszystko inne w delegatach albo beanach.</p></aside>
"""),
("Inne typy zadań", r"""
<p>Atrybut <code>flowable:type</code> na zadaniu serwisowym obsługuje jeszcze kilka wartości. Każda z nich ma swój moduł w kursie, więc tutaj tylko krótki przegląd, żeby wiedzieć, czego szukać:</p>
<table>
<thead><tr><th>Wartość <code>flowable:type</code></th><th>Co robi</th><th>Więcej w</th></tr></thead>
<tbody>
<tr><td><code>external-worker</code></td><td>Tworzy zadanie dla zewnętrznego workera, który pobiera je przez REST według tematu (<code>flowable:topic</code>)</td><td>Moduł 13</td></tr>
<tr><td><code>send-event</code></td><td>Wysyła zdarzenie przez Event Registry, na przykład na temat w Kafce</td><td>Moduł 12</td></tr>
<tr><td><code>dmn</code></td><td>Wywołuje tabelę decyzyjną i zapisuje wynik do zmiennych</td><td>Moduł 11</td></tr>
<tr><td><code>case</code></td><td>Uruchamia sprawę CMMN z procesu</td><td>Moduł 10</td></tr>
<tr><td><code>http</code>, <code>mail</code>, <code>shell</code></td><td>Opisane w poprzednich lekcjach</td><td>Ten moduł</td></tr>
<tr><td><code>camel</code></td><td>Przekazuje wykonanie do trasy Apache Camel; wymaga osobnej integracji</td><td>Poza zakresem kursu</td></tr>
</tbody>
</table>
<p>W modelach Flowable spotkasz też <code>businessRuleTask</code> i <code>sendTask</code>. Pierwszy to inna forma wywołania decyzji DMN. Drugi w Flowable musi mieć określony typ (na przykład <code>mail</code> albo <code>camel</code>); goły <code>sendTask</code> bez typu zostanie odrzucony przy wdrożeniu.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Konektory kontra typy zadań</b></div><p>W Camundzie 7 zadania HTTP i e-mail robiło się przez rozszerzenie Connect (<code>camunda:connector</code>), a zewnętrzne zadania przez <code>camunda:type="external"</code>. Flowable ma te mechanizmy wbudowane jako typy zadania serwisowego, każdy z własnym zestawem pól.</p></aside>
"""),
("Co Flowable obsługuje z BPMN", r"""
<p>Flowable wykonuje zdecydowaną większość elementów BPMN 2.0, które są potrzebne w praktyce. Kilka elementów obsługuje jednak inaczej, niż można by się spodziewać, a kilku nie obsługuje wcale. Poniższa tabela powstała z wdrożenia małych modeli na Flowable 8.0.0 i sprawdzenia, co się z nimi stało:</p>
<table>
<thead><tr><th>Element</th><th>Zachowanie w Flowable 8.0</th></tr></thead>
<tbody>
<tr><td>Zadania: użytkownika, serwisowe, skryptowe, ręczne, odbioru, reguł biznesowych; call activity</td><td>Obsługiwane</td></tr>
<tr><td>Podprocesy: osadzony, zdarzeniowy, transakcja, ad hoc</td><td>Obsługiwane</td></tr>
<tr><td>Bramki: wykluczająca, równoległa, inkluzywna, zdarzeniowa</td><td>Obsługiwane</td></tr>
<tr><td>Zdarzenia: timer, wiadomość (oczekiwanie), sygnał, błąd, eskalacja, kompensacja, warunkowe, anulowanie, zakończenie wszystkiego</td><td>Obsługiwane</td></tr>
<tr><td>Zwykłe zadanie (<code>task</code>) bez typu</td><td>Wykonywane jak zadanie ręczne: token przechodzi dalej bez zatrzymania</td></tr>
<tr><td>Zadanie serwisowe bez implementacji, <code>sendTask</code> bez typu</td><td>Odrzucane przy wdrożeniu</td></tr>
<tr><td>Pośrednie zdarzenie rzucające wiadomość</td><td>Odrzucane przy wdrożeniu</td></tr>
<tr><td>Zdarzenie końcowe z wiadomością</td><td>Wdraża się, ale działa jak zwykłe zdarzenie końcowe i niczego nie wysyła</td></tr>
<tr><td>Zdarzenia łączące (link)</td><td>Nieobsługiwane, odrzucane przy wdrożeniu</td></tr>
<tr><td>Bramka złożona (complex)</td><td>Wdraża się, ale silnik wykonuje ją jak bramkę wykluczającą</td></tr>
<tr><td>Choreografie i konwersacje</td><td>Nieobsługiwane jako elementy wykonywalne</td></tr>
</tbody>
</table>
<p>Dwa wiersze zasługują na szczególną uwagę, bo nie dają błędu. Zdarzenie końcowe z wiadomością i bramka złożona przechodzą przez wdrożenie, więc model wygląda na poprawny, a dopiero zachowanie w działaniu odbiega od tego, co sugeruje diagram. Do wysyłania wiadomości na zewnątrz używa się w Flowable zadania serwisowego albo zadania <code>send-event</code>, a warunki łączenia ścieżek modeluje się bramką inkluzywną.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Flowable dokłada też własne elementy</b></div><p>Oprócz standardu Flowable ma rozszerzenia, których nie ma w BPMN: zdarzenia nasłuchujące zmiany zmiennej (variable listener), zdarzenia z Event Registry, zadanie zewnętrznego workera czy zadanie uruchamiające sprawę CMMN. Pliki z tymi elementami są poprawnym XML BPMN, ale inne silniki ich nie wykonają.</p></aside>
"""),
],
quiz=[
("Który atrybut pozwala wywołać metodę beana i zapisać jej wynik do zmiennej?", ["flowable:class", "flowable:expression z flowable:resultVariable", "flowable:delegateExpression", "flowable:field"], 1, "flowable:expression oblicza wyrażenie, na przykład wywołanie metody, a resultVariable zapisuje wynik."),
("Ile obiektów klasy tworzy silnik dla zadania z flowable:class?", ["Jeden na każdą instancję procesu", "Jeden dla danego zadania w definicji, wspólny dla wszystkich instancji", "Jeden na każde wykonanie zadania", "Żadnego, klasa musi być beanem"], 1, "Obiekt jest współdzielony, dlatego delegat nie może trzymać stanu instancji w polach."),
("Jakiego typu jest pole delegata, do którego silnik wstrzykuje flowable:field?", ["String", "Object", "Expression", "Map"], 2, "Expression obsługuje zarówno stałą, jak i wyrażenie obliczane przez getValue(execution)."),
("Czego potrzeba, żeby zadanie flowable:type=\"http\" działało w aplikacji ze starterem procesów?", ["Niczego, jest w starterze", "Zależności flowable-http", "Serwera flowable-rest", "Licencji komercyjnej"], 1, "Zadanie HTTP jest w osobnym artefakcie flowable-http."),
("Co robi pole saveResponseParameters w zadaniu HTTP?", ["Zapisuje parametry żądania", "Zapisuje status, nagłówki i powód odpowiedzi do zmiennych", "Włącza ponowienia", "Zapisuje odpowiedź do pliku"], 1, "Powstają zmienne takie jak httpResponseStatusCode i httpResponseHeaders."),
("Jak Flowable 8.0 wykonuje bramkę złożoną (complexGateway)?", ["Zgodnie ze specyfikacją", "Jak bramkę wykluczającą", "Odrzuca ją przy wdrożeniu", "Jak bramkę równoległą"], 1, "Model się wdraża, ale silnik traktuje bramkę złożoną jak wykluczającą, co łatwo przeoczyć."),
("Co dzieje się ze zdarzeniem końcowym z definicją wiadomości?", ["Wysyła wiadomość przez Event Registry", "Model jest odrzucany", "Działa jak zwykłe zdarzenie końcowe i niczego nie wysyła", "Tworzy job do wysłania wiadomości"], 2, "Wysyłkę trzeba zamodelować zadaniem serwisowym albo send-event."),
],
)
