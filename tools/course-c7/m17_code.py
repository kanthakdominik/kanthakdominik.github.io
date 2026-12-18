import html, re


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


def extra(h):
    if not h:
        return 0
    words = len(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).split())
    return round(words / 90 + h.count('<pre>') * 1.5)


OUTBOX_MODEL = """
m17<mode>: start -> send (${directPublish} or ${outboxWrite}) -> reserve (${m17after}) -> receive task "PaymentCharged" -> end
no async anywhere: start, send and reserve run in ONE transaction
reserve throws IllegalStateException("inventory service timeout") when failAfter = true
"""

OUTBOX_JAVA = """
/** "publishes" immediately: a separate transaction stands for a Kafka send */
@Component("directPublish") public static class Direct implements JavaDelegate {
  public void execute(DelegateExecution x) {
    NEW.executeWithoutResult(s ->                                  // PROPAGATION_REQUIRES_NEW
        J.update("insert into m17_published(bk, cmd) values (?, 'ChargePayment')", x.getProcessBusinessKey()));
  }
}
/** writes to the outbox in the engine transaction */
@Component("outboxWrite") public static class Outbox implements JavaDelegate {
  public void execute(DelegateExecution x) {
    J.update("insert into m17_outbox(bk, cmd) values (?, 'ChargePayment')", x.getProcessBusinessKey());
  }
}
"""

OUTBOX_OUT = """
directPublish: start with failing next step -> IllegalStateException: inventory service timeout
directPublish: instance ok exists=1 failed exists=0 | published ok=1 failed=1
outboxWrite:   start with failing next step -> IllegalStateException: inventory service timeout
outboxWrite:   instance ok exists=1 failed exists=0 | outbox ok=1 failed=0

poller (one transaction):
  select id, bk from m17_outbox where not sent order by id for update skip locked limit 100
  update m17_outbox set sent=true where id=?      -> sent 1 row in 4 ms
"""

CORR_OUT = """
first PaymentCharged for B1               -> correlated, instance COMPLETED
the same event again (Kafka redelivery)   -> MismatchingMessageCorrelationException: Cannot correlate message
                                             'PaymentCharged': No process definition or execution matches the parameters
the same with correlateAllWithResult()    -> 0 instances, no exception
event for B2, instance not started yet    -> MismatchingMessageCorrelationException (same message)
event for B3, instance still at the asyncBefore job of "send"
                                          -> MismatchingMessageCorrelationException (same message)
retrying every 500 ms                     -> correlated after 2 attempts
"""

LISTENER_JAVA = """
@KafkaListener(topics = "payment-events")
public void onPaymentEvent(PaymentEvent e) {
  var result = runtimeService.createMessageCorrelation("PaymentCharged")
      .processInstanceBusinessKey(e.orderId())
      .setVariable("paymentId", e.paymentId())
      .correlateAllWithResult();          // 0 = nobody waits: duplicate, too early, or already timed out
  if (result.isEmpty()) {
    if (alreadyHandled(e.orderId(), e.paymentId())) return;     // duplicate: acknowledge and forget
    throw new RetryableException("no instance waits yet");      // too early: let the consumer retry
  }
}
"""

SAGA_MODEL = """
m17trip: hotel -> flight -> car -> charge -> end
  hotel and flight have compensation handlers (undoHotel, undoFlight); car has none
  charge: boundary error PAYMENT_FAILED -> intermediate throw compensation -> end "cancelled"
all steps synchronous, delegate ${saga} logs activity@thread
"""

SAGA_OUT = """
payment fails:
  calls=[hotel@m17, flight@m17, car@m17, charge@m17, undoFlight@m17, undoHotel@m17]
  history=[s, hotel, flight, car, charge, err, comp, undoFlight, undoHotel, cancelled]

payment fails AND undoFlight throws IllegalStateException("airline API down during cancel"):
  ProcessEngineException: Error while handling compensation event EventSubscriptionEntity[... eventType=compensate ...]
  calls=[hotel@m17, flight@m17, car@m17, charge@m17, undoFlight@m17]
  instance exists=0        <- the whole start was rolled back, including the record of the bookings
"""

TIMEOUT_OUT = """
receive task "PaymentCharged" with a boundary timer PT2S -> user task "manual" (candidate group ops)
PT2S timeout on the reply -> manual task for ops after 5106 ms, active=[manual]
late reply after the timeout -> MismatchingMessageCorrelationException: Cannot correlate message 'PaymentCharged' ...
"""
