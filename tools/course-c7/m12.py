M = dict(
n=12, t="Spring Boot, aplikacja procesowa i rozszerzanie silnika", short="Spring Boot i pluginy", track="Java Developer",
intro="Startery, konfiguracja `application.yaml`, auto-deployment i `processes.xml`, eventing bridge, pluginy silnika i punkty rozszerzeń – czyli jak wyglądał typowy projekt C7.",
lessons=[
("Startery i struktura projektu", r"""
<pre><code class="language-xml">&lt;dependencyManagement&gt;
  &lt;dependencies&gt;
    &lt;dependency&gt;
      &lt;groupId&gt;org.camunda.bpm&lt;/groupId&gt;
      &lt;artifactId&gt;camunda-bom&lt;/artifactId&gt;
      &lt;version&gt;7.22.0&lt;/version&gt;&lt;type&gt;pom&lt;/type&gt;&lt;scope&gt;import&lt;/scope&gt;
    &lt;/dependency&gt;
  &lt;/dependencies&gt;
&lt;/dependencyManagement&gt;

&lt;dependency&gt;&lt;groupId&gt;org.camunda.bpm.springboot&lt;/groupId&gt;
  &lt;artifactId&gt;camunda-bpm-spring-boot-starter-webapp&lt;/artifactId&gt;&lt;/dependency&gt;   &lt;!-- silnik + Cockpit/Tasklist/Admin --&gt;
&lt;dependency&gt;&lt;groupId&gt;org.camunda.bpm.springboot&lt;/groupId&gt;
  &lt;artifactId&gt;camunda-bpm-spring-boot-starter-rest&lt;/artifactId&gt;&lt;/dependency&gt;     &lt;!-- /engine-rest --&gt;
&lt;dependency&gt;&lt;groupId&gt;org.camunda.bpm&lt;/groupId&gt;
  &lt;artifactId&gt;camunda-engine-plugin-spin&lt;/artifactId&gt;&lt;/dependency&gt;               &lt;!-- JSON przez Spin --&gt;
&lt;dependency&gt;&lt;groupId&gt;org.camunda.spin&lt;/groupId&gt;
  &lt;artifactId&gt;camunda-spin-dataformat-json-jackson&lt;/artifactId&gt;&lt;/dependency&gt;
</code></pre>
<p>Warianty: <code>camunda-bpm-spring-boot-starter</code> (sam silnik), <code>-webapp-ee</code> (EE, wymaga repozytorium i licencji), <code>-test</code>, <code>-external-task-client</code>. Wersja startera = wersja silnika (od 7.13 wspólne numerowanie).</p>
<p>Typowy układ repozytorium:</p>
<pre><code class="language-text">src/main/java/com/acme/order/
  OrderApplication.java          @SpringBootApplication (+ @EnableProcessApplication)
  delegate/                      JavaDelegate'y (beany)
  listener/                      execution/task listenery
  service/                       logika domenowa
  config/CamundaConfig.java      pluginy, filtry REST, konfiguracja
src/main/resources/
  bpmn/order.bpmn, dmn/discount.dmn, forms/*.form
  META-INF/processes.xml         (puste lub z konfiguracją, jeśli @EnableProcessApplication)
  application.yaml
src/test/java/...                testy procesów (moduł 13)
</code></pre>
"""),
("Konfiguracja application.yaml", r"""
<pre><code class="language-yaml">camunda:
  bpm:
    admin-user: { id: admin, password: ${ADMIN_PASSWORD}, first-name: Admin }
    filter: { create: &quot;All tasks&quot; }
    default-serialization-format: application/json
    history-level: audit              # starter domyślnie: full
    authorization: { enabled: true }
    database:
      schema-update: false            # prod: false + skrypty SQL / Liquibase
      type: postgres
      jdbc-batch-processing: true
    auto-deployment-enabled: true
    webapp:
      application-path: /camunda      # Cockpit: /camunda/app/cockpit/
    job-execution: { enabled: true, core-pool-size: 5, max-pool-size: 20 }
    generic-properties:
      properties:
        enforceHistoryTimeToLive: true
        historyCleanupBatchWindowStartTime: &quot;22:00&quot;
        historyCleanupBatchWindowEndTime: &quot;05:00&quot;
        failedJobRetryTimeCycle: R3/PT5M
        javaSerializationFormatEnabled: false
    eventing: { execution: true, task: true, history: true }
spring:
  datasource:
    url: jdbc:postgresql://db:5432/camunda
</code></pre>
<ul>
<li><code>generic-properties</code> to furtka do <strong>dowolnej</strong> właściwości <code>ProcessEngineConfigurationImpl</code>, której starter nie wystawia wprost.</li>
<li><code>database.schema-update</code>: <code>true</code> (domyślnie – tworzy/aktualizuje schemat przy starcie; wygodne lokalnie, ryzykowne na produkcji), <code>false</code> (sprawdza zgodność, nie zmienia), <code>create-drop</code> (testy). Na produkcji schemat zakłada się skryptami SQL z dystrybucji lub <strong>Liquibase</strong> (changelog dostarczany od 7.16).</li>
<li>Baza Camundy może być osobnym schematem tej samej bazy co dane domenowe – wtedy działa wspólna transakcja (moduł 06).</li>
</ul>
"""),
("Auto-deployment i processes.xml", r"""
<p><strong>Bez <code>@EnableProcessApplication</code>:</strong> starter skanuje classpath (<code>deployment-resource-pattern</code>, domyślnie <code>*.bpmn</code>, <code>*.bpmn20.xml</code>, <code>*.dmn</code>, <code>*.cmmn</code>, formularze) i wdraża przy starcie jako jeden deployment z duplicate filtering – nowa wersja powstaje tylko przy zmianie pliku.</p>
<p><strong>Z <code>@EnableProcessApplication</code>:</strong> aplikacja Spring Boot staje się <em>process application</em> i deployment sterowany jest przez <code>META-INF/processes.xml</code>:</p>
<pre><code class="language-xml">&lt;process-application xmlns=&quot;http://www.camunda.org/schema/1.0/ProcessApplication&quot;&gt;
  &lt;process-archive name=&quot;order-archive&quot;&gt;
    &lt;process-engine&gt;default&lt;/process-engine&gt;
    &lt;properties&gt;
      &lt;property name=&quot;isDeleteUponUndeploy&quot;&gt;false&lt;/property&gt;
      &lt;property name=&quot;isScanForProcessDefinitions&quot;&gt;true&lt;/property&gt;
      &lt;property name=&quot;isResumePreviousVersions&quot;&gt;true&lt;/property&gt;
      &lt;property name=&quot;resumePreviousBy&quot;&gt;process-definition-key&lt;/property&gt;
    &lt;/properties&gt;
  &lt;/process-archive&gt;
&lt;/process-application&gt;
</code></pre>
<p>Daje to m.in.: <code>@PostDeploy</code>/<code>@PreUndeploy</code> (np. start procesu po wdrożeniu), <strong>resume previous versions</strong> (rejestracja starych deploymentów w deployment-aware Job Executorze), kontekst process application dla delegatów i deserializacji.</p>
<p><code>isDeleteUponUndeploy=true</code> na produkcji = usunięcie deploymentu (i instancji!) przy wyłączeniu aplikacji. Klasyczna mina z przykładów.</p>
"""),
("Eventing bridge", r"""
<p>Starter potrafi publikować zdarzenia silnika jako <strong>zdarzenia Springa</strong> (<code>camunda.bpm.eventing.*</code>):</p>
<pre><code class="language-java">@Component
class ProcessEventsListener {

  @EventListener(condition = &quot;#task.eventName == 'create'&quot;)
  public void onTaskCreated(DelegateTask task) {
    notifications.newTask(task.getAssignee(), task.getName());
  }

  @EventListener
  public void onExecutionEvent(DelegateExecution execution) { /* start/end/take wszystkich elementów */ }

  @EventListener
  public void onHistoryEvent(HistoryEvent event) { /* np. wysyłka do ELK/Kafki */ }
}
</code></pre>
<p>To globalne listenery bez dotykania modeli – popularne do audytu, metryk i powiadomień. Listenery DelegateExecution/DelegateTask działają <strong>synchronicznie w transakcji silnika</strong> (wyjątek = rollback). Przy wysyłce na zewnątrz lepiej <code>@TransactionalEventListener(phase = AFTER_COMMIT)</code> i dane skopiowane do własnego obiektu (DelegateExecution jest ważny tylko w trakcie komendy).</p>
"""),
("Pluginy i punkty rozszerzeń silnika", r"""
<p>Główny mechanizm modyfikacji silnika to <strong><code>ProcessEnginePlugin</code></strong> (w Spring Boot – bean):</p>
<pre><code class="language-java">@Component
public class GlobalAsyncPlugin extends AbstractProcessEnginePlugin {
  @Override
  public void preInit(ProcessEngineConfigurationImpl config) {
    config.getCustomPreBPMNParseListeners().add(new AbstractBpmnParseListener() {
      @Override
      public void parseServiceTask(Element el, ScopeImpl scope, ActivityImpl activity) {
        activity.setAsyncBefore(true);                       // np. wymuś async przed każdym service taskiem
        activity.addListener(ExecutionListener.EVENTNAME_START, auditListener);
      }
    });
  }
}
</code></pre>
<p>Najczęściej używane punkty rozszerzeń:</p>
<table>
<thead>
<tr>
<th>Rozszerzenie</th>
<th>Zastosowanie</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>BpmnParseListener</code></td>
<td>modyfikacja modelu przy deployu: globalne listenery, wymuszanie async, walidacja konwencji</td>
</tr>
<tr>
<td><code>IncidentHandler</code></td>
<td>reakcja na incydenty (alert, ticket)</td>
</tr>
<tr>
<td><code>HistoryEventHandler</code> / <code>CompositeHistoryEventHandler</code></td>
<td>historia do innego magazynu (ELK, Kafka) zamiast/obok bazy</td>
</tr>
<tr>
<td><code>CommandInterceptor</code></td>
<td>logika wokół każdej komendy (MDC, metryki, tracing)</td>
</tr>
<tr>
<td><code>FailedJobCommandFactory</code> / retry</td>
<td>własna strategia retry</td>
</tr>
<tr>
<td><code>TenantIdProvider</code></td>
<td>automatyczne przypisanie tenanta</td>
</tr>
<tr>
<td><code>DelegateInterceptor</code></td>
<td>wokół wywołań delegatów (np. kontekst bezpieczeństwa)</td>
</tr>
<tr>
<td><code>ProcessEnginePlugin</code> z identity provider</td>
<td>własne źródło użytkowników/grup</td>
</tr>
<tr>
<td><code>VariableSerializers</code></td>
<td>własne typy zmiennych</td>
</tr>
<tr>
<td><code>PasswordPolicy</code>, <code>PasswordEncryptor</code></td>
<td>polityka haseł</td>
</tr>
</tbody>
</table>
<p>Gotowe pluginy: LDAP, Spin, Connect, <code>AdministratorAuthorizationPlugin</code>, a ze społeczności m.in. Keycloak identity provider i eksportery metryk do Prometheusa.</p>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>Silnik C8 nie ma pluginów w tym sensie – nie da się wstrzyknąć kodu do brokera. Rozszerzenia to: <strong>exportery</strong> (strumień rekordów do zewnętrznych systemów – odpowiednik HistoryEventHandler), interceptory gatewaya (gRPC), workery, connectory i od 8.6/8.8 execution i task listeners. Globalne zachowania typu „async przed każdym service taskiem” po prostu nie są potrzebne.</p></aside>
"""),
],
quiz=[
("Co robi camunda.bpm.database.schema-update: true przy starcie aplikacji?", ["Tworzy lub aktualizuje schemat bazy Camundy automatycznie", "Sprawdza tylko zgodność wersji", "Usuwa schemat przy zamknięciu", "Migruje instancje procesów"], 0, "To wygodne lokalnie. Na produkcji zwykle ustawia się false i zarządza schematem skryptami SQL lub Liquibase."),
("Do czego służy generic-properties w konfiguracji startera?", ["Do konfiguracji Spring Security", "Do ustawienia dowolnej właściwości ProcessEngineConfigurationImpl, której starter nie wystawia bezpośrednio", "Do definiowania zmiennych procesu", "Do konfiguracji Tasklisty"], 1, "generic-properties.properties.* mapuje się na settery konfiguracji silnika, np. failedJobRetryTimeCycle czy enforceHistoryTimeToLive."),
("Chcesz dodać execution listener do każdego service taska we wszystkich procesach bez zmiany modeli. Jakie narzędzie?", ["camunda:properties", "BpmnParseListener w ProcessEnginePlugin (lub eventing bridge Springa)", "IncidentHandler", "Task listener"], 1, "BpmnParseListener modyfikuje model wykonawczy przy deployu, np. dodając listenery lub ustawiając async."),
("Co zrobi isDeleteUponUndeploy=true w processes.xml przy wyłączaniu aplikacji?", ["Nic na produkcji", "Usunie deployment wraz z instancjami procesów", "Zawiesi instancje", "Wyczyści historię starszą niż TTL"], 1, "To ustawienie z przykładów developerskich. Na produkcji powinno być false."),
("Dlaczego wysyłkę na zewnątrz z listenera eventing bridge lepiej robić po commicie?", ["Bo DelegateExecution jest wolny", "Bo listener działa w transakcji silnika – wysłane zdarzenie mogłoby dotyczyć stanu, który zostanie wycofany", "Bo Spring tego wymaga", "Nie ma różnicy"], 1, "Synchroniczny listener w transakcji może opublikować informację o kroku, który za chwilę się wycofa. AFTER_COMMIT temu zapobiega."),
],
mins=[5, 6, 4, 4, 5],
qmin=3,
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm12_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
M['mins'] = [n + _X['extra'](_X['PL'][i]) for i, n in enumerate(M['mins'])]
