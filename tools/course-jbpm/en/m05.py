import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm05_code.py'))
code = C['code']

M = dict(
n=5, t="Service tasks and scripts", short="Service tasks", track="Modelling and execution",
intro="A process does nothing by itself: it hands work to code and to other systems. jBPM offers four tools for this: a service task that calls a Java bean, a ready-made task that calls REST, a custom work item handler and a script task. In this module we build a shipping process that uses all four, and one of its steps waits for a carrier's answer that arrives in a separate call. We also check what happens when each of these tools fails.",
lessons=[
("Four ways of doing work", r"""
<p>The <code>shipping</code> process takes an order, checks stock, gets a quote from a carrier, books a pickup and writes the result to the log. Each step does its work with a different tool:</p>
<table>
<thead><tr><th>Step</th><th>BPMN element</th><th>Who does the work</th><th>When to use it</th></tr></thead>
<tbody>
<tr><td>Check stock</td><td>Service task, <code>implementation="Java"</code></td><td>A CDI bean method in the service</td><td>Business logic and calls to other systems through your own code</td></tr>
<tr><td>Get quote</td><td>Task with <code>drools:taskName="Rest"</code></td><td>The built-in HTTP client</td><td>A simple REST call without writing code</td></tr>
<tr><td>Book carrier</td><td>Task with a custom name, <code>BookCarrier</code></td><td>A work item handler registered in the service</td><td>A custom task type, asynchronous work, reusable integrations</td></tr>
<tr><td>Log result</td><td>Script task</td><td>Java code written into the model</td><td>Short calculations and variable assignments</td></tr>
</tbody>
</table>
<p>A single start call went through the first three steps within the same HTTP request and stopped at the pickup booking, which waits for the carrier:</p>
""" + code('text', C['RUN']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>Closer to Camunda 7 than to Camunda 8</b></div><p>A service task calling a bean resembles a <code>JavaDelegate</code> or an expression in Camunda 7: the work happens in the same Java process and the same request. There is no counterpart to Camunda 8's job worker, which fetches work from the engine by itself; the closest thing is a work item handler that hands the work outside and waits for an answer.</p></aside>
"""),
("A service task calling a bean", r"""
<p>A service task points to an interface operation, and the interface points to a Java class. These declarations live at the definitions level, outside the process:</p>
""" + code('xml', C['IFACE']) + r"""
<p>The class is an ordinary CDI bean. The generator creates a handler class for the task that injects this bean and calls the <code>check</code> method with the <code>Parameter</code> input, storing the result in the <code>Result</code> output:</p>
""" + code('java', C['STOCK']) + r"""
<ol>
<li><strong>The input and output names are conventional.</strong> A single method argument goes into the input named <code>Parameter</code>, and the return value into <code>Result</code>. Mapping to process variables is done from there with data associations.</li>
<li><strong>Types are checked at build time.</strong> The generated handler class casts the input to <code>Order</code> and calls the method directly, so changing the method signature without changing the model stops compilation.</li>
<li><strong>The bean can use everything Quarkus offers.</strong> A REST client, database access, configuration, metrics: a service task is simply a call to your code.</li>
</ol>
<p>An exception in the bean stops execution and returns to the client as an error with the node id:</p>
""" + code('text', C['FAIL']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>Work in a bean happens in the client's request</b></div><p>The client that started the process waits until all steps up to the first wait state have run. A slow call in a service task lengthens the API response time, and its error becomes an error starting the process. Long or unreliable operations are better handed to a work item handler that works asynchronously (lesson 4), or handled with an error event (module 9).</p></aside>
"""),
("A REST call without code", r"""
<p>For simple HTTP calls jBPM has a ready-made work item handler named <code>Rest</code>, available without extra dependencies. The task gives the address, the method and parameters, and input values can be placed in the address in curly braces:</p>
""" + code('xml', C['REST']) + r"""
<p>In our example a resource in the same service pretends to be the carrier. The <code>customer</code> input takes its value from an object field through the expression <code>#{order.customer}</code>, and the JSON response goes into a variable of type <code>java.util.Map</code>:</p>
""" + code('java', C['CARRIER']) + r"""
<p>The first call in lesson 1 returned the quote as the map <code>{"customer":"ACME","price":19.9}</code>. When the carrier answered with a 500, the process stopped execution at this task:</p>
""" + code('text', C['REST_FAIL']) + r"""
<table>
<thead><tr><th></th><th><code>Rest</code> task</th><th>Service task with your own client</th></tr></thead>
<tbody>
<tr><td>Code</td><td>None, everything is in the model</td><td>A bean with the Quarkus REST client</td></tr>
<tr><td>Result</td><td>A map or a simple type</td><td>Your own typed class</td></tr>
<tr><td>Authentication, retries, timeouts</td><td>The handler's basic parameters</td><td>Full control in code and configuration</td></tr>
<tr><td>Testing</td><td>Needs a stand-in HTTP server</td><td>The bean can be replaced</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>The Rest task for a prototype, a bean for production</b></div><p>The <code>Rest</code> task lets you connect a process to an existing API quickly. When the call needs a token, retries, error mapping or a typed response, move it into a bean: the model stays readable, and behaviour under failure is under your control.</p></aside>
"""),
("A custom work item handler and asynchronous work", r"""
<p>A task with any name in <code>drools:taskName</code> is executed by the handler registered under that name. Our handler does not finish the work straight away: it logs what is needed and returns an empty result, so the task stays active:</p>
""" + code('java', C['HANDLER']) + r"""
""" + code('xml', C['TASK_XML']) + r"""
<p>The instance waits at this step just as at a user task, and it even appears in the instance's task list:</p>
""" + code('text', C['WAITING']) + r"""
<p>When the carrier confirms the booking, it calls our callback resource. The resource injects the process by name, finds the instance and completes the work item with a result:</p>
""" + code('java', C['CALLBACK']) + r"""
""" + code('text', C['CALLBACK_RUN']) + r"""
<p>Status 2 means a completed instance. The script at the end of the process saw the tracking number, and a second callback got 404, because the instance no longer exists.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>Your own code cannot see the generated classes</b></div><p>The first version of the callback resource used the type <code>Process&lt;ShippingModel&gt;</code> and did not compile:</p>""" + code('text', C['COMPILE_FAIL']) + r"""<p>The Maven compiler compiles your classes before Quarkus runs the Kogito generator, so <code>ShippingModel</code> does not exist yet. The general type <code>Process&lt;? extends Model&gt;</code> and a map of variables instead of the generated class help.</p></aside>
<p>Finally we checked what happens when the handler is not registered. The build and startup passed without warnings, and the error appeared only at the first instance that reached the task:</p>
""" + code('text', C['NO_HANDLER']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>Like an external task, but without a queue</b></div><p>Such a handler resembles an external task in Camunda 7 or a job in Camunda 8: the engine stops and waits for someone to report a result. The difference is the direction. There the worker asks the engine for work; here the engine calls the handler, and the handler has to pass the work on, for example through a queue or a call to another system, and accept the answer through its own API.</p></aside>
"""),
("Script tasks and where to put logic", r"""
<p>A script task runs Java code written into the model. Process variables are available in it by name, and writing is done with <code>kcontext.setVariable</code>, as in modules 3 and 4:</p>
""" + code('xml', C['SCRIPT']) + r"""
<p>Scripts are convenient, because they need no separate class, and the generator checks them at build time. They do have drawbacks that grow with the process, however: code inside XML is hard to read in a change review, it cannot be tested separately or have dependencies injected, and characters such as <code>&lt;</code> and <code>&amp;</code> have to be encoded.</p>
<table>
<thead><tr><th>Kind of logic</th><th>Where to put it</th><th>Why</th></tr></thead>
<tbody>
<tr><td>Assigning a variable, building a string, a simple calculation</td><td>A script task or a data association</td><td>One or two lines read together with the model</td></tr>
<tr><td>A business rule with many cases</td><td>A DMN table or Drools rules</td><td>It can be shown to the business and tested separately (modules 11 and 12)</td></tr>
<tr><td>A call to another system</td><td>A service task with a bean</td><td>Types, tests, error handling, configuration</td></tr>
<tr><td>Long work, or work that depends on an outside answer</td><td>A work item handler with a callback, or a message event</td><td>The process waits without blocking the request (module 10)</td></tr>
<tr><td>A gateway condition</td><td>An expression on the flow</td><td>Short, checked at build time</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>A script should not call anything</b></div><p>If a script starts connecting to a database, sending messages or grows past a few lines, it is a sign that it should become a bean and a service task. The model then shows what the process does, and the code shows how.</p></aside>
"""),
],
quiz=[
("What is the input called that receives the method argument in a Java service task?", ["Input", "Parameter", "Argument", "Data"], 1, "The method's result goes into the Result output."),
("What did the API return when the bean in a service task threw an exception?", ["200 with an empty result", "500 with failedNodeId pointing to the task", "The instance waited", "404"], 1, "The exception stops execution within the start request."),
("Where did the Rest task's response go?", ["To a file", "To a variable of type java.util.Map", "To Data Index", "Nowhere"], 1, "The Result output holds the parsed JSON."),
("What does a handler that returns Optional.empty() do?", ["Completes the task with an empty result", "Leaves the work item active until someone completes it", "Aborts the instance", "Throws an exception"], 1, "This is how asynchronous work is built."),
("How did the callback resource complete the work item?", ["Through the Data Index REST", "Through process.instances().findById(...) and completeWorkItem", "By restarting the service", "With a script"], 1, "The instance moved to status 2."),
("When did the missing BookCarrier handler registration surface?", ["At compile time", "Only when an instance reached the task", "At service startup", "Never"], 1, "The build and startup passed without warnings."),
("Why did Process<ShippingModel> not compile in your own code?", ["Wrong process name", "Kogito classes are generated after your code is compiled", "A missing dependency", "A typo"], 1, "Process<? extends Model> helps."),
],
)
