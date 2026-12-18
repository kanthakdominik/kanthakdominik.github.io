import html, re


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


def extra(h):
    """Reading minutes of an addition (same formula as the Camunda 8 course, no minimum)."""
    if not h:
        return 0
    words = len(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).split())
    return round(words / 90 + h.count('<pre>') * 1.5)


LAB_POM = """
<parent><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-parent</artifactId>
        <version>3.5.8</version></parent>
<dependencyManagement><dependencies><dependency>
  <groupId>org.camunda.bpm</groupId><artifactId>camunda-bom</artifactId>
  <version>7.24.0</version><type>pom</type><scope>import</scope>
</dependency></dependencies></dependencyManagement>
<!-- camunda-bpm-spring-boot-starter-rest, -webapp, camunda-engine-plugin-spin,
     camunda-spin-dataformat-json-jackson, spring-boot-starter-jdbc, postgresql, h2
     + (added during the course) camunda-engine-plugin-connect, camunda-connect-http-client,
       groovy-jsr223, camunda-external-task-client -->
"""

LAB_OUT = """
target/c7lab-1.0.jar: 69.9 MB, 118 jars in BOOT-INF/lib, 28 of them Camunda
(module 1: 59.8 MB with only the starters, Spin and the JDBC drivers)
start: 5.2-10 s depending on the run, about 6 s with PostgreSQL in a container
"""

CFG_OUT = """
M12 A historyLevel=full jdbcBatchProcessing=true databaseSchemaUpdate=true idGenerator=StrongUuidGenerator
      enforceHistoryTimeToLive=true historyCleanupBatchWindowStartTime=null

--camunda.bpm.histroy-level=audit           (typo)
M12 A historyLevel=full ...                  started without a warning

--camunda.bpm.history-level=audit, existing database created with full:
ProcessEngineException: historyLevel mismatch: configuration says HistoryLevelAudit(name=audit, id=2)
and database says HistoryLevelFull(name=full, id=3)        -> the application does not start

--camunda.bpm.history-level=audit, new H2 database:
M12 C history rows for one instance with 5 updates: hi_detail=0 hi_actinst=3 hi_varinst=1
(with full, same instance: hi_detail=6 hi_actinst=3 hi_varinst=1)

--camunda.bpm.database.schema-update=false, empty database:
ENGINE-03057 There are no Camunda tables in the database. Hint: Set <property name="databaseSchemaUpdate"
to value="true" or value="create-drop" ...                 -> the application does not start
"""

DEPLOY_OUT = """
--camunda.bpm.deployment-resource-pattern=file:/tmp/c7m12/res/*.bpmn      (a.bpmn -> m12a, b.bpmn -> m12b)

first start:
M12 B deployments: [SpringAutoDeployment/null@07:41:48 ...]
M12 B definitions m12a/m12b: [m12a v1 dep=7b88548a, m12b v1 dep=7b88548a]

restart without changes:   no new deployment
change only b.bpmn (task name), restart:
M12 B deployments: [SpringAutoDeployment@07:43:23, SpringAutoDeployment@07:41:48, ...]
M12 B definitions m12a/m12b: [m12a v1 dep=7b88548a, m12a v2 dep=b4171715,
                              m12b v1 dep=7b88548a, m12b v2 dep=b4171715]
"""

EVENT_JAVA = """
@Component
public class Events {
  @EventListener public void task(DelegateTask t) {
    inc("task:" + t.getEventName());
    if ("create".equals(t.getEventName()) && "boom".equals(t.getVariable("listener")))
      throw new IllegalStateException("listener failed on task create");
  }
  @EventListener public void exec(DelegateExecution e)  { inc("execution:" + e.getEventName()); }
  @EventListener public void history(HistoryEvent h)     { inc("history:" + h.getClass().getSimpleName()); }
  @EventListener public void exec2(ExecutionEvent e)     { inc("ExecutionEvent:" + e.getEventName()); }
  @EventListener public void task2(TaskEvent e)          { inc("TaskEvent:" + e.getEventName()); }
}
// camunda.bpm.eventing.execution=true, task=true, history=true
"""

EVENT_OUT = """
one instance of m12a (start -> service task -> user task with assignee demo), 5 variable updates:
M12 D events: {ExecutionEvent:end=2, ExecutionEvent:start=4, ExecutionEvent:take=2,
               TaskEvent:assignment=1, TaskEvent:create=1,
               execution:end=2, execution:start=4, execution:take=2,
               history:HistoricActivityInstanceEventEntity=7, history:HistoricIdentityLinkLogEventEntity=1,
               history:HistoricProcessInstanceEventEntity=1, history:HistoricTaskInstanceEventEntity=2,
               history:HistoricVariableUpdateEventEntity=6, task:assignment=1, task:create=1}
M12 D listener throwing on task create -> ProcessEngineException: ENGINE-03051 There was an exception while
      invoking the TaskListener. Message: 'listener failed on task create'
"""

PLUGIN_JAVA = """
@Component
public class GlobalAsyncPlugin extends AbstractProcessEnginePlugin {
  public void preInit(ProcessEngineConfigurationImpl cfg) {
    if (cfg.getCustomPreBPMNParseListeners() == null) cfg.setCustomPreBPMNParseListeners(new ArrayList<>());
    cfg.getCustomPreBPMNParseListeners().add(new AbstractBpmnParseListener() {
      public void parseServiceTask(Element el, ScopeImpl scope, ActivityImpl activity) {
        activity.setAsyncBefore(true);
        System.out.println("M12 parse listener: asyncBefore on " + activity.getId());
      }
    });
  }
}
"""

PLUGIN_OUT = """
M12 plugin preInit, existing custom parse listeners=0
M12 plugin postProcessEngineBuild engine=default
M12 parse listener: asyncBefore on x
delegate thread for the service task x:
  without the plugin: [m12@n1]                       (the caller's thread)
  with the plugin:    [camundaTaskExecutor-1@n1]     (the model has no asyncBefore)
"""

PL = [
# 1 Startery i struktura projektu
f"""
<h3>Laboratorium tego kursu jako przykład</h3>
<p>Aplikacja, na której sprawdzam wszystkie moduły, to zwykły projekt Spring Boot z BOM-em Camundy. Zależności dokładane w kolejnych modułach dobrze pokazują, jak rośnie taki projekt:</p>
{code("xml", LAB_POM)}
{code("text", LAB_OUT)}
<p>Starter 7.24.0 działa ze Spring Boot 3.5; wersję Spring Boota wybiera się przez rodzica, a wersje wszystkich artefaktów Camundy przez BOM, bez podawania wersji przy każdej zależności. Wyjątkiem był konektor HTTP z grupy <code>org.camunda.connect</code>, któremu trzeba było podać wersję jawnie. Wtyczki Spin i Connect zostały zarejestrowane automatycznie, gdy tylko pojawiły się na ścieżce klas, bez żadnej klasy konfiguracyjnej.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Jedna wersja w jednym miejscu</b></div><p>Trzymaj wersję Camundy tylko w imporcie BOM. Przy aktualizacji (w C7 już tylko do linii Enterprise albo do forka) zmieniasz jedną liczbę, a nie szukasz jej w kilkunastu zależnościach.</p></aside>
""",
# 2 Konfiguracja application.yaml
f"""
<h3>Co starter ustawia i co się dzieje przy błędnej konfiguracji</h3>
{code("text", CFG_OUT)}
<p>Starter domyślnie włącza poziom historii <code>full</code>, wsadowe zapisy JDBC, automatyczną aktualizację schematu i wymóg TTL. Cztery doświadczenia pokazują, jak konfiguracja potrafi zaskoczyć.</p>
<ol>
<li>Literówka w nazwie właściwości (<code>histroy-level</code>) przeszła bez ostrzeżenia, a silnik działał dalej z historią <code>full</code>. Spring Boot nie sprawdza nieznanych kluczy pod <code>camunda.bpm</code>.</li>
<li>Zmiana poziomu historii na istniejącej bazie zatrzymała aplikację: poziom zapisany w bazie przy pierwszym starcie musi zgadzać się z konfiguracją. Zmiana poziomu na produkcji to więc świadoma operacja na bazie, a nie jedna linia w YAML.</li>
<li>Na nowej bazie <code>audit</code> zrobił to, czego oczekujemy: pięć zmian zmiennej nie dodało ani jednego wiersza do <code>ACT_HI_DETAIL</code>, przy sześciu wierszach w trybie <code>full</code>.</li>
<li><code>schema-update: false</code> na pustej bazie zatrzymał start z jasnym komunikatem ENGINE-03057. To właściwe ustawienie dla produkcji, gdzie schemat tworzą skrypty SQL albo Liquibase, a aplikacja nie powinna zmieniać struktury bazy.</li>
</ol>
""",
# 3 Auto-deployment
f"""
<h3>Zmiana jednego pliku daje nowe wersje wszystkich</h3>
<p>Wzorcem <code>deployment-resource-pattern</code> wskazałem katalog z dwoma procesami poza plikiem JAR, żeby móc je zmieniać bez przebudowy aplikacji:</p>
{code("text", DEPLOY_OUT)}
<p>Restart bez zmian nie utworzył nowego wdrożenia, bo starter filtruje duplikaty. Po zmianie samej nazwy zadania w <code>b.bpmn</code> powstało nowe wdrożenie <code>SpringAutoDeployment</code>, a w nim nowe wersje obu procesów, także niezmienionego <code>m12a</code>. Starter traktuje wszystkie znalezione zasoby jako jedną paczkę, więc zmiana jednego pliku wersjonuje całość.</p>
<p>W praktyce oznacza to, że wersja procesu w Cockpicie nie mówi, czy jego treść się zmieniła. Raporty „ile instancji działa na starej wersji” i migracje instancji (moduł o operacjach) trzeba planować z tym w pamięci. Gdy procesy zmieniają się w różnym rytmie, pomaga podział na osobne wdrożenia, na przykład przez <code>processes.xml</code> z kilkoma archiwami albo przez własny kod wdrożeniowy.</p>
""",
# 4 Eventing bridge
f"""
<h3>Ile zdarzeń daje jedna instancja</h3>
{code("java", EVENT_JAVA)}
{code("text", EVENT_OUT)}
<p>Jedna krótka instancja dała kilkadziesiąt zdarzeń. Każde zdarzenie wykonania i zadania przyszło dwa razy: raz jako obiekt silnika (<code>DelegateExecution</code>, <code>DelegateTask</code>), raz jako niezmienna kopia (<code>ExecutionEvent</code>, <code>TaskEvent</code>). Kopia nadaje się do przekazania dalej, na przykład do wysłania powiadomienia po zakończeniu transakcji, a obiekt silnika daje dostęp do zmiennych. Zdarzenia historii pokazują, co silnik zapisuje: siedem wpisów o aktywnościach, sześć o zmianach zmiennej, dwa o zadaniu.</p>
<p>Listener Springa działa w transakcji silnika jak zwykły task listener. Wyjątek w nim zatrzymał start instancji błędem ENGINE-03051. Wygodny <code>@EventListener</code> potrafi więc zablokować wszystkie procesy, jeśli na przykład serwis powiadomień przestanie odpowiadać.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Efekty uboczne po zatwierdzeniu</b></div><p>Do wysyłki powiadomień używaj <code>@TransactionalEventListener(phase = AFTER_COMMIT)</code> albo kolejki. Wtedy błąd powiadomienia nie cofnie procesu, a powiadomienie nie wyjdzie dla zmiany, która się wycofała.</p></aside>
""",
# 5 Pluginy
f"""
<h3>Plugin, który dodaje asyncBefore wszędzie</h3>
{code("java", PLUGIN_JAVA)}
{code("text", PLUGIN_OUT)}
<p>Plugin jako bean Springa został wykryty automatycznie i wywołany przed zbudowaniem silnika. Listener parsera ustawił <code>asyncBefore</code> na zadaniu serwisowym przy wdrożeniu, więc delegat wykonał się w wątku job executora, chociaż model nie ma żadnego atrybutu asynchronicznego. Działa to dla wszystkich procesów wdrożonych przez tę aplikację, także starych wersji parsowanych ponownie po restarcie.</p>
<p>To silne narzędzie do wymuszania zasad (na przykład „każde wywołanie zewnętrzne ma punkt zapisu”), ale ukrywa zachowanie przed osobą czytającą diagram. Model w Cockpicie i w Modelerze wygląda na synchroniczny, a działa inaczej. Jeśli taki plugin istnieje, jego zasady powinny być opisane razem z procesami.</p>
""",
]

EN = [
# 1
f"""
<h3>This course's lab as an example</h3>
<p>The application on which I check every module is an ordinary Spring Boot project with the Camunda BOM. The dependencies added in later modules show well how such a project grows:</p>
{code("xml", LAB_POM)}
{code("text", LAB_OUT)}
<p>Starter 7.24.0 works with Spring Boot 3.5; the Spring Boot version is chosen through the parent, and the versions of all Camunda artifacts through the BOM, without a version on each dependency. The exception was the HTTP connector from the <code>org.camunda.connect</code> group, which needed an explicit version. The Spin and Connect plugins were registered automatically as soon as they appeared on the classpath, without any configuration class.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>One version in one place</b></div><p>Keep the Camunda version only in the BOM import. On an upgrade (for C7 now only to the Enterprise line or to a fork) you change one number instead of hunting for it in a dozen dependencies.</p></aside>
""",
# 2
f"""
<h3>What the starter sets and what happens with a wrong configuration</h3>
{code("text", CFG_OUT)}
<p>By default the starter enables history level <code>full</code>, JDBC batch writes, automatic schema update and the TTL requirement. Four experiments show how configuration can surprise you.</p>
<ol>
<li>A typo in a property name (<code>histroy-level</code>) passed without a warning, and the engine kept running with <code>full</code> history. Spring Boot does not check unknown keys under <code>camunda.bpm</code>.</li>
<li>Changing the history level on an existing database stopped the application: the level stored in the database at the first start must match the configuration. Changing the level in production is therefore a deliberate database operation, not one line of YAML.</li>
<li>On a new database <code>audit</code> did what we expect: five variable changes added not a single row to <code>ACT_HI_DETAIL</code>, against six rows in <code>full</code> mode.</li>
<li><code>schema-update: false</code> on an empty database stopped the start with a clear ENGINE-03057 message. This is the right setting for production, where the schema is created by SQL scripts or Liquibase and the application should not change the database structure.</li>
</ol>
""",
# 3
f"""
<h3>Changing one file gives new versions of all of them</h3>
<p>With <code>deployment-resource-pattern</code> I pointed the starter at a directory with two processes outside the JAR, so I could change them without rebuilding the application:</p>
{code("text", DEPLOY_OUT)}
<p>A restart without changes created no new deployment, because the starter filters duplicates. After changing only a task name in <code>b.bpmn</code>, a new <code>SpringAutoDeployment</code> appeared with new versions of both processes, including the unchanged <code>m12a</code>. The starter treats all resources it finds as one package, so changing one file versions everything.</p>
<p>In practice this means a process version in Cockpit does not tell you whether its content changed. Reports such as "how many instances run on an old version" and instance migrations (the operations module) must be planned with this in mind. When processes change at different rhythms, splitting them into separate deployments helps, for example through <code>processes.xml</code> with several archives or with your own deployment code.</p>
""",
# 4
f"""
<h3>How many events one instance produces</h3>
{code("java", EVENT_JAVA)}
{code("text", EVENT_OUT)}
<p>One short instance produced several dozen events. Every execution and task event arrived twice: once as the engine object (<code>DelegateExecution</code>, <code>DelegateTask</code>) and once as an immutable copy (<code>ExecutionEvent</code>, <code>TaskEvent</code>). The copy is suitable for passing on, for example for sending a notification after the transaction ends, while the engine object gives access to variables. The history events show what the engine records: seven entries about activities, six about variable changes, two about the task.</p>
<p>The Spring listener runs inside the engine transaction, like an ordinary task listener. An exception in it stopped the instance start with error ENGINE-03051. A convenient <code>@EventListener</code> can therefore block all processes if, for example, the notification service stops responding.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Side effects after commit</b></div><p>For sending notifications use <code>@TransactionalEventListener(phase = AFTER_COMMIT)</code> or a queue. Then a notification error does not roll back the process, and no notification goes out for a change that was rolled back.</p></aside>
""",
# 5
f"""
<h3>A plugin that adds asyncBefore everywhere</h3>
{code("java", PLUGIN_JAVA)}
{code("text", PLUGIN_OUT)}
<p>The plugin, as a Spring bean, was detected automatically and called before the engine was built. The parse listener set <code>asyncBefore</code> on the service task at deployment, so the delegate ran in a job executor thread although the model has no asynchronous attribute. This applies to all processes deployed by this application, including old versions parsed again after a restart.</p>
<p>It is a powerful tool for enforcing rules (for example "every external call has a save point"), but it hides behaviour from whoever reads the diagram. The model in Cockpit and in the Modeler looks synchronous, yet it behaves differently. If such a plugin exists, its rules should be documented together with the processes.</p>
""",
]
