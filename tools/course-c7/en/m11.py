M = dict(
n=11, t="DMN, decisions and CMMN", short="DMN and CMMN", track="Foundation + Java Developer",
intro="The DMN engine in C7: decision tables, hit policies, FEEL vs JUEL, the business rule task and result mapping, DRD, decision history. Finally, a short word on CMMN.",
lessons=[
("The DMN engine and decision tables", r"""
<p>C7 contains a <strong>DMN 1.3 engine</strong> (<code>camunda-engine-dmn</code>), which works both integrated with the process engine and on its own (a library without a database).</p>
<pre><code class="language-text">Decision: &quot;Discount&quot;  (hit policy: FIRST)
┌─────────────────┬──────────────┬──────────────┐
│ Customer type   │ Amount       │ Discount (%) │
│ (customerType)  │ (amount)     │ (discount)   │
├─────────────────┼──────────────┼──────────────┤
│ &quot;VIP&quot;           │ -            │ 15           │
│ &quot;STANDARD&quot;      │ &gt;= 1000      │ 5            │
│ -               │ -            │ 0            │
└─────────────────┴──────────────┴──────────────┘
</code></pre>
<p>Parts of a table: <strong>inputs</strong> (an input expression, e.g. <code>customerType</code> or <code>order.amount</code>), <strong>outputs</strong> (the result name), <strong>rules</strong> (unary tests in the input cells, expressions in the output cells), and optionally annotations.</p>
<p><strong>Hit policies:</strong></p>
<table>
<thead>
<tr>
<th>Policy</th>
<th>Behaviour</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>UNIQUE</code> (the default)</td>
<td>exactly one rule may match; more → error</td>
</tr>
<tr>
<td><code>FIRST</code></td>
<td>the first match in order</td>
</tr>
<tr>
<td><code>ANY</code></td>
<td>several may match, but they must have the same result</td>
</tr>
<tr>
<td><code>PRIORITY</code></td>
<td>choice by the priority of the output value (a list of allowed values)</td>
</tr>
<tr>
<td><code>COLLECT</code></td>
<td>all matches; optionally aggregated with <code>SUM</code>, <code>MIN</code>, <code>MAX</code>, <code>COUNT</code></td>
</tr>
<tr>
<td><code>RULE ORDER</code></td>
<td>all matches, in rule order</td>
</tr>
<tr>
<td><code>OUTPUT ORDER</code></td>
<td>all matches, sorted by output priority</td>
</tr>
</tbody>
</table>
<p>A <strong>DRD</strong> (Decision Requirements Diagram) is several decisions that depend on each other (<code>requiredDecision</code>): the result of decision A is an input of decision B. The engine evaluates dependencies automatically. Besides tables there are also <strong>literal expressions</strong> (a single FEEL expression).</p>
"""),
("FEEL, JUEL and types", r"""
<p>Expressions in DMN in C7:</p>
<ul>
<li>Since <strong>7.13</strong> the default language is <strong>FEEL</strong> in the <strong>feel-scala</strong> implementation (the same as in C8), for input expressions, unary tests and outputs.</li>
<li>Before that: inputs/outputs in JUEL, and unary tests in a simplified FEEL ("legacy FEEL", simple comparisons only). Old tables may explicitly have <code>expressionLanguage="juel"</code>.</li>
<li>You can also use JavaScript/Groovy in expressions (rare).</li>
</ul>
<p>Examples of unary tests (FEEL): <code>"VIP"</code>, <code>"A","B"</code>, <code>not("X")</code>, <code>&gt;= 1000</code>, <code>[100..500]</code>, <code>-</code> (any value), <code>date("2026-01-01")</code>.</p>
<p>Types (typeRef): <code>string</code>, <code>boolean</code>, <code>integer</code>, <code>long</code>, <code>double</code>, <code>date</code>. The DMN engine performs conversions, and wrong types (e.g. the string "1000" vs a number) are a common reason why "the rule does not match".</p>
"""),
("The business rule task and result mapping", r"""
<pre><code class="language-xml">&lt;bpmn:businessRuleTask id=&quot;DetermineDiscount&quot;
     camunda:decisionRef=&quot;discount&quot;
     camunda:decisionRefBinding=&quot;latest&quot;
     camunda:mapDecisionResult=&quot;singleEntry&quot;
     camunda:resultVariable=&quot;discount&quot;/&gt;
</code></pre>
<p>A decision's result is a list of matched rules (<code>DmnDecisionResult</code>), each with a map of outputs. <strong><code>mapDecisionResult</code></strong> determines how it is stored in the variable:</p>
<table>
<thead>
<tr>
<th>Value</th>
<th>Result in <code>resultVariable</code></th>
<th>When</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>singleEntry</code></td>
<td>a single value (e.g. <code>15</code>)</td>
<td>one rule, one output</td>
</tr>
<tr>
<td><code>singleResult</code> (the default)</td>
<td>a map <code>{discount: 15, reason: "VIP"}</code></td>
<td>one rule, many outputs</td>
</tr>
<tr>
<td><code>collectEntries</code></td>
<td>a list of values <code>[15, 5]</code></td>
<td>many rules, one output</td>
</tr>
<tr>
<td><code>resultList</code></td>
<td>a list of maps</td>
<td>many rules, many outputs</td>
</tr>
</tbody>
</table>
<p>A mismatch (e.g. <code>singleEntry</code> while 2 rules match) → an exception at execution.</p>
<p>Evaluating from code:</p>
<pre><code class="language-java">DmnDecisionTableResult result = decisionService
    .evaluateDecisionTableByKey(&quot;discount&quot;)
    .variables(Variables.createVariables().putValue(&quot;customerType&quot;, &quot;VIP&quot;).putValue(&quot;amount&quot;, 300))
    .evaluate();
Integer discount = result.getSingleEntry();
</code></pre>
<p>REST: <code>POST /engine-rest/decision-definition/key/discount/evaluate</code>.</p>
<p>Decisions are versioned like processes (<code>decisionRefBinding</code>: latest, deployment, version, versionTag).</p>
"""),
("Decision history", r"""
<p>Every evaluation (with a suitable history level) stores a <strong>historic decision instance</strong> (<code>ACT_HI_DECINST</code>, <code>ACT_HI_DEC_IN</code>, <code>ACT_HI_DEC_OUT</code>): the inputs, the matched rules, the outputs. Cockpit shows this on the table ("which rule fired"), which is invaluable for complaints of the "why was the customer refused" kind. Decisions have their own <code>historyTimeToLive</code>.</p>
<p>Outside the process engine, the DMN engine was also used standalone (e.g. in a service without processes): <code>DmnEngineConfiguration.createDefaultDmnEngineConfiguration().buildEngine()</code>.</p>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>DMN is very similar (the same FEEL library, DRD, hit policies). The differences: the business rule task uses <code>zeebe:calledDecision decisionId resultVariable</code>, and the result is always a single variable (its structure depends on the hit policy and the number of outputs), with no <code>mapDecisionResult</code>. DMN tables usually move to C8 without major changes, apart from JUEL expressions.</p></aside>
"""),
("CMMN in brief", r"""
<p>C7 supports <strong>CMMN 1.1</strong> (Case Management Model and Notation), for modelling unstructured work: a <em>case</em> with tasks that may (but need not) be done, <strong>sentries</strong> (activation conditions), <strong>milestones</strong> and stages. API: <code>CaseService</code>, tables <code>ACT_RU_CASE_*</code>.</p>
<p>In practice it is a niche: few production projects and weak tool support (the Modeler dropped it in newer versions). For years Camunda recommended BPMN with event subprocesses/non-interrupting events instead. <strong>C8 has no CMMN</strong>; its role has been partly taken over by the <strong>ad-hoc subprocess</strong>.</p>
"""),
],
quiz=[
("A table has hit policy UNIQUE and two rules match the input data. What happens?", ["The first one is used", "The results are summed", "The evaluation ends with an error", "The rule with the highest priority is used"], 2, "UNIQUE requires exactly one matching rule (or none). Overlapping rules are a model error."),
("A business rule task has mapDecisionResult=\"singleEntry\". When does this work correctly?", ["When at most one rule matches and the table has one output", "When many rules with one output match", "When the table has many outputs", "Always"], 0, "singleEntry returns a single value. For many outputs use singleResult; for many rules, collectEntries or resultList."),
("Since which version has FEEL (feel-scala) been the default DMN expression language in C7?", ["7.0", "7.9", "7.13", "7.20"], 2, "7.13 introduced feel-scala as the default FEEL implementation, the same one as in C8."),
("How does CMMN from C7 relate to C8?", ["C8 supports CMMN 1.1", "C8 does not support CMMN; the BPMN ad-hoc subprocess partly replaces it", "CMMN is automatically converted to BPMN", "C8 supports CMMN in Optimize"], 1, "CMMN does not exist in C8. CMMN models have to be redesigned during migration."),
("Where do you check which DMN rule fired for a specific instance?", ["In the application logs", "In the decision history (ACT_HI_DECINST and related tables), shown in Cockpit's decision view", "In ACT_RU_VARIABLE", "You cannot"], 1, "Historic decision instances store the inputs, matched rules and outputs of every evaluation."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm11_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
