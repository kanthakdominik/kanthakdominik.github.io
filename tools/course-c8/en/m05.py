M = dict(
n=5, t="FEEL in practice", short="FEEL in practice", track="Modelling",
intro="The expression language of Camunda 8: where it is used, its data types, expressions on lists and contexts, handling missing values and Camunda's extension functions.",
lessons=[
("Where and how FEEL is written", r"""
<p>FEEL (Friendly Enough Expression Language) was created in the DMN standard for decision tables. Camunda 8 uses it everywhere: in flow conditions, variable mappings, correlation keys, timer definitions, job types and many other properties. On the server, expressions are evaluated by the <strong>FEEL Scala</strong> engine, and in forms, in the browser, by the JavaScript implementation <strong>feelin</strong>.</p>
<p>The most important rule: <strong>a property is an expression when it starts with the <code>=</code> sign</strong>. Without it, the value is a constant.</p>
<table>
<thead><tr><th>Typed into the field</th><th>Result</th></tr></thead>
<tbody>
<tr><td><code>charge-card</code></td><td>the string "charge-card" (no quotes, because it is a constant)</td></tr>
<tr><td><code>= "charge-card"</code></td><td>the same string as an expression</td></tr>
<tr><td><code>= paymentType + "-worker"</code></td><td>a string computed from a variable</td></tr>
<tr><td><code>= amount &gt; 1000</code></td><td>a boolean, a typical flow condition</td></tr>
</tbody>
</table>
<p>A condition on a flow leaving a gateway is always an expression. In other fields the modeler shows a toggle or an <em>fx</em> icon that tells you whether the field is in expression mode.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>JUEL instead of FEEL</b></div><p>In C7 a condition looked like <code>${amount &gt; 1000}</code> and could call any method of a Spring bean. FEEL does not call code: it only works on variables. Logic that sat in an expression in C7 moves in C8 to a worker that stores its result in a variable.</p></aside>
"""),
("Data types and basic syntax", r"""
<p>FEEL has few types: null, number, string, boolean, date, time, date and time, two kinds of duration, list and context. Process variables are JSON, so JSON objects become contexts and arrays become lists.</p>
<pre><code class="language-text">order.customer.email                       // path in a context
if amount &gt; 1000 then "manual" else "auto" // condition
firstName + " " + lastName                 // string concatenation
date("2026-12-08") + duration("P1D")       // date arithmetic
count(items) &gt; 0 and status = "OPEN"       // logic
</code></pre>
<p>Three details regularly surprise developers:</p>
<ul>
<li>equality is a single <code>=</code>, not <code>==</code>,</li>
<li>strings use double quotes only,</li>
<li>lists are indexed from 1, and <code>items[-1]</code> is the last element.</li>
</ul>
<p>Numbers are a single type, with no split into integers and floating point. Logic is three-valued: besides true and false there is null, which lesson 4 covers.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Dates as ISO strings</b></div><p>Workers usually store dates as ISO 8601 strings. Convert them to a date type with <code>date()</code> or <code>date and time()</code> before you compare them, because comparing a string with a date gives null.</p></aside>
"""),
("Lists and contexts without loops", r"""
<p>FEEL's strongest point is operations on lists. Many loops a developer would write in Java fit into a single FEEL expression.</p>
<table>
<thead><tr><th>Goal</th><th>Expression</th><th>Result</th></tr></thead>
<tbody>
<tr><td>Filtering</td><td><code>[1, 2, 3, 4][item &gt; 2]</code></td><td><code>[3, 4]</code></td></tr>
<tr><td>Filtering objects</td><td><code>items[price &gt; 100]</code></td><td>items costing more than 100</td></tr>
<tr><td>One field from each</td><td><code>items.price</code></td><td>a list of prices</td></tr>
<tr><td>Transformation</td><td><code>for x in [1, 2, 3] return x * 2</code></td><td><code>[2, 4, 6]</code></td></tr>
<tr><td>Does any</td><td><code>some x in scores satisfies x &gt; 90</code></td><td>true or false</td></tr>
<tr><td>Do all</td><td><code>every x in scores satisfies x &gt;= 50</code></td><td>true or false</td></tr>
<tr><td>Aggregation</td><td><code>sum(items.price)</code></td><td>a number</td></tr>
</tbody>
</table>
<p>Contexts are built with a literal <code>{name: "Anna", total: 120}</code> and read with a path such as <code>order.customer.name</code>. To modify them, use the functions <code>context put()</code> and <code>context merge()</code>, which are useful in output mappings when you want to add a field to an existing object.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The collection for multi-instance</b></div><p>The <em>input collection</em> field of a multi-instance is a FEEL expression, so you can filter the list right there: <code>= order.items[status = "NEW"]</code>. Instances will only be created for new items.</p></aside>
"""),
("Null and missing values", r"""
<p>FEEL is designed not to throw exceptions. When something goes wrong, the expression returns <strong>null</strong>: for a missing variable, a missing field in a context, a comparison of different types or wrong function arguments. <code>customer.address.city</code> gives null when there is no address, without any error.</p>
<p>In decision tables this is convenient. In process models it can be dangerous, because the problem shows up far from its cause:</p>
<ol>
<li>A worker forgot to set the variable <code>riskScore</code>.</li>
<li>The condition <code>= riskScore &gt; 70</code> gives null, and null is not true.</li>
<li>The second condition <code>= riskScore &lt;= 70</code> also gives null.</li>
<li>No flow matches, and the gateway raises an incident that points at the gateway, not at the worker.</li>
</ol>
<p>The defence is simple:</p>
<ul>
<li>give exclusive gateways a <strong>default flow</strong> that catches unexpected cases,</li>
<li>say what should happen when the value is missing: <code>get or else(riskScore, 100) &gt; 70</code>,</li>
<li>where a missing value is an error, report it straight away: <code>assert(riskScore, riskScore != null)</code>.</li>
</ul>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A typo in a variable name also gives null</b></div><p>FEEL cannot tell "a variable that does not exist" from "a variable with a typo". <code>= ammount &gt; 1000</code> will never be true and nobody will warn you. Process tests (module 20) catch such mistakes faster than code review.</p></aside>
"""),
("Camunda's extension functions", r"""
<p>Besides the functions from the DMN standard, such as <code>count</code>, <code>sum</code>, <code>contains</code>, <code>upper case</code> or <code>now()</code>, the FEEL engine in Camunda 8 has additional functions. The documentation marks them as Camunda extensions.</p>
<table>
<thead><tr><th>Function</th><th>What for</th></tr></thead>
<tbody>
<tr><td><code>get or else(value, default)</code></td><td>a default value for null</td></tr>
<tr><td><code>is defined(value)</code></td><td>whether a variable or field exists</td></tr>
<tr><td><code>assert(value, condition)</code></td><td>stop with an incident when the condition does not hold</td></tr>
<tr><td><code>is empty(list)</code>, <code>is blank(string)</code></td><td>an empty list, an empty string</td></tr>
<tr><td><code>extract(string, pattern)</code></td><td>regular expression matches</td></tr>
<tr><td><code>partition(list, size)</code></td><td>splitting a list into chunks</td></tr>
<tr><td><code>uuid()</code>, <code>trim()</code>, <code>to base64()</code></td><td>small helpers</td></tr>
<tr><td><code>fromAi(...)</code></td><td>a parameter of an AI agent tool filled in by the model (module 17)</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Extensions do not work in forms</b></div><p>Forms evaluate FEEL in the browser with the feelin library, which does not have Camunda's extensions. An expression with <code>get or else</code> works in a mapping, but in a form it returns an error. In forms, stick to standard FEEL.</p></aside>
<p>You can check FEEL expressions without deploying a process, in the interactive FEEL environment on the documentation site or through the cluster API, which in 8.10 has a separate command for evaluating an expression. It is a quick way to test a complicated mapping before you put it into the model.</p>
"""),
],
quiz=[
("When is a property value in the model a FEEL expression?", ["Always", "When it starts with =", "When it is in quotes", "When it contains brackets"], 1, "A leading = marks an expression; without it the value is a constant."),
("How do you write an equality comparison in FEEL?", ["a == b", "a === b", "a = b", "a.equals(b)"], 2, "FEEL uses a single equals sign."),
("What does [10, 20, 30][1] return?", ["10", "20", "null", "an error"], 0, "Lists in FEEL are indexed from 1."),
("What does the condition = riskScore > 70 return when there is no riskScore variable?", ["false", "true", "null", "It throws an exception"], 2, "A missing variable gives null, and a comparison with null also gives null."),
("How do you safely provide a fallback value for a missing variable?", ["riskScore ?? 100", "get or else(riskScore, 100)", "default(riskScore, 100)", "riskScore || 100"], 1, "get or else is a Camunda extension that returns a default value for null."),
("Why might an expression with get or else not work in a form?", ["Forms do not support FEEL", "Forms use feelin, which does not have Camunda's extensions", "Forms require JUEL", "The function only works in DMN"], 1, "In the browser, feelin runs without the extension functions."),
("What does items.price return when items is a list of objects with a price field?", ["The price of the first element", "A list of the prices of all elements", "The sum of the prices", "null"], 1, "A path on a list returns a list of the field's values from each element."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm05_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
