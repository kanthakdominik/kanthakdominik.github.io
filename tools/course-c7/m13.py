M = dict(
n=13, t="Testowanie procesów", short="Testowanie", track="Java Developer",
intro="Testy jednostkowe z silnikiem in-memory, camunda-bpm-assert, mockowanie, testy scenariuszowe, async i timery w testach, pokrycie procesów oraz testy w Spring Boot.",
lessons=[
("Silnik w teście", r"""
<p>Ogromna zaleta C7: silnik to biblioteka, więc <strong>cały proces można przetestować w JUnit w milisekundach</strong> na bazie H2 in-memory.</p>
<p>JUnit 5 (<code>camunda-bpm-junit5</code>):</p>
<pre><code class="language-java">@ExtendWith(ProcessEngineExtension.class)
class OrderProcessTest {

  ProcessEngine processEngine;   // wstrzyknięty przez extension

  @Test
  @Deployment(resources = &quot;bpmn/order.bpmn&quot;)
  void happyPath() {
    ProcessInstance pi = processEngine.getRuntimeService()
        .startProcessInstanceByKey(&quot;order-process&quot;, Map.of(&quot;amount&quot;, 500));
    assertThat(pi).isWaitingAt(&quot;Approve&quot;);
  }
}
</code></pre>
<p>JUnit 4: <code>@Rule public ProcessEngineRule rule = new ProcessEngineRule();</code> (często spotykane w starszych projektach). Konfiguracja silnika testowego: <code>camunda.cfg.xml</code> na classpath testów (H2, <code>jobExecutorActivate=false</code>, <code>historyLevel=full</code>, rejestracja pluginów, np. Spin).</p>
<p><code>@Deployment</code> wdraża wskazane zasoby przed testem i usuwa je po teście.</p>
"""),
("camunda-bpm-assert", r"""
<p>Biblioteka asercji w stylu AssertJ (<code>camunda-bpm-assert</code>, dawniej community extension, później przejęta do głównego repozytorium Camundy):</p>
<pre><code class="language-java">import static org.camunda.bpm.engine.test.assertions.bpmn.BpmnAwareTests.*;

ProcessInstance pi = runtimeService().startProcessInstanceByKey(&quot;order-process&quot;,
    withVariables(&quot;amount&quot;, 15000, &quot;customerType&quot;, &quot;VIP&quot;));

assertThat(pi).isStarted().isWaitingAt(&quot;Approve&quot;);
assertThat(task()).hasCandidateGroup(&quot;managers&quot;).isNotAssigned();

complete(task(), withVariables(&quot;approved&quot;, true));

assertThat(pi).isWaitingAt(&quot;ReserveStock&quot;);      // asyncBefore → czeka job
execute(job());                                   // ręcznie wykonujemy job

assertThat(pi)
    .hasPassed(&quot;Approve&quot;, &quot;ReserveStock&quot;)
    .hasNotPassed(&quot;Reject&quot;)
    .isEnded()
    .variables().containsEntry(&quot;approved&quot;, true);
</code></pre>
<p>Pomocnicze: <code>task("Approve")</code>, <code>job()</code>, <code>processInstanceQuery()</code>, <code>externalTask()</code>, <code>complete(externalTask())</code>, <code>fetchAndLock(...)</code>, <code>decisionDefinition()</code>, <code>calledProcessInstance()</code>.</p>
"""),
("Mockowanie delegatów i podprocesów", r"""
<p><strong>Beany w wyrażeniach</strong> (<code>delegateExpression="${reserveStock}"</code>) w teście bez Springa trzeba zarejestrować:</p>
<pre><code class="language-java">@BeforeEach
void setup() {
  Mocks.register(&quot;reserveStock&quot;, (JavaDelegate) ex -&gt; ex.setVariable(&quot;reservationId&quot;, &quot;R-1&quot;));
}
</code></pre>
<p><code>Mocks</code> działa z <code>MockExpressionManager</code> (w <code>camunda.cfg.xml</code>).</p>
<p><strong>camunda-bpm-mockito</strong> (community) – wygodniejsze mocki:</p>
<pre><code class="language-java">DelegateExpressions.registerJavaDelegateMock(&quot;reserveStock&quot;)
    .onExecutionThrowBpmnError(&quot;OUT_OF_STOCK&quot;);

ProcessExpressions.registerCallActivityMock(&quot;payment-process&quot;)
    .onExecutionSetVariables(Variables.putValue(&quot;paymentStatus&quot;, &quot;PAID&quot;))
    .deploy(rule);
</code></pre>
<p>Mock call activity zastępuje wywoływany proces atrapą – test procesu nadrzędnego nie zależy od podprocesu.</p>
"""),
("Async, timery i external tasks w testach", r"""
<p>W testach Job Executor jest <strong>wyłączony</strong> – deterministycznie sterujesz jobami:</p>
<pre><code class="language-java">assertThat(pi).isWaitingAt(&quot;ReserveStock&quot;);
execute(job());                                     // async continuation

// timer: znajdź i wykonaj (bez czekania)
Job timer = managementService.createJobQuery().timers().singleResult();
managementService.executeJob(timer.getId());

// lub przesuń zegar silnika
ClockUtil.setCurrentTime(Date.from(Instant.now().plus(Duration.ofDays(3))));
ClockUtil.reset();

// external task
complete(externalTask(), withVariables(&quot;paymentTxId&quot;, &quot;TX-1&quot;));
</code></pre>
<p>Testowanie <strong>ścieżki błędu</strong>: delegat-mock rzuca <code>BpmnError</code> → <code>assertThat(pi).isWaitingAt("ManualHandling")</code>. Testowanie <strong>incydentu</strong>: mock rzuca <code>RuntimeException</code>, wykonujesz job aż do 0 retries i sprawdzasz <code>runtimeService.createIncidentQuery().count()</code>.</p>
"""),
("Testy scenariuszowe i pokrycie", r"""
<p><strong>camunda-platform-scenario</strong> (community) – testy „aktorów”: definiujesz, co dzieje się na każdym wait state, a biblioteka przeprowadza proces do końca, łącznie z upływem czasu:</p>
<pre><code class="language-java">when(scenario.waitsAtUserTask(&quot;Approve&quot;)).thenReturn(task -&gt; task.complete(withVariables(&quot;approved&quot;, false)));
when(scenario.waitsAtReceiveTask(&quot;WaitPayment&quot;)).thenReturn(msg -&gt; msg.defer(&quot;P3D&quot;, msg::receive));
Scenario.run(scenario).startByKey(&quot;order-process&quot;).execute();
verify(scenario).hasFinished(&quot;Rejected&quot;);
</code></pre>
<p><strong>camunda-process-test-coverage</strong> – raport pokrycia: które elementy i przepływy zostały przetestowane, z kolorowaniem diagramu. W wielu zespołach był próg pokrycia w CI.</p>
"""),
("Testy w Spring Boot", r"""
<pre><code class="language-java">@SpringBootTest
@ActiveProfiles(&quot;test&quot;)
class OrderProcessIT {
  @Autowired RuntimeService runtimeService;
  @MockBean PaymentClient paymentClient;          // mock zależności delegata

  @Test
  void paysAndShips() {
    when(paymentClient.charge(any())).thenReturn(&quot;TX-1&quot;);
    ProcessInstance pi = runtimeService.startProcessInstanceByKey(&quot;order-process&quot;, Map.of(&quot;amount&quot;, 100));
    assertThat(pi).isWaitingAt(&quot;ReserveStock&quot;);
    execute(job());
    assertThat(pi).isEnded();
  }
}
</code></pre>
<p><code>application-test.yaml</code>: H2, <code>camunda.bpm.job-execution.enabled: false</code>, <code>generate-unique-process-engine-name: true</code> (gdy kilka kontekstów w JVM), dla assertów: <code>BpmnAwareTests.init(processEngine)</code> (w nowszych wersjach <code>camunda-bpm-spring-boot-starter-test</code> robi to wygodniej).</p>
<p>Piramida testów procesów w typowym projekcie: dużo testów jednostkowych delegatów (zwykłe JUnit), testy modelu z mockami delegatów (silnik in-memory), kilka testów integracyjnych Spring Boot z prawdziwymi beanami i Testcontainers dla bazy.</p>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>Silnik nie jest biblioteką, więc test wymaga uruchomienia silnika: <strong>Camunda Process Test</strong> (CPT, od 8.8 zalecany; Testcontainers lub lekki runtime w JVM) albo starszy <code>zeebe-process-test</code> (in-memory engine). Asercje w podobnym stylu (<code>assertThat(processInstance).isActive().hasCompletedElements(...)</code>), workery mockuje się albo uruchamia prawdziwe. Testy C8 są wolniejsze i bardziej „integracyjne” niż w C7.</p></aside>
"""),
],
quiz=[
("Proces ma asyncBefore na service tasku. Test po starcie sprawdza isEnded() i test nie przechodzi. Dlaczego?", ["Bo asyncBefore nie działa w H2", "Bo w testach Job Executor jest wyłączony – trzeba ręcznie wykonać job (execute(job()))", "Bo trzeba włączyć historię", "Bo test musi czekać Thread.sleep"], 1, "W testach joby wykonuje się jawnie. Dzięki temu test jest deterministyczny."),
("Jak przetestować timer boundary event z P3D bez czekania 3 dni?", ["Wykonać job timera przez managementService.executeJob albo przesunąć zegar ClockUtil", "Ustawić krótszy timer w produkcyjnym modelu", "Nie da się", "Włączyć Job Executor w teście"], 0, "Timer to job – można go wykonać ręcznie lub przesunąć czas silnika."),
("Do czego służy registerCallActivityMock z camunda-bpm-mockito?", ["Do mockowania user taska", "Do zastąpienia wywoływanego procesu atrapą, żeby test procesu nadrzędnego nie zależał od podprocesu", "Do testów wydajności", "Do mockowania REST API"], 1, "Mock call activity deployuje sztuczny proces z danym kluczem, który np. ustawia zmienne wyjściowe."),
("Czym różni się testowanie w C8 od C7?", ["C8 nie wymaga testów", "C8 wymaga uruchomienia silnika (CPT / zeebe-process-test), C7 to biblioteka in-memory w JUnit", "C8 ma camunda-bpm-assert", "Nie ma różnicy"], 1, "Architektura C7 pozwalała na bardzo szybkie testy jednostkowe procesów. W C8 testy są bliższe integracyjnym."),
],
mins=[4, 4, 4, 4, 4, 4],
qmin=3,
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm13_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
M['mins'] = [n + _X['extra'](_X['PL'][i]) for i, n in enumerate(M['mins'])]
