M = dict(
n=8, t="Timers, boundary events and event sub-processes", short="Timers and events", track="Modelling",
intro="How to model time and unexpected situations: timers, interrupting and non-interrupting boundary events, event sub-processes, escalations, conditional events and compensation.",
lessons=[
("Timers", r"""
<p>A timer in Zeebe accepts three kinds of definition, all in ISO 8601 format:</p>
<table>
<thead><tr><th>Kind</th><th>Example</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td>date</td><td><code>2027-01-01T09:00:00Z</code></td><td>a specific moment</td></tr>
<tr><td>duration</td><td><code>PT48H</code>, <code>P3D</code></td><td>after a period of time from entering the event</td></tr>
<tr><td>cycle</td><td><code>R5/PT10M</code></td><td>repetition, for example five times every 10 minutes</td></tr>
</tbody>
</table>
<p>Cycles can also be written as a cron expression. Any of the definitions can be a FEEL expression, for example <code>= deadline</code>, where <code>deadline</code> is a variable holding a date; it is evaluated when the timer is created.</p>
<p>Timers appear as start events (a process started on a schedule), intermediate events (wait until tomorrow 9:00) and boundary events (a time limit on a task).</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Time zone</b></div><p>The engine rejects a date string without a time zone: in the model at deployment, from a variable with an incident. A <code>date and time</code> value without a zone built in FEEL is accepted and read in the cluster's time zone, which on servers is usually UTC. Write a deadline such as "by midnight" for a customer in another country with an explicit zone, or compute it in a worker.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>Job executor</b></div><p>In C7 timers were handled by the job executor polling the database. In C8 timers are part of the partition state and are triggered by the engine, so there is no thread pool or polling interval to tune.</p></aside>
"""),
("Boundary events", r"""
<p>A boundary event attached to an activity reacts to something that happens while the activity is running. It has two modes:</p>
<ul>
<li><strong>interrupting</strong> (solid line) cancels the activity and sends the token down an alternative path,</li>
<li><strong>non-interrupting</strong> (dashed line) starts an additional path while the activity carries on.</li>
</ul>
<table>
<thead><tr><th>Situation</th><th>Event</th></tr></thead>
<tbody>
<tr><td>After 48 hours escalate to the manager; the task remains</td><td>non-interrupting timer</td></tr>
<tr><td>After 7 days close the application as expired</td><td>interrupting timer</td></tr>
<tr><td>The customer cancelled the order while it was being fulfilled</td><td>interrupting message on a sub-process</td></tr>
<tr><td>A worker reported a business error</td><td>error (always interrupting)</td></tr>
<tr><td>The customer sent an extra document and the case goes on</td><td>non-interrupting message</td></tr>
</tbody>
</table>
<p>A boundary event on a sub-process covers everything inside it. It is the cleanest way to express "at any point during order fulfilment the customer can cancel": one event instead of a dozen.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A repeated reminder</b></div><p>A non-interrupting timer with a cycle, for example <code>R3/PT24H</code>, sends three reminders a day apart until the task is done. When the task completes, the timer disappears with it.</p></aside>
"""),
("Event sub-processes", r"""
<p>An event sub-process sits inside a process or sub-process, has no incoming flows and starts when its start event occurs. It works like a boundary event on the whole scope, but its handling is drawn inside, next to the logic it concerns.</p>
<p>The start event of an event sub-process can be interrupting or non-interrupting and has a trigger: message, timer, signal, error, escalation or condition. Error and escalation start events exist only in event sub-processes.</p>
<table>
<thead><tr><th></th><th>Boundary event</th><th>Event sub-process</th></tr></thead>
<tbody>
<tr><td>Where the handling is</td><td>outside the activity</td><td>inside the scope</td></tr>
<tr><td>Access to the scope's variables</td><td>after interruption, the scope's variables are gone</td><td>sees the variables of the scope it lives in</td></tr>
<tr><td>When to choose it</td><td>when the reaction is a continuation of the process</td><td>when the reaction is part of the same logic, for example error handling that uses the scope's data</td></tr>
</tbody>
</table>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>One error sub-process instead of ten arrows</b></div><p>An onboarding process had an error boundary event on each of its ten tasks, all leading to the same handling. Replacing them with a single error event sub-process halved the diagram and meant new tasks are covered by the handling automatically.</p></aside>
"""),
("Escalations and conditional events", r"""
<p>An <strong>escalation</strong> is a signal saying "attention needed higher up" that is not an error. It is thrown with an intermediate or end event and caught with a boundary event or an event sub-process in a parent scope, for example on a call activity. Unlike an error, an escalation can be non-interrupting: the child process reports that the amount exceeded a limit, the parent notifies a manager, and the child process carries on.</p>
<p>A <strong>conditional event</strong> waits until a FEEL condition on variables becomes true. Since 8.9 Zeebe supports it as a start, intermediate and boundary event.</p>
<ul>
<li>The condition is checked when variables change, not at regular intervals.</li>
<li>A condition that depends on the current time will never "switch on" by itself; that is what timers are for.</li>
<li>A good example: a non-interrupting conditional event on a long task that reacts when the customer changes the delivery address.</li>
</ul>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Error or escalation</b></div><p>A BPMN error always interrupts and says "this step failed in an expected way". An escalation says "it goes on, but someone should know". Using an error where an escalation would do leads to work being interrupted for no reason.</p></aside>
"""),
("Compensation", r"""
<p>When a process has already completed several steps in different systems and something later fails, you cannot simply "roll back the transaction", because each step was committed separately. <strong>Compensation</strong> models the undoing: you attach a compensation boundary event to an activity and connect it with an association to a compensating activity, for example "Book hotel" with "Cancel booking".</p>
<ol>
<li>The process runs its steps normally; the compensating activities are dormant.</li>
<li>When a compensation throw event is reached, Zeebe invokes the compensating activities for all <em>completed</em> steps in the scope at once, not one by one from the last (checked on 8.10 below).</li>
<li>Steps that did not run are not compensated.</li>
</ol>
<p>This is the saga pattern in BPMN notation. Zeebe has supported compensation since version 8.5, and it replaces the transaction sub-process from Camunda 7.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Compensating activities must be idempotent too</b></div><p>Cancelling a booking may run twice if the worker finishes its work but the acknowledgement to the engine fails. Design it so that cancelling an already cancelled booking a second time is harmless.</p></aside>
"""),
],
quiz=[
("What does the timer definition R3/PT24H mean?", ["Three days from now", "Three repetitions every 24 hours", "24 repetitions every 3 hours", "Every day at 3:00"], 1, "R3 is the number of repetitions, PT24H the interval."),
("How do you model a reminder after 48 hours when the task should continue?", ["An interrupting timer", "A non-interrupting timer", "An error event", "An event-based gateway"], 1, "A non-interrupting boundary event starts a side path without cancelling the task."),
("Where can an error start event occur?", ["At the start of any process", "Only in an event sub-process", "In a call activity", "Nowhere in Zeebe"], 1, "Error and escalation start events exist only in event sub-processes."),
("How does an escalation differ from a BPMN error?", ["An escalation always interrupts", "An escalation can be non-interrupting and does not mean the step failed", "An escalation only works in DMN", "It does not differ"], 1, "An error always interrupts; an escalation can call for attention without interrupting."),
("When does a conditional event check its condition?", ["Every second", "When variables change", "Only when the instance starts", "When someone clicks in Operate"], 1, "The condition is evaluated on variable changes; time-based conditions need a timer."),
("Which steps are compensated after compensation is thrown?", ["All steps of the process", "Only completed steps in the scope", "Only the last step", "The steps that failed"], 1, "Only what was done is compensated; Zeebe starts all compensating activities at once."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm08_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
