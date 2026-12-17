import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm10_code.py'))
code = C['code']

M = dict(
n=10, t="Zdarzenia i Kafka", short="Zdarzenia i Kafka", track="Modelowanie i wykonanie",
intro="Procesy w usługach rzadko żyją same: zamówienie przychodzi z kolejki, płatność potwierdza inny system, a wysyłka ma dostać zdarzenie. W Apache KIE zdarzenia wiadomości BPMN zamieniają się przy budowaniu w konsumentów i producentów Kafki, a same wiadomości są w formacie CloudEvents. W tym module budujemy proces zamówienia sterowany trzema tematami Kafki. Sprawdzamy, jak wiadomość znajduje właściwą instancję, i co zrobi jedna źle sformatowana wiadomość z całym kanałem.",
lessons=[
("Start procesu wiadomością z Kafki", r"""
<p>Do obsługi wiadomości potrzebne są dwa dodatki: konektor Kafki z Quarkusa i dodatek, który łączy zdarzenia BPMN z kanałami:</p>
""" + code('xml', C['POM']) + r"""
<p>Każda wiadomość BPMN to kanał o tej samej nazwie. Kanał wskazuje temat Kafki i sposób odczytu wartości:</p>
""" + code('properties', C['PROPS']) + r"""
<p>Zdarzenie startowe wiadomości ma wyjście <code>event</code> przypisane do zmiennej procesu. Klasa danych to zwykłe POJO z pakietu aplikacji:</p>
""" + code('xml', C['START_XML']) + r"""
<p>Przy budowaniu generator utworzył osobną klasę dla każdego zdarzenia wiadomości w modelu:</p>
""" + code('text', C['GENERATED']) + r"""
""" + code('text', C['START_RUN']) + r"""
<ol>
<li><strong>Wiadomość jest zdarzeniem CloudEvents.</strong> Pola <code>specversion</code>, <code>id</code>, <code>source</code> i <code>type</code> to koperta, a dane procesu są w <code>data</code>. Co się dzieje bez koperty, pokazuje ostatnia lekcja.</li>
<li><strong>Każda wiadomość tworzy nową instancję.</strong> Klasa <code>OrderResource</code> nadal powstaje, więc instancje widać i obsługuje się je przez REST, jak w poprzednich modułach.</li>
<li><strong>Pierwsze wiadomości mogą zginąć.</strong> Dwa zamówienia wysłane, zanim konsument dostał partycję nowego tematu, nie zostały odczytane, bo domyślnie konsument zaczyna od końca tematu. Tematy warto zakładać przed startem usługi.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Konektor zamiast kodu</b></div><p>W Camundzie 8 start z Kafki daje konektor przychodzący Kafka, a w Camundzie 7 własny konsument, który woła <code>correlateMessage</code>. W Apache KIE nie piszesz konsumenta: generator tworzy go z modelu, a ty konfigurujesz tylko kanał.</p></aside>
"""),
("Wiadomość wysyłana przez proces", r"""
<p>Zdarzenie końcowe wiadomości <code>shipments</code> ma wejście <code>event</code> z obiektem zamówienia. Po zakończeniu instancji na temacie pojawiło się takie zdarzenie:</p>
""" + code('text', C['OUT']) + r"""
<table>
<thead><tr><th>Pole</th><th>Co zawiera</th></tr></thead>
<tbody>
<tr><td><code>source</code></td><td>Adres procesu w usłudze, tu <code>/process/order</code></td></tr>
<tr><td><code>type</code></td><td>Nazwa wiadomości z modelu</td></tr>
<tr><td><code>kogitoprocinstanceid</code>, <code>kogitoprocid</code>, <code>kogitoprocversion</code></td><td>Która instancja którego procesu wysłała zdarzenie</td></tr>
<tr><td><code>kogitoprocist</code></td><td>Stan instancji w chwili wysłania: <code>Active</code>, bo zdarzenie końcowe jeszcze się wykonywało</td></tr>
<tr><td><code>data</code></td><td>Obiekt zamówienia zapisany jako JSON</td></tr>
</tbody>
</table>
<p>Te same rozszerzenia przydają się w drugą stronę. System, który odpowiada na zdarzenie, może przepisać <code>kogitoprocinstanceid</code> do swojej odpowiedzi, a proces dzięki temu ją rozpozna. Jak, pokazuje następna lekcja.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Zdarzenie z procesu to kontrakt</b></div><p>Konsumenci tematu <code>shipments</code> polegają na kształcie pola <code>data</code>, czyli na klasie <code>Order</code>. Zmiana tej klasy w usłudze procesu jest zmianą kontraktu z innymi zespołami, więc wersjonuj ją tak samo jak publiczne API.</p></aside>
"""),
("Czekanie na wiadomość", r"""
<p>Po zalogowaniu zamówienia proces czeka na pośrednim zdarzeniu wiadomości <code>payments</code>. Na płatność czekały dwie instancje, A-1 i A-2, gdy przyszła płatność za A-2:</p>
""" + code('text', C['BROADCAST']) + r"""
<p>Obie instancje przyjęły tę samą płatność i obie się zakończyły. Bez dodatkowej informacji wiadomość trafia do każdej instancji, która na nią czeka. Najprostszy sposób, żeby wskazać jedną, to rozszerzenie CloudEvents <code>kogitoprocrefid</code> z identyfikatorem instancji:</p>
""" + code('text', C['PROCREF']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Wiadomość bez adresu zastosuje się do wszystkich</b></div><p>To nie jest błąd, który ktoś zauważy w testach z jedną instancją. Na produkcji jedna płatność zamyka wszystkie czekające zamówienia. Każde pośrednie zdarzenie wiadomości musi mieć sposób wskazania instancji: <code>kogitoprocrefid</code> albo korelację z następnej lekcji.</p></aside>
<p>Przy okazji wyszło ograniczenie modelu danych. Zmienna, do której zdarzenie zapisuje dane, nie może być oznaczona jako <code>internal</code>, bo wygenerowany konsument ustawia ją w modelu procesu:</p>
""" + code('text', C['INTERNAL']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Klucz korelacji jest obowiązkowy</b></div><p>W Camundzie 8 pośrednie zdarzenie wiadomości wymaga klucza korelacji, a wiadomość bez pasującej subskrypcji jest buforowana przez czas życia wiadomości. W Apache KIE klucz jest opcjonalny, wiadomość bez niego trafia do wszystkich czekających, a wiadomość bez odbiorcy przepada.</p></aside>
"""),
("Korelacja po danych biznesowych", r"""
<p>System płatności zna numer zamówienia, a nie identyfikator instancji procesu. Wtedy pasuje korelacja z BPMN: właściwość, która w każdej wiadomości leży w innym miejscu, klucz z tych właściwości i subskrypcja procesu, która mówi, gdzie ta wartość leży w danych instancji:</p>
""" + code('xml', C['CORR_XML']) + r"""
<p>Dwie rzeczy w tym XML nie wynikają ze specyfikacji, ale bez nich build się nie udaje:</p>
""" + code('text', C['CORR_ERRORS']) + r"""
<p>Generator zamienia ścieżki w wyrażenia MVEL wykonywane na danych wiadomości:</p>
""" + code('java', C['CORR_GEN']) + r"""
""" + code('text', C['CORR_RUN']) + r"""
<ol>
<li><strong>Płatność trafiła tylko do C-2.</strong> Numer zamówienia z <code>orderId</code> został dopasowany do <code>order.id</code> czekającej instancji.</li>
<li><strong>Nadawca nie musi znać procesu.</strong> Wiadomość nie ma żadnych pól Kogito, tylko dane biznesowe.</li>
<li><strong>Wiadomość bez dopasowania znika po cichu.</strong> Płatność za nieistniejące zamówienie nie dała błędu ani wpisu w logu. Jeśli takie płatności trzeba wyjaśniać, potrzebny jest osobny konsument, który je zapisze.</li>
</ol>
"""),
("Gdy przyjdzie zła wiadomość", r"""
<p>Ktoś wysłał na temat <code>orders</code> zwykły JSON, bez koperty CloudEvents:</p>
""" + code('text', C['POISON']) + r"""
<p>Jedna wiadomość zatrzymała cały kanał zamówień, a kontrola zdrowia przeszła w stan <code>DOWN</code>. W Kubernetes oznacza to restart kontenera, ale restart nie pomaga: konsument wraca do tej samej wiadomości i znów pada. Wszystkie poprawne zamówienia za nią czekają w temacie. Rozwiązaniem jest strategia błędu kanału z SmallRye Reactive Messaging:</p>
""" + code('properties', C['DLQ']) + r"""
""" + code('text', C['DLQ_RUN']) + r"""
<table>
<thead><tr><th>Strategia</th><th>Co dzieje się ze złą wiadomością</th><th>Co z kanałem</th></tr></thead>
<tbody>
<tr><td>Domyślna (<code>fail</code>)</td><td>Zostaje w temacie, odczytywana po każdym restarcie</td><td>Zatrzymany, usługa <code>DOWN</code></td></tr>
<tr><td><code>dead-letter-queue</code></td><td>Trafia na temat <code>dead-letter-topic-orders</code></td><td>Działa dalej</td></tr>
<tr><td><code>ignore</code></td><td>Pominięta, zostaje tylko wpis w logu</td><td>Działa dalej</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Każdy kanał przychodzący z kolejką martwych wiadomości</b></div><p>Ustaw <code>failure-strategy=dead-letter-queue</code> dla każdego kanału przychodzącego i monitoruj temat martwych wiadomości. Bez tego jeden producent, który pomyli format, zatrzymuje wszystkie procesy, które czekają na ten temat.</p></aside>
"""),
],
quiz=[
("Jaki format musi mieć wiadomość przychodząca do procesu?", ["Dowolny JSON", "CloudEvent z danymi w polu data", "XML", "Avro"], 1, "Zwykły JSON dał błąd o brakującym specversion."),
("Co zawiera rozszerzenie kogitoprocinstanceid w zdarzeniu wysłanym przez proces?", ["Id wiadomości", "Id instancji, która wysłała zdarzenie", "Nazwę tematu", "Wersję Quarkusa"], 1, "Odbiorca może je odesłać w odpowiedzi."),
("Co się stało, gdy płatność za A-2 przyszła bez korelacji?", ["Trafiła do A-2", "Przyjęły ją obie czekające instancje", "Została odrzucona", "Czekała w buforze"], 1, "Wiadomość bez adresu trafia do wszystkich czekających."),
("Jak wskazać jedną instancję bez korelacji BPMN?", ["Nagłówkiem Kafki key", "Rozszerzeniem CloudEvents kogitoprocrefid", "Polem id", "Nie da się"], 1, "Płatność dostała tylko instancja B-2."),
("Czego wymagał build przy korelacji BPMN?", ["Niczego ponad specyfikację", "evaluatesToTypeRef w messagePath i participant w collaboration", "Własnej klasy Javy", "Data Index"], 1, "Bez nich NPE albo Correlation ck does not exist."),
("Co stało się z płatnością za nieistniejące zamówienie przy korelacji?", ["Błąd 404", "Zniknęła po cichu", "Trafiła do wszystkich", "Utworzyła instancję"], 1, "Nie było ani błędu, ani wpisu w logu."),
("Co zrobiła jedna wiadomość bez koperty CloudEvents przy domyślnej strategii błędu?", ["Nic", "Zatrzymała kanał, a po restarcie znów go zatrzymała", "Trafiła do kolejki martwych wiadomości", "Utworzyła pustą instancję"], 1, "Pomogła dopiero strategia dead-letter-queue."),
],
)
