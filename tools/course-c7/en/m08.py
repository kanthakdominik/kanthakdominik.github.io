M = dict(
n=8, t="External Tasks", short="External tasks", track="Java Developer + Microservices",
intro="The pattern in which the engine does not call your code but publishes work to be fetched. Fetch & lock, the Java and Spring Boot clients, error handling, long polling and a comparison with C8 job workers.",
lessons=[
("The external task pattern", r"""
<p>Instead of "the engine calls a delegate" (push) it is "the worker asks the engine for work" (pull):</p>
<pre><code class="language-text"> C7 engine                          Worker (any process / language)
 ─────────                          ───────────────────────────────
 [Service task type=external] ─► ACT_RU_EXT_TASK (topic=&quot;charge-card&quot;)
                                    ◄── POST /external-task/fetchAndLock
                                        (workerId, topics, lockDuration)
                                    ──► list of tasks + variables
                                        ... work ...
                                    ◄── POST /external-task/{id}/complete
 the process moves on ◄────────────
</code></pre>
<pre><code class="language-xml">&lt;bpmn:serviceTask id=&quot;ChargeCard&quot; name=&quot;Charge card&quot;
                  camunda:type=&quot;external&quot; camunda:topic=&quot;charge-card&quot;
                  camunda:taskPriority=&quot;${priority}&quot;/&gt;
</code></pre>
<p>Why teams did this:</p>
<ul>
<li><strong>Separation</strong>: the logic lives in another service, another language (Node, Python, .NET), without the engine's classpath.</li>
<li><strong>Scaling</strong>: more workers = more throughput, with no change to the engine.</li>
<li><strong>Resilience</strong>: a worker can be down; the tasks wait in the database.</li>
<li><strong>Long operations</strong>: the worker holds the lock as long as it needs (<code>extendLock</code>) and does not block Job Executor threads.</li>
<li>A model close to C8, which makes a later migration easier.</li>
</ul>
<p>An external task is a <strong>wait state</strong>: the instance is saved and waits. It is not a job (it has its own table, <code>ACT_RU_EXT_TASK</code>), and the Job Executor does not touch it.</p>
"""),
("Fetch & lock over REST", r"""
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
<li><strong><code>lockDuration</code></strong>: how long the task is "reserved" for this worker. Once it expires, any worker can fetch it again.</li>
<li><strong><code>asyncResponseTimeout</code></strong>: <strong>long polling</strong>. If there are no tasks, the request waits (up to the given time) and responds when something appears. Without it, workers "hammer" the database constantly.</li>
<li><strong><code>variables</code></strong>: <strong>always restrict it</strong>. Without this list, all of the instance's variables are fetched (with objects deserialised).</li>
<li>Filters: <code>businessKey</code>, <code>processDefinitionKey(In)</code>, <code>tenantIdIn</code>, <code>processVariables</code> (matching by value).</li>
<li><code>includeExtensionProperties</code> returns the <code>camunda:properties</code> of the BPMN element (e.g. configuration for a generic worker).</li>
</ul>
<p>The other endpoints: <code>/{id}/complete</code> (<code>variables</code>, <code>localVariables</code>), <code>/{id}/failure</code>, <code>/{id}/bpmnError</code>, <code>/{id}/extendLock</code>, <code>/{id}/unlock</code>, <code>/{id}/retries</code>, <code>/{id}/priority</code>.</p>
"""),
("The Java client and Spring Boot", r"""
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
<p>There is also an official JS client (<code>camunda-external-task-client-js</code>) and unofficial ones for Python/.NET/Go.</p>
"""),
("Errors, retries and idempotency", r"""
<table>
<thead>
<tr>
<th>Situation</th>
<th>Call</th>
<th>Effect</th>
</tr>
</thead>
<tbody>
<tr>
<td>Business error (e.g. card declined)</td>
<td><code>handleBpmnError(task, code, msg, vars)</code></td>
<td>a <code>BpmnError</code> in the process → error boundary/event subprocess</td>
</tr>
<tr>
<td>Technical error, can be retried</td>
<td><code>handleFailure(task, msg, details, retries, retryTimeout)</code></td>
<td>the task comes back after <code>retryTimeout</code>; the <strong>worker</strong> sets <code>retries</code></td>
</tr>
<tr>
<td>Technical error, no attempts left</td>
<td><code>handleFailure(..., retries = 0, ...)</code></td>
<td>a <code>failedExternalTask</code> <strong>incident</strong> in Cockpit</td>
</tr>
<tr>
<td>More time needed</td>
<td><code>extendLock(task, ms)</code></td>
<td>the lock is extended</td>
</tr>
<tr>
<td>The worker gives the task back</td>
<td><code>unlock(task)</code></td>
<td>the task is immediately available to others</td>
</tr>
<tr>
<td>The worker died</td>
<td>nothing</td>
<td>after <code>lockDuration</code> the task returns to the pool</td>
</tr>
</tbody>
</table>
<p>Note: <strong>with external tasks it is the worker that counts retries</strong> (on the first failure <code>task.getRetries()</code> is <code>null</code>). A common bug: the worker always sets <code>retries=3</code> → an endless loop without an incident.</p>
<p><strong>At-least-once:</strong> a task can be executed more than once. The lock expired while the work was running, the worker performed the operation but the <code>complete</code> never arrived (network, restart), or <code>complete</code> returned an error. That is why worker operations should be <strong>idempotent</strong> (idempotency key = task ID / business key + step, deduplication on the target system's side).</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>complete executes the rest of the process</b></div><p><code>POST /external-task/{id}/complete</code> is an engine command which, like every command, executes the process <strong>synchronously up to the next wait state</strong>. If there are JavaDelegates after the external task, they run in the worker's REST request thread, and an exception in them means <strong>the complete fails</strong> (the worker gets a 500, and the task stays locked for it until the lock ends). The fix: <code>asyncAfter</code> on the external task or <code>asyncBefore</code> on the next step. The same mechanism causes OLEs with parallel completes before a parallel join.</p></aside>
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
<td>Where the code runs</td>
<td>in the engine's JVM, in the transaction</td>
<td>in a separate process, over REST</td>
</tr>
<tr>
<td>Transaction with the domain database</td>
<td>shared (atomic)</td>
<td>none: at-least-once, idempotency</td>
</tr>
<tr>
<td>Language</td>
<td>Java</td>
<td>any</td>
</tr>
<tr>
<td>Scaling</td>
<td>together with the engine (Job Executor threads)</td>
<td>independently (number of workers)</td>
</tr>
<tr>
<td>Latency</td>
<td>minimal</td>
<td>polling/long polling + HTTP</td>
</tr>
<tr>
<td>Long operations</td>
<td>block Job Executor threads</td>
<td>natural (extendLock)</td>
</tr>
<tr>
<td>Deploying logic changes</td>
<td>redeploy the application with the engine</td>
<td>redeploy only the worker</td>
</tr>
<tr>
<td>Testing</td>
<td>JUnit with an in-memory engine</td>
<td>mock the worker / contract test</td>
</tr>
</tbody>
</table>
<p>Camunda's recommendation from the C7 era: <strong>embedded + JavaDelegate</strong> for simple systems with one team, <strong>remote engine + external tasks</strong> for microservices and polyglot setups. Many companies used a mix.</p>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>An external task is practically the "prototype" of the <strong>job worker</strong>. The mapping: <code>topic</code> → <code>job type</code>, <code>fetchAndLock</code> → <code>ActivateJobs</code> (or <strong>job streaming</strong>, where the broker pushes jobs to workers itself), <code>lockDuration</code> → <code>timeout</code>, <code>handleFailure(retries, retryTimeout)</code> → <code>failJob(retries, retryBackoff)</code>, <code>handleBpmnError</code> → <code>throwError</code>, <code>extendLock</code> → <code>updateJobTimeout</code>. The difference: in C8 <strong>retries are defined in the model</strong> (<code>zeebe:taskDefinition retries="3"</code>) and the worker decrements them rather than setting them from scratch.</p></aside>
"""),
],
quiz=[
("On every error, a worker calls handleFailure with retries=3. What happens with a permanent error?", ["An incident is created after 3 attempts", "The task is retried forever without an incident", "The engine decrements retries itself", "The task is deleted"], 1, "In C7 it is the worker that sets retries. Correct: task.getRetries() == null ? N : task.getRetries() - 1. An incident is created only at retries=0."),
("After the external task there is a JavaDelegate that throws an exception. What does the worker see on complete?", ["Success: the exception goes to an incident", "A complete error (e.g. HTTP 500), because complete executes the process synchronously to the next wait state and the transaction is rolled back", "The task is completed again automatically", "Nothing: the delegate runs later in the Job Executor"], 1, "Complete is an engine command. Without async after the external task, the following steps run in the same transaction."),
("What is asyncResponseTimeout in fetchAndLock for?", ["To set the task's lock time", "For long polling: the request waits for tasks to appear instead of returning an empty list straight away", "For the complete timeout", "For retries"], 1, "Long polling reduces the number of database queries and shortens the worker's reaction time."),
("Why should an external task worker be idempotent?", ["Because a task can be executed more than once (lock expiry, a lost complete)", "Because the engine always runs it twice", "Because the REST API requires it", "It does not have to be"], 0, "The guarantee is at-least-once. An expired lock or a network error on complete leads to a repeat."),
("What in C8 corresponds to the topic of C7 external tasks?", ["correlationKey", "The job type in zeebe:taskDefinition", "bpmnProcessId", "tenant"], 1, "A C8 worker subscribes to a job type, just as a C7 worker subscribed to a topic."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm08_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
