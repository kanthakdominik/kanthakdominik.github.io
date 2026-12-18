M = dict(
n=10, t="Zdarzenia, komunikaty i obsługa błędów", short="Zdarzenia i błędy", track="Java Developer",
intro="Korelacja komunikatów (i jej słynne pułapki), sygnały, warunki, eskalacje, BpmnError kontra wyjątki techniczne, event subprocess, kompensacja i transaction subprocess.",
lessons=[
("Korelacja komunikatów", r"""
<p>Komunikat (message) w C7 to <strong>wywołanie API</strong>, które szuka pasującej subskrypcji w <code>ACT_RU_EVENT_SUBSCR</code> i ją wyzwala. Subskrypcje tworzą: message start event, intermediate message catch, receive task, message boundary event, message start w event subprocess.</p>
<pre><code class="language-java">MessageCorrelationResult r = runtimeService
    .createMessageCorrelation(&quot;PaymentReceived&quot;)        // nazwa z &lt;bpmn:message name=&quot;...&quot;&gt;
    .processInstanceBusinessKey(&quot;ORD-123&quot;)              // zawężenie
    .processInstanceVariableEquals(&quot;orderId&quot;, &quot;123&quot;)    // dodatkowe zawężenie
    .setVariable(&quot;paymentId&quot;, &quot;PAY-9&quot;)                  // zmienne do procesu
    .correlateWithResult();
</code></pre>
<table>
<thead>
<tr>
<th>Metoda</th>
<th>Zachowanie</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>correlate()</code> / <code>correlateWithResult()</code></td>
<td>musi pasować <strong>dokładnie jedna</strong> subskrypcja lub message start event; 0 lub &gt;1 → <code>MismatchingMessageCorrelationException</code></td>
</tr>
<tr>
<td><code>correlateAll()</code></td>
<td>wyzwala wszystkie pasujące (0..n), bez wyjątku przy 0</td>
</tr>
<tr>
<td><code>correlateStartMessage()</code> / <code>startMessageOnly()</code></td>
<td>tylko message start event – tworzy nową instancję</td>
</tr>
<tr>
<td><code>correlateAllWithResult()</code>, <code>correlateAllAsync</code> (batch)</td>
<td>warianty</td>
</tr>
</tbody>
</table>
<p>Ważne: <code>correlate()</code> bierze pod uwagę <strong>zarówno</strong> czekające instancje, <strong>jak i</strong> message start eventy. Jeśli żadna instancja nie czeka, a istnieje proces z message start eventem o tej nazwie – zostanie uruchomiona nowa instancja.</p>
<p>REST: <code>POST /engine-rest/message</code> z <code>messageName</code>, <code>businessKey</code>, <code>correlationKeys</code>, <code>processVariables</code>, <code>resultEnabled</code>, <code>all</code>.</p>
<p>Nazwa message start eventu musi być unikalna wśród najnowszych wersji definicji – deployment drugiego procesu z tym samym message start zostanie odrzucony.</p>
"""),
("Pułapki korelacji: brak buforowania i wyścigi", r"""
<p><strong>C7 nie buforuje komunikatów.</strong> Jeśli komunikat przyjdzie, zanim instancja dotrze do zdarzenia, które na niego czeka – nie ma subskrypcji i:</p>
<ul>
<li><code>correlate()</code> rzuci <code>MismatchingMessageCorrelationException</code>,</li>
<li><code>correlateAll()</code> nic nie zrobi – komunikat zostanie <strong>po cichu zgubiony</strong>.</li>
</ul>
<p>Klasyczny wyścig „send → receive”:</p>
<figure data-rep="1" class="vis diag"><svg viewBox="0 0 800 370" role="img"><defs><marker id="sm13" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--ink)"/></marker></defs><defs><marker id="sm13d" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--mute)"/></marker></defs><rect class="bx2" x="10.0" y="10" width="180" height="36" rx="8"/><text x="100.0" y="33" text-anchor="middle" font-weight="600">Silnik C7 (transakcja)</text><path d="M100.0 46V360" class="ln" stroke-dasharray="3 4" style="stroke-width:1"/><rect class="bx" x="210.0" y="10" width="180" height="36" rx="8"/><text x="300.0" y="33" text-anchor="middle" font-weight="600">System X</text><path d="M300.0 46V360" class="ln" stroke-dasharray="3 4" style="stroke-width:1"/><rect class="bx" x="410.0" y="10" width="180" height="36" rx="8"/><text x="500.0" y="33" text-anchor="middle" font-weight="600">Konsument odpowiedzi</text><path d="M500.0 46V360" class="ln" stroke-dasharray="3 4" style="stroke-width:1"/><rect class="bx" x="610.0" y="10" width="180" height="36" rx="8"/><text x="700.0" y="33" text-anchor="middle" font-weight="600">Baza</text><path d="M700.0 46V360" class="ln" stroke-dasharray="3 4" style="stroke-width:1"/><path d="M104.0 76H294.0" class="ln" style="stroke:var(--ink)" marker-end="url(#sm13)"/><text x="200.0" y="69" text-anchor="middle" style="font-size:12.5px">delegat wysyła zapytanie</text><path d="M100.0 110h28v14h-26" class="ln" style="stroke:var(--ink)" marker-end="url(#sm13)"/><text class="mu" x="134.0" y="120">tworzy subskrypcję „Odpowiedź X” (jeszcze bez commita)</text><path d="M304.0 156H494.0" class="ln" style="stroke:var(--ink)" marker-end="url(#sm13)"/><text x="400.0" y="149" text-anchor="middle" style="font-size:12.5px">odpowiedź po 50 ms</text><path d="M504.0 196H694.0" class="ln" style="stroke:var(--ink)" marker-end="url(#sm13)"/><text x="600.0" y="189" text-anchor="middle" style="font-size:12.5px">correlate(&quot;ReplyX&quot;)</text><path d="M696.0 236H506.0" class="ln" style="stroke:var(--mute)" stroke-dasharray="5 4" marker-end="url(#sm13d)"/><text x="600.0" y="229" text-anchor="middle" style="font-size:12.5px">brak subskrypcji</text><path d="M104.0 276H694.0" class="ln" style="stroke:var(--ink)" marker-end="url(#sm13)"/><text x="400.0" y="269" text-anchor="middle" style="font-size:12.5px">commit</text><path d="M100.0 310h28v14h-26" class="ln" style="stroke:var(--ink)" marker-end="url(#sm13)"/><text class="mu" x="134.0" y="320">subskrypcja widoczna, ale odpowiedź już przepadła</text></svg><figcaption>Wyścig „wyślij, potem odbierz”. Subskrypcja istnieje dopiero po commicie transakcji, a szybka odpowiedź przychodzi wcześniej. correlate() rzuci wyjątek, correlateAll() zgubi komunikat bez śladu.</figcaption></figure>
<p>Delegat wysyła żądanie, a subskrypcja na odpowiedź jest tworzona <strong>w tej samej transakcji</strong> i staje się widoczna dopiero po commicie. Szybka odpowiedź (np. przez Kafkę/webhook) trafia w próżnię.</p>
<p>Rozwiązania stosowane w projektach:</p>
<ol>
<li><strong>Retry korelacji</strong> po stronie konsumenta (np. listener Kafki ponawia z backoffem, dead-letter po N próbach).</li>
<li><strong>Wysyłka po commicie</strong> – <code>TransactionSynchronization.afterCommit</code> / transactional outbox, żeby żądanie wyszło dopiero, gdy subskrypcja istnieje.</li>
<li>Model: <strong>event-based gateway / receive przed wysłaniem</strong> (np. równoległe gałęzie: najpierw subskrypcja, potem wysyłka z <code>asyncBefore</code>).</li>
<li>Własny <strong>bufor komunikatów</strong> (tabela), z której proces sam „dociąga” komunikat po dojściu do zdarzenia.</li>
</ol>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>C8 rozwiązuje to w silniku: komunikat publikuje się z <strong><code>correlationKey</code> i <code>timeToLive</code></strong> – broker go buforuje i dopasuje, gdy subskrypcja się pojawi. Klucz korelacji jest zdefiniowany <strong>w modelu</strong> (<code>zeebe:subscription correlationKey="=orderId"</code>), a nie w zapytaniu. Publikacja komunikatu bez pasującej subskrypcji nie jest błędem. Nie ma też korelacji „po dowolnej zmiennej” jak <code>processInstanceVariableEquals</code>.</p></aside>
"""),
("Sygnały, warunki, eskalacje, linki", r"""
<p><strong>Signal</strong> – rozgłoszenie (broadcast) do <strong>wszystkich</strong> subskrypcji o danej nazwie (instancje i signal start eventy).</p>
<pre><code class="language-java">runtimeService.createSignalEvent(&quot;PriceListChanged&quot;).setVariables(vars).send();
// zawężenie do jednej execution: .executionId(id)
</code></pre>
<p><strong>Conditional event</strong> – wyzwalany, gdy <strong>zmienia się zmienna</strong> i warunek staje się prawdziwy (unikalne dla C7 przez lata).</p>
<pre><code class="language-xml">&lt;bpmn:boundaryEvent id=&quot;Cancelled&quot; attachedToRef=&quot;Prepare&quot; cancelActivity=&quot;true&quot;&gt;
  &lt;bpmn:conditionalEventDefinition camunda:variableName=&quot;cancelled&quot; camunda:variableEvents=&quot;create, update&quot;&gt;
    &lt;bpmn:condition xsi:type=&quot;bpmn:tFormalExpression&quot;&gt;${cancelled == true}&lt;/bpmn:condition&gt;
  &lt;/bpmn:conditionalEventDefinition&gt;
&lt;/bpmn:boundaryEvent&gt;
</code></pre>
<p>Ewaluacja następuje przy zmianie zmiennej w scope zdarzenia (lub przy wejściu w zdarzenie). Conditional start event wyzwala się przez <code>runtimeService.createConditionEvaluation().setVariable(...).evaluateStartConditions()</code>.</p>
<p><strong>Escalation</strong> – sygnał „w górę” do nadrzędnego scope, zwykle <strong>nieprzerywający</strong> (np. podproces zgłasza „potrzebna akceptacja kierownika”, ale dalej pracuje). Wyrzucany zdarzeniem lub z kodu (<code>taskService.handleEscalation</code>).</p>
<p><strong>Link events</strong> – „goto” w obrębie jednego poziomu diagramu (dla czytelności dużych modeli).</p>
<p><strong>Event-based gateway</strong> – czeka na <strong>pierwsze</strong> z kilku zdarzeń (message, timer, signal, conditional), np. „odpowiedź klienta albo 7 dni ciszy”.</p>
"""),
("BpmnError kontra wyjątek techniczny", r"""
<p>To jedno z najważniejszych rozróżnień w C7:</p>
<table>
<thead>
<tr>
<th></th>
<th><code>BpmnError</code></th>
<th>Wyjątek techniczny (<code>RuntimeException</code>)</th>
</tr>
</thead>
<tbody>
<tr>
<td>Znaczenie</td>
<td><strong>biznesowy</strong> wynik alternatywny (brak towaru, odmowa)</td>
<td>awaria (timeout, NPE, 500 z API)</td>
</tr>
<tr>
<td>Obsługa</td>
<td>w modelu: error boundary event / error event subprocess</td>
<td>rollback transakcji → retry → incydent (lub wyjątek do wywołującego)</td>
</tr>
<tr>
<td>Transakcja</td>
<td><strong>nie</strong> wycofuje – proces idzie ścieżką błędu</td>
<td>wycofuje do ostatniego save pointu</td>
</tr>
<tr>
<td>Widoczność</td>
<td>na diagramie</td>
<td>w Cockpicie jako incydent</td>
</tr>
</tbody>
</table>
<pre><code class="language-java">throw new BpmnError(&quot;OUT_OF_STOCK&quot;, &quot;Brak SKU &quot; + sku);
// opcjonalnie z zmiennymi: new BpmnError(code, message) + execution.setVariable przed rzuceniem
</code></pre>
<pre><code class="language-xml">&lt;bpmn:error id=&quot;Error_OutOfStock&quot; name=&quot;Brak towaru&quot; errorCode=&quot;OUT_OF_STOCK&quot;/&gt;
&lt;bpmn:boundaryEvent id=&quot;OnOutOfStock&quot; attachedToRef=&quot;ReserveStock&quot;&gt;
  &lt;bpmn:errorEventDefinition errorRef=&quot;Error_OutOfStock&quot;
      camunda:errorCodeVariable=&quot;errorCode&quot; camunda:errorMessageVariable=&quot;errorMessage&quot;/&gt;
&lt;/bpmn:boundaryEvent&gt;
</code></pre>
<ul>
<li>Boundary bez <code>errorRef</code> łapie <strong>wszystkie</strong> BpmnError.</li>
<li>BpmnError propaguje się w górę scope'ów: podproces → call activity → proces nadrzędny.</li>
<li><strong>Niezłapany BpmnError</strong> domyślnie po prostu kończy bieżącą ścieżkę wykonania (bez wyjątku!) – zachowanie zmienia flaga <code>enableExceptionsAfterUnhandledBpmnError</code>. Źródło tajemniczo „kończących się” instancji.</li>
<li>Z external taska: <code>handleBpmnError</code>; z user taska: <code>taskService.handleBpmnError</code>.</li>
<li>Nie modeluj każdego wyjątku technicznego jako BpmnError „żeby było widać na diagramie” – tracisz automatyczne retry i incydenty. Wyjątek: świadoma ścieżka obsługi po N nieudanych próbach (np. „przekaż do ręcznej obsługi”).</li>
</ul>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>Analogicznie: <code>throwError(errorCode)</code> z workera to błąd BPMN, <code>failJob</code> to błąd techniczny (retry, incydent). Niezłapany błąd BPMN w C8 tworzy <strong>incydent</strong> (<code>UNHANDLED_ERROR_EVENT</code>), zamiast po cichu kończyć ścieżkę. Od nowszych wersji worker może zwrócić błąd z zmiennymi i <code>errorMessage</code>.</p></aside>
"""),
("Event subprocess", r"""
<p>Podproces bez przepływów wejściowych, wyzwalany zdarzeniem w scope, w którym leży (cały proces lub podproces):</p>
<ul>
<li><strong>przerywający</strong> (interrupting) – anuluje wszystko w scope i wykonuje się zamiast (np. „anulowanie zamówienia” na message, obsługa błędu dla całego procesu),</li>
<li><strong>nieprzerywający</strong> – działa równolegle (np. „klient zmienił adres” albo przypomnienie timerem).</li>
</ul>
<p>Start event subprocessu: message, timer, signal, conditional, error (tylko przerywający), escalation, compensation. Event subprocess z error start eventem na poziomie procesu to wygodny „globalny catch” dla błędów biznesowych.</p>
"""),
("Kompensacja i transaction subprocess", r"""
<p><strong>Kompensacja</strong> = semantyczne cofnięcie <strong>ukończonych</strong> kroków (czego nie da się cofnąć transakcją bazy – np. wysłanej rezerwacji hotelu).</p>
<pre><code class="language-text">[Zarezerwuj hotel] ──○ compensation boundary ┄┄► [Anuluj rezerwację] (isForCompensation)
[Zarezerwuj lot]   ──○ compensation boundary ┄┄► [Anuluj lot]
        ...
(błąd płatności) ─► [throw compensation] ─► kompensuje w odwrotnej kolejności
</code></pre>
<ul>
<li>Handler kompensacji to zwykła aktywność z <code>isForCompensation="true"</code>, połączona <strong>asocjacją</strong> z compensation boundary event.</li>
<li>Kompensowane są tylko aktywności, które <strong>zakończyły się sukcesem</strong>, w odwrotnej kolejności; aktywność wykonana wielokrotnie (pętla, MI) jest kompensowana tyle razy.</li>
<li>Wyzwolenie: compensation intermediate throw / end event (wszystko w scope albo konkretna aktywność przez <code>activityRef</code>).</li>
<li>To naturalny sposób zapisu <strong>SAGA</strong> w BPMN (moduł 17).</li>
</ul>
<p><strong>Transaction subprocess</strong> (unikalny dla C7 wobec C8): podproces z semantyką „biznesowej transakcji”. <strong>Cancel end event</strong> w środku → kompensacja wszystkich ukończonych aktywności w podprocesie + wyjście przez <strong>cancel boundary event</strong>. Nie ma to nic wspólnego z transakcją bazy danych.</p>
"""),
],
quiz=[
("Komunikat przychodzi, zanim instancja dotarła do receive taska. Co zrobi C7 przy runtimeService.correlateMessage(...)?", ["Zbuforuje komunikat do momentu pojawienia się subskrypcji", "Rzuci MismatchingMessageCorrelationException (brak pasującej subskrypcji)", "Utworzy incydent na instancji", "Poczeka 30 sekund"], 1, "C7 nie buforuje komunikatów. Konieczny retry po stronie nadawcy, wysyłka po commicie albo własny bufor. C8 buforuje (TTL)."),
("Czym różni się correlateAll() od correlate() przy braku pasujących subskrypcji?", ["correlateAll() nic nie zrobi (komunikat przepada), correlate() rzuci wyjątek", "Oba rzucą wyjątek", "correlateAll() zbuforuje komunikat", "correlate() wystartuje nowy proces zawsze"], 0, "correlateAll akceptuje 0..n dopasowań. Brak dopasowania to cicha utrata komunikatu – trzeba to uwzględnić w projekcie."),
("Delegat rzuca BpmnError(\"REJECTED\"), a w modelu nie ma żadnego error eventu, który by go złapał. Domyślne zachowanie C7?", ["Incydent", "Rollback i retry", "Bieżąca ścieżka wykonania po prostu się kończy (bez wyjątku), chyba że włączono enableExceptionsAfterUnhandledBpmnError", "Wyjątek do wywołującego"], 2, "Niezłapany BpmnError domyślnie kończy ścieżkę. W C8 ten sam przypadek tworzy incydent."),
("Które kroki zostaną skompensowane po wyrzuceniu zdarzenia kompensacji?", ["Wszystkie aktywności w procesie", "Tylko te, które zakończyły się sukcesem i mają handler kompensacji – w odwrotnej kolejności", "Tylko aktywność bieżąca", "Aktywności z asyncBefore"], 1, "Kompensacja cofa semantycznie ukończone kroki. Aktywności przerwane lub niewykonane nie są kompensowane."),
("Kiedy wyzwala się conditional boundary event w C7?", ["Co minutę przez Job Executor", "Przy zmianie zmiennej w scope zdarzenia (lub wejściu w zdarzenie), gdy warunek staje się prawdziwy", "Tylko przy starcie procesu", "Po wywołaniu sygnału"], 1, "Conditional events są sterowane zmianami zmiennych (camunda:variableName, camunda:variableEvents), a nie pollingiem."),
("W C8 jak zapewnia się, że komunikat wysłany „za wcześnie” nie zginie?", ["Nie da się", "Publikując go z timeToLive – broker buforuje komunikat do pojawienia się subskrypcji z tym correlationKey", "Używając correlateAll", "Przez signal"], 1, "TTL w publish message to wbudowane buforowanie, którego brakowało w C7."),
],
mins=[4, 4, 4, 5, 4, 4],
qmin=4,
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm10_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
M['mins'] = [n + _X['extra'](_X['PL'][i]) for i, n in enumerate(M['mins'])]
