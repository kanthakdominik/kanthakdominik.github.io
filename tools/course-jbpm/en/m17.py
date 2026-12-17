import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm17_code.py'))
code = C['code']

M = dict(
n=17, t="Testing processes", short="Testing", track="Change and testing",
intro="A process in Apache KIE is part of the service code, so you test it like any Quarkus code: JUnit, dependency injection and mocked beans. There is no separate assertion library for processes, but there are two ways into the engine: through the generated REST endpoints and directly through the process API. In this module we write tests of both kinds for a payment process with a service task and a user task, mock the payment gateway, and check what the tests share with each other, because that affects how reliable they are.",
lessons=[
("The process and the test dependencies", r"""
<p>The process under test is short, but it has three things that usually cause trouble in tests: a call to an external service, a gateway and a user task:</p>
""" + code('text', C['PROCESS_EN']) + r"""
<p>The service task calls an ordinary CDI bean, as in module 5. In a real application it would talk to a payment gateway, here it lets amounts below 1000 through:</p>
""" + code('java', C['SERVICE']) + r"""
<p>The tests need three dependencies from the Quarkus BOM and the Surefire plugin in version 3, which sets the log manager Quarkus uses:</p>
""" + code('xml', C['POM']) + r"""
<table>
<thead><tr><th>Dependency</th><th>What for</th></tr></thead>
<tbody>
<tr><td><code>quarkus-junit5</code></td><td>The <code>@QuarkusTest</code> annotation: starts the application once and injects beans into tests</td></tr>
<tr><td><code>quarkus-junit5-mockito</code></td><td>The <code>@InjectMock</code> annotation: replaces a CDI bean with a mock for the duration of a test</td></tr>
<tr><td><code>rest-assured</code></td><td>HTTP calls and assertions on JSON responses</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>No separate process library</b></div><p>Camunda 7 has <code>camunda-bpm-assert</code>, and Camunda 8 has Camunda Process Test with assertions such as "the instance passed the element". Apache KIE has no equivalent. You check process state through REST responses, instance variables and the list of work items, and the flow shows up in the engine log.</p></aside>
"""),
("Testing through REST", r"""
<p>The first test checks the process the way a client sees it: through the generated endpoints. For a large amount it walks the whole path with the user task:</p>
""" + code('java', C['REST']) + r"""
<ol>
<li><strong>The start returns the state after the first wait point.</strong> For 120 the instance has already finished, and the response has <code>status</code> equal to <code>paid</code>. For 5000 it stopped at the task, so <code>status</code> is empty.</li>
<li><strong>You find the task through the instance's <code>tasks</code> endpoint.</strong> The <code>user</code> parameter has to match the <code>ActorId</code>, otherwise the list is empty.</li>
<li><strong>A finished instance gives a 404.</strong> It is the simplest way to check in a test that the process reached its end.</li>
</ol>
<p>In the test profile the engine logs every step, so when a test fails you can see which way the instance went. A fragment of the log from one of the tests:</p>
""" + code('text', C['LOG']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Note</span><b>A REST test also tests the contract</b></div><p>A REST test checks JSON field names, response codes and endpoint paths. That is an advantage, because renaming a task or variable in the model breaks the test before it breaks a client. The downside is that every step needs several HTTP calls and pulling ids out of responses.</p></div>
"""),
("Testing the process without HTTP", r"""
<p>The second way goes into the engine directly. The generated process is a CDI bean named after the process id, so you can inject it into a test and drive an instance from code:</p>
""" + code('java', C['PROC']) + r"""
<ol>
<li><strong>The model is built from a map.</strong> Test code does not see the generated <code>PaymentModel</code> class at compile time, just as application code did not in module 5, so it uses the general <code>Model</code> type and the <code>fromMap</code> method. Hence the raw cast at <code>createInstance</code>.</li>
<li><strong>Work items replace the task list.</strong> The <code>workItems()</code> method returns active tasks with their parameters, and <code>completeWorkItem</code> completes a task with results, with no user and none of the life cycle from module 7.</li>
<li><strong>State and variables are read from the instance.</strong> After the task is completed the instance is in <code>STATE_COMPLETED</code>, and its variables are still available on the object.</li>
</ol>
<p>This test took 0.05 seconds, the two REST tests together 0.3 seconds. The difference is small, because both kinds run in the same application, started once. What matters more is that the test without HTTP checks the process logic, not the REST contract.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Logic in process tests, contract in REST tests</b></div><p>Test paths through gateways and reactions to service results through the process API, because such tests are short and do not depend on the JSON format. Keep a few REST tests for the contract: start, task completion and reading an instance, which is what clients rely on.</p></aside>
"""),
("Mocking services", r"""
<p>The service task calls a CDI bean, so a test can replace it. The <code>@InjectMock</code> annotation swaps the bean for a Mockito mock for the duration of one test:</p>
""" + code('java', C['MOCK']) + r"""
<p>The result of the whole run, with three test classes:</p>
""" + code('text', C['RUN']) + r"""
<ol>
<li><strong>A declined card leads to the task.</strong> The mock returned <code>false</code> for an amount of 50, which the real service would never decline, so the test covers a branch that is unreachable with the real bean. <code>verify</code> confirms that the engine passed the amount unchanged.</li>
<li><strong>A service exception is a 500 response naming the node.</strong> The body holds the task name, its id and the exception message, as in module 9.</li>
<li><strong>A mock does not restart the application.</strong> The log has one start, 6.1 seconds, shared by all three classes. The whole <code>mvn test</code> took under 15 seconds.</li>
</ol>
"""),
("What tests share", r"""
<p>The last test in the mock class printed the number of active process instances and saw one: the instance from the declined-card test, waiting on its task. The application starts once for the whole run, and without a persistence add-on instances live in its memory, so tests see each other's data.</p>
<table>
<thead><tr><th>What is shared</th><th>Effect</th><th>How to defend</th></tr></thead>
<tbody>
<tr><td>Process instances in memory</td><td>Assertions like "the list has one element" depend on test order</td><td>Check an instance by id, not the whole list</td></tr>
<tr><td>The application and its beans</td><td>State stored in a bean by one test is seen by the next</td><td>Stateless beans, or cleanup in <code>@BeforeEach</code></td></tr>
<tr><td>Instances in error</td><td>An error test leaves an instance that does not go away</td><td>Do not count instances, filter by the test's data</td></tr>
</tbody>
</table>
<p>With persistence in a database the problem grows, because instances also survive later test runs. Tests with PostgreSQL need a separate, clean database per run, for example a container started before the tests. I did not run that variant in this module, but in practice it is worth having for the few tests that check restarts and migration from modules 13 and 16.</p>
<ol>
<li><strong>Service tests without Quarkus.</strong> The payment bean is a plain class, so its logic is tested with plain JUnit in milliseconds.</li>
<li><strong>Process tests through the API.</strong> Every gateway branch and every service result, with mocks in place of external systems.</li>
<li><strong>A few REST tests.</strong> The contract for clients: start, task, read, error codes.</li>
<li><strong>Single tests with a database.</strong> Restart, optimistic locking and migration, the things you cannot see in memory.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>The engine in a test is shared too</b></div><p>In Camunda 7 tests the in-memory engine usually lives for the whole class or the whole run, and Camunda Process Test in Camunda 8 can share an engine between tests. The problem is the same: tests that count all instances depend on order. So is the fix: each test looks only at its own instance.</p></aside>
"""),
],
quiz=[
("What does the @QuarkusTest annotation start?", ["A separate application for each test", "The application once per run, with beans to inject", "Only the process engine without HTTP", "A Docker container"], 1, "The log had one start, shared by three classes."),
("How do you check in a REST test that an instance finished?", ["A state field in the response", "GET on the instance returns 404", "The task list is empty", "You cannot"], 1, "Finished instances disappear from the process endpoint."),
("How do you reach the process in a test without HTTP?", ["new PaymentProcess()", "@Inject @Named(\"payment\") Process<? extends Model>", "Through the Data Index", "Through JMX"], 1, "The generated process is a CDI bean named after the process id."),
("What replaces the task list in a process API test?", ["UserTaskInstances", "The instance's workItems() method", "The /usertasks endpoint", "The engine log"], 1, "completeWorkItem completes a task with results."),
("What does @InjectMock on the PaymentService bean give you?", ["An application restart", "The bean replaced by a Mockito mock for the test", "The service task turned off", "A recording of HTTP calls"], 1, "It made a branch reachable that the real bean never takes."),
("What did the process start return when the mock threw an exception?", ["201 with the error in a variable", "500 with failedNodeId charge", "400", "The instance waited"], 1, "The body held the message gateway down."),
("Why did a test see an active instance it had not created?", ["An engine bug", "In-memory instances are shared by the whole test run", "The Data Index", "The mock"], 1, "Check instances by id, not the whole list."),
],
)
