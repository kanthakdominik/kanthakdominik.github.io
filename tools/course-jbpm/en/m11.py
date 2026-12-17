import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm11_code.py'))
code = C['code']

M = dict(
n=11, t="DMN in the process", short="DMN in the process", track="Rules and decisions",
intro="A discount that depends on the customer tier and the amount is a typical decision that should not be buried in the gateways of a process. In Apache KIE a DMN model sits next to the BPMN files in the application resources, and the code generator turns it into its own REST endpoint and lets a business rule task call it. In this module we write a small model with a decision table and a FEEL expression, query it directly, and then plug it into a quote process. We also check how the engine reacts to missing data, a wrong type and two matching rules, because that is where a few surprises hide.",
lessons=[
("The DMN model and its endpoint", r"""
<p>The decision engine comes with the process engine when you use the artifact that includes Drools instead of <code>jbpm-quarkus</code>. The version comes from the <code>kogito-bom</code> set up in module 3:</p>
""" + code('xml', C['POM']) + r"""
<p>The model goes next to the process. A <code>.dmn</code> file is plain XML in the OMG standard, so you can draw it in any DMN editor or write it by hand, as here:</p>
""" + code('text', C['TREE_EN']) + r"""
""" + code('xml', C['DMN']) + r"""
<p>The model has two inputs and two decisions. <em>Discount</em> is a decision table, and <em>Needs approval</em> is a single FEEL expression that uses the result of the first decision and the amount. The <code>informationRequirement</code> elements tell the engine in which order to evaluate.</p>
<p>At build time the generator created a REST resource named after the model, not after the file. The service started in 1.9 seconds:</p>
""" + code('text', C['ENDPOINTS_EN']) + r"""
""" + code('text', C['EVAL']) + r"""
<p>The short answer is the whole DMN context: the inputs and the decision results under their names, including the one with a space. When you need to know what happened inside, call the <code>dmnresult</code> variant:</p>
""" + code('text', C['RESULT']) + r"""
<table>
<thead><tr><th>Field</th><th>What it holds</th></tr></thead>
<tbody>
<tr><td><code>dmnContext</code></td><td>The same as the short answer</td></tr>
<tr><td><code>messages</code></td><td>All messages from evaluating the model, with level and type</td></tr>
<tr><td><code>decisionResults</code></td><td>Each decision separately: result, its own messages and <code>evaluationStatus</code> (<code>SUCCEEDED</code>, <code>SKIPPED</code>, <code>FAILED</code>)</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>The same standard, a different way to deploy</b></div><p>Camunda 7 and 8 read the same DMN format and the same FEEL language, so the model from this lesson moves across without changes to its content. Deployment differs: in Camunda 8 the model goes to the cluster and is called by <code>decisionId</code>, while in Apache KIE it becomes part of the service code and gets its own endpoint at build time.</p></aside>
"""),
("The decision table and the hit policy", r"""
<p>The <em>Discount</em> table has the <code>FIRST</code> policy: rules are read from the top and the first match wins. That is why a gold customer with an amount of 1200 gets 0.15, even though the second rule matches too.</p>
<table>
<thead><tr><th>#</th><th>Tier</th><th>Amount</th><th>Discount</th></tr></thead>
<tbody>
<tr><td>1</td><td><code>"gold"</code></td><td><code>&gt;= 1000</code></td><td>0.15</td></tr>
<tr><td>2</td><td><code>"gold"</code></td><td><code>-</code></td><td>0.10</td></tr>
<tr><td>3</td><td><code>"silver"</code></td><td><code>&gt;= 1000</code></td><td>0.05</td></tr>
<tr><td>4</td><td><code>-</code></td><td><code>-</code></td><td>0</td></tr>
</tbody>
</table>
<p>The last rule catches everything else, so an unknown tier simply gets zero. The <em>Needs approval</em> expression still asks for approval, because the amount is above 5000:</p>
""" + code('text', C['PLATINUM']) + r"""
<p>To see what other policies do, I added a second model with the same rules minus the last one and the <code>UNIQUE</code> policy, which assumes that exactly one rule matches:</p>
""" + code('text', C['UNIQUE_EN']) + r"""
<ol>
<li><strong>Overlapping rules are an error, not a choice.</strong> With <code>UNIQUE</code> the engine does not guess which rule to take: it answers 500, the decision is <code>FAILED</code>, and the one depending on it is <code>SKIPPED</code>. The message names the rules that overlapped.</li>
<li><strong>No match is not an error.</strong> The <code>bronze</code> customer got <code>null</code> with status 200 and only a warning in <code>messages</code>. The short <code>POST /Pricing</code> answer does not show that warning at all.</li>
<li><strong>Null spreads.</strong> <code>null &gt; 0.1 or 10 &gt; 5000</code> is <code>null</code> in FEEL, not <code>false</code>, so the second decision returned an empty value too. FEEL uses three-valued logic.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Always a default rule or a default value</b></div><p>A table whose result goes into a process should end with a rule of dashes only, or have a default output value. Otherwise a case nobody thought of comes back as <code>null</code> with status 200, and the process has to guess what that means.</p></aside>
"""),
("When the input data is wrong", r"""
<p>The two most common data problems are a missing field and a field of the wrong type. The engine treats them very differently. A missing amount ends in an error (output shortened to the most important fields):</p>
""" + code('text', C['MISSING']) + r"""
<p>Both decisions are <code>SKIPPED</code>, and the <code>REQ_NOT_FOUND</code> messages say exactly which dependency was missing. The answer has status 500, although it is a client error and not a server error. Text in place of a number looks completely different:</p>
""" + code('text', C['WRONG']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Trap</span><b>A wrong type disappears silently</b></div><p>The string <code>"lots"</code> turned into <code>Amount: null</code>, and the evaluation passed with status 200 and no message at all. The table matched rule 2, which has a dash in the amount column, and returned a discount of 0.10. The <em>Needs approval</em> expression returned <code>null</code>. Starting the service with <code>-Dorg.kie.dmn.runtime.typecheck=true</code> changed nothing here.</p></div>
<table>
<thead><tr><th>Situation</th><th>Status</th><th>What you see</th></tr></thead>
<tbody>
<tr><td>Required input missing</td><td>500</td><td><code>REQ_NOT_FOUND</code>, decisions <code>SKIPPED</code></td></tr>
<tr><td>Input of the wrong type</td><td>200</td><td>Input replaced with <code>null</code>, no message</td></tr>
<tr><td>Several rules with <code>UNIQUE</code></td><td>500</td><td><code>FEEL_EVALUATION_ERROR</code>, decision <code>FAILED</code></td></tr>
<tr><td>No rule matches</td><td>200</td><td><code>null</code> and a warning only in <code>dmnresult</code></td></tr>
</tbody>
</table>
<p>The conclusion is simple: check the data before it reaches the model. In a process the variable type does that. The <code>amount</code> variable is a <code>BigDecimal</code>, so a string would be rejected when the instance is created, and the DMN model always gets a number or nothing.</p>
"""),
("The business rule task in the process", r"""
<p>The quote process has two input variables, <code>tier</code> and <code>amount</code>, a rule task <em>Price</em> and a gateway that sends expensive orders to a manager. The rule task points at the DMN model through the implementation <code>http://www.jboss.org/drools/dmn</code> and two inputs with fixed names:</p>
""" + code('xml', C['BPMN_EN']) + r"""
<ol>
<li><strong><code>namespace</code> and <code>model</code></strong> are the namespace and the name from the model's <code>definitions</code> element, given as constants. An optional <code>decision</code> input limits evaluation to one decision; I leave it out here, so all decisions are evaluated.</li>
<li><strong>The other inputs</strong> carry the names of the model's <code>inputData</code> elements, <code>Tier</code> and <code>Amount</code>. Process variables can have other names, since the mapping connects them.</li>
<li><strong>The outputs</strong> carry the decision names. <code>Needs approval</code> with a space worked without any tricks.</li>
</ol>
<p>The gateway then checks the result with a plain Java condition. The <code>null</code> check is not decoration: the previous lesson showed that a decision can return an empty value.</p>
""" + code('xml', C['COND']) + r"""
""" + code('text', C['PROC_RUN']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>decisionRef instead of a namespace</b></div><p>In Camunda 7 the rule task has <code>camunda:decisionRef</code> with the decision key and <code>camunda:resultVariable</code> with a result mapping such as <code>singleEntry</code>. In Camunda 8 the <code>zeebe:calledDecision</code> element has <code>decisionId</code> and <code>resultVariable</code>. In both the result lands in one variable, while in Apache KIE each decision has its own output that you map to a process variable of your choice.</p></aside>
"""),
("A decision error in the process", r"""
<p>The last experiment joins the two previous ones: the process gets an order without an amount, so the DMN model lacks a required input.</p>
""" + code('text', C['PROC_ERR']) + r"""
<p>The answer to the start request names node <code>r</code>, the rule task, and passes the DMN messages in the exception text. The instance stays on the list in the error state, but the management endpoint attributes the error to node <code>start</code>. It is the same effect as in module 9: the error happened in the very request that created the instance, so the engine never recorded that the token had moved on.</p>
<p>The missing amount can be added, and then you can try again:</p>
""" + code('text', C['PROC_FIX']) + r"""
<ol>
<li><strong><code>PATCH</code> works on an instance in error.</strong> The variable was stored, even though the answer shows only the output variables.</li>
<li><strong><code>retrigger</code> is out.</strong> The engine tries to retry the start node and refuses with status 400.</li>
<li><strong><code>skip</code> runs everything again.</strong> This time with an amount of 1200, so the decision gave a 0.15 discount and the manager route. That is enough here, because there are no steps with side effects before the rule task. In module 9 the same operation booked the trip a second time.</li>
</ol>
<div class="call warn"><div class="call-h"><span class="tag">Note</span><b>An instance in error stays only in memory</b></div><p>This was without a persistence add-on. In module 9, with JDBC persistence, the same request rolled back the transaction and there was no instance at all. A client that got a 500 should treat the order as not accepted in both cases.</p></div>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>A decision should not be able to break the process</b></div><p>Protect required fields with the variable type and validation at the start, and keep a default rule in the table. Then the rule task always returns a result, and the gateway after it has only two ways to choose from, instead of a third one in the form of an instance in error.</p></aside>
"""),
],
quiz=[
("Which address did the generated endpoint get for the model named Pricing in pricing.dmn?", ["/pricing.dmn", "/Pricing", "/dmn/pricing", "/decisions"], 1, "The resource is named after the model, and /Pricing.dmn returns 404."),
("How does POST /Pricing/dmnresult differ from POST /Pricing?", ["Not at all", "It also returns messages and the status of each decision", "It returns the model XML", "It only works from a process"], 1, "It has messages and decisionResults with evaluationStatus."),
("What did the model return with the UNIQUE policy when rules 1 and 2 matched?", ["The result of rule 1", "The result of rule 2", "A 500 error naming both rules", "null with status 200"], 2, "The decision became FAILED and the dependent one SKIPPED."),
("What happened when a string came in place of the number Amount?", ["A 400 error", "A 500 error with REQ_NOT_FOUND", "Amount became null, status 200, no message", "The string was converted"], 2, "Type checking did not help, so the data must be checked earlier."),
("What is null > 0.1 or false in FEEL?", ["false", "true", "null", "An error"], 2, "FEEL uses three-valued logic."),
("How does a business rule task point at a DMN model?", ["With a decisionRef attribute", "With namespace and model inputs taken from definitions", "By file name", "By the endpoint URL"], 1, "The implementation is http://www.jboss.org/drools/dmn."),
("What let the instance finish after the error with the missing amount?", ["retrigger", "PATCH the amount, then skip", "Another POST", "Nothing, it had to be deleted"], 1, "retrigger refused with 400, because the error was attributed to the start node."),
],
)
