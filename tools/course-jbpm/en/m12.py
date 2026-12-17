import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm12_code.py'))
code = C['code']

M = dict(
n=12, t="Drools rules", short="Drools rules", track="Rules and decisions",
intro="A DMN table is enough as long as a decision is one table or a few simple expressions. When the result comes from many independent rules that add points, mark objects and trigger further rules, it is easier to reach for Drools, the rule engine jBPM grew out of. In Apache KIE rules are wrapped in rule units, and the generator turns their queries into REST endpoints. In this module we build an order risk check, run it from REST, from a process and from our own code, and see how one badly written rule can spin for 26 seconds.",
lessons=[
("The rule unit and the DRL file", r"""
<p>The rule engine comes in the same artifact as DMN in module 11, so the pom does not change:</p>
""" + code('xml', C['POM']) + r"""
<p>The rules will work on a plain order class. The last two fields are filled in by rules:</p>
""" + code('java', C['ORDER_EN']) + r"""
<p>A rule unit is a class that says what data the rules work on. Each <code>DataStore</code> field is a source of facts, and a plain field, here <code>highScore</code>, becomes a parameter the rules can use in their conditions:</p>
""" + code('java', C['UNIT']) + r"""
<p>The DRL file declares which unit it belongs to and holds the rules. Each has a <code>when</code> part with a condition and a <code>then</code> part with an action:</p>
""" + code('text', C['RULES']) + r"""
<ol>
<li><strong><code>/orders[ ... ]</code> is an OOPath.</strong> It names a data source from the unit and filters its elements. The rule fires separately for every order that meets the condition.</li>
<li><strong><code>modify</code> tells the engine that a fact has changed.</strong> The engine re-checks the rules whose conditions may depend on that change. That is why the <em>High risk</em> and <em>Low risk</em> rules see the points added by the first three rules.</li>
<li><strong>The order in the file does not matter.</strong> Rules are not a list of steps but a set of conditions. Which one fires first is decided by the engine, not by the position in the file.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>DMN only</b></div><p>Camunda 7 and 8 have only a DMN engine built in. Anyone who needed Drools-style rules called them from a delegate or a worker as an ordinary library. In Apache KIE the rule engine is part of the same service as the processes, and a business rule task can run a unit without glue code.</p></aside>
"""),
("Queries as REST endpoints", r"""
<p>You read the result of the rules with queries. I added two to the same DRL file:</p>
""" + code('text', C['QUERIES']) + r"""
<p>At build time the generator made a separate endpoint from each query, named after the query in kebab case. The service started in under a second:</p>
""" + code('text', C['GENERATED_EN']) + r"""
<p>The request body is the unit's fields: the <code>orders</code> array and, optionally, <code>highScore</code>. Each request creates a new unit, inserts the facts, fires all rules and only then runs the query:</p>
""" + code('text', C['QUERY_RUN_EN']) + r"""
<table>
<thead><tr><th>Order</th><th>Rules that added points</th><th>Result</th></tr></thead>
<tbody>
<tr><td>A: 1500, PL, new customer</td><td><em>Large amount</em> (40), <em>New customer</em> (30)</td><td>70, high</td></tr>
<tr><td>B: 200, PL</td><td>none</td><td>0, low</td></tr>
<tr><td>C: 50, XX, new customer</td><td><em>New customer</em> (30), <em>Risky country</em> (50)</td><td>80, high</td></tr>
</tbody>
</table>
<p>The last call raised the threshold to 90, so no order was rated <code>high</code>. A unit parameter therefore works like a setting the client can change with every request. Note also that the order of the <code>all-orders</code> results does not follow the order in the request: a query returns a set, not a list.</p>
<div class="call warn"><div class="call-h"><span class="tag">Note</span><b>The generated endpoint accepts any threshold</b></div><p>The <code>highScore</code> field is an ordinary unit field, so every client of the endpoint can override it. If the threshold is a business decision and not a client parameter, keep it in the rule, or call the unit from your own code as in the last lesson.</p></div>
"""),
("Rule chaining and loops", r"""
<p>The <em>Large amount</em> rule changes the points, and <code>modify</code> tells the engine to check the rules again. You might expect the same rule to fire again, since the amount is still above 1000. It did not, because Drools tracks by default which fields of an object an action changed. It re-checks only the conditions on those fields, and this rule's condition is about the amount only.</p>
<p>It is enough, though, to add a field that the rule itself changes to the condition:</p>
""" + code('text', C['LOOP1_EN']) + r"""
""" + code('text', C['LOOP1_RUN']) + r"""
<p>Instead of 70 points the order got 150. After each addition of 40 points the condition <code>score &lt; 100</code> was checked again, and as long as it held, the rule fired once more. The loop stopped by itself only after passing 100. It is worse when the condition never stops being true:</p>
""" + code('text', C['LOOP2_RUN_EN']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Trap</span><b>An endless loop ends only with an overflow</b></div><p>With the condition <code>score &gt;= 0</code> the rule kept adding points until the <code>int</code> went past its range and turned negative. It took 26 seconds, and one CPU core was busy the whole time. The health check answered <code>UP</code> and other requests were served normally, so from the outside the problem looked like a slow endpoint. The answer came with status 200 and -2147483586 points.</p></div>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>A rule should not change what it checks</b></div><p>If a rule has to change a field from its own condition, add a condition that stops holding after the change, such as an "already counted" flag. With every new rule, ask whether its action can make its condition true again.</p></aside>
"""),
("Rules run from a process", r"""
<p>The <code>risk</code> process has an <code>order</code> variable, a rule task <em>Score order</em> and a gateway that sends high-risk orders to a manual review. The rule task names the unit in the <code>drools:ruleFlowGroup</code> attribute with the <code>unit:</code> prefix:</p>
""" + code('xml', C['BPMN']) + r"""
<ol>
<li><strong>The input name is the name of the data source in the unit.</strong> The input is called <code>orders</code>, like the <code>DataStore</code> field. The object from the process variable goes into that source as a fact.</li>
<li><strong>The task has no outputs.</strong> The rules change the object in place, and the process variable points to the same object, so after the task it already has the points and the rating.</li>
<li><strong>Each run of the task is a new unit.</strong> The second order got 0 points, not points added to the previous one. Process instances do not share facts.</li>
</ol>
""" + code('text', C['PROC_RUN']) + r"""
<p>The <code>order</code> variable has no <code>input</code> tag here, so the answer shows it together with the rules' result. A mistake in the input name is caught at build time. This is the error when the input is called <code>order</code> instead of <code>orders</code>:</p>
""" + code('text', C['PROC_ERR']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>A build error instead of a deployment surprise</b></div><p>In Camunda a wrong decision name in a rule task shows up only when an instance reaches that task, and ends in an error or an incident. Here the process and the rules are compiled together, so a name mismatch stops the build before anything reaches a server.</p></aside>
"""),
("Rules from your own code", r"""
<p>You can also run a unit from any bean. Inject the <code>RuleUnit</code> for your data class, create an instance with facts, fire the rules and query the result:</p>
""" + code('java', C['JAVA']) + r"""
""" + code('text', C['JAVA_RUN']) + r"""
<p>The <code>fire()</code> method returns the number of rules fired. For order A the three point rules and <em>High risk</em> fired, for B only <em>Low risk</em>. The instance is closed by try-with-resources, because each one holds its own fact memory.</p>
<table>
<thead><tr><th>How to run it</th><th>When it fits</th></tr></thead>
<tbody>
<tr><td>Generated query endpoint</td><td>Another service needs the rules' result and can send all facts in one request</td></tr>
<tr><td>Rule task in a process</td><td>The result decides the process path, and the facts are in instance variables</td></tr>
<tr><td>Your own code with <code>RuleUnit</code></td><td>You need control: fixed parameters, the number of firings, several queries, your own response format</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>DMN for decisions, DRL for inference</b></div><p>If a decision can be shown to an analyst as a table, choose DMN: it is a standard, it has editors, and Camunda, Flowable and Apache KIE all read it. Reach for DRL when rules build on each other, change facts and trigger further rules, that is where a table would need dozens of columns.</p></aside>
"""),
],
quiz=[
("What is a DataStore field in a rule unit?", ["A database table", "A source of facts that OOPath expressions walk", "A query result", "A Kafka queue"], 1, "Rules write /orders[...] and filter its elements."),
("Which endpoint was generated from the HighRisk query?", ["GET /queries/HighRisk", "POST /high-risk and POST /high-risk/first", "POST /RiskUnit", "None, you write it yourself"], 1, "The query name in kebab case."),
("Why did the Large amount rule not fire again after the points changed?", ["It has no-loop", "Drools re-checks only conditions on the changed fields", "Rules fire only once", "Because of the order in the file"], 1, "Its condition was about the amount only."),
("What happened when a rule with the condition score >= 0 kept adding points?", ["A compile error", "The loop ran for 26 s until the int overflowed", "The engine stopped after 1000 firings", "The health check reported DOWN"], 1, "The answer came with status 200 and negative points."),
("How does a rule task in a process name the unit?", ["decisionRef", "drools:ruleFlowGroup with the unit: prefix", "The DRL file name", "A namespace input"], 1, "The implementation is http://www.jboss.org/drools/rule."),
("What happened when the task input was called order instead of orders?", ["The facts were skipped", "The build stopped with Unknown variable 'order'", "A 500 error at runtime", "Nothing"], 1, "The process and the rules are compiled together."),
("What does fire() on a unit instance return?", ["The query result", "The number of rules fired", "The list of facts", "Nothing"], 1, "For order A it was 4."),
],
)
