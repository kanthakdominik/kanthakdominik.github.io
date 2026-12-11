import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm12_code.py'))
code = C['code']

M = dict(
n=12, t="Event Registry", short="Zdarzenia", track="Integracje",
intro="Rejestr zdarzeń Flowable łączy procesy i sprawy z brokerami wiadomości. Moduł pokazuje definicje zdarzeń i kanałów, start procesu z wiadomości na Kafce, oczekiwanie na zdarzenie z korelacją, wysyłanie zdarzeń i pułapki, które wyszły w testach na prawdziwym brokerze: brakujący ObjectMapper, duplikaty instancji i wiadomości wysłane przed wycofaniem transakcji.",
lessons=[
("Po co rejestr zdarzeń", r"""
<p>Zdarzenia komunikatu z BPMN, poznane w module 8, mają jedną wadę: silnik nie wie, skąd przychodzi wiadomość. Ktoś musi ją odebrać z kolejki, znaleźć właściwą instancję i wywołać <code>messageEventReceived</code>. Ten kod klejący pisze się w każdym projekcie od nowa i zwykle jest w nim kilka błędów. Rejestr zdarzeń (Event Registry) przenosi tę pracę do silnika. Opisujesz w plikach JSON, jak wygląda zdarzenie i którym kanałem przychodzi, a silnik sam słucha kanału, rozpoznaje zdarzenie, wyciąga z niego dane i dopasowuje je do czekających instancji.</p>
<table>
<thead><tr><th></th><th>Komunikat BPMN</th><th>Rejestr zdarzeń</th></tr></thead>
<tbody>
<tr><td>Kto odbiera wiadomość z brokera</td><td>Twój kod</td><td>Silnik, przez kanał</td></tr>
<tr><td>Kto szuka instancji</td><td>Twój kod (zapytanie o subskrypcję)</td><td>Silnik, przez parametry korelacji</td></tr>
<tr><td>Opis danych</td><td>Brak, zmienne przekazujesz ręcznie</td><td>Definicja zdarzenia z polami i typami</td></tr>
<tr><td>Transporty</td><td>Dowolne, bo wszystko robisz sam</td><td>Kafka, JMS, RabbitMQ</td></tr>
<tr><td>Wysyłanie</td><td>Własne zadanie serwisowe</td><td>Zadanie typu <code>send-event</code></td></tr>
</tbody>
</table>
<p>Rejestr działa w procesach BPMN i w sprawach CMMN. Pełny starter <code>flowable-spring-boot-starter</code> zawiera go od razu. Do tego potrzebny jest klient wybranego brokera, w naszym przykładzie Kafka:</p>
""" + code('xml', C['POM']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Brakujący ObjectMapper</b></div><p>Pierwsze uruchomienie aplikacji bez <code>spring-boot-starter-jackson</code> kończy się błędem kontekstu Springa. Flowable 8 korzysta z Jacksona 3 (pakiet <code>tools.jackson</code>) i oczekuje gotowego beana <code>ObjectMapper</code>. W Spring Boot 4 autokonfiguracja Jacksona została wydzielona do osobnego startera, więc sam starter Kafki go nie dostarcza. Komunikat jest długi, ale jego koniec mówi wszystko:</p></aside>
""" + code('text', C['NO_MAPPER']) + r"""
<p>Dwa słowa, które będą wracać w całym module. <strong>Zdarzenie</strong> (event) to opis treści: klucz, pola z typami i informacja, które pola służą do korelacji. <strong>Kanał</strong> (channel) to opis drogi: typ transportu, kierunek, temat lub kolejka, sposób odczytu treści i sposób rozpoznania, jakie zdarzenie przyszło. Jeden kanał może przenosić kilka rodzajów zdarzeń, a jedno zdarzenie może przychodzić kilkoma kanałami.</p>
"""),
("Definicje zdarzeń i kanałów", r"""
<p>Silnik wczytuje definicje z katalogu <code>eventregistry/</code> w zasobach aplikacji (ustawienie <code>flowable.eventregistry.resource-location</code>, domyślnie <code>classpath*:/eventregistry/</code>). Pliki z rozszerzeniem <code>.event</code> opisują zdarzenia, a pliki <code>.channel</code> kanały. W przykładzie z tego modułu jest ich sześć:</p>
""" + code('text', C['FILES']) + r"""
<h4>Zdarzenie</h4>
<p>Definicja zdarzenia ma klucz, którego używają modele procesów, listę pól treści (<code>payload</code>) i listę parametrów korelacji. Parametr korelacji to pole, po którym silnik dopasowuje zdarzenie do czekającej instancji. Tutaj płatność wskazuje zamówienie przez <code>orderId</code>:</p>
""" + code('json', C['EVENT_PAID']) + r"""
<h4>Kanał przychodzący</h4>
<p>Kanał mówi, skąd czytać i jak rozpoznać zdarzenie. Temat <code>payments</code> przenosi wiadomości w JSON, a rodzaj zdarzenia jest zapisany w polu <code>type</code> każdej wiadomości:</p>
""" + code('json', C['CHANNEL_IN']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>channelType i type łatwo zamienić</b></div><p>Pole <code>channelType</code> to kierunek (<code>inbound</code> albo <code>outbound</code>), a pole <code>type</code> to transport (<code>kafka</code>, <code>jms</code>, <code>rabbit</code>). Po zamianie wartości aplikacja nie wstaje, a komunikat brzmi myląco, bo mówi o „typie kanału”, który nie jest obsługiwany:</p></aside>
""" + code('text', C['CHANNEL_SWAP']) + r"""
<p>Rozpoznanie zdarzenia (<code>channelEventKeyDetection</code>) ma kilka wariantów. Wybierasz ten, który pasuje do formatu wiadomości od nadawcy:</p>
<table>
<thead><tr><th>Wariant</th><th>Kiedy go użyć</th></tr></thead>
<tbody>
<tr><td><code>fixedValue</code></td><td>Temat przenosi tylko jeden rodzaj zdarzenia, na przykład <code>orders</code> zawsze niesie <code>orderPlaced</code>.</td></tr>
<tr><td><code>jsonField</code></td><td>Rodzaj zdarzenia jest w polu najwyższego poziomu wiadomości JSON.</td></tr>
<tr><td><code>jsonPointerExpression</code></td><td>Rodzaj jest głębiej w strukturze, na przykład <code>/meta/type</code>.</td></tr>
<tr><td><code>xmlXPathExpression</code></td><td>Wiadomości są w XML.</td></tr>
<tr><td><code>delegateExpression</code></td><td>Reguła jest bardziej złożona i piszesz ją w Javie jako bean.</td></tr>
</tbody>
</table>
<p>Każdy kanał Kafki dostaje własnego konsumenta w grupie o nazwie <code>org.flowable.eventregistry.kafka.ChannelKafkaListenerEndpointContainer#&lt;klucz kanału&gt;</code>, chyba że podasz w kanale pole <code>groupId</code>. Ma to znaczenie przy kilku węzłach aplikacji: wszystkie węzły z tą samą definicją kanału należą do jednej grupy, więc każdą wiadomość odbiera tylko jeden z nich. W definicji kanału można też ustawić między innymi <code>topicPattern</code> zamiast listy tematów i <code>concurrency</code>, czyli liczbę wątków konsumenta.</p>
"""),
("Start procesu ze zdarzenia", r"""
<p>Zdarzenie startowe z rozszerzeniem <code>flowable:eventType</code> tworzy instancję procesu dla każdego pasującego zdarzenia. Parametry <code>eventOutParameter</code> przepisują pola treści do zmiennych procesu. Element <code>channelKey</code> zawęża start do jednego kanału:</p>
""" + code('xml', C['START']) + r"""
<p>Po wdrożeniu nie trzeba nic wywoływać. Wiadomość <code>{"orderId":"ORD-12","customer":"ACME","total":99.5}</code> wysłana na temat <code>orders</code> uruchomiła w teście instancję procesu w ciągu sekundy, ze zmiennymi <code>orderId</code>, <code>customer</code> i <code>total</code>.</p>
<h4>Duplikaty</h4>
<p>Brokery wiadomości gwarantują zwykle dostarczenie „co najmniej raz”. Ta sama wiadomość może przyjść dwa razy, na przykład gdy producent ponowi wysyłkę po utracie potwierdzenia. Bez dodatkowej konfiguracji każda kopia uruchamia osobny proces, więc klient dostaje dwie paczki. Flowable ma na to ustawienie <code>startEventCorrelationConfiguration</code> z wartością <code>storeAsUniqueReferenceId</code>. Silnik liczy wtedy z parametrów korelacji zdarzenia identyfikator referencyjny, zapisuje go w instancji i nie uruchamia drugiej instancji z tym samym identyfikatorem. Warunek: definicja zdarzenia startowego musi mieć parametr korelacji.</p>
""" + code('text', C['UNIQUE']) + r"""
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Duplikat wykrywa się po treści, nie po wiadomości</b></div><p>Silnik nie pamięta, które wiadomości z Kafki już przeczytał. Porównuje wartość <code>orderId</code>. Dwie różne wiadomości o tym samym zamówieniu też dadzą jedną instancję, a ponowione zamówienie z nowym numerem da drugą. Dobierz parametr korelacji tak, żeby rzeczywiście identyfikował sprawę biznesową.</p></aside>
"""),
("Oczekiwanie na zdarzenie i korelacja", r"""
<p>Proces zamówienia czeka na płatność. Pośrednie zdarzenie przechwytujące z typem zdarzenia działa jak zdarzenie komunikatu, ale korelację robi silnik. Parametr <code>eventCorrelationParameter</code> mówi: przyjmij tylko takie <code>orderPaid</code>, w którym pole <code>orderId</code> ma wartość mojej zmiennej <code>orderId</code>.</p>
""" + code('xml', C['CATCH']) + r"""
<p>Gdy instancja dociera do tego zdarzenia, silnik zapisuje subskrypcję w tabeli <code>ACT_RU_EVENT_SUBSCR</code>. Typ subskrypcji to klucz zdarzenia, a w polu konfiguracji jest skrót wartości korelacji, a nie sama wartość. Dzięki temu dopasowanie przychodzącego zdarzenia to jedno proste zapytanie, niezależnie od liczby czekających instancji. Przebieg testu z trzema wiadomościami na temacie <code>payments</code>:</p>
""" + code('text', C['FLOW_LOG']) + r"""
<ol>
<li>Płatność za inne zamówienie została odebrana i rozpoznana, ale nie pasowała do żadnej subskrypcji. Silnik ją pominął bez błędu.</li>
<li>Płatność za <code>ORD-12</code> pasowała. Instancja przeszła dalej, a kwota trafiła do zmiennej <code>paidAmount</code>.</li>
<li>Wiadomość z kluczem <code>refund</code>, dla którego nie ma definicji, skończyła się błędem w logu. Domyślna obsługa błędów Spring Kafka ponowiła ją dziesięć razy w odstępach około pół sekundy, a potem pominęła i konsument czytał dalej.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Zdarzenie bez odbiorcy znika</b></div><p>Zdarzenie, które przyjdzie, zanim instancja dotrze do zdarzenia przechwytującego, nie jest buforowane. Jeśli płatność może wyprzedzić proces, na przykład gdy przed oczekiwaniem jest zadanie asynchroniczne, rozważ podproces zdarzeniowy albo sprawę CMMN, która słucha od początku. Wiadomości z nieznanym kluczem też przepadają po ponowieniach. Jeśli są ważne, skonfiguruj w Spring Kafka temat martwych wiadomości.</p></aside>
<p>Takie samo oczekiwanie istnieje w CMMN jako <code>eventListener</code> z typem zdarzenia. Sprawa może też startować ze zdarzenia, tak jak proces w poprzedniej lekcji.</p>
"""),
("Wysyłanie zdarzeń", r"""
<p>W drugą stronę działa zadanie serwisowe typu <code>send-event</code>. Parametry <code>eventInParameter</code> budują treść zdarzenia z wyrażeń i stałych, a kanał wychodzący mówi, dokąd ją wysłać:</p>
""" + code('xml', C['SEND']) + code('json', C['CHANNEL_OUT']) + r"""
<p>W teście na temacie <code>shipping</code> pojawiła się wiadomość <code>{"orderId":"ORD-12","carrier":"DHL"}</code>. Pola trafiają do JSON pod nazwami z atrybutu <code>target</code>.</p>
<h4>Wysyłka a transakcja</h4>
<p>Wiadomość na Kafce nie jest częścią transakcji bazy danych silnika. Test pokazał to wprost: po zadaniu <code>send-event</code> stał skrypt, który rzucał wyjątek. Transakcja została wycofana, proces wrócił do stanu sprzed zadania, ale wiadomość była już na temacie. Wysyłka była w jobie asynchronicznym, więc silnik ponawiał job i za każdym razem wysyłał zdarzenie ponownie. Odbiorca dostał kilka kopii o zamówieniu, którego proces formalnie nie wysłał.</p>
<ol>
<li>Postaw granicę transakcji tuż po wysyłce: ustaw <code>flowable:async="true"</code> na następnym elemencie. Wtedy błąd dalszej części procesu nie cofa wysyłki i jej nie powtarza.</li>
<li>Nie stawiaj przed wysyłką w tej samej transakcji kroków, które często się nie udają. Gdy taki krok jest potrzebny, oddziel go granicą asynchroniczną.</li>
<li>Projektuj odbiorców jako idempotentnych. Nawet przy dobrych granicach transakcji ponowienie joba z wysyłką może wysłać zdarzenie drugi raz.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Co najmniej raz w obie strony</b></div><p>Rejestr zdarzeń nie daje dostarczenia „dokładnie raz” ani na wejściu, ani na wyjściu. Na wejściu chroni cię <code>storeAsUniqueReferenceId</code> przy starcie i subskrypcja, która znika po pierwszym dopasowaniu. Na wyjściu chroni cię tylko projekt procesu i odbiorca.</p></aside>
"""),
("Przykład z Kafką w Dockerze", r"""
<p>Cały przykład z tego modułu da się uruchomić lokalnie z jednym kontenerem. Obraz <code>apache/kafka</code> działa w trybie KRaft, bez ZooKeepera, i jako jeden węzeł wystarcza do nauki i testów:</p>
""" + code('yaml', C['COMPOSE']) + r"""
<p>Aplikacja Spring Boot potrzebuje adresu brokera. Ustawienie <code>auto-offset-reset: earliest</code> sprawia, że nowa grupa konsumentów czyta temat od początku, więc wiadomość wysłana przed startem aplikacji też zostanie przetworzona:</p>
""" + code('yaml', C['YAML']) + r"""
<ol>
<li>Uruchom brokera poleceniem <code>docker compose up -d</code>.</li>
<li>Uruchom aplikację. Silnik wczyta definicje z <code>eventregistry/</code>, utworzy konsumentów dla kanałów przychodzących i wdroży proces.</li>
<li>Wyślij zamówienie konsolowym producentem Kafki i sprawdź w REST albo w kodzie, że powstała instancja.</li>
<li>Wyślij płatność z tym samym <code>orderId</code> i obserwuj temat <code>shipping</code> konsolowym konsumentem.</li>
</ol>
<p>Brokera nie trzeba konfigurować ręcznie: tematy tworzą się automatycznie przy pierwszym użyciu. W produkcji to ustawienie zwykle jest wyłączone i tematy zakłada zespół platformy, z odpowiednią liczbą partycji i replik. Liczba partycji ogranicza sensowną wartość <code>concurrency</code> w kanale, bo jedną partycję czyta w danej chwili jeden wątek.</p>
<p>W testach automatycznych zamiast stałego kontenera można użyć Testcontainers z modułem Kafki. Moduł 15 pokazuje, jak testować procesy, w tym takie, które czekają na zdarzenia.</p>
"""),
],
quiz=[
("Co rejestr zdarzeń robi za ciebie w porównaniu z komunikatem BPMN?", ["Tylko zapisuje wiadomości w historii", "Odbiera wiadomości z brokera, rozpoznaje zdarzenie i dopasowuje je do instancji", "Zastępuje brokera wiadomości", "Tłumaczy BPMN na CMMN"], 1, "Kod klejący między kolejką a silnikiem znika."),
("Dlaczego aplikacja bez spring-boot-starter-jackson nie wstała?", ["Brak sterownika bazy", "Brak beana ObjectMapper z Jacksona 3", "Brak tematu na Kafce", "Zła wersja Javy"], 1, "Spring Boot 4 wydzielił autokonfigurację Jacksona do osobnego startera."),
("Co oznacza pole channelType w definicji kanału?", ["Transport, na przykład kafka", "Kierunek: inbound albo outbound", "Format treści", "Nazwę tematu"], 1, "Transport to pole type; zamiana daje błąd o nieobsługiwanym typie kanału."),
("Który wariant rozpoznania zdarzenia pasuje do tematu, na którym są tylko zamówienia?", ["jsonField", "fixedValue", "xmlXPathExpression", "delegateExpression"], 1, "Stała wartość nie wymaga czytania treści."),
("Co daje storeAsUniqueReferenceId na zdarzeniu startowym?", ["Szybszy start", "Jedną instancję dla zdarzeń z tymi samymi wartościami korelacji", "Zapis wiadomości w tabeli", "Dokładnie jedno dostarczenie z Kafki"], 1, "Silnik porównuje identyfikator wyliczony z parametrów korelacji, nie samą wiadomość."),
("Co stało się z płatnością dla zamówienia, na które nikt nie czekał?", ["Błąd i ponowienia", "Została pominięta bez błędu", "Utworzyła nowy proces", "Czeka w buforze"], 1, "Rozpoznane zdarzenie bez pasującej subskrypcji jest pomijane."),
("Co zobaczył test, gdy po wysyłce zdarzenia transakcja została wycofana?", ["Wiadomość zniknęła z tematu", "Wiadomość została, a ponowienia joba wysłały kolejne kopie", "Silnik zablokował proces", "Nic nie zostało wysłane"], 1, "Wysyłka nie jest częścią transakcji bazy; pomaga granica asynchroniczna po wysyłce i idempotentni odbiorcy."),
],
)
