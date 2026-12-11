import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm04_code.py'))
code = C['code']

M = dict(
n=4, t="BPMN elements and flowable: extensions", short="Elements and extensions", track="BPMN in Flowable",
intro="How Flowable runs service tasks, how to pass parameters to them, which ready-made task types the engine provides (HTTP, script, shell, e-mail and others), and which BPMN elements it supports and which it does not. Every example in this module has been run on Flowable 8.0.0.",
lessons=[
("A service task in three ways", r"""
<p>A service task is where the process calls code. Flowable lets you point at that code in three ways, and each has different properties. All three are attributes from the <code>flowable:</code> namespace on the <code>serviceTask</code> element:</p>
""" + code('xml', C['SVC_XML']) + r"""
<table>
<thead><tr><th>Attribute</th><th>What it points at</th><th>When it fits</th></tr></thead>
<tbody>
<tr><td><code>flowable:class</code></td><td>The full name of a class implementing <code>JavaDelegate</code>; the engine creates its object itself</td><td>Simple delegates without dependencies, applications without Spring</td></tr>
<tr><td><code>flowable:expression</code></td><td>An expression, usually a call to a bean method; the result can be stored in a variable with <code>flowable:resultVariable</code></td><td>Calling an existing service that knows nothing about Flowable</td></tr>
<tr><td><code>flowable:delegateExpression</code></td><td>An expression that returns a <code>JavaDelegate</code> object, most often a Spring bean</td><td>Delegates with injected dependencies; the most common choice in Spring Boot</td></tr>
</tbody>
</table>
<p>The Java side looks like this:</p>
""" + code('java', C['SVC_JAVA']) + r"""
<p>After these three tasks run for an order with <code>amount=21</code>, the process has the variables <code>inStock=true</code>, <code>price=42</code> and <code>notified=true</code>. The <code>expression</code> variant is the least invasive: the <code>Pricing</code> class knows nothing about processes, and the engine passes the argument and stores the result itself. The delegate variants give access to the whole execution: variables, identifiers and the current element.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>One object per task, not per instance</b></div><p>With <code>flowable:class</code> the engine creates one object of the class for that task in the definition and uses it for all instances, including concurrently. A Spring bean referenced by <code>delegateExpression</code> is a singleton by default. In both cases the delegate must not keep state in fields: everything about one instance is read from variables and written to variables.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>The same three attributes</b></div><p>Camunda 7 has exactly the same three ways, just with the <code>camunda:</code> prefix. When moving models, changing the prefix is enough for most service tasks, but the Java interfaces live in different packages: <code>org.flowable.engine.delegate.JavaDelegate</code> instead of <code>org.camunda.bpm.engine.delegate.JavaDelegate</code>.</p></aside>
"""),
("Fields: task parameters in the model", r"""
<p>The same delegate often has to behave slightly differently in different places of the process: once send a reminder by e-mail, once by text message. Instead of writing two classes, you pass a parameter in the model. Flowable calls such parameters <strong>fields</strong> and writes them as <code>flowable:field</code> elements:</p>
""" + code('xml', C['FIELD_XML']) + r"""
<p>A field can have a fixed value (<code>stringValue</code>) or an expression (<code>expression</code>) that the engine evaluates on every execution. On the Java side, fields land in class fields with the same names, through a setter or directly:</p>
""" + code('java', C['FIELD_JAVA']) + r"""
<p>The field type is <code>org.flowable.common.engine.api.delegate.Expression</code>, not <code>String</code>. That way the same code handles a constant and an expression: <code>getValue(execution)</code> returns the text, or the expression's result for the current instance.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Fields and Spring beans</b></div><p>The engine injects fields into the delegate object. With <code>flowable:class</code> every task in the model has its own object, so this is safe. With a <code>delegateExpression</code> pointing at a singleton, two tasks with different field values would overwrite each other's fields on the same bean. In that case, pass the parameter through a variable or as a method argument in <code>flowable:expression</code> instead.</p></aside>
"""),
("The HTTP task", r"""
<p>Calling a REST service is the most common integration in processes. Flowable has a ready-made task type for it that needs no code: a <code>serviceTask</code> with <code>flowable:type="http"</code>. Its behaviour is described by fields:</p>
""" + code('xml', C['HTTP_XML']) + r"""
<p>The HTTP task lives in a separate artifact that the process starter does not bring in. Without it the model deploys fine, but running the task fails, so add the dependency:</p>
""" + code('xml', C['HTTP_DEP']) + r"""
<p>The most important fields and what they leave behind in the process:</p>
<table>
<thead><tr><th>Field</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td><code>requestMethod</code>, <code>requestUrl</code></td><td>Method and address; the address can be an expression with variables</td></tr>
<tr><td><code>requestHeaders</code>, <code>requestBody</code></td><td>Headers (one per line) and the request body</td></tr>
<tr><td><code>responseVariableName</code></td><td>The variable that receives the response body</td></tr>
<tr><td><code>saveResponseVariableAsJson</code></td><td>Stores the response as a JSON object instead of text, so expressions can reach into its fields</td></tr>
<tr><td><code>saveResponseParameters</code></td><td>Also stores the status, headers and reason: <code>httpResponseStatusCode</code>, <code>httpResponseHeaders</code>, <code>httpResponseReason</code></td></tr>
<tr><td><code>failStatusCodes</code>, <code>handleStatusCodes</code></td><td>Which statuses end the task with an exception, and which turn into a BPMN error to be handled in the model</td></tr>
<tr><td><code>ignoreException</code></td><td>Whether a connection failure should abort the task or be ignored</td></tr>
</tbody>
</table>
<p>In our example the service returns <code>{"sku":"A-1","qty":7}</code>, and after the task the process has a variable <code>stockResponse</code> holding that object, plus <code>httpResponseStatusCode=200</code>. The next gateway can therefore check the condition <code>${stockResponse.qty &gt; 0}</code> without any Java code.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The HTTP task works best asynchronously</b></div><p>By default the HTTP task runs in the same transaction as the previous steps, so a slow or unavailable service holds up the whole process and can roll back its progress. Marking the task as asynchronous (module 8) gives it its own transaction and automatic retries.</p></aside>
"""),
("Script, shell and e-mail", r"""
<p>Three more task types are needed less often, but it is worth knowing they exist and what their limits are:</p>
""" + code('xml', C['SCRIPT_XML']) + r"""
<p><strong>A script task</strong> (<code>scriptTask</code>) runs code in a language supported through JSR-223. Process variables are visible in the script under their names, and the <code>execution</code> object lets you store new ones. Java 21 no longer has a built-in JavaScript engine, so you add a language yourself: for Groovy the dependency <code>org.apache.groovy:groovy-jsr223</code> is enough, and Spring Boot manages its version.</p>
<p><strong>A shell task</strong> (<code>flowable:type="shell"</code>) runs an operating system command with the arguments <code>arg1</code>, <code>arg2</code> and so on, and can store the output in a variable. Remember that the output includes a line break, and that the task runs on the machine where the engine runs.</p>
<p><strong>An e-mail task</strong> (<code>flowable:type="mail"</code>) sends a message through the SMTP server set in the <code>flowable.mail.server.*</code> properties (by default <code>localhost:1025</code>). The <code>to</code>, <code>subject</code>, <code>text</code> and <code>html</code> fields can contain expressions.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Logic in code, not in the model</b></div><p>Scripts in the model are tempting, because a change shows up straight away on the diagram. A year later, though, the business logic turns out to be scattered across dozens of BPMN files, with no unit tests and no IDE support. A good rule: scripts only for simple data transformations, everything else in delegates or beans.</p></aside>
"""),
("Other task types", r"""
<p>The <code>flowable:type</code> attribute on a service task supports a few more values. Each has its own module in the course, so here is just a short overview, so you know what to look for:</p>
<table>
<thead><tr><th><code>flowable:type</code> value</th><th>What it does</th><th>More in</th></tr></thead>
<tbody>
<tr><td><code>external-worker</code></td><td>Creates a job for an external worker, which fetches it over REST by topic (<code>flowable:topic</code>)</td><td>Module 13</td></tr>
<tr><td><code>send-event</code></td><td>Sends an event through the Event Registry, for example to a Kafka topic</td><td>Module 12</td></tr>
<tr><td><code>dmn</code></td><td>Calls a decision table and stores the result in variables</td><td>Module 11</td></tr>
<tr><td><code>case</code></td><td>Starts a CMMN case from the process</td><td>Module 10</td></tr>
<tr><td><code>http</code>, <code>mail</code>, <code>shell</code></td><td>Covered in the previous lessons</td><td>This module</td></tr>
<tr><td><code>camel</code></td><td>Hands execution to an Apache Camel route; needs a separate integration</td><td>Outside the course</td></tr>
</tbody>
</table>
<p>In Flowable models you will also meet <code>businessRuleTask</code> and <code>sendTask</code>. The first is another way to call a DMN decision. The second must have a type in Flowable (for example <code>mail</code> or <code>camel</code>); a bare <code>sendTask</code> without a type is rejected at deployment.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>Connectors versus task types</b></div><p>In Camunda 7, HTTP and e-mail tasks were built with the Connect extension (<code>camunda:connector</code>), and external tasks with <code>camunda:type="external"</code>. Flowable has these mechanisms built in as service task types, each with its own set of fields.</p></aside>
"""),
("What Flowable supports from BPMN", r"""
<p>Flowable runs the vast majority of the BPMN 2.0 elements needed in practice. It handles a few elements differently than you might expect, though, and a few not at all. The table below comes from deploying small models on Flowable 8.0.0 and checking what happened to them:</p>
<table>
<thead><tr><th>Element</th><th>Behaviour in Flowable 8.0</th></tr></thead>
<tbody>
<tr><td>Tasks: user, service, script, manual, receive, business rule; call activity</td><td>Supported</td></tr>
<tr><td>Sub-processes: embedded, event, transaction, ad hoc</td><td>Supported</td></tr>
<tr><td>Gateways: exclusive, parallel, inclusive, event-based</td><td>Supported</td></tr>
<tr><td>Events: timer, message (waiting), signal, error, escalation, compensation, conditional, cancel, terminate</td><td>Supported</td></tr>
<tr><td>A plain <code>task</code> without a type</td><td>Run like a manual task: the token moves on without stopping</td></tr>
<tr><td>A service task without an implementation, a <code>sendTask</code> without a type</td><td>Rejected at deployment</td></tr>
<tr><td>An intermediate message throw event</td><td>Rejected at deployment</td></tr>
<tr><td>A message end event</td><td>Deploys, but behaves like a plain end event and sends nothing</td></tr>
<tr><td>Link events</td><td>Not supported, rejected at deployment</td></tr>
<tr><td>Complex gateway</td><td>Deploys, but the engine runs it like an exclusive gateway</td></tr>
<tr><td>Choreographies and conversations</td><td>Not supported as executable elements</td></tr>
</tbody>
</table>
<p>Two rows deserve special attention, because they produce no error. A message end event and a complex gateway pass deployment, so the model looks correct, and only the runtime behaviour differs from what the diagram suggests. To send messages out, Flowable uses a service task or a <code>send-event</code> task, and conditions for joining paths are modelled with an inclusive gateway.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Flowable also adds elements of its own</b></div><p>Beyond the standard, Flowable has extensions that BPMN does not: events that listen for a variable change (variable listener), Event Registry events, the external worker task or the task that starts a CMMN case. Files with these elements are valid BPMN XML, but other engines will not run them.</p></aside>
"""),
],
quiz=[
("Which attribute lets you call a bean method and store its result in a variable?", ["flowable:class", "flowable:expression with flowable:resultVariable", "flowable:delegateExpression", "flowable:field"], 1, "flowable:expression evaluates an expression, for example a method call, and resultVariable stores the result."),
("How many objects of the class does the engine create for a task with flowable:class?", ["One per process instance", "One for that task in the definition, shared by all instances", "One per task execution", "None, the class must be a bean"], 1, "The object is shared, which is why a delegate must not keep instance state in fields."),
("What type is the delegate field into which the engine injects flowable:field?", ["String", "Object", "Expression", "Map"], 2, "Expression handles both a constant and an expression evaluated by getValue(execution)."),
("What do you need for a flowable:type=\"http\" task to work in an application with the process starter?", ["Nothing, it is in the starter", "The flowable-http dependency", "The flowable-rest server", "A commercial licence"], 1, "The HTTP task lives in the separate flowable-http artifact."),
("What does the saveResponseParameters field do in the HTTP task?", ["Stores the request parameters", "Stores the response status, headers and reason in variables", "Turns on retries", "Writes the response to a file"], 1, "Variables such as httpResponseStatusCode and httpResponseHeaders are created."),
("How does Flowable 8.0 run a complex gateway?", ["As the specification says", "Like an exclusive gateway", "It rejects it at deployment", "Like a parallel gateway"], 1, "The model deploys, but the engine treats the complex gateway as exclusive, which is easy to miss."),
("What happens to an end event with a message definition?", ["It sends a message through the Event Registry", "The model is rejected", "It behaves like a plain end event and sends nothing", "It creates a job to send the message"], 2, "Sending has to be modelled with a service task or send-event."),
],
)
