import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm01_code.py'))
code = C['code']

M = dict(
n=1, t="What Temporal is", short="What Temporal is", track="Foundations",
intro="What problem Temporal solves, what durable execution is, where Temporal came from, what is open source and what is a cloud service, and how its approach differs from BPMN engines such as Camunda and Flowable. This module gives the map that all the following ones refer to.",
lessons=[
("A process that outlives the program", r"""
<p>Take an ordinary shop order. You have to take the payment, hand the parcel to the warehouse and, three days after shipping, ask the customer for a review. Each step calls a different system, and the whole thing lasts longer than any application process lives. In that time the server will be restarted, the application deployed in a new version, and the payment service will fail to answer once or twice.</p>
<p>Ordinary code does not survive that journey. A variable in memory disappears on restart, and a loop waiting three days makes no sense. So in practice such a process is split into a state table, queues, scheduled jobs and separate retry handling:</p>
""" + code('text', C['DIY']) + r"""
<p>It works, but business logic that fits in five sentences is scattered across five places. Nobody sees the whole process at once, every change needs fixes in several components, and edge cases, such as a crash between saving state and sending a message, only show up in production.</p>
<table>
<thead><tr><th>What you build yourself</th><th>What Temporal gives you</th></tr></thead>
<tbody>
<tr><td>A state table, and keeping it in line with reality</td><td>State saved automatically as an event history</td></tr>
<tr><td>Scheduled jobs that wake processes up</td><td>Durable timers that survive restarts</td></tr>
<tr><td>Retries with a counter and back-off</td><td>A retry policy set on the call</td></tr>
<tr><td>Queues between steps</td><td>Task queues managed by the server</td></tr>
<tr><td>Searching by hand for where an order got stuck</td><td>A view of every execution in the Web UI and CLI</td></tr>
</tbody>
</table>
"""),
("Durable execution", r"""
<p>Temporal offers something that at first glance looks like a trick: you write the process as ordinary code, step by step, and the platform makes sure this code runs to the end, even if the machine it ran on dies along the way. Temporal calls this <strong>durable execution</strong>. This is the order described above in the Java SDK:</p>
""" + code('java', C['WORKFLOW']) + r"""
<p>The code looks naive, but it is not. <code>Workflow.sleep</code> for three days does not block a thread for three days, and the <code>activities</code> calls are not ordinary method calls. Each step is recorded on the Temporal server as an event in the execution history. This was the history of this order on the development server right after the start:</p>
""" + code('text', C['HISTORY']) + r"""
<p>After three days the server remembers the timer and hands the work to any running worker. The worker remembers nothing of the earlier run, so it first rebuilds the state: it runs the code from the beginning, and instead of calling the payment and shipping again, it takes their results from the history. When it reaches the point where the history ends, it carries on with what has not happened yet, the review request.</p>
<ol>
<li><b>A workflow</b> is code that describes the order of steps. It must be deterministic, because it is replayed from history. Module 5 shows what that means in practice.</li>
<li><b>An activity</b> is a step that touches the outside world: a payment, an e-mail, a database write. It can fail and is retried.</li>
<li><b>A worker</b> is a process in your application that runs the workflow and activity code. The Temporal server itself never runs any of your code.</li>
</ol>
"""),
("Where Temporal came from", r"""
<p>Temporal did not start from scratch. Its founders, Maxim Fateev and Samar Abbas, spent years building similar systems at large companies. Fateev led the work on Simple Workflow Service (SWF) at Amazon, and Abbas created the Durable Task Framework at Microsoft, on which Azure Durable Functions was later built. In 2015 they met at Uber and created <strong>Cadence</strong> there, an open source engine that Uber used for hundreds of internal processes.</p>
<table>
<thead><tr><th>Date</th><th>Event</th></tr></thead>
<tbody>
<tr><td>early 2010s</td><td>Amazon SWF and Microsoft Durable Task Framework: the first versions of the idea</td></tr>
<tr><td>2015</td><td>Cadence at Uber, open source from the start</td></tr>
<tr><td>2019</td><td>Fateev and Abbas found Temporal Technologies and fork Cadence</td></tr>
<tr><td>September 2020</td><td>Temporal server 1.0</td></tr>
<tr><td>February 2026</td><td>Series D funding round</td></tr>
<tr><td>September 2026</td><td>Series E: 550 million dollars at a 12.55 billion dollar valuation according to the company</td></tr>
<tr><td>September 2026</td><td>Server 1.32; in December the 1.32.3 patch release</td></tr>
<tr><td>December 2026</td><td>Java SDK 1.42.0, which this course is based on</td></tr>
</tbody>
</table>
<p>The server repository on GitHub starts with Cadence code from October 2016, so many of Temporal's design decisions have almost a decade of production behind them. According to the company, Temporal is used by, among others, Netflix, Snap, OpenAI, NVIDIA, Salesforce and Booking.com, and it has more than 4,300 paying customers.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>A different lineage</b></div><p>Camunda and Flowable grew out of Activiti and have executed BPMN 2.0 models from the start. Temporal grew out of distributed systems in public clouds and never had a graphical model. These different roots explain most of the differences you will see in the course.</p></aside>
"""),
("Open source and Temporal Cloud", r"""
<p>The Temporal server is available under the MIT licence and can be run entirely on your own: in Docker, on Kubernetes, or as a single executable in development mode. The Java SDK is licensed under Apache 2.0. Temporal Technologies earns money with <strong>Temporal Cloud</strong>, the same server operated as a service and billed by consumption.</p>
<table>
<thead><tr><th>Part</th><th>Your own server</th><th>Temporal Cloud</th></tr></thead>
<tbody>
<tr><td>Server and database</td><td>You run them: PostgreSQL, MySQL or Cassandra, optionally Elasticsearch</td><td>Temporal runs them</td></tr>
<tr><td>Workers</td><td>Your application</td><td>Also your application, connecting to the cloud</td></tr>
<tr><td>Workflow and activity code</td><td>The same</td><td>The same</td></tr>
<tr><td>Cost</td><td>Infrastructure and people</td><td>A fee for actions and storage</td></tr>
</tbody>
</table>
<p>An important property of this architecture: workers always run on your side, also with Temporal Cloud. Your code and the input data of activities do not execute in the vendor's cloud. What reaches the server is the event history with arguments and results, which can be encrypted on the client side, as module 16 shows.</p>
<p>SDKs exist for Java, Go, Python, TypeScript, .NET, Ruby and PHP, and an SDK for Rust is in public preview. A workflow written in one language can call activities written in another, because only the server and the task queue name connect them. This course uses Java, and Spring Boot where it fits.</p>
"""),
("Temporal and BPMN engines", r"""
<p>Anyone who knows Camunda or Flowable will ask straight away: how is this different from a process engine? Both approaches solve the same problem of long-running processes, but they start from opposite ends.</p>
<table>
<thead><tr><th>Area</th><th>BPMN engine (Camunda, Flowable)</th><th>Temporal</th></tr></thead>
<tbody>
<tr><td>Source of truth about the process</td><td>A graphical BPMN model</td><td>Code in a programming language</td></tr>
<tr><td>Who reads the process</td><td>Analyst and developer</td><td>Mostly the developer</td></tr>
<tr><td>Branches, loops</td><td>Gateways and flows in the model</td><td><code>if</code>, <code>for</code>, exceptions</td></tr>
<tr><td>Human tasks</td><td>A built-in user task, task lists</td><td>None; a signal or update from your application</td></tr>
<tr><td>Versioning</td><td>Each instance stays on its model version</td><td>The same code replays old and new executions; changes need care</td></tr>
<tr><td>Tests</td><td>Model tests with the engine</td><td>Ordinary unit tests with time skipping</td></tr>
</tbody>
</table>
<p>Temporal is strong where the process is technical and complex: orchestrating microservices, data processing, infrastructure deployments, AI agent loops. A BPMN engine is strong where the process must be understandable to the business, has a lot of human work and is audited at the model level. Module 21 returns to this choice once you know both worlds.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In BPMN</span><b>Code instead of a diagram does not mean no structure</b></div><p>In Camunda 8 you also write code, but only for tasks; the order of steps is in the model. In Temporal the order of steps is in the workflow code, and the tasks are activities. It is the equivalent of a BPMN process in which everything is a service task and the gateways are written as <code>if</code>.</p></aside>
"""),
("How the course is built", r"""
<p>The course leads from the first workflow to production in six tracks. Every example was run on a Temporal 1.32 server with Java SDK 1.42, and the program outputs in the lessons come from those runs.</p>
<table>
<thead><tr><th>Track</th><th>Modules</th><th>What you will learn</th></tr></thead>
<tbody>
<tr><td>Foundations</td><td>1–4</td><td>Server architecture, a local environment, the first workflow and its history</td></tr>
<tr><td>Programming model</td><td>5–10</td><td>Determinism, activities and retries, signals and updates, time, long processes, errors and sagas</td></tr>
<tr><td>Change and testing</td><td>11–13</td><td>Versioning running code, tests with time skipping, Spring Boot</td></tr>
<tr><td>Advanced</td><td>14–17</td><td>Nexus, queue priorities, data encryption, search, AI agents</td></tr>
<tr><td>Production</td><td>18–20</td><td>Your own server, worker tuning, operations and Temporal Cloud</td></tr>
<tr><td>Wrapping up</td><td>21–22</td><td>Comparison with BPMN, lessons from practice, a checklist</td></tr>
</tbody>
</table>
<p>To work through the course comfortably you need Java at the level of interfaces and lambdas, and Docker. Knowledge of BPMN is not required, but the "In BPMN" frames will help those coming from Camunda or Flowable.</p>
"""),
],
quiz=[
("What does durable execution mean in Temporal?", ["Code runs on one server without interruption", "Execution state is saved as a history and replayed after a failure, so the code reaches the end", "Data is kept in a cache", "A workflow cannot last longer than a minute"], 1, "State is the event history on the server, and a worker rebuilds it after a restart."),
("What does Workflow.sleep(Duration.ofDays(3)) do?", ["Blocks the thread for three days", "Records a durable timer on the server; the workflow resumes after three days on any worker", "Throws an exception because the time is too long", "Puts the whole worker to sleep"], 1, "A TimerStarted event appeared in the history."),
("Where does workflow and activity code run?", ["On the Temporal server", "In workers running in your application", "In the database", "In the browser"], 1, "The server stores history and queues but never runs your code."),
("Which project does Temporal come from?", ["Activiti", "Cadence from Uber", "Apache Airflow", "Zeebe"], 1, "Fateev and Abbas created Cadence at Uber in 2015 and Temporal in 2019."),
("What licence is the Temporal server under?", ["Commercial", "MIT", "AGPL", "Apache 2.0 for non-commercial use only"], 1, "The Java SDK is Apache 2.0, and Temporal Cloud is a paid service."),
("Which of these is true when using Temporal Cloud?", ["Activity code runs in the vendor's cloud", "Workers still run on your side", "You do not need to write workers", "History is not stored"], 1, "The cloud receives the history, which can be encrypted on the client side."),
("How is a task for a person done in Temporal?", ["With a built-in user task", "With a signal or update sent to the workflow by your application", "It cannot be done", "Through a form in the Web UI"], 1, "Temporal has no task lists; module 7 shows how to build one."),
],
)
