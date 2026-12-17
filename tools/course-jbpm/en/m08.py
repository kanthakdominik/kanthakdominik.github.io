import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm08_code.py'))
code = C['code']

M = dict(
n=8, t="Time: timers, deadlines and the calendar", short="Time", track="Modelling and execution",
intro="Business processes wait: for a payment, for a decision, for the end of a period. In this module we check BPMN timers in Apache KIE 10.2: start, intermediate and boundary, interrupting and non-interrupting. Then come user task deadlines, which hand a task to someone else, and the business calendar. Finally we ask where timers are stored and what happens to them when the service goes down while waiting.",
lessons=[
("Three places for a timer", r"""
<p>A BPMN timer can sit at the start of a process, in its middle or on the edge of a task. We start with the <code>tick</code> process, which starts itself on a cycle:</p>
""" + code('xml', C['TICK_XML']) + r"""
""" + code('text', C['TICK_RUN']) + r"""
<p><code>R3/PT3S</code> is an ISO 8601 repeating interval: three times, every three seconds. Each firing created a new instance, and the first one came three seconds after the service started, not straight away. Timers worked without any add-on, because the engine has a built-in in-memory scheduler.</p>
<p>Boundary timers are more interesting. The <code>invoice</code> process waits for an invoice to be paid and has two timers on the task at once:</p>
""" + code('xml', C['INVOICE_XML']) + r"""
""" + code('text', C['INVOICE_RUN']) + r"""
<ol>
<li><strong>A non-interrupting timer runs alongside the task.</strong> <code>cancelActivity="false"</code> made reminders go out every two seconds while the task kept waiting.</li>
<li><strong>An interrupting timer ends the task.</strong> After seven seconds the task was cancelled, the process took the escalation path and the reminder cycle stopped.</li>
<li><strong>Completing the task cancels both timers.</strong> When a clerk paid the invoice in time, nothing more appeared in the log:</li>
</ol>
""" + code('text', C['INVOICE_PAID']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>Same notation, different scheduler</b></div><p>The ISO 8601 notation and the semantics of interrupting and non-interrupting timers are the same as in Camunda and Flowable. The executor differs: in Camunda 7 timers are job executor jobs in the engine database, in Camunda 8 records in Zeebe, and in Apache KIE they live in the service's memory by default, unless you add the add-on from the last lesson.</p></aside>
"""),
("Time from process data", r"""
<p>Constants in the model are rarely enough. The <code>delay</code> process takes the waiting time and a date from its start data:</p>
""" + code('xml', C['EXPR_XML']) + r"""
""" + code('text', C['EXPR_RUN']) + r"""
<p>Both timers fired exactly: the intermediate one after three seconds, the date one at the given time. What happens with bad data is more interesting:</p>
""" + code('text', C['EXPR_BAD']) + r"""
<table>
<thead><tr><th>Data</th><th>What the service did</th><th>The risk</th></tr></thead>
<tbody>
<tr><td><code>"wait":"3 seconds"</code></td><td>500 on start with the timer's id, the instance in an error state</td><td>Small: the error is visible at once</td></tr>
<tr><td>No <code>wait</code></td><td>The timer fired immediately</td><td>The wait disappears without a trace in the response</td></tr>
<tr><td>No <code>until</code></td><td>201, then an error in the log; the instance is listed with no active nodes and not in an error state</td><td>A zombie instance that no error query will show</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Check time values on the way in, not in the timer</b></div><p>A timer with an expression does not validate data when the process starts. Check time values before the start or in a script task at the beginning of the process, where an error stops the instance in a readable way.</p></aside>
"""),
("User task deadlines", r"""
<p>A boundary timer reacts in the process. Sometimes, though, it is enough for the task itself to change hands, without a new path in the model. That is what task deadlines are for, set as inputs with reserved names:</p>
""" + code('xml', C['DEADLINE_XML']) + r"""
""" + code('text', C['DEADLINE_RUN']) + r"""
<p>No clerk claimed the task within four seconds, so the boss replaced the list of candidates. A single person on the list means immediate assignment, so the task moved to <code>Reserved</code> and the clerks no longer saw it.</p>
<table>
<thead><tr><th>Input</th><th>When the time counts</th><th>What it does</th></tr></thead>
<tbody>
<tr><td><code>NotStartedReassign</code></td><td>Until someone claims the task</td><td>Changes candidates, format <code>[users:a,b|groups:g]@[PT4S]</code></td></tr>
<tr><td><code>NotCompletedReassign</code></td><td>Until the task is completed</td><td>As above, also for a claimed task</td></tr>
<tr><td><code>NotStartedNotify</code>, <code>NotCompletedNotify</code></td><td>As above</td><td>Sends a notification that a separate add-on has to deliver (by mail, for example)</td></tr>
</tbody>
</table>
<p>We checked reassignment but not notifications, which need a mail server or Kafka. The format is the same: a list of pairs in square brackets, an <code>@</code> and the time in a second pair of brackets.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>Deadlines in the task instead of in the model</b></div><p>In Camunda 7 a similar effect takes a <code>dueDate</code> with your own logic or a boundary timer with a listener that changes candidates, and in Camunda 8 a boundary timer. Apache KIE builds it into the task itself, so the model does not grow extra paths.</p></aside>
"""),
("The business calendar", r"""
<p>“Three working days” is not the same as 72 hours. Apache KIE counts time by a business calendar if the application resources contain a <code>calendar.properties</code> file:</p>
""" + code('properties', C['CALENDAR']) + r"""
<p>Weekdays are numbered from Sunday (1) to Saturday (7), and holidays can be given one by one or as a range. The default working hours are 9 to 17, and the time zone is the system's unless you set <code>business.cal.timezone</code>. The service clock showed 04:01 UTC, before working hours:</p>
""" + code('text', C['CAL_OUT']) + r"""
<p>No timer fired, including the start timer of the <code>tick</code> process. The calendar moves every firing to the next working time. To see it during working hours, we set hours that include the current time. Boundary timers and the intermediate duration timer then behaved normally, but two serious problems came out:</p>
""" + code('text', C['CAL_LOOP']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>The calendar breaks cycle start timers and dates from expressions</b></div><p>With the calendar, the <code>R3/PT3S</code> cycle on the start event did not stop after three times: more than 37 thousand instances appeared in eight seconds. The date timer with <code>#{until}</code> received the expression literally and failed to parse. If you use the calendar, do not combine it with cycle start timers or with dates from expressions, and test every model with a timer on the same configuration as production.</p></aside>
<p>When company rules are more complex than hours and holidays, you can name your own class that implements <code>BusinessCalendar</code> in the <code>kogito.processes.businessCalendar</code> property. The <code>calendar.properties</code> file must not exist then.</p>
"""),
("Where timers live", r"""
<p>The default scheduler keeps timers in memory, so a restart wipes them along with the instances. The configuration that needs more care is the one where instances are already in the database and timers are not:</p>
""" + code('text', C['JDBC_ONLY']) + r"""
<p>The instance came back from the database, but its timers were lost. No reminder, escalation or reassignment to the boss arrived, and none ever will. The missing piece is a scheduler that stores timed jobs in the same database:</p>
""" + code('xml', C['JOBS_POM']) + r"""
""" + code('text', C['JOBS_RUN']) + r"""
<ol>
<li><strong>Every timer is a row in <code>job_details</code>.</strong> The three jobs are the escalation after seven seconds, the next reminder and the task reassignment after four seconds.</li>
<li><strong>An overdue timer fires on startup.</strong> The service was down at the moment of escalation, so it ran it right after starting again.</li>
<li><strong>Missed cycles are not made up.</strong> The escalation came first and cancelled the task together with the reminder timer, so the counter stayed at one.</li>
<li><strong>Old instances do not get their timers back.</strong> The invoice from the previous configuration still hangs, because its timers never reached the database.</li>
</ol>
<table>
<thead><tr><th>Configuration</th><th>Instances after restart</th><th>Timers after restart</th></tr></thead>
<tbody>
<tr><td>No add-ons</td><td>Gone</td><td>Gone</td></tr>
<tr><td><code>persistence-jdbc</code></td><td>Back</td><td>Gone; instances hang</td></tr>
<tr><td><code>persistence-jdbc</code> + <code>embedded-jobs-jpa</code></td><td>Back</td><td>Back; overdue ones fire at once</td></tr>
<tr><td>A separate Jobs Service</td><td>Back</td><td>In a separate service (module 14)</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Turn on process and timer persistence together</b></div><p>A process with a timer in a service with only <code>persistence-jdbc</code> works correctly until the first restart during a wait. After that, instances hang without an error. The process persistence add-on and the JPA scheduler should go into the project together.</p></aside>
"""),
],
quiz=[
("What does timeCycle R3/PT3S on a start event mean?", ["One instance every 3 minutes", "Three instances, every three seconds", "A timer every 3 seconds forever", "A start after 3 hours"], 1, "The first came three seconds after the service started."),
("What does a boundary timer with cancelActivity=\"false\" do?", ["Cancels the task", "Starts a path alongside while the task keeps waiting", "Nothing", "Restarts the task"], 1, "Reminders went out while the invoice still waited for payment."),
("What happened when the date variable for timeDate was missing?", ["400 on start", "201, then an error in the log and an instance with no nodes, not in an error state", "The timer fired at once", "The instance completed"], 1, "No error query will show it."),
("What did NotStartedReassign [users:boss]@[PT4S] do?", ["Emailed the boss", "After 4 s the task was assigned to the boss and the clerks no longer saw it", "Escalated the process", "A format error"], 1, "A single candidate means immediate assignment."),
("How did timers behave with a 9–17 calendar at 04:01?", ["Normally", "None fired, not even the start timer", "They fired twice as fast", "The service did not start"], 1, "The calendar moves firings into working time."),
("What happened to the R3/PT3S start timer with a calendar covering the current hour?", ["Three instances", "It looped and created tens of thousands of instances", "It did not fire", "It fired once"], 1, "Do not combine the calendar with cycle start timers."),
("What happens to timers after a restart with persistence-jdbc alone?", ["They come back", "They are lost and instances hang", "They fire at once", "They move to the Data Index"], 1, "You need the JPA scheduler or the Jobs Service."),
],
)
