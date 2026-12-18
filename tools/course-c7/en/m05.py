M = dict(
n=5, t="Process variables", short="Variables", track="Java Developer",
intro="Scope and propagation, types and the Typed Value API, object serialisation (Java/JSON/Spin), storage in the database and performance traps.",
lessons=[
("Scope and propagation", r"""
<p>Variables live in <strong>scopes</strong> that follow the execution/activity tree: process instance → subprocess → activity with its own scope (input/output, multi-instance, boundary events) → task (task-local variables).</p>
<p>The rules:</p>
<ul>
<li><strong>Reading</strong> with <code>getVariable("x")</code> looks in the current scope, then in the parent scopes up to the process instance. The first hit wins (a local variable shadows a global one).</li>
<li><strong>Writing</strong> with <code>setVariable("x", v)</code>: if <code>x</code> exists in some scope up the hierarchy, it is overwritten <strong>there</strong>. If it exists nowhere, it is created in the highest scope (usually the process instance). The exception: an activity with an input/output mapping is isolated, so new variables stay local.</li>
<li><strong><code>setVariableLocal</code></strong> always writes to the current scope.</li>
<li>Task variables: <code>taskService.setVariableLocal(taskId, ...)</code> writes only on the task; <code>taskService.setVariable(taskId, ...)</code> propagates to the task's execution and upwards as above. <code>taskService.complete(taskId, vars)</code> sets variables the way <code>setVariable</code> does, usually on the <strong>process instance</strong>, not locally on the task. If something should stay only on the task, set it beforehand with <code>setVariableLocal</code>.</li>
</ul>
<p>An example with parallelism:</p>
<pre><code class="language-text">Process instance (orderId, amount)
 ├─ branch A (concurrent execution) ── setVariable(&quot;result&quot;, &quot;A&quot;)
 └─ branch B (concurrent execution) ── setVariable(&quot;result&quot;, &quot;B&quot;)
</code></pre>
<p>Both branches write <code>result</code> to the process instance, so "the last one wins", and if the branches are jobs in different transactions on the same variable row → <code>OptimisticLockingException</code>. The fix: different names (<code>resultA</code>, <code>resultB</code>), or <code>setVariableLocal</code> plus aggregation after the join.</p>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>The scope model is very similar (element-local variables, upward propagation). The difference: data returned by a worker lands in the process scope by default, and objects are always <strong>JSON</strong> (documents), not Java objects.</p></aside>
"""),
("Types and the Typed Value API", r"""
<p>Variables have a <strong>type</strong> stored in the database (<code>TYPE_</code> in <code>ACT_RU_VARIABLE</code>):</p>
<table>
<thead>
<tr>
<th>Type</th>
<th>Java</th>
<th>Storage</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>boolean</code>, <code>short</code>, <code>integer</code>, <code>long</code>, <code>double</code></td>
<td>primitives/wrappers</td>
<td><code>LONG_</code> / <code>DOUBLE_</code></td>
</tr>
<tr>
<td><code>string</code></td>
<td><code>String</code></td>
<td><code>TEXT_</code> (varchar ~4000)</td>
</tr>
<tr>
<td><code>date</code></td>
<td><code>java.util.Date</code></td>
<td><code>LONG_</code> (ms)</td>
</tr>
<tr>
<td><code>bytes</code></td>
<td><code>byte[]</code></td>
<td><code>ACT_GE_BYTEARRAY</code></td>
</tr>
<tr>
<td><code>null</code></td>
<td>null</td>
<td>–</td>
</tr>
<tr>
<td><code>file</code></td>
<td><code>FileValue</code> (name, mime, encoding, bytes)</td>
<td><code>ACT_GE_BYTEARRAY</code></td>
</tr>
<tr>
<td><code>object</code></td>
<td>any object, serialised (Java / JSON / XML)</td>
<td><code>ACT_GE_BYTEARRAY</code> + class name in <code>TEXT2_</code></td>
</tr>
<tr>
<td><code>json</code>, <code>xml</code></td>
<td>Spin <code>JsonValue</code>/<code>XmlValue</code></td>
<td><code>ACT_GE_BYTEARRAY</code> or <code>TEXT_</code></td>
</tr>
</tbody>
</table>
<p>Note: <code>java.time.*</code> (LocalDate etc.) has no native type; it is treated as an <code>object</code> and serialised. In practice dates were passed as <code>Date</code>, an ISO string, or inside a JSON object.</p>
<p>The <strong>Typed Value API</strong> lets you set the type and format explicitly:</p>
<pre><code class="language-java">import static org.camunda.bpm.engine.variable.Variables.*;

VariableMap vars = createVariables()
    .putValue(&quot;amount&quot;, 1500L)                                  // type inferred
    .putValueTyped(&quot;note&quot;, stringValue(&quot;urgent&quot;))
    .putValueTyped(&quot;order&quot;, objectValue(order)
         .serializationDataFormat(SerializationDataFormats.JSON).create())
    .putValueTyped(&quot;invoice&quot;, fileValue(&quot;invoice.pdf&quot;)
         .file(bytes).mimeType(&quot;application/pdf&quot;).create())
    .putValueTyped(&quot;tmp&quot;, stringValue(&quot;x&quot;, true));              // transient!

// typed read
ObjectValue ov = runtimeService.getVariableTyped(piId, &quot;order&quot;, false); // false = do not deserialise
String json = ov.getValueSerialized();
String clazz = ov.getObjectTypeName();
</code></pre>
<p><strong>Transient variables</strong> (<code>isTransient=true</code>) exist only in the current transaction (up to the next wait state) and are <strong>not saved</strong> in the database or in history. They are ideal for large, temporary data passed between steps of the same transaction (for example an API response needed only by the gateway right after the task).</p>
"""),
("Object serialisation: Java, JSON, Spin", r"""
<p>When you store an ordinary object (<code>setVariable("order", orderPojo)</code>), the engine has to serialise it. The format is set by <code>defaultSerializationFormat</code>:</p>
<ul>
<li><strong><code>application/x-java-serialized-object</code></strong>: Java serialisation. For security reasons (deserialising arbitrary classes = RCE) it has been <strong>disabled by default since 7.9</strong> (<code>javaSerializationFormatEnabled=false</code>). You still meet it in old systems.</li>
<li><strong><code>application/json</code></strong>: through <strong>Camunda Spin</strong> (<code>camunda-spin-dataformat-json-jackson</code> + <code>camunda-engine-plugin-spin</code>). In Spring Boot, with the starter and the Spin plugin, you set <code>camunda.bpm.default-serialization-format: application/json</code>.</li>
<li><strong><code>application/xml</code></strong>: Spin XML (JAXB/DOM).</li>
</ul>
<p>Spin is also an API for working with JSON/XML in expressions and scripts:</p>
<pre><code class="language-text">${S(customerJson).prop(&quot;address&quot;).prop(&quot;city&quot;).stringValue()}
${XML(invoiceXml).xPath(&quot;/invoice/total&quot;).element().textContent()}
</code></pre>
<p><strong>Object serialisation traps</strong>, a frequent source of production problems:</p>
<ol>
<li><strong>Changing a class</strong> (renamed package, removed field, changed type) means old instances no longer deserialise: <code>ClassNotFoundException</code> / Jackson <code>UnrecognizedPropertyException</code> on <code>getVariable</code>. Instances "hang around" for months, so classes have to stay backward compatible.</li>
<li><strong>The classloader in a shared engine</strong>: the engine does not see application classes outside the process application context (deserialisation in Cockpit shows only the JSON).</li>
<li><strong>Size</strong>: a large object is serialised on every write, and with <code>historyLevel=full</code> every change also goes into <code>ACT_HI_DETAIL</code>.</li>
<li><strong>Implicit updates</strong>: if you modify an object obtained with <code>getVariable</code> (without <code>setVariable</code>), the engine compares the serialisation at the end of the command and saves the change itself. Convenient, but costly and surprising.</li>
<li><strong>Jackson and types</strong>: generic collections (<code>List&lt;Item&gt;</code>) read without type information come back as <code>List&lt;LinkedHashMap&gt;</code>; Spin stores the type in <code>objectTypeName</code> (e.g. <code>java.util.ArrayList&lt;com.acme.Item&gt;</code>).</li>
</ol>
<p>A good practice repeated in every serious project: <strong>keep in the process only what the process needs for control</strong> (IDs, statuses, flags, amounts for gateways). Business data belongs in the domain database; the process holds a reference (<code>orderId</code>).</p>
<aside class="call c8"><div class="call-h"><span class="tag">In Camunda 8</span><b>In Camunda 8</b></div><p>All variables are JSON (MessagePack inside). No Java serialisation, no classloader problems, but also no Java types on the engine side: mapping to a POJO is the worker's job (Jackson). The message/record size limit (by default about 4 MB for the whole command) forces you to keep large data outside the process; for files there are <strong>documents</strong> (document handling).</p></aside>
"""),
("Storage, history and performance", r"""
<p>Where variables end up:</p>
<ul>
<li><strong>Runtime:</strong> <code>ACT_RU_VARIABLE</code> (one row per variable per scope), with binary values/objects in <code>ACT_GE_BYTEARRAY</code> (<code>BYTEARRAY_ID_</code>). Deleted when the scope ends.</li>
<li><strong>History:</strong> <code>ACT_HI_VARINST</code> holds the latest value of each variable (from <code>historyLevel=audit</code>), <code>ACT_HI_DETAIL</code> holds <strong>every change</strong> (only with <code>full</code>).</li>
</ul>
<p>Limits and effects:</p>
<ul>
<li>A <code>string</code> is limited by the column length (about <strong>4,000 characters</strong>, depending on the database and encoding; in Oracle less with multi-byte characters). Longer text → <code>ProcessEngineException</code> on save. The fix: <code>objectValue</code>/<code>json</code>/<code>bytes</code>.</li>
<li>Every object variable means an extra row in <code>ACT_GE_BYTEARRAY</code> in runtime <strong>and</strong> history. <code>ACT_GE_BYTEARRAY</code> is often the largest table in the database.</li>
<li>Reading <code>getVariables()</code> (all at once) in a delegate can deserialise every object of the instance; it is better to read single variables or <code>getVariables(names)</code>.</li>
<li>Queries by variable value (<code>processVariableValueEquals</code>) only work for simple types and strings that fit in <code>TEXT_</code>.</li>
<li>Fetching variables for external tasks: always restrict <code>variables(...)</code>, because by default a worker fetches <strong>all</strong> of the instance's variables.</li>
</ul>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>From practice</b></div><p>"Tasklist and Cockpit are slow and the database is 300 GB": the typical diagnosis is JSON objects of a few hundred KB in process variables, <code>historyLevel=full</code> (every update in <code>ACT_HI_DETAIL</code>) and no <code>historyTimeToLive</code>. The fix: variables → references, history level <code>audit</code> or a custom <code>HistoryEventHandler</code>, TTL plus history cleanup, and for existing data a <em>set removal time</em> batch.</p></aside>
"""),
],
quiz=[
("Two parallel branches (async) call setVariable(\"status\", ...) on a variable that exists in the process instance. What is the typical result?", ["The variable is turned into a list", "A conflict updating the same row → OptimisticLockingException in one of the transactions (the job is retried)", "Both values are kept as local variables", "A deadlock in the database"], 1, "Both transactions update the same row in ACT_RU_VARIABLE (REV_). One of them loses. Use different names, or local variables and aggregation."),
("What are transient variables for?", ["For data needed only in the current transaction: they are not saved in the database or in history", "For encrypted variables", "For variables shared between instances", "For variables with a short TTL in history"], 0, "Transient variables live until the end of the transaction (up to the next wait state). Good for large, temporary data."),
("Why has Java serialisation been disabled by default since 7.9?", ["Because it is slower than JSON", "For security reasons: deserialising arbitrary classes can lead to code execution", "Because it does not work with PostgreSQL", "Because Spin does not support it"], 1, "Java deserialisation gadget chains are a well-known class of vulnerability. The safe default choice is JSON through Spin."),
("After a refactoring, the Order class moved to another package. What happens to running instances that have an order variable stored as a JSON object?", ["Nothing: JSON does not contain the class name", "Reading the variable fails, because the stored type name (objectTypeName) points to a class that no longer exists", "The engine updates the class name automatically", "The instances are migrated"], 1, "Spin stores the full type name, and deserialisation needs a class with that name. Fixes: backward compatibility, data migration, keeping only references in the process."),
("With historyLevel=full, where does every subsequent change of a variable's value go?", ["ACT_RU_VARIABLE", "ACT_HI_VARINST", "ACT_HI_DETAIL", "ACT_GE_PROPERTY"], 2, "ACT_HI_VARINST holds the current/latest state of the variable (from audit), and ACT_HI_DETAIL holds every update (full). This is a common cause of database growth."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm05_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
