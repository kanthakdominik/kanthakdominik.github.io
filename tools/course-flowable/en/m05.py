import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm05_code.py'))
code = C['code']

M = dict(
n=5, t="Expressions, variables and scripts", short="Expressions and variables", track="BPMN in Flowable",
intro="Flowable's expression language, the functions for working safely with variables, lambdas and records from version 8.0, variable types and how they reach the database, variable scopes, and JSON variables on Jackson 3. The examples and results come from tests run on Flowable 8.0.0.",
lessons=[
("The expression language", r"""
<p>Almost every place in a Flowable model where something depends on data accepts an <strong>expression</strong>. The engine uses UEL (Unified Expression Language, the one known from JSP and JSF) in the JUEL implementation, extended by Flowable with functions of its own. An expression is written in <code>${...}</code> brackets:</p>
""" + code('xml', C['WHERE']) + r"""
<p>In an expression you can use process variables by name, comparison and arithmetic operators (<code>${amount * 1.23}</code> gives <code>147.6</code>), method calls (<code>${'ORD-'.concat(order.id)}</code>) and Spring beans by name. The <code>execution</code> object, the current execution, is also available with its identifiers and methods.</p>
<p>The engine resolves a name in an expression in a fixed order: first it looks for a variable with that name in the current scope and the parent scopes, then for a bean in the Spring context. If it finds neither, the execution ends with the exception <code>Unknown property used in expression</code>. This also applies to the <code>empty</code> operator: <code>${empty discount}</code> without a <code>discount</code> variable does not return <code>true</code>, it throws the same exception.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A variable named like a bean</b></div><p>Because variables take precedence over beans, a process variable named like a bean (for example <code>pricing</code>) hides it in every expression of that instance. Such a bug is hard to find, because the model and the code look correct. A good practice is bean names that do not look like data, for example ending in <code>Service</code>.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>The same language, different extensions</b></div><p>Camunda 7 also uses JUEL, so the syntax and most behaviour are the same. The additions differ: the <code>variables:</code> functions and lambdas are specific to Flowable, while Camunda 7 had its own functions such as <code>dateTime()</code>. Camunda 8 has no JUEL at all; there every expression is written in FEEL.</p></aside>
"""),
("The variables: functions", r"""
<p>An exception for a missing variable is a good safeguard against typos, but it gets in the way when a variable really is optional. For those cases Flowable adds a set of functions with the <code>variables:</code> prefix (or the shorter <code>vars:</code>) to the expression language. What they have in common is that the first argument is the variable's <em>name</em>, not its value, so a missing variable is not an error:</p>
""" + code('xml', C['FUNCS']) + r"""
<table>
<thead><tr><th>Function</th><th>What it returns</th></tr></thead>
<tbody>
<tr><td><code>get</code>, <code>getOrDefault</code></td><td>The variable's value; the second form returns a default when the variable does not exist</td></tr>
<tr><td><code>exists</code></td><td>Whether the variable exists</td></tr>
<tr><td><code>isEmpty</code>, <code>isNotEmpty</code></td><td>Whether the variable is empty: missing, <code>null</code>, empty text or an empty collection</td></tr>
<tr><td><code>equals</code>, <code>notEquals</code></td><td>Comparison with a value, treating different number types sensibly</td></tr>
<tr><td><code>lowerThan</code>, <code>lowerThanOrEquals</code>, <code>greaterThan</code>, <code>greaterThanOrEquals</code></td><td>Comparisons; they have short forms such as <code>gt</code></td></tr>
<tr><td><code>contains</code>, <code>containsAny</code></td><td>Whether a collection, text or JSON array contains the given values</td></tr>
</tbody>
</table>
<p>The most common use is conditions on flows. The condition <code>${variables:getOrDefault(discount, 0) &gt; 10}</code> works whether or not someone set a discount, and <code>${variables:contains(tags, 'vip')}</code> checks a list without writing a loop.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A variable name, not a path</b></div><p>The <code>variables:</code> functions expect the name of a process variable. A path to an object's field, such as <code>customer.tags</code>, does not work the way you might expect: in a test on Flowable 8.0, <code>variables:contains(customer.tags, 'gold')</code> returned <code>false</code>, although the array contained that value. If you need an object's field, refer to it with a plain expression, or store it as a separate variable first.</p></aside>
"""),
("Lambdas and records in version 8.0", r"""
<p>Flowable 8.0 extended the expression language with two things that used to require helper beans: <strong>lambdas</strong> and support for <strong>Java records</strong>. Take an order record and a list of three orders with amounts 50, 150 and 300:</p>
""" + code('java', C['LAMBDA']) + code('xml', C['LAMBDA_EXPR']) + r"""
<p>Lambdas work with the <code>stream()</code> method on collections, so filtering, mapping and summing can be written directly in a condition or a task expression. Record fields can be read in two ways: as a property (<code>order.amount</code>) or through the accessor method (<code>order.amount()</code>); both give the same result.</p>
<p>Note the <code>implements Serializable</code> in the record definition. Without it Flowable will not store the record as a variable: starting the instance fails with <em>couldn't find a variable type that is able to serialize</em>. Records are not serializable by default, and the engine has to store every variable in the database.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A lambda in the model is still logic in the model</b></div><p>A simple filter in a gateway condition is readable. When the expression grows to three stream operations and nested conditions, move it into a bean method with a unit test and call it in the model with one line. An analyst reading the diagram then sees the name of the rule, not its implementation.</p></aside>
"""),
("Variable types", r"""
<p>Every process variable lands in the <code>ACT_RU_VARIABLE</code> table (and its history in <code>ACT_HI_VARINST</code>) with a type the engine picks itself from the value's class. A test that stored one variable of each kind showed these types in the <code>TYPE_</code> column:</p>
<table>
<thead><tr><th>Java value</th><th>Type in the database</th><th>Notes</th></tr></thead>
<tbody>
<tr><td><code>String</code></td><td><code>string</code>, <code>longString</code></td><td>Long text (5000 characters here) goes to a separate binary table</td></tr>
<tr><td><code>Integer</code>, <code>Long</code>, <code>Double</code>, <code>Boolean</code></td><td><code>integer</code>, <code>long</code>, <code>double</code>, <code>boolean</code></td><td>Stored in columns, so they can be queried</td></tr>
<tr><td><code>Date</code>, <code>LocalDate</code>, <code>LocalDateTime</code>, <code>Instant</code></td><td><code>date</code>, <code>localdate</code>, <code>localdatetime</code>, <code>instant</code></td><td>The <code>java.time</code> types have their own types</td></tr>
<tr><td><code>UUID</code>, <code>byte[]</code></td><td><code>uuid</code>, <code>bytes</code></td><td></td></tr>
<tr><td>A Jackson JSON node</td><td><code>json</code></td><td>Stored as JSON text; its fields are available in expressions</td></tr>
<tr><td><code>ArrayList</code>, <code>HashMap</code>, a <code>Serializable</code> record</td><td><code>serializable</code></td><td>Stored with Java serialization as a blob</td></tr>
</tbody>
</table>
<p>The last row matters most in practice. A list, a map or your own object is stored with <strong>Java serialization</strong>: the database holds a binary blob that cannot be queried or read outside Java, and changing the class (a new field, a different package) can make previously stored variables unreadable. Process instances often live for months, so this problem shows up at the first serious deployment.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Simple types and JSON instead of objects</b></div><p>Teams that cope well with years of maintenance keep simple values in the process (identifiers, amounts, statuses, dates), and complex data as JSON, or outside the engine altogether, in the application's database with an identifier in a variable. Serialized Java objects are the most common cause of failed upgrades seen in projects on engines from the Activiti family.</p></aside>
"""),
("Variable scope: local and transient", r"""
<p>Variables do not simply belong to the process instance. They belong to an <strong>execution</strong>, and executions form a tree: the process instance is the root, a sub-process has its own execution, and inside the sub-process there is one more, which moves through the tasks. Delegate code has three ways to write, and each lands somewhere else:</p>
""" + code('java', C['SCOPE']) + r"""
<ol>
<li><strong><code>setVariable</code></strong> looks for a variable with that name up the tree. If it finds one, it overwrites it where it lives; if not, it creates it at the process instance level. That is why in the test the variable <code>status</code>, set in a task inside the sub-process, was visible at the level of the whole process.</li>
<li><strong><code>setVariableLocal</code></strong> stores the variable on the current execution and nowhere above. In the test the variable <code>attempt</code> was visible only on the execution inside the sub-process and disappeared with it.</li>
<li><strong><code>setTransientVariable</code></strong> never reaches the database. It lives only until the next save point, the end of the current transaction, and is useful for large intermediate data, for example a raw service response from which the next step extracts two fields.</li>
</ol>
<p>Local variables are essential in multi-instance loops: each instance of a multi-instance task has its own execution, and a variable written with a plain <code>setVariable</code> would land on the shared process instance, where parallel branches would overwrite each other.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>The same scope model</b></div><p>The execution tree and the <code>setVariable</code> versus <code>setVariableLocal</code> rules are the same in Camunda 7, because they come from the common ancestor. Camunda 7 handled transient variables through <code>Variables.objectValue(..., true)</code> and similar, while Flowable has dedicated <code>setTransientVariable</code> methods; it was one of the first features Flowable added after the fork.</p></aside>
"""),
("JSON on Jackson 3", r"""
<p>A variable of type <code>json</code> is a Jackson tree node stored in the database as text. In Flowable 8.0 the default Jackson is version 3, whose classes live in the <code>tools.jackson.databind</code> package rather than the old <code>com.fasterxml.jackson.databind</code>:</p>
""" + code('java', C['JSON']) + r"""
<p>In expressions, the fields of such an object are read like properties: <code>${customer.vip}</code> returns <code>true</code>, and <code>${customer.name}</code> returns <code>Anna</code>. When read back from the engine, the variable is again a <code>tools.jackson.databind.node.ObjectNode</code>, so code working with it has to use Jackson 3.</p>
<p>When upgrading from Flowable 7, this change touches every place where code creates or reads JSON variables, and every script that calls node methods, because some of them were renamed. Flowable gives you a transition period: the property <code>flowable.variable-json-mapper=jackson2</code> brings back Jackson 2 for variables until the code has been moved.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>JSON as the process's data contract</b></div><p>If a process needs a complex structure, for example customer data with an address and a list of consents, store it as JSON instead of a serialized object. You can read such JSON from the REST API, from history and from SQL, it survives class changes in the application, and field access in expressions is just as convenient.</p></aside>
"""),
],
quiz=[
("What happens when the expression ${discount > 0} meets a missing discount variable?", ["It returns false", "It treats discount as 0", "The execution ends with the exception Unknown property used in expression", "It skips the flow"], 2, "A missing variable and no bean with that name is an exception; for optional variables there are the variables: functions."),
("Which expression safely handles a missing discount variable?", ["${discount ?: 0}", "${variables:getOrDefault(discount, 0)}", "${empty discount}", "${discount == null}"], 1, "The variables: functions take the variable's name, so its absence is not an error."),
("Why did the Order record have to implement Serializable?", ["Because lambdas require Serializable", "Because the engine must store the variable in the database, and for a plain object it uses Java serialization", "Because records do not work in expressions", "Because Jackson 3 requires it"], 1, "Without Serializable the engine has no variable type that can store the record."),
("How is a variable of type ArrayList stored in the database?", ["As JSON", "As separate rows", "As a Java serialization blob (type serializable)", "It cannot be stored"], 2, "Lists and maps are serialized; such a blob cannot be queried or read outside Java."),
("Where does a variable written with setVariable in a task inside a sub-process end up, if it did not exist anywhere before?", ["On the current execution", "On the sub-process execution", "On the process instance", "Among transient variables"], 2, "setVariable looks for the variable up the tree, and when it does not find it, creates it at the process instance level."),
("How does a transient variable differ from an ordinary one?", ["It is visible only in history", "It does not reach the database and lives until the end of the current transaction", "It is always local to the task", "It is encrypted"], 1, "Transient variables are for intermediate data that does not need to be persisted."),
("Which package holds the JSON classes of variables in Flowable 8.0?", ["com.fasterxml.jackson.databind", "tools.jackson.databind", "org.flowable.json", "jakarta.json"], 1, "Jackson 3 with the tools.jackson package is the default; jackson2 can be restored with flowable.variable-json-mapper."),
],
)
