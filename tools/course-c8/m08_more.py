import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


CYCLES = """
# deployed at 17:43:28, checked 12 s later
tcycle  <bpmn:timeCycle>R3/PT2S</bpmn:timeCycle>          3 instances: 17:43:29, 17:43:31, 17:43:33
tcron   <bpmn:timeCycle>0/5 * * * * ?</bpmn:timeCycle>    4 instances: 17:43:30, 17:43:35, 17:43:40, 17:43:45

tdur    <bpmn:timeDuration>PT3S</bpmn:timeDuration>       job after the timer activated 3.5 s after start
"""

TVAR = """
<bpmn:timeDuration>=wait</bpmn:timeDuration>
wait="PT1S"        timer created
wait="P1D"         timer created
wait="3 seconds"   EXTRACT_VALUE_ERROR Invalid duration format '3 seconds' for expression 'wait'.
wait=null          EXTRACT_VALUE_ERROR Expected result of the expression 'wait' to be one of
                   '[DURATION, PERIOD, STRING]', but was 'NULL'.
wait=5             ... but was 'NUMBER'.
"""

TDATE = """
<bpmn:timeDate>=until</bpmn:timeDate>
until="2026-12-17T16:44:01Z"   (an hour ago)   timer fires at once, the next task is active
until="2026-12-17T18:44:01"    (no zone)        EXTRACT_VALUE_ERROR Invalid date-time format
until="2026-12-17"             (date only)      EXTRACT_VALUE_ERROR Invalid date-time format

<bpmn:timeDate>2027-01-01T09:00:00</bpmn:timeDate>          deployment rejected:
    Invalid timer date expression (Invalid date-time format '2027-01-01T09:00:00' ...)
<bpmn:timeDate>2027-01-01T09:00:00+01:00</bpmn:timeDate>    deployed, timer waits

# local time 18:44:20 in Poland = 17:44:20 UTC = "now" at the time of the test
<bpmn:timeDate>=date and time(until)</bpmn:timeDate>                          waits (read as UTC)
<bpmn:timeDate>=date and time(date and time(until), "Europe/Warsaw")</bpmn:timeDate>  fires at once
"""

APPROVE = """
<bpmn:serviceTask id="task"> type "approve"
<bpmn:boundaryEvent id="remind" attachedToRef="task" cancelActivity="false">
  <bpmn:timerEventDefinition><bpmn:timeCycle>R/PT2S</bpmn:timeCycle></bpmn:timerEventDefinition>
</bpmn:boundaryEvent>        -> service task "remind" -> end
<bpmn:boundaryEvent id="timeout" attachedToRef="task">
  <bpmn:timerEventDefinition><bpmn:timeDuration>PT7S</bpmn:timeDuration></bpmn:timerEventDefinition>
</bpmn:boundaryEvent>        -> end "Przeterminowany"
"""

APPROVE_RUN = """
# nobody completes the task; state after 9 s
task TERMINATED, remind COMPLETED x3, rw ACTIVE x3, timeout COMPLETED, te COMPLETED
jobs "remind" waiting: 3
late completion of "approve":  404 NOT_FOUND ... no such job was found
instance state: ACTIVE

# the task is completed after 3 s
task COMPLETED, remind COMPLETED x1, rw ACTIVE x1, e COMPLETED
instance state: ACTIVE
"""

FULFIL_RUN = """
# sub-process "sub" (local variable stage="packing") with two event sub-processes:
#   onSlow:   non-interrupting timer PT2S  -> task "notify-slow"
#   onCancel: interrupting message "cancel-order", key =orderId -> task "refund"
start {"orderId":"Z-1"}, nobody completes "pack"
after 3 s   notify-slow sees: {'stage': 'packing', 'orderId': 'Z-1'}
correlate cancel-order Z-1 {"reason":"customer"}   200
            refund sees:      {'reason': 'customer', 'stage': 'packing', 'orderId': 'Z-1'}
completion of "pack" after the cancel: 404
refund completed
  pack TERMINATED, onSlow COMPLETED, onCancel COMPLETED, sub COMPLETED, e COMPLETED
  instance state: COMPLETED
"""

ESC_RUN = """
# limitchild throws a non-interrupting escalation "LIMIT" and goes on to "child-work"
# limitparent: call activity with a non-interrupting escalation boundary -> "notify-manager"
limitparent  call ACTIVE, caught COMPLETED, mgr ACTIVE
limitchild   ACTIVE (waiting at child-work)

# the same throw in a process with nobody to catch it
limitalone   x COMPLETED, w ACTIVE     no incident
"""

COND_RUN = """
# task "long" with two non-interrupting conditional boundary events:
#   vip:  =priority = "high"
#   late: =now() > date and time(deadline)
start {"priority":"low","deadline": now + 4 s}
after 8 s                          long ACTIVE                  (late did not fire)
PUT variables {"note":"x"}         long ACTIVE                  (unrelated variable)
PUT variables {"deadline": same}   long ACTIVE                  (same value)
PUT variables {"deadline":"2026-12-16T00:00:00Z"}   late COMPLETED, lw ACTIVE

# another instance
PUT variables {"priority":"high"}  vip COMPLETED, fast ACTIVE
"""

TRIP_RUN = """
# flight, hotel, car booked; "charge" throws BPMN error DECLINED
# boundary error -> intermediate throw event compensation
17:47:34.254 pay          TERMINATED
17:47:34.310 payfail      COMPLETED
17:47:34.310 undo         ACTIVE
17:47:34.310 undo_flight  ACTIVE
17:47:34.310 undo_hotel   ACTIVE
17:47:34.310 undo_car     ACTIVE
jobs available at once: cancel-flight yes, cancel-hotel yes, cancel-car yes
"""

IDS = """
<bpmn:compensateEventDefinition/>                  deployment: Cannot invoke
<bpmn:conditionalEventDefinition>...               "String.getBytes(java.nio.charset.Charset)"
                                                   because "value" is null
<bpmn:compensateEventDefinition id="ed1"/>         deployed
"""

PL = [
# 1 ─ Timery
r"""
<h3>Timery sprawdzone na klastrze</h3>
<p>Wszystkie rodzaje definicji z tabeli sprawdziliśmy na krótkich czasach, żeby wynik był widoczny od razu. Zdarzenia startowe z cyklem zaczęły tworzyć instancje zaraz po wdrożeniu:</p>
""" + code('text', CYCLES) + r"""
<p>Cykl <code>R3/PT2S</code> dał dokładnie trzy instancje co dwie sekundy i na tym się skończył. Wyrażenie cron z sekundami tworzy instancję co pięć sekund, wyrównując do pełnych pięciu sekund zegara, i będzie to robić, dopóki proces nie zostanie zastąpiony nową wersją bez timera. Czas trwania liczy się od chwili wejścia tokenu w zdarzenie.</p>
<p>Gdy definicja pochodzi ze zmiennej, błąd ujawnia się dopiero w czasie wykonania, jako incydent na zdarzeniu timera:</p>
""" + code('text', TVAR) + code('text', TDATE) + r"""
<table>
<thead><tr><th>Wartość daty</th><th>Wynik</th></tr></thead>
<tbody>
<tr><td>data w przeszłości ze strefą</td><td>timer odpala od razu</td></tr>
<tr><td>napis bez strefy, w modelu</td><td>wdrożenie odrzucone</td></tr>
<tr><td>napis bez strefy, ze zmiennej</td><td>incydent <code>EXTRACT_VALUE_ERROR</code></td></tr>
<tr><td>sama data, bez godziny</td><td>incydent</td></tr>
<tr><td>wartość <code>date and time</code> bez strefy z FEEL</td><td>przyjęta i liczona w strefie klastra (tu UTC)</td></tr>
<tr><td>wartość z jawną strefą <code>Europe/Warsaw</code></td><td>przyjęta i liczona poprawnie</td></tr>
</tbody>
</table>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Termin w czasie klienta</b></div><p>Jeśli system zewnętrzny przysyła termin bez strefy, nie przekazuj go wprost do timera. Zamień go w FEEL na datę ze strefą klienta, jak w ostatnim przykładzie, albo popraw w workerze. Wtedy zmiana czasu z zimowego na letni też zostanie policzona dobrze.</p></aside>
""",
# 2 ─ Zdarzenia brzegowe
r"""
<h3>Przypomnienia i limit czasu na jednym zadaniu</h3>
<p>Typowy wzorzec „przypominaj, a po terminie zamknij” zbudowaliśmy na zadaniu serwisowym z dwoma timerami brzegowymi: nieprzerywającym cyklem co dwie sekundy i przerywającym limitem siedmiu sekund:</p>
""" + code('xml', APPROVE) + code('text', APPROVE_RUN) + r"""
<ol>
<li><strong>Cykl nieprzerywający odpala wielokrotnie.</strong> Do upływu limitu powstały trzy przypomnienia, każde z własnym jobem.</li>
<li><strong>Timer przerywający kończy zadanie i jego timery.</strong> Po siedmiu sekundach zadanie zostało przerwane, cykl przypomnień zatrzymany, a spóźniony worker dostał 404.</li>
<li><strong>Ścieżki przypomnień żyją dalej.</strong> Instancja nadal jest aktywna, bo trzy joby przypomnień czekają na workera. To samo stało się na ścieżce szczęśliwej: zadanie zakończone po trzech sekundach, a instancja czeka na jedno przypomnienie, które zdążyło powstać.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Proces nie kończy się, póki żyje ścieżka nieprzerywająca</b></div><p>Każde odpalenie zdarzenia nieprzerywającego tworzy nowy token, który musi dojść do końca. Jeśli nikt nie obsługuje jobów przypomnień, instancje zostaną aktywne na zawsze, choć praca jest skończona. Ścieżki przypomnień trzymaj krótkie i upewnij się, że mają działającego workera, albo zakończ je zdarzeniem końcowym przerywającym, gdy główna praca się skończy.</p></aside>
""",
# 3 ─ Podprocesy zdarzeniowe
r"""
<h3>Dwa podprocesy zdarzeniowe w jednym zakresie</h3>
<p>Podproces realizacji zamówienia ma lokalną zmienną <code>stage</code> i dwa podprocesy zdarzeniowe: nieprzerywający timer „pakowanie trwa za długo” i przerywający komunikat anulowania. Pakowanie nigdy się nie kończy, więc oba mają okazję zadziałać:</p>
""" + code('text', FULFIL_RUN) + r"""
<ol>
<li><strong>Obsługa widzi zmienne swojego zakresu.</strong> Zarówno powiadomienie, jak i zwrot pieniędzy dostały <code>stage</code>, lokalną zmienną podprocesu, której zdarzenie brzegowe na podprocesie już by nie zobaczyło.</li>
<li><strong>Zmienne komunikatu trafiają do obsługi.</strong> Zwrot dostał <code>reason</code> z komunikatu anulowania.</li>
<li><strong>Przerywający podproces kończy zakres, a proces idzie dalej.</strong> Po zwrocie podproces zakończył się normalnie i instancja przeszła do swojego zwykłego zdarzenia końcowego, a status instancji to <code>COMPLETED</code>.</li>
</ol>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Anulowanie, które ma zakończyć proces</b></div><p>Skoro po przerywającym podprocesie zdarzeniowym proces wraca na zwykłą ścieżkę, kroki po podprocesie wykonają się także dla anulowanego zamówienia. Gdy anulowanie ma zakończyć całą sprawę, umieść podproces zdarzeniowy na poziomie procesu albo zakończ obsługę zdarzeniem końcowym terminate, a dalsze kroki uzależnij od zmiennej ze statusem.</p></aside>
""",
# 4 ─ Eskalacje i zdarzenia warunkowe
r"""
<h3>Eskalacja z procesu potomnego</h3>
<p>Proces potomny rzuca nieprzerywającą eskalację „LIMIT” i pracuje dalej. Rodzic łapie ją nieprzerywającym zdarzeniem brzegowym na call activity:</p>
""" + code('text', ESC_RUN) + r"""
<p>Obie strony pracują równolegle: dziecko czeka na swoje zadanie, a rodzic powiadamia kierownika, nie przerywając wywołania. Eskalacja, której nikt nie łapie, po prostu przechodzi, bez incydentu. To ważna różnica w porównaniu z błędem BPMN, który bez odbiorcy kończy się incydentem.</p>
<h3>Kiedy warunek jest sprawdzany</h3>
<p>Na długim zadaniu umieściliśmy dwa nieprzerywające zdarzenia warunkowe: jedno na priorytecie, drugie na terminie porównywanym z bieżącym czasem. Potem zmienialiśmy zmienne na różne sposoby:</p>
""" + code('text', COND_RUN) + r"""
<table>
<thead><tr><th>Co się stało</th><th>Czy warunek został sprawdzony</th></tr></thead>
<tbody>
<tr><td>minął termin, nic się nie zmieniło</td><td>nie</td></tr>
<tr><td>zmieniła się zmienna, której warunek nie używa</td><td>nie</td></tr>
<tr><td>zmienna z warunku zapisana z tą samą wartością</td><td>nie</td></tr>
<tr><td>zmienna z warunku zmieniona</td><td>tak, zdarzenie zadziałało</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Warunek z <code>now()</code> działa tylko przy okazji</b></div><p>Warunek „termin minął” zadziałał dopiero wtedy, gdy ktoś zmienił <code>deadline</code>, a nie wtedy, gdy termin rzeczywiście minął. Taki warunek daje wynik zależny od przypadkowych zmian danych. Do reakcji na upływ czasu używaj timera z datą ze zmiennej.</p></aside>
""",
# 5 ─ Kompensacja
r"""
<h3>Saga z trzema rezerwacjami</h3>
<p>Proces podróży rezerwuje lot, hotel i samochód; każde zadanie ma zdarzenie brzegowe kompensacji z aktywnością anulującą. Płatność kończy się błędem BPMN, który prowadzi do zdarzenia rzucającego kompensację. Workerów anulowania celowo nie uruchamiamy, żeby zobaczyć, co silnik tworzy:</p>
""" + code('text', TRIP_RUN) + r"""
<p>Wszystkie trzy aktywności kompensujące wystartowały w tej samej milisekundzie, a ich joby były dostępne naraz. Zeebe nie czeka, aż anulowanie samochodu się skończy, zanim zacznie anulować hotel. Zdarzenie rzucające czeka natomiast, aż wszystkie się zakończą, i dopiero wtedy proces idzie dalej.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Kolejność cofania nie jest gwarantowana</b></div><p>Jeśli anulowanie hotelu musi poprzedzić anulowanie lotu, na przykład bo hotel jest opłacony z punktów lotniczych, kompensacja nie zapewni tej kolejności. Narysuj wtedy cofanie jawnie: zadania anulujące połączone przepływami po kolei na ścieżce obsługi błędu.</p></aside>
<p>Jeszcze jedna obserwacja dla osób, które piszą XML ręcznie lub generują go z kodu. Definicje zdarzeń kompensacji i warunku bez atrybutu <code>id</code> kończą wdrożenie mało czytelnym błędem:</p>
""" + code('text', IDS) + r"""
<p>Modeler zawsze nadaje identyfikatory, więc problem dotyczy tylko modeli tworzonych poza nim. Komunikat nie wskazuje elementu, więc warto o nim pamiętać, zanim zacznie się szukać błędu w treści warunku.</p>
""",
]

EN = [
# 1
r"""
<h3>Timers checked on the cluster</h3>
<p>We checked every kind of definition from the table with short times, so the result shows at once. Start events with a cycle began creating instances right after deployment:</p>
""" + code('text', CYCLES) + r"""
<p>The <code>R3/PT2S</code> cycle gave exactly three instances two seconds apart and then stopped. The cron expression with seconds creates an instance every five seconds, aligned to full five-second marks of the clock, and will keep doing so until the process is replaced by a new version without the timer. A duration counts from the moment the token enters the event.</p>
<p>When the definition comes from a variable, an error only shows at runtime, as an incident on the timer event:</p>
""" + code('text', TVAR) + code('text', TDATE) + r"""
<table>
<thead><tr><th>Date value</th><th>Result</th></tr></thead>
<tbody>
<tr><td>a past date with a zone</td><td>the timer fires at once</td></tr>
<tr><td>a string without a zone, in the model</td><td>deployment rejected</td></tr>
<tr><td>a string without a zone, from a variable</td><td><code>EXTRACT_VALUE_ERROR</code> incident</td></tr>
<tr><td>a date without a time</td><td>incident</td></tr>
<tr><td>a <code>date and time</code> value without a zone from FEEL</td><td>accepted and read in the cluster's zone (here UTC)</td></tr>
<tr><td>a value with an explicit <code>Europe/Warsaw</code> zone</td><td>accepted and computed correctly</td></tr>
</tbody>
</table>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A deadline in the customer's time</b></div><p>If an external system sends a deadline without a zone, do not pass it straight to the timer. Turn it in FEEL into a date with the customer's zone, as in the last example, or fix it in a worker. Daylight saving changes are then computed correctly too.</p></aside>
""",
# 2
r"""
<h3>Reminders and a timeout on one task</h3>
<p>We built the common “remind, then close after the deadline” pattern on a service task with two boundary timers: a non-interrupting cycle every two seconds and an interrupting limit of seven seconds:</p>
""" + code('xml', APPROVE) + code('text', APPROVE_RUN) + r"""
<ol>
<li><strong>A non-interrupting cycle fires repeatedly.</strong> Before the limit ran out, three reminders were created, each with its own job.</li>
<li><strong>The interrupting timer ends the task and its timers.</strong> After seven seconds the task was terminated, the reminder cycle stopped, and the late worker got 404.</li>
<li><strong>Reminder paths live on.</strong> The instance is still active because three reminder jobs wait for a worker. The same happened on the happy path: the task completed after three seconds, and the instance waits for the one reminder that had already been created.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The process does not end while a non-interrupting path lives</b></div><p>Every firing of a non-interrupting event creates a new token that has to reach an end. If nobody handles reminder jobs, instances stay active forever although the work is done. Keep reminder paths short and make sure they have a working worker, or end them with an interrupting end event once the main work is finished.</p></aside>
""",
# 3
r"""
<h3>Two event sub-processes in one scope</h3>
<p>The order fulfilment sub-process has a local variable <code>stage</code> and two event sub-processes: a non-interrupting “packing takes too long” timer and an interrupting cancellation message. Packing never finishes, so both get their chance:</p>
""" + code('text', FULFIL_RUN) + r"""
<ol>
<li><strong>The handler sees its scope's variables.</strong> Both the notification and the refund got <code>stage</code>, the sub-process's local variable, which a boundary event on the sub-process would no longer see.</li>
<li><strong>Message variables reach the handler.</strong> The refund got <code>reason</code> from the cancellation message.</li>
<li><strong>An interrupting event sub-process ends the scope, and the process carries on.</strong> After the refund the sub-process completed normally and the instance went on to its ordinary end event, with instance state <code>COMPLETED</code>.</li>
</ol>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A cancellation that should end the process</b></div><p>Since the process returns to its normal path after an interrupting event sub-process, the steps after the sub-process also run for a cancelled order. When cancellation should end the whole case, place the event sub-process at process level or end the handler with a terminate end event, and make the later steps depend on a status variable.</p></aside>
""",
# 4
r"""
<h3>An escalation from a child process</h3>
<p>The child process throws a non-interrupting “LIMIT” escalation and keeps working. The parent catches it with a non-interrupting boundary event on the call activity:</p>
""" + code('text', ESC_RUN) + r"""
<p>Both sides work in parallel: the child waits at its task and the parent notifies the manager without interrupting the call. An escalation nobody catches simply passes, with no incident. That is an important difference from a BPMN error, which ends in an incident when there is no catcher.</p>
<h3>When a condition is checked</h3>
<p>On a long task we placed two non-interrupting conditional events: one on priority, the other on a deadline compared with the current time. Then we changed variables in various ways:</p>
""" + code('text', COND_RUN) + r"""
<table>
<thead><tr><th>What happened</th><th>Was the condition checked</th></tr></thead>
<tbody>
<tr><td>the deadline passed, nothing changed</td><td>no</td></tr>
<tr><td>a variable not used by the condition changed</td><td>no</td></tr>
<tr><td>a variable from the condition written with the same value</td><td>no</td></tr>
<tr><td>a variable from the condition changed</td><td>yes, the event fired</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A condition with <code>now()</code> only works by accident</b></div><p>The “deadline passed” condition fired only when someone changed <code>deadline</code>, not when the deadline actually passed. Such a condition gives results that depend on incidental data changes. To react to the passing of time, use a timer with a date from a variable.</p></aside>
""",
# 5
r"""
<h3>A saga with three bookings</h3>
<p>The trip process books a flight, a hotel and a car; each task has a compensation boundary event with a cancelling activity. Payment ends with a BPMN error that leads to a compensation throw event. We deliberately do not run the cancellation workers, to see what the engine creates:</p>
""" + code('text', TRIP_RUN) + r"""
<p>All three compensating activities started in the same millisecond, and their jobs were available at once. Zeebe does not wait for the car cancellation to finish before it starts cancelling the hotel. The throw event, however, waits until all of them complete, and only then does the process move on.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The undo order is not guaranteed</b></div><p>If the hotel cancellation must come before the flight cancellation, for example because the hotel was paid with air miles, compensation will not ensure that order. Draw the undo explicitly then: cancelling tasks connected by flows one after another on the error-handling path.</p></aside>
<p>One more observation for anyone who writes XML by hand or generates it from code. Compensation and conditional event definitions without an <code>id</code> attribute make the deployment fail with an unhelpful error:</p>
""" + code('text', IDS) + r"""
<p>The Modeler always assigns ids, so this only affects models created outside it. The message does not name the element, so keep it in mind before you start looking for a mistake in the condition text.</p>
""",
]
