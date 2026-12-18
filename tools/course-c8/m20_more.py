import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


POM = """
<dependency>
  <groupId>io.camunda</groupId>
  <artifactId>camunda-process-test-spring</artifactId>
  <version>8.10.13</version>
  <scope>test</scope>
</dependency>
"""

RUN_OUT = """
Starting Camunda container runtime [camunda/camunda:8.10.13]
Camunda container runtime started in PT14.108851339S
[RDBMS Exporter P1 T-default] RdbmsExporter created with Configuration: flushInterval=PT0S, queueSize=1000

highValueOrderWaitsForApproval   4.606 s
lowValueOrderShipsDirectly       1.189 s
reminderAfterTwoDays             1.311 s
outOfStockEndsEarly              1.032 s
Tests run: 4, Failures: 0, Errors: 0, Skipped: 0

Process coverage:
- order: 92%
Coverage report: file:///tmp/c8m20/target/coverage-report/report.html
"""

SUITE_OUT = """
3 test classes (OrderProcessTest, OrderTestCases, AgentProcessTest)
Camunda container runtime started in PT13.768989374S
Camunda container runtime started in PT13.837563073S
Camunda container runtime started in PT14.929824082S
total 66 s
"""

TYPO_JAVA = """
process.completeUserTask(byElementId("ApproveOrder"), Map.of("approve", true));  // should be "approved"
assertThat(instance).hasCompletedElements("ship");
"""

TYPO_OUT = """
TypoTest.approvalWithTypo -- Time elapsed: 13.72 s <<< FAILURE!
java.lang.AssertionError:
Process instance [key: 2251799813685324] should have completed elements ['ship'] but the following elements were not completed:
	- 'ship': not activated

Process test results:
=====================
Process instance: 2251799813685324 [process-id: 'order', state: completed]
Active elements:
<None>
Variables:
- 'approve': true
- 'order': {"id":"A-18","total":25000}
"""

REMOTE_OUT = """
mvn test -Dcamunda.process-test.runtime-mode=remote \\
         -Dcamunda.process-test.remote.client.rest-address=http://localhost:8080 ...

Connecting to remote runtime. [Camunda REST: http://localhost:8080, ...]
Tests run: 4, Failures: 0, Errors: 1   (11 s instead of 34 s)
reminderAfterTwoDays: Failed to increase the time. Please double-check that the Clock endpoint
  is enabled by setting 'zeebe-clock-controlled' to true.
  Caused by: Request failed. [code: 403, message: Expected to add time to the clock, but it is immutable]

process instances on the cluster before the run: 65, after: 0
process definitions after the run: 0
"""

JSON_CASE = """
{ "testCases": [ {
    "name": "Rejected order is not shipped",
    "instructions": [
      { "type": "MOCK_JOB_WORKER_COMPLETE_JOB", "jobType": "check-stock" },
      { "type": "CREATE_PROCESS_INSTANCE", "processDefinitionSelector": { "processDefinitionId": "order" },
        "variables": { "order": { "id": "A-20", "total": 30000 } } },
      { "type": "COMPLETE_USER_TASK", "userTaskSelector": { "elementId": "ApproveOrder" },
        "variables": { "approved": false } },
      { "type": "ASSERT_ELEMENT_INSTANCES", "processInstanceSelector": { "processDefinitionId": "order" },
        "elementSelectors": [ { "elementId": "endRejected" } ], "state": "IS_COMPLETED" },
      { "type": "ASSERT_ELEMENT_INSTANCES", "processInstanceSelector": { "processDefinitionId": "order" },
        "elementSelectors": [ { "elementId": "ship" } ], "state": "IS_NOT_ACTIVATED" } ] } ] }
"""

JSON_JAVA = """
@SpringBootTest
@CamundaSpringProcessTest
class OrderTestCases {
  @Autowired TestCaseRunner testCaseRunner;

  @ParameterizedTest(name = "{0}")
  @TestCaseSource                       // default directory: /test-cases
  void runTestCase(TestCase testCase, String fileName) {
    testCaseRunner.run(testCase);
  }
}
"""

AGENT_JAVA = """
var instance = client.newCreateInstanceCommand().bpmnProcessId("m17-agent").latestVersion()
    .variables(Map.of("userPrompt", "Klient pyta o zamówienie A-17")).send().join();

// iteration 1: the test plays the model and asks for the GetOrder tool
process.completeJobOfAdHocSubProcess(byElementId("Agent"), result -> result
    .activateElement("GetOrder")
    .variable("toolCall", Map.of("_meta", Map.of("id", "call_1", "name", "GetOrder"), "orderId", "A-17")));

assertThat(instance).hasCompletedElements("GetOrder")
    .hasLocalVariableSatisfiesExpression("Agent", "toolCallResults",
        "=toolCallResults[1].content.status = \\"delayed\\"");

// iteration 2: the "model" answers and the agent finishes
process.completeJobOfAdHocSubProcess(byElementId("Agent"),
    Map.of("agent", Map.of("responseText", "Zamówienie A-17 jest opóźnione.")),
    result -> result.completionConditionFulfilled(true));

assertThat(instance).isCompleted();
"""

PL = [
# 1
f"""
<h3>Prawdziwy przebieg testów</h3>
<p>Wszystkie przykłady z tego modułu uruchomiłem w projekcie Spring Boot 4.1.3 ze starterem Camundy i zależnością testową:</p>
{code("xml", POM)}
<p>Proces <code>order</code> ma zadanie <code>checkStock</code> z błędem brzegowym <code>OUT_OF_STOCK</code>, bramkę z warunkiem <code>order.total &gt; 10000</code>, zadanie użytkownika <code>ApproveOrder</code> z nieprzerywającym timerem P2D, bramkę <code>approved = true</code> i zadanie <code>ship</code>. Cztery testy z lekcji 2 i 3 dały taki wynik:</p>
{code("text", RUN_OUT)}
<p>Kontener z Camundą wystartował w 14 sekund, a same testy trwały od jednej do pięciu sekund; pierwszy jest najwolniejszy, bo rozgrzewa klienta i silnik. W kontenerze testowym eksporter działa z <code>flushInterval=PT0S</code>, więc dane do asercji są widoczne od razu, a nie co pół sekundy jak w domyślnej instalacji z modułu 19.</p>
<p>Uruchomienie trzech klas testowych pokazało koszt, który łatwo przeoczyć:</p>
{code("text", SUITE_OUT)}
<p>Każda klasa z <code>@CamundaSpringProcessTest</code> startowała własny kontener. Przy kilkudziesięciu klasach testy procesu zajmą więcej czasu na starty niż na sprawdzanie. Grupuj więc testy jednego procesu w jednej klasie albo w kilku dużych klasach zamiast tworzyć klasę na każdy scenariusz.</p>
""",
# 2
f"""
<h3>Jak wygląda test, który wyłapał literówkę</h3>
<p>Najczęstszy błąd w modelu to niezgodność nazw zmiennych między formularzem, workerem i warunkiem. Zasymulowałem go testem, który kończy zadanie zmienną <code>approve</code>, podczas gdy bramka sprawdza <code>approved</code>:</p>
{code("java", TYPO_JAVA)}
{code("text", TYPO_OUT)}
<p>Trzy rzeczy w tym wyniku są cenne. Asercja czekała domyślne 10 sekund, zanim się poddała, więc test trwał prawie 14 sekund; nieudane testy są wolne, udane szybkie. Komunikat mówi, że <code>ship</code> w ogóle się nie aktywował. Najwięcej mówi jednak zrzut stanu, który CPT wypisuje po nieudanym teście: instancja jest <strong>zakończona</strong>, a wśród zmiennych jest <code>approve</code>. Proces nie stanął, tylko po cichu poszedł przepływem domyślnym do odrzucenia. Bez testu ten błąd ujawniłby się dopiero jako skarga klienta, którego zamówienie „zatwierdzono”, ale nie wysłano.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Sprawdzaj też, czego nie było</b></div><p>Asercja <code>hasNotActivatedElements("ship")</code> w teście odrzucenia i <code>hasCompletedElementsInOrder(...)</code> w teście ścieżki szczęśliwej łapią błędy, których samo <code>isCompleted()</code> nie zauważy, bo instancja kończy się w obu przypadkach.</p></aside>
""",
# 3
f"""
<h3>Tryb zdalny i jego dwie pułapki</h3>
<p>Zamiast kontenera CPT może łączyć się z działającym klastrem, na przykład Camunda 8 Run na laptopie. Sprawdziłem to na lokalnym klastrze, na którym leżały instancje z poprzednich modułów:</p>
{code("text", REMOTE_OUT)}
<p>Testy przyspieszyły z 34 do 11 sekund, ale pojawiły się dwa problemy:</p>
<table>
<thead><tr><th>Objaw</th><th>Przyczyna</th><th>Co zrobić</th></tr></thead>
<tbody>
<tr><td>Test z <code>increaseTime</code> pada z 403</td><td>zegar klastra można przesuwać tylko przy <code>ZEEBE_CLOCK_CONTROLLED=true</code></td><td>uruchomić klaster testowy z tą zmienną; nigdy na produkcji</td></tr>
<tr><td>Po testach klaster jest pusty</td><td>domyślny <code>data-deletion-mode</code> to <code>cluster-purge</code>: po każdym teście CPT czyści cały klaster</td><td>osobny klaster tylko do testów albo inny tryb usuwania danych</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Tryb zdalny usuwa wszystko</b></div><p>65 instancji i wszystkie definicje procesów zniknęły po jednym uruchomieniu testów. Wystarczy pomyłka w adresie w pliku konfiguracyjnym, żeby testy wyczyściły wspólne środowisko deweloperskie albo testowe. Klaster dla trybu zdalnego powinien być jednorazowy i służyć tylko testom.</p></aside>
""",
# 4
f"""
<h3>Przypadek testowy w JSON, uruchomiony w JUnit</h3>
<p>Schemat przypadków testowych leży w artefakcie <code>camunda-process-test-json-test-cases</code>. Instrukcje mają czytelne typy, takie jak <code>MOCK_JOB_WORKER_COMPLETE_JOB</code>, <code>CREATE_PROCESS_INSTANCE</code>, <code>COMPLETE_USER_TASK</code>, <code>INCREASE_TIME</code> czy <code>ASSERT_ELEMENT_INSTANCES</code> ze stanami <code>IS_ACTIVE</code>, <code>IS_COMPLETED</code> albo <code>IS_NOT_ACTIVATED</code>. Plik w <code>src/test/resources/test-cases</code>:</p>
{code("json", JSON_CASE)}
<p>Do uruchomienia wystarczy jedna klasa z testem parametryzowanym:</p>
{code("java", JSON_JAVA)}
<p>Oba przypadki z pliku przeszły jako dwa osobne testy JUnit (4,2 i 1,5 sekundy) w tej samej klasie, a więc na jednym kontenerze. Taki plik może przygotować analityk w modelerze, a programista nie musi go przepisywać na Javę. Przypadki z pliku liczą się też do raportu pokrycia: po dołożeniu przypadku odrzucenia pokrycie procesu <code>order</code> wzrosło z 92 do 100%.</p>
""",
# 5
f"""
<h3>Test agenta bez modelu językowego</h3>
<p>Proces z agentem z modułu 17 da się przetestować deterministycznie, bez żadnego dostawcy modelu: test sam gra rolę agenta i kończy job podprocesu ad hoc, wskazując narzędzia do uruchomienia.</p>
{code("java", AGENT_JAVA)}
<p>Test przeszedł. Narzędzie <code>GetOrder</code> wykonało się naprawdę, a wynik trafił do kolekcji <code>toolCallResults</code>. Kolekcja jest zmienną lokalną podprocesu, więc zwykłe <code>hasVariable</code> jej nie widziało (pierwsza wersja testu padła z komunikatem „the variable doesn't exist”); trzeba użyć <code>hasLocalVariableSatisfiesExpression</code> z id agenta.</p>
<p>Taki test sprawdza wszystko poza samym modelem: czy narzędzia mają poprawne mapowania, czy wyniki trafiają do kolekcji, czy proces po agencie idzie właściwą ścieżką. Jedna różnica względem produkcji: w teście wynik narzędzia <code>toolCallResult</code> pojawił się w zakresie procesu, a przy prawdziwym konektorze był lokalny w narzędziu. Asercje na tej zmiennej w zakresie procesu przejdą w teście, a na produkcji jej tam nie będzie.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Dwa rodzaje testów agenta</b></div><p>Zespół trzymał w każdym buildzie testy w tym stylu, sprawdzające narzędzia i ścieżki procesu, a raz na noc uruchamiał kilka scenariuszy z prawdziwym modelem i asercjami z sędzią AI. Zmiana opisu narzędzia, która zepsuła wybór narzędzi przez model, wyszła w nocnym przebiegu, zanim trafiła do użytkowników.</p></aside>
""",
]

EN = [
# 1
f"""
<h3>A real test run</h3>
<p>I ran every example in this module in a Spring Boot 4.1.3 project with the Camunda starter and the test dependency:</p>
{code("xml", POM)}
<p>The <code>order</code> process has a <code>checkStock</code> task with an <code>OUT_OF_STOCK</code> error boundary, a gateway with the condition <code>order.total &gt; 10000</code>, an <code>ApproveOrder</code> user task with a non-interrupting P2D timer, an <code>approved = true</code> gateway and a <code>ship</code> task. The four tests from lessons 2 and 3 gave this result:</p>
{code("text", RUN_OUT)}
<p>The Camunda container started in 14 seconds, and the tests themselves took one to five seconds; the first is the slowest because it warms up the client and the engine. In the test container the exporter runs with <code>flushInterval=PT0S</code>, so data for assertions is visible at once rather than every half second as in the default installation from module 19.</p>
<p>Running three test classes revealed a cost that is easy to miss:</p>
{code("text", SUITE_OUT)}
<p>Every class with <code>@CamundaSpringProcessTest</code> started its own container. With dozens of classes, process tests spend more time starting up than checking. Group the tests of one process in one class, or in a few large classes, instead of creating a class per scenario.</p>
""",
# 2
f"""
<h3>What a test that caught a typo looks like</h3>
<p>The most common model bug is a variable name mismatch between a form, a worker and a condition. I simulated it with a test that completes the task with the variable <code>approve</code>, while the gateway checks <code>approved</code>:</p>
{code("java", TYPO_JAVA)}
{code("text", TYPO_OUT)}
<p>Three things in this result are valuable. The assertion waited the default 10 seconds before giving up, so the test took almost 14 seconds; failing tests are slow, passing ones fast. The message says <code>ship</code> was never activated. The most telling part, though, is the state dump CPT prints after a failed test: the instance is <strong>completed</strong>, and <code>approve</code> is among the variables. The process did not stop; it quietly took the default flow to rejection. Without a test this bug would have surfaced only as a complaint from a customer whose order was "approved" but never shipped.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Also check what did not happen</b></div><p>The assertion <code>hasNotActivatedElements("ship")</code> in the rejection test and <code>hasCompletedElementsInOrder(...)</code> in the happy-path test catch bugs that <code>isCompleted()</code> alone misses, because the instance completes in both cases.</p></aside>
""",
# 3
f"""
<h3>Remote mode and its two traps</h3>
<p>Instead of a container, CPT can connect to a running cluster, for example Camunda 8 Run on a laptop. I tried it on the local cluster that still held instances from earlier modules:</p>
{code("text", REMOTE_OUT)}
<p>The tests sped up from 34 to 11 seconds, but two problems appeared:</p>
<table>
<thead><tr><th>Symptom</th><th>Cause</th><th>What to do</th></tr></thead>
<tbody>
<tr><td>The test with <code>increaseTime</code> fails with 403</td><td>the cluster clock can be moved only with <code>ZEEBE_CLOCK_CONTROLLED=true</code></td><td>start the test cluster with this variable; never in production</td></tr>
<tr><td>The cluster is empty after the tests</td><td>the default <code>data-deletion-mode</code> is <code>cluster-purge</code>: after every test CPT wipes the whole cluster</td><td>a separate cluster just for tests, or a different data deletion mode</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Remote mode deletes everything</b></div><p>65 instances and all process definitions disappeared after one test run. One wrong address in a configuration file is enough for tests to wipe a shared development or test environment. A cluster for remote mode should be disposable and used only for tests.</p></aside>
""",
# 4
f"""
<h3>A JSON test case run in JUnit</h3>
<p>The test case schema lives in the <code>camunda-process-test-json-test-cases</code> artifact. Instructions have readable types such as <code>MOCK_JOB_WORKER_COMPLETE_JOB</code>, <code>CREATE_PROCESS_INSTANCE</code>, <code>COMPLETE_USER_TASK</code>, <code>INCREASE_TIME</code> or <code>ASSERT_ELEMENT_INSTANCES</code> with states <code>IS_ACTIVE</code>, <code>IS_COMPLETED</code> or <code>IS_NOT_ACTIVATED</code>. A file in <code>src/test/resources/test-cases</code>:</p>
{code("json", JSON_CASE)}
<p>One class with a parameterized test is enough to run it:</p>
{code("java", JSON_JAVA)}
<p>Both cases from the file passed as two separate JUnit tests (4.2 and 1.5 seconds) in the same class, and so on one container. An analyst can prepare such a file in the modeler, and the developer does not have to rewrite it in Java. Cases from the file also count towards the coverage report: after adding the rejection case, coverage of the <code>order</code> process went from 92 to 100%.</p>
""",
# 5
f"""
<h3>Testing an agent without a language model</h3>
<p>The agent process from module 17 can be tested deterministically, with no model provider at all: the test plays the agent itself and completes the ad-hoc subprocess job, naming the tools to run.</p>
{code("java", AGENT_JAVA)}
<p>The test passed. The <code>GetOrder</code> tool really ran, and its result reached the <code>toolCallResults</code> collection. The collection is a local variable of the subprocess, so a plain <code>hasVariable</code> did not see it (the first version of the test failed with "the variable doesn't exist"); you need <code>hasLocalVariableSatisfiesExpression</code> with the agent's id.</p>
<p>Such a test checks everything except the model itself: whether the tools have correct mappings, whether results reach the collection, whether the process takes the right path after the agent. One difference from production: in the test, the tool result <code>toolCallResult</code> appeared in the process scope, whereas with the real connector it was local to the tool. Assertions on that variable at process scope will pass in the test, and in production it will not be there.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Two kinds of agent tests</b></div><p>A team kept tests in this style, checking tools and process paths, in every build, and once a night ran a few scenarios against a real model with AI-judge assertions. A change to a tool description that broke the model's tool choice showed up in the nightly run before it reached users.</p></aside>
""",
]
