import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


PAY_XML = """
<bpmn:message id="m_pay" name="payment-received">
  <bpmn:extensionElements>
    <zeebe:subscription correlationKey="=orderId" />
  </bpmn:extensionElements>
</bpmn:message>

<!-- process "payment": start -> service task "prepare" -> catch event -> service task -> end -->
<bpmn:intermediateCatchEvent id="wait" name="Czekaj na płatność">
  <bpmn:messageEventDefinition messageRef="m_pay" />
</bpmn:intermediateCatchEvent>
"""

TTL_RUN = """
# 1. message published while the instance is still at "prepare", TTL 0
POST /v2/messages/publication {"name":"payment-received","correlationKey":"A-100",
                               "timeToLive":0,"variables":{"paymentId":"P-1"}}
  200 {"messageKey":"2251799813685379"}
job "prepare" completed
  wait ACTIVE                     <- the message is gone, the instance keeps waiting

# 2. the same, with TTL 60 s
POST /v2/messages/publication {... "correlationKey":"A-101","timeToLive":60000 ...}
job "prepare" completed one second later
  wait COMPLETED, done ACTIVE     <- the buffered message was correlated on arrival
"""

KEY_RUN = """
# instance without orderId reaches the catch event
wait  EXTRACT_VALUE_ERROR Failed to extract the correlation key for 'orderId':
      The value must be either a string or a number, but was 'NULL'.

# instance with "orderId": 1001 (a number)
POST /v2/messages/correlation {"name":"payment-received","correlationKey":"1001"}
  200 {"processInstanceKey":"2251799813685645"}
"""

CHANGE_RUN = """
# instance A-100 waits; we change its variable afterwards
PUT /v2/element-instances/2251799813685372/variables {"variables":{"orderId":"A-200"}}   204

POST /v2/messages/correlation {"name":"payment-received","correlationKey":"A-200"}
  404 NOT_FOUND: Expected to find subscription for message with name 'payment-received'
      and correlation key 'A-200', but none was found.
POST /v2/messages/correlation {"name":"payment-received","correlationKey":"A-100"}
  200 {"messageKey":"2251799813685407","processInstanceKey":"2251799813685372"}
variables afterwards: orderId "A-200", paymentId "P-4"
"""

FANOUT_RUN = """
# two instances of "payment", both waiting for A-300
POST /v2/messages/publication {"correlationKey":"A-300","timeToLive":60000, ...}   200
  first   wait COMPLETED, done ACTIVE
  second  wait ACTIVE
# a third instance of "payment" with A-300 arrives while the message is still alive
  third   wait ACTIVE

# correlate with two waiting instances (A-400)
POST /v2/messages/correlation  200 {"processInstanceKey":"2251799813685458"}
  2251799813685458  wait COMPLETED
  2251799813685465  wait ACTIVE

# one instance of "payment" and one of "payment2", both waiting for A-600, TTL 0
POST /v2/messages/publication  200
  payment   wait COMPLETED
  payment2  wait COMPLETED
"""

DEDUP_RUN = """
POST /v2/messages/publication {"correlationKey":"A-500","messageId":"bank-tx-77","timeToLive":60000}
  200 {"messageKey":"2251799813685489"}
POST /v2/messages/publication {"correlationKey":"A-500","messageId":"bank-tx-77","timeToLive":60000}
  409 ALREADY_EXISTS: Expected to publish a new message with id 'bank-tx-77',
      but a message with that id was already published
POST /v2/messages/publication {"correlationKey":"A-501","messageId":"bank-tx-77","timeToLive":60000}
  200 {"messageKey":"2251799813685490"}
"""

START_RUN = """
# process "placed" starts with message "order-placed"; TTL 60 s for every message
publish order-placed  key ORD-1  {"n":1}   200
publish order-placed  key ORD-1  {"n":2}   200
publish order-placed  key ORD-2  {"n":3}   200
  instances of "placed": ACTIVE, ACTIVE           (n=1 and n=3; n=2 is waiting)
job of n=1 completed
  instances of "placed": COMPLETED, ACTIVE, ACTIVE (n=2 started now)

publish order-placed  key ""  {"n":4}  TTL 0   200
publish order-placed  key ""  {"n":5}  TTL 0   200
  two more ACTIVE instances; an empty key does not limit anything
"""

SIGNAL_RUN = """
# three instances of "quote" wait at the signal catch event "Cennik zmieniony"
POST /v2/signals/broadcast {"signalName":"price-list-updated","variables":{"validFrom":"2027-01-01"}}
  200 {"signalKey":"2251799813685602"}
  quote 1  g COMPLETED, t ACTIVE
  quote 2  g COMPLETED, t ACTIVE
  quote 3  g COMPLETED, t ACTIVE
  audit    1 instance ACTIVE (signal start event)
  job "requote" sees {"validFrom": "2027-01-01"}

# a fourth instance of "quote" started after the broadcast
  quote 4  g ACTIVE                 <- it waits for the next signal

POST /v2/signals/broadcast {"signalName":"nobody-listens"}
  200 {"signalKey":"2251799813685633"}
"""

PL = [
# 1 ─ Komunikat w Zeebe
r"""
<h3>Czas życia komunikatu na działającym klastrze</h3>
<p>Proces <code>payment</code> ma jedno zadanie przygotowawcze, a potem czeka na komunikat <code>payment-received</code> z kluczem korelacji z numeru zamówienia. Komunikat publikujemy, zanim instancja dotrze do zdarzenia, czyli w sytuacji, w której szybki system płatności wyprzedza proces:</p>
""" + code('xml', PAY_XML) + code('text', TTL_RUN) + r"""
<p>Z czasem życia równym zero komunikat, który nie zastał subskrypcji, przepada. Instancja dotarła do zdarzenia sekundę później i czeka dalej, choć płatność już przyszła. Z czasem życia 60 sekund komunikat czekał w klastrze i został skorelowany w chwili, gdy instancja otworzyła subskrypcję.</p>
<p>Klucz korelacji jest liczony przy wejściu tokenu do zdarzenia, więc jego brak to incydent właśnie w tym miejscu. Liczba jest dozwolona i przy publikacji podaje się ją jako napis:</p>
""" + code('text', KEY_RUN) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Odpowiedź 200 przy publikacji nic nie mówi o korelacji</b></div><p>W obu przebiegach publikacja dostała 200 z kluczem komunikatu. W pierwszym komunikat zginął po cichu. Jeśli nadawca nie może zgubić komunikatu, ustaw czas życia z zapasem na najwolniejszą ścieżkę procesu albo użyj korelacji z następnej lekcji, która mówi wprost, czy coś pasowało.</p></aside>
""",
# 2 ─ Publikować czy korelować
r"""
<h3>Klucz liczony raz, przy otwarciu subskrypcji</h3>
<p>Korelacja zwraca klucz instancji, do której trafił komunikat, albo 404, gdy nic nie pasuje. To dobre narzędzie do sprawdzenia, kiedy Zeebe liczy klucz korelacji. Instancja A-100 czeka na zdarzeniu; zmieniamy jej zmienną <code>orderId</code> na A-200 i próbujemy oba klucze:</p>
""" + code('text', CHANGE_RUN) + r"""
<ol>
<li><strong>Subskrypcja pamięta klucz z chwili otwarcia.</strong> Zmiana zmiennej po dotarciu tokenu do zdarzenia nie zmienia subskrypcji, więc komunikat z nowym numerem nie pasuje do niczego.</li>
<li><strong>Stary klucz nadal działa.</strong> Komunikat z A-100 trafił do instancji, choć jej zmienna mówi już A-200.</li>
<li><strong>Korelacja odpowiada wprost.</strong> 404 z nazwą komunikatu i kluczem albo 200 z kluczem instancji, bez czekania i bez buforowania.</li>
</ol>
<table>
<thead><tr><th>Sytuacja nadawcy</th><th>Lepszy wybór</th></tr></thead>
<tbody>
<tr><td>Odpowiedź może przyjść przed procesem</td><td>publikacja z czasem życia</td></tr>
<tr><td>Nadawca musi wiedzieć, czy proces czekał, na przykład żeby zwrócić błąd użytkownikowi</td><td>korelacja</td></tr>
<tr><td>Nadawca chce zapisać w swoim systemie, której instancji dotyczył komunikat</td><td>korelacja, bo zwraca klucz instancji</td></tr>
</tbody>
</table>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Klucz korelacji z danych, które się nie zmieniają</b></div><p>Bierz klucz z identyfikatora, który nie zmienia się w trakcie sprawy, na przykład numeru zamówienia, a nie z pola, które proces może jeszcze poprawić. Gdy identyfikator naprawdę musi się zmienić, zamodeluj to jawnie: przerwij czekanie zdarzeniem brzegowym i wejdź do zdarzenia ponownie, żeby subskrypcja otworzyła się z nowym kluczem.</p></aside>
""",
# 3 ─ Jak Zeebe dopasowuje komunikat
r"""
<h3>Jeden komunikat, kilka czekających instancji</h3>
<p>Punkt „Raz na proces” z listy powyżej sprawdziliśmy w trzech wariantach: dwie instancje tego samego procesu z tym samym kluczem, korelację przy dwóch czekających i dwie instancje różnych procesów:</p>
""" + code('text', FANOUT_RUN) + r"""
<table>
<thead><tr><th>Kto czeka na ten sam klucz</th><th>Ile instancji dostało komunikat</th></tr></thead>
<tbody>
<tr><td>dwie instancje procesu <code>payment</code></td><td>jedna; druga czeka dalej</td></tr>
<tr><td>nowa instancja <code>payment</code>, gdy komunikat jeszcze żyje</td><td>żadna; ten proces już go dostał</td></tr>
<tr><td>korelacja przy dwóch instancjach <code>payment</code></td><td>jedna, wskazana w odpowiedzi</td></tr>
<tr><td>po jednej instancji procesów <code>payment</code> i <code>payment2</code></td><td>obie</td></tr>
</tbody>
</table>
<p>Zasada „raz na proces” chroni przed sytuacją, w której jedna płatność zamyka dwa zamówienia. Jednocześnie oznacza, że dwie instancje tego samego procesu z tym samym kluczem to prawie zawsze błąd: druga nigdy nie dostanie komunikatu, który był przeznaczony dla sprawy.</p>
<p>Identyfikator komunikatu odrzuca duplikaty, ale zakres tej ochrony jest węższy, niż sugeruje nazwa:</p>
""" + code('text', DEDUP_RUN) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Duplikat liczy się w obrębie klucza korelacji</b></div><p>Drugi komunikat z tym samym id i tym samym kluczem został odrzucony, ale z innym kluczem przeszedł. Identyfikator komunikatu nie jest więc globalnym strażnikiem przed podwójnym przetworzeniem transakcji bankowej. Działa wtedy, gdy nadawca ponawia dokładnie ten sam komunikat do tej samej sprawy.</p></aside>
""",
# 4 ─ Komunikaty startowe i między procesami
r"""
<h3>Komunikat startowy z kluczem i bez</h3>
<p>Proces <code>placed</code> zaczyna się komunikatowym zdarzeniem startowym <code>order-placed</code>. Publikujemy trzy komunikaty z czasem życia 60 sekund, dwa z tym samym kluczem, a potem dwa bez klucza:</p>
""" + code('text', START_RUN) + r"""
<ol>
<li><strong>Jeden klucz, jedna aktywna instancja.</strong> Pierwszy komunikat ORD-1 uruchomił instancję, drugi z tym samym kluczem został zbuforowany. ORD-2 wystartował od razu, bo ma inny klucz.</li>
<li><strong>Zbuforowany komunikat startuje po zakończeniu poprzednika.</strong> Gdy pierwsza instancja ORD-1 się zakończyła, klaster sam uruchomił następną z danymi drugiego komunikatu.</li>
<li><strong>Pusty klucz niczego nie ogranicza.</strong> Dwa komunikaty bez klucza dały dwie równoległe instancje.</li>
</ol>
<p>To zachowanie nadaje się do spraw, które dla jednego klienta albo jednego zamówienia muszą iść po kolei, na przykład kolejne zmiany tego samego zamówienia. Jest to jednak zasada tylko dla komunikatów startowych: start przez REST API nie sprawdza klucza, a do ochrony przed podwójnym startem służy Business ID z modułu 6.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Czas życia określa długość kolejki</b></div><p>Zbuforowany komunikat startowy czeka tylko do końca swojego czasu życia. Jeśli instancja dla danego klucza trwa dłużej, kolejne komunikaty przepadną bez śladu. Dla procesów, które mają obsługiwać kolejne zdarzenia jednej sprawy, ustaw czas życia dłuższy niż typowy czas trwania instancji.</p></aside>
""",
# 5 ─ Sygnały
r"""
<h3>Rozgłoszenie sygnału na klastrze</h3>
<p>Trzy instancje procesu <code>quote</code> czekają na sygnał <code>price-list-updated</code>, a proces <code>audit</code> ma sygnałowe zdarzenie startowe o tej samej nazwie. Rozgłaszamy sygnał raz, a potem uruchamiamy czwartą instancję <code>quote</code>:</p>
""" + code('text', SIGNAL_RUN) + r"""
<ol>
<li><strong>Jedno wywołanie poruszyło wszystkie czekające instancje</strong> i jednocześnie uruchomiło nową instancję <code>audit</code>. Zmienne sygnału trafiły do każdej z nich.</li>
<li><strong>Spóźniona instancja czeka dalej.</strong> Czwarta instancja <code>quote</code> dotarła do zdarzenia po rozgłoszeniu i będzie czekać na następny sygnał.</li>
<li><strong>Sygnał bez odbiorców też dostaje 200.</strong> Odpowiedź zawiera tylko klucz sygnału; nie ma w niej liczby instancji, które zareagowały.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Literówka w nazwie sygnału przechodzi bez błędu</b></div><p>Skoro rozgłoszenie do nikogo kończy się sukcesem, pomyłka w nazwie sygnału nie zostanie zauważona przez nadawcę. Nazwy sygnałów trzymaj jako stałe w jednym miejscu kodu i sprawdzaj w testach procesu, że sygnał rzeczywiście porusza czekające instancje.</p></aside>
""",
]

EN = [
# 1
r"""
<h3>Message time to live on a running cluster</h3>
<p>The <code>payment</code> process has one preparation task and then waits for the <code>payment-received</code> message, with the order number as the correlation key. We publish the message before the instance reaches the event, the situation in which a fast payment system gets ahead of the process:</p>
""" + code('xml', PAY_XML) + code('text', TTL_RUN) + r"""
<p>With a time to live of zero, a message that finds no subscription is lost. The instance reached the event a second later and keeps waiting, although the payment has already arrived. With a time to live of 60 seconds, the message waited in the cluster and was correlated the moment the instance opened its subscription.</p>
<p>The correlation key is evaluated when the token enters the event, so a missing key is an incident at exactly that point. A number is allowed, and when publishing you pass it as a string:</p>
""" + code('text', KEY_RUN) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A 200 on publication says nothing about correlation</b></div><p>In both runs the publication got 200 with a message key. In the first, the message was silently lost. If the sender must not lose a message, set the time to live with headroom over the slowest path of the process, or use correlation from the next lesson, which tells you directly whether anything matched.</p></aside>
""",
# 2
r"""
<h3>The key is evaluated once, when the subscription opens</h3>
<p>Correlation returns the key of the instance the message reached, or 404 when nothing matches. That makes it a good tool to check when Zeebe evaluates the correlation key. Instance A-100 is waiting at the event; we change its <code>orderId</code> variable to A-200 and try both keys:</p>
""" + code('text', CHANGE_RUN) + r"""
<ol>
<li><strong>The subscription remembers the key from when it opened.</strong> Changing the variable after the token reached the event does not change the subscription, so a message with the new number matches nothing.</li>
<li><strong>The old key still works.</strong> The message with A-100 reached the instance, although its variable now says A-200.</li>
<li><strong>Correlation answers directly.</strong> A 404 with the message name and key, or a 200 with the instance key, with no waiting and no buffering.</li>
</ol>
<table>
<thead><tr><th>Sender's situation</th><th>Better choice</th></tr></thead>
<tbody>
<tr><td>The reply may arrive before the process</td><td>publication with a time to live</td></tr>
<tr><td>The sender must know whether the process was waiting, for example to return an error to a user</td><td>correlation</td></tr>
<tr><td>The sender wants to record in its system which instance the message concerned</td><td>correlation, because it returns the instance key</td></tr>
</tbody>
</table>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Take the correlation key from data that does not change</b></div><p>Take the key from an identifier that stays the same for the whole case, such as the order number, not from a field the process may still correct. When the identifier really has to change, model it explicitly: interrupt the wait with a boundary event and enter the event again, so the subscription opens with the new key.</p></aside>
""",
# 3
r"""
<h3>One message, several waiting instances</h3>
<p>We checked the “Once per process” point from the list above in three variants: two instances of the same process with the same key, correlation with two waiting, and two instances of different processes:</p>
""" + code('text', FANOUT_RUN) + r"""
<table>
<thead><tr><th>Who waits for the same key</th><th>How many instances got the message</th></tr></thead>
<tbody>
<tr><td>two instances of the <code>payment</code> process</td><td>one; the other keeps waiting</td></tr>
<tr><td>a new <code>payment</code> instance while the message is still alive</td><td>none; this process already got it</td></tr>
<tr><td>correlation with two <code>payment</code> instances</td><td>one, named in the response</td></tr>
<tr><td>one instance each of <code>payment</code> and <code>payment2</code></td><td>both</td></tr>
</tbody>
</table>
<p>The “once per process” rule protects against one payment closing two orders. It also means that two instances of the same process with the same key are almost always a bug: the second will never receive the message that was meant for the case.</p>
<p>A message id rejects duplicates, but its protection is narrower than the name suggests:</p>
""" + code('text', DEDUP_RUN) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A duplicate counts within one correlation key</b></div><p>A second message with the same id and the same key was rejected, but with a different key it went through. The message id is therefore not a global guard against processing a bank transaction twice. It works when the sender retries exactly the same message to the same case.</p></aside>
""",
# 4
r"""
<h3>A start message with and without a key</h3>
<p>The <code>placed</code> process begins with an <code>order-placed</code> message start event. We publish three messages with a 60-second time to live, two with the same key, and then two without a key:</p>
""" + code('text', START_RUN) + r"""
<ol>
<li><strong>One key, one active instance.</strong> The first ORD-1 message started an instance; the second with the same key was buffered. ORD-2 started immediately because it has a different key.</li>
<li><strong>A buffered message starts once its predecessor ends.</strong> When the first ORD-1 instance completed, the cluster started the next one by itself, with the data of the second message.</li>
<li><strong>An empty key limits nothing.</strong> Two messages without a key gave two parallel instances.</li>
</ol>
<p>This behaviour suits cases that must run one after another for one customer or one order, for example successive changes to the same order. It applies to start messages only, though: a start through the REST API does not check the key, and Business ID from module 6 is what protects against a double start.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The time to live sets the queue length</b></div><p>A buffered start message waits only until its time to live runs out. If the instance for a key takes longer, the following messages are lost without a trace. For processes meant to handle successive events of one case, set the time to live longer than an instance typically lasts.</p></aside>
""",
# 5
r"""
<h3>Broadcasting a signal on the cluster</h3>
<p>Three instances of the <code>quote</code> process wait for the <code>price-list-updated</code> signal, and the <code>audit</code> process has a signal start event with the same name. We broadcast the signal once and then start a fourth <code>quote</code> instance:</p>
""" + code('text', SIGNAL_RUN) + r"""
<ol>
<li><strong>One call moved every waiting instance</strong> and at the same time started a new <code>audit</code> instance. The signal variables reached each of them.</li>
<li><strong>The late instance keeps waiting.</strong> The fourth <code>quote</code> instance reached the event after the broadcast and will wait for the next signal.</li>
<li><strong>A signal with no receivers also gets 200.</strong> The response holds only the signal key; it does not say how many instances reacted.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A typo in a signal name passes without an error</b></div><p>Since broadcasting to nobody succeeds, the sender will not notice a mistake in the signal name. Keep signal names as constants in one place in the code, and check in process tests that the signal really moves the waiting instances.</p></aside>
""",
]
