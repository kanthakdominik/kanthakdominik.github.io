import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm06_code.py'))
code = C['code']

M = dict(
n=6, t="Java code in the process", short="Java code in the process", track="BPMN in Flowable",
intro="Delegates, business and technical errors, delegates that make their call on a separate thread, execution and task listeners, and global engine event listeners. The order of calls shown in the lessons comes from a test run on Flowable 8.0.0.",
lessons=[
("A delegate and two kinds of errors", r"""
<p>Module 4 showed how to point at a delegate in the model. Here we look at what happens when the delegate's code fails, because that decides how the process behaves in real life. A delegate can end in three ways, and each has different consequences:</p>
<ol>
<li><strong>Normally.</strong> The variables written in the delegate stay, and the token moves on.</li>
<li><strong>With a <code>BpmnError</code>.</strong> This signals that something the process foresees has happened, for example the customer's rating is too low. The engine looks for a boundary event or an event sub-process with a matching error code and sends the token there.</li>
<li><strong>With any other exception.</strong> This is a technical failure. The engine rolls back the whole current transaction, and the exception reaches the code that started it.</li>
</ol>
""" + code('java', C['VALIDATE']) + code('xml', C['VALIDATE_XML']) + r"""
<p>In the test, the instance with a low rating ended at the <code>rejected</code> event: the business error was handled by the model. The instance in which the delegate threw an <code>IllegalStateException</code> was never created: the number of instances in history was the same before and after the attempt, and the <code>startProcessInstanceByKey</code> call ended with that same exception. The engine rolled back everything since the start of the transaction, including starting the process.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Where the transaction ends</b></div><p>A rollback covers everything since the last save point. If there is no user task, timer or asynchronous marker before the delegate, the save point is only in the code that called the engine, and the error undoes the whole instance start. Module 8 shows how to set transaction boundaries so that a technical error leads to a retry instead of a lost instance.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>The same distinction</b></div><p>Camunda 7 behaves the same way: a <code>BpmnError</code> is handled in the model, and any other exception rolls back the transaction. Only the class's package differs (<code>org.flowable.engine.delegate.BpmnError</code>).</p></aside>
"""),
("A call on a separate thread", r"""
<p>An ordinary delegate runs on the engine's thread and blocks it for the whole call. If a process has three one-second service calls in parallel branches, ordinary delegates run them one after another, three seconds in total. Flowable has a separate kind of delegate for this, <code>FlowableFutureJavaDelegate</code>, which splits the work into three stages:</p>
""" + code('java', C['FUTURE']) + r"""
<p>The split is deliberate. The <code>prepareExecutionData</code> and <code>afterExecution</code> methods run on the engine's thread and can read and write variables. The <code>execute</code> method only gets the prepared data and runs on a thread from the engine's pool; in the test the log showed <code>prepare on main</code>, <code>execute on flowable-async-task-invoker-1</code> and <code>after on main</code>. That way slow calls from parallel branches can run at the same time, and the engine collects their results before the transaction ends.</p>
<p>Such a delegate does not change transaction boundaries: the engine still waits for the result before saving state, and an error in <code>execute</code> rolls back the transaction just as in an ordinary delegate. The gain is in time when there are several parallel calls, not in resilience to failures.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The execute method cannot see the engine</b></div><p>Do not pass the <code>DelegateExecution</code> object into <code>execute</code>, and do not call engine services from it. It runs on another thread, outside the engine's command context, so such a call either fails or runs in a different transaction from everything else. Prepare everything it needs in <code>prepareExecutionData</code>.</p></aside>
"""),
("Execution listeners", r"""
<p>An execution listener is code the engine calls at a given moment in an element's life, without adding a new step to the model. It is useful for things that are not part of the business logic but have to happen: auditing, metrics, setting a technical variable.</p>
<table>
<thead><tr><th>Event</th><th>Where it can be attached</th><th>When it happens</th></tr></thead>
<tbody>
<tr><td><code>start</code></td><td>Process, activity, event, gateway</td><td>When the token enters the element, before its behaviour</td></tr>
<tr><td><code>end</code></td><td>Process, activity, event, gateway</td><td>When the element finishes, before the token moves on</td></tr>
<tr><td><code>take</code></td><td>Sequence flow</td><td>When the token passes along the flow</td></tr>
</tbody>
</table>
""" + code('xml', C['EXEC_LISTENERS']) + code('java', C['EXEC_JAVA']) + r"""
<p>The listener implements the <code>ExecutionListener</code> interface and receives the current execution, from which it reads the event name and the element. In the test the listener on the process reported at the very beginning (<code>start</code>, with no current element yet) and at the very end (<code>end</code>), and the listener on the flow reported <code>take f2</code> between the tasks.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A listener is part of the transaction</b></div><p>A listener runs in the same transaction as the element it is attached to. An exception in an audit listener therefore rolls back the process step just like an exception in a delegate. If code should run only after the transaction commits, for example to send a notification, Flowable lets you add the <code>onTransaction="committed"</code> attribute to the listener.</p></aside>
"""),
("Task listeners", r"""
<p>User tasks have their own kind of listener, because their life is longer and more eventful than a service task's: the task is created, someone gets assigned, it is handed on, completed, or deleted together with the instance. A task listener implements <code>TaskListener</code> and receives a <code>DelegateTask</code> object:</p>
""" + code('xml', C['TASK_LISTENERS']) + r"""
<table>
<thead><tr><th>Event</th><th>When it happens</th><th>Typical use</th></tr></thead>
<tbody>
<tr><td><code>create</code></td><td>After the task is created, once all its properties are set</td><td>Computing a due date, assigning by custom rules</td></tr>
<tr><td><code>assignment</code></td><td>When the assignee changes</td><td>Notifying the new person</td></tr>
<tr><td><code>complete</code></td><td>Before the task is completed and removed from the task table</td><td>Validating data, recording the decision</td></tr>
<tr><td><code>delete</code></td><td>When the task is removed without being completed, for example by an interruption</td><td>Cleaning up after the task</td></tr>
</tbody>
</table>
<p>In the test the order was exactly this: <code>create</code> with no assignee, then <code>assignment</code> with <code>anna</code> after the <code>claim</code> call, and finally <code>complete</code>. An exception thrown in the <code>complete</code> listener rolls back the completion of the task, which makes it a good place to check that the user provided the required data.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>The same events, plus timeout</b></div><p>Camunda 7 has the same four events, plus <code>update</code> and <code>timeout</code> with a timer. In Camunda 8 task listeners work quite differently: they are job workers that can approve or deny a change.</p></aside>
"""),
("Global event listeners", r"""
<p>Listeners in the model have to be added to every element separately. When you want to react to something in all processes at once, for example to collect metrics or send events to a monitoring system, it is better to hook into the <strong>engine's event dispatcher</strong>. The engine publishes events on almost every state change, and a listener implementing <code>FlowableEventListener</code> receives the ones it chooses:</p>
""" + code('java', C['GLOBAL']) + r"""
<p>For one instance in the test, the listener received among others these events, in this order:</p>
<table>
<thead><tr><th>Process step</th><th>Engine events</th></tr></thead>
<tbody>
<tr><td>Instance start</td><td><code>HISTORIC_PROCESS_INSTANCE_CREATED</code>, <code>PROCESS_CREATED</code>, <code>PROCESS_STARTED</code></td></tr>
<tr><td>Task created</td><td><code>TASK_CREATED</code> (after the task's <code>create</code> listener)</td></tr>
<tr><td>Task completed</td><td><code>TASK_COMPLETED</code> (after the task's <code>complete</code> listener)</td></tr>
<tr><td>Instance end</td><td><code>PROCESS_COMPLETED</code>, <code>HISTORIC_PROCESS_INSTANCE_ENDED</code></td></tr>
</tbody>
</table>
<p>Two details of this example are worth remembering. The <code>getTypes()</code> method must not return <code>null</code>; in Flowable 8.0 that ends in a <code>NullPointerException</code> when the engine starts, while an empty set means all types. The <code>isFailOnException()</code> method decides whether an exception in the listener should abort the engine operation; for monitoring it should almost always return <code>false</code>.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A listener can also be added at runtime</b></div><p>Besides configuring it at start-up, you can register a listener with <code>runtimeService.addEventListener(listener, types...)</code>. That is handy in tests and in modules that switch on conditionally, but such a listener lives only in the memory of one node and disappears after a restart.</p></aside>
"""),
("Good practices for code in the process", r"""
<p>Java code in an embedded engine gives a lot of freedom, and that freedom easily leads to processes that are hard to maintain. These rules hold up in projects on engines from the Activiti family:</p>
<table>
<thead><tr><th>Mistake</th><th>What happens</th><th>How to avoid it</th></tr></thead>
<tbody>
<tr><td>Instance state in delegate fields</td><td>Parallel instances overwrite each other's data</td><td>A stateless delegate; data only in variables</td></tr>
<tr><td>A business error as an ordinary exception</td><td>The transaction rolls back, the model gets no chance to react</td><td>A <code>BpmnError</code> with a code handled in the model</td></tr>
<tr><td>A slow service call in an ordinary delegate without asynchrony</td><td>Long transactions, locks, lost progress on failure</td><td>An asynchronous task (module 8) or an external worker (module 13)</td></tr>
<tr><td>Business logic in listeners</td><td>Hidden steps that are not visible on the diagram</td><td>Listeners only for technical matters; logic in tasks</td></tr>
<tr><td>Calling engine services from a delegate for other instances</td><td>Nested transactions and locks that are hard to understand</td><td>Communication between instances through messages and signals</td></tr>
<tr><td>Large objects in variables</td><td>A growing database, slow queries, trouble when classes change</td><td>An identifier in the variable, the data in the application's database</td></tr>
</tbody>
</table>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>The delegate as a thin adapter</b></div><p>The easiest projects to maintain are those where a delegate has a few lines: it reads variables, calls a domain service and stores the result. The domain service knows nothing about Flowable and has ordinary unit tests, and the delegate is tested together with the process. Changing the engine or its version then touches only a thin layer of adapters.</p></aside>
"""),
],
quiz=[
("What does the engine do when a delegate throws a BpmnError with a code handled by a boundary event?", ["Rolls back the transaction", "Sends the token to the boundary event with the matching code", "Creates an incident", "Retries the task three times"], 1, "A BpmnError is a business error handled in the model."),
("What happened in the test when a delegate threw an IllegalStateException in the first transaction?", ["The instance stopped at the task", "The instance ended at the rejected event", "The instance was never created, because the transaction was rolled back", "A dead-letter job was created"], 2, "With no earlier save point, the rollback covers the instance start."),
("Which thread does the execute method of a FlowableFutureJavaDelegate run on?", ["The engine's thread", "A thread from the engine's pool, separate from the calling thread", "In the browser", "On a database thread"], 1, "In the test execute ran on flowable-async-task-invoker-1, while prepare and after ran on the engine's thread."),
("Which execution listener event is attached to a sequence flow?", ["start", "end", "take", "complete"], 2, "take happens when the token passes along the flow."),
("When does a task listener's assignment event happen?", ["When the task is created", "When the assignee changes", "When the task is completed", "When the instance is deleted"], 1, "In the test assignment happened after claim, with the value anna."),
("What must getTypes() of a global listener return for it to receive all events?", ["null", "An empty set", "A set with every type listed by hand", "A list of process names"], 1, "null causes a NullPointerException at engine start-up in Flowable 8.0; an empty set means all types."),
("Where is the best place for business logic in a Flowable project?", ["In listeners", "In scripts in the model", "In domain services called by thin delegates", "In delegate fields"], 2, "A delegate as an adapter makes testing and version changes easier."),
],
)
