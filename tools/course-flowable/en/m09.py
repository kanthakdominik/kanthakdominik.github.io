import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm09_code.py'))
code = C['code']

M = dict(
n=9, t="CMMN from the ground up", short="CMMN basics", track="CMMN and DMN",
intro="Why cases exist alongside processes, the case plan with stages and plan items, sentries with entry and exit criteria, milestones and the end of a case, and human tasks in a case. One example runs through the whole module, a customer complaint, executed on the CMMN engine of Flowable 8.0.0.",
lessons=[
("Why cases alongside processes", r"""
<p>BPMN describes work whose order we know in advance very well: first check the order, then take the payment, then ship the goods. A lot of work in companies does not look like that. Handling a complaint, settling an insurance claim or processing a loan application depends on what turns up along the way. Sometimes you need to ask for photos, sometimes call in an assessor, sometimes the customer withdraws the case. Trying to draw all those paths in BPMN ends in a diagram full of gateways that nobody understands.</p>
<p>CMMN (Case Management Model and Notation) turns the way of thinking around. Instead of drawing a path, you describe what can happen in a case and under which conditions. The engine watches the conditions, and people decide the rest.</p>
<table>
<thead><tr><th></th><th>BPMN process</th><th>CMMN case</th></tr></thead>
<tbody>
<tr><td>Starting point</td><td>A path from start to end</td><td>A set of possible actions</td></tr>
<tr><td>Who decides the order</td><td>The model</td><td>Conditions in the model, and people</td></tr>
<tr><td>Work the model did not foresee</td><td>Hard, needs more drawing</td><td>Optional items, started by hand</td></tr>
<tr><td>Typical user</td><td>Someone who carries out steps</td><td>A specialist who runs the case</td></tr>
<tr><td>End</td><td>The token reaches an end event</td><td>End conditions met, or a person's decision</td></tr>
</tbody>
</table>
<h4>CMMN in Flowable</h4>
<p>Flowable has had a separate CMMN engine since version 6.2 and develops it on a par with BPMN. This is one of the most important differences from Camunda: Camunda 7 supported CMMN to a limited extent and stopped developing it, and Camunda 8 does not support it at all. The CMMN engine has its own services (<code>CmmnRuntimeService</code>, <code>CmmnTaskService</code>, <code>CmmnHistoryService</code>, <code>CmmnRepositoryService</code>) and tables prefixed <code>ACT_CMMN_</code>, but it keeps tasks, variables and jobs in tables shared with the process engine.</p>
<p>In Spring Boot the CMMN engine comes with the <code>flowable-spring-boot-starter-cmmn</code> starter, or with the full <code>flowable-spring-boot-starter</code>. Models in the <code>cases/</code> folder are deployed automatically at start-up, just like processes in <code>processes/</code>:</p>
""" + code('yaml', C['PROPS']) + r"""
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A case and a process together</b></div><p>The choice does not have to be either-or. Most often a CMMN case runs the whole thing, and repeatable parts, such as sending letters or paying out compensation, are BPMN processes started from the case. Module 10 shows this arrangement.</p></aside>
"""),
("The case plan, stages and plan items", r"""
<p>A CMMN model has three layers. The case plan (<code>casePlanModel</code>) is its top level. Inside it are plan items (<code>planItem</code>), which say what will be used and under which rules. Each plan item points to a definition (<code>definitionRef</code>), which says what it is: a human task, a stage, a milestone or something else.</p>
""" + code('xml', C['SKELETON']) + r"""
<p>Separating the plan item from the definition looks like needless complication, but it makes sense: the same task definition can be used in two places with different rules. The complaint plan in our example looks like this:</p>
""" + code('xml', C['PLAN']) + r"""
<p>The most important kinds of definitions are:</p>
<table>
<thead><tr><th>Element</th><th>What it does</th></tr></thead>
<tbody>
<tr><td><code>humanTask</code></td><td>A task for a person, with the same assignment attributes as in BPMN</td></tr>
<tr><td><code>stage</code></td><td>A stage: a group of items with its own plan and its own conditions</td></tr>
<tr><td><code>milestone</code></td><td>A milestone that marks a state the case has reached and does no work</td></tr>
<tr><td><code>processTask</code>, <code>caseTask</code></td><td>Starting a BPMN process or another case (module 10)</td></tr>
<tr><td><code>decisionTask</code></td><td>Calling a DMN decision (module 11)</td></tr>
<tr><td><code>serviceTask</code></td><td>Java code, as in BPMN (<code>flowable:class</code>, <code>flowable:delegateExpression</code>)</td></tr>
<tr><td><code>userEventListener</code>, <code>timerEventListener</code></td><td>An event triggered by a person or by time passing</td></tr>
</tbody>
</table>
<h4>Plan item states</h4>
<p>In a BPMN process an element either has a token or it does not. In a case every plan item has a state, and states change in response to sentries, people's decisions and other items finishing. This is what the complaint plan looked like right after the start:</p>
""" + code('java', C['START']) + code('text', C['AFTER_START']) + r"""
<table>
<thead><tr><th>State</th><th>Meaning</th><th>In the example</th></tr></thead>
<tbody>
<tr><td><code>available</code></td><td>The item waits for its entry criterion to be met</td><td>The investigation stage, before the review ends</td></tr>
<tr><td><code>enabled</code></td><td>The item may be started, but waits for a person's decision</td><td>Calling the customer</td></tr>
<tr><td><code>active</code></td><td>The item is working: the task exists, the stage has active items</td><td>Reviewing the complaint</td></tr>
<tr><td><code>completed</code>, <code>terminated</code></td><td>Work finished, or interrupted</td><td>History at the end of the case</td></tr>
<tr><td><code>disabled</code></td><td>A person decided the item will not be needed</td><td>Asking for photos when the claim already has them</td></tr>
</tbody>
</table>
"""),
("Sentries: entry and exit criteria", r"""
<p>A sentry is a guard that watches a condition. A plan item with an entry criterion (<code>entryCriterion</code>) waits in the <code>available</code> state until the sentry is satisfied. An exit criterion (<code>exitCriterion</code>) works the other way round: when the sentry is satisfied, the item is interrupted. A sentry has two parts and may have one or both:</p>
<ol>
<li><strong>The "on" part (<code>planItemOnPart</code>)</strong> reacts to an event of another item, for example <code>complete</code> of a task, <code>occur</code> of a milestone or user event, or <code>exit</code> of a stage.</li>
<li><strong>The "if" part (<code>ifPart</code>)</strong> is a condition on the case variables, written as an expression.</li>
</ol>
<p>When a sentry has both parts, the event must happen and the condition must hold at the same time. Our plan has three sentries based on events:</p>
""" + code('xml', C['SENTRIES']) + r"""
<p>The investigation stage also has a sentry with only a condition. An assessor's opinion is needed only for complaints above 1000:</p>
""" + code('xml', C['STAGE']) + r"""
<p>The interesting part is when the engine checks the condition. The complaint started with an amount of 500, so after the review the assessor's opinion waited in the <code>available</code> state. Then the amount changed to 2000:</p>
""" + code('java', C['IFPART']) + r"""
<p>Changing the variable with <code>setVariable</code> was enough for the engine to re-evaluate the sentries and create the "Expert opinion" task. You do not need to call anything by hand: every operation on a case through the API starts an evaluation cycle of all the sentries in that case.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A change in the database that bypasses the API triggers nothing</b></div><p>The evaluation cycle runs only when something happens through the Flowable services. If a condition depends on data in your database and that data changes outside the engine, the sentry will not notice. You then need to copy the relevant value into a case variable, or call <code>cmmnRuntimeService.evaluateCriteria(caseId)</code>.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>The same standard, a different scope</b></div><p>Camunda 7 understands the same CMMN 1.1 elements, but without support in recent Camunda Modeler versions and without development for years. Flowable added its own extensions to CMMN, such as Event Registry events, case reactivation and variable listeners, covered in module 10.</p></aside>
"""),
("Milestones and the end of a case", r"""
<p>A milestone marks that the case has reached some state. It does no work and creates no task. Its value is that other items can react to it, and that history records the moment it was reached. In our plan "Decision made" has an entry criterion on the end of the investigation stage:</p>
""" + code('java', C['MILESTONE']) + r"""
<h4>When a stage ends</h4>
<p>A stage ends when the work in it ends. The question is what that means when a stage contains optional items. This is decided by the <code>autoComplete</code> attribute and the <code>requiredRule</code>. I checked it on two variants of the same model with an amount of 100, so without an assessor, and with the request for photos never started:</p>
<table>
<thead><tr><th></th><th><code>autoComplete="true"</code></th><th>Without <code>autoComplete</code></th></tr></thead>
<tbody>
<tr><td>After the inspection is done</td><td>Stage completed, milestone reached</td><td>Stage still active</td></tr>
<tr><td>What blocks completion</td><td>Only active and required items</td><td>Every item that is not completed or disabled, including those waiting for a sentry</td></tr>
<tr><td>How to complete it by hand</td><td>Not needed</td><td><code>completeStagePlanItemInstance</code></td></tr>
</tbody>
</table>
<p>In the variant without <code>autoComplete</code> even disabling the request for photos was not enough, because the assessor's opinion was still waiting for its sentry. Only an explicit call ended the stage:</p>
""" + code('java', C['COMPLETE_STAGE']) + r"""
<p>The <code>requiredRule</code> turns things around in a stage with <code>autoComplete</code>: an item marked with it must finish before the stage can end, even if nobody has started it yet.</p>
<h4>When a case ends</h4>
<p>The case plan behaves like a stage. After the milestone the complaint was still active, because the call to the customer waited in the <code>enabled</code> state and the "Customer withdrew" event in the <code>available</code> state. The case was ended by the exit criterion on the plan, when someone triggered the withdrawal event. In history the case then has the state <code>terminated</code>, not <code>completed</code>, which lets reports tell cases closed normally from interrupted ones.</p>
""" + code('text', C['HISTORY']) + r"""
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Plan the end of the case</b></div><p>The most common mistake in first CMMN models is cases that never end, because some item was always left available or ready to start. Every plan should have a clear end condition: <code>autoComplete</code> with required items, an exit criterion on a milestone, or a user event "Close the case".</p></aside>
"""),
("Human tasks and people's decisions", r"""
<p>Human tasks in a case go to the same <code>ACT_RU_TASK</code> table as tasks from processes. The scope columns tell them apart: a task from a case has the scope type <code>cmmn</code> and the case id, and the process instance field is empty.</p>
""" + code('java', C['TASKS']) + r"""
<p>Thanks to the shared table, one task inbox can show tasks from processes and from cases together. Everything module 7 said about assignment, candidates, delegation and queries works the same way, only through <code>CmmnTaskService</code>.</p>
<h4>Manual activation</h4>
<p>The <code>manualActivationRule</code> means that an item does not start by itself. When its conditions are met, it moves to the <code>enabled</code> state and waits for a decision. The case screen shows such items as a list of possible actions, and a click starts them through the API:</p>
""" + code('java', C['MANUAL']) + r"""
<p>The task for requesting photos was created only after <code>startPlanItemInstance</code>. Disabling an item with <code>disablePlanItemInstance</code> is also a decision that history will remember.</p>
<h4>Repetition</h4>
<p>The call to the customer has a <code>repetitionRule</code> together with manual activation. In the test, as soon as the first call was completed, another instance of the item appeared in the plan in the <code>enabled</code> state, ready for the next call. Without a repetition rule an item disappears from the plan for good once it has finished.</p>
<h4>User event</h4>
<p>A <code>userEventListener</code> is a button in the model. It creates no task; it only waits for someone to trigger it, and its <code>occur</code> event can start or interrupt other items:</p>
""" + code('java', C['USER_EVENT']) + r"""
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The case screen is yours</b></div><p>Flowable open source has no ready-made case screen. The application builds it from three queries: active tasks (<code>createTaskQuery().caseInstanceId</code>), items in the <code>enabled</code> state as a list of possible actions, and user events in the <code>available</code> state as buttons. Ready-made case screens come only with the commercial platform (module 19).</p></aside>
"""),
],
quiz=[
("When does CMMN fit better than BPMN?", ["When the order of steps is fixed", "When the course of work depends on what turns up along the way and a specialist decides", "When the process has only service tasks", "When high throughput is needed"], 1, "CMMN describes possible actions and conditions instead of a path."),
("What state is an item with a manualActivationRule in when its conditions are met?", ["active", "available", "enabled", "completed"], 2, "enabled means it waits for a person's decision."),
("What happened after the amount variable changed from 500 to 2000 with setVariable?", ["Nothing, evaluateCriteria had to be called", "The engine re-evaluated the sentries and created the Expert opinion task", "The case ended", "An exception was thrown"], 1, "Every operation on a case through the API starts a sentry evaluation."),
("What blocks completion of a stage with autoComplete=\"true\"?", ["Every item in the available state", "Active and required items", "Items in the enabled state", "Nothing, the stage ends at once"], 1, "Optional items that were never started do not block."),
("What state did the case ended by the exit criterion after Customer withdrew have in history?", ["completed", "terminated", "suspended", "closed"], 1, "An exit criterion interrupts the case rather than completing it normally."),
("How do you recognise a task from a case in the ACT_RU_TASK table?", ["By a separate ACT_CMMN_TASK table", "By the scope type cmmn and the case id in the SCOPE_ columns", "By a name prefix", "You cannot"], 1, "Tasks from processes and cases share the table."),
("What did the repetitionRule on the customer call do once the call was completed?", ["Removed the item from the plan", "Created another instance of the item in the enabled state", "Started the call again automatically", "Ended the case"], 1, "Without a repetition rule an item disappears from the plan once it has finished."),
],
)
