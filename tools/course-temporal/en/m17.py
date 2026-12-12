import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm17_code.py'))
code = C['code']

M = dict(
n=17, t="AI agents", short="AI agents", track="Advanced",
intro="An AI agent is a loop: a language model decides which tool to use, the program calls it, the result goes back to the model, and so on until there is an answer. Such a loop can last minutes, or days when it waits for a person along the way, and any of its steps can fail. That is exactly the kind of program Temporal was built for. In this module we write a customer support agent in Java with Temporal's Spring AI integration, look into its history, kill the worker mid-conversation and check whether the agent finishes without repeating model calls.",
lessons=[
("Why an agent needs durability", r"""
<p>A simple agent in an ordinary program keeps the whole conversation in process memory. If the process dies midway, the conversation is lost, along with model calls already paid for and the effects of tools already called. If the model returns a rate-limit error, the program has to retry on its own. If the agent has to ask a person for approval, the program would wait for hours with a thread held open. Temporal solves each of these problems with a mechanism we know from earlier modules:</p>
<table>
<thead><tr><th>Agent element</th><th>In Temporal</th><th>What you get</th></tr></thead>
<tbody>
<tr><td>The agent loop</td><td>Workflow</td><td>The conversation survives failures and resumes from the last step after a restart</td></tr>
<tr><td>A model call</td><td>Activity</td><td>Timeouts, retries on errors and rate limits, the response stored in the history</td></tr>
<tr><td>A tool with side effects</td><td>Activity or Nexus operation</td><td>Retries, idempotency, calling another team</td></tr>
<tr><td>Human approval</td><td>Signal or update plus <code>Workflow.await</code></td><td>Waiting as long as needed without holding resources</td></tr>
<tr><td>A long conversation</td><td>Continue-as-new</td><td>The history does not grow without bound</td></tr>
</tbody>
</table>
<p>Temporal offers ready integrations with agent libraries. For Python, the OpenAI Agents SDK integration has been generally available since Replay 2026. For Java there is a Spring AI integration in public preview, in the <code>io.temporal:spring-ai</code> artifact released separately from the SDK. Version 0.1.1 from October 2026 is built on Spring Boot 4.0.8 and Spring AI 2.0.1. The older <code>temporal-spring-ai</code> artifact is incompatible with it, and histories created with the old one cannot be replayed by the new one.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>An agent in an ad-hoc sub-process</b></div><p>Camunda 8 models an agent as an ad-hoc sub-process in which the model chooses which tasks to activate and a connector calls the LLM. The loop is visible in the diagram, but its logic, the prompt and the tool list, lives in the connector configuration. In Temporal the loop is a few lines of workflow code and the tools are ordinary activities. There is no diagram, but everything the agent did is in the history, step by step.</p></aside>
"""),
("A first agent in Java", r"""
<p>The project is the Spring Boot application from module 13 with the Spring AI integration added. In a real project you would also add the starter of a specific model, for example OpenAI or Anthropic, which creates a <code>ChatModel</code> bean:</p>
""" + code('xml', C['POM']) + r"""
<p>Tools with effects in the outside world are ordinary activities. Spring AI's <code>@Tool</code> annotation describes them to the model, and <code>@ActivityInterface</code> makes the call go through Temporal:</p>
""" + code('java', C['TOOLS']) + r"""
<p>The workflow builds a chat client with a model wrapped in an activity and gives it the tools. A single <code>call()</code> runs the whole agent loop: it asks the model, runs the tools it asked for, and asks again until the model answers with text:</p>
""" + code('java', C['WF']) + r"""
<p><code>ActivityChatModel.forDefault()</code> is an implementation of Spring AI's <code>ChatModel</code> interface that, instead of calling the model, schedules the <code>CallChatModel</code> activity. The integration registers that activity on the workers itself, and inside it the real model bean is called. The <code>askManager</code> tool is a plain class with no activity interface, so it runs on the workflow thread and can wait for a signal.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>The model in this example is a stand-in</b></div><p>The environment in which this course was written had no access to model APIs, so in place of a real model we plugged in a deterministic <code>ChatModel</code> bean that picks the next step from the conversation. The integration cannot tell the difference: it gets the same interface and stores in the history the same kind of response it would store for a real model. This keeps the results below repeatable.</p></aside>
""" + code('java', C['MODEL']) + r"""
"""),
("What the agent writes into the history", r"""
<p>We started the agent with a customer asking for a refund for damaged order 7001. The worker printed two model calls and one tool, after which the agent stopped at the question to the manager:</p>
""" + code('text', C['RUN1']) + code('text', C['HIST']) + r"""
<p>Every model call is a <code>CallChatModel</code> activity with a default timeout of 120 seconds and three attempts. Every tool with an activity interface is a separate activity named after the method, as in module 4. The question to the manager is not an activity: all you see is the timer from <code>Workflow.await</code>, the signal and the cancelled timer. The stored result of a model call contains the tool request:</p>
""" + code('text', C['RESULT5']) + r"""
<p>Note the input size of consecutive model calls: 1759, 2092, 2412 and 2733 bytes. The model has no memory, so each call gets the whole conversation so far, and the workflow history stores it again for every call. With long conversations and large tool results the history grows fast, and the limits from module 9 apply to agents just like any other workflow.</p>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>The agent's history is its audit log</b></div><p>Every model decision, every tool call with its arguments and every human approval is in the history, with time and order. For agents you allow to spend money or change data this is invaluable: the question "why did the agent refund the customer 180 euros" is answered by the history, event by event.</p></aside>
"""),
("Human in the loop and a crash midway", r"""
<p>The agent was waiting for the manager's decision. At that point we killed the worker process, started it again, and only then sent the signal with the decision:</p>
""" + code('text', C['CRASH']) + r"""
<p>The new process called neither the model nor the <code>checkOrder</code> tool again. It replayed the workflow from the history, which already held the responses of the first two model calls and the order check result, and went straight to a conversation with six messages. The counter in the stand-in model started at 1 because it is a new process, but from the agent's point of view these were the third and fourth calls. With a real model this means a worker crash costs no tokens paid twice and no tools run twice.</p>
<ol>
<li>Model calls made before the crash are stored in the history, so on replay their results are taken from the history, like any activity.</li>
<li>Waiting for a person did not occupy the worker: during the wait only a timer existed on the server, and the worker did not even have to exist.</li>
<li>If the worker dies during a model call, that one activity is retried after its timeout. Then the model is called a second time and may answer differently, but only the response from the successful attempt goes into the history.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>The model's answer is nondeterministic; the workflow is not</b></div><p>The workflow stays deterministic because it does not call the model itself, only through an activity whose result is stored. If you called the model's HTTP client directly in workflow code, every replay would get a different answer and a different list of tools to call, which would end in the nondeterminism error from module 5.</p></aside>
"""),
("Good practice for agents", r"""
<p>The integration distinguishes four kinds of tools by how they were passed to <code>defaultTools</code>:</p>
<table>
<thead><tr><th>Kind of tool</th><th>Where it runs</th><th>When to use it</th></tr></thead>
<tbody>
<tr><td>Activity stub with <code>@Tool</code> methods</td><td>As an activity on a worker</td><td>Calls to external services that need retries and timeouts</td></tr>
<tr><td>Nexus service stub with <code>@Tool</code> methods</td><td>As a Nexus operation</td><td>Tools owned by another team or namespace</td></tr>
<tr><td>A class annotated <code>@SideEffectTool</code></td><td>In <code>Workflow.sideEffect()</code></td><td>Cheap, nondeterministic operations: current time, UUIDs</td></tr>
<tr><td>A plain object with <code>@Tool</code> methods</td><td>On the workflow thread</td><td>Deterministic logic and waiting: signals, timers, child workflows</td></tr>
</tbody>
</table>
<ol>
<li><strong>Switch off retries in the model provider's SDK.</strong> The model activity is already retried by Temporal, and the provider client often has its own retries. Without switching one of them off, a single error can turn into a dozen calls:</li>
</ol>
""" + code('properties', C['RETRIES']) + r"""
<ol start="2">
<li><strong>Tools with effects must be idempotent.</strong> The model may ask for the same tool twice, and an activity may be retried. A refund should carry an idempotency key, for example from the workflow id and order number, as in module 6.</li>
<li><strong>Watch the history size.</strong> End long conversations with continue-as-new, passing a summary of the conversation as the argument of the new run, and pass large documents by URL, not inline. The integration limits inline media to 1 MiB by default.</li>
<li><strong>Changing the prompt does not break replay.</strong> The prompt is an activity argument, and the SDK does not compare arguments on replay, as we checked in module 5. Changing the order of steps, for example adding a mandatory tool before the first model call, does need the versioning from module 11.</li>
<li><strong>Streaming responses needs another approach.</strong> The Spring AI integration in this version does not support streaming. The activity returns the whole response at once, and showing tokens live needs a separate channel, for example heartbeats or an external queue.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>An agent is a workflow, not an exception to the rules</b></div><p>Everything you learned about workflows applies to agents: determinism, history limits, versioning, tests with activity mocks. An agent test from module 12 looks the same, only the mock replaces the model activity and returns a planned sequence of responses, which lets you check the agent's behaviour without paying for tokens.</p></aside>
"""),
],
quiz=[
("What is a language model call in Temporal?", ["Workflow code", "An activity", "A signal", "A timer"], 1, "In the Spring AI integration it is the CallChatModel activity."),
("What is the artifact of Temporal's Spring AI integration and its status?", ["temporal-spring-ai, GA", "io.temporal:spring-ai, public preview", "spring-ai-temporal, beta", "It does not exist"], 1, "Version 0.1.1 from October 2026."),
("Where does a tool that is a plain object without an activity interface run?", ["On a separate worker", "On the workflow thread, so it can wait for a signal", "In the model", "On the server"], 1, "That is how askManager with Workflow.await works."),
("Why did the input of consecutive model calls grow (1759, 2092, 2412, 2733 B)?", ["An integration bug", "Each call gets the whole conversation so far", "Encryption", "Compression"], 1, "The model has no memory."),
("What happened after the worker restart while waiting for the manager?", ["The agent started over", "Earlier model and tool calls were not repeated; results came from the history", "The conversation was lost", "The workflow failed"], 1, "A crash costs no tokens twice."),
("Why not call the model's HTTP client directly in a workflow?", ["It is slow", "On replay the answer would differ and cause a nondeterminism error", "Spring forbids it", "The model needs a local activity"], 1, "An activity result is stored and fixed."),
("Why set spring.ai.openai.chat.max-retries=0?", ["To switch the model off", "To avoid retrying twice: by Temporal and by the provider SDK", "To start faster", "To encrypt"], 1, "One layer should retry."),
],
)
