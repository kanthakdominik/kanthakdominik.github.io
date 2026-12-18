import html, re


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


def extra(h):
    """Reading minutes of an addition (same formula as the Camunda 8 course, no minimum)."""
    if not h:
        return 0
    words = len(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).split())
    return round(words / 90 + h.count('<pre>') * 1.5)


CORR_OUT = """
3 instances of m10pay wait at the message PaymentReceived: ORD-1 (EU), ORD-2 (EU), ORD-3 (US)
M10 A by business key -> resultType=Execution instance bk=...-ORD-1 amount=99
M10 A by variable region=EU -> OK                         (ORD-2 is the only EU instance still waiting)
M10 A correlateAll by region=EU -> 0, by region=US -> 1
M10 A correlateAll for a name nobody waits for -> 0 (no exception)
M10 A correlateStartMessage twice with the same business key -> 2 instances: true, count=2
"""

RACE_JAVA = """
@Component("sender")
public class Sender implements JavaDelegate {
  public void execute(DelegateExecution ex) throws Exception {
    String bk = ex.getProcessBusinessKey();
    Runnable reply = () -> new Thread(() -> {            // "system X" answers after 50 ms
      Thread.sleep(50);
      rs.createMessageCorrelation("Reply").processInstanceBusinessKey(bk).correlate();
    }).start();
    if (afterCommit)
      TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
        public void afterCommit() { reply.run(); }
      });
    else reply.run();
    Thread.sleep(300);                                    // the rest of the transaction
  }
}
// process: send (sender) -> intermediate catch "Reply" -> user task done
"""

RACE_OUT = """
M10 B afterCommit=false: [reply failed: MismatchingMessageCorrelationException: Cannot correlate message
      'Reply': No process definition or execution matches the parameters]
      -> instance waits at reply=true task done=0
M10 B afterCommit=true:  [reply correlated] -> instance waits at reply=false task done=1
"""

SIG_OUT = """
5 instances of m10sig wait at the signal PriceListChanged, m10sigstart has a signal start event
M10 C signal subscriptions before send=6 (incl. the start event) -> recalc tasks=5, new m10sigstart instances=1
M10 C signal nobody listens -> no exception

conditional boundary on user task prep: variableName="status", ${status == 'CANCELLED'}
M10 C after other=1 task=true, after status=PAID task=true,
      after status=CANCELLED state=COMPLETED acts=[s, prep, cancelled, ce]
M10 C conditional with status already CANCELLED at start -> state=COMPLETED acts=[s, prep, cancelled, ce]
"""

ERR_JAVA = """
@Component("thrower")
public class Thrower implements JavaDelegate {
  public void execute(DelegateExecution ex) {
    ex.setVariable("beforeThrow", "set");
    switch ((String) ex.getVariable("mode")) {
      case "bpmn"  -> throw new BpmnError("OUT_OF_STOCK", "no stock for SKU-1");   // caught by a boundary
      case "other" -> throw new BpmnError("UNKNOWN_CODE", "nobody catches this");  // no catching event
      case "tech"  -> throw new IllegalStateException("db down");
      default -> {}
    }
  }
}
// reserve (thrower) --boundary error OUT_OF_STOCK--> backorder ; normal path -> ship
"""

ERR_OUT = """
M10 D mode=ok    -> state=ACTIVE    acts=[start, reserve, ship]               vars={beforeThrow=set, mode=ok}
M10 D mode=bpmn  -> state=ACTIVE    acts=[start, reserve, noStock, backorder] vars={beforeThrow=set, mode=bpmn}
M10 D mode=other -> state=COMPLETED acts=[start, reserve]                     vars={beforeThrow=set, mode=other}
M10 D mode=tech  -> IllegalStateException: db down | history instances=0
"""

ESP_OUT = """
process: parallel pack + invoice; event subprocess "addr" (message AddressChanged, non-interrupting);
         event subprocess "cancel" (message CancelOrder, interrupting)
M10 E after 2x AddressChanged (non-interrupting): tasks=[invoice, pack, updateAddr, updateAddr]
M10 E after CancelOrder (interrupting): tasks=[refund]
      deleted tasks in history=[invoice, pack, updateAddr, updateAddr]
M10 E AddressChanged after cancel -> MismatchingMessageCorrelationException: Cannot correlate message
      'AddressChanged': No process definition or execution matches the parameters
"""

COMP_OUT = """
book1 -> book2 -> book3 -> intermediate throw compensation -> user task after
each bookN has a compensation boundary event associated with undo_bookN (isForCompensation="true")

M10 F compensation: execution order=[book1, book2, book3, undo_book3, undo_book2, undo_book1]
      threads=[m10@n1] state=ACTIVE task=[after]
"""

PL = [
# 1 Korelacja komunikatów
f"""
<h3>Korelacja po kluczu, po zmiennej i do startu</h3>
{code("text", CORR_OUT)}
<p>Korelacja po business key i po zmiennej procesu działa tak, jak opisuje lekcja, ale zapis pokazuje dwie różnice między <code>correlate</code> a <code>correlateAll</code>. Pierwsza metoda wymaga dokładnie jednej pasującej subskrypcji. Druga przyjmuje dowolną liczbę, także zero, i wtedy po prostu zwraca pustą listę. Komunikat dla nieistniejącego klucza zniknął więc bez śladu.</p>
<p>Ostatni wiersz dotyczy komunikatu startowego. Dwa wywołania <code>correlateStartMessage</code> z tym samym business key utworzyły dwie instancje, bo business key nie jest unikalny (moduł 3). Jeśli komunikat startowy może przyjść dwa razy, na przykład z kolejki z dostarczaniem „co najmniej raz”, potrzebne jest własne sprawdzenie przed startem.</p>
""",
# 2 Pułapki korelacji
f"""
<h3>Wyścig odtworzony i naprawiony</h3>
<p>Delegat wysyła zapytanie, a „system X” odpowiada z innego wątku po 50 ms. Transakcja procesu trwa jeszcze 300 ms, zanim instancja dotrze do zdarzenia oczekującego na odpowiedź:</p>
{code("java", RACE_JAVA)}
{code("text", RACE_OUT)}
<p>W pierwszym wariancie odpowiedź przyszła, zanim subskrypcja komunikatu została zatwierdzona w bazie. Korelacja skończyła się wyjątkiem w wątku „systemu X”, a instancja czeka na odpowiedź, która już nigdy nie przyjdzie. Nie ma incydentu ani błędu w procesie; jedyny ślad to wyjątek po stronie nadawcy.</p>
<p>W drugim wariancie wysłanie zostało przesunięte do <code>afterCommit</code>, czyli do chwili, gdy transakcja z subskrypcją jest już zapisana. Odpowiedź trafiła, a instancja doszła do zadania <code>done</code>. To najprostsza naprawa wyścigu, gdy wysyłka i oczekiwanie są w tej samej transakcji. Gdy odpowiedź może przyjść naprawdę wcześnie (na przykład przy asynchronicznym kroku między wysłaniem a czekaniem), potrzebne są ponowienia korelacji po stronie odbiorcy komunikatów.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>W Camundzie 8</b></div><p>Zeebe buforuje komunikaty z TTL, więc ten sam scenariusz działa tam bez <code>afterCommit</code>. Przy migracji z C7 obejścia tego wyścigu można zwykle usunąć.</p></aside>
""",
# 3 Sygnały, warunki, eskalacje, linki
f"""
<h3>Sygnał do wszystkich i zdarzenie warunkowe</h3>
{code("text", SIG_OUT)}
<p>Jeden sygnał obudził pięć czekających instancji i uruchomił nową instancję procesu ze startem sygnałowym. Sygnał bez odbiorców nie zgłasza błędu. To dobre zachowanie dla rozgłaszania, ale literówka w nazwie sygnału nie da żadnego objawu.</p>
<p>Zdarzenie warunkowe z <code>variableName="status"</code> zareagowało tylko na zmianę tej zmiennej. Zmiana innej zmiennej i zmiana statusu na wartość, przy której warunek jest fałszywy, niczego nie wyzwoliły; dopiero „CANCELLED” przerwało zadanie i zakończyło proces ścieżką anulowania. Druga instancja pokazuje, że C7 sprawdza warunek także przy wejściu w aktywność: jeśli status był już „CANCELLED” na starcie, zdarzenie zadziałało od razu. W Camundzie 8 warunek jest sprawdzany tylko przy zmianie zmiennej, więc ten przypadek zachowuje się tam inaczej.</p>
""",
# 4 BpmnError kontra wyjątek techniczny
f"""
<h3>Trzy rodzaje błędu w jednym delegacie</h3>
{code("java", ERR_JAVA)}
{code("text", ERR_OUT)}
<p><code>BpmnError</code> z kodem złapanym przez zdarzenie brzegowe poprowadził proces ścieżką <code>backorder</code>, a zmienna zapisana przed wyjątkiem została, bo transakcja się nie wycofała. Wyjątek techniczny wycofał cały start: nie ma instancji ani historii, zgodnie z modułem 6.</p>
<p>Najgroźniejszy jest środkowy przypadek. <code>BpmnError</code> z kodem, którego nikt nie łapie, nie dał wyjątku ani incydentu. Silnik zakończył instancję jako COMPLETED po zadaniu <code>reserve</code>, a zadanie <code>ship</code> nigdy nie powstało. To samo zachowanie widzieliśmy przy external tasks w module 8. Literówka w kodzie błędu albo nowy kod dodany tylko w kodzie Javy kończy więc procesy po cichu.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Lista kodów błędów</b></div><p>Trzymaj kody <code>BpmnError</code> w jednym miejscu (stałe albo enum) i testuj dla każdego kodu, że proces trafia na ścieżkę obsługi. Raport z instancji zakończonych bez dojścia do zdarzenia końcowego też pomaga wychwycić takie przypadki.</p></aside>
""",
# 5 Event subprocess
f"""
<h3>Nieprzerywający i przerywający na jednej instancji</h3>
{code("text", ESP_OUT)}
<p>Każdy komunikat <code>AddressChanged</code> uruchomił osobną kopię nieprzerywającego podprocesu zdarzeniowego, więc po dwóch komunikatach są dwa zadania <code>updateAddr</code> obok zadań głównego przepływu. Przerywający <code>CancelOrder</code> usunął wszystko w swoim zakresie, łącznie z tymi kopiami, i zostawił tylko <code>refund</code>. Usunięte zadania mają w historii powód <code>deleted</code>.</p>
<p>Po przerwaniu subskrypcja nieprzerywającego podprocesu przestała istnieć i kolejny <code>AddressChanged</code> skończył się wyjątkiem. Nadawca, który nie wie, że zamówienie anulowano, dostaje błąd korelacji, a nie cichą akceptację, co trzeba obsłużyć po jego stronie.</p>
""",
# 6 Kompensacja
f"""
<h3>Kolejność kompensacji w C7</h3>
<p>Trzy kroki rezerwacji z handlerami kompensacji i zdarzenie rzucające kompensację po ostatnim kroku:</p>
{code("text", COMP_OUT)}
<p>C7 wykonał handlery w odwrotnej kolejności, po jednym, w tym samym wątku: najpierw cofnięcie ostatniej rezerwacji, potem przedostatniej, na końcu pierwszej. Zdarzenie rzucające czekało, aż wszystkie się skończą, i dopiero potem proces przeszedł do zadania <code>after</code>. To zachowanie zgodne ze specyfikacją BPMN.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>W Camundzie 8 jest inaczej</b></div><p>W kursie Camunda 8 ten sam model sprawdzony na Zeebe 8.10 uruchomił wszystkie handlery kompensacji równolegle. Jeśli handlery zależą od kolejności (najpierw zwrot płatności, potem anulowanie zamówienia), w C8 trzeba tę kolejność wymodelować jawnie, a przy migracji z C7 sprawdzić każdy proces z kompensacją.</p></aside>
""",
]

EN = [
# 1
f"""
<h3>Correlation by key, by variable and to a start</h3>
{code("text", CORR_OUT)}
<p>Correlation by business key and by process variable works as the lesson describes, but the log shows two differences between <code>correlate</code> and <code>correlateAll</code>. The first method needs exactly one matching subscription. The second accepts any number, including zero, and then simply returns an empty list. The message for a key that does not exist vanished without a trace.</p>
<p>The last line concerns the start message. Two calls of <code>correlateStartMessage</code> with the same business key created two instances, because the business key is not unique (module 3). If a start message can arrive twice, for example from an at-least-once queue, you need your own check before the start.</p>
""",
# 2
f"""
<h3>The race reproduced and fixed</h3>
<p>A delegate sends a request, and "system X" answers from another thread after 50 ms. The process transaction lasts another 300 ms before the instance reaches the event that waits for the answer:</p>
{code("java", RACE_JAVA)}
{code("text", RACE_OUT)}
<p>In the first variant the answer came before the message subscription was committed to the database. Correlation ended with an exception in "system X"'s thread, and the instance waits for an answer that will never come. There is no incident and no error in the process; the only trace is the exception on the sender's side.</p>
<p>In the second variant sending was moved to <code>afterCommit</code>, the moment when the transaction with the subscription is already stored. The answer arrived and the instance reached task <code>done</code>. This is the simplest fix of the race when sending and waiting are in the same transaction. When the answer can come really early (for example with an asynchronous step between sending and waiting), you need correlation retries on the message consumer side.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>In Camunda 8</b></div><p>Zeebe buffers messages with a TTL, so the same scenario works there without <code>afterCommit</code>. When migrating from C7, workarounds for this race can usually be removed.</p></aside>
""",
# 3
f"""
<h3>A signal to everyone and a conditional event</h3>
{code("text", SIG_OUT)}
<p>One signal woke five waiting instances and started a new instance of the process with a signal start. A signal with no receivers reports no error. That is good behaviour for broadcasting, but a typo in the signal name produces no symptom at all.</p>
<p>The conditional event with <code>variableName="status"</code> reacted only to changes of that variable. Changing another variable, and changing the status to a value for which the condition is false, triggered nothing; only "CANCELLED" interrupted the task and ended the process along the cancellation path. The second instance shows that C7 also evaluates the condition on entering the activity: if the status was already "CANCELLED" at start, the event fired at once. In Camunda 8 the condition is checked only when the variable changes, so this case behaves differently there.</p>
""",
# 4
f"""
<h3>Three kinds of error in one delegate</h3>
{code("java", ERR_JAVA)}
{code("text", ERR_OUT)}
<p>A <code>BpmnError</code> with a code caught by a boundary event led the process down the <code>backorder</code> path, and the variable written before the exception stayed, because the transaction did not roll back. The technical exception rolled back the whole start: no instance and no history, as in module 6.</p>
<p>The middle case is the most dangerous. A <code>BpmnError</code> with a code nobody catches gave neither an exception nor an incident. The engine ended the instance as COMPLETED after task <code>reserve</code>, and task <code>ship</code> was never created. We saw the same behaviour with external tasks in module 8. A typo in an error code, or a new code added only in Java code, ends processes silently.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A list of error codes</b></div><p>Keep <code>BpmnError</code> codes in one place (constants or an enum) and test for each code that the process reaches the handling path. A report of instances that ended without reaching an end event also helps catch such cases.</p></aside>
""",
# 5
f"""
<h3>Non-interrupting and interrupting on one instance</h3>
{code("text", ESP_OUT)}
<p>Each <code>AddressChanged</code> message started a separate copy of the non-interrupting event subprocess, so after two messages there are two <code>updateAddr</code> tasks next to the main flow's tasks. The interrupting <code>CancelOrder</code> removed everything in its scope, including those copies, and left only <code>refund</code>. The removed tasks have the reason <code>deleted</code> in history.</p>
<p>After the interruption the subscription of the non-interrupting subprocess no longer existed, and another <code>AddressChanged</code> ended with an exception. A sender that does not know the order was cancelled gets a correlation error rather than silent acceptance, which must be handled on its side.</p>
""",
# 6
f"""
<h3>The order of compensation in C7</h3>
<p>Three booking steps with compensation handlers and an event that throws compensation after the last step:</p>
{code("text", COMP_OUT)}
<p>C7 ran the handlers in reverse order, one at a time, in the same thread: first undoing the last booking, then the one before it, finally the first. The throwing event waited until all of them finished, and only then did the process move to task <code>after</code>. This matches the BPMN specification.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Camunda 8 is different</b></div><p>In the Camunda 8 course the same model, checked on Zeebe 8.10, ran all compensation handlers in parallel. If handlers depend on order (refund the payment first, then cancel the order), in C8 you must model that order explicitly, and when migrating from C7 check every process that uses compensation.</p></aside>
""",
]
