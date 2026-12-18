M = dict(
n=17, t="Agentic orchestration: AI agents in the process", short="AI agents", track="People, decisions and integrations",
intro="How Camunda combines deterministic processes with AI agents: the ad-hoc sub-process as a toolbox, the AI Agent Sub-process and AI Agent Task in 8.10, MCP in three directions, agent visibility and patterns for production.",
lessons=[
("Deterministic where it has to be", r"""
<p>An AI agent is a program in which a language model decides by itself which steps to take to reach a goal. That is powerful for work that cannot be spelled out in advance: analysing an unusual claim, gathering information from several sources, preparing a reply. But most business processes also have parts that must be predictable: regulatory compliance, approvals, payments.</p>
<p>Camunda's approach, called <strong>agentic orchestration</strong>, combines both worlds in one model:</p>
<ul>
<li>the BPMN process sets the frame: the order of stages, approvals, deadlines, error handling,</li>
<li>the agent works in a designated place within that frame and chooses its tools itself,</li>
<li>the agent's tools are BPMN elements, so every call to them is recorded, retried and visible like any other step.</li>
</ul>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A question before adding an agent</b></div><p>Can this step be described with rules? If so, a DMN table or an ordinary worker will be cheaper, faster and predictable. An agent makes sense where rules do not fit or change with every case.</p></aside>
"""),
("How an agent works in a process", r"""
<p>An agent in Camunda is built around an <strong>ad-hoc sub-process</strong>: a container in which elements are not connected by flows and can be started in any order. Each element inside is a <strong>tool</strong>: its id becomes the tool's name, the element documentation its description for the model, and the model fills in its parameters through the FEEL function <code>fromAi()</code>.</p>
<ol>
<li><strong>The agent receives a task</strong>: the system prompt, the user prompt from process variables and the tool definitions go to the model.</li>
<li><strong>The model asks for tools</strong>: it answers with one or more calls with parameters.</li>
<li><strong>The engine runs the tools as BPMN</strong>: a service task, a connector, a user task, a call activity. Retries, incidents and timers work as usual.</li>
<li><strong>The results go back to the model</strong> and are added to the conversation, which is kept as memory within the instance.</li>
<li><strong>The agent finishes</strong> when the model gives a final answer; the process continues down a deterministic path.</li>
</ol>
<pre><code class="language-text">Tool parameter "orderId":
= fromAi(toolCall.orderId, "The number of the order the customer is asking about", "string")
</code></pre>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The tool description is a prompt</b></div><p>The model chooses tools based on their names and descriptions. "Task_1" without documentation will be used at random or not at all. Describe tools the way you would describe them to a new employee: what it does, when to use it, what it does not do.</p></aside>
"""),
("AI Agent Sub-process and AI Agent Task", r"""
<p>Version 8.10 replaces the earlier AI Agent connector templates, which are deprecated, with two native templates.</p>
<table>
<thead><tr><th></th><th>AI Agent Sub-process</th><th>AI Agent Task</th></tr></thead>
<tbody>
<tr><td>Structure</td><td>the ad-hoc sub-process is the agent, the tools are inside</td><td>the agent is a task, and the loop to a sub-process with tools is drawn explicitly</td></tr>
<tr><td>When</td><td>most cases; recommended by Camunda</td><td>when tool calls need to be intercepted, for example approved or filtered</td></tr>
<tr><td>Events</td><td>event sub-processes inside react to messages and timers</td><td>handled in the explicit loop of the model</td></tr>
</tbody>
</table>
<p>Both templates support the main model providers, including Anthropic, OpenAI, Google Gemini, Amazon Bedrock and Microsoft Foundry, using each provider's own API. Access keys for the models are kept as secrets.</p>
<p>An agent has limits: a maximum number of model calls, and like any element it can have a boundary timer. That is the simplest protection against an agent that goes round in circles and burns tokens.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>No counterpart</b></div><p>C7 does not execute the ad-hoc sub-process and has no support for agents. In C7 you can call a language model from a delegate, but the whole agent loop and its visibility are then up to your own code.</p></aside>
"""),
("MCP and agent visibility", r"""
<p>The <strong>Model Context Protocol</strong> (MCP) is a standard way for AI applications to discover and call tools. Camunda uses it in three directions:</p>
<table>
<thead><tr><th>Direction</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td>Camunda as an MCP client</td><td>an agent in a process uses the tools of an external MCP server through the MCP Client connector in an ad-hoc sub-process</td></tr>
<tr><td>Camunda as an MCP server</td><td>an external AI assistant explores the cluster: searches instances, reads incidents, starts processes, with authorization as in the REST API</td></tr>
<tr><td>A process as an MCP tool</td><td>an external agent starts a business process as one of its tools, through the Processes MCP Server and a start event with the MCP template</td></tr>
</tbody>
</table>
<p>In 8.10 <strong>Operate shows agents</strong>: their current state (thinking, calling a tool, waiting), the model, the system prompt, the conversation and token usage. Optimize has a dashboard with agent adoption, cost and reliability. Agents running outside Camunda can report to the same views through the Agent Instance API.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A2A</b></div><p>Besides MCP, Camunda is developing connectors for the Agent2Agent protocol to work with agents of other systems; at the time of writing they are in early access, so check their status before using them in production.</p></aside>
"""),
("Agents in production", r"""
<p>Most problems with agents in production are not model problems but design problems. Patterns that use BPMN for what BPMN is good at:</p>
<table>
<thead><tr><th>Pattern</th><th>In the model</th></tr></thead>
<tbody>
<tr><td>Checks before and after the agent</td><td>validation tasks or a second, reviewing agent; failures go to a person</td></tr>
<tr><td>Human in the loop</td><td>a user task as a tool, or an escalation path when confidence is low</td></tr>
<tr><td>Irreversible actions behind a gate</td><td>an AI Agent Task with calls routed through an approval step</td></tr>
<tr><td>Bounded effort</td><td>a limit on model calls and a boundary timer</td></tr>
<tr><td>Versioned prompts</td><td>prompts in resources deployed together with the process</td></tr>
</tbody>
</table>
<p>Module 20 covers testing agents: since 8.10 Camunda Process Test can stub the model's answers and assess an agent's results through semantic similarity or a model acting as a judge.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>The agent that refunded money</b></div><p>In a pilot, a complaints agent had a "Refund payment" tool without any control. After a few days it turned out that a polite customer could persuade the model to make a refund they were not entitled to. After the change, refunds above a threshold required approval by a person, and the agent still saved the team most of the work.</p></aside>
"""),
],
quiz=[
("Which BPMN element is an AI agent in Camunda based on?", ["The event-based gateway", "The ad-hoc sub-process", "The transaction sub-process", "The manual task"], 1, "The elements of the ad-hoc sub-process are tools that the agent calls in any order."),
("What becomes the tool description for the language model?", ["The job type", "The element documentation", "The process id", "The worker name"], 1, "The id is the tool's name, the documentation its description."),
("What is fromAi() for in tool parameters?", ["Calling the model", "Marking a parameter that the model fills in", "Encryption", "Tests"], 1, "The function marks a value as AI-generated and describes it for the model."),
("When should you choose AI Agent Task instead of AI Agent Sub-process?", ["Always", "When tool calls need to be intercepted, e.g. approved", "When there are no tools", "When the process has no user tasks"], 1, "The explicit loop lets you insert a check between the model's decision and the execution."),
("What does \"Camunda as an MCP server\" mean?", ["An agent in a process uses external tools", "An external AI assistant can explore and operate the cluster", "A process starts a server", "Operate acts as an agent"], 1, "The Orchestration Cluster exposes an MCP endpoint."),
("How do you limit an agent that goes round in circles?", ["Remove its tools", "With a limit on model calls and a boundary timer", "Increase the number of partitions", "Turn off Operate"], 1, "This is a simple bound on effort and cost."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm17_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
