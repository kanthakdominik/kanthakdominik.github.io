M = dict(
n=4, t="Logika w procesie: delegaty, listenery, skrypty", short="Delegaty i listenery", track="Java Developer",
intro="Cztery sposoby implementacji service taska, API `DelegateExecution`, execution i task listenery, input/output mapping, skrypty i connectory.",
lessons=[
("Service task – cztery sposoby implementacji", r"""
<table>
<thead>
<tr>
<th>Sposób</th>
<th>XML</th>
<th>Kiedy</th>
</tr>
</thead>
<tbody>
<tr>
<td><strong>Klasa Java</strong></td>
<td><code>camunda:class="com.acme.ReserveStock"</code></td>
<td>proste projekty bez Springa; silnik sam tworzy instancję</td>
</tr>
<tr>
<td><strong>Delegate expression</strong></td>
<td><code>camunda:delegateExpression="${reserveStock}"</code></td>
<td><strong>standard w Spring Boot</strong> – bean implementujący <code>JavaDelegate</code></td>
</tr>
<tr>
<td><strong>Expression</strong></td>
<td><code>camunda:expression="${stockService.reserve(orderId)}"</code></td>
<td>wywołanie metody dowolnego beana; wynik do <code>camunda:resultVariable</code></td>
</tr>
<tr>
<td><strong>External task</strong></td>
<td><code>camunda:type="external" camunda:topic="reserve-stock"</code></td>
<td>logika poza silnikiem (inny serwis/język) – moduł 08</td>
</tr>
</tbody>
</table>
<p>Dodatkowo: <strong>connector</strong> (<code>camunda:connector</code> – HTTP/SOAP, rzadko używany) i <strong>script task</strong>.</p>
<pre><code class="language-java">@Component(&quot;reserveStock&quot;)
@RequiredArgsConstructor
public class ReserveStockDelegate implements JavaDelegate {
  private final StockService stockService;

  @Override
  public void execute(DelegateExecution execution) {
    String orderId = (String) execution.getVariable(&quot;orderId&quot;);
    Reservation r = stockService.reserve(orderId);
    if (!r.isAvailable()) {
      throw new BpmnError(&quot;OUT_OF_STOCK&quot;, &quot;Brak towaru dla &quot; + orderId);
    }
    execution.setVariable(&quot;reservationId&quot;, r.getId());
  }
}
</code></pre>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>camunda:class vs delegateExpression – cykl życia obiektu</b></div><p>Przy <code>camunda:class</code> silnik tworzy <strong>nową instancję klasy przy każdym wykonaniu</strong> aktywności (w odróżnieniu od starego Activiti). Bezpieczne, ale klasa nie jest beanem Springa – brak wstrzykiwania zależności.
Przy <code>delegateExpression</code> bean Springa jest zwykle <strong>singletonem</strong> – współdzielony przez wszystkie wątki, więc nie może mieć stanu w polach (np. z field injection). Field injection (<code>camunda:field</code>) na singletonie to klasyczny błąd współbieżności.</p></aside>
<p><strong>Field injection</strong> – wstrzykiwanie stałych/wyrażeń do pól delegata:</p>
<pre><code class="language-xml">&lt;bpmn:serviceTask id=&quot;Notify&quot; camunda:class=&quot;com.acme.NotifyDelegate&quot;&gt;
  &lt;bpmn:extensionElements&gt;
    &lt;camunda:field name=&quot;channel&quot; stringValue=&quot;email&quot;/&gt;
    &lt;camunda:field name=&quot;recipient&quot;&gt;&lt;camunda:expression&gt;${customer.email}&lt;/camunda:expression&gt;&lt;/camunda:field&gt;
  &lt;/bpmn:extensionElements&gt;
&lt;/bpmn:serviceTask&gt;
</code></pre>
<p>Pola typu <code>org.camunda.bpm.engine.delegate.Expression</code> (np. <code>private Expression recipient;</code>) ewaluuje się w <code>execute</code>: <code>recipient.getValue(execution)</code>.</p>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>JavaDelegate nie istnieje. Odpowiednik to <strong>job worker</strong> (<code>@JobWorker(type = "reserve-stock")</code> w Camunda Spring Boot Starter), działający poza brokerem, komunikujący się przez gRPC/REST. Kluczowa różnica: worker <strong>nie jest w transakcji</strong> z procesem – complete joba to osobne wywołanie sieciowe, więc semantyka to <em>at-least-once</em>. Do migracji istnieje społecznościowy „Camunda 7 Adapter”, który uruchamia JavaDelegate jako job worker, oraz receptury OpenRewrite przepisujące kod.</p></aside>
"""),
("DelegateExecution – co jest pod ręką", r"""
<pre><code class="language-java">execution.getVariable(&quot;x&quot;);                 // szuka w bieżącym scope i w górę
execution.getVariableLocal(&quot;x&quot;);            // tylko bieżący scope
execution.setVariable(&quot;x&quot;, v);              // nadpisuje tam, gdzie istnieje; inaczej tworzy w najwyższym scope
                                            // (zwykle instancja procesu; wyjątek: aktywność z input/output)
execution.setVariableLocal(&quot;x&quot;, v);         // bieżący scope
execution.getVariableTyped(&quot;customer&quot;);     // TypedValue (np. ObjectValue)
execution.removeVariable(&quot;x&quot;);

execution.getProcessInstanceId();
execution.getProcessBusinessKey();
execution.setProcessBusinessKey(&quot;ORD-1&quot;);
execution.getCurrentActivityId();           // ID elementu w BPMN
execution.getCurrentActivityName();
execution.getEventName();                   // w execution listenerze: start/end/take
execution.getTenantId();
execution.getBpmnModelElementInstance();    // element modelu (np. odczyt camunda:properties)
execution.getProcessEngineServices();       // dostęp do RuntimeService itd. z delegata
execution.getProcessEngine();
execution.getSuperExecution();              // execution w procesie-rodzicu (call activity)
execution.createIncident(&quot;myType&quot;, &quot;config&quot;, &quot;message&quot;);  // własny incydent
</code></pre>
<p>Uwagi praktyczne:</p>
<ul>
<li>Wywoływanie <strong>serwisów silnika z delegata</strong> (np. <code>runtimeService.correlateMessage</code> innego procesu) jest możliwe i działa w tej samej transakcji – ale to prosta droga do zakleszczeń i <code>OptimisticLockingException</code>, gdy dotykasz <strong>tej samej</strong> instancji. Nie koreluj komunikatów do własnej instancji z jej delegata.</li>
<li>Zmienne z delegata trafiają do bazy dopiero przy flush na końcu transakcji.</li>
<li>Delegat nie powinien łapać i połykać wyjątków silnika – może zostawić transakcję w stanie <em>rollback-only</em>.</li>
</ul>
"""),
("Execution listeners", r"""
<p>Kod wykonywany na zdarzeniach cyklu życia elementu, <strong>bez rysowania tego na diagramie</strong>.</p>
<table>
<thead>
<tr>
<th>Zdarzenie</th>
<th>Gdzie</th>
<th>Kiedy</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>start</code></td>
<td>proces, aktywność, bramka, zdarzenie</td>
<td>wejście do elementu</td>
</tr>
<tr>
<td><code>end</code></td>
<td>proces, aktywność, bramka, zdarzenie</td>
<td>wyjście z elementu</td>
</tr>
<tr>
<td><code>take</code></td>
<td>sequence flow</td>
<td>przejście po przepływie</td>
</tr>
</tbody>
</table>
<pre><code class="language-xml">&lt;bpmn:userTask id=&quot;Approve&quot;&gt;
  &lt;bpmn:extensionElements&gt;
    &lt;camunda:executionListener event=&quot;start&quot; delegateExpression=&quot;${auditListener}&quot;/&gt;
    &lt;camunda:executionListener event=&quot;end&quot;&gt;
      &lt;camunda:script scriptFormat=&quot;groovy&quot;&gt;execution.setVariable('approvedAt', new Date())&lt;/camunda:script&gt;
    &lt;/camunda:executionListener&gt;
  &lt;/bpmn:extensionElements&gt;
&lt;/bpmn:userTask&gt;
</code></pre>
<pre><code class="language-java">@Component
public class AuditListener implements ExecutionListener {
  public void notify(DelegateExecution execution) {
    log.info(&quot;{} {}&quot;, execution.getEventName(), execution.getCurrentActivityId());
  }
}
</code></pre>
<p>Zastosowania: audyt, ustawianie zmiennych technicznych, inicjalizacja danych na starcie procesu, powiadomienia. Listenery wykonują się w tej samej transakcji – wyjątek w listenerze wycofuje krok.</p>
<p>Globalne listenery (dla wszystkich elementów wszystkich procesów) dodaje się przez <strong><code>BpmnParseListener</code></strong> w pluginie silnika albo – w Spring Boot – przez <strong>eventing bridge</strong> (<code>camunda.bpm.eventing.execution=true</code> + <code>@EventListener</code>), opisany w module 12.</p>
"""),
("Task listeners", r"""
<p>Dotyczą wyłącznie <strong>user tasków</strong>.</p>
<table>
<thead>
<tr>
<th>Zdarzenie</th>
<th>Kiedy</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>create</code></td>
<td>task utworzony (po ustawieniu właściwości z XML)</td>
</tr>
<tr>
<td><code>assignment</code></td>
<td>zmiana assignee (także przy tworzeniu z assignee)</td>
</tr>
<tr>
<td><code>update</code></td>
<td>zmiana właściwości taska (od 7.12): assignee, priorytet, due date, zmienne lokalne…</td>
</tr>
<tr>
<td><code>complete</code></td>
<td>przed zakończeniem taska (task nadal istnieje)</td>
</tr>
<tr>
<td><code>delete</code></td>
<td>task usunięty (np. przerwany przez boundary event, anulowanie instancji)</td>
</tr>
<tr>
<td><code>timeout</code></td>
<td>timer zdefiniowany w listenerze (<code>camunda:timerEventDefinition</code>), np. przypomnienie po 2 dniach</td>
</tr>
</tbody>
</table>
<pre><code class="language-java">@Component
public class AssignByAmountListener implements TaskListener {
  public void notify(DelegateTask task) {
    Long amount = (Long) task.getVariable(&quot;amount&quot;);
    if (amount &gt; 10_000) task.addCandidateGroup(&quot;directors&quot;);
    task.setDueDate(Date.from(Instant.now().plus(Duration.ofDays(2))));
  }
}
</code></pre>
<p>Typowe zastosowania: dynamiczny przydział (np. z zewnętrznego systemu uprawnień), wysyłka powiadomień o nowym zadaniu, walidacja przy <code>complete</code> (wyjątek blokuje ukończenie), eskalacje przez <code>timeout</code>.</p>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>Execution listeners pojawiły się w 8.6 (start/end), a user task listeners w 8.8 (np. creating, assigning, updating, completing), w 8.9 doszły globalne listenery konfigurowane w klastrze. Ale – jak wszystko w C8 – to <strong>joby dla workerów</strong>, a nie kod w transakcji silnika. Listener może zatrzymać przejście (np. odrzucić complete), ale robi to przez odpowiedź workera.</p></aside>
"""),
("Input/Output mapping", r"""
<p><code>camunda:inputOutput</code> tworzy <strong>zmienne lokalne</strong> aktywności (input) i kopiuje wartości z powrotem do scope nadrzędnego (output). Aktywność z input/output dostaje własny scope.</p>
<pre><code class="language-xml">&lt;bpmn:serviceTask id=&quot;CalculatePrice&quot; camunda:delegateExpression=&quot;${priceCalculator}&quot;&gt;
  &lt;bpmn:extensionElements&gt;
    &lt;camunda:inputOutput&gt;
      &lt;camunda:inputParameter name=&quot;net&quot;&gt;${order.net}&lt;/camunda:inputParameter&gt;
      &lt;camunda:inputParameter name=&quot;currency&quot;&gt;PLN&lt;/camunda:inputParameter&gt;
      &lt;camunda:inputParameter name=&quot;items&quot;&gt;
        &lt;camunda:list&gt;&lt;camunda:value&gt;${a}&lt;/camunda:value&gt;&lt;camunda:value&gt;${b}&lt;/camunda:value&gt;&lt;/camunda:list&gt;
      &lt;/camunda:inputParameter&gt;
      &lt;camunda:outputParameter name=&quot;grossPrice&quot;&gt;${gross}&lt;/camunda:outputParameter&gt;
    &lt;/camunda:inputOutput&gt;
  &lt;/bpmn:extensionElements&gt;
&lt;/bpmn:serviceTask&gt;
</code></pre>
<ul>
<li>Delegat widzi <code>net</code> i <code>currency</code> jako zmienne lokalne. To, co ustawi przez <code>setVariable("gross", ...)</code>, zostaje w lokalnym scope; output <code>grossPrice</code> kopiuje to do procesu.</li>
<li>Typy: wartość tekstowa, wyrażenie, <code>camunda:list</code>, <code>camunda:map</code>, <code>camunda:script</code>.</li>
<li>Dzięki temu ten sam delegat można użyć w wielu miejscach z różnymi danymi – to dobry wzorzec „generycznych” delegatów.</li>
<li>Uwaga: output mapping, którego wyrażenie odwołuje się do nieistniejącej zmiennej, rzuci <code>PropertyNotFoundException</code>.</li>
</ul>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p><code>zeebe:ioMapping</code> z wyrażeniami FEEL działa koncepcyjnie tak samo. Różnica: w C8 domyślnie <strong>wszystkie</strong> zmienne zwrócone przez workera trafiają do scope procesu (propagacja w górę), chyba że zdefiniujesz output mapping – wtedy tylko zmapowane.</p></aside>
"""),
("Skrypty", r"""
<p>C7 obsługuje skrypty przez JSR-223: <strong>Groovy</strong> (najpopularniejszy, wymaga zależności <code>groovy-jsr223</code>), <strong>JavaScript</strong> (GraalVM JS – Nashorn zniknął z JDK 15+), Python (Jython), Ruby (JRuby). Skrypt może być:</p>
<ul>
<li>inline w script tasku, listenerze, input/output, warunku sequence flow,</li>
<li>zasobem w deploymencie (<code>camunda:resource="deployment://scripts/calc.groovy"</code>) lub na classpath (<code>classpath://...</code>).</li>
</ul>
<pre><code class="language-xml">&lt;bpmn:scriptTask id=&quot;Calc&quot; scriptFormat=&quot;groovy&quot; camunda:resultVariable=&quot;discount&quot;&gt;
  &lt;bpmn:script&gt;amount &gt; 1000 ? amount * 0.05 : 0&lt;/bpmn:script&gt;
&lt;/bpmn:scriptTask&gt;
</code></pre>
<p>W skrypcie dostępne są zmienne procesu, <code>execution</code> (lub <code>task</code>) oraz beany (w Springu).</p>
<p>Ryzyka i dobre praktyki:</p>
<ul>
<li>Skrypty w modelu to kod bez testów jednostkowych i bez code review w IDE – w większości projektów ograniczano je do prostych transformacji.</li>
<li><strong>Bezpieczeństwo:</strong> każdy, kto może wdrożyć BPMN (np. przez otwarte REST API), może wykonać dowolny kod na serwerze. Od 7.x można ograniczać silniki skryptowe (np. wyłączając Groovy, ustawiając <code>scriptEngineNameJavaScript</code>, konfigurując sandbox GraalJS).</li>
<li>Kompilowane skrypty są cache'owane (<code>enableScriptCompilation</code>).</li>
</ul>
"""),
("Connectory", r"""
<p><strong>Camunda Connect</strong> (<code>camunda-connect-http-client</code>, <code>camunda-connect-soap-http-client</code> + <code>camunda-engine-plugin-connect</code>) pozwala wywołać HTTP bez kodu Java:</p>
<pre><code class="language-xml">&lt;bpmn:serviceTask id=&quot;CallApi&quot;&gt;
  &lt;bpmn:extensionElements&gt;
    &lt;camunda:connector&gt;
      &lt;camunda:connectorId&gt;http-connector&lt;/camunda:connectorId&gt;
      &lt;camunda:inputOutput&gt;
        &lt;camunda:inputParameter name=&quot;url&quot;&gt;https://api.acme.com/orders/${orderId}&lt;/camunda:inputParameter&gt;
        &lt;camunda:inputParameter name=&quot;method&quot;&gt;GET&lt;/camunda:inputParameter&gt;
        &lt;camunda:outputParameter name=&quot;status&quot;&gt;${response.statusCode}&lt;/camunda:outputParameter&gt;
      &lt;/camunda:inputOutput&gt;
    &lt;/camunda:connector&gt;
  &lt;/bpmn:extensionElements&gt;
&lt;/bpmn:serviceTask&gt;
</code></pre>
<p>W praktyce rzadko używane w poważnych projektach: brak dobrej obsługi błędów, logika parsowania w skryptach, trudne testowanie. Zwykle wygrywał JavaDelegate z normalnym klientem HTTP albo external task.</p>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p><strong>Connectors</strong> w C8 to zupełnie inna, kluczowa funkcja: gotowe integracje (REST, Kafka, SQS, Slack, AI Agent…) z szablonami elementów (element templates) w Modelerze, uruchamiane w Connector Runtime jako job workery. „Connector” znaczy więc w C7 i C8 coś innego.</p></aside>
"""),
],
quiz=[
("Masz bean Springa (singleton) użyty przez camunda:delegateExpression i w modelu dodano camunda:field. Jakie jest ryzyko?", ["Brak ryzyka – silnik tworzy kopię beana", "Field injection zapisuje wartości w polach współdzielonego singletona – wyścigi między wątkami", "Deployment się nie powiedzie", "Bean zostanie utworzony ponownie"], 1, "Przy delegateExpression silnik używa beana z kontekstu (zwykle singleton). Stan w polach jest współdzielony przez wszystkie wątki Job Executora i żądań HTTP."),
("Który task listener pozwala zablokować ukończenie zadania walidacją?", ["create", "assignment", "complete (wyjątek w listenerze wycofuje complete)", "delete"], 2, "Listener complete działa przed zakończeniem taska w tej samej transakcji; wyjątek wycofuje całą operację complete."),
("Delegat wywołuje execution.setVariable(\"x\", 1) w aktywności z inputOutput, a zmienna x nie istniała wcześniej. Gdzie trafi?", ["Do lokalnego scope aktywności (bo input/output tworzy scope) – na zewnątrz potrzebny output mapping", "Zawsze do instancji procesu", "Do wszystkich scope'ów", "Rzuci wyjątek"], 0, "Aktywność z input/output ma własny, izolowany scope – nowa zmienna zostaje w nim. Na zewnątrz wyprowadza ją dopiero outputParameter. To częste „czemu zmienna znikła po tasku?”."),
("Dlaczego skrypty w BPMN wdrażane przez otwarte REST API są problemem bezpieczeństwa?", ["Bo spowalniają silnik", "Bo umożliwiają wykonanie dowolnego kodu na serwerze silnika", "Bo nie są wersjonowane", "Nie są problemem"], 1, "Deployment BPMN ze script taskiem w Groovy to praktycznie zdalne wykonanie kodu. Stąd uwierzytelnianie REST i ograniczanie silników skryptowych."),
("Jaki jest najbliższy odpowiednik JavaDelegate w C8?", ["Execution listener", "Connector template", "Job worker obsługujący dany typ zadania (poza brokerem, bez wspólnej transakcji)", "Skrypt FEEL"], 2, "C8 nie wykonuje kodu użytkownika w silniku. Service task tworzy job, który obsługuje zewnętrzny worker – semantyka at-least-once."),
],
mins=[7, 5, 4, 4, 4, 4, 4],
qmin=3,
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm04_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
M['mins'] = [n + _X['extra'](_X['PL'][i]) for i, n in enumerate(M['mins'])]
