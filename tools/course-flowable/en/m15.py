import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm15_code.py'))
code = C['code']

M = dict(
n=15, t="Testing", short="Testing", track="Operations and quality",
intro="Testing processes, cases, decisions and events in Flowable 8.0: the JUnit 5 extension without Spring, tests with Spring Boot and Mockito, replacing code in the model, controlling time and jobs, and finally tests for CMMN, DMN and a process that waits for an event, with no message broker.",
lessons=[
("What to test in a process", r"""
<p>A process test does not check that Flowable runs BPMN correctly. It checks that your model and your code together do the right thing: that input data leads down the right path, that tasks go to the right groups, that the right thing happens after an error or after time passes. All examples in this module use one order process:</p>
""" + code('text', C['PROCESS']) + r"""
<table>
<thead><tr><th>Kind of test</th><th>What it checks</th><th>With what</th></tr></thead>
<tbody>
<tr><td>Delegate class test</td><td>The logic of one Java class</td><td>Plain JUnit and Mockito, no engine</td></tr>
<tr><td>Process path test</td><td>Gateways, assignments, output variables</td><td>An in-memory engine, external code replaced</td></tr>
<tr><td>Time and error test</td><td>Timers, retries, error paths</td><td>Running jobs by hand or moving the clock</td></tr>
<tr><td>Decision test</td><td>The rows of a DMN table</td><td>The decision service and the audit trail</td></tr>
<tr><td>Test with real infrastructure</td><td>The database, the broker, external APIs</td><td>Testcontainers, few and slower</td></tr>
</tbody>
</table>
<p>Flowable 8.0 supports only JUnit 5. The JUnit 3 base classes and JUnit 4 rules you may find in older examples online have been removed. Assertions use plain AssertJ: the open source edition has no assertion library of its own for processes, so you check state with queries to the services.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Always query within the instance</b></div><p>Narrow every query in a test to the instance the test started (<code>processInstanceId</code>). A query for "how many <code>pack</code> tasks are there" works while the test runs alone, and starts lying when another test runs next to it on the same database.</p></aside>
"""),
("Tests without Spring", r"""
<p>The fastest test is an in-memory engine without a Spring context. The <code>@FlowableTest</code> annotation builds the engine from a <code>flowable.cfg.xml</code> file in the test resources and injects services as test method parameters. The configuration file is a Spring XML file, but Spring as a whole does not start: it only describes the configuration.</p>
""" + code('xml', C['CFG']) + r"""
<p>Every bean defined in this file is visible in model expressions. Passing them through the configuration's <code>beans</code> property did not work: an engine built from an XML file replaces that map with a view of all beans in the file. The expression <code>${stockService}</code> therefore reaches the test class instead of the real warehouse service:</p>
""" + code('java', C['FAKE']) + code('java', C['STANDALONE']) + r"""
<ol>
<li>The <code>@Deployment</code> annotation deploys the given files before the test and removes the deployment together with all instances after it. A test without the annotation saw zero definitions.</li>
<li>Method parameters (<code>RuntimeService</code>, <code>TaskService</code>, <code>ProcessEngine</code>, <code>FlowableTestHelper</code>) are filled in by the extension. No fields or constructor are needed.</li>
<li>The async executor is off in the configuration, so jobs wait until the test runs them itself. Lesson 5 shows how.</li>
</ol>
<p>This kind of test starts in a fraction of a second and suits checking every path of a model. Its weakness is the hand-maintained list of beans, which can drift away from the real application.</p>
"""),
("Tests with Spring Boot", r"""
<p>A Spring Boot test starts the whole application with real beans, auto-deployment from <code>processes/</code> and an in-memory H2 database. Code that talks to the outside world is replaced with <code>@MockitoBean</code> (in Spring Boot 4 it replaced the old <code>@MockBean</code>). The real <code>StockService</code> delegate stays, and a mock takes the place of the warehouse client it uses.</p>
""" + code('java', C['SPRING']) + r"""
<p>The <code>flowable.async-executor-activate=false</code> setting turns off the job executor, so the process stops before the asynchronous task, and the test decides when to run the job. Without it the result depends on a race between the test and the executor thread.</p>
<h4>A technical error in a test</h4>
<p>An exception from Java code in the synchronous part goes back to the caller, and the transaction is rolled back. A test can check this directly:</p>
""" + code('java', C['FAILURE']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>Data stays between tests</b></div><p>Spring keeps the context between test classes, and with it the engine and the in-memory database. Instances started in one test are visible in the next. In our suite, after the timer test one order instance stayed in the database and was visible in the following tests:</p></aside>
""" + code('text', C['LEAK']) + r"""
<p>There are two ways to keep tests from getting in each other's way. The first is queries narrowed to your own instance, as in the rule from the first lesson. The second is the <code>FlowableSpringExtension</code>, which adds the <code>@Deployment</code> annotation to Spring tests. A model deployed this way disappears after the test together with its instances:</p>
""" + code('java', C['EXT']) + r"""
"""),
("Replacing code in the model", r"""
<p>How to replace code in a test depends on how the model points to it. Expressions and <code>delegateExpression</code> point to beans, so replacing the bean is enough: a Mockito mock in a Spring test, or a test class in the configuration file without Spring. The <code>flowable:class</code> attribute points to a class directly, with no container, and for that you need Flowable's tools.</p>
<table>
<thead><tr><th>How the model points to code</th><th>How to replace it in a test</th></tr></thead>
<tbody>
<tr><td><code>delegateExpression="${stockService}"</code></td><td>A bean with that name, or <code>@MockitoBean</code> on a dependency</td></tr>
<tr><td><code>expression="${courier.book(orderId)}"</code></td><td>The same: a bean named <code>courier</code></td></tr>
<tr><td><code>class="demo.SendInvoice"</code></td><td><code>@NoOpServiceTasks</code> or <code>@MockServiceTask</code></td></tr>
<tr><td>External worker</td><td>Nothing to replace: the test completes the job through the API</td></tr>
</tbody>
</table>
<p>The <code>@NoOpServiceTasks</code> annotation turns the given service tasks into empty ones. The test helper counts how many times such a task ran, so the test checks that the process reached it:</p>
""" + code('java', C['NOOP']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>The replacement must be set before deployment</b></div><p>The engine turns tasks into runtime objects at deployment and keeps them in a cache. Calling the same replacement from code, after <code>@Deployment</code> had already deployed, did nothing, and the real class ran:</p></aside>
""" + code('text', C['NOOP_LATE']) + r"""
<p>The lesson for modelling is simple: expressions and <code>delegateExpression</code> are not only handier in Spring, they are also much easier to test. Keep the <code>flowable:class</code> attribute for classes without dependencies that never need replacing.</p>
"""),
("Time and jobs in tests", r"""
<p>The order process has two places a test must wait for: the asynchronous "Book courier" task and the 48-hour timer. There is no point in really waiting. There are two strategies, and each has its place.</p>
<h4>Executor off, jobs by hand</h4>
<p>With the executor off, the test finds the job and runs it with <code>executeJob</code>, as in lesson 3. A timer first moves to the executable jobs, without waiting for its due date:</p>
""" + code('java', C['TIMER_MOVE']) + r"""
<p>This approach is fast and deterministic. It does not check that the timer's due date is right, though, so add an assertion on <code>getDuedate()</code>. In the test, the due date came out about 48 hours after the start.</p>
<h4>Executor on, clock moved</h4>
<p>The second strategy keeps the executor on and moves the engine clock. The timer then becomes due, and the executor runs it itself, as in production. The <code>JobTestHelper</code> waits until there is nothing left to do in the database.</p>
""" + code('java', C['CLOCK']) + code('text', C['CLOCK_LOG']) + r"""
<ol>
<li>The executor looks for due timers every 10 seconds, so with default settings every timer test took almost 10 seconds. The <code>default-timer-job-acquire-wait-time</code> setting cut that to a fraction of a second.</li>
<li>The engine clock is shared by the whole context. Reset it after the test, or the following tests will live two days in the future.</li>
<li>The helper has a time limit. When a job keeps failing and is retried, the test fails once the limit passes instead of hanging forever.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Manual jobs for logic, the executor for integration</b></div><p>Write most path tests with the executor off and jobs run by hand. A few tests with the executor on and the clock moved will check that the whole thing works as in production: threads, transactions, retries.</p></aside>
"""),
("Testing cases, decisions and events", r"""
<p>The case and decision engines have their own counterparts of <code>@FlowableTest</code> (<code>@FlowableCmmnTest</code> with <code>@CmmnDeployment</code>, <code>@FlowableDmnTest</code> with <code>@DmnDeployment</code>), but in a Spring Boot application it is simplest to test them the same way as processes: through the services from the context.</p>
<h4>A CMMN case</h4>
<p>In a case what matters is the state of the plan items, not the position of a token. The test of the complaint case from module 9 checks the states after each step. A completed item disappears from the query for current items unless you add <code>includeEnded()</code>:</p>
""" + code('java', C['CMMN_TEST']) + r"""
<h4>A DMN decision</h4>
<p>We showed a decision table test in module 11. It is worth recalling here for one reason: <code>execute()</code> returns an empty list when a cell fails, so the test must check <code>isFailed()</code> in the audit trail. In our suite the decision for Poland and 3 kg returned a parcel locker and a cost of 12.0, without errors. Such tests are easiest to write as parameterized tests, one row per case.</p>
<h4>A process waiting for an event</h4>
<p>The process from module 12 waited for a payment from Kafka. A test does not need the broker. An inbound channel can use any adapter given by an expression, so the test registers its own adapter and sends messages through it:</p>
""" + code('java', C['ADAPTER']) + code('java', C['EVENT_TEST']) + r"""
<p>The whole Event Registry path goes through the adapter: reading the JSON, recognising the event by its <code>type</code> field, correlation and copying fields into variables. The payment for another order was skipped, and the right one moved the process on. This does not check the Kafka configuration itself, so one Testcontainers test for the production channel still makes sense.</p>
"""),
],
quiz=[
("Which JUnit versions are used with Flowable 8.0?", ["JUnit 3, 4 and 5", "Only JUnit 4", "Only JUnit 5", "None, Flowable has its own runner"], 2, "The JUnit 3 and 4 classes were removed in 8.0."),
("How do you replace the bean used in ${stockService} in a test without Spring?", ["With the beans property of the configuration", "With a bean of that name defined in flowable.cfg.xml", "With @MockitoBean", "You cannot"], 1, "An engine from an XML file sees all beans in the file; the beans map did not work."),
("What does @Deployment do after the test ends?", ["Nothing", "Removes the deployment together with its instances", "Suspends the definition", "Creates a new version"], 1, "A test without the annotation saw zero definitions."),
("Why turn off the job executor in Spring tests?", ["Because it is slow", "So the test decides when to run a job, without racing the executor thread", "Because timers do not work otherwise", "Because Spring forbids it"], 1, "An executor that is off makes the test deterministic."),
("What happened when the no-op replacement was added in code after deployment?", ["It worked", "Nothing, the real class ran", "The process hung", "The deployment was repeated"], 1, "Task behaviour is created at deployment, so the replacement must be set earlier."),
("Why did the timer test with the executor on take almost 10 seconds?", ["Because H2 is slow", "Because the executor looks for due timers every 10 seconds", "Because the timer has a 10 second delay", "Because Spring takes 10 seconds to start"], 1, "default-timer-job-acquire-wait-time=200ms cut the test to a fraction of a second."),
("How do you test a process waiting for a Kafka event without a broker?", ["You cannot", "With a channel using your own test adapter that calls eventReceived", "With runtimeService.trigger", "By setting the paidAmount variable"], 1, "The whole path runs through the adapter: JSON, recognition, correlation, variables."),
],
)
