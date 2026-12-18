M = dict(
n=17, t="Camunda 7 w architekturze mikroserwisowej", short="Mikroserwisy i SAGA", track="Microservices",
intro="Gdzie umieścić silnik w świecie mikroserwisów, orkiestracja kontra choreografia, integracja przez kolejki, SAGA z kompensacją, outbox i idempotencja.",
lessons=[
("Gdzie postawić silnik", r"""
<p>Trzy wzorce spotykane w projektach C7:</p>
<p><strong>A. Silnik embedded w każdym serwisie, który ma proces</strong> („process per service”)</p>
<pre><code class="language-text"> order-service (Spring Boot + C7 + schemat camunda_order)
 payment-service (Spring Boot + C7 + schemat camunda_payment)
 shipping-service (bez procesu)
</code></pre>
<ul>
<li>Każdy zespół jest właścicielem swojego procesu end-to-end w swojej domenie. Procesy komunikują się <strong>komunikatami</strong> (Kafka/RabbitMQ/REST), nie przez call activity.</li>
<li>Plusy: autonomia zespołów, wspólna transakcja z danymi serwisu, niezależne wdrożenia.</li>
<li>Minusy: wiele silników i baz do utrzymania, brak jednego Cockpitu (każdy serwis ma swój albo żaden), trudniejszy obraz end-to-end (stąd Optimize/własne dashboardy).</li>
</ul>
<p><strong>B. Centralny silnik + external tasks</strong> („remote engine”)</p>
<ul>
<li>Jeden silnik (Camunda Run lub dedykowana aplikacja), serwisy to workery na topicach.</li>
<li>Plusy: jeden Cockpit, jedna baza, workery w dowolnych językach.</li>
<li>Minusy: centralny komponent (zespół platformowy, wąskie gardło organizacyjne), brak transakcji z danymi serwisów.</li>
</ul>
<p><strong>C. Hybryda</strong> – embedded dla serwisów z logiką „blisko danych”, a orkiestracja end-to-end w centralnym silniku.</p>
<p>Rekomendacja Camundy z epoki C7: zacząć od embedded w serwisie, który posiada dany proces biznesowy; centralny silnik tylko, gdy jest zespół platformowy i potrzeba wspólnego monitoringu.</p>
"""),
("Orkiestracja vs choreografia", r"""
<ul>
<li><strong>Choreografia</strong> – serwisy reagują na zdarzenia innych (event-driven), brak centralnego „dyrygenta”. Łatwe na początku, trudne w utrzymaniu: logika procesu rozproszona, trudno odpowiedzieć „gdzie jest zamówienie X” i obsłużyć timeouty.</li>
<li><strong>Orkiestracja</strong> – jeden komponent (proces BPMN) wydaje polecenia i czeka na wyniki; widoczność, timeouty, kompensacje w modelu.</li>
</ul>
<p>Typowy kompromis: <strong>orkiestracja wewnątrz domeny, choreografia (zdarzenia) między domenami</strong>. Proces w order-service orkiestruje płatność i wysyłkę przez komendy/zdarzenia na Kafce.</p>
"""),
("Integracja przez kolejki", r"""
<p><strong>Wychodzące</strong> (proces → serwis): send task / service task z delegatem publikującym komendę na topic + receive task na odpowiedź. Pamiętaj o wyścigu z modułu 10 (odpowiedź przed commitem).</p>
<pre><code class="language-text">[Wyślij komendę ChargePayment] ─► (Odbierz PaymentCharged) ─► ...
        └─ asyncBefore, outbox                 └─ boundary timer PT10M → eskalacja
</code></pre>
<p><strong>Przychodzące</strong> (serwis → proces): listener Kafki koreluje komunikat:</p>
<pre><code class="language-java">@KafkaListener(topics = &quot;payment-events&quot;)
public void onPaymentEvent(PaymentEvent e) {
  try {
    runtimeService.createMessageCorrelation(&quot;PaymentCharged&quot;)
        .processInstanceBusinessKey(e.orderId())
        .setVariable(&quot;paymentId&quot;, e.paymentId())
        .correlate();
  } catch (MismatchingMessageCorrelationException ex) {
    // instancja jeszcze nie czeka (wyścig) albo już nie czeka (duplikat)
    // → retry z backoffem / DLQ / log i ignoruj duplikat
    throw ex;
  }
}
</code></pre>
<p>Najważniejsze decyzje projektowe:</p>
<ul>
<li><strong>Klucz korelacji</strong>: business key vs zmienna (<code>processInstanceVariableEquals</code>) – business key jest indeksowany i szybszy.</li>
<li><strong>Duplikaty</strong>: Kafka daje at-least-once → druga korelacja tego samego zdarzenia trafi w próżnię (<code>Mismatching...</code>) – trzeba to odróżnić od wyścigu (np. przez stan w bazie domenowej).</li>
<li><strong>Kolejność</strong>: komunikaty mogą przyjść w innej kolejności niż oczekuje model → event-based gateway, nieprzerywające event subprocessy, bufor.</li>
</ul>
"""),
("Transactional outbox", r"""
<p>Problem: delegat zapisuje stan (w transakcji silnika) i publikuje komendę na Kafkę. Jeśli publikacja się uda, a transakcja wycofa – świat zewnętrzny dostał komendę „z przyszłości, która nie nastąpiła”. Jeśli odwrotnie – komenda zginie.</p>
<p><strong>Outbox</strong>: delegat zapisuje komunikat do tabeli <code>outbox</code> <strong>w tej samej transakcji</strong> co stan procesu (wspólna DataSource – zaleta C7!), a osobny proces (poller, Debezium/CDC) publikuje z outboxa na Kafkę.</p>
<pre><code class="language-java">public void execute(DelegateExecution ex) {
  outboxRepository.save(new OutboxMessage(&quot;payment-commands&quot;,
      ex.getProcessBusinessKey(), toJson(new ChargePayment(...))));
  // commit razem z przesunięciem procesu – atomowo
}
</code></pre>
<p>Alternatywa prostsza: <code>TransactionSynchronizationManager.registerSynchronization(afterCommit → send)</code> – bez gwarancji przy padzie po commicie, ale często wystarczająca.</p>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>Outbox po stronie silnika nie jest możliwy (brak wspólnej transakcji z brokerem). Typowe podejście: worker wykonuje zapis/wysyłkę idempotentnie i dopiero potem <code>complete</code>; przy awarii job zostanie ponowiony. Komunikaty zwrotne publikuje się z TTL, więc wyścig „odpowiedź przed subskrypcją” znika.</p></aside>
"""),
("SAGA z kompensacją", r"""
<p>SAGA = długa transakcja biznesowa złożona z lokalnych transakcji w różnych serwisach, z <strong>akcjami kompensującymi</strong> zamiast globalnego rollbacku. BPMN w C7 zapisuje ją wprost:</p>
<figure data-rep="1" class="vis diag"><svg viewBox="0 0 810 280" role="img"><defs><marker id="fm17" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--mute)"/></marker></defs><rect class="bx" x="10" y="20" width="790" height="250" rx="8" stroke-dasharray="5 4"/><path class="ln" d="M190 87H238" marker-end="url(#fm17)"/><path class="ln" d="M390 87H438" marker-end="url(#fm17)"/><path class="ln" d="M140 127V178" stroke-dasharray="5 4" marker-end="url(#fm17)"/><path class="ln" d="M340 127V178" stroke-dasharray="5 4" marker-end="url(#fm17)"/><path class="ln" d="M560 127V167H618" marker-end="url(#fm17)"/><text class="mu" x="495" y="171" text-anchor="middle">PAYMENT_FAILED</text><path class="ln" d="M700 194V240H232" stroke-dasharray="5 4" marker-end="url(#fm17)"/><text class="mu" x="470" y="258" text-anchor="middle">kompensacja w odwrotnej kolejności: najpierw lot, potem hotel</text><rect class="bx" x="40" y="60" width="150" height="54" rx="8"/><text x="115.0" y="90.5" text-anchor="middle" font-weight="600">Rezerwuj hotel</text><rect class="bx" x="240" y="60" width="150" height="54" rx="8"/><text x="315.0" y="90.5" text-anchor="middle" font-weight="600">Rezerwuj lot</text><rect class="bx" x="440" y="60" width="150" height="54" rx="8"/><text x="515.0" y="90.5" text-anchor="middle" font-weight="600">Obciąż kartę</text><rect class="bx2" x="40" y="180" width="150" height="50" rx="8"/><text x="115.0" y="199.0" text-anchor="middle" font-weight="600">Anuluj hotel</text><text class="mu" x="115.0" y="218.0" text-anchor="middle">handler kompensacji</text><rect class="bx2" x="240" y="180" width="150" height="50" rx="8"/><text x="315.0" y="199.0" text-anchor="middle" font-weight="600">Anuluj lot</text><text class="mu" x="315.0" y="218.0" text-anchor="middle">handler kompensacji</text><rect class="bx3" x="620" y="140" width="165" height="54" rx="8"/><text x="702.5" y="161.0" text-anchor="middle" font-weight="600">throw compensation</text><text class="mu" x="702.5" y="180.0" text-anchor="middle">zdarzenie pośrednie</text><text x="30" y="44" font-weight="700">Podróż (podproces)</text><circle cx="140" cy="114" r="12" class="bx" style="stroke-width:1.4"/><text x="140" y="118.5" text-anchor="middle" style="font-size:11px" class="mu">«</text><circle cx="340" cy="114" r="12" class="bx" style="stroke-width:1.4"/><text x="340" y="118.5" text-anchor="middle" style="font-size:11px" class="mu">«</text><circle cx="560" cy="114" r="12" class="bx" style="stroke-width:1.4"/><text x="560" y="118.5" text-anchor="middle" style="font-size:11px" class="mu">⚡</text></svg><figcaption>SAGA w jednym podprocesie. Odmowa płatności to błąd BPMN złapany na zadaniu; zdarzenie kompensacji uruchamia handlery tylko tych kroków, które się zakończyły, od ostatniego do pierwszego.</figcaption></figure>
<ul>
<li>Każdy krok mający efekt w innym systemie ma handler kompensacji.</li>
<li>Błąd biznesowy (np. odmowa płatności) → zdarzenie kompensacji → silnik wykonuje handlery <strong>tylko dla ukończonych kroków</strong>, w odwrotnej kolejności.</li>
<li>Kompensacje muszą być idempotentne i „zawsze w końcu się udać” (retry, incydent, obsługa ręczna).</li>
<li>Alternatywnie: transaction subprocess + cancel end event (moduł 10).</li>
<li>To klasyczny wzorzec SAGA z Camundą jako orkiestratorem, szeroko opisany m.in. w książce Bernda Rückera „Practical Process Automation”.</li>
</ul>
"""),
("Idempotencja, timeouty i odporność", r"""
<p>Checklista mikroserwisowego C7:</p>
<ul>
<li><strong>Idempotentne kroki</strong> – klucz idempotencji (business key + ID aktywności/instancji), deduplikacja po stronie odbiorcy.</li>
<li><strong>Timeouty biznesowe</strong> w modelu – boundary timer na oczekiwaniu na odpowiedź (eskalacja, ponowienie komendy, ścieżka ręczna).</li>
<li><strong>Retry techniczne</strong> – <code>failedJobRetryTimeCycle</code> z backoffem, potem incydent.</li>
<li><strong>Circuit breaker</strong> po stronie delegata/workera (Resilience4j) – nie zalewać padniętego systemu retry'ami z setek instancji.</li>
<li><strong>Brak call activity między serwisami</strong> – call activity działa tylko w obrębie jednego silnika; między serwisami komunikaty.</li>
<li><strong>Wersjonowanie kontraktów</strong> komunikatów (zmienne/payload) – instancje żyją dłużej niż wersje API.</li>
<li><strong>Obserwowalność end-to-end</strong> – correlation ID w MDC (business key), Optimize lub zdarzenia historii do wspólnego magazynu.</li>
</ul>
"""),
],
quiz=[
("Dlaczego call activity nie nadaje się do wywołania procesu innego mikroserwisu z osobnym silnikiem C7?", ["Bo jest wolne", "Bo call activity działa tylko w obrębie jednego silnika (jednej bazy) – między silnikami trzeba komunikatów", "Bo nie przekazuje zmiennych", "Bo nie wspiera wersjonowania"], 1, "Call activity tworzy podinstancję w tym samym silniku. Silniki różnych serwisów nic o sobie nie wiedzą."),
("Jaki problem rozwiązuje transactional outbox w delegacie C7?", ["Atomowość między przesunięciem procesu/zapisem danych a publikacją komunikatu – komunikat wyjdzie tylko, jeśli transakcja się zatwierdziła", "Szybkość wysyłki komunikatów", "Kolejność komunikatów w Kafce", "Szyfrowanie komunikatów"], 0, "Zapis do tabeli outbox w tej samej transakcji, a publikacja osobno – brak „duchów” i zgubionych komunikatów."),
("Listener Kafki dostaje MismatchingMessageCorrelationException. Jakie dwie przyczyny trzeba rozróżnić?", ["Brak sieci i brak bazy", "Wyścig (instancja jeszcze nie czeka – ponowić) i duplikat (instancja już przeszła dalej – zignorować)", "Błąd licencji i błąd autoryzacji", "Zły typ zmiennej i zły tenant"], 1, "Ten sam wyjątek ma dwie zupełnie różne przyczyny wymagające różnej reakcji."),
("Jak w BPMN C7 wyrazić SAGA?", ["Przez parallel gateway", "Przez kroki z compensation boundary events i handlerami, wyzwalane zdarzeniem kompensacji po błędzie biznesowym", "Przez multi-instance", "Przez timer start event"], 1, "Kompensacja BPMN to naturalny zapis SAGA: cofnięcie ukończonych kroków w odwrotnej kolejności."),
("Jaki model wdrożenia C7 daje każdemu zespołowi autonomię i wspólną transakcję z danymi serwisu?", ["Centralny silnik + external tasks", "Embedded engine w serwisie, który jest właścicielem procesu", "Shared engine na WildFly", "Camunda Run"], 1, "Embedded engine w serwisie daje autonomię i transakcyjność, kosztem wielu silników do utrzymania."),
],
mins=[4, 4, 5, 4, 4, 4],
qmin=3,
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm17_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
M['mins'] = [n + _X['extra'](_X['PL'][i]) for i, n in enumerate(M['mins'])]
