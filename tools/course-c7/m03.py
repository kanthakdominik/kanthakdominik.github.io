M = dict(
n=3, t="Process Engine API", short="Engine API", track="Java Developer",
intro="Serwisy silnika, uruchamianie i odpytywanie instancji, drzewo egzekucji, REST API i wyjątki – czyli wszystko, czym kod aplikacji „rozmawia” z silnikiem.",
lessons=[
("ProcessEngine i serwisy", r"""
<p>Punkt wejścia to <code>ProcessEngine</code> (w Spring Boot – bean; poza Springiem <code>ProcessEngines.getDefaultProcessEngine()</code> albo <code>ProcessEngineConfiguration...buildProcessEngine()</code>). Z niego bierze się serwisy – w Springu wstrzykuje się je bezpośrednio.</p>
<table>
<thead>
<tr>
<th>Serwis</th>
<th>Do czego</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>RepositoryService</code></td>
<td>deploymenty, definicje procesów/decyzji, zawieszanie definicji, model BPMN (<code>getBpmnModelInstance</code>)</td>
</tr>
<tr>
<td><code>RuntimeService</code></td>
<td>start instancji, korelacja komunikatów, sygnały, zmienne, modyfikacja i migracja instancji, zapytania o executions/instancje/incydenty/subskrypcje</td>
</tr>
<tr>
<td><code>TaskService</code></td>
<td>user taski: zapytania, claim, complete, delegate, assignee, komentarze, załączniki, zmienne taska</td>
</tr>
<tr>
<td><code>HistoryService</code></td>
<td>zapytania o historię, raporty, history cleanup, usuwanie historii</td>
</tr>
<tr>
<td><code>ManagementService</code></td>
<td>joby (execute, set retries, suspend), job definitions, batche, metryki, właściwości silnika, tabele (<code>getTableCount</code>)</td>
</tr>
<tr>
<td><code>IdentityService</code></td>
<td>użytkownicy, grupy, tenanci, <code>setAuthenticatedUserId</code></td>
</tr>
<tr>
<td><code>AuthorizationService</code></td>
<td>autoryzacje</td>
</tr>
<tr>
<td><code>ExternalTaskService</code></td>
<td>fetchAndLock, complete, handleFailure, handleBpmnError – API Java dla external tasks</td>
</tr>
<tr>
<td><code>DecisionService</code></td>
<td>wykonywanie decyzji DMN</td>
</tr>
<tr>
<td><code>FormService</code></td>
<td>formularze (start/task form data, klucze)</td>
</tr>
<tr>
<td><code>FilterService</code></td>
<td>filtry Tasklisty</td>
</tr>
<tr>
<td><code>CaseService</code></td>
<td>CMMN</td>
</tr>
</tbody>
</table>
<p>Każde wywołanie metody serwisu to <strong>Command</strong> wykonywany przez <code>CommandExecutor</code> w ramach własnego <code>CommandContext</code> – czyli w osobnej (lub dołączonej do istniejącej) transakcji. Wszystkie serwisy są thread-safe.</p>
<pre><code class="language-java">@Service
@RequiredArgsConstructor
class OrderStarter {
  private final RuntimeService runtimeService;

  public String start(Order order) {
    ProcessInstance pi = runtimeService.startProcessInstanceByKey(
        &quot;order-process&quot;,
        order.getId(),                         // business key
        Variables.createVariables()
            .putValue(&quot;orderId&quot;, order.getId())
            .putValue(&quot;amount&quot;, order.getTotal()));
    return pi.getId();
  }
}
</code></pre>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>Brak lokalnego silnika – zamiast serwisów jest <strong>klient</strong> (<code>CamundaClient</code>, wcześniej <code>ZeebeClient</code>) i REST API: <code>newCreateInstanceCommand().bpmnProcessId("order-process").latestVersion().variables(...).send()</code>. Zapytania o stan (historia, taski) idą do API opartego o secondary storage (Elasticsearch/OpenSearch lub RDBMS), a nie do „tej samej bazy”.</p></aside>
"""),
("Startowanie instancji i business key", r"""
<p>Warianty startu:</p>
<pre><code class="language-java">// najprostsze
runtimeService.startProcessInstanceByKey(&quot;order-process&quot;, businessKey, vars);

// po ID konkretnej definicji (konkretna wersja)
runtimeService.startProcessInstanceById(&quot;order-process:7:a1b2...&quot;, vars);

// przez komunikat (message start event)
runtimeService.createMessageCorrelation(&quot;OrderReceived&quot;)
    .processInstanceBusinessKey(orderId)
    .setVariables(vars)
    .correlateStartMessage();

// builder – start w środku procesu, zwrot zmiennych
ProcessInstanceWithVariables pi = runtimeService
    .createProcessInstanceByKey(&quot;order-process&quot;)
    .businessKey(orderId)
    .setVariables(vars)
    .startBeforeActivity(&quot;ReserveStock&quot;)   // pomija początek procesu
    .executeWithVariablesInReturn();
</code></pre>
<p><strong>Business key</strong> to identyfikator domenowy (np. numer zamówienia) zapisany na instancji (<code>BUSINESS_KEY_</code> w <code>ACT_RU_EXECUTION</code> i <code>ACT_HI_PROCINST</code>).</p>
<ul>
<li>Nie musi być unikalny (silnik tego nie wymusza) – unikalność trzeba zapewnić samemu, jeśli jest potrzebna.</li>
<li>Jest indeksowany i bardzo wygodny do korelacji: <code>.processInstanceBusinessKey("ORD-123")</code>.</li>
<li>Widać go w Cockpicie, filtruje się po nim w Tasklist.</li>
<li>Nie przechodzi automatycznie do call activity (trzeba <code>camunda:in businessKey</code>).</li>
<li>Można go zmienić: <code>runtimeService.updateBusinessKey(...)</code> lub w delegacie <code>execution.setProcessBusinessKey(...)</code>.</li>
</ul>
<p>Wywołanie <code>startProcessInstanceByKey</code> <strong>wykonuje proces synchronicznie aż do pierwszego wait state</strong> i dopiero wtedy wraca. Jeśli po drodze są trzy service taski bez async – wywołujący (np. kontroler REST) czeka na nie wszystkie, a wyjątek w trzecim wycofa start całej instancji.</p>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p><code>createInstance</code> zwraca od razu po zapisaniu komendy (instancja „żyje” asynchronicznie). Wariant <code>withResult()</code> pozwala poczekać na zakończenie. Klasycznego business key brak – zamiast niego używa się zmiennej korelacyjnej; Camunda zapowiadała pole <em>business ID</em> w nowszych wersjach 8.x.</p></aside>
"""),
("Query API", r"""
<p>Każdy serwis ma fluent query. Zawsze kończy się <code>list()</code>, <code>listPage(first, max)</code>, <code>singleResult()</code> albo <code>count()</code>.</p>
<pre><code class="language-java">List&lt;Task&gt; tasks = taskService.createTaskQuery()
    .processDefinitionKey(&quot;order-process&quot;)
    .taskCandidateGroup(&quot;managers&quot;)
    .taskUnassigned()
    .processVariableValueGreaterThan(&quot;amount&quot;, 1000)
    .orderByTaskCreateTime().desc()
    .listPage(0, 50);

long incidents = runtimeService.createIncidentQuery()
    .processDefinitionKeyIn(&quot;order-process&quot;)
    .count();

HistoricProcessInstance hpi = historyService.createHistoricProcessInstanceQuery()
    .processInstanceBusinessKey(&quot;ORD-123&quot;)
    .singleResult();   // NIE używaj, jeśli może być &gt; 1 wynik – rzuci wyjątek
</code></pre>
<p>Rzeczy, które wychodzą w praktyce:</p>
<ul>
<li><code>singleResult()</code> rzuca <code>ProcessEngineException</code>, gdy wyników jest więcej niż jeden.</li>
<li>Filtrowanie po wartościach zmiennych (<code>processVariableValueEquals</code>, <code>variableValueLike</code>) robi JOIN z <code>ACT_RU_VARIABLE</code> – przy milionach wierszy potrafi być wolne. Wartości string &gt; ok. 4000 znaków nie są filtrowalne.</li>
<li>Zapytania są <strong>OR</strong>-owalne: <code>.or().taskAssignee("x").taskCandidateGroup("y").endOr()</code>.</li>
<li><code>createNativeProcessInstanceQuery().sql("...")</code> – natywne SQL, gdy fluent API nie wystarcza (prefiks tabel: <code>managementService.getTableName(...)</code>).</li>
<li><strong>Paginacja zawsze.</strong> <code>list()</code> na tabeli historii w produkcji to proszenie się o OOM.</li>
</ul>
"""),
("Drzewo egzekucji i activity instances", r"""
<p>Ten temat jest kluczowy przy debugowaniu i operacjach na instancjach. Instancja procesu w runtime to <strong>drzewo executions</strong> (<code>ACT_RU_EXECUTION</code>):</p>
<ul>
<li><strong>Process instance</strong> = korzeń drzewa (execution, której <code>id == processInstanceId</code>).</li>
<li>Bramka równoległa tworzy <strong>concurrent executions</strong> – po jednej na gałąź.</li>
<li>Elementy z własnym scope (subprocess, aktywność z boundary eventem, aktywność z input/output, multi-instance) tworzą <strong>scope executions</strong> – w nich żyją zmienne lokalne.</li>
<li>Silnik w razie potrzeby „kompaktuje” drzewo, więc liczba executions nie odpowiada 1:1 liczbie aktywnych tokenów.</li>
</ul>
<p>Ponieważ drzewo executions jest szczegółem implementacyjnym, C7 udostępnia czytelniejszy obraz: <strong>drzewo activity instances</strong>.</p>
<pre><code class="language-java">ActivityInstance tree = runtimeService.getActivityInstance(processInstanceId);
// ProcessInstance
//  ├─ SubProcess_1 (activity instance)
//  │   └─ UserTask_A
//  └─ UserTask_B
for (ActivityInstance child : tree.getChildActivityInstances()) { ... }
tree.getActivityInstances(&quot;UserTask_A&quot;);   // po ID aktywności
</code></pre>
<p>Activity instance ID (np. <code>UserTask_A:3f8e...</code>) jest potrzebne przy <strong>modyfikacji instancji</strong> (<code>cancelActivityInstance(...)</code>) i to właśnie ten widok pokazuje Cockpit („tokeny” na diagramie).</p>
"""),
("REST API", r"""
<p>Każda dystrybucja (Run, Spring Boot z <code>camunda-bpm-spring-boot-starter-rest</code>, shared engine) może wystawić REST API pod <strong><code>/engine-rest</code></strong> (w Run: <code>/engine-rest</code>, w Spring Boot domyślnie też <code>/engine-rest</code>). Pokrywa praktycznie całe Java API.</p>
<pre><code class="language-http">POST /engine-rest/process-definition/key/order-process/start
Content-Type: application/json

{
  &quot;businessKey&quot;: &quot;ORD-123&quot;,
  &quot;variables&quot;: {
    &quot;amount&quot;:   { &quot;value&quot;: 1500, &quot;type&quot;: &quot;Integer&quot; },
    &quot;customer&quot;: { &quot;value&quot;: &quot;{\&quot;id\&quot;:7}&quot;, &quot;type&quot;: &quot;Json&quot; }
  },
  &quot;withVariablesInReturn&quot;: true
}
</code></pre>
<p>Kluczowe endpointy: <code>/process-definition</code>, <code>/process-instance</code>, <code>/task</code> (<code>/task/{id}/complete</code>, <code>/claim</code>), <code>/message</code> (korelacja), <code>/signal</code>, <code>/external-task</code> (<code>/fetchAndLock</code>, <code>/{id}/complete</code>, <code>/failure</code>, <code>/bpmnError</code>), <code>/job</code> (<code>/{id}/retries</code>), <code>/incident</code>, <code>/history/*</code>, <code>/deployment/create</code> (multipart – tak deployuje Modeler), <code>/decision-definition/key/{key}/evaluate</code>.</p>
<p>Zmienne w REST mają format <strong><code>{ "value": ..., "type": ..., "valueInfo": {...} }</code></strong> – obiekty Java wysyła się jako <code>"type": "Object"</code> z <code>valueInfo.objectTypeName</code> i <code>serializationDataFormat: "application/json"</code>.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Bezpieczeństwo REST API</b></div><p><strong>REST API C7 domyślnie nie ma uwierzytelniania.</strong> Trzeba włączyć filtr (np. <code>HttpBasicAuthenticationFilter</code> dla Basic Auth z IdentityService) lub zabezpieczyć je własnym mechanizmem (Spring Security, gateway). W Camunda Run włącza się to w <code>production.yml</code> (<code>camunda.bpm.run.auth.enabled: true</code>). Otwarte <code>/engine-rest</code> na produkcji to realny incydent bezpieczeństwa – pozwala m.in. wdrożyć proces ze skryptem.</p></aside>
<p>OpenAPI: C7 udostępnia specyfikację OpenAPI REST API (od 7.13) – z niej można wygenerować klienta.</p>
"""),
("Wyjątki silnika", r"""
<table>
<thead>
<tr>
<th>Wyjątek</th>
<th>Kiedy</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>ProcessEngineException</code></td>
<td>bazowy (RuntimeException) – dowolny błąd silnika</td>
</tr>
<tr>
<td><code>OptimisticLockingException</code></td>
<td>konflikt współbieżnej modyfikacji tych samych danych (<code>REV_</code>)</td>
</tr>
<tr>
<td><code>NullValueException</code> / <code>NotFoundException</code></td>
<td>brak obiektu o podanym ID (np. task już ukończony)</td>
</tr>
<tr>
<td><code>BadUserRequestException</code></td>
<td>niepoprawne wywołanie API (w REST → 400)</td>
</tr>
<tr>
<td><code>MismatchingMessageCorrelationException</code></td>
<td>korelacja: 0 lub &gt;1 pasujących subskrypcji przy <code>correlate()</code></td>
</tr>
<tr>
<td><code>AuthorizationException</code></td>
<td>brak uprawnień (gdy autoryzacje włączone)</td>
</tr>
<tr>
<td><code>SuspendedEntityInteractionException</code></td>
<td>operacja na zawieszonej instancji/definicji</td>
</tr>
<tr>
<td><code>ScriptEvaluationException</code>, <code>ProcessEngineException</code> z <code>PropertyNotFoundException</code> w środku</td>
<td>błąd skryptu / wyrażenia</td>
</tr>
<tr>
<td><code>BpmnError</code></td>
<td><strong>nie jest błędem technicznym</strong> – rzucany z kodu, łapany przez error event w modelu</td>
</tr>
</tbody>
</table>
<p>W REST API wyjątki mapują się na JSON <code>{"type": "...", "message": "...", "code": ...}</code> ze statusem 400/404/500. Od 7.15 jest pole <code>code</code> z kodami błędów (np. dla OLE).</p>
"""),
],
quiz=[
("Klient wywołuje startProcessInstanceByKey. Proces ma: start → service A → service B → user task. Kiedy wywołanie wróci?", ["Natychmiast po zapisaniu instancji", "Po wykonaniu A i B, gdy instancja dotrze do user taska (wait state) i transakcja zostanie zatwierdzona", "Po ukończeniu user taska", "Po wykonaniu A"], 1, "Silnik wykonuje proces synchronicznie w wątku wywołującego aż do pierwszego wait state. Wyjątek w B wycofa również start instancji."),
("Czym jest business key w C7?", ["Unikalnym kluczem technicznym wymuszanym przez bazę", "Identyfikatorem domenowym instancji, indeksowanym, ale bez wymuszonej unikalności", "Kluczem definicji procesu", "Kluczem szyfrowania zmiennych"], 1, "Business key to pole na instancji służące do korelacji i wyszukiwania. Silnik nie gwarantuje unikalności."),
("Do czego służy runtimeService.getActivityInstance(processInstanceId)?", ["Zwraca listę wierszy z ACT_RU_EXECUTION", "Zwraca drzewo activity instances – logiczny obraz, gdzie są tokeny – potrzebny m.in. do modyfikacji instancji", "Zwraca historię aktywności", "Uruchamia aktywność"], 1, "Drzewo executions jest szczegółem implementacyjnym (kompaktowanie, scope executions). Activity instance tree to stabilny, logiczny widok używany przez Cockpit i API modyfikacji."),
("Jaki jest domyślny stan uwierzytelniania REST API C7?", ["Wyłączone – trzeba samodzielnie włączyć filtr lub zabezpieczyć endpoint", "Basic Auth włączony", "OAuth2 włączony", "mTLS włączony"], 0, "/engine-rest domyślnie jest otwarte. W Spring Boot rejestruje się filtr (np. HttpBasicAuthenticationFilter), w Run – camunda.bpm.run.auth.enabled."),
("Co się stanie przy taskQuery()...singleResult(), gdy pasują 3 zadania?", ["Zwróci pierwsze", "Zwróci null", "Rzuci ProcessEngineException", "Zwróci losowe"], 2, "singleResult() oczekuje 0 lub 1 wyniku. Przy większej liczbie rzuca wyjątek – częsty błąd w kodzie, który „zawsze działał” na danych testowych."),
],
mins=[6, 6, 4, 4, 5, 4],
qmin=3,
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm03_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
M['mins'] = [n + _X['extra'](_X['PL'][i]) for i, n in enumerate(M['mins'])]
