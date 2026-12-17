M = dict(
n=10, t="Job workers in depth", short="Job workers in depth", track="Programming",
intro="The life cycle of a job, activation and timeout, streaming and polling, concurrency and backpressure on the worker side, job priorities from 8.10, and when to complete a job manually.",
lessons=[
("The life cycle of a job", r"""
<p>A job goes through several states, and it is worth knowing them by heart, because they explain most behaviour that seems strange at first.</p>
<ol>
<li><strong>Created.</strong> The token reached the service task; the engine creates a job with a type, retries, headers and variables.</li>
<li><strong>Activated.</strong> A worker asked for jobs of that type and received this job exclusively for the duration of the <em>timeout</em>.</li>
<li><strong>Completed</strong>, when the worker reports success; the token moves on.</li>
<li><strong>Failed</strong>, when the worker reports a failure with the number of remaining retries; if there are any, the job goes back to the pool, and if not, an incident is raised.</li>
<li><strong>BPMN error</strong>, when the worker throws a business error; the engine looks for a catching event.</li>
<li><strong>Timeout</strong>: if the worker reports nothing within the timeout, the job goes back to the pool and another worker can get it.</li>
</ol>
<p>Point 6 leads to the most important property: <strong>at-least-once delivery</strong>. If the worker did the work but did not manage to report it, for example because it crashed or lost the network, the job will be executed again. The engine does not know what the worker did; it only knows it did not get an answer.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A timeout shorter than the work</b></div><p>If a call to an external system sometimes takes 6 minutes and the job timeout is the default 5 minutes, the same job runs twice: once at the first worker, and again at another worker after the timeout. Set the timeout well above the slowest successful execution.</p></aside>
"""),
("Polling and streaming", r"""
<p>A worker can receive jobs in two ways:</p>
<table>
<thead><tr><th></th><th>Polling</th><th>Streaming</th></tr></thead>
<tbody>
<tr><td>How it works</td><td>the worker asks "do you have jobs for me?" and waits for the answer</td><td>the worker opens a stream and the engine pushes jobs as soon as they are created</td></tr>
<tr><td>Latency</td><td>depends on the interval and the wait time</td><td>minimal</td></tr>
<tr><td>Default in the starter</td><td>yes</td><td>off, enabled by a setting</td></tr>
<tr><td>Job priorities (8.10)</td><td>respected</td><td>ignored</td></tr>
</tbody>
</table>
<p>When polling, the worker uses a so-called long poll: the request waits on the server until jobs appear or a limit passes, so it does not generate empty traffic. Streaming helps in processes where milliseconds count, for example in real-time transaction automation. With streaming the starter still polls periodically to pick up jobs that might have been missed.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The defaults are sensible</b></div><p>For most business processes the default polling is enough. Turn on streaming only when measurements show that the delay between tasks matters to the business.</p></aside>
"""),
("Concurrency and load", r"""
<p>A single worker in the starter can hold many jobs at once, but they are executed by as many threads as <code>camunda.client.execution-threads</code> sets, and the default is one thread for the whole application. The most important settings, in the <code>camunda.client.worker.defaults</code> section or on the annotation of a specific worker:</p>
<table>
<thead><tr><th>Setting</th><th>Default</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td><code>max-jobs-active</code></td><td>32</td><td>how many jobs the worker holds at the same time</td></tr>
<tr><td><code>timeout</code></td><td>5 minutes</td><td>how long a job is reserved for the worker</td></tr>
<tr><td><code>stream-enabled</code></td><td>off</td><td>whether to use streaming</td></tr>
<tr><td><code>fetchVariables</code> (on the annotation)</td><td>all</td><td>which variables to fetch</td></tr>
</tbody>
</table>
<p>Raising <code>max-jobs-active</code> together with the number of threads makes sense when the worker mostly waits for the network. When the worker loads the CPU or a database, it is better to run more replicas of the application. Workers scale independently of the cluster: ten instances of an application with the same worker simply share the work.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>A worker faster than the system it calls</b></div><p>After the number of worker replicas was increased, the payment service it called started rejecting requests because of a rate limit. Jobs did not get done any faster; only the number of incidents grew. The worker's pace has to fit what the target system can handle; sometimes a lower <code>max-jobs-active</code> is better than more replicas.</p></aside>
"""),
("Job priorities", r"""
<p>Since version 8.10 you can give jobs a <strong>priority</strong> with the <code>zeebe:jobPriorityDefinition</code> element on a task. The priority can be a constant or a FEEL expression, for example one that depends on the customer segment.</p>
<pre><code class="language-xml">&lt;bpmn:serviceTask id="VerifyIdentity" name="Verify identity"&gt;
  &lt;bpmn:extensionElements&gt;
    &lt;zeebe:taskDefinition type="verify-identity" /&gt;
    &lt;zeebe:jobPriorityDefinition priority="= if customer.vip then 100 else 10" /&gt;
  &lt;/bpmn:extensionElements&gt;
&lt;/bpmn:serviceTask&gt;
</code></pre>
<p>When a worker polls for jobs, the engine hands out the higher-priority ones first. This matters when there is more work than the workers can keep up with: urgent cases do not wait in the queue behind less important ones.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Streaming ignores priorities</b></div><p>With streaming, jobs are pushed as soon as they are created, so there is no queue to order. If priorities matter, the worker for that type should poll.</p></aside>
<p>A priority does not speed up a single job when workers are idle. It is a tool for overload and for situations where one job type handles cases of different weight.</p>
"""),
("Completing jobs manually", r"""
<p>The default automatic completion is enough in most cases. Sometimes, though, the worker cannot finish its work in the same method, for example when it sends a request to a system that answers asynchronously, or when it wants to decide the number of retries and the backoff itself.</p>
<pre><code class="language-java">@JobWorker(type = "charge-card", autoComplete = false)
public void charge(ActivatedJob job, JobClient client, @Variable String orderId) {
    try {
        String paymentId = payments.charge(orderId);
        client.newCompleteCommand(job.getKey())
              .variables(Map.of("paymentId", paymentId))
              .send().join();
    } catch (ProviderUnavailableException e) {
        client.newFailCommand(job.getKey())
              .retries(job.getRetries() - 1)
              .retryBackoff(Duration.ofMinutes(1))
              .errorMessage(e.getMessage())
              .send().join();
    }
}
</code></pre>
<p>With automatic completion, exceptions give you the same effect: an ordinary exception fails the job, <code>CamundaError.bpmnError(...)</code> throws a BPMN error, and <code>CamundaError.jobError(...)</code> lets you pass a message, the number of retries and the backoff. Choose manual completion only when exceptions are not enough.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Asynchronous work: a message instead of holding the job</b></div><p>When an external system answers after hours, do not hold the job with a long timeout. Complete the job after sending the request, and model the answer as a message that the process waits for in the next step. The model then reflects reality better, and Operate shows what the case is waiting for.</p></aside>
"""),
],
quiz=[
("What happens to a job when the worker does not report a result within the timeout?", ["An incident is raised", "The job goes back to the pool and another worker can get it", "The job is cancelled", "The process ends"], 1, "After the timeout the engine assumes the worker is gone and hands the job out again."),
("What delivery guarantee do jobs have?", ["Exactly once", "At most once", "At least once", "No guarantee"], 2, "A job can be executed again, which is why workers must be idempotent."),
("What is the default max-jobs-active in the starter?", ["1", "8", "32", "256"], 2, "By default a worker holds up to 32 jobs at once."),
("When are the job priorities from 8.10 ignored?", ["When polling", "When streaming", "In SaaS", "For user tasks"], 1, "Streaming pushes jobs immediately, so there is no queue to order."),
("How should you model a call to a system that answers after several hours?", ["A long job timeout", "Complete the job after sending the request and wait for the answer as a message", "A polling loop in the worker", "A user task"], 1, "The process waits for a message, and Operate shows what the case is waiting for."),
("What does CamundaError.jobError(...) do in a worker with autoComplete?", ["It throws a BPMN error", "It fails the job with a message, retries and a backoff", "It cancels the instance", "It creates a new instance"], 1, "It is a way to control retries without completing the job manually."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm10_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
