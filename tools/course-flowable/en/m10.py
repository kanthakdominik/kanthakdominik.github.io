import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm10_code.py'))
code = C['code']

M = dict(
n=10, t="CMMN in practice", short="CMMN in practice", track="CMMN and DMN",
intro="A case that starts a process and a process that starts a case, repeating items for a collection, variable and timer listeners, reactivating a closed case, and guidance on when to choose CMMN and when BPMN. The example is an insurance claim with several items and a payout, checked on Flowable 8.0.0.",
lessons=[
("A case starts a process", r"""
<p>In a real project a case rarely does everything by itself. Assessing a claim needs a person's decision and fits CMMN well, but paying out compensation is a repeatable sequence of steps that is better described as a BPMN process. The <code>processTask</code> element joins the two: when a sentry allows it, the CMMN engine starts a process and waits for it to end.</p>
""" + code('xml', C['PROCESS_TASK']) + r"""
<p>A few details of this notation are worth knowing before you trip over them for the first time:</p>
<ol>
<li><strong>The process is referenced indirectly.</strong> A <code>process</code> element with an <code>externalRef</code> attribute says which BPMN definition key to use, and the <code>processTask</code> refers to that element through <code>processRef</code>.</li>
<li><strong>The order in the file matters.</strong> The <code>process</code> element must come after the <code>case</code> element, because the CMMN schema says so. The other order ends at deployment with an XML validation error that stops the whole application from starting.</li>
<li><strong>Variables pass only explicitly.</strong> The child process gets only what <code>flowable:in</code> lists, and the case gets back only what <code>flowable:out</code> lists.</li>
</ol>
""" + code('text', C['XSD_ERROR']) + r"""
<p>In the test the case with an amount of 1200 started the payout process after approval. The child process knew where it came from:</p>
""" + code('java', C['CHILD']) + r"""
<p>The <code>payout</code> plan item stayed <code>active</code> for as long as the process ran. When the process ended, the value of its <code>paid</code> variable reached the case as <code>paidAmount = 1200</code>, and the plan item moved to <code>completed</code>. This is how the default, blocking call works. The <code>isBlocking="false"</code> attribute changes it. In a second test the plan item completed the moment the process started, the child process had no <code>callbackId</code>, and after it ended no <code>paidAmount</code> variable appeared in the case. A non-blocking call is "fire and forget": nothing from the process comes back to the case.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Process tasks in the case inbox</b></div><p>The "Confirm transfer" task from the payout process does not belong to the case: it carries a process instance id, not a case id. If the case screen should show everything that happens in the case, you need to add the tasks of child processes, for example by looking for instances whose <code>callbackId</code> points to plan items of this case.</p></aside>
"""),
("A process starts a case", r"""
<p>It also works the other way round. An intake process can at some point open a case and wait until someone handles it. In BPMN a service task of type <code>case</code> does this:</p>
""" + code('xml', C['CASE_TASK']) + code('java', C['CASE_TASK_JAVA']) + r"""
<p>The process stopped at the <code>handleClaim</code> task and waited. The claim was rejected, so the payout never started, and after the lamp was inspected the case ended by itself thanks to <code>autoComplete</code>. The process then moved on and ended too.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>What is left "available" when a case ends</b></div><p>When the case ended, its plan still had items in the <code>available</code> state: the payout with an unmet condition, the reminder timer, the documents listener and the chase task. <code>autoComplete</code> does not wait for them. The engine closed them together with the case, and the reminder timer disappeared from the job table. This is convenient, but it also means that an item which should block the end of the case needs a <code>requiredRule</code>.</p></aside>
<p>The pair of <code>processTask</code> and a task of type <code>case</code> lets you nest one inside the other freely. It is good practice, though, to keep one direction in a project: the case on top, processes below it. Nesting in both directions quickly creates a structure nobody can draw on a whiteboard.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>caseTask and processTask</b></div><p>Camunda 7 had these two links too, but with CMMN being phased out few people used them. In Camunda 8 a similar split is made today with a parent process and an ad-hoc sub-process, not a CMMN case.</p></aside>
"""),
("Repetition and collections", r"""
<p>Module 9 showed repetition with manual activation: after every call to the customer another one became possible. Flowable has two more useful variants of the repetition rule.</p>
<h4>One item per object</h4>
<p>A claim covers several items, and each must be inspected separately. The <code>flowable:collectionVariable</code> extension creates one plan item instance for each element of a list, and <code>flowable:elementVariable</code> makes the current element available in expressions:</p>
""" + code('xml', C['REPEAT_XML']) + r"""
<p>The case started with the variable <code>items = [phone, charger]</code>. After the claim was assessed, the plan held three instances of the item:</p>
""" + code('text', C['REPEAT_STATE']) + r"""
<p>The two active instances are the tasks "Inspect phone" and "Inspect charger", each with its own <code>item</code> variable. The third, in the <code>available</code> state, is a template waiting for further repetitions. It does not block completion of a stage with <code>autoComplete</code>.</p>
<h4>Repetition with a counter</h4>
<p>A repetition rule can have a condition, which the engine checks every time the item completes. <code>flowable:counterVariable</code> gives access to the number of the current repetition:</p>
""" + code('xml', C['REPEAT_COND']) + r"""
<p>In the test the counter started at 1 and was stored as a local variable of the plan item. The "Contact attempt" task appeared three times, with the counter at 1, 2 and 3, and after the third completion the condition no longer held and the case ended.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>An encoded "less than"</b></div><p>The condition sits inside XML, so the <code>&lt;</code> character must be written as <code>&amp;lt;</code>. Otherwise the file will fail validation at deployment.</p></aside>
"""),
("Variables, timers and events in a case", r"""
<p>A case often has to react to something other than a task finishing: a change in data, or time passing. CMMN has event listeners for this, and Flowable adds a variable listener to the standard.</p>
""" + code('xml', C['LISTENERS']) + r"""
<p>In the test both listeners behaved as we would expect:</p>
<ol>
<li><strong>The variable listener.</strong> Calling <code>setVariable(caseId, "documentsComplete", true)</code> was enough for the event to occur, and the "Documents received" milestone was reached and left the active plan.</li>
<li><strong>The timer listener.</strong> When the case started, a timer job was created, due 48 hours later. After firing it early in the test, the "Chase the customer" task appeared.</li>
</ol>
<h4>A condition evaluated too early</h4>
<p>The most interesting result of this module concerns conditions in sentries. The first version of the payout condition looked like this:</p>
""" + code('xml', C['IFPART_BAD']) + r"""
<p>You would expect the engine to check the <code>approved</code> variable only after the assessment ends. Instead, starting the case itself ended with an exception:</p>
""" + code('java', C['IFPART_ERR']) + r"""
<p>The engine evaluates a sentry's "if" part in every evaluation cycle, even when the "on" part has not happened yet, and a missing variable is an error in Flowable expressions (module 5). A function with a default value helps, or setting the variable when the case starts:</p>
""" + code('xml', C['IFPART_GOOD']) + r"""
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Every sentry condition safe against a missing variable</b></div><p>This error usually does not show up in the first test, because tests start the case with all the variables. It shows up in production, when someone starts the case from another place with a smaller set of data. A simple rule: in CMMN conditions always use <code>vars:getOrDefault</code> or <code>variables:exists</code>.</p></aside>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Events from outside</b></div><p>To react to messages from Kafka, JMS or RabbitMQ, a case uses the Event Registry, just like a process. Module 12 shows how.</p></aside>
"""),
("Reactivating a case", r"""
<p>Closed cases sometimes come back. The customer sends new evidence after the decision, an authority overturns a ruling, an audit finds a mistake. In BPMN a finished process cannot be resumed; you have to start a new one. Flowable, however, lets you reactivate a finished case: the same case, with the same id and the same variables, goes back to work.</p>
<p>Reactivation has to be foreseen in the model. A case without a reactivation listener refuses it:</p>
""" + code('text', C['REACT_ERR']) + r"""
<p>A listener of type <code>reactivate</code> is inactive (<code>unavailable</code>) while the case runs. It comes alive only on reactivation, and its event can start items that make sense only in that situation:</p>
""" + code('xml', C['REACT_XML']) + code('java', C['REACT_JAVA']) + r"""
<p>After reactivation the case was <code>active</code> with the same id, and every variable, including the payout result, was kept. The "Reassess claim" task was created as the model says. But "Assess claim" appeared again too, because by default the engine rebuilds the plan, and items without an entry criterion start afresh, as on the first start. Other items, such as the payout, went back to <code>available</code> and waited for their sentries.</p>
<p>If that is not what you want, the behaviour of individual items is changed by a <code>reactivationRule</code> in their <code>itemControl</code>, and that of the whole plan by the default <code>defaultReactivationRule</code>. Before enabling reactivation in a project it is worth going through the model item by item and deciding what should happen to each one when the case reopens.</p>
"""),
("When CMMN and when BPMN", r"""
<p>After two modules on CMMN it is time for a practical answer to the question asked in every Flowable project. A few questions about the work itself help:</p>
<table>
<thead><tr><th>Question</th><th>Answer pointing to BPMN</th><th>Answer pointing to CMMN</th></tr></thead>
<tbody>
<tr><td>Can you draw the order of the steps?</td><td>Yes, with a few branches</td><td>Only with gateways at every step</td></tr>
<tr><td>Who decides what comes next?</td><td>Rules and data</td><td>The specialist running the case</td></tr>
<tr><td>Do steps come back at any moment?</td><td>Rarely</td><td>Often: a call, a request for a document, a consultation</td></tr>
<tr><td>Can the work return after closing?</td><td>No, a new instance</td><td>Yes, reactivation</td></tr>
<tr><td>How long does it take?</td><td>Seconds to days</td><td>Days to months</td></tr>
</tbody>
</table>
<h4>The arrangement that works most often</h4>
<ol>
<li><strong>A CMMN case on top.</strong> It describes the stages, milestones and actions available to the specialist.</li>
<li><strong>BPMN processes underneath.</strong> Every repeatable part with a fixed order (payout, correspondence, integration with an external system) is a separate process started by a <code>processTask</code>.</li>
<li><strong>Decisions in DMN.</strong> Rules such as the amount threshold for an assessor go into decision tables instead of sentry conditions. That is the subject of module 11.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>CMMN has its price</b></div><p>A case plan is harder to read than a process diagram, because the order follows from sentries rather than arrows. There are fewer tools: bpmn.io has no CMMN editor, and free modelling is offered practically only by Flowable Design in the cloud. Not every team is ready for that learning curve, and for simple cases a process with an ad-hoc sub-process can be enough.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>Where the difference lies</b></div><p>CMMN is one of the strongest arguments for Flowable when choosing an engine. Teams moving from Camunda 7, where CMMN was marginal, usually start with plain BPMN and only over time move into cases the processes that were always full of workarounds. Module 20 has a broader comparison.</p></aside>
"""),
],
quiz=[
("Where in a CMMN file must the process element with externalRef go?", ["Before the case element", "After the case element", "Inside casePlanModel", "The order does not matter"], 1, "The CMMN schema requires this order, and a validation error stops the application from starting."),
("Which variables did the child process started by a processTask get in the test?", ["All case variables", "Only those from flowable:in, that is amount", "None", "Only the business key"], 1, "The mapping is explicit in both directions."),
("What happened to the reminder timer when the case with autoComplete ended?", ["It blocked completion", "It was closed together with the case", "It fired at once", "It moved to the parent process"], 1, "autoComplete does not wait for items in the available state."),
("How many plan item instances were there after assessing a claim with items = [phone, charger]?", ["One", "Two active", "Two active and one available as a template", "Three active"], 2, "The template in the available state waits for further repetitions."),
("Why did the case with the condition ${approved} fail to start?", ["A listener was missing", "The engine evaluated the condition at start, and a missing variable is an error", "The payout process was not deployed", "The condition must be in CDATA"], 1, "The if part is evaluated in every cycle, even before the event of the on part."),
("What does a case need to be reactivated?", ["Nothing, every case can be reactivated", "An event listener of type reactivate in the model", "Administrator rights", "The commercial edition"], 1, "Without it the engine refuses reactivation."),
("What does a reactivated case keep?", ["Nothing, it is a new case", "The same id and all variables", "Only the business key", "Only the task history"], 1, "In the test the id was the same and the variables were kept."),
],
)
