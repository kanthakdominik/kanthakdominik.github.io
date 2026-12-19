import os, runpy
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm02_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=2, t="Operaton and CIB seven up close", short="Operaton and CIB seven", track="Decision",
intro="Both forks grew from the same code and were started a week apart in October 2024, but today they are different projects: different people, a different release rhythm and a different attitude to change. This module looks at them up close, with numbers from the repositories and the documentation: who builds them, which version lines are maintained, what they added beyond Camunda 7.24 and how to choose between them. One lesson briefly describes the other three forks.",
lessons=[
("Who builds each fork", r"""
<p>The code of both forks is open, so the commit history tells the most about the people behind each project. We fetched both repositories (without file contents, the history is enough) and counted the activity of the last six months, from June to December 2026:</p>
""" + code('text', C['GIT']) + r"""
<p>The number of people is the same, 18 in each project, but the structure is completely different. In Operaton one person made more than half of the human commits, and the rest is spread over many contributors from different companies, as the e-mail domains show: consultancies, small software houses, even a large railway operator. On top of that, bots that update dependencies make almost as many commits again. In CIB seven the three most active people work at a similar pace, but three quarters of the commits come from the addresses of one company, CIB software in Munich.</p>
<table>
<thead><tr><th>Aspect</th><th>Operaton</th><th>CIB seven</th></tr></thead>
<tbody>
<tr><td>Who runs the project</td><td>A community with no single company at its centre, decisions in public on GitHub</td><td>CIB software GmbH, which also sells support</td></tr>
<tr><td>People in the last 6 months</td><td>18 people, 505 commits</td><td>18 people, 262 commits</td></tr>
<tr><td>Concentration</td><td>One person has 54% of human commits</td><td>One company has 77% of commits</td></tr>
<tr><td>Automation</td><td>477 commits by dependency update bots</td><td>No bot commits on the main branch</td></tr>
<tr><td>Licence</td><td>Apache 2.0</td><td>Apache 2.0</td></tr>
</tbody>
</table>
<p>Neither structure is better in itself. In Operaton the risk is the dependence on one very active person, and the advantage is that no company can change the project's direction on its own. In CIB seven the risk is the dependence on one company's business decisions, and the advantage is that this company earns money from support and has a reason to keep the project going.</p>
""" + frame('tip', 'Tip', 'Do the same before you decide', r"""<p>The numbers in this lesson are from December 2026. Before you choose a fork, repeat these commands on the current repository. Fetching only the history with <code>--filter=blob:none</code> takes a dozen seconds and gives you a picture you will not find on the project's website.</p>""") + r"""
"""),
("Version lines and their support", r"""
<p>The most important practical difference between the forks is which versions are maintained and which stack they run on. It decides whether your Spring Boot 3.5 application can move to a fork without migrating Spring Boot at the same time. The tag history shows the release rhythm:</p>
""" + code('text', C['TAGS']) + r"""
<p>Operaton publishes a new patch version roughly every month, always on a Friday. CIB seven publishes minor versions twice a year, in May and November, with patches within a line in between. Both projects describe their support policy, but in different places: Operaton in its <code>SECURITY.md</code> file, CIB seven on the release schedule page of its documentation.</p>
""" + code('text', C['SECURITY']) + r"""
<table>
<thead><tr><th>Line</th><th>Spring Boot</th><th>First release</th><th>Status in December 2026</th></tr></thead>
<tbody>
<tr><td>Operaton 1.1.x</td><td>3.5</td><td>February 2026</td><td>End of life, last release 1.1.5 in July 2026</td></tr>
<tr><td>Operaton 2.1.x</td><td>4.0</td><td>April 2026</td><td>End of life, last release 2.1.6</td></tr>
<tr><td>Operaton 2.2.x</td><td>4.1</td><td>October 2026</td><td>The only maintained line</td></tr>
<tr><td>CIB seven 2.1.x</td><td>3.5</td><td>November 2025</td><td>Maintenance until May 2027, based on Camunda 7.24</td></tr>
<tr><td>CIB seven 2.2.x</td><td>3.5 or 4.0</td><td>May 2026</td><td>Maintenance until November 2027</td></tr>
<tr><td>CIB seven 3.0.x</td><td>4.1</td><td>November 2026</td><td>Latest, planned until May 2028</td></tr>
</tbody>
</table>
<ol>
<li><strong>Operaton requires Spring Boot 4 today.</strong> The 1.1.x line on Spring Boot 3.5 was a faithful continuation of Camunda 7.24 and a great first step, but since summer 2026 it gets no fixes. Choosing Operaton means planning Spring Boot 4 together with the migration.</li>
<li><strong>CIB seven gives more time on Spring Boot 3.5.</strong> The 2.2 line is built in two variants, for Spring Boot 3.5 and 4.0, and is supported until November 2027. It is the only maintained path from Camunda 7 to a fork today without changing Spring Boot.</li>
<li><strong>Both newest lines go further.</strong> Operaton 2.2 and CIB seven 3.0 run on Spring Boot 4.1 and Jakarta EE 11. CIB seven 3.0 also moved to Jackson 3 and removed the old Cockpit, Tasklist and Admin applications. Module 4 shows what that means for the code.</li>
</ol>
"""),
("What the forks added beyond Camunda 7.24", r"""
<p>Both projects started at parity with Camunda 7.24, but after a year each has its own additions. Some are plain stack modernisation, some are new features, and some affect the migration because they change default behaviour. Here is an overview based on the release notes of both projects:</p>
<table>
<thead><tr><th>Area</th><th>Operaton 2.2</th><th>CIB seven 3.0</th></tr></thead>
<tbody>
<tr><td>Stack</td><td>Spring Boot 4.1, Jakarta EE 11, Java 17/21/25, JUnit 6</td><td>Spring Boot 4.1, Jakarta EE 11, Java 17–25, Jackson 3</td></tr>
<tr><td>Web applications</td><td>The old Cockpit, Tasklist, Admin plus the new <em>webapps-neo</em> as a technical preview</td><td>Only the new webclient, the old applications removed</td></tr>
<tr><td>Modelling</td><td>Its own <code>operaton:</code> namespace next to <code>camunda:</code></td><td>A built-in browser modeler with its own tables</td></tr>
<tr><td>Job executor</td><td>Job acquisition with <code>SKIP LOCKED</code></td><td>Retry cycles for external tasks</td></tr>
<tr><td>AI</td><td>Nothing in the core</td><td>AI Agent Connector, an MCP plugin for the REST API</td></tr>
<tr><td>Security</td><td>Pinned Netty and Jackson versions with fixes</td><td>A deny list for expressions and scripts, on by default</td></tr>
<tr><td>Database schema</td><td>Version 7.25, the same tables as 7.24</td><td>Version 3.0 with a new index and optional webclient tables</td></tr>
</tbody>
</table>
<p>The key observation is that CIB seven changes more. It has its own UI, a modeler and AI features, and in version 3.0 it removed the old web applications and tightened expression security. Operaton stays closer to Camunda 7: the old applications still work, and the new ones are an add-on you have to switch on. This is not a verdict, only a difference in strategy, but it has a direct effect on the migration.</p>
""" + frame('c7', 'CIB seven', 'New tables appear on their own', r"""<p>In the lab we started CIB seven 2.2.0 on a copy of a Camunda 7.24 database with the default <code>schema-update: true</code>. Without asking, the engine created nine new modeler and chat tables (<code>mod_*</code>, <code>chat_messages</code>), and the number of tables in the database went from 49 to 58. In version 3.0 these tables are optional and controlled by the <code>webclientExtensionsEnabled</code> setting. Module 8 returns to this in detail.</p>""") + r"""
""" + frame('c7', 'Operaton', 'The new applications are off by default', r"""<p>In Operaton 2.2 the new web applications are switched on with the property <code>operaton.bpm.webapp.neo.enabled=true</code>. They are then served at the application root, while the old ones stay under <code>/operaton/</code>. Without the property everything looks as in Camunda 7, only under a different path.</p>""") + r"""
"""),
("The other three forks in brief", r"""
<p>Operaton and CIB seven are the largest and oldest, which is why the course focuses on them. At the end of 2026 three more forks publish new versions regularly. Their migration mechanism is similar (packages and dependencies change, the database stays), so much of what you learn here carries over to them as well.</p>
<table>
<thead><tr><th>Fork</th><th>Who stands behind it</th><th>Latest release</th><th>What sets it apart</th></tr></thead>
<tbody>
<tr><td>Fluxnova</td><td>FINOS, the fintech foundation in the Linux Foundation; backers include Fidelity, NatWest, Deutsche Bank, Capital One, BMO</td><td>3.1.1, October 2026, Spring Boot 4.0</td><td>Neutral foundation governance, gradually replacing parts of Camunda with its own, for example Cockpit</td></tr>
<tr><td>EximeeBPMS</td><td>Consdata S.A., Poznań, Poland</td><td>1.4.1, November 2026, Spring Boot 4.1</td><td>Forked from 7.23.0 in March 2025; script security, business events through a transactional outbox, CMMN removed</td></tr>
<tr><td>OrqueIO</td><td>A team in Paris, founders with Carrefour experience</td><td>2.2.0, December 2026, Spring Boot 4.1</td><td>One open edition, support promised until 2032, a small community</td></tr>
</tbody>
</table>
<ol>
<li><strong>Fluxnova</strong> fits organisations in the financial industry that value foundation governance more than compatibility with Camunda 7, because the project is deliberately moving away from it.</li>
<li><strong>EximeeBPMS</strong> is interesting for teams in Poland, because support and a contract can be signed with a local company. It started from 7.23 and later took in the 7.24 changes.</li>
<li><strong>OrqueIO</strong> has the newest stack and a long support promise, but the smallest community, so the question of its long-term health matters most here.</li>
</ol>
<p>A detailed comparison of all five forks, with the story of how they started, is on the <a href="/knowledge/engines/camunda-7-forks/">Camunda 7 forks</a> page in the knowledge base.</p>
"""),
("How to choose between Operaton and CIB seven", r"""
<p>Choosing a fork is a decision about a supplier for years, so make it by explicit criteria rather than by which project has the nicer website. The table below turns the facts from the previous lessons into questions your team should answer:</p>
<table>
<thead><tr><th>Question</th><th>Points to Operaton</th><th>Points to CIB seven</th></tr></thead>
<tbody>
<tr><td>Can you move to Spring Boot 4 now?</td><td>Yes, it is planned anyway</td><td>No, you need another year on Spring Boot 3.5 (line 2.2)</td></tr>
<tr><td>Do you need a support contract?</td><td>A partner company or your own team is enough</td><td>Yes, ideally from the company that develops the engine</td></tr>
<tr><td>How much do you care about staying close to Camunda 7?</td><td>A lot, you want to keep the road to Camunda 8 open</td><td>Less, new features matter more</td></tr>
<tr><td>Do operators use Cockpit every day?</td><td>Yes, Cockpit stays in its familiar form</td><td>You accept the new webclient interface</td></tr>
<tr><td>Do you want AI features and a browser modeler?</td><td>Not needed</td><td>Yes</td></tr>
<tr><td>How often do you want to upgrade?</td><td>Monthly, in small steps</td><td>Twice a year, in bigger steps</td></tr>
</tbody>
</table>
<p>If the answers are split evenly, the first two usually decide. The course takes the application to both forks, so you can do what we did in the lab: move a copy of your application to both and compare how many manual fixes each needs. For our order application, module 13 collects the results of that comparison.</p>
""" + frame('prod', 'From a real project', 'Write the decision down', r"""<p>Record the choice in a short architecture decision record: the chosen fork, the version line, the reason, a review date and the conditions under which you would change the decision (for example the project's activity falling below a set level). In a year someone will ask why this fork, and the numbers in this lesson will be out of date.</p>""") + r"""
"""),
],
quiz=[
("How many people committed to each fork in the second half of 2026?", ["5 each", "18 each", "Operaton 100, CIB seven 10", "50 each"], 1, "18 people each, but with a different structure of activity."),
("What is the main risk of the CIB seven project structure?", ["No licence", "Dependence on one company's decisions", "No releases", "No Java 17"], 1, "Three quarters of the commits come from CIB software addresses."),
("Which Operaton line was maintained in December 2026?", ["1.1.x", "2.1.x", "2.2.x", "All of them"], 2, "SECURITY.md: only 2.2.x; 1.1.5 was the last version on Spring Boot 3.5."),
("Which fork line that is maintained today lets you stay on Spring Boot 3.5?", ["Operaton 2.2", "CIB seven 2.2", "CIB seven 3.0", "None"], 1, "CIB seven 2.2 builds variants for Spring Boot 3.5 and 4.0, supported until November 2027."),
("What did CIB seven 3.0 do with the old Cockpit, Tasklist and Admin applications?", ["Nothing", "Removed them, the webclient remains", "Moved them under /operaton", "Made them paid"], 1, "In 3.0 there is only the new webclient."),
("What happened after starting CIB seven 2.2.0 on a copy of a Camunda 7.24 database with schema-update: true?", ["Nothing", "The engine created 9 new modeler and chat tables", "It deleted the history", "It renamed the ACT_ tables"], 1, "The number of tables went from 49 to 58."),
("How are the new web applications switched on in Operaton 2.2?", ["They are always on", "With the property operaton.bpm.webapp.neo.enabled=true", "With a separate licence", "They cannot be"], 1, "They are off by default."),
],
)
