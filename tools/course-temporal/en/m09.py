import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm09_code.py'))
code = C['code']

M = dict(
n=9, t="Child workflows, continue-as-new and history limits", short="Children and limits", track="Programming model",
intro="How to split large processes: child workflows with a parent close policy, continue-as-new for processes that run forever, and the hard limits Temporal puts on the history and on data. We checked the history limit on a second server with lowered thresholds, all the way to the workflow being terminated, and the data size limit with an activity returning 3 MB.",
lessons=[
("Child workflows", r"""
<p>A workflow can start other workflows as children. In code it looks almost like calling an activity: a stub is created from the interface and the call returns a result. The difference is that on the other side there is a full workflow with its own history, its own id and all the capabilities that come with it: timers, signals and its own activities.</p>
""" + code('java', C['CHILD']) + code('text', C['CHILD_RUN']) + r"""
<p>The parent started three shipments in parallel in one workflow task (events 5 to 7), and after about 2.8 seconds it had all three results. In the parent's history each child is just a few events: initiation, start and completion. All of the child's work, with its timer and any activities, lives in its own history under the id <code>ship-A1</code>.</p>
<table>
<thead><tr><th></th><th>Activity</th><th>Child workflow</th></tr></thead>
<tbody>
<tr><td>What it runs</td><td>Any code, external calls</td><td>Workflow code, with determinism and replay</td></tr>
<tr><td>Own history</td><td>No</td><td>Yes, a separate id and history</td></tr>
<tr><td>Can wait for days, accept signals</td><td>No (only asynchronous completion)</td><td>Yes</td></tr>
<tr><td>Cost in the parent's history</td><td>Three events</td><td>A few events, regardless of how much the child does</td></tr>
<tr><td>Typical use</td><td>A single API call or write</td><td>A subprocess with its own logic, splitting large work, another queue or team</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>A child workflow is a call activity</b></div><p>The equivalent is calling another process (a call activity), and starting many children in a loop is a call activity with parallel multi-instance. Here you choose the child's id yourself, ideally from a business key, so the child can later be found and signalled without knowing the parent.</p></aside>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Do not split into children without a reason</b></div><p>A child workflow is not a way to organize code; ordinary methods and classes within one workflow do that. Reach for children when you need a separate history (large work), a separate lifecycle, a different task queue, or the ability to address the subprocess from outside.</p></aside>
"""),
("Parent close policy", r"""
<p>What should happen to the children when the parent completes, is terminated or times out? The parent close policy decides, and it is set separately for each child:</p>
""" + code('java', C['CLOSE']) + code('text', C['CLOSE_RUN']) + r"""
<table>
<thead><tr><th><code>ParentClosePolicy</code></th><th>What happens to the child when the parent closes</th></tr></thead>
<tbody>
<tr><td><code>TERMINATE</code> (default)</td><td>The server terminates the child with the reason "by parent close policy"</td></tr>
<tr><td><code>REQUEST_CANCEL</code></td><td>The child gets a cancel request and can clean up</td></tr>
<tr><td><code>ABANDON</code></td><td>The child keeps running independently of the parent</td></tr>
</tbody>
</table>
<p>The experiment showed both extremes. After <code>batch-2</code> was terminated, the child <code>ship-B-slow</code> with the default policy was terminated by the server, while <code>ship-keep-slow</code> with <code>ABANDON</code> kept waiting for its timer. The policy only applies when the parent closes; if the parent simply does not wait for the child's result but keeps running itself, the child runs normally anyway.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b><code>ABANDON</code> requires the child to actually start</b></div><p>If the parent wants to start a child "in the background" and finish right away, it must at least wait for the child to start before finishing, that is for <code>Workflow.getWorkflowExecution(child).get()</code>. Otherwise the parent may finish before the server creates the child, and the child never exists.</p></aside>
"""),
("History limits", r"""
<p>A workflow's history is replayed every time it is evicted from the cache, so it cannot grow forever. The server has three thresholds for it, separately for the number of events and for the size in bytes. We read the defaults from the source code of server 1.32.3:</p>
<table>
<thead><tr><th>Threshold</th><th>Event count</th><th>Size</th><th>What happens</th></tr></thead>
<tbody>
<tr><td>Continue-as-new suggestion</td><td>4096</td><td>4 MB</td><td>The worker receives the <code>suggestContinueAsNew</code> flag in its task</td></tr>
<tr><td>Warning</td><td>10,240</td><td>10 MB</td><td>The server logs a warning</td></tr>
<tr><td>Error</td><td>51,200</td><td>50 MB</td><td>The server terminates the workflow</td></tr>
</tbody>
</table>
<p>These numbers look large, but they are easy to reach. Each activity costs at least six events, counting the workflow task that follows it. A workflow processing 10,000 items with one activity per item will cross the error threshold. So will an entity workflow that lives for years and receives a signal every few minutes.</p>
<p>Besides the history, the server limits how many things can be in flight in a single execution: by default at most 2000 pending activities, 2000 pending child workflows and 2000 pending signals to other workflows, and one execution can accept 10,000 signals in total.</p>
"""),
("Continue-as-new", r"""
<p>Continue-as-new ends the current run of a workflow and immediately starts a new one with the same id but a new, empty history. The state that must survive is passed as the new run's argument. It is the basic tool for processes that run forever: subscriptions, accounts, devices, recurring billing.</p>
""" + code('java', C['CAN']) + code('text', C['CAN_RUN']) + r"""
<ol>
<li>Each run handled three "months" and then called <code>Workflow.continueAsNew</code> with the current state. Before the call the history had 18 events, and 20 after the final <code>WorkflowExecutionContinuedAsNew</code> was recorded.</li>
<li>The new run started from event 1, and in its <code>WorkflowExecutionStarted</code> the server recorded which run it came from and that the workflow itself was the initiator.</li>
<li>The <code>cancel</code> signal sent to the id <code>sub-anna</code> reached the current run without knowing its runId.</li>
<li>The execution list shows the whole chain: two runs in the <em>ContinuedAsNew</em> state and the last one <em>Completed</em>.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>Handlers at the moment of continue-as-new</b></div><p>Workflow fields do not carry over to the new run; only the argument does. If a signal or update handler is still running when <code>continueAsNew</code> is called, for example waiting for an activity, it is cut off, and the update's client gets an error. So before the call, wait for handlers to finish with <code>Workflow.await(Workflow::isEveryHandlerFinished)</code>, and pass any data gathered from signals that has not been processed yet in the argument.</p></aside>
"""),
("The suggestion and the hard limit in practice", r"""
<p>Instead of counting events itself, a workflow can ask the server whether it is time for continue-as-new. The server sets a flag in every workflow task once the suggestion threshold is crossed, and the SDK exposes it through <code>Workflow.getInfo().isContinueAsNewSuggested()</code>. To avoid waiting for thousands of events, we started a second dev server with lowered thresholds: suggestion after 100 events, error after 200.</p>
""" + code('text', C['LIMIT_SERVER']) + code('java', C['LOOPER']) + code('text', C['LIMIT_RUN']) + r"""
<p>The first workflow reacted to the suggestion at 103 events and ended normally; in real code this is where <code>continueAsNew</code> would go. The second ignored the suggestion and kept looping. When its history reached 200 events, the server rejected the next task with the cause <code>FORCE_CLOSE_COMMAND</code> and terminated the workflow with the reason "Workflow history count exceeds limit.". Termination is a final state, with no compensation and no result.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Every loop without a known end needs continue-as-new</b></div><p>If a workflow has a loop whose number of iterations you do not know in advance, such as handling signals or recurring billing, check <code>isContinueAsNewSuggested()</code> on every iteration and move to a new run when it is suggested. It is a cheap safety net that protects against the workflow being terminated after years of running.</p></aside>
"""),
("Data size limits", r"""
<p>The second kind of limit concerns individual pieces of data. Every argument, result, signal and heartbeat detail is a payload, and by default the server rejects a payload larger than 2 MB and warns above 512 KB. The Java SDK checks this limit itself before sending anything:</p>
""" + code('text', C['BLOB']) + r"""
<p>The activity ran correctly, but its 3,145,764 byte result could not be recorded. The SDK reported a <code>PayloadsTooLarge</code> error instead of the result, both attempts ended the same way, and the workflow, which did not catch the error, ended as <em>Failed</em>.</p>
<table>
<thead><tr><th>Data</th><th>Where to keep it</th></tr></thead>
<tbody>
<tr><td>Ids, amounts, statuses, small objects</td><td>In arguments and results, no restrictions</td></tr>
<tr><td>Files, reports, large lists</td><td>In object storage or a database; only a reference or key goes through Temporal</td></tr>
<tr><td>The result of large processing</td><td>A summary in the result, details stored elsewhere by an activity</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>Small payloads add up too</b></div><p>All payloads stay in the history, so they count towards the 50 MB history limit. A workflow that passes a list of a few hundred kilobytes between activities in a loop will hit the history size limit before the event count limit. The rule is the same: pass keys through Temporal, not data.</p></aside>
"""),
],
quiz=[
("How does a child workflow differ from an activity?", ["It does not", "It has its own history and id, and can wait and accept signals", "It is faster", "It cannot return a result"], 1, "Its work does not weigh on the parent's history."),
("What happened to the child with the default policy after the parent was terminated?", ["It kept running", "It was terminated with the reason by parent close policy", "It received a signal", "It completed successfully"], 1, "The default policy is TERMINATE."),
("After how many events does the server terminate a workflow by default?", ["4096", "51,200", "10,240", "Never"], 1, "At 4096 it only suggests continue-as-new, at 10,240 it warns."),
("What does Workflow.continueAsNew do?", ["Restarts the worker", "Ends the run and starts a new one with the same id and an empty history", "Creates a child workflow", "Copies the history"], 1, "The state is passed as an argument."),
("How did the signal reach the current run of sub-anna?", ["The runId had to be given", "The workflow id was enough", "Through a query", "It did not"], 1, "A signal to the id goes to the current run of the chain."),
("What happened to the workflow that ignored the continue-as-new suggestion?", ["Nothing", "The server terminated it once the limit was exceeded", "The server did continue-as-new itself", "The workflow slowed down"], 1, "Reason: Workflow history count exceeds limit."),
("What is the default limit for a single payload?", ["64 KB", "2 MB", "50 MB", "No limit"], 1, "The SDK reported PayloadsTooLarge at 3 MB."),
],
)
