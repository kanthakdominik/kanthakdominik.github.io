M = dict(
n=19, t="Commercial Flowable", short="Commercial edition", track="Operations and quality",
intro="What Flowable sells on top of the open source engine: Case Platform and Agentic Case Platform, Work, Design, Hub and forms, AI agents with guardrails, MCP servers, what is compatible with open source and what is not, and when a licence makes sense.",
lessons=[
("One engine, two worlds", r"""
<p>Throughout the course we used Flowable open source under the Apache 2.0 licence. The same company sells a commercial platform built on the same engines. According to Flowable's comparison documentation, features needed in the commercial edition go into the open source project first, and the platform uses the BPMN, CMMN and DMN engines unchanged. That matters to anyone starting with open source: the work put into models and delegate code is not lost.</p>
<table>
<thead><tr><th>Part</th><th>Compatibility between open source and the commercial edition</th></tr></thead>
<tbody>
<tr><td>BPMN, CMMN and DMN models</td><td>Full: the same files deploy unchanged</td></tr>
<tr><td>Tables of the process, case and decision engines</td><td>Full: the same tables, also for jobs, tasks, variables and identity links</td></tr>
<tr><td>App engine</td><td>Partial: an open source app with only BPMN, CMMN and DMN models deploys in the commercial edition, but not the other way round</td></tr>
<tr><td>Forms</td><td>None: a different JSON format and different tables; open source forms are not supported</td></tr>
<tr><td>Identity (IDM) and documents</td><td>Only through the shared API interfaces; the tables have different names</td></tr>
</tbody>
</table>
<p>The commercial edition also adds its own service task types, for example initialising variables or creating a document from a template. Technically these are ordinary service tasks calling Spring beans, just with ready-made code and fields in the modeler.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>The engine in the commercial edition can be newer</b></div><p>The release notes of platform 2026.1.0 (July 2026) list open source dependency version 8.1.0.22, and later service packs move to higher numbers. On Maven Central the newest open source version is still 8.0.0. Commercial customers get engine fixes earlier, while the community waits for the next public release.</p></aside>
"""),
("Products and components", r"""
<p>Since release 2026.1 the offering consists of two products that share the same components. The Agentic Case Platform includes everything in the Case Platform and adds AI agents that act as part of the business logic at runtime, with an adjustable level of autonomy.</p>
<table>
<thead><tr><th>Component</th><th>What it is for</th><th>Open source counterpart</th></tr></thead>
<tbody>
<tr><td>Flowable Work</td><td>The runtime with a ready user interface: task lists, cases, forms, documents, pages</td><td>None; you write the interface yourself on the REST API from module 13</td></tr>
<tr><td>Flowable Design</td><td>Modelling BPMN, CMMN, DMN, forms, pages, agents and whole apps</td><td>None since version 7; Design in the cloud is free for open source users</td></tr>
<tr><td>Flowable Hub</td><td>The admin tool: instances, jobs, deployments, an agent dashboard</td><td>None; the management REST API and your own metrics from module 18</td></tr>
<tr><td>Flowable forms</td><td>A rich form engine and a library to render forms</td><td>The form engine was removed in version 7</td></tr>
</tbody>
</table>
<p>In 2026.1 Hub replaced the earlier Flowable Control tool. Control is still included in 2026.1, will be gone from 2026.2, and has limited maintenance until 31 December 2027. If you meet an older installation with Control, this is where it is heading.</p>
<p>Platform 2026.1 moved to Spring Boot 4.1 and requires a Jakarta EE 11 compliant container, which for Tomcat means at least version 11. JSON variables use Jackson 3 by default, with the same <code>jackson2</code> switch we met in module 18. Prices are not public. The Flowable site offers a free usage-based trial account with no 30-day limit, and the full offer through sales.</p>
<aside class="call c7"><div class="call-h"><span class="tag">Comparison</span><b>A split similar to Camunda's</b></div><p>Camunda 8 also has a publicly available engine and components sold under licence: Operate, Tasklist, Optimize. In Camunda 7, Cockpit was in the community edition in a basic form. Since version 7, Flowable open source gives no user interface at all, not even a basic one.</p></aside>
"""),
("AI agents in the model", r"""
<p>Most of the news in recent releases concerns AI agents. An agent in Flowable is a separate model created in Design, with language model settings, a prompt and an input and output structure. The documentation lists several types:</p>
<table>
<thead><tr><th>Agent type</th><th>What it does</th></tr></thead>
<tbody>
<tr><td>Utility</td><td>A simple prompt with defined input and output, for example a summary or text classification</td></tr>
<tr><td>Orchestrator</td><td>The overarching agent of a CMMN case: it manages the case context, suggests next steps or decides on its own</td></tr>
<tr><td>Knowledge</td><td>Retrieves information from a knowledge base at runtime</td></tr>
<tr><td>Document</td><td>Classifies documents and extracts structured data from them</td></tr>
<tr><td>External and A2A</td><td>Connects to other vendors' agents, also over the Agent2Agent protocol</td></tr>
<tr><td>Guardrail</td><td>Judges content before or after a model call and returns pass or fail</td></tr>
<tr><td>Evaluator</td><td>Scores an agent's answer after the fact and records the verdict without affecting execution</td></tr>
</tbody>
</table>
<p>An orchestrator agent is started by a CMMN case. The other types are called by an AI Agent Task in a BPMN or CMMN model, and, if the agent model allows it, also over REST. This fits what module 9 taught: a case with a flexible plan is the natural home for an agent that picks the next steps, while a BPMN process guards the mandatory ones.</p>
<ol>
<li><b>Transactions.</b> According to the documentation, an agent call without the asynchronous flag happens in the database transaction that started it. A model's answer takes seconds, so this is the same long-job problem as in module 18. Mark tasks with agents as asynchronous.</li>
<li><b>Guardrails.</b> A guardrail can block a request or an answer, and the violation can be handled in the process or case, for example by handing over to a person.</li>
<li><b>Trace.</b> Every exchange with an agent is stored in the database with its input, output, prompt and decision, and Hub shows it on the instance timeline and in a dashboard with the number of calls, tokens and violations.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>The agent inside the model, not instead of it</b></div><p>The value of this approach is that the agent works inside a case that has permissions, deadlines, mandatory steps and history. Steps whose effects cannot be undone, such as paying out money, stay in the model as tasks with human approval, and the agent can at most propose them.</p></aside>
"""),
("MCP in both directions", r"""
<p>The Model Context Protocol lets AI agents use tools exposed by other systems. Flowable 2026.1 uses it in both directions.</p>
<table>
<thead><tr><th>Direction</th><th>What it gives</th></tr></thead>
<tbody>
<tr><td>Flowable as an MCP client</td><td>An agent in a case can use tools from external MCP servers, for example a ticketing system or a customer database</td></tr>
<tr><td>The Work MCP server</td><td>An external agent, for example a chat assistant, can start cases and processes, check their state and complete tasks</td></tr>
<tr><td>The Design MCP server</td><td>An agent can create and change models</td></tr>
</tbody>
</table>
<p>The Work MCP server reverses the usual setup. Instead of a process calling a language model, a language model calls a process. The process still guards the rules: the assistant can ask for a refund, but the decision goes through the same gateways, permissions and approval tasks as any other request.</p>
<p>The open source edition has none of this ready-made, but the mechanisms from the course are enough for simple equivalents. Calling a language model is a service task or an external worker from module 13, and your own MCP server can wrap the REST API from the same module. What is missing are the ready guardrails, evaluation and dashboard, which you would have to build yourself.</p>
<aside class="call c7"><div class="call-h"><span class="tag">Comparison</span><b>Camunda 8.10</b></div><p>Camunda 8 develops agents along a different path: an ad-hoc sub-process with an AI agent connector that picks which activities of the sub-process to run. Both products arrive at a similar place, an agent bounded by the model, but Flowable builds it on CMMN and Camunda on BPMN.</p></aside>
"""),
("When a licence makes sense", r"""
<p>The choice is not about the engine, because the engine is the same. It is about how much of the engine's surroundings you want to build yourself. Modules 13, 14 and 18 showed what open source lacks: a user interface, an admin tool, forms and monitoring. Each of these can be built, but each costs the team time.</p>
<table>
<thead><tr><th>Open source is enough when</th><th>A licence pays off when</th></tr></thead>
<tbody>
<tr><td>The engine is embedded in a Java application and the interface is custom anyway</td><td>Business users need ready task lists, forms and cases</td></tr>
<tr><td>Processes are technical, with few human tasks</td><td>Analysts are to model forms, pages and apps in Design themselves</td></tr>
<tr><td>The team has operations experience and can diagnose through REST and SQL</td><td>Operators need an admin tool without programming</td></tr>
<tr><td>Community support on the forum is enough</td><td>Vendor support with a guaranteed response time and earlier engine fixes are needed</td></tr>
<tr><td>AI means single model calls in service tasks</td><td>Agents are to work in regulated processes with guardrails, evaluation and a full trace</td></tr>
</tbody>
</table>
<ol>
<li>Start with open source if you do not know what you need. BPMN, CMMN and DMN models and the engine tables move to the commercial edition unchanged.</li>
<li>Do not invest in things that will not move: open source forms from version 6 and your own extensions of the IDM tables will have to be dropped.</li>
<li>Before building your own task list interface, estimate the cost of maintaining it for several years and compare it with the offer. It is usually the biggest item.</li>
</ol>
"""),
],
quiz=[
("According to Flowable's documentation, what do open source and the commercial edition share?", ["Nothing, they are different products", "The same BPMN, CMMN and DMN engines and the same tables", "Only the REST API", "Only the modeler"], 1, "Models and tables of these engines are fully compatible."),
("What does not move from open source to the commercial edition?", ["BPMN models", "DMN models", "Open source forms", "Job tables"], 2, "Commercial forms have a different JSON format and different tables."),
("Which tool did Flowable Hub replace?", ["Flowable Design", "Flowable Control", "Flowable Modeler", "Flowable Work"], 1, "Control will be gone from 2026.2, with limited maintenance until the end of 2027."),
("Where is an orchestrator agent started?", ["In a BPMN script task", "In a CMMN case", "Only over REST", "In a decision table"], 1, "The other agent types are called by an AI Agent Task in BPMN or CMMN."),
("Why mark tasks with agents as asynchronous?", ["Otherwise they do not work", "Without it the model call runs in the database transaction that started it", "The licence requires it", "The agent cannot see variables"], 1, "It is the same long-job problem as in module 18."),
("What does the Work MCP server allow?", ["Modelling processes", "An external agent to start cases and processes, check state and complete tasks", "Viewing logs", "Migrating instances"], 1, "A language model calls a process, and the process still guards the rules."),
("Which open source engine version is the newest on Maven Central at the time of writing?", ["7.2.0", "8.0.0", "8.1.0", "2026.1"], 1, "The commercial platform 2026.1 already uses internal 8.1.0 versions."),
],
)
