import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm04_code.py'))
code = C['code']

M = dict(
n=4, t="The first process", short="The first process", track="Foundations",
intro="The greeting process from module 3 finished at once. A real process waits: for a person, for another system's answer, for time to pass. In this module we build an order approval process with a Java object as a variable, a user task and a gateway, and then walk through the whole generated REST API: starting, reading, changing variables, completing a task and aborting an instance. We ran every call on a working service, including those that ended in an error, because they teach the most.",
lessons=[
("The order approval process", r"""
<p>The process has five elements: a start event, a script task that computes a discount, the user task "Approve order", an exclusive gateway and two end events. The order is an ordinary Java class in the service's sources:</p>
""" + code('java', C['ORDER']) + r"""
<p>We declare process variables as in module 3, with two new things: the type is our class, and each variable gets a tag (<code>customTags</code>) saying what role it plays in the API:</p>
""" + code('xml', C['VARS']) + r"""
<p>The script uses the <code>order</code> object like any Java variable. The <code>&gt;=</code> sign has to be written as <code>&amp;gt;=</code>, because the script is the content of an XML element:</p>
""" + code('xml', C['SCRIPT']) + r"""
<p>The user task has special inputs: <code>TaskName</code> gives it a technical name, and <code>ActorId</code> names the owner. The expression <code>#{reviewer}</code> takes it from a process variable. Ordinary inputs and outputs carry data between the process and the task, and the condition on the flow out of the gateway is a Java expression:</p>
""" + code('xml', C['USERTASK']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>Typed variables instead of a map</b></div><p>In Camunda process variables are in practice a name–value map, to which a new variable can be added at any time. In jBPM variables are declared in the model, have Java types and become fields of generated classes. A typo in a variable name in a script stops the build, but adding a new variable requires changing the model.</p></aside>
"""),
("Variables as a data model", r"""
<p>From the variable declarations the generator built three classes. Comparing their fields shows what the tags do:</p>
""" + code('java', C['MODELS']) + r"""
<table>
<thead><tr><th>Tag</th><th>In start data (POST)</th><th>In responses</th><th>Example</th></tr></thead>
<tbody>
<tr><td><code>input</code></td><td>Yes</td><td>No</td><td><code>order</code>, <code>reviewer</code></td></tr>
<tr><td><code>output</code></td><td>No</td><td>Yes</td><td><code>discount</code>, <code>approved</code></td></tr>
<tr><td><code>internal</code></td><td>No</td><td>No, it is not even in the model</td><td><code>note</code></td></tr>
<tr><td>no tag</td><td>Yes</td><td>Yes</td><td><code>name</code> and <code>greeting</code> from module 3</td></tr>
</tbody>
</table>
<p>In practice the tags are the process's API contract. The client sends only the input data and receives only the result, and working variables such as <code>note</code> do not leak out. Sending an output variable at start does not cause an error: the <code>approved</code> field in the start data was silently ignored, as the next lesson shows.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Tag every variable</b></div><p>A variable without a tag is both an input and an output, so the client can set it at start and always sees it. It is better to decide deliberately for each variable whether it is an input, a result or an internal detail. Then the generated API says exactly what it should.</p></aside>
"""),
("Starting and reading instances", r"""
<p>We started three instances: a plain one, one with a business key and one with an extra <code>approved</code> field that the client should not set:</p>
""" + code('text', C['START']) + r"""
<ol>
<li><strong>A 201 response with a <code>Location</code> header.</strong> The address of the new instance contains its id, and the response body already holds the result of the work done up to the first wait state: the discount is computed, because the script ran within the same request.</li>
<li><strong>A business key as a parameter.</strong> <code>?businessKey=ORD-200</code> stores your own identifier next to the technical one. It is useful in Data Index and in events, but the process REST does not let you search by it.</li>
<li><strong>An output variable in the start data was skipped.</strong> The third instance has <code>approved: null</code>, although we sent <code>true</code>.</li>
</ol>
<p>Reading works on the list, on a single instance and on an instance's tasks:</p>
""" + code('text', C['READ']) + r"""
<p>The task list depends on the user: <code>anna</code> sees the task, <code>bob</code> gets an empty list. The <code>user</code> parameter is only a declaration here; in module 19 a real identity from a token replaces it. Searching by business key returns 404, because the path accepts only the instance id.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>The process REST knows only active instances</b></div><p>The list under <code>/approval</code> contains instances that are still running. Once completed or aborted, an instance disappears from this API and reading it returns 404. History, search by business key and browsing completed instances are the job of Data Index in module 14.</p></aside>
"""),
("Changing, completing a task and aborting", r"""
<p>The generated API lets you change the variables of a running instance in two ways. We tried both on an instance waiting for approval:</p>
""" + code('text', C['CHANGE']) + r"""
<table>
<thead><tr><th>Call</th><th>What happened</th><th>Conclusion</th></tr></thead>
<tbody>
<tr><td><code>PATCH</code> with <code>discount</code></td><td>The discount stayed 0.05</td><td>PATCH accepts only input variables; you cannot change an output variable from outside</td></tr>
<tr><td><code>PUT</code> with <code>reviewer</code> and <code>order</code></td><td>The discount changed to <code>null</code></td><td>PUT replaces the whole model; whatever is missing from the request is cleared</td></tr>
<tr><td>Task list after PUT</td><td>The task still belongs to <code>anna</code>, with the old amount</td><td>The task copied the data and the owner when it was activated; changing process variables does not touch it</td></tr>
</tbody>
</table>
<p>A task is completed with a <code>POST</code> on the path with the task name and its id, with the result in the body. First we tried as <code>bob</code>, then as <code>anna</code>, and finally we aborted another instance:</p>
""" + code('text', C['COMPLETE']) + r"""
<p>Completion by the right person took the instance through the gateway to the end, so the next read returned 404. <code>DELETE</code> aborts the instance and returns its last state. The attempt to complete someone else's task, however, ended with a 500, although it is a client error, not a server error. An add-on that translates engine exceptions into HTTP codes helps:</p>
""" + code('xml', C['HANDLER']) + r"""
""" + code('text', C['FORBIDDEN']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>A task API in two places</b></div><p>In Camunda tasks are handled by one general API (the engine REST in C7, the Tasklist API in C8). In jBPM each process has its own paths to its tasks, with typed data, and alongside there is the general <code>/usertasks</code> API shared by all processes of the service. Module 7 covers the general API and the task life cycle.</p></aside>
"""),
("When a start fails", r"""
<p>Finally we sent a start request with no data at all. The script got <code>null</code> instead of an order and threw an exception. The response was clear, but the instance list was not:</p>
""" + code('text', C['FAIL']) + r"""
<p>One request left four instances. We found the reason in the generated resource:</p>
""" + code('java', C['RETRY']) + r"""
<ol>
<li><strong>The generator adds <code>@Retry</code>.</strong> By default SmallRye Fault Tolerance retries the method three times, so an exception in the process means four start attempts.</li>
<li><strong>Each attempt creates a new instance.</strong> Without persistence there is nothing to roll back, so all four stayed in memory in an error state.</li>
<li><strong>Retrying makes sense for transient errors.</strong> A write conflict in the database under parallel requests may succeed on the second attempt. An error in the data or in a script never will.</li>
</ol>
<p>A property read by the generator at build time switches retrying off:</p>
""" + code('properties', C['RETRY_FIX']) + r"""
""" + code('text', C['RETRY_AFTER']) + r"""
<p>After the rebuild the resource no longer has <code>@Retry</code>, and a failed start leaves one instance. The management add-on from module 2 shows the cause under <code>/management/.../error</code>; in module 15 we learn to repair and retry such instances.</p>
<table>
<thead><tr><th>Call</th><th>Code</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td><code>POST /approval</code></td><td>201</td><td>Instance created, the body holds the result up to the first wait state</td></tr>
<tr><td><code>GET /approval/{id}</code></td><td>200 / 404</td><td>Active instance, or unknown, completed or aborted</td></tr>
<tr><td><code>PATCH</code>, <code>PUT</code></td><td>200</td><td>Change some input variables, or replace the whole model</td></tr>
<tr><td><code>POST .../ApproveOrder/{taskId}?user=</code></td><td>200 / 403</td><td>Complete a task; 403 only with the exception handler add-on (500 without it)</td></tr>
<tr><td><code>DELETE /approval/{id}</code></td><td>200</td><td>Abort the instance</td></tr>
<tr><td>Bad data</td><td>400 / 500</td><td>400 for a wrong type in JSON, 500 with <code>failedNodeId</code> for an exception in the process</td></tr>
</tbody>
</table>
"""),
],
quiz=[
("What does the output tag on a process variable do?", ["The variable is accepted at start", "The variable is returned in responses but not accepted at start", "The variable is hidden", "The variable is written to a file"], 1, "That is why approved sent at start was ignored."),
("What is missing from the generated ApprovalModel?", ["order", "note, because it is internal", "discount", "id"], 1, "Internal variables do not reach the API model."),
("What did PUT without the discount field return?", ["A 400 error", "The model with discount set to null", "An unchanged model", "A new instance"], 1, "PUT replaces the whole model."),
("What happened to the task after changing reviewer with PUT?", ["It moved to bob", "It still belonged to anna, because the owner was fixed at activation", "It was cancelled", "It was completed"], 1, "A task copies its data when it is activated."),
("Which code did bob get when completing someone else's task without the exception handler add-on?", ["403", "500", "404", "200"], 1, "Only kie-addons-quarkus-rest-exception-handler turns it into 403."),
("Why did one failed start request leave four instances?", ["The client sent it four times", "The generated resource has @Retry, and each attempt creates a new instance", "That is how the gateway works", "A Data Index error"], 1, "kogito.faultToleranceEnabled=false removes @Retry."),
("What does GET return for a completed instance?", ["Its final state", "404, because the process REST knows only active instances", "An empty list", "500"], 1, "History comes from Data Index."),
],
)
