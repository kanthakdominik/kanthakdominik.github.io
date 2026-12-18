import os, runpy
_C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm17_code.py'))
globals().update({k: v for k, v in _C.items() if not k.startswith('__')})

PL = [
# 1 where to put the engine
f"""
<h3>Granica silnika to granica call activity</h3>
<p>Wybór między silnikiem w każdym serwisie a silnikiem centralnym ma jedną twardą konsekwencję, którą widziałem w testach z modułu 13: wywołanie procesu, którego nie ma w tym samym silniku, kończy się błędem <code>no processes deployed with key 'payment'</code> w chwili wejścia do call activity. Nie ma mechanizmu, który przekaże wywołanie do innego silnika, nawet jeśli oba używają tej samej bazy w innych schematach.</p>
<table><thead><tr><th>Pytanie</th><th>Silnik w serwisie</th><th>Silnik centralny</th></tr></thead><tbody>
<tr><td>jak wywołać podproces innego zespołu</td><td>komunikat i receive task</td><td>call activity</td></tr>
<tr><td>gdzie są delegaty</td><td>w serwisie, który ma proces</td><td>zwykle zewnętrzne zadania w serwisach (moduł 8)</td></tr>
<tr><td>wspólna transakcja z danymi domeny</td><td>tak, ta sama baza</td><td>nie, zawsze przez sieć</td></tr>
<tr><td>kto wdraża nową wersję procesu</td><td>zespół serwisu</td><td>właściciel silnika albo pipeline wielu zespołów</td></tr>
</tbody></table>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Zdecyduj po komunikacji, nie po modnym wzorcu</b></div><p>Jeśli procesy różnych zespołów prawie ze sobą nie rozmawiają, silnik w serwisie daje autonomię bez kosztu. Jeśli jeden proces end-to-end przechodzi przez pięć zespołów, silnik centralny z zadaniami zewnętrznymi zwykle wychodzi prościej niż pięć silników sklejonych komunikatami.</p></aside>
""",
# 2 orchestration vs choreography
f"""
<h3>Co widać w orkiestracji, a czego nie widać w choreografii</h3>
<p>Doświadczenia z tego modułu dobrze pokazują, co orkiestracja daje w praktyce. Każde z nich dotyczy sytuacji, którą w choreografii trzeba obsłużyć ręcznie w kilku serwisach:</p>
<ol>
<li>Brak odpowiedzi w terminie: timer brzegowy przeniósł zamówienie do zadania dla zespołu operacyjnego po pięciu sekundach (lekcja o odporności). W choreografii każdy serwis musiałby pamiętać własne terminy.</li>
<li>Odwrócenie kroków po błędzie płatności: silnik wywołał kompensacje tylko tych kroków, które się wykonały, w odwrotnej kolejności (lekcja o sadze).</li>
<li>Pytanie „gdzie jest zamówienie”: historia instancji odpowiada jedną listą aktywności, bez zbierania zdarzeń z kilku tematów.</li>
</ol>
<p>Cena jest po stronie zależności: proces zamówienia zna komendy płatności i wysyłki. Dlatego granicę orkiestracji warto stawiać na granicy domeny, a między domenami wymieniać zdarzenia.</p>
""",
# 3 queues
f"""
<h3>Przychodzące zdarzenia: duplikaty i zdarzenia za wcześnie</h3>
<p>Kafka i RabbitMQ gwarantują dostarczenie co najmniej raz, więc ten sam komunikat może przyjść dwa razy. Sprawdziłem, jak silnik reaguje na duplikat i na zdarzenie, które przychodzi, zanim instancja na nie czeka:</p>
{code("text", CORR_OUT)}
<p>Wszystkie trzy przypadki dają ten sam wyjątek z tym samym komunikatem: duplikat, zdarzenie przed startem instancji i zdarzenie w chwili, gdy instancja stoi jeszcze na jobie przed wysłaniem komendy. Silnik nie odróżni ich za Ciebie. <code>correlateAllWithResult</code> zamiast wyjątku zwraca pustą listę, co lepiej pasuje do kodu konsumenta:</p>
{code("java", LISTENER_JAVA)}
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Nie połykaj wyjątku korelacji</b></div><p>Najczęstszy błąd to <code>catch (MismatchingMessageCorrelationException e) {{ log.warn(...) }}</code>. Duplikat jest wtedy obsłużony dobrze, ale zdarzenie, które przyszło 50 ms za wcześnie, przepada i instancja czeka na zawsze. Konsument musi rozróżnić te przypadki, na przykład po tabeli przetworzonych identyfikatorów, i zdarzeniu „za wcześnie” dać szansę na ponowienie.</p></aside>
""",
# 4 outbox
f"""
<h3>Komenda z przyszłości, która nie nastąpiła</h3>
<p>Dwa warianty tego samego procesu różnią się tylko delegatem wysyłającym komendę. W pierwszym wysyłkę udaje zapis w osobnej transakcji, tak jak zachowałby się producent Kafki. W drugim komenda trafia do tabeli outbox w transakcji silnika. Krok po wysłaniu kończy się błędem:</p>
{code("text", OUTBOX_MODEL)}
{code("java", OUTBOX_JAVA)}
{code("text", OUTBOX_OUT)}
<p>W wariancie z wysyłką od razu instancja z błędem nie istnieje, bo start został wycofany, ale komenda <code>ChargePayment</code> została opublikowana. Serwis płatności obciąży kartę dla zamówienia, którego w systemie nie ma. W wariancie z outboxem wiersz komendy wycofał się razem z instancją, a poller wysłał tylko komendę instancji, która naprawdę istnieje.</p>
<table><thead><tr><th></th><th>Wysyłka w delegacie</th><th>Outbox</th></tr></thead><tbody>
<tr><td>instancja wycofana</td><td>komenda wysłana (błąd)</td><td>komenda wycofana</td></tr>
<tr><td>opóźnienie wysyłki</td><td>natychmiast</td><td>do następnego przebiegu pollera</td></tr>
<tr><td>dodatkowe elementy</td><td>brak</td><td>tabela i poller albo CDC</td></tr>
</tbody></table>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Kilka pollerów bez podwójnej wysyłki</b></div><p>Zapytanie z <code>for update skip locked</code> pozwala uruchomić poller na każdym węźle: każdy bierze inne wiersze, a zablokowane przez sąsiada pomija. Odbiorca i tak powinien deduplikować, bo poller może paść między wysyłką a oznaczeniem wiersza.</p></aside>
""",
# 5 saga
f"""
<h3>Saga z czterema krokami, z których jeden nie ma kompensacji</h3>
{code("text", SAGA_MODEL)}
{code("text", SAGA_OUT)}
<p>Pierwszy przebieg potwierdza to, co moduł 10 pokazał na prostszym przykładzie: kompensacje biegną w odwrotnej kolejności, w jednym wątku, i tylko dla kroków z handlerem. Krok <code>car</code> wykonał się, ale nie ma handlera, więc silnik pominął go bez ostrzeżenia. Rezerwacja samochodu zostaje.</p>
<p>Drugi przebieg jest groźniejszy. Gdy handler anulowania lotu rzucił wyjątek, wycofała się cała transakcja, czyli także zapis o wykonanych rezerwacjach. Hotel i lot zostały zarezerwowane w systemach zewnętrznych, a w silniku nie ma instancji, która by o tym wiedziała.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Punkty zapisu w sadze</b></div><p>Kroki z efektem zewnętrznym i ich handlery kompensacji powinny mieć <code>asyncBefore</code>. Wtedy każdy krok zapisuje się osobno, błąd handlera kończy się incydentem na tym handlerze, a instancja pamięta, co już zostało zrobione. Każdy krok z efektem zewnętrznym potrzebuje też handlera, nawet jeśli to tylko zadanie dla człowieka.</p></aside>
""",
# 6 resilience
f"""
<h3>Termin biznesowy na odpowiedź</h3>
{code("text", TIMEOUT_OUT)}
<p>Timer PT2S przeniósł instancję do zadania ręcznego po nieco ponad pięciu sekundach, bo job executor pobiera joby co kilka sekund (moduł 7). Dla terminów liczonych w minutach i godzinach ta różnica nie ma znaczenia, przy sekundach trzeba ją uwzględnić.</p>
<p>Ważniejsze jest to, co dzieje się z odpowiedzią, która przyjdzie po terminie: silnik zwraca ten sam wyjątek korelacji co dla duplikatu. Jeśli płatność jednak przeszła, a zamówienie trafiło już do ścieżki ręcznej, ktoś musi się o tym dowiedzieć.</p>
<ol>
<li>Konsument zapisuje odpowiedzi, których nie udało się skorelować, zamiast je odrzucać.</li>
<li>Zadanie ręczne pokazuje operatorowi, czy w międzyczasie przyszła spóźniona odpowiedź.</li>
<li>Alternatywnie proces po timerze nie kończy oczekiwania, tylko uruchamia ścieżkę eskalacji równolegle (timer nieprzerywający), a odpowiedź nadal może przyjść.</li>
</ol>
""",
]

EN = [
# 1
f"""
<h3>The engine boundary is the call activity boundary</h3>
<p>Choosing between an engine per service and a central engine has one hard consequence, seen in the module 13 tests: calling a process that is not in the same engine fails with <code>no processes deployed with key 'payment'</code> when the call activity is entered. No mechanism forwards the call to another engine, even if both use the same database in different schemas.</p>
<table><thead><tr><th>Question</th><th>Engine per service</th><th>Central engine</th></tr></thead><tbody>
<tr><td>how to call another team's subprocess</td><td>a message and a receive task</td><td>call activity</td></tr>
<tr><td>where the delegates live</td><td>in the service that owns the process</td><td>usually external tasks in the services (module 8)</td></tr>
<tr><td>shared transaction with domain data</td><td>yes, same database</td><td>no, always over the network</td></tr>
<tr><td>who deploys a new process version</td><td>the service team</td><td>the engine owner or a multi-team pipeline</td></tr>
</tbody></table>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Decide by communication, not by the fashionable pattern</b></div><p>If different teams' processes barely talk to each other, an engine per service gives autonomy at no cost. If one end-to-end process passes through five teams, a central engine with external tasks usually turns out simpler than five engines glued together with messages.</p></aside>
""",
# 2
f"""
<h3>What orchestration shows and choreography hides</h3>
<p>The experiments in this module show well what orchestration gives in practice. Each concerns a situation that choreography has to handle by hand in several services:</p>
<ol>
<li>No reply in time: a boundary timer moved the order to a task for the operations team after five seconds (resilience lesson). In choreography every service would have to track its own deadlines.</li>
<li>Undoing steps after a payment failure: the engine ran compensation only for the steps that had executed, in reverse order (saga lesson).</li>
<li>"Where is the order?": the instance history answers with one list of activities, without collecting events from several topics.</li>
</ol>
<p>The price is coupling: the order process knows the payment and shipping commands. That is why the orchestration boundary belongs at the domain boundary, with events exchanged between domains.</p>
""",
# 3
f"""
<h3>Incoming events: duplicates and events that arrive too early</h3>
<p>Kafka and RabbitMQ guarantee at-least-once delivery, so the same message can arrive twice. I checked how the engine reacts to a duplicate and to an event that arrives before the instance waits for it:</p>
{code("text", CORR_OUT)}
<p>All three cases give the same exception with the same message: a duplicate, an event before the instance starts, and an event while the instance still sits at the job before sending the command. The engine will not tell them apart for you. <code>correlateAllWithResult</code> returns an empty list instead of throwing, which suits consumer code better:</p>
{code("java", LISTENER_JAVA)}
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Do not swallow the correlation exception</b></div><p>The most common mistake is <code>catch (MismatchingMessageCorrelationException e) {{ log.warn(...) }}</code>. A duplicate is then handled correctly, but an event that came 50 ms too early is lost and the instance waits forever. The consumer has to tell the cases apart, for example with a table of processed ids, and give a too-early event a chance to retry.</p></aside>
""",
# 4
f"""
<h3>A command from a future that never happened</h3>
<p>Two variants of the same process differ only in the delegate that sends the command. In the first, the send is imitated by a write in a separate transaction, just as a Kafka producer would behave. In the second, the command goes to an outbox table in the engine transaction. The step after sending fails:</p>
{code("text", OUTBOX_MODEL)}
{code("java", OUTBOX_JAVA)}
{code("text", OUTBOX_OUT)}
<p>In the immediate-send variant the failed instance does not exist, because the start was rolled back, yet the <code>ChargePayment</code> command was published. The payment service will charge the card for an order the system does not have. In the outbox variant the command row rolled back with the instance, and the poller sent only the command of an instance that really exists.</p>
<table><thead><tr><th></th><th>Send in the delegate</th><th>Outbox</th></tr></thead><tbody>
<tr><td>instance rolled back</td><td>command sent (bug)</td><td>command rolled back</td></tr>
<tr><td>send delay</td><td>immediate</td><td>until the next poller run</td></tr>
<tr><td>extra parts</td><td>none</td><td>a table and a poller or CDC</td></tr>
</tbody></table>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Several pollers without double sends</b></div><p>A query with <code>for update skip locked</code> lets a poller run on every node: each takes different rows and skips those locked by a neighbour. The receiver should still deduplicate, because a poller can die between sending and marking the row.</p></aside>
""",
# 5
f"""
<h3>A saga with four steps, one of them without compensation</h3>
{code("text", SAGA_MODEL)}
{code("text", SAGA_OUT)}
<p>The first run confirms what module 10 showed on a simpler example: compensation runs in reverse order, on one thread, and only for steps with a handler. The <code>car</code> step executed but has no handler, so the engine skipped it without a warning. The car rental stays booked.</p>
<p>The second run is more dangerous. When the flight cancellation handler threw, the whole transaction rolled back, including the record of the bookings made. The hotel and the flight are booked in external systems, and the engine has no instance that knows about it.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Save points in a saga</b></div><p>Steps with external effects and their compensation handlers should have <code>asyncBefore</code>. Then every step is committed separately, a handler failure ends in an incident on that handler, and the instance remembers what has already been done. Every step with an external effect also needs a handler, even if it is only a task for a person.</p></aside>
""",
# 6
f"""
<h3>A business deadline for the reply</h3>
{code("text", TIMEOUT_OUT)}
<p>The PT2S timer moved the instance to the manual task after just over five seconds, because the job executor acquires jobs every few seconds (module 7). For deadlines in minutes or hours the difference does not matter; with seconds you have to allow for it.</p>
<p>More important is what happens to a reply that arrives after the deadline: the engine returns the same correlation exception as for a duplicate. If the payment did go through while the order already went to the manual path, someone has to find out.</p>
<ol>
<li>The consumer stores replies that could not be correlated instead of dropping them.</li>
<li>The manual task shows the operator whether a late reply arrived in the meantime.</li>
<li>Alternatively, the process does not stop waiting after the timer but starts the escalation path in parallel (a non-interrupting timer), so the reply can still arrive.</li>
</ol>
""",
]
