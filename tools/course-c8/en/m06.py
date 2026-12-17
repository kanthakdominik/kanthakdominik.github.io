M = dict(
n=6, t="Variables, mappings and Business ID", short="Variables and Business ID", track="Modelling",
intro="How Zeebe stores process data, how variable scopes, input and output mappings and multi-instance work, and what the Business ID, new in version 8.10, gives you.",
lessons=[
("Variables and scopes", r"""
<p>Process data are <strong>variables</strong>, and their values are JSON: strings, numbers, booleans, null, lists and objects. Every variable belongs to a <strong>scope</strong>. The process instance is the root scope, and every sub-process, every activity and every instance of a multi-instance body opens a child scope.</p>
<p>The visibility rules are simple:</p>
<ul>
<li>an element sees the variables of its own scope and of all parent scopes,</li>
<li>a variable in a child scope shadows a variable with the same name in a parent scope,</li>
<li>a new variable, for example one returned by a worker, "travels upwards" until it finds a scope in which a variable with that name already exists; if it finds none, it is created in the root scope.</li>
</ul>
<p>The last rule explains why, without any configuration, everything ends up in the root scope: in small processes that is convenient, in large ones it leads to a mess, because any task can overwrite any variable.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>No Java objects</b></div><p>In C7 a variable could be a serialised Java object. In C8 everything is JSON, readable in Operate and independent of the language. Classes in workers are mapped to JSON and back, for example with Jackson.</p></aside>
"""),
("Input and output mappings", r"""
<p>Mappings let each task declare what it reads and what it returns. They are the best tool for keeping process data tidy.</p>
<pre><code class="language-xml">&lt;zeebe:ioMapping&gt;
  &lt;zeebe:input source="=order.id" target="orderId" /&gt;
  &lt;zeebe:input source="=order.total" target="amount" /&gt;
  &lt;zeebe:output source="=paymentId" target="order.paymentId" /&gt;
&lt;/zeebe:ioMapping&gt;
</code></pre>
<p>An <strong>input mapping</strong> evaluates an expression when the element is entered and creates a <em>local</em> variable of that element. The worker sees it like any other. An <strong>output mapping</strong> works on leaving: it evaluates an expression and writes the result to the parent scope. As soon as an element has at least one output mapping, only the mapped variables reach the parent scope, and the rest of the worker's results disappear together with the element's scope.</p>
<p>The target of a mapping can be a path, such as <code>order.paymentId</code>: Zeebe then updates the field in the existing <code>order</code> object.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The local variable disappears</b></div><p>If an input mapping created the variable <code>amount</code> and the worker returns a new value for <code>amount</code>, it updates the local copy. When the task completes, the copy disappears and the old value remains in the root scope. Return results under a different name, or add an output mapping.</p></aside>
"""),
("Multi-instance and variables", r"""
<p>Multi-instance runs the body of an activity once for each element of a collection. The Zeebe configuration has four fields:</p>
<table>
<thead><tr><th>Field</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td><code>inputCollection</code></td><td>an expression returning a list, for example <code>= order.items</code></td></tr>
<tr><td><code>inputElement</code></td><td>the name of a local variable holding the current element, for example <code>item</code></td></tr>
<tr><td><code>outputElement</code></td><td>an expression evaluated at the end of each instance, for example <code>= reservationId</code></td></tr>
<tr><td><code>outputCollection</code></td><td>the name of the result list, collected in the order of the input elements</td></tr>
</tbody>
</table>
<p>Each body instance has its own scope, so variables from one instance do not mix with the others. The result list is built automatically and reaches the parent scope only once all instances have completed. You can also set a completion condition, for example "it is enough if two of five offers are accepted".</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Parallel multi-instance and a shared variable</b></div><p>In a parallel multi-instance, a team wrote the result of each item to the same variable <code>result</code> in the root scope. In Operate the result changed with every instance, and at the end only the last one remained. The fix: <code>outputElement</code> and <code>outputCollection</code> instead of a shared variable.</p></aside>
"""),
("Business ID", r"""
<p>For years, people coming from Camunda 7 asked where the business key was. Version 8.10 answers with the <strong>Business ID</strong> field: a domain identifier, such as an order number, attached to the instance next to its technical key.</p>
<ul>
<li>You set it when creating the instance, or once later for a running root instance.</li>
<li>It can be up to 256 characters long.</li>
<li>Child instances started by a call activity inherit it, unless the call activity overrides it.</li>
<li>Operate, Tasklist and the search API can filter by it.</li>
<li>Uniqueness is optional. When it is enabled, Zeebe rejects a second <em>active</em> root instance of the same process with the same Business ID.</li>
</ul>
<p>That last property is a simple safeguard against starting the same case twice, for example when a source system sends the same order two times.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>Business key</b></div><p>The business key in C7 was not unique, and you had to ensure uniqueness yourself. The Business ID in C8 can enforce it, but only among active root instances; a completed instance with the same identifier does not block a new one.</p></aside>
"""),
("Good practices for process data", r"""
<p>Process data affect performance, readability and security. A few principles that work well in projects:</p>
<table>
<thead><tr><th>Principle</th><th>Why</th></tr></thead>
<tbody>
<tr><td>Keep variables small; aim well below 1 MB per instance</td><td>The limit is about 4 MB, and every step processes the state of the instance</td></tr>
<tr><td>Documents and large results outside the engine, only a reference in the process</td><td>The log and the export are not a file store</td></tr>
<tr><td>Names from business language: <code>orderTotal</code>, not <code>val2</code></td><td>Variables are read by people in Operate and by analysts in Optimize</td></tr>
<tr><td>Explicit mappings at task boundaries</td><td>The model documents the data flow, and workers do not overwrite each other's data</td></tr>
<tr><td>No sensitive data unless it is needed to drive the process</td><td>Variables end up in secondary storage, Optimize and logs</td></tr>
</tbody>
</table>
<p>The principle to remember: <strong>keep in the process the data it makes decisions on, and keep the rest in the systems responsible for it</strong>. An order process needs the number, the amount and the payment status, but not the customer's whole history.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>fetchVariables in workers</b></div><p>A worker can fetch only selected variables instead of all of them. This reduces network traffic and protects against accidental use of data the worker should not know.</p></aside>
"""),
],
quiz=[
("Where does a variable returned by a worker end up when no scope has a variable with that name and the task has no output mappings?", ["In the task's scope", "In the root scope of the instance", "Nowhere, it is discarded", "In secondary storage, read-only"], 1, "A new variable travels upwards and is created in the root scope."),
("What happens to a worker's results when the task has at least one output mapping?", ["All of them reach the parent scope", "Only the mapped values reach the parent scope", "They are written twice", "The task fails"], 1, "Output mappings act as a filter: only what is mapped gets through."),
("Why can a value returned by a worker under the name of an input-mapped variable get lost?", ["Because mappings are read-only", "Because it updates the local copy, which disappears when the task completes", "Because Zeebe ignores workers' variables", "Because FEEL overwrites the result"], 1, "An input mapping creates a local variable; without an output mapping its change does not leave the task."),
("How do you collect results from a parallel multi-instance?", ["By writing to a shared variable in the root scope", "With outputElement and outputCollection", "Through the task headers", "You cannot; you need a loop"], 1, "outputCollection gathers each instance's result in the order of the input elements."),
("What does a unique Business ID guarantee?", ["That no instance in history ever had the same ID", "That a second active root instance of the same process with that ID will not start", "That child instances have different IDs", "That variables are encrypted"], 1, "Uniqueness applies to active root instances of the same process."),
("What is the approximate data limit for one process instance?", ["64 KB", "4 MB", "100 MB", "No limit"], 1, "An instance can hold up to about 4 MB, but it is wise to stay well below that."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm06_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
