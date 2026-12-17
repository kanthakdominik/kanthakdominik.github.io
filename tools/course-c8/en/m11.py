M = dict(
n=11, t="Errors, retries and incidents", short="Errors and incidents", track="Programming",
intro="Three kinds of trouble and three reactions: a job failure with retries, a BPMN error handled in the model, and an incident that waits for a person. How to choose retries and backoffs, and how to resolve incidents.",
lessons=[
("Three kinds of trouble", r"""
<p>When a worker cannot do its work, the first question is: <strong>what kind of problem is this?</strong> The answer decides who should react and how.</p>
<table>
<thead><tr><th>Kind</th><th>Example</th><th>Reaction</th><th>Who reacts</th></tr></thead>
<tbody>
<tr><td>A temporary technical failure</td><td>the payment service does not respond, a network timeout</td><td>job failure, retry with a backoff</td><td>the engine, automatically</td></tr>
<tr><td>An expected business outcome</td><td>card declined, item out of stock, customer under age</td><td>BPMN error, handled by a path in the model</td><td>the process</td></tr>
<tr><td>A problem we cannot handle</td><td>a bug in the code, missing configuration, data that does not match expectations</td><td>an incident after retries run out</td><td>a person, in Operate</td></tr>
</tbody>
</table>
<p>The most common design mistake is mixing up the first two categories. A declined card retried three times with a backoff gives three declines and an incident instead of the path "ask the customer for another card". The other way round, a network timeout reported as a BPMN error sends the customer down a business path because of a passing glitch.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A check question</b></div><p>Would a business analyst want to see this case on the diagram? If so, it is a BPMN error. If it is purely technical, it is a job failure.</p></aside>
"""),
("Retries and backoffs", r"""
<p>The number of retries is set on the task in the model, 3 by default. On each failure the worker reports how many retries are left and can give a <strong>backoff</strong> (retry backoff): the time during which the job will not be handed to any worker.</p>
<p>Without a backoff the job comes back immediately. Three retries against a service that is down are then used up within a second, and the instance ends up in an incident because of an outage that would have passed in a minute.</p>
<pre><code class="language-java">@JobWorker(type = "charge-card")
public Map&lt;String, Object&gt; charge(ActivatedJob job, @Variable String orderId) {
    try {
        return Map.of("paymentId", payments.charge(orderId));
    } catch (ProviderUnavailableException e) {
        int left = job.getRetries() - 1;
        Duration backoff = switch (left) {
            case 2 -&gt; Duration.ofSeconds(10);
            case 1 -&gt; Duration.ofMinutes(1);
            default -&gt; Duration.ofMinutes(10);
        };
        throw CamundaError.jobError(e.getMessage(), Map.of(), left, backoff, e);
    }
}
</code></pre>
<p>The rule to remember: <strong>each retry should have a backoff longer than a typical outage of the system the worker calls</strong>. The retry policy lives in the worker code, so it can differ between job types.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>failedJobRetryTimeCycle</b></div><p>In C7 the retry cycle was configured in the model, for example <code>R3/PT5M</code>. In C8 the number of retries is in the model, and the backoff is given by the worker on each failure.</p></aside>
"""),
("BPMN errors", r"""
<p>A BPMN error is a business outcome that the model anticipated. The worker throws it with a code, an optional message and variables:</p>
<pre><code class="language-java">if (!card.isValid()) {
    throw CamundaError.bpmnError("CARD_DECLINED", "Card declined by the issuer");
}
</code></pre>
<p>Zeebe looks for an event that catches the error with a matching code, in this order:</p>
<ol>
<li>a boundary event on the task itself,</li>
<li>boundary events on the enclosing sub-processes, starting with the nearest,</li>
<li>event sub-processes in the successive scopes,</li>
<li>parent processes that called the current one through a call activity.</li>
</ol>
<p>A catching event without a code catches any error. If nothing catches the error, an <strong>incident</strong> of the "unhandled error" type is raised, because an uncaught business error means a path is missing from the model.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Error codes are a contract</b></div><p>An error code links the worker code with the model just as a job type does. A typo (<code>CARD_DECLINE</code> instead of <code>CARD_DECLINED</code>) ends in an incident in production. Keep codes in constants and check them with process tests.</p></aside>
"""),
("Incidents and resolving them", r"""
<p>An incident means the engine cannot continue the instance at a given element without help. The instance is not lost: it waits. Other branches of the same instance and all other instances carry on.</p>
<table>
<thead><tr><th>Incident type</th><th>Most common cause</th></tr></thead>
<tbody>
<tr><td><code>JOB_NO_RETRIES</code></td><td>the worker used up its retries</td></tr>
<tr><td><code>CONDITION_ERROR</code></td><td>no gateway condition is true and the gateway has no default flow (null in a condition gives <code>EXTRACT_VALUE_ERROR</code>)</td></tr>
<tr><td><code>EXTRACT_VALUE_ERROR</code></td><td>a FEEL expression did not produce a required value, such as a correlation key</td></tr>
<tr><td><code>IO_MAPPING_ERROR</code></td><td>an input or output mapping failed</td></tr>
<tr><td><code>UNHANDLED_ERROR_EVENT</code></td><td>nobody caught a BPMN error</td></tr>
<tr><td><code>CALLED_ELEMENT_ERROR</code></td><td>the called process is not deployed</td></tr>
</tbody>
</table>
<p>The procedure is always the same:</p>
<ol>
<li><strong>Find the cause</strong> in the incident message and the instance variables.</li>
<li><strong>Fix the cause outside the instance</strong>: deploy a corrected worker, restore the configuration, wait for the dependent system.</li>
<li><strong>Correct the instance if needed</strong>: change variables or modify the instance.</li>
<li><strong>Retry</strong>: for a job incident, give it new retries; for others, resolve the incident. The engine continues from where it stopped.</li>
</ol>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>The morning after an outage</b></div><p>After a night in which the CRM system was unavailable, 800 incidents of the same type were waiting in Operate. Instead of clicking each one, the team filtered the instances by incident type and element and then resolved them in one batch operation. The condition: first make sure the CRM is working, or by morning there would be 800 new incidents.</p></aside>
"""),
("Monitoring errors", r"""
<p>Incidents are visible in Operate, but nobody watches Operate all day. A few practices that let you learn about problems before the business reports them:</p>
<ul>
<li><strong>Worker metrics</strong>: the number of completed and failed jobs per type. A sudden rise in failures is an earlier signal than an incident.</li>
<li><strong>An alert on incidents</strong>: a query through the REST API (<code>POST /v2/incidents/search</code>) or the cluster metrics as the basis for an alert in your monitoring system.</li>
<li><strong>Logs with the job and instance key</strong>: every worker log entry should contain the instance key and the Business ID, so you can go from the log straight to Operate.</li>
<li><strong>Readable failure messages</strong>: the message passed with a job failure is what the person in Operate will see. "Connection refused: payments:8443" says more than "Error".</li>
</ul>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Job statistics in the API</b></div><p>The Orchestration Cluster REST API in 8.10 has queries for job statistics, for example by type, worker and errors. They make good material for a dashboard of the team responsible for the workers.</p></aside>
"""),
],
quiz=[
("The payment service is temporarily not responding. How should the worker react?", ["Throw a BPMN error", "Report a job failure with a backoff before the retry", "Complete the job without a result", "Cancel the instance"], 1, "A temporary technical failure is a case for retries with a backoff."),
("The customer's card was declined. How should you react?", ["Retry until it works", "Throw a BPMN error handled by a path in the model", "Leave an incident", "Change the timeout"], 1, "This is an expected business outcome that should be visible in the model."),
("Why are retries without a backoff dangerous?", ["Because they are used up in a second and end in an incident during a temporary outage", "Because they block the cluster", "Because the engine does not support them", "Because they delete variables"], 0, "Without a backoff all the retries fall within the outage."),
("What happens when no event catches a BPMN error?", ["The error is ignored", "An unhandled error incident is raised", "The instance completes", "The job is retried"], 1, "An uncaught error means a path is missing from the model, so it waits for a person."),
("What must be done before retrying a JOB_NO_RETRIES incident?", ["Nothing, just retry", "Remove the cause, for example fix the worker or restore the system", "Delete the instance", "Restart the cluster"], 1, "Retrying before the cause is removed produces the same incident."),
("Does an incident in one branch stop the other branches of the same instance?", ["Yes, the whole instance stops", "No, the other branches and instances carry on", "Yes, the whole process stops", "Only in SaaS"], 1, "An incident stops only the element where it occurred."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm11_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
