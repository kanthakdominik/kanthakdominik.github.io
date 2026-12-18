import os, runpy
_C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm13_code.py'))
globals().update({k: v for k, v in _C.items() if not k.startswith('__')})

PL = [
# 1 Silnik w teście
f"""
<h3>Projekt testowy, na którym sprawdzam ten moduł</h3>
<p>Wszystkie przykłady z tego modułu pochodzą z jednego małego projektu Maven: Spring Boot 3.5.8, BOM Camundy 7.24.0, baza H2 w pamięci i cztery biblioteki testowe. Wersje <code>camunda-bpm-junit5</code> i <code>camunda-bpm-assert</code> przychodzą z BOM-u, dwie biblioteki społeczności trzeba podać jawnie.</p>
{code("xml", POM)}
<p>Proces, na którym ćwiczę, jest celowo krótki, ale ma wszystko, co sprawia kłopot w testach: kontynuację asynchroniczną, bramkę z warunkiem, zadanie użytkownika z grupą kandydatów, timer brzegowy i drugie wyjście z bramki, którego żaden test „szczęśliwej ścieżki” nie dotknie.</p>
{code("text", MODEL)}
<p>Konfiguracja silnika testowego leży w <code>camunda.cfg.xml</code>. Job executor jest wyłączony, żeby to test decydował, kiedy wykonać job, a menedżer wyrażeń to <code>MockExpressionManager</code>, bez którego <code>Mocks.register</code> nic nie zrobi. Klasa konfiguracji pochodzi z biblioteki pokrycia; dlaczego właśnie ta, wyjaśniam w lekcji o pokryciu.</p>
{code("xml", CFG)}
<p>Trzy testy klasy <code>OrderProcessTest</code> zajmują razem niecałą sekundę. Pierwszy jest najwolniejszy, bo płaci za start silnika i pierwsze wdrożenie. Całe wywołanie Mavena trwa około 8 sekund, ale prawie cały ten czas to start JVM i samego Mavena.</p>
{code("text", RUN_OUT)}
<h3>Wymóg TTL dotyczy też testów</h3>
<p>Silnik testowy w 7.24 ma włączone <code>enforceHistoryTimeToLive</code> tak samo jak produkcyjny. Model bez <code>camunda:historyTimeToLive</code> nie wdroży się, a ponieważ <code>@Deployment</code> działa przed każdym testem, czerwona robi się cała klasa naraz, z komunikatem o parsowaniu, a nie o teście:</p>
{code("text", TTL_OUT)}
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>TTL w modelu, nie w konfiguracji testu</b></div><p>Kusi, żeby w <code>camunda.cfg.xml</code> wyłączyć wymóg TTL i mieć spokój. Lepiej dopisać TTL w modelu: ten sam plik trafi na produkcję, gdzie wymóg jest włączony, i tam zatrzymałby wdrożenie. Test, który przechodzi tylko dzięki łagodniejszej konfiguracji, ukrywa błąd zamiast go pokazać.</p></aside>
""",
# 2 camunda-bpm-assert
f"""
<h3>Pełny test i to, co w nim naprawdę się dzieje</h3>
{code("java", TEST_JAVA)}
<p>Każda asercja odpytuje silnik na nowo, więc <code>assertThat(pi)</code> po <code>complete</code> widzi stan po zakończeniu zadania, a nie stan z chwili utworzenia obiektu <code>pi</code>. <code>hasPassedInOrder</code> sprawdza historię, dlatego wymaga poziomu historii co najmniej <code>activity</code>; w konfiguracji testowej ustawiam <code>full</code>.</p>
<h3>Ukryty stan: ostatnio sprawdzana instancja</h3>
<p>Skróty <code>task()</code>, <code>job()</code> i <code>externalTask()</code> bez argumentu nie szukają w całym silniku. Biorą instancję, którą ostatnio przekazałeś do <code>assertThat</code>. Wywołane przed pierwszą asercją kończą się wyjątkiem, a w gorszym przypadku biorą instancję z poprzedniego testu:</p>
{code("text", JOB_OUT)}
<p>Drugi komunikat jest mylący: wygląda jak błąd w modelu („nie ma joba”), a w rzeczywistości <code>job()</code> szukał joba w instancji z innego testu, która już się zakończyła. Taki test potrafi przechodzić albo nie w zależności od kolejności, w jakiej JUnit uruchomi metody.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Podawaj instancję jawnie</b></div><p>Pisz <code>job(pi)</code>, <code>task(pi)</code> i <code>externalTask(pi)</code>. Jest to kilka znaków więcej, a test przestaje zależeć od stanu statycznego biblioteki i od kolejności metod.</p></aside>
<h3>Jak wygląda porażka</h3>
<p>Dobra biblioteka asercji poznaje się po komunikatach. Literówka w identyfikatorze aktywności daje komunikat, który od razu mówi, gdzie instancja naprawdę stoi. Brak zmiennej w warunku bramki nie jest porażką asercji, tylko wyjątkiem silnika w chwili wykonania joba, z nazwą wyrażenia:</p>
{code("text", ASSERT_OUT)}
<table><thead><tr><th>Asercja</th><th>Co sprawdza</th><th>Źródło danych</th></tr></thead><tbody>
<tr><td><code>isWaitingAt("x")</code></td><td>instancja ma aktywny token w x</td><td>runtime</td></tr>
<tr><td><code>hasPassed</code>, <code>hasPassedInOrder</code></td><td>aktywność została zakończona</td><td>historia</td></tr>
<tr><td><code>task().hasCandidateGroup</code></td><td>przydział zadania</td><td>runtime</td></tr>
<tr><td><code>variables().containsEntry</code></td><td>zmienne instancji, także zakończonej</td><td>runtime lub historia</td></tr>
<tr><td><code>isEnded()</code></td><td>instancja się zakończyła</td><td>historia</td></tr>
</tbody></table>
""",
# 3 Mockowanie
f"""
<h3>Atrapa podprocesu i biblioteka camunda-platform-7-mockito</h3>
<p>Biblioteka mocków dla C7 nazywa się dziś <code>camunda-platform-7-mockito</code> (pakiet <code>org.camunda.community.mockito</code>), a jej numeracja idzie za wersjami silnika; do 7.24 używam 7.24.2. Do mockowania call activity potrzebny jest drugi, mały proces:</p>
{code("text", PARENT)}
{code("java", MOCK_JAVA)}
<p><code>registerCallActivityMock</code> generuje i wdraża proces o kluczu <code>payment</code>, który od razu się kończy i ustawia podane zmienne. Dzięki <code>out variables="all"</code> zmienna <code>paid</code> wraca do rodzica, co widać na liście zmiennych zadania zewnętrznego:</p>
{code("text", MOCK_OUT)}
<h3>Atrapa zostaje w silniku</h3>
<p>Wynik dla <code>childMissing</code> jest pouczający. Uruchomiony w całej klasie test przeszedł, choć nie rejestruje żadnej atrapy. Rozszerzenie JUnit usuwa po teście tylko wdrożenia z adnotacji <code>@Deployment</code>; atrapa wdrożona ręcznie w poprzednim teście została w silniku i obsłużyła wywołanie. Ten sam test uruchomiony osobno kończy się błędem, którego się spodziewałem. Biblioteka pokrycia też się pogubiła: atrapy liczą się jako dodatkowe elementy i pokrycie klasy wyszło 130 procent.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Testy muszą przechodzić w każdej kolejności</b></div><p>Gdy test korzysta z atrap call activity, rejestruj je w <code>@BeforeEach</code> dla wszystkich testów albo usuwaj wdrożenia w <code>@AfterEach</code>. Szybki sprawdzian: uruchom pojedynczy test osobno (<code>-Dtest=Klasa#metoda</code>). Jeśli wynik jest inny niż w całej klasie, testy dzielą stan.</p></aside>
<h3>Delegat bez silnika</h3>
<p>Logikę delegata najtaniej sprawdza test bez silnika i bez bazy. <code>DelegateExecutionFake</code> z tej samej biblioteki udaje wykonanie, przechowuje zmienne i klucz biznesowy:</p>
{code("java", FAKE_JAVA)}
<p>Taki test trwa milisekundy i zostawia testom procesu to, co do nich należy: przepływ, warunki i czekanie, a nie obliczenia wewnątrz delegata.</p>
""",
# 4 Async, timery, external tasks
f"""
<h3>Timer bez czekania</h3>
<p>Timer brzegowy P2D w teście nie oznacza czekania dwóch dni. Przesuwam zegar silnika, szukam joba timera, którego termin minął, i wykonuję go ręcznie:</p>
{code("java", TIMER_JAVA)}
<p>Kolejność ma znaczenie. Najpierw trzeba wykonać job kontynuacji asynchronicznej przed <code>reserve</code>, bo dopiero wtedy instancja dochodzi do zadania i timer w ogóle powstaje. Przesunięcie zegara przed tym krokiem dałoby timer liczony od przesuniętego czasu, czyli znowu dwa dni do przodu.</p>
<ol>
<li><code>execute(job(pi))</code> przeprowadza instancję przez wszystko, co stoi przed zadaniem użytkownika.</li>
<li><code>ClockUtil.offset</code> przesuwa zegar, którego silnik używa do terminów jobów, zadań i historii.</li>
<li>Zapytanie z <code>duedateLowerThan</code> znajduje tylko joby, które w nowym czasie są już zaległe; to przy okazji sprawdza, że termin timera jest policzony dobrze.</li>
<li><code>ClockUtil.reset()</code> w <code>@AfterEach</code> przywraca zegar, inaczej kolejne testy działają dwa dni w przyszłości.</li>
</ol>
<h3>Zadania zewnętrzne w teście</h3>
<p>Z zadaniem zewnętrznym można rozmawiać na dwa sposoby. Pełna droga przez <code>fetchAndLock</code> i <code>complete</code> (poprzednia lekcja) robi dokładnie to, co prawdziwy worker przez REST, łącznie z nazwą workera i czasem blokady, i pozwala sprawdzić, jakie zmienne worker dostanie. Skrót z biblioteki asercji robi to samo jednym wywołaniem:</p>
{code("java", EXT_JAVA)}
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Worker testuje się osobno</b></div><p>Test procesu sprawdza, że proces dochodzi do zadania o właściwym temacie z właściwymi zmiennymi i że idzie dalej po odpowiedzi. Kod workera, który rozmawia z bankiem czy magazynem, to osobna aplikacja z własnymi testami. Mieszanie obu w jednym teście kończy się testami, które padają, gdy nie działa sieć.</p></aside>
""",
# 5 Scenariusze i pokrycie
f"""
<h3>Pokrycie: konfiguracja, która nie mówi, że nie działa</h3>
<p>Rozszerzenie <code>ProcessEngineCoverageExtension</code> zbiera zdarzenia z silnika, ale tylko wtedy, gdy silnik ma zarejestrowane jego słuchacze. Przy zwykłej klasie konfiguracji testy przechodzą, w logu pojawia się ostrzeżenie i nie powstaje żaden raport. Odwrotny przypadek też boli: przy konfiguracji z pokryciem klasa testowa ze zwykłym <code>ProcessEngineExtension</code> pada na każdym teście.</p>
{code("text", COV_WARN)}
<p>Po zmianie klasy konfiguracji na <code>ProcessCoverageInMemProcessEngineConfiguration</code> raport powstaje dla każdej klasy testowej:</p>
{code("text", COV_OUT)}
<p>Pojedyncze testy pokrywają od 48 do 71 procent elementów, razem 90,5 procent. Brakujące dwa elementy to dokładnie odrzucenie wniosku: przepływ <code>fRejected</code> i zdarzenie końcowe <code>rejected</code>. Raport HTML pokazuje to na diagramie, co w przeglądzie kodu działa lepiej niż sama liczba.</p>
<h3>Biblioteka zmieniła współrzędne</h3>
<p>Ostatnia wersja pod starą nazwą, 3.0.1, jest już tylko przekierowaniem. Maven pobiera bibliotekę z nowej grupy, a pakiety Javy zostały te same:</p>
{code("text", RELOC)}
<table><thead><tr><th>Biblioteka</th><th>Do czego</th><th>Stan w 2026</th></tr></thead><tbody>
<tr><td><code>camunda-bpm-assert</code></td><td>asercje instancji, zadań, jobów</td><td>w BOM-ie Camundy, wersja silnika</td></tr>
<tr><td><code>camunda-platform-7-mockito</code></td><td>atrapy delegatów i call activity, fałszywe wykonania</td><td>społeczność, 7.24.2</td></tr>
<tr><td>process test coverage</td><td>raport pokrycia z diagramem</td><td>przeniesiona do <code>io.holunda.c7</code></td></tr>
<tr><td><code>camunda-platform-scenario</code></td><td>testy scenariuszowe z aktorami</td><td>społeczność, w tym module nieuruchamiana</td></tr>
</tbody></table>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Próg pokrycia mierz na klasie, nie na teście</b></div><p>Pojedynczy test z definicji przechodzi jedną ścieżką, więc jego pokrycie zawsze będzie niskie. Sensowny próg w CI dotyczy wszystkich testów procesu razem i powinien wymagać, żeby każde wyjście z bramki i każde zdarzenie brzegowe było przetestowane choć raz.</p></aside>
""",
# 6 Spring Boot
f"""
<h3>Test z kontekstem Springa: prawdziwy bean i jeden mock</h3>
{code("java", SB_JAVA)}
<p>W tym teście <code>reserveStock</code> jest prawdziwym beanem z aplikacji, a <code>ship</code> zastępuje mock Mockito. <code>@MockitoBean</code> to następca <code>@MockBean</code>, który w Spring Boot 3.4 oznaczono jako przestarzały. Asercje <code>BpmnAwareTests</code> zadziałały bez dodatkowej inicjalizacji, bo w kontekście jest jeden silnik o domyślnej nazwie.</p>
{code("text", SB_OUT)}
<h3>Dwie kopie modelu na ścieżce klas</h3>
<p>Pierwsza próba nie wystartowała. Auto-wdrożenie startera skanuje domyślnie całą ścieżkę klas, a w testach jest na niej zarówno model z <code>src/main/resources/bpmn</code>, jak i kopia z <code>src/test/resources</code>, której używają szybkie testy bez Springa. Dwa pliki z tym samym kluczem procesu w jednym wdrożeniu to błąd i kontekst się nie podnosi. Ograniczenie wzorca do katalogu <code>bpmn/</code> rozwiązało problem; równie dobrze można trzymać jedną kopię modelu i wskazywać ją w <code>@Deployment(resources = "bpmn/order.bpmn")</code>.</p>
<h3>Ile to kosztuje</h3>
<table><thead><tr><th>Rodzaj testu</th><th>Zmierzony czas</th><th>Kiedy używać</th></tr></thead><tbody>
<tr><td>delegat z <code>DelegateExecutionFake</code></td><td>milisekundy</td><td>logika delegata</td></tr>
<tr><td>silnik w pamięci, bez Springa</td><td>0,6 s pierwszy test, potem 0,08–0,2 s</td><td>przepływ, warunki, timery, wszystkie ścieżki</td></tr>
<tr><td><code>@SpringBootTest</code></td><td>5,1 s start kontekstu, test 10,3 s z Mavenem</td><td>okablowanie beanów, konfiguracja, kilka ścieżek</td></tr>
</tbody></table>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Jeden kontekst na cały zestaw</b></div><p>Spring buforuje kontekst między klasami testowymi, ale tylko gdy mają identyczną konfigurację. Każda klasa z innym zestawem <code>@MockitoBean</code> albo innymi właściwościami to nowy kontekst i kolejne pięć sekund. W większych projektach opłaca się jedna bazowa klasa testowa z wszystkimi mockami.</p></aside>
""",
]

EN = [
# 1
f"""
<h3>The test project behind this module</h3>
<p>Every example in this module comes from one small Maven project: Spring Boot 3.5.8, the Camunda 7.24.0 BOM, an in-memory H2 database and four test libraries. The versions of <code>camunda-bpm-junit5</code> and <code>camunda-bpm-assert</code> come from the BOM; the two community libraries need explicit versions.</p>
{code("xml", POM)}
<p>The process I test is deliberately short, but it has everything that causes trouble in tests: an asynchronous continuation, a gateway with a condition, a user task with a candidate group, a boundary timer and a second gateway exit that no happy-path test touches.</p>
{code("text", MODEL)}
<p>The test engine configuration lives in <code>camunda.cfg.xml</code>. The job executor is off so the test decides when a job runs, and the expression manager is <code>MockExpressionManager</code>, without which <code>Mocks.register</code> does nothing. The configuration class comes from the coverage library; the coverage lesson explains why.</p>
{code("xml", CFG)}
<p>The three tests of <code>OrderProcessTest</code> take under a second together. The first one is the slowest because it pays for the engine start and the first deployment. The whole Maven call takes about 8 seconds, almost all of it JVM and Maven startup.</p>
{code("text", RUN_OUT)}
<h3>The TTL rule applies to tests too</h3>
<p>The 7.24 test engine has <code>enforceHistoryTimeToLive</code> switched on, just like production. A model without <code>camunda:historyTimeToLive</code> does not deploy, and because <code>@Deployment</code> runs before each test, the whole class turns red at once, with a parse message rather than a test message:</p>
{code("text", TTL_OUT)}
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>TTL in the model, not in the test configuration</b></div><p>It is tempting to switch the TTL rule off in <code>camunda.cfg.xml</code>. Add the TTL to the model instead: the same file goes to production, where the rule is on and would stop the deployment. A test that passes only thanks to a softer configuration hides the bug instead of showing it.</p></aside>
""",
# 2
f"""
<h3>A complete test and what really happens in it</h3>
{code("java", TEST_JAVA)}
<p>Every assertion queries the engine again, so <code>assertThat(pi)</code> after <code>complete</code> sees the state after the task, not the state from when the <code>pi</code> object was created. <code>hasPassedInOrder</code> reads history, so it needs history level <code>activity</code> or higher; the test configuration uses <code>full</code>.</p>
<h3>Hidden state: the last asserted instance</h3>
<p>The shortcuts <code>task()</code>, <code>job()</code> and <code>externalTask()</code> without an argument do not search the whole engine. They use the instance you last passed to <code>assertThat</code>. Called before the first assertion they throw, and in the worse case they pick up an instance from the previous test:</p>
{code("text", JOB_OUT)}
<p>The second message is misleading: it looks like a model bug ("there is no job"), while in reality <code>job()</code> searched an instance from another test that had already ended. Such a test passes or fails depending on the order in which JUnit runs the methods.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Pass the instance explicitly</b></div><p>Write <code>job(pi)</code>, <code>task(pi)</code> and <code>externalTask(pi)</code>. It costs a few characters, and the test stops depending on the library's static state and on method order.</p></aside>
<h3>What a failure looks like</h3>
<p>You judge an assertion library by its messages. A typo in an activity id gives a message that says straight away where the instance really waits. A missing variable in a gateway condition is not an assertion failure but an engine exception at job execution, naming the expression:</p>
{code("text", ASSERT_OUT)}
<table><thead><tr><th>Assertion</th><th>What it checks</th><th>Data source</th></tr></thead><tbody>
<tr><td><code>isWaitingAt("x")</code></td><td>the instance has an active token in x</td><td>runtime</td></tr>
<tr><td><code>hasPassed</code>, <code>hasPassedInOrder</code></td><td>the activity has completed</td><td>history</td></tr>
<tr><td><code>task().hasCandidateGroup</code></td><td>task assignment</td><td>runtime</td></tr>
<tr><td><code>variables().containsEntry</code></td><td>instance variables, also of an ended instance</td><td>runtime or history</td></tr>
<tr><td><code>isEnded()</code></td><td>the instance has ended</td><td>history</td></tr>
</tbody></table>
""",
# 3
f"""
<h3>A mock subprocess and camunda-platform-7-mockito</h3>
<p>The C7 mocking library is now called <code>camunda-platform-7-mockito</code> (package <code>org.camunda.community.mockito</code>), and its version numbers follow the engine; for 7.24 I use 7.24.2. Mocking a call activity needs a second, small process:</p>
{code("text", PARENT)}
{code("java", MOCK_JAVA)}
<p><code>registerCallActivityMock</code> generates and deploys a process with key <code>payment</code> that ends at once and sets the given variables. Thanks to <code>out variables="all"</code> the variable <code>paid</code> comes back to the parent, which shows in the external task's variables:</p>
{code("text", MOCK_OUT)}
<h3>The mock stays in the engine</h3>
<p>The <code>childMissing</code> result is instructive. Run with the whole class, the test passed although it registers no mock. The JUnit extension removes after each test only the deployments from <code>@Deployment</code>; the mock deployed by hand in an earlier test stayed in the engine and served the call. The same test run on its own fails with the error I expected. The coverage library got confused too: mocks count as extra elements and class coverage came out at 130 percent.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Tests must pass in any order</b></div><p>When tests use call activity mocks, register them in <code>@BeforeEach</code> for every test or remove the deployments in <code>@AfterEach</code>. A quick check: run a single test on its own (<code>-Dtest=Class#method</code>). If the result differs from the whole class, the tests share state.</p></aside>
<h3>A delegate without an engine</h3>
<p>The cheapest way to check delegate logic is a test without an engine or database. <code>DelegateExecutionFake</code> from the same library imitates an execution and keeps variables and the business key:</p>
{code("java", FAKE_JAVA)}
<p>Such a test runs in milliseconds and leaves process tests to what belongs to them: flow, conditions and waiting, not calculations inside the delegate.</p>
""",
# 4
f"""
<h3>A timer without waiting</h3>
<p>A P2D boundary timer in a test does not mean waiting two days. I move the engine clock, look up the timer job whose due date has passed and run it by hand:</p>
{code("java", TIMER_JAVA)}
<p>Order matters. The asynchronous continuation job before <code>reserve</code> must run first, because only then does the instance reach the task and the timer exist at all. Moving the clock before that step would create a timer counted from the moved time, two more days ahead.</p>
<ol>
<li><code>execute(job(pi))</code> takes the instance through everything in front of the user task.</li>
<li><code>ClockUtil.offset</code> moves the clock the engine uses for job due dates, tasks and history.</li>
<li>The query with <code>duedateLowerThan</code> finds only jobs that are overdue at the new time; this also checks that the timer's due date is computed correctly.</li>
<li><code>ClockUtil.reset()</code> in <code>@AfterEach</code> restores the clock; otherwise the following tests run two days in the future.</li>
</ol>
<h3>External tasks in a test</h3>
<p>There are two ways to talk to an external task. The full route through <code>fetchAndLock</code> and <code>complete</code> (previous lesson) does exactly what a real worker does over REST, worker name and lock time included, and shows which variables the worker will receive. The assertion library shortcut does the same in one call:</p>
{code("java", EXT_JAVA)}
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Test the worker separately</b></div><p>A process test checks that the process reaches the task with the right topic and variables and continues after the answer. Worker code that talks to a bank or a warehouse is a separate application with its own tests. Mixing both in one test produces tests that fail when the network is down.</p></aside>
""",
# 5
f"""
<h3>Coverage: a configuration that does not say it is broken</h3>
<p><code>ProcessEngineCoverageExtension</code> collects events from the engine, but only if the engine has its listeners registered. With the plain configuration class the tests pass, the log shows a warning and no report is written. The opposite case hurts too: with the coverage configuration, a test class using the plain <code>ProcessEngineExtension</code> fails on every test.</p>
{code("text", COV_WARN)}
<p>After switching the configuration class to <code>ProcessCoverageInMemProcessEngineConfiguration</code> a report is written for each test class:</p>
{code("text", COV_OUT)}
<p>Single tests cover 48 to 71 percent of the elements, 90.5 percent together. The two missing elements are exactly the rejection: flow <code>fRejected</code> and end event <code>rejected</code>. The HTML report shows this on the diagram, which works better in a code review than the number alone.</p>
<h3>The library changed coordinates</h3>
<p>The last version under the old name, 3.0.1, is only a relocation. Maven fetches the library from the new group; the Java packages stayed the same:</p>
{code("text", RELOC)}
<table><thead><tr><th>Library</th><th>Purpose</th><th>Status in 2026</th></tr></thead><tbody>
<tr><td><code>camunda-bpm-assert</code></td><td>assertions on instances, tasks, jobs</td><td>in the Camunda BOM, engine version</td></tr>
<tr><td><code>camunda-platform-7-mockito</code></td><td>delegate and call activity mocks, fake executions</td><td>community, 7.24.2</td></tr>
<tr><td>process test coverage</td><td>coverage report with diagram</td><td>moved to <code>io.holunda.c7</code></td></tr>
<tr><td><code>camunda-platform-scenario</code></td><td>scenario tests with actors</td><td>community, not run in this module</td></tr>
</tbody></table>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Measure the coverage threshold per class, not per test</b></div><p>A single test follows one path by definition, so its coverage will always be low. A sensible CI threshold applies to all process tests together and should require every gateway exit and every boundary event to be tested at least once.</p></aside>
""",
# 6
f"""
<h3>A test with a Spring context: a real bean and one mock</h3>
{code("java", SB_JAVA)}
<p>In this test <code>reserveStock</code> is the application's real bean and <code>ship</code> is replaced by a Mockito mock. <code>@MockitoBean</code> succeeds <code>@MockBean</code>, deprecated in Spring Boot 3.4. The <code>BpmnAwareTests</code> assertions worked without extra initialisation because the context holds one engine with the default name.</p>
{code("text", SB_OUT)}
<h3>Two copies of the model on the classpath</h3>
<p>The first attempt did not start. The starter's auto-deployment scans the whole classpath by default, and in tests it holds both the model from <code>src/main/resources/bpmn</code> and the copy in <code>src/test/resources</code> used by the fast tests without Spring. Two files with the same process key in one deployment are an error and the context does not come up. Restricting the pattern to the <code>bpmn/</code> folder solved it; keeping a single copy of the model and pointing at it with <code>@Deployment(resources = "bpmn/order.bpmn")</code> works just as well.</p>
<h3>What it costs</h3>
<table><thead><tr><th>Kind of test</th><th>Measured time</th><th>When to use</th></tr></thead><tbody>
<tr><td>delegate with <code>DelegateExecutionFake</code></td><td>milliseconds</td><td>delegate logic</td></tr>
<tr><td>in-memory engine, no Spring</td><td>0.6 s first test, then 0.08–0.2 s</td><td>flow, conditions, timers, all paths</td></tr>
<tr><td><code>@SpringBootTest</code></td><td>5.1 s context start, 10.3 s with Maven</td><td>bean wiring, configuration, a few paths</td></tr>
</tbody></table>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>One context for the whole suite</b></div><p>Spring caches the context between test classes, but only when their configuration is identical. Every class with a different set of <code>@MockitoBean</code> fields or different properties means a new context and another five seconds. In larger projects one base test class with all the mocks pays off.</p></aside>
""",
]
