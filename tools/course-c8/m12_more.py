import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


NAIVE_JAVA = """
@JobWorker(type = "m12-charge", timeout = 5000)
public Map<String, Object> charge(ActivatedJob job, @Variable String orderId,
                                  @Variable Double amount) throws InterruptedException {
    jdbc.update("INSERT INTO charges(order_id, amount, job_key) VALUES (?,?,?)",
                orderId, amount, job.getKey());
    log.info("charged {} {} (job {})", orderId, amount, job.getKey());
    Thread.sleep(3000);            // e.g. waiting for the provider's receipt
    return Map.of("charged", true);
}
"""

CRASH_OUT = """
18:38:16.550 charged O-30302 129.9 (job 2251799813771711)
18:38:17.092 kill -9 worker app
18:38:25.168 app restarted
18:38:26.831 charged O-30302 129.9 (job 2251799813771711)
18:38:30.246 instance completed

SELECT order_id, amount, job_key, created_at FROM charges;
ORDER_ID | AMOUNT | JOB_KEY          | CREATED_AT
O-30302  | 129.90 | 2251799813771711 | 2026-12-17 18:38:16.543704
O-30302  | 129.90 | 2251799813771711 | 2026-12-17 18:38:26.826959
"""

IDEM_JAVA = """
@JobWorker(type = "m12-charge-idem", timeout = 5000)
public Map<String, Object> chargeIdem(ActivatedJob job, @Variable String orderId) {
    String key = orderId + "-charge";                      // business key + step
    String paymentId = "PAY-" + UUID.randomUUID().toString().substring(0, 8);
    try {
        jdbc.update("INSERT INTO charges_idem(idem_key, payment_id, job_key) VALUES (?,?,?)",
                    key, paymentId, job.getKey());       // idem_key is the PRIMARY KEY
    } catch (DuplicateKeyException e) {
        paymentId = jdbc.queryForObject(
            "SELECT payment_id FROM charges_idem WHERE idem_key = ?", String.class, key);
        log.info("{} already charged as {}, returning the same result", key, paymentId);
    }
    return Map.of("paymentId", paymentId);
}
"""

IDEM_OUT = """
18:38:36.451 charged O-30691-charge as PAY-79e3d375 (job 2251799813771760)
18:38:36.973 kill -9 worker app
18:38:47.008 O-30691-charge already charged as PAY-79e3d375, returning the same result (job 2251799813771760)
process variable: paymentId "PAY-79e3d375"

IDEM_KEY       | PAYMENT_ID   | JOB_KEY
O-30691-charge | PAY-79e3d375 | 2251799813771760
(1 row)
"""

KEY_OUT = """
first job            2251799813771884 (element instance 2251799813771883)
after failure        2251799813771884
modification         204   (terminate the task, activate it again)
after modification   2251799813771888 (element instance 2251799813771887)
complete old key     404
complete new key     204
"""

WRONG_JAVA = """
@JobWorker(type = "m12-ship-wrong", autoComplete = false)
public void shipWrong(ActivatedJob job, JobClient client, @Variable String orderId,
                      @Variable(optional = true) String address) {
    client.newCompleteCommand(job.getKey()).send().join();      // 1. complete
    jdbc.update("INSERT INTO shipments(order_id, address) VALUES (?,?)",
                orderId, address);                             // 2. then write
}

@Transactional
@JobWorker(type = "m12-ship-right")
public void shipRight(@Variable String orderId, @Variable(optional = true) String address) {
    jdbc.update("INSERT INTO shipments(order_id, address) VALUES (?,?)", orderId, address);
}   // the starter completes the job only after the method (and the transaction) returns
"""

WRONG_OUT = """
# both started without "address" (column NOT NULL)
m12-ship-wrong: [('s','COMPLETED'), ('t','COMPLETED'), ('e','COMPLETED')]
  log: job 2251799813771814 completed, now saving shipment for S-1
       WARN Worker paymentWorkers#shipWrong failed to handle job ... sending fail command to broker
m12-ship-right: [('s','COMPLETED'), ('t','ACTIVE')]
  incident JOB_NO_RETRIES DataIntegrityViolationException: ... NULL not allowed for column "ADDRESS"

SELECT * FROM shipments;
(0 rows)
"""

CRASH_PY = """
# 8 threads create instances non-stop; after 3 s: docker kill c8r (SIGKILL),
# 3 s later docker start c8r; every acknowledged key is written down
18:40:30 acked before kill: 391
18:40:30 docker kill c8r (SIGKILL)
18:40:48 ready again after 14.3 s
acked total: 1238  failed requests: 280
failure kinds: {'ConnectionResetError': 149, 'URLError': 123, 'RemoteDisconnected': 8}

acked found in search: 1238 of 1238
all instances in cluster: 1245  => created but not acknowledged: 7
failed requests that still created an instance: 7 of 280
"""

SEQ_XML = """
<bpmn:intermediateThrowEvent id="u1">
  <bpmn:compensateEventDefinition activityRef="car" />
</bpmn:intermediateThrowEvent>
<bpmn:intermediateThrowEvent id="u2">
  <bpmn:compensateEventDefinition activityRef="hotel" />
</bpmn:intermediateThrowEvent>
<bpmn:intermediateThrowEvent id="u3">
  <bpmn:compensateEventDefinition activityRef="flight" />
</bpmn:intermediateThrowEvent>
"""

SEQ_OUT = """
# flight, hotel, car completed; charge throws DECLINED; after each round
# the available compensation jobs are completed
round 1 available: cancel-car
round 2 available: cancel-hotel
round 3 available: cancel-flight
"""

PL = [
# 1
f"""
<h3>Sprawdzone: kill -9 w trakcie pracy</h3>
<p>Pierwszy scenariusz z listy łatwo odtworzyć. Napisałem worker, który zapisuje obciążenie karty w bazie (H2 w pliku), a potem jeszcze 3 sekundy czeka, na przykład na potwierdzenie od operatora płatności. Timeout joba to 5 sekund. Sekundę po zapisie zabiłem proces aplikacji sygnałem <code>kill -9</code>, czyli bez żadnej szansy na sprzątanie, i uruchomiłem ją ponownie.</p>
{code('java', NAIVE_JAVA)}
{code('text', CRASH_OUT)}
<p>Wynik jest dokładnie taki, jak zapowiada gwarancja „co najmniej raz”. Silnik nie dostał zakończenia, po timeoucie wydał tego samego joba (ten sam klucz) nowej instancji aplikacji, a ta obciążyła kartę drugi raz. Proces zakończył się poprawnie i w Operate nic nie wskazuje na problem. Ślad jest tylko w bazie: dwa wiersze z tym samym zamówieniem i tym samym kluczem joba, 10 sekund od siebie.</p>
<table><thead><tr><th>Co widać</th><th>Gdzie</th></tr></thead><tbody>
<tr><td>proces zakończony, jedno wykonanie zadania</td><td>Operate</td></tr>
<tr><td>dwa zapisy z tym samym kluczem joba</td><td>baza workera</td></tr>
<tr><td>dwa wpisy „charged” dla jednego zamówienia</td><td>log workera</td></tr>
<tr><td>jedno zdarzenie <code>timed out</code> dla typu joba</td><td>metryki klastra</td></tr>
</tbody></table>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Zapisuj klucz joba obok efektu</b></div><p>Kolumna z kluczem joba kosztuje niewiele, a pozwala jednym zapytaniem (<code>GROUP BY job_key HAVING COUNT(*) > 1</code>) znaleźć wszystkie podwójne wykonania. To najprostszy sposób, żeby dowiedzieć się o braku idempotencji z własnych danych, a nie od klienta.</p></aside>
""",
# 2
f"""
<h3>Ten sam test z kluczem idempotencji</h3>
<p>Drugi worker różni się jednym: zapisuje operację pod kluczem zbudowanym z numeru zamówienia i nazwy kroku, a kolumna z tym kluczem jest kluczem głównym tabeli. Powtórzone wywołanie nie tworzy drugiego obciążenia, tylko odczytuje pierwszy wynik i zwraca go procesowi.</p>
{code('java', IDEM_JAVA)}
{code('text', IDEM_OUT)}
<p>Scenariusz był identyczny: zapis, <code>kill -9</code>, restart, ponowne wydanie joba po timeoucie. Tym razem drugie wykonanie wykryło istniejący wpis, a proces dostał ten sam <code>paymentId</code>, który powstał za pierwszym razem. Zwrócenie pierwszego wyniku jest ważne: gdyby worker przy duplikacie wygenerował nowy identyfikator, proces miałby numer płatności, której w systemie nie ma.</p>
<h3>Sprawdzone: kiedy klucz joba się zmienia</h3>
<p>Tekst wyżej ostrzega, że klucz joba nie jest dobrym kluczem idempotencji w każdej sytuacji. Sprawdziłem to: po niepowodzeniu z pozostałymi ponowieniami job miał ten sam klucz, ale po modyfikacji instancji (zakończenie zadania i ponowna aktywacja przez <code>POST /v2/process-instances/{{key}}/modification</code>) powstał nowy job z nowym kluczem, a stary przestał istnieć.</p>
{code('text', KEY_OUT)}
<p>Modyfikacja instancji to typowa czynność przy naprawianiu spraw w Operate. Worker, który używa klucza joba jako klucza idempotencji, po takiej naprawie wykona operację drugi raz. Klucz z identyfikatora biznesowego i nazwy kroku przeżywa modyfikację, ponowienia i restart workera.</p>
""",
# 3
f"""
<h3>Sprawdzone: obie kolejności w praktyce</h3>
<p>Tabelę kolejności sprawdziłem dwoma workerami zapisującymi wysyłkę. Kolumna adresu ma ograniczenie <code>NOT NULL</code>, a obie instancje uruchomiłem bez adresu, więc zapis w bazie musi się nie udać. Pierwszy worker najpierw kończy joba, potem zapisuje. Drugi zapisuje w transakcji Springa, a joba kończy starter po powrocie z metody.</p>
{code('java', WRONG_JAVA)}
{code('text', WRONG_OUT)}
<p>Różnica jest wyraźna. Przy złej kolejności proces doszedł do końca, a wysyłki w bazie nie ma. Starter złapał wyjątek i próbował zgłosić niepowodzenie, ale job już nie istniał, więc jedynym śladem jest ostrzeżenie w logu. Nikt tej sprawy nie ponowi, bo z punktu widzenia silnika nic złego się nie stało. Przy dobrej kolejności zapis się nie udał, transakcja została wycofana, job dostał trzy próby i skończył się incydentem z czytelnym komunikatem o brakującym adresie. Sprawa czeka w Operate na poprawienie danych.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Ręczne kończenie odwraca kolejność bez ostrzeżenia</b></div><p>Przy <code>autoComplete = false</code> łatwo napisać kod, który najpierw zgłasza wynik, „bo przecież już wiemy, że się udało”. Zasada jest prosta: polecenie zakończenia joba jest zawsze ostatnią instrukcją po wszystkich zapisach, które muszą się udać.</p></aside>
<p>Transakcja wokół metody workera ma jeszcze jedną zaletę: gdy worker zapisuje kilka tabel, wyjątek w połowie cofa wszystkie zapisy, więc ponowienie zaczyna od czystego stanu. Nie chroni jednak przed scenariuszem z poprzedniej lekcji, gdy transakcja się zatwierdziła, a zakończenie joba nie doszło do silnika. Na to nadal potrzebna jest idempotencja.</p>
""",
# 4
f"""
<h3>Kompensacja w Zeebe: równolegle</h3>
<p>W module 8 sprawdziłem na klastrze, jak Zeebe wykonuje kompensację, i wynik ma znaczenie dla projektowania sagi. Gdy zdarzenie rzucające kompensację nie wskazuje konkretnej czynności, silnik uruchamia procedury kompensacyjne wszystkich zakończonych czynności w zakresie naraz, a nie w odwrotnej kolejności. Zdarzenie rzucające czeka, aż wszystkie się zakończą.</p>
<table><thead><tr><th>Pytanie</th><th>Odpowiedź w Zeebe 8.10</th></tr></thead><tbody>
<tr><td>W jakiej kolejności ruszają kompensacje?</td><td>wszystkie jednocześnie</td></tr>
<tr><td>Kiedy proces idzie dalej?</td><td>gdy zakończą się wszystkie procedury kompensacyjne</td></tr>
<tr><td>Czy można wymusić kolejność?</td><td>tak, rzucając kompensację dla konkretnych czynności po kolei (atrybut <code>activityRef</code>)</td></tr>
</tbody></table>
<p>W praktyce oznacza to, że procedury kompensacyjne nie mogą zakładać, że inne kroki już zostały cofnięte. Zwrot płatności nie może wymagać, by rezerwacja była już zwolniona, i odwrotnie. Jeśli kolejność jest naprawdę potrzebna, na przykład najpierw trzeba anulować wysyłkę, a dopiero potem zwrócić pieniądze, model musi to powiedzieć wprost: dwa zdarzenia rzucające kompensację jedno po drugim, każde z <code>activityRef</code> wskazującym jedną czynność.</p>
<p>Sprawdziłem to na tym samym procesie podróży co w module 8, zastępując jedno zdarzenie rzucające trzema, z <code>activityRef</code> kolejno na samochód, hotel i lot. Za każdym razem dostępny był tylko jeden job kompensujący, a następny pojawiał się dopiero po zakończeniu poprzedniego.</p>
{code('xml', SEQ_XML)}
{code('text', SEQ_OUT)}
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Kolejność ze specyfikacji</b></div><p>Specyfikacja BPMN i Camunda 7 wykonują kompensację w odwrotnej kolejności wykonania czynności. Saga przeniesiona z C7, która po cichu polegała na tej kolejności, w C8 zadziała inaczej. To jedna z rzeczy do sprawdzenia przy migracji.</p></aside>
<h3>Idempotentna kompensacja</h3>
<p>Procedury kompensacyjne to zwykłe zadania serwisowe z jobami, więc podlegają tej samej gwarancji „co najmniej raz”. Zwrot płatności wykonany dwa razy to strata, dokładnie jak podwójne obciążenie. Klucz idempotencji z identyfikatorem biznesowym (<code>A-1001-refund</code>) chroni oba kierunki sagi tą samą techniką.</p>
""",
# 5
f"""
<h3>Sprawdzone: SIGKILL brokera pod obciążeniem</h3>
<p>Obietnicę „zatwierdzone dane nie giną” sprawdziłem na osobnym klastrze z PostgreSQL jako secondary storage, żeby wyniki przetrwały restart. Osiem wątków tworzyło instancje bez przerwy i zapisywało każdy potwierdzony klucz. Po trzech sekundach zabiłem kontener sygnałem SIGKILL (<code>docker kill</code>), a po kolejnych trzech uruchomiłem go ponownie.</p>
{code('text', CRASH_PY)}
<p>Wszystkie 1238 instancji, które klient dostał z potwierdzeniem, istniały po restarcie. Ciekawsza jest druga liczba: 7 z 280 żądań, które po stronie klienta skończyły się błędem połączenia, mimo to utworzyło instancję. Silnik zdążył zapisać polecenie, ale odpowiedź nie dotarła, bo proces zginął. Klient nie ma jak odróżnić „nie utworzono” od „utworzono, ale nie usłyszałem”.</p>
<table><thead><tr><th>Wynik żądania po stronie klienta</th><th>Stan w klastrze</th></tr></thead><tbody>
<tr><td>potwierdzenie z kluczem</td><td>instancja istnieje, zawsze (1238 z 1238)</td></tr>
<tr><td>błąd połączenia</td><td>zwykle brak instancji, ale czasem istnieje (7 z 280)</td></tr>
</tbody></table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Ponawianie startu też potrzebuje idempotencji</b></div><p>Aplikacja, która po błędzie sieci po prostu ponawia utworzenie instancji, w takiej sytuacji utworzy duplikat. Ochroną jest Business ID z włączoną unikalnością (moduł 6): powtórzony start z tym samym identyfikatorem dostaje 409 zamiast drugiej instancji, a klient wie, że pierwsza próba się udała.</p></aside>
<p>Ten test domyka obraz z całego modułu. Klaster dotrzymał słowa co do zatwierdzonych danych, a jedyne niejasności powstały na granicy, gdzie odpowiedź nie dotarła: przy starcie instancji po stronie klienta i przy zakończeniu joba po stronie workera. W obu miejscach rozwiązanie jest to samo: stały klucz biznesowy, po którym powtórzenie da się rozpoznać.</p>
""",
]

EN = [
# 1
f"""
<h3>Checked: kill -9 in the middle of the work</h3>
<p>The first scenario on the list is easy to reproduce. I wrote a worker that records a card charge in a database (H2 in a file) and then waits another 3 seconds, for example for a confirmation from the payment provider. The job timeout is 5 seconds. One second after the write I killed the application process with <code>kill -9</code>, giving it no chance to clean up, and started it again.</p>
{code('java', NAIVE_JAVA)}
{code('text', CRASH_OUT)}
<p>The result is exactly what the "at least once" guarantee announces. The engine did not receive a completion, after the timeout it handed the same job (the same key) to the new application instance, and that charged the card a second time. The process completed successfully and nothing in Operate points to a problem. The only trace is in the database: two rows with the same order and the same job key, 10 seconds apart.</p>
<table><thead><tr><th>What you see</th><th>Where</th></tr></thead><tbody>
<tr><td>process completed, one execution of the task</td><td>Operate</td></tr>
<tr><td>two writes with the same job key</td><td>the worker's database</td></tr>
<tr><td>two "charged" entries for one order</td><td>the worker's log</td></tr>
<tr><td>one <code>timed out</code> event for the job type</td><td>cluster metrics</td></tr>
</tbody></table>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Store the job key next to the effect</b></div><p>A column with the job key costs little, and one query (<code>GROUP BY job_key HAVING COUNT(*) > 1</code>) finds every double execution. It is the simplest way to learn about missing idempotency from your own data rather than from a customer.</p></aside>
""",
# 2
f"""
<h3>The same test with an idempotency key</h3>
<p>The second worker differs in one thing: it stores the operation under a key built from the order number and the step name, and the column with that key is the table's primary key. A repeated call does not create a second charge; it reads the first result and returns it to the process.</p>
{code('java', IDEM_JAVA)}
{code('text', IDEM_OUT)}
<p>The scenario was identical: write, <code>kill -9</code>, restart, the job handed out again after the timeout. This time the second execution found the existing entry, and the process got the same <code>paymentId</code> that was created the first time. Returning the first result matters: had the worker generated a new id on a duplicate, the process would hold the number of a payment that does not exist in the system.</p>
<h3>Checked: when the job key changes</h3>
<p>The text above warns that the job key is not a good idempotency key in every situation. I checked it: after a failure with retries left the job kept the same key, but after an instance modification (terminating the task and activating it again with <code>POST /v2/process-instances/{{key}}/modification</code>) a new job with a new key was created, and the old one no longer existed.</p>
{code('text', KEY_OUT)}
<p>Instance modification is a typical step when fixing cases in Operate. A worker that uses the job key as its idempotency key will run the operation a second time after such a fix. A key made of the business id and the step name survives modification, retries and a worker restart.</p>
""",
# 3
f"""
<h3>Checked: both orders in practice</h3>
<p>I checked the ordering table with two workers that store a shipment. The address column has a <code>NOT NULL</code> constraint, and I started both instances without an address, so the database write has to fail. The first worker completes the job first and writes afterwards. The second writes in a Spring transaction, and the starter completes the job after the method returns.</p>
{code('java', WRONG_JAVA)}
{code('text', WRONG_OUT)}
<p>The difference is clear. With the wrong order the process reached the end and there is no shipment in the database. The starter caught the exception and tried to report a failure, but the job no longer existed, so the only trace is a warning in the log. Nobody will retry this case, because from the engine's point of view nothing went wrong. With the right order the write failed, the transaction was rolled back, the job got three attempts and ended in an incident with a readable message about the missing address. The case waits in Operate for the data to be fixed.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Manual completion reverses the order without warning</b></div><p>With <code>autoComplete = false</code> it is easy to write code that reports the result first, "because we already know it worked". The rule is simple: the complete command is always the last statement, after every write that must succeed.</p></aside>
<p>A transaction around the worker method has one more advantage: when the worker writes several tables, an exception halfway rolls back all the writes, so a retry starts from a clean state. It does not, however, protect against the scenario from the previous lesson, where the transaction committed and the completion never reached the engine. That still needs idempotency.</p>
""",
# 4
f"""
<h3>Compensation in Zeebe: in parallel</h3>
<p>In module 8 I checked on a cluster how Zeebe performs compensation, and the result matters for saga design. When the event that throws compensation does not name a specific activity, the engine starts the compensation handlers of all completed activities in the scope at once, not in reverse order. The throwing event waits until all of them have finished.</p>
<table><thead><tr><th>Question</th><th>Answer in Zeebe 8.10</th></tr></thead><tbody>
<tr><td>In what order do compensations start?</td><td>all at the same time</td></tr>
<tr><td>When does the process continue?</td><td>when all compensation handlers have finished</td></tr>
<tr><td>Can an order be enforced?</td><td>yes, by throwing compensation for specific activities one after another (the <code>activityRef</code> attribute)</td></tr>
</tbody></table>
<p>In practice this means compensation handlers must not assume that other steps have already been undone. A refund must not require the reservation to be released already, and the other way round. If the order really matters, for example the shipment has to be cancelled before the money is returned, the model has to say so explicitly: two compensation throw events one after another, each with an <code>activityRef</code> pointing at one activity.</p>
<p>I checked this on the same trip process as in module 8, replacing the single throwing event with three, with <code>activityRef</code> pointing at the car, the hotel and the flight in turn. Each time only one compensation job was available, and the next one appeared only after the previous one had finished.</p>
{code('xml', SEQ_XML)}
{code('text', SEQ_OUT)}
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>The order from the specification</b></div><p>The BPMN specification and Camunda 7 run compensation in the reverse order in which the activities were executed. A saga moved from C7 that silently relied on this order will behave differently in C8. It is one of the things to check during a migration.</p></aside>
<h3>Idempotent compensation</h3>
<p>Compensation handlers are ordinary service tasks with jobs, so they fall under the same "at least once" guarantee. A refund executed twice is a loss, just like a double charge. An idempotency key with the business id (<code>A-1001-refund</code>) protects both directions of the saga with the same technique.</p>
""",
# 5
f"""
<h3>Checked: SIGKILL of the broker under load</h3>
<p>I checked the promise "committed data is not lost" on a separate cluster with PostgreSQL as secondary storage, so the results would survive a restart. Eight threads created instances non-stop and recorded every acknowledged key. After three seconds I killed the container with SIGKILL (<code>docker kill</code>), and three seconds later started it again.</p>
{code('text', CRASH_PY)}
<p>All 1238 instances the client received an acknowledgement for existed after the restart. The second number is more interesting: 7 out of 280 requests that ended with a connection error on the client side created an instance anyway. The engine managed to write the command, but the answer never arrived because the process died. The client has no way to tell "not created" from "created, but I did not hear back".</p>
<table><thead><tr><th>Request result on the client side</th><th>State in the cluster</th></tr></thead><tbody>
<tr><td>acknowledgement with a key</td><td>the instance exists, always (1238 of 1238)</td></tr>
<tr><td>connection error</td><td>usually no instance, but sometimes it exists (7 of 280)</td></tr>
</tbody></table>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Retrying a start needs idempotency too</b></div><p>An application that simply retries creating an instance after a network error will create a duplicate in this situation. The protection is a Business ID with uniqueness switched on (module 6): a repeated start with the same id gets 409 instead of a second instance, and the client knows the first attempt succeeded.</p></aside>
<p>This test completes the picture of the whole module. The cluster kept its word about committed data, and the only uncertainty arose at the boundary where an answer did not arrive: at instance start on the client side and at job completion on the worker side. In both places the solution is the same: a stable business key by which a repetition can be recognised.</p>
""",
]
