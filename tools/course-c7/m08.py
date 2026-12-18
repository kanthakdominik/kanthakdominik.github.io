M = dict(
n=8, t="External Tasks", short="External tasks", track="Java Developer + Microservices",
intro="Wzorzec, w którym silnik nie wywołuje Twojego kodu, tylko wystawia pracę do pobrania. Fetch & lock, klient Java i Spring Boot, obsługa błędów, długie odpytywanie i porównanie z job workerami C8.",
lessons=[
("Wzorzec external task", r"""
<p>Zamiast „silnik woła delegata” (push) jest „worker pyta silnik o pracę” (pull):</p>
<figure data-rep="1" class="vis diag"><svg viewBox="0 0 750 330" role="img"><defs><marker id="sm11" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--ink)"/></marker></defs><defs><marker id="sm11d" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--mute)"/></marker></defs><rect class="bx2" x="10.0" y="10" width="230" height="36" rx="8"/><text x="125.0" y="33" text-anchor="middle" font-weight="600">Worker (dowolny język)</text><path d="M125.0 46V320" class="ln" stroke-dasharray="3 4" style="stroke-width:1"/><rect class="bx3" x="260.0" y="10" width="230" height="36" rx="8"/><text x="375.0" y="33" text-anchor="middle" font-weight="600">Silnik C7</text><path d="M375.0 46V320" class="ln" stroke-dasharray="3 4" style="stroke-width:1"/><rect class="bx" x="510.0" y="10" width="230" height="36" rx="8"/><text x="625.0" y="33" text-anchor="middle" font-weight="600">ACT_RU_EXT_TASK</text><path d="M625.0 46V320" class="ln" stroke-dasharray="3 4" style="stroke-width:1"/><path d="M379.0 76H619.0" class="ln" style="stroke:var(--ink)" marker-end="url(#sm11)"/><text x="500.0" y="69" text-anchor="middle" style="font-size:12.5px">token w zadaniu external: zapis, commit</text><path d="M129.0 116H369.0" class="ln" style="stroke:var(--ink)" marker-end="url(#sm11)"/><text x="250.0" y="109" text-anchor="middle" style="font-size:12.5px">POST /external-task/fetchAndLock</text><path d="M371.0 156H131.0" class="ln" style="stroke:var(--mute)" stroke-dasharray="5 4" marker-end="url(#sm11d)"/><text x="250.0" y="149" text-anchor="middle" style="font-size:12.5px">zadania + zmienne (z blokadą)</text><path d="M125.0 190h28v14h-26" class="ln" style="stroke:var(--ink)" marker-end="url(#sm11)"/><text class="mu" x="159.0" y="200">praca (worker może też extendLock)</text><path d="M129.0 236H369.0" class="ln" style="stroke:var(--ink)" marker-end="url(#sm11)"/><text x="250.0" y="229" text-anchor="middle" style="font-size:12.5px">POST /external-task/{id}/complete</text><path d="M379.0 276H619.0" class="ln" style="stroke:var(--ink)" marker-end="url(#sm11)"/><text x="500.0" y="269" text-anchor="middle" style="font-size:12.5px">usuń zadanie, proces idzie dalej</text></svg><figcaption>Pull zamiast push: to worker pyta o pracę. Silnik tylko zapisuje zadanie i czeka; gdy worker milczy dłużej niż lockDuration, blokada wygasa i zadanie może pobrać inny worker.</figcaption></figure>
<pre><code class="language-xml">&lt;bpmn:serviceTask id=&quot;ChargeCard&quot; name=&quot;Obciąż kartę&quot;
                  camunda:type=&quot;external&quot; camunda:topic=&quot;charge-card&quot;
                  camunda:taskPriority=&quot;${priority}&quot;/&gt;
</code></pre>
<p>Dlaczego to robiono:</p>
<ul>
<li><strong>Odseparowanie</strong> – logika w innym serwisie, innym języku (Node, Python, .NET), bez classpathu silnika.</li>
<li><strong>Skalowanie</strong> – więcej workerów = większa przepustowość, bez zmian w silniku.</li>
<li><strong>Odporność</strong> – worker może leżeć; zadania czekają w bazie.</li>
<li><strong>Długie operacje</strong> – worker trzyma blokadę, ile trzeba (<code>extendLock</code>), nie blokuje wątków Job Executora.</li>
<li>Model zbliżony do C8, co ułatwia późniejszą migrację.</li>
</ul>
<p>External task jest <strong>wait state</strong> – instancja zapisuje się i czeka. Nie jest jobem (osobna tabela <code>ACT_RU_EXT_TASK</code>), Job Executor go nie dotyka.</p>
"""),
("Fetch & lock przez REST", r"""
<pre><code class="language-http">POST /engine-rest/external-task/fetchAndLock
{
  &quot;workerId&quot;: &quot;payment-worker-1&quot;,
  &quot;maxTasks&quot;: 10,
  &quot;usePriority&quot;: true,
  &quot;asyncResponseTimeout&quot;: 20000,
  &quot;topics&quot;: [{
    &quot;topicName&quot;: &quot;charge-card&quot;,
    &quot;lockDuration&quot;: 60000,
    &quot;variables&quot;: [&quot;orderId&quot;, &quot;amount&quot;],
    &quot;localVariables&quot;: false,
    &quot;deserializeValues&quot;: false,
    &quot;processDefinitionKey&quot;: &quot;order-process&quot;,
    &quot;includeExtensionProperties&quot;: true
  }]
}
</code></pre>
<ul>
<li><strong><code>lockDuration</code></strong> – na jak długo zadanie jest „zarezerwowane” dla tego workera. Po wygaśnięciu każdy worker może je pobrać ponownie.</li>
<li><strong><code>asyncResponseTimeout</code></strong> – <strong>long polling</strong>: jeśli nie ma zadań, żądanie czeka (do podanego czasu) i odpowiada, gdy coś się pojawi. Bez tego workery „biją” w bazę co chwilę.</li>
<li><strong><code>variables</code></strong> – <strong>zawsze ogranicz</strong>. Bez tej listy pobierane są wszystkie zmienne instancji (z deserializacją obiektów).</li>
<li>Filtry: <code>businessKey</code>, <code>processDefinitionKey(In)</code>, <code>tenantIdIn</code>, <code>processVariables</code> (dopasowanie po wartości).</li>
<li><code>includeExtensionProperties</code> – zwraca <code>camunda:properties</code> z elementu BPMN (np. konfiguracja dla generycznego workera).</li>
</ul>
<p>Pozostałe endpointy: <code>/{id}/complete</code> (<code>variables</code>, <code>localVariables</code>), <code>/{id}/failure</code>, <code>/{id}/bpmnError</code>, <code>/{id}/extendLock</code>, <code>/{id}/unlock</code>, <code>/{id}/retries</code>, <code>/{id}/priority</code>.</p>
"""),
("Klient Java i Spring Boot", r"""
<pre><code class="language-java">ExternalTaskClient client = ExternalTaskClient.create()
    .baseUrl(&quot;http://camunda:8080/engine-rest&quot;)
    .workerId(&quot;payment-worker-1&quot;)
    .maxTasks(10)
    .asyncResponseTimeout(20_000)
    .build();

client.subscribe(&quot;charge-card&quot;)
    .lockDuration(60_000)
    .variables(&quot;orderId&quot;, &quot;amount&quot;)
    .handler((task, service) -&gt; {
        String orderId = task.getVariable(&quot;orderId&quot;);
        try {
          String txId = payments.charge(orderId, task.&lt;Long&gt;getVariable(&quot;amount&quot;));
          service.complete(task, Map.of(&quot;paymentTxId&quot;, txId));
        } catch (CardDeclinedException e) {
          service.handleBpmnError(task, &quot;CARD_DECLINED&quot;, e.getMessage());
        } catch (Exception e) {
          int retries = task.getRetries() == null ? 3 : task.getRetries() - 1;
          service.handleFailure(task, e.getMessage(), stackTrace(e), retries, 60_000);
        }
    })
    .open();
</code></pre>
<p>Spring Boot (<code>camunda-bpm-spring-boot-starter-external-task-client</code>):</p>
<pre><code class="language-java">@Component
@ExternalTaskSubscription(topicName = &quot;charge-card&quot;, lockDuration = 60000,
                          variableNames = {&quot;orderId&quot;, &quot;amount&quot;})
public class ChargeCardHandler implements ExternalTaskHandler {
  public void execute(ExternalTask task, ExternalTaskService service) { ... }
}
</code></pre>
<pre><code class="language-yaml">camunda.bpm.client:
  base-url: http://camunda:8080/engine-rest
  worker-id: payment-worker
  async-response-timeout: 20000
  basic-auth: { username: worker, password: ${WORKER_PASSWORD} }
</code></pre>
<p>Jest też oficjalny klient JS (<code>camunda-external-task-client-js</code>) i nieoficjalne dla Pythona/.NET/Go.</p>
"""),
("Błędy, retry i idempotencja", r"""
<table>
<thead>
<tr>
<th>Sytuacja</th>
<th>Wywołanie</th>
<th>Efekt</th>
</tr>
</thead>
<tbody>
<tr>
<td>Błąd biznesowy (np. karta odrzucona)</td>
<td><code>handleBpmnError(task, code, msg, vars)</code></td>
<td><code>BpmnError</code> w procesie → error boundary/event subprocess</td>
</tr>
<tr>
<td>Błąd techniczny, można ponowić</td>
<td><code>handleFailure(task, msg, details, retries, retryTimeout)</code></td>
<td>zadanie wraca po <code>retryTimeout</code>, <code>retries</code> ustawia <strong>worker</strong></td>
</tr>
<tr>
<td>Błąd techniczny, koniec prób</td>
<td><code>handleFailure(..., retries = 0, ...)</code></td>
<td><strong>incydent</strong> <code>failedExternalTask</code> w Cockpicie</td>
</tr>
<tr>
<td>Potrzeba więcej czasu</td>
<td><code>extendLock(task, ms)</code></td>
<td>przedłużenie blokady</td>
</tr>
<tr>
<td>Worker oddaje zadanie</td>
<td><code>unlock(task)</code></td>
<td>zadanie od razu dostępne dla innych</td>
</tr>
<tr>
<td>Worker padł</td>
<td>nic</td>
<td>po <code>lockDuration</code> zadanie wraca do puli</td>
</tr>
</tbody>
</table>
<p>Zwróć uwagę: <strong>w external tasks to worker liczy retries</strong> (przy pierwszym błędzie <code>task.getRetries()</code> jest <code>null</code>). Częsty błąd: worker zawsze ustawia <code>retries=3</code> → nieskończona pętla bez incydentu.</p>
<p><strong>At-least-once:</strong> zadanie może zostać wykonane więcej niż raz – blokada wygasła w trakcie pracy, worker wykonał operację, ale <code>complete</code> nie dotarło (sieć, restart), albo <code>complete</code> zwrócił błąd. Dlatego operacje workera powinny być <strong>idempotentne</strong> (klucz idempotencji = ID zadania / business key + krok, deduplikacja po stronie systemu docelowego).</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>complete wykonuje dalszą część procesu</b></div><p><code>POST /external-task/{id}/complete</code> to komenda silnika, która – jak każda – wykonuje proces <strong>synchronicznie aż do kolejnego wait state</strong>. Jeśli za external taskiem są JavaDelegate'y, wykonają się w wątku żądania REST workera, a wyjątek w nich sprawi, że <strong>complete się nie powiedzie</strong> (worker dostaje 500, zadanie dalej jest zablokowane dla niego do końca lock). Rozwiązanie: <code>asyncAfter</code> na external tasku lub <code>asyncBefore</code> na następnym kroku. Ten sam mechanizm powoduje OLE przy równoległych complete przed parallel joinem.</p></aside>
"""),
("External task vs JavaDelegate", r"""
<table>
<thead>
<tr>
<th></th>
<th>JavaDelegate</th>
<th>External task</th>
</tr>
</thead>
<tbody>
<tr>
<td>Gdzie działa kod</td>
<td>w JVM silnika, w transakcji</td>
<td>w osobnym procesie, przez REST</td>
</tr>
<tr>
<td>Transakcja z bazą domenową</td>
<td>wspólna (atomowo)</td>
<td>brak – at-least-once, idempotencja</td>
</tr>
<tr>
<td>Język</td>
<td>Java</td>
<td>dowolny</td>
</tr>
<tr>
<td>Skalowanie</td>
<td>razem z silnikiem (wątki Job Executora)</td>
<td>niezależnie (liczba workerów)</td>
</tr>
<tr>
<td>Opóźnienie</td>
<td>minimalne</td>
<td>polling/long polling + HTTP</td>
</tr>
<tr>
<td>Długie operacje</td>
<td>blokują wątki Job Executora</td>
<td>naturalne (extendLock)</td>
</tr>
<tr>
<td>Wdrożenie zmian logiki</td>
<td>redeploy aplikacji z silnikiem</td>
<td>redeploy tylko workera</td>
</tr>
<tr>
<td>Testowanie</td>
<td>JUnit z silnikiem in-memory</td>
<td>mock workera / test kontraktu</td>
</tr>
</tbody>
</table>
<p>Zalecenie Camundy z czasów C7: <strong>embedded + JavaDelegate</strong> dla prostych systemów z jednym zespołem, <strong>remote engine + external tasks</strong> dla mikroserwisów i polyglot. Wiele firm robiło miks.</p>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>External task to praktycznie „prototyp” <strong>job workera</strong>. Mapowanie: <code>topic</code> → <code>job type</code>, <code>fetchAndLock</code> → <code>ActivateJobs</code> (lub <strong>job streaming</strong>, gdzie broker sam pcha joby do workerów), <code>lockDuration</code> → <code>timeout</code>, <code>handleFailure(retries, retryTimeout)</code> → <code>failJob(retries, retryBackoff)</code>, <code>handleBpmnError</code> → <code>throwError</code>, <code>extendLock</code> → <code>updateJobTimeout</code>. Różnica: w C8 <strong>retries są zdefiniowane w modelu</strong> (<code>zeebe:taskDefinition retries="3"</code>) i worker je dekrementuje, a nie ustala od zera.</p></aside>
"""),
],
quiz=[
("Worker przy każdym błędzie wywołuje handleFailure z retries=3. Co się stanie przy trwałym błędzie?", ["Po 3 próbach powstanie incydent", "Zadanie będzie ponawiane w nieskończoność bez incydentu", "Silnik sam zmniejszy retries", "Zadanie zostanie usunięte"], 1, "W C7 to worker ustawia retries. Poprawnie: task.getRetries() == null ? N : task.getRetries() - 1. Incydent powstaje dopiero przy retries=0."),
("Za external taskiem jest JavaDelegate, który rzuca wyjątek. Co zobaczy worker przy complete?", ["Sukces – wyjątek trafi do incydentu", "Błąd complete (np. HTTP 500), bo complete wykonuje proces synchronicznie do następnego wait state i transakcja się wycofuje", "Zadanie zostanie automatycznie ukończone ponownie", "Nic – delegat wykona się później w Job Executorze"], 1, "Complete to komenda silnika. Bez async po external tasku dalsze kroki wykonują się w tej samej transakcji."),
("Do czego służy asyncResponseTimeout w fetchAndLock?", ["Do ustawienia czasu blokady zadania", "Do long pollingu – żądanie czeka na pojawienie się zadań zamiast od razu zwracać pustą listę", "Do timeoutu complete", "Do retry"], 1, "Long polling ogranicza liczbę zapytań do bazy i skraca opóźnienie reakcji workera."),
("Dlaczego worker external taska powinien być idempotentny?", ["Bo zadanie może zostać wykonane więcej niż raz (wygaśnięcie blokady, utracone complete)", "Bo silnik zawsze wykonuje go dwa razy", "Bo REST API tego wymaga", "Nie musi być"], 0, "Gwarancja to at-least-once. Wygasła blokada lub błąd sieci przy complete prowadzą do powtórzenia."),
("Co w C8 odpowiada topic z external tasks C7?", ["correlationKey", "job type w zeebe:taskDefinition", "bpmnProcessId", "tenant"], 1, "Worker C8 subskrybuje job type, tak jak worker C7 subskrybował topic."),
],
mins=[4, 4, 6, 4, 4],
qmin=3,
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm08_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
M['mins'] = [n + _X['extra'](_X['PL'][i]) for i, n in enumerate(M['mins'])]
