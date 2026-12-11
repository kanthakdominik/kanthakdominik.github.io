import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm11_code.py'))
code = C['code']

M = dict(
n=11, t="DMN in Flowable", short="DMN", track="CMMN and DMN",
intro="Decision tables and the language of their cells, hit policies, calling decisions from code, decision services, DMN tasks in processes and cases, testing decisions and execution history. The module also shows where DMN in Flowable differs from what you know from Camunda, because several of these differences give wrong results without any message.",
lessons=[
("The decision table and the language of its cells", r"""
<p>In Spring Boot the DMN engine starts together with the others and deploys <code>.dmn</code> files from the <code>dmn/</code> folder. Flowable accepts the DMN 1.3 namespace and understands decision tables, information requirements between decisions, and decision services. Our example picks a carrier based on the country and the parcel weight:</p>
""" + code('xml', C['TABLE']) + r"""
<h4>The cells are not FEEL</h4>
<p>This is the most important point of the whole module. The DMN specification describes table cells in the FEEL language, and that is how Camunda works. Flowable turns every input cell into a JUEL expression: it prepends the input name and an operator to the text of the cell. The cell <code>&lt; 5</code> in the weight column becomes <code>#{weight &lt; 5}</code>, and the cell <code>"PL"</code> becomes <code>#{country == "PL"}</code>. FEEL constructs that do not fit this pattern do not work:</p>
<table>
<thead><tr><th>Cell</th><th>Result in Flowable 8.0</th></tr></thead>
<tbody>
<tr><td><code>"PL"</code>, <code>&lt; 5</code>, <code>&gt;= 1000</code>, <code>!= "BLOCKED"</code></td><td>Works</td></tr>
<tr><td><code>-</code></td><td>Works: any value</td></tr>
<tr><td><code>${weight &gt;= 5 &amp;&amp; weight &lt;= 30}</code></td><td>Works: a cell starting with <code>${</code> is a whole expression</td></tr>
<tr><td><code>${collection:anyOf(country, '"DE","CZ"')}</code></td><td>Works, as do <code>noneOf</code>, <code>allOf</code> and <code>contains</code></td></tr>
<tr><td><code>[5..30]</code>, <code>"DE","CZ"</code></td><td>Parse error at execution</td></tr>
<tr><td><code>not("BLOCKED")</code></td><td>No error, but the rule never matches</td></tr>
</tbody>
</table>
""" + code('text', C['FEEL_ERR']) + code('xml', C['COLL']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A silent mistake with not()</b></div><p>The cell <code>not("BLOCKED")</code> turns into <code>segment == not("BLOCKED")</code>. JUEL tries to negate a string, compares the result with the segment and always gets false. In the test the discount for a VIP customer came out as 15 instead of 16, with no exception and no warning. A table moved over from Camunda, or written from FEEL examples found online, can therefore run but compute the wrong result.</p></aside>
<p>Output cells work similarly: a literal or a <code>${...}</code> expression. Mind the types. The literal <code>12</code> in a column of type <code>number</code> came back as <code>12.0</code>, but the result of <code>${weight * 3}</code> for 4 kg came back as the integer <code>12</code>. Code that compares results has to be ready for this.</p>
"""),
("Hit policies", r"""
<p>The hit policy says what to do when more than one rule matches. Flowable supports the policies from the specification: <code>UNIQUE</code>, <code>ANY</code>, <code>FIRST</code>, <code>PRIORITY</code>, <code>RULE ORDER</code>, <code>OUTPUT ORDER</code> and <code>COLLECT</code>, the last also with <code>SUM</code>, <code>MIN</code>, <code>MAX</code> and <code>COUNT</code> aggregation. I checked four of them on examples:</p>
""" + code('text', C['RESULTS']) + r"""
<ol>
<li><strong><code>FIRST</code></strong> returns the result of the first matching rule in table order. That is why the "Freight" rule with dashes only sits at the end and catches everything the earlier ones did not.</li>
<li><strong><code>COLLECT</code> with <code>SUM</code></strong> gathers all matching rules and adds up their results. A VIP customer with an order of 1500 got 10 + 5 + 1 = 16 discount points.</li>
<li><strong><code>RULE ORDER</code></strong> returns all matching rows in table order, with no aggregation.</li>
<li><strong><code>UNIQUE</code></strong> requires at most one rule to match. For an amount of 600 both matched, so the result was empty.</li>
</ol>
<h4>A policy violation</h4>
<p>By default (<code>flowable.dmn.strict-mode: true</code>) violating the hit policy is an error. The API call, however, returned an empty list rather than an exception. Only the audit trail showed <code>failed = true</code> and the message <code>HitPolicy UNIQUE violated.</code>. In a process the same situation ends in an exception, as lesson 4 shows.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Which policy to start with</b></div><p>For most tables <code>UNIQUE</code> or <code>FIRST</code> with a default rule at the end is enough. <code>UNIQUE</code> enforces order in the rules and reports overlapping ranges. <code>FIRST</code> is more convenient but hides overlaps, because the higher rule always wins. Keep <code>COLLECT</code> for cases where results really add up, such as risk points or discounts.</p></aside>
"""),
("Calling from code, and decision services", r"""
<p>A decision can be called without a process, straight from code. This is handy in a REST controller that only needs to work out a shipping price, or in tests. <code>DmnDecisionService</code> with a call builder does this:</p>
""" + code('java', C['API']) + r"""
<table>
<thead><tr><th>Method</th><th>Result</th></tr></thead>
<tbody>
<tr><td><code>execute()</code></td><td>A list of rows, each a map of outputs</td></tr>
<tr><td><code>executeWithSingleResult()</code></td><td>One row; an exception when there are more</td></tr>
<tr><td><code>executeDecisionService()</code></td><td>A map: the service's output decision → list of rows</td></tr>
<tr><td><code>executeWithAuditTrail()</code></td><td>The full trail: result, each rule, errors</td></tr>
</tbody>
</table>
<h4>The decision service</h4>
<p>When one decision depends on another, DMN describes this with an information requirement (<code>requiredDecision</code>). A decision service (<code>decisionService</code>) bundles several related decisions into one unit with a clear input and output. In our example credit risk depends on a score, and the score on income:</p>
""" + code('xml', C['SERVICE']) + code('java', C['SERVICE_JAVA']) + r"""
<p>The caller passes only the income and gets the risk. The score is computed inside as an encapsulated decision (<code>encapsulatedDecision</code>) and does not appear in the result. In the repository the service has the type <code>decision_service</code>, and individual tables the type <code>decision_table</code>.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>DecisionService and FEEL</b></div><p>Camunda 7 calls decisions through <code>decisionService.evaluateDecisionByKey</code> and evaluates cells in FEEL (Scala FEEL in recent versions). Tables from Camunda work in Flowable only when they use simple comparisons. Ranges, lists and FEEL functions have to be rewritten as expressions, as module 20 reminds you.</p></aside>
"""),
("Decisions in processes and cases", r"""
<p>In a BPMN process a decision is called by a service task of type <code>dmn</code>:</p>
""" + code('xml', C['BPMN_TASK']) + r"""
<p>The result goes into process variables, but how depends on the number of rows:</p>
""" + code('text', C['BPMN_VARS']) + r"""
<ol>
<li><strong>One row.</strong> Each output becomes a separate variable: <code>carrier</code> and <code>cost</code>.</li>
<li><strong>Several rows.</strong> The whole list goes into one variable named after the decision key, as a JSON array from Jackson 3.</li>
<li><strong>A decision service.</strong> Also through the <code>decisionTableReferenceKey</code> field: in Flowable 8.0 this field is required, and giving it the key of a decision service works. The <code>decisionServiceReferenceKey</code> field without it ended in the exception <code>decisionTableReferenceKey is a required field extension</code>.</li>
</ol>
<p>Code that reads the result has to know which shape to expect. A table that usually returns one row but sometimes two will change the variable's type depending on the data, so DMN tasks work best with policies that guarantee one row, or with aggregation.</p>
<h4>When nothing matches or something fails</h4>
""" + code('text', C['BPMN_ERRORS']) + r"""
<p>In a process both cases end in an exception and a rolled-back transaction, like any technical error from module 8. Without <code>decisionTaskThrowErrorOnNoHits</code> a miss is not an error, and the process moves on without new variables, which usually only shows up at the next gateway.</p>
<h4>A decision in a CMMN case</h4>
""" + code('xml', C['CMMN_TASK']) + r"""
<p>A decision task in a case works the same way: for the Czech Republic and 10 kg the case got the variables <code>carrier = EU courier</code> and <code>cost = 30</code>. The <code>decision</code> element with <code>externalRef</code> comes after the <code>case</code> element, like <code>process</code> in module 10.</p>
"""),
("Testing decisions", r"""
<p>Decision tables look harmless, but they are business logic like any other, and mistakes in them cost money. This module has already shown three ways a table can go wrong without an exception: unsupported FEEL syntax, a hit policy violation, and a missing input variable. In all three <code>execute()</code> returns an empty list, as if no rule had matched.</p>
<p>A missing variable looks the same in the audit trail as other errors:</p>
""" + code('java', C['AUDIT']) + r"""
<p>That is why decision tests should always use <code>executeWithAuditTrail()</code> and check <code>isFailed()</code> before checking the result. A JUnit 5 parameterised test lets you write a table of cases next to the table of rules:</p>
""" + code('java', C['TEST']) + r"""
<p>This test passes against our table on Flowable 8.0. Well chosen cases cover every rule at least once and every range boundary from both sides: 5 kg is already a courier, and 30 kg is still a courier.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>The analyst writes the cases, the developer the test</b></div><p>Decision tables are often changed by someone from the business. An arrangement that works well is for the same person to add a row to a CSV file of test cases, with the parameterised test reading that file through <code>@CsvFileSource</code>. A rule change without a new case shows up straight away in review, and a change that breaks an old case stops the build.</p></aside>
"""),
("Decision history", r"""
<p>Every decision execution is stored in the <code>ACT_DMN_HI_DECISION_EXECUTION</code> table together with a full trail in JSON: the inputs, the result of each rule and the final result. When a process called the decision, the entry carries the instance and activity ids, so it is easy to find out why a given order got a given carrier:</p>
""" + code('java', C['HISTORY']) + r"""
<p>The trail of one decision with two input columns and four rules took 944 bytes in the test. With millions of decisions a day this table grows fast. History can be switched off for a single call or for the whole engine:</p>
""" + code('java', C['NO_HISTORY']) + code('yaml', C['NO_HISTORY_YAML']) + r"""
<p>A call with <code>disableHistory()</code> added no history entry in the test.</p>
<table>
<thead><tr><th>Situation</th><th>Decision history</th></tr></thead>
<tbody>
<tr><td>Decisions that affect a customer: price, approval, refusal</td><td>On, because you must be able to explain the result</td></tr>
<tr><td>Technical decisions called very often, such as routing</td><td>Off per call</td></tr>
<tr><td>A performance test environment</td><td>Off globally</td></tr>
</tbody>
</table>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Cleaning up history</b></div><p>DMN history follows the same clean-up principles as process history, which module 16 covers. If the trail is needed longer than the engine data, it is better to copy the relevant fields into your own audit table than to keep the whole Flowable history for years.</p></aside>
"""),
],
quiz=[
("How does Flowable interpret the input cell \"< 5\" in the weight column?", ["As a FEEL unary test", "As the JUEL expression #{weight < 5}", "As a Groovy script", "As an SQL query"], 1, "Flowable prepends the input name and operator to the text of the cell."),
("What happens to the cell [5..30] in Flowable 8.0?", ["It works as a range", "A parse error at execution", "It is ignored", "It turns into >= 5"], 1, "FEEL ranges are not supported; use ${weight >= 5 && weight <= 30} instead."),
("Why is a rule with not(\"BLOCKED\") dangerous?", ["It throws an exception at deployment", "It never matches and reports no error", "It always matches", "It only works in COLLECT"], 1, "In the test the discount came out as 15 instead of 16 with no message."),
("What did execute() return when the UNIQUE policy was violated?", ["An exception", "The first matching row", "An empty list, with the error visible only in the audit trail", "Both rows"], 2, "Decision tests should check isFailed() in the audit trail."),
("Where does the result of a DMN task go when the decision returns two rows?", ["Into two variables per output", "Into one variable named after the decision key, as a JSON array", "Nowhere, it is an error", "Into a result variable"], 1, "One row gives separate variables, several rows one list."),
("Which DMN task field was required in Flowable 8.0 even for a decision service?", ["decisionServiceReferenceKey", "decisionTableReferenceKey", "decisionRef", "decisionKey"], 1, "A decision service key given in decisionTableReferenceKey works."),
("How do you switch off history for a single decision call from code?", ["flowable.dmn.history-enabled=false", "disableHistory() on the call builder", "Delete the row after execution", "You cannot"], 1, "The global setting switches history off for the whole engine."),
],
)
