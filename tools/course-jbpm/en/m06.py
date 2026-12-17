import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm06_code.py'))
code = C['code']

M = dict(
n=6, t="Gateways, events and subprocesses", short="Gateways and subprocesses", track="Modelling and execution",
intro="This module walks through the elements that give a process its shape: exclusive, parallel and inclusive gateways, the embedded subprocess, a call activity that starts another process, signals and the event-based gateway. We checked all of them on three processes in one service, including the edge cases: a gateway where no condition matches, a signal sent to a completed instance and the complex gateway, which jBPM does not support. At the end we collect what from BPMN works in Apache KIE 10.2.",
lessons=[
("The exclusive gateway and the default flow", r"""
<p>The <code>fulfil</code> process chooses a shipping method. The exclusive gateway has one flow with a condition and one default flow, named by the <code>default</code> attribute on the gateway itself:</p>
""" + code('xml', C['XOR']) + r"""
<ol>
<li><strong>The condition is a Java expression.</strong> It must return a boolean with a <code>return</code> statement and has access to process variables. The <code>express != null</code> check protects against a missing variable, because a <code>Boolean</code> can be <code>null</code>.</li>
<li><strong>The default flow has no condition.</strong> The engine takes it when no other condition holds. When started with an empty JSON body, the process went exactly that way.</li>
<li><strong>The order of conditions does not matter for a correct model.</strong> The conditions of an exclusive gateway should exclude each other; if two of them hold, the model is ambiguous even if the engine picks something.</li>
</ol>
<p>We checked what happens without a default flow on a separate <code>nomatch</code> process with the conditions “above 1000” and “below 100”:</p>
""" + code('text', C['NOMATCH']) + r"""
<p>An amount of 500 matches neither condition, so the start ended with status 400 and the gateway's id. The instance was still created, though, and stayed on the list in an error state, just as in module 4.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Every exclusive gateway gets a default flow</b></div><p>Even if the conditions cover every case today, tomorrow someone adds a new order type. A default flow to a “resolve manually” task or to an error event turns an unforeseen case into a handled path instead of a stuck instance.</p></aside>
"""),
("Parallel and inclusive gateways", r"""
<p>Next, the <code>fulfil</code> process packs the order and issues the invoice in parallel, and then adds the options the customer ticked. The inclusive gateway starts every branch whose condition holds, and the default branch when none does:</p>
""" + code('xml', C['PARALLEL']) + r"""
<p>Each script appends its name to the <code>log</code> variable, so the response shows the path taken. Three calls with different data:</p>
""" + code('text', C['RUNS']) + r"""
<table>
<thead><tr><th>Observation</th><th>What it means</th></tr></thead>
<tbody>
<tr><td>Both parallel branches ran within one request, one after the other</td><td>The parallel gateway does not create threads. The branches are logically independent, but the engine walks them in turn on the same thread</td></tr>
<tr><td>Once “Pack > Invoice”, once “Invoice > Pack”</td><td>Branch order is not guaranteed. Code in a branch must not assume the other one has already run</td></tr>
<tr><td>With two options ticked, both inclusive branches ran</td><td>The joining gateway waited for both before the process moved on</td></tr>
<tr><td>With no options, “No extras” ran</td><td>The default flow of an inclusive gateway works the same way as on an exclusive one</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>Same semantics, different expressions</b></div><p>Gateways behave according to the specification just as in Camunda and Flowable, including the lack of real parallelism without wait states. The expressions differ: in Camunda 7 and Flowable you write JUEL, in Camunda 8 FEEL, and in jBPM Java code with <code>return</code>. When you move models across, the conditions have to be rewritten.</p></aside>
"""),
("Embedded subprocess and call activity", r"""
<p>The <code>review</code> process begins with an embedded subprocess, “Quality check”. Such a subprocess is part of the parent model: it sees the parent's variables and has no API of its own.</p>
""" + code('xml', C['SUB']) + r"""
<p>Then a call activity starts a separate process, <code>notify</code>. Data is passed explicitly: the parent's <code>customer</code> variable goes into the child's <code>message</code> variable, and the child's <code>receipt</code> result comes back to the parent:</p>
""" + code('xml', C['CALL']) + r"""
""" + code('text', C['SUB_RUN']) + r"""
<ol>
<li><strong><code>waitForCompletion="true"</code></strong> makes the parent wait for the child to finish and only then take its results. In our example the child finished immediately, so the result was ready within the same request.</li>
<li><strong><code>independent="false"</code></strong> ties the child's life cycle to the parent, so aborting the parent aborts the child as well.</li>
<li><strong>The child is a full process.</strong> It has its own generated REST API and disappears from the list when it completes, like any instance.</li>
</ol>
<p>A public API on a child process is not always wanted. The <code>processType="Private"</code> attribute removes the start method:</p>
""" + code('text', C['PRIVATE']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>A private process still has part of its API</b></div><p>After the process was marked private, only <code>POST</code> disappeared. Reading, changing variables and aborting an instance with <code>DELETE</code> remained. If the child should not be reachable from outside at all, you have to secure it with permissions (module 19).</p></aside>
"""),
("Signals and the event-based gateway", r"""
<p>After notifying the customer, the process waits for one of two events: the parcel being picked up or a cancellation. The event-based gateway picks whichever arrives first:</p>
""" + code('xml', C['SIGNALS']) + r"""
<p>For every signal the process can wait for, the generator created a separate REST path:</p>
""" + code('text', C['SIG_API']) + r"""
""" + code('text', C['SIG_RUN']) + r"""
<p>The <code>pickedUp</code> signal took the instance along the “Mark shipped” branch to the end. A second signal to the same, now completed instance got a 412 response. The generated code shows where that status comes from:</p>
""" + code('java', C['SIG_SRC']) + r"""
<ol>
<li><strong>412 means “the instance is not waiting for this right now”.</strong> You get the same when the instance has not reached the event yet or has already taken another branch of the event-based gateway.</li>
<li><strong>The request body is optional.</strong> The value sent in the body is the signal's data; it can be stored in a variable through the event's output.</li>
<li><strong>A REST signal targets one instance.</strong> The path contains the id, so the caller must know it. Events that have to find the right instance on their own are correlated messages, covered in module 10.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>A signal addressed to an instance</b></div><p>In Camunda a signal sent through the API is by default broadcast to every instance waiting for it. jBPM's generated REST sends the signal to one named instance, so it behaves more like a message with an explicit target than a broadcast.</p></aside>
"""),
("What from BPMN works in Apache KIE 10.2", r"""
<p>jBPM does not support the whole BPMN 2.0 specification, and neither does any other engine. The table below collects the elements we ran on version 10.2.0 in this course, and those we cover in later modules:</p>
<table>
<thead><tr><th>Element</th><th>Status</th><th>Where</th></tr></thead>
<tbody>
<tr><td>Start and end events, script, service, user and custom tasks</td><td>Works</td><td>Modules 3–5</td></tr>
<tr><td>Exclusive, parallel and inclusive gateways, with a default flow</td><td>Works</td><td>Lessons 1–2</td></tr>
<tr><td>Event-based gateway, intermediate signal event</td><td>Works, with a REST path per signal</td><td>Lesson 4</td></tr>
<tr><td>Embedded subprocess, call activity</td><td>Works</td><td>Lesson 3</td></tr>
<tr><td>Timers, boundary events</td><td>Covered later</td><td>Module 8</td></tr>
<tr><td>Error events, compensation</td><td>Covered later</td><td>Module 9</td></tr>
<tr><td>Message events</td><td>Covered later</td><td>Module 10</td></tr>
<tr><td>Complex gateway</td><td>Does not work: the build fails</td><td>Below</td></tr>
</tbody>
</table>
<p>The complex gateway does not pass the generator's validation:</p>
""" + code('text', C['COMPLEX']) + r"""
<p>This is good news in bad packaging: a model with an unsupported element never reaches production, because the build stops it. The message can be unclear, though, as with “Split has no type” here, so it pays to know the list of supported elements before you start modelling.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>Model multi-instance activities in the editor</b></div><p>The engine has multi-instance activities, but they need an exact structure of inputs that the editor generates. Our two attempts to write it by hand in XML failed: once the subprocess ran only once with an empty item, once the generated code did not compile. If you need a loop over a collection, draw it in the Apache KIE editor and check it with a test (module 17).</p></aside>
"""),
],
quiz=[
("How is the default flow of an exclusive gateway marked in jBPM?", ["With a return true condition", "With the default attribute on the gateway", "By the flow's name", "It cannot be"], 1, "The default flow has no condition."),
("What did the start return when no gateway condition matched and there was no default flow?", ["201", "400 with a message about no valid outgoing connection", "The instance waited", "404"], 1, "The instance stayed on the list in an error state."),
("What did the changing order of Pack and Invoice show?", ["An engine bug", "The order of parallel branches is not guaranteed", "Branches run on separate threads", "The joining gateway does not work"], 1, "The engine walks the branches in turn on one thread."),
("How does data reach a process started by a call activity?", ["The child sees all the parent's variables", "Through explicit input and output mapping", "Through the Data Index", "Through a signal"], 1, "customer became message, and receipt came back to the parent."),
("What does processType=\"Private\" remove?", ["The whole REST API of the process", "Only the POST start method", "The Data Index", "Signals"], 1, "Reading, changing and DELETE remained."),
("What does status 412 mean when sending a signal?", ["A server error", "The instance is not waiting for this signal right now", "Missing permissions", "A wrong process name"], 1, "For example when it has already completed."),
("What happened to a model containing a complex gateway?", ["It worked like an inclusive one", "The build failed with a validation error", "The engine skipped it", "It worked unchanged"], 1, "The message was: Split has no type."),
],
)
