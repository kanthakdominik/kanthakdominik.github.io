import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm13_code.py'))
code = C['code']

M = dict(
n=13, t="REST API and external workers", short="REST and workers", track="Integrations",
intro="The Flowable REST server and its APIs, starting processes and querying over REST, tasks for external workers, a Java worker with the Spring Boot starter and a Python worker on plain HTTP, and finally security: privileges, the Docker image's default settings and what not to expose to the world.",
lessons=[
("The REST server and its APIs", r"""
<p>The <code>flowable/flowable-rest</code> image you started in module 3 is a ready Spring Boot application with all engines and their REST APIs. Each engine has its own path under the shared <code>/flowable-rest</code> context. You get the same structure in your own application when you add the <code>flowable-spring-boot-starter-rest</code> starter, only without the ready-made user and the sample processes.</p>
""" + code('text', C['APIS']) + r"""
<p>The handiest starting point is <code>/flowable-rest/docs/</code>. The Swagger UI page shows every endpoint with its parameters and lets you call it from the browser. While learning, it is faster to check a parameter name there than to search the documentation for it.</p>
<h4>Common rules</h4>
<p>All lists share the same envelope: the data in <code>data</code>, and next to it the total number of results and the paging parameters. The default page size is 10. Forget that and you silently get the first ten results and think that is everything in the system.</p>
""" + code('text', C['PAGE']) + r"""
<p>Errors come back with an HTTP code and a short JSON body whose <code>exception</code> field holds the message from the engine. It is the same text you would see in a Java exception, so it is easy to find in the server logs:</p>
""" + code('text', C['ERR']) + r"""
<table>
<thead><tr><th>Code</th><th>When</th></tr></thead>
<tbody>
<tr><td>400</td><td>A bad request body, or a missing definition, variable or element</td></tr>
<tr><td>401</td><td>Not logged in, or a wrong password</td></tr>
<tr><td>403</td><td>The user lacks the privilege, or the worker does not hold the job's lock</td></tr>
<tr><td>404</td><td>No resource with that id</td></tr>
<tr><td>409</td><td>A state conflict, for example a task already claimed by someone else</td></tr>
</tbody>
</table>
"""),
("Processes and tasks over REST", r"""
<p>Starting an instance takes one request. You pass variables as a list of objects with a name, a value and an optional type. Without a type the server guesses it from the JSON: text gives <code>string</code>, a whole number <code>integer</code>, a boolean <code>boolean</code>. Dates need the <code>date</code> type, otherwise they stay plain text. The <code>returnVariables</code> parameter adds the variables to the response.</p>
""" + code('json', C['START']) + r"""
<p>Simple filters go in the URL of a GET request, but conditions on variables need the <code>query/...</code> endpoints, called with POST. Each condition has a variable name, a value, an operation (<code>equals</code>, <code>notEquals</code>, <code>greaterThan</code>, <code>lessThan</code>, <code>like</code> and others) and a type. A task query can include the process variables right away, which saves a second call for each task in the list:</p>
""" + code('text', C['QUERY']) + r"""
<p>A task is completed with a request carrying the <code>complete</code> action and optional variables. The same endpoints handle the <code>claim</code>, <code>delegate</code> and <code>resolve</code> actions from module 7.</p>
""" + code('text', C['COMPLETE']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>REST does not check who completes a task</b></div><p>The REST API only checks whether the user may access the API. It does not check whether the task is assigned to them or whether they belong to a candidate group. In the test, user <code>bob</code> completed a task he had never seen on his list. The Java API from module 7 behaves the same way. Access control for tasks therefore belongs to the application in front of the engine, and it comes back in the last lesson of this module.</p></aside>
"""),
("A task for an external worker", r"""
<p>The service task from module 6 runs Java code in the same process as the engine. A task of type <code>external-worker</code> works the other way round: the engine only stores a job with a topic, and the work is done by a separate program that fetches the job over REST. The worker can be written in any language, deployed separately and scaled independently of the engine. The engine does not need the worker's address, because the worker connects to the engine.</p>
""" + code('xml', C['BPMN']) + r"""
<p>The life of one job looks like this:</p>
<ol>
<li>The instance reaches the task, and the engine stores a job with the topic <code>stock</code> and stops there.</li>
<li>The worker asks for jobs on the topic, giving its id and a lock duration. The engine returns the jobs together with all the instance variables and locks them for that time.</li>
<li>The worker does the work and sends back one of three results: success with variables, a BPMN error with a code, or a technical failure.</li>
<li>The engine accepts the result and creates an ordinary asynchronous job that moves the instance on. In the test, the user task after the worker task appeared only after a moment, not in the response to the <code>complete</code> call.</li>
</ol>
""" + code('text', C['ACQUIRE']) + code('text', C['RESULTS']) + r"""
<p>The lock belongs to a specific worker. A second worker does not get a locked job, and an attempt to complete it with another id ends in a 403:</p>
""" + code('text', C['WRONG']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>An expired lock does not come back at once</b></div><p>When a worker dies in the middle of the work, the job returns to the pool after its lock expires. That does not happen at the moment of expiry, though, but at a periodic sweep of expired jobs. In the tests, a job locked for 5 seconds was available again only after several tens of seconds, and the <code>retryTimeout</code> parameter of a failure behaved the same way. Treat both values as a minimum, not an exact time.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>External tasks</b></div><p>Camunda 7 has the same idea under the name external task, with a <code>fetchAndLock</code> operation that can wait for new tasks (long polling). Fetching jobs in Flowable answers at once, with an empty list too, so the worker polls the engine every so often. In Camunda 7 the worker chooses which variables to fetch. Flowable 8.0 sent all instance variables in the tests.</p></aside>
"""),
("A Java worker with Spring Boot", r"""
<p>Flowable ships a worker client in separate artifacts in the <code>org.flowable.client</code> group. Version 2.0.0 came out together with Flowable 8.0 and is built on Spring Boot 4 and Jackson 3. The worker application contains no engine and no database: it only talks to the server's <code>external-job-api</code>.</p>
""" + code('xml', C['POM']) + code('yaml', C['YAML']) + r"""
<p>Without an address and credentials the application will not start. The client's default address points to Flowable's trial cloud, not to <code>localhost</code>, so always set it explicitly. The worker itself is a method annotated with <code>@FlowableWorker</code>. The client polls the engine in the background, locks jobs and calls the method for each of them, and sends the result built with <code>WorkerResultBuilder</code> back to the engine:</p>
""" + code('java', C['JAVA']) + r"""
<p>A test run with four instances, two of them broken on purpose:</p>
""" + code('text', C['JAVA_LOG']) + r"""
<ol>
<li>Success and the BPMN error work just as over REST. The variable added to the BPMN error reached the instance, so the error path knows which item is missing.</li>
<li>An exception thrown from the method does not stop the worker. The client reports it as a failure, the engine lowers the retry counter, and after the third attempt the job goes to the dead letter jobs with a message describing the method that threw.</li>
<li>A failure with <code>retries(2)</code> sets the counter to 2 on every report. A worker that always returns the same constant retries the job forever. The code above has no retry count, so the engine lowers the counter itself and after a few failures the job waits in the dead letter jobs for a person.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>A business error is bpmnError, an outage is failure</b></div><p>An item out of stock is a normal situation that the model handles with its own path. A warehouse that is down is an outage worth retrying and, after a few attempts, showing to a person. Mixing the two up gives you either a process that spins in retries because an item is out of stock, or an "out of stock" path taken because of a brief network outage.</p></aside>
"""),
("A worker in another language", r"""
<p>The worker API is a handful of HTTP requests with JSON, so a worker can be written in any language that has an HTTP client. The Python example below uses only the standard library and was run against the same server as the Java worker. Two process instances went to approval and to the out-of-stock path respectively.</p>
""" + code('python', C['PY']) + r"""
<p>A few details you have to take care of yourself, because in Java the client does them:</p>
<table>
<thead><tr><th>Concern</th><th>What to do</th></tr></thead>
<tbody>
<tr><td>Empty job list</td><td>Wait before the next request, or the worker floods the server.</td></tr>
<tr><td>Exception while handling a job</td><td>Report <code>fail</code> with a message. Otherwise the job comes back only after the lock expires, with no record of what happened.</td></tr>
<tr><td>Retry count</td><td>Do not send the <code>retries</code> field unless you mean to set the counter. Without it the engine lowers the counter by one.</td></tr>
<tr><td>Lock duration</td><td>Longer than the longest piece of work. If the lock expires mid-way, a second worker can get the job.</td></tr>
<tr><td>Variable types</td><td>Give the type for dates and for numbers that must have a specific type.</td></tr>
</tbody>
</table>
<p>When the retry counter reaches zero, the job becomes a dead letter job and does not return to workers on its own. You will see it in the management API, with the message from the last failure, and move it back with one request:</p>
""" + code('text', C['DEAD']) + r"""
<p>The same operation exists in the Java API as <code>moveDeadLetterJobToExecutableJob</code>, known from module 8. In production, an alert on the number of dead letter jobs is worth having, because nothing else will tell you that some worker has reported nothing but failures for an hour.</p>
"""),
("Securing the REST API", r"""
<p>The REST server logs users in with HTTP basic authentication against the users of the IDM engine. An account alone is not enough. Access comes from the <code>access-rest-api</code> privilege, and the Actuator needs <code>access-admin</code>. A test with a fresh user showed how broad the first one is:</p>
""" + code('text', C['PRIV']) + r"""
<p>So one privilege opens the whole API: deploying models, managing jobs, users and privileges, completing any task. There are no roles such as "read only" or "worker only". The response to creating a user also contained the password sent in the request, so do not write such responses to logs.</p>
<h4>The image's defaults</h4>
<p>The Docker image is prepared for learning. Inside it has a settings file, and several of its values must change before any shared use:</p>
""" + code('properties', C['DEFAULTS']) + r"""
<table>
<thead><tr><th>Setting</th><th>Risk</th></tr></thead>
<tbody>
<tr><td>Administrator <code>rest-admin</code> with password <code>test</code></td><td>Known to anyone who has read the documentation.</td></tr>
<tr><td>Sample definitions</td><td>Demo processes in a production database.</td></tr>
<tr><td><code>rest.variables.allow.serializable=true</code></td><td>Accepting serialized Java objects over REST, the classic route for deserialization attacks.</td></tr>
<tr><td>All Actuator endpoints</td><td>Environment variables, beans and a thread dump for anyone with <code>access-admin</code>.</td></tr>
</tbody>
</table>
<p>All of these values can be overridden with environment variables, following the usual Spring Boot rules:</p>
""" + code('yaml', C['COMPOSE_SEC']) + r"""
<ol>
<li>Do not expose <code>flowable-rest</code> directly to the internet or to users' browsers. Put your own application or an API gateway in front of it, one that knows who may see and complete which task.</li>
<li>Give each kind of worker its own account. It will not limit its privileges, but the logs and history show who did what, and a leaked password of one worker does not require changing all of them.</li>
<li>Turn off Java object serialization over REST, and leave in the Actuator only what monitoring uses.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Flowable REST is an admin API</b></div><p>The REST API gives full power over the engine to anyone who has access. Treat it like a database: reachable by trusted services in the internal network, not like a public application API.</p></aside>
"""),
],
quiz=[
("How many results does a REST list return when you do not pass size?", ["All of them", "10", "50", "100"], 1, "The total field says how many there really are; without paging it is easy to miss the rest."),
("How do you add a condition on a variable's value when searching for instances?", ["A GET parameter variable=sku:B-2", "A POST to query/process-instances with a variables list and an operation", "It cannot be done over REST", "Through idm-api"], 1, "The query endpoints take conditions with a name, value, operation and type."),
("What happens after complete is called for an external worker job?", ["The instance moves on in the same request", "The engine creates an async job that moves the instance on", "The job goes back to the pool", "Nothing, a second step is needed"], 1, "In the test the user task appeared only after a moment."),
("What does the server return when a worker that does not hold the lock tries to complete a job?", ["200", "404", "403", "409"], 2, "Message: worker does not hold a lock on the requested job."),
("What does failure().retries(2), returned on every failure, do?", ["Two attempts, then a dead letter job", "It sets the counter to 2 each time, so the job retries forever", "It doubles the lock duration", "It ends the instance"], 1, "Without retries the engine lowers the counter by one itself."),
("How does bpmnError differ from failure in a worker?", ["No difference", "bpmnError is a business situation handled in the model, failure is an outage to retry", "failure ends the instance", "bpmnError only works in Java"], 1, "Out of stock is bpmnError, a warehouse that is down is failure."),
("What did the access-rest-api privilege give a user?", ["Read only", "Only tasks assigned to them", "The whole API: deployments, management, IDM, completing any task", "Access to the Actuator"], 2, "The Actuator needs access-admin; apart from that there are no partial roles."),
],
)
