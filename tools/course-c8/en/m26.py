M = dict(
n=26, t="Lessons from production and good practices", short="Good practices", track="Wrapping up",
intro="A practical summary of the course: the most common mistakes in Camunda 8 projects and how to avoid them, modelling and coding principles that work in teams, a process review checklist, and self-check questions to test yourself before a job interview or your first project.",
lessons=[
("Mistakes that keep recurring in projects", r"""
<p>Most production problems with Camunda 8 do not come from engine bugs, but from a handful of recurring design decisions. This table collects the ones seen most often:</p>
<table>
<thead><tr><th>Mistake</th><th>What happens</th><th>How to avoid it</th></tr></thead>
<tbody>
<tr><td>A worker without idempotency</td><td>after a retry the customer gets two transfers or two e-mails</td><td>an idempotency key from the instance and job, a check before the side effect (module 12)</td></tr>
<tr><td>All variables in every job</td><td>slow activations, heavy traffic, data leaking into logs</td><td><code>fetchVariables</code>, input and output mappings</td></tr>
<tr><td>Business errors as technical exceptions</td><td>"insufficient funds" ends in an incident instead of a path in the model</td><td>a BPMN error with a code for business cases, retries for technical ones (module 11)</td></tr>
<tr><td>A process as a job scheduler</td><td>thousands of timer instances every minute instead of one recurring job</td><td>a process for work with history and decisions, a scheduler for simple recurring jobs</td></tr>
<tr><td>No Business ID and no meaningful names</td><td>in Operate you cannot find the instance of the customer who is calling</td><td>a Business ID, element names in business language</td></tr>
<tr><td>No process tests</td><td>a typo in a variable name shows up in production</td><td>CPT for every path, a coverage report in CI (module 20)</td></tr>
<tr><td>Monitoring only the infrastructure</td><td>the cluster is green while the process has been stuck on incidents since the morning</td><td>alerts on incidents and on the duration of business steps</td></tr>
</tbody>
</table>
"""),
("Modelling principles", r"""
<p>A good model reads like a description of the work, not like a program flowchart. A few principles that help keep models like that:</p>
<ul>
<li><strong>Names from business language.</strong> Tasks as verb and noun ("Check creditworthiness"), events as a state ("Application rejected"), gateways as a question ("Amount above the limit?").</li>
<li><strong>One level of detail.</strong> If one branch of the model describes the details of HTTP calls and another whole departments of the company, the model should be split into sub-processes or call activities.</li>
<li><strong>Explicit exception paths.</strong> Timeouts, rejections and cancellations should be visible in the model, not hidden in worker code.</li>
<li><strong>Decision logic in DMN.</strong> When gateway conditions start to span several lines, it is a sign they belong in a decision table.</li>
<li><strong>Minimal data in the process.</strong> Identifiers and the values needed for decisions; the rest stays in the source systems.</li>
<li><strong>Deliberate versioning.</strong> Deploy backward-compatible changes as new versions; for incompatible ones consider instance migration or a new process id.</li>
</ul>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The readability test</b></div><p>Show the model to a business person without explaining it. If after two minutes they can tell you what happens in the process and when things go wrong, the model is good. If they ask about abbreviations and technical names, it needs work.</p></aside>
"""),
("Code and operations principles", r"""
<p>On the code and operations side, the principles that ran through the whole course work well:</p>
<ol>
<li><strong>One job type, one responsibility.</strong> A worker does one thing and its name says so; it is easier to test, scale and retry.</li>
<li><strong>Every worker is idempotent.</strong> Assume every job can arrive more than once, because in a distributed system it does.</li>
<li><strong>A job timeout longer than the longest handling time.</strong> Otherwise the job goes back to the queue before the first worker finishes, and work is done twice.</li>
<li><strong>Retries with a backoff.</strong> <code>retryBackoff</code> gives the external system time to recover, instead of three attempts within a second.</li>
<li><strong>Configuration and secrets from the environment.</strong> The same artefact on dev, test and prod.</li>
<li><strong>Client code on the current version.</strong> CamundaClient and the Spring Boot starter, API v2; old APIs disappear in later releases.</li>
<li><strong>A runbook for incidents.</strong> For every typical incident, a description of what to check and how to resolve it in Operate, before the customer calls.</li>
</ol>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>The process owner</b></div><p>Projects in which every process has a named owner on the business side and on the technical side deal with incidents within hours. Where a process belongs to "everyone", incidents can wait for weeks, because nobody knows whether they may be retried.</p></aside>
"""),
("A process review checklist", r"""
<p>Before a new or changed process goes to production, it is worth going through a short list. It works well as a pull request template:</p>
<table>
<thead><tr><th>Area</th><th>Question</th></tr></thead>
<tbody>
<tr><td>Model</td><td>Does every exclusive gateway have a default flow or conditions that cover all cases?</td></tr>
<tr><td>Model</td><td>Does every wait (a message, a user task) have a timeout, or a deliberate decision not to have one?</td></tr>
<tr><td>Data</td><td>Do the output mappings store only the variables that are needed?</td></tr>
<tr><td>Data</td><td>Is the Business ID set and meaningful?</td></tr>
<tr><td>Errors</td><td>Do the BPMN error codes in the workers match the codes in the model?</td></tr>
<tr><td>Code</td><td>Are the workers idempotent, with a sensible timeout and backoff?</td></tr>
<tr><td>Tests</td><td>Do the CPT tests cover the main path and every exception path?</td></tr>
<tr><td>Versions</td><td>What will happen to instances started on the previous version?</td></tr>
<tr><td>Operations</td><td>Is there a runbook for the new incidents and an alert on stuck instances?</td></tr>
<tr><td>Security</td><td>Are the new secrets in the secrets manager, and do clients have only the permissions they need?</td></tr>
</tbody>
</table>
"""),
("Self-check questions", r"""
<p>Finally, a few questions that test understanding rather than memory. They also come up in job interviews for Camunda roles. Try to answer them in your own words before going back to the module given in brackets.</p>
<ol>
<li>Why does Zeebe not use a relational database as its main store, and what follows from that for scaling? (modules 2 and 24)</li>
<li>What happens when a worker crashes halfway through handling a job, and how does that affect the design of the code? (modules 10 and 12)</li>
<li>When do you throw a BPMN error, and when do you report a job failure? (module 11)</li>
<li>How does message correlation work, and what happens when a message arrives before the instance? (module 7)</li>
<li>How does secondary storage differ from the broker's data, and why can Operate show a stale state? (modules 2 and 18)</li>
<li>How do you test a process with a thirty-day timer in a few seconds? (module 20)</li>
<li>How would you design permissions for three teams working on different processes in one cluster? (module 21)</li>
<li>What are the biggest risks when migrating Java delegates from C7, and how do you reduce them? (module 25)</li>
<li>When would you use an AI agent in a process, and when an ordinary DMN rule? (modules 14 and 17)</li>
<li>How would you prepare an upgrade from 8.9 to 8.10 in an organisation that uses the Operate v1 API? (module 23)</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>The last frame</b></div><p>If you came from Camunda 7, the biggest change is not in the API but in the way of thinking: the engine is a separate, distributed system, and your code talks to it over the network. Once that sinks in, the rest of the differences become consequences rather than a list to memorise.</p></aside>
"""),
],
quiz=[
("A worker sent a transfer but crashed before completing the job. What protects against a second transfer?", ["A longer timeout", "The worker's idempotency", "More partitions", "Nothing, it cannot happen"], 1, "The job will come back to the queue, so the worker must recognise the repeat."),
("Where should the logic of a condition that has grown to several lines go?", ["Into the worker code", "Into a DMN table", "Into the gateway description", "Into Optimize"], 1, "Elaborate rules are a signal for DMN."),
("Why should the job timeout be longer than the longest handling time?", ["To save memory", "So the job does not go back to the queue while work is in progress", "Because the licence requires it", "So an incident is raised sooner"], 1, "A timeout that is too short leads to work being done twice."),
("Which mistake leads to a green cluster while processes are stuck?", ["Missing partitions", "Monitoring only the infrastructure, without alerts on incidents", "Too many workers", "Too few variables"], 1, "Incidents are a business signal that has to be alerted on."),
("What should a review check for every wait on a message?", ["The colour of the element", "Whether there is a timeout or a deliberate decision not to have one", "Whether it has a form", "Whether it is in DMN"], 1, "Without a timeout an instance can wait forever."),
("What is the main change of mindset when moving from C7 to C8?", ["A new BPMN notation", "The engine is a separate distributed system that your code talks to over the network", "No user tasks", "No DMN"], 1, "Most of the differences follow from this."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm26_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
