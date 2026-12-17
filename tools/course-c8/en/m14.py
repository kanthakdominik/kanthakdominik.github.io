M = dict(
n=14, t="DMN in Camunda 8", short="DMN", track="People, decisions and integrations",
intro="Decisions in tables instead of gateways: building a decision table, hit policies, decision requirements diagrams, calling a decision from a process, and testing.",
lessons=[
("When a decision, and when a gateway", r"""
<p>A process model is a good place for the order of steps and a bad place for rules. When discount logic is buried in the conditions of three gateways in a row, every change of a threshold is a new process version, and nobody outside the team can read the rules at a glance. A <strong>DMN decision table</strong> turns this logic into rows that an analyst can review, and the process only asks the question and follows the answer.</p>
<p>Not every condition is a decision. The gateway "Did the payment succeed?" is flow routing, and a table would only add indirection. Move logic to DMN when it:</p>
<ul>
<li>has more than a few inputs,</li>
<li>changes at a different pace from the process,</li>
<li>has to be read or owned by someone outside the team,</li>
<li>needs an audit trail: "why was this case decided this way?".</li>
</ul>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A table answers a question</b></div><p>A good table has a question as its name: "Which discount?", "Is a second check required?". A table whose output is "next step" is usually a hidden process and should go back to BPMN.</p></aside>
"""),
("Building a table and hit policies", r"""
<p>A table has input columns, output columns and rules. The input cells are FEEL <strong>unary tests</strong>, conditions without a left-hand side, which the input value supplies:</p>
<table>
<thead><tr><th>U</th><th>Customer type</th><th>Order value</th><th>Discount</th><th>Annotation</th></tr></thead>
<tbody>
<tr><td>1</td><td><code>"business"</code></td><td><code>&gt;= 1000</code></td><td><code>0.10</code></td><td>large business</td></tr>
<tr><td>2</td><td><code>"business"</code></td><td><code>&lt; 1000</code></td><td><code>0.05</code></td><td>other business</td></tr>
<tr><td>3</td><td><code>"private"</code></td><td><code>&gt;= 1000</code></td><td><code>0.03</code></td><td>large private</td></tr>
<tr><td>4</td><td><code>-</code></td><td><code>-</code></td><td><code>0</code></td><td>everything else</td></tr>
</tbody>
</table>
<p>The letter in the corner is the <strong>hit policy</strong>. Camunda supports five:</p>
<table>
<thead><tr><th>Policy</th><th>How many rules may match</th><th>Result</th></tr></thead>
<tbody>
<tr><td>Unique (U)</td><td>at most one; overlap is an error</td><td>that rule's outputs</td></tr>
<tr><td>Any (A)</td><td>several, but with the same output</td><td>that output</td></tr>
<tr><td>First (F)</td><td>several, the first one wins</td><td>the first rule's outputs</td></tr>
<tr><td>Rule order (R)</td><td>several</td><td>a list of outputs in table order</td></tr>
<tr><td>Collect (C)</td><td>several</td><td>a list, or the sum, minimum, maximum or count</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>An "everything else" row with Unique</b></div><p>Row 4 with empty cells always matches, so under the Unique policy it would overlap with rows 1–3. In this example only the First policy works, with the default row at the end. With Unique, instead of empty cells you have to write a condition that excludes the other cases, for example <code>not("business", "private")</code>.</p></aside>
"""),
("The decision requirements diagram", r"""
<p>Decisions rarely stand alone. A credit decision depends on a risk class, which depends on a score. A <strong>DRD</strong> (decision requirements diagram) shows such dependencies: rectangles are decisions, and an arrow says that one decision needs the result of another. When the process calls the decision at the top, the engine evaluates the required decisions first.</p>
<table>
<thead><tr><th>DRD element</th><th>Does the engine execute it</th></tr></thead>
<tbody>
<tr><td>decision (table or literal expression)</td><td>yes</td></tr>
<tr><td>requirement between decisions</td><td>yes, the required one is evaluated first</td></tr>
<tr><td>input data</td><td>no, it is documentation</td></tr>
<tr><td>knowledge source (e.g. a regulation)</td><td>no, it is documentation</td></tr>
<tr><td>business knowledge model</td><td>yes, as a FEEL expression called by a decision from the same model</td></tr>
</tbody>
</table>
<p>A literal expression is a decision written as a single FEEL expression instead of a table, for example an instalment calculation. It fits where the logic is a formula rather than a set of cases.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Documentation that pays off</b></div><p>Knowledge sources compute nothing, but a DRD that shows which regulation a rule comes from answers the auditor's question before it is asked.</p></aside>
"""),
("Calling a decision from a process", r"""
<p>A business rule task calls a decision by its id and stores the result in a variable:</p>
<pre><code class="language-xml">&lt;bpmn:businessRuleTask id="Discount" name="Determine discount"&gt;
  &lt;bpmn:extensionElements&gt;
    &lt;zeebe:calledDecision decisionId="discount"
                          resultVariable="discount"
                          bindingType="deployment" /&gt;
  &lt;/bpmn:extensionElements&gt;
&lt;/bpmn:businessRuleTask&gt;
</code></pre>
<p>The shape of the result depends on the table: a single value for one rule with one output, a context for several outputs, a list for Rule order and for Collect without an aggregator. The process must be ready for that shape, so settle it while designing the table.</p>
<p><code>bindingType</code> decides the decision version: <code>latest</code> (the default) lets the business change rules for instances in progress too; <code>deployment</code> keeps the instance on the rules deployed together with the process; <code>versionTag</code> points to a tagged version.</p>
<p>A decision can also be evaluated without a process: <code>POST /v2/decision-definitions/evaluation</code> or <code>newEvaluateDecisionCommand()</code>. This is useful, for example, for validation in a user interface.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>mapDecisionResult</b></div><p>In C7 you had to choose a result mapping (<code>singleEntry</code>, <code>singleResult</code>, <code>collectEntries</code>, <code>resultList</code>). In C8 the result simply has the shape of a FEEL value. Tables written in FEEL usually carry over unchanged, while tables using JUEL have to be rewritten.</p></aside>
"""),
("Testing and maintaining decisions", r"""
<p>A decision table is code, even if an analyst wrote it. The most useful tests have:</p>
<ul>
<li>one case per rule,</li>
<li>cases on the boundaries of ranges: exactly 1000, 999.99,</li>
<li>a case where nothing should match, or where the default row matches.</li>
</ul>
<p>In Camunda 8, decisions are tested through a process with Camunda Process Test, or by evaluating the deployed decision through the API. Evaluated decisions, with the matched rules and inputs, are visible in Operate, which helps a lot when someone asks why a case was decided the way it was.</p>
<table>
<thead><tr><th>Mistake</th><th>Effect</th></tr></thead>
<tbody>
<tr><td>A gap in the table</td><td>an empty result the process does not expect</td></tr>
<tr><td>Overlapping rules under Unique</td><td>an evaluation error and a <code>DECISION_EVALUATION_ERROR</code> incident</td></tr>
<tr><td>A table with dozens of inputs</td><td>nobody can review it; split it with a DRD</td></tr>
<tr><td>The decision is not deployed</td><td>a <code>CALLED_DECISION_ERROR</code> incident</td></tr>
</tbody>
</table>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>The table owner</b></div><p>Tables that lasted for years had one appointed business owner and a change process: proposal, review, tests, deployment. Tables that belonged to "everyone" contained contradictory rules after a year that nobody could explain.</p></aside>
"""),
],
quiz=[
("When is it worth moving logic from gateways to a DMN table?", ["Always, whenever there is a gateway", "When the logic has many inputs, changes at a different pace or has a business owner", "Only when there are more than 100 rules", "Never, DMN is obsolete"], 1, "Simple flow routing stays in the gateway."),
("What does the Unique policy mean?", ["The first matching rule wins", "At most one rule may match; overlap is an error", "All matching rules are returned", "The result is summed"], 1, "Unique turns overlapping rules into an error that is easy to spot."),
("What does Collect with the sum aggregator return?", ["A list of values", "A single number: the sum", "The first value", "A context"], 1, "With an aggregator the table has one output and the result is one number."),
("Which DRD elements does the engine ignore during evaluation?", ["Decisions", "Requirements between decisions", "Input data and knowledge sources", "Literal expressions"], 2, "These are documentation elements."),
("What does bindingType=deployment do on a business rule task?", ["It always takes the latest decision", "It uses the decision deployed together with the process", "It deploys the decision at startup", "It turns off versioning"], 1, "The instance stays on the rules it was deployed with."),
("How do you evaluate a decision without a process through REST?", ["POST /v2/decision-definitions/evaluation", "POST /v2/process-instances", "GET /v2/decisions/run", "You cannot"], 0, "This endpoint evaluates a deployed decision."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm14_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
