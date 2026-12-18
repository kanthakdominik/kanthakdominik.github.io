M = dict(
n=25, t="Migrating from Camunda 7", short="Migrating from C7", track="Wrapping up",
intro="How to move an existing solution from Camunda 7 to 8.10: assessment and choice of strategy, the tools (the migration skill, Diagram Converter, OpenRewrite recipes, Data Migrator), rewriting code, moving running instances and history, and the order of steps on cut-over day.",
lessons=[
("Why and when", r"""
<p>Camunda 7 Community Edition no longer gets new releases, and the Enterprise edition has extended but finite support. Some companies move to forks (Operaton, CIB seven), but if you stay with Camunda, the target platform is Camunda 8. Migration is not a version upgrade: the architecture changes, and so do the way code integrates and the way data is stored.</p>
<p>Before anyone touches the code, it is worth answering three questions:</p>
<ol>
<li><strong>How tightly is the code tied to the engine?</strong> Java delegates, listeners and engine API queries inside a transaction are the most work. External tasks move most easily, because they already work like job workers.</li>
<li><strong>Do running instances need to be moved?</strong> Processes that take minutes can be "drained" in C7 while new ones start in C8. Processes that take months usually have to be moved.</li>
<li><strong>Is history needed in C8?</strong> Often it is enough to leave it in a read-only C7 archive.</li>
</ol>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Draining is the simplest data migration</b></div><p>If processes finish within days, start new instances in C8 from a set date and let the old ones finish in C7. There is no state to move, the risk is lowest, and the only cost is running both platforms for a short time.</p></aside>
"""),
("The tools in 8.10", r"""
<p>Camunda provides a set of tools that cover different parts of the migration. None of them does everything, so it is good to know what each one is for.</p>
<table>
<thead><tr><th>Tool</th><th>What it does</th><th>Watch out for</th></tr></thead>
<tbody>
<tr><td>Migration skill for AI agents</td><td>guides you through the phases: assessment, model conversion, code conversion, validation; it can also move tests to CPT</td><td>moving tests requires target version 8.9 or newer, otherwise it only produces a report</td></tr>
<tr><td>Diagram Converter</td><td>converts BPMN, DMN and C7 forms, and reports findings as REVIEW, WARNING or TASK</td><td>the findings need reviewing; conversion does not fix the logic</td></tr>
<tr><td>Code Conversion Utilities</td><td>mapping tables, a pattern catalogue and OpenRewrite recipes that rewrite client, delegate and worker code</td><td>the recipes are in the Enterprise repository and still under development</td></tr>
<tr><td>Data Migrator</td><td>moves running instances in wait states, optionally history</td><td>it has requirements on the models and skips some cases</td></tr>
</tbody>
</table>
<p>A sensible order is: first run Diagram Converter on all models to see the scale of the problems, then the recipes on one module to judge how much code the automation rewrites and how much has to be done by hand. The migration skill can drive these steps, but a person still reviews the results.</p>
"""),
("Models and code", r"""
<p>Most BPMN elements carry over unchanged, but Camunda 7's extension attributes have no direct counterparts. The most common changes in models:</p>
<table>
<thead><tr><th>Camunda 7</th><th>Camunda 8</th></tr></thead>
<tbody>
<tr><td><code>camunda:class</code>, <code>camunda:delegateExpression</code></td><td>a job type (<code>zeebe:taskDefinition</code>) handled by a job worker</td></tr>
<tr><td>JUEL expressions <code>${amount &gt; 1000}</code></td><td>FEEL <code>=amount &gt; 1000</code></td></tr>
<tr><td>JavaScript or Groovy scripts in tasks</td><td>FEEL in a script task, or a job worker</td></tr>
<tr><td>execution listeners with Java classes</td><td>execution listeners handled by job workers</td></tr>
<tr><td>embedded HTML forms</td><td>Camunda Forms, or your own application on API v2</td></tr>
</tbody>
</table>
<p>In the code, <code>JavaDelegate</code> needs the most changes. A delegate ran in the engine's transaction and could read and change everything through <code>DelegateExecution</code>. A worker receives a job with selected variables and returns a result:</p>
<pre><code class="language-java">// Camunda 7
public class ChargeCard implements JavaDelegate {
    public void execute(DelegateExecution ex) {
        String id = (String) ex.getVariable("paymentId");
        ex.setVariable("charged", payments.charge(id));
    }
}

// Camunda 8
@JobWorker(type = "charge-card")
public Map&lt;String, Object&gt; chargeCard(@Variable String paymentId) {
    return Map.of("charged", payments.charge(paymentId));
}
</code></pre>
<p>The change looks innocent, but it carries a change of semantics: there is no longer a shared transaction with the engine, so the worker must be idempotent, and technical errors turn into retries and incidents rather than a transaction rollback.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The meanings of the keys are swapped</b></div><p>In C7 <code>processDefinitionKey</code> is the process id from the model and <code>processDefinitionId</code> is the technical identifier of a version. In C8 it is the other way round: <code>processDefinitionId</code> is the id from the model, and <code>processDefinitionKey</code> is the numeric key of a deployed version. This is a common trap when rewriting queries and integrations.</p></aside>
"""),
("Moving running instances and history", r"""
<p>Data Migrator moves instances that are in a wait state (a user task, a message receive, a timer and the like). In C8 it creates for each one an instance starting from a none start event and immediately moves it to the right place. Hence the requirement on the model: it must have a none start event with an execution listener of type <code>migrator</code>, which recognises migrated instances and skips the start logic for them. Diagram Converter can add this listener.</p>
<p>The migrator skips instances it cannot move safely, for example those with an active multi-instance or when the C8 model lacks a matching element, and reports them so they can be handled by hand. It does not move models, code or users. Due dates and priorities of tasks also have to be moved separately. Variables serialised as Java objects need their own conversion, because C8 stores variables as JSON.</p>
<p>History is a separate mode of the migrator with a narrower scope: it works for Self-Managed with a relational database as secondary storage, with C7 stopped. Check its maturity status in the documentation for your version before planning on it.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>Variables as Java objects</b></div><p>In C7 you could store any serialisable Java object in a variable. After migration such data is unreadable for FEEL and for workers in other languages. It is good to start cleaning up while still in C7: replace objects with JSON and test that before the migration.</p></aside>
"""),
("Cut-over day", r"""
<p>When you move running instances, the order of steps matters, because no instance may live in both systems at once:</p>
<ol>
<li><strong>Stop C7.</strong> The engine must no longer move instances forward, because the migrator reads its state.</li>
<li><strong>Run the instance migration.</strong> Instances in wait states go to C8, and the skipped ones end up in the report.</li>
<li><strong>Start C8 with the workers.</strong> The instances continue from where they were waiting.</li>
<li><strong>If needed, move the history.</strong> This can run while C8 is already working.</li>
<li><strong>Remove the <code>migrator</code> listeners and redeploy the models.</strong> New instances then start without traces of the migration.</li>
<li><strong>Handle the skipped instances.</strong> By hand, or by finishing them in C7 kept running only for reading and for these cases.</li>
</ol>
<p>Rehearse the cut-over on a copy of production data at least once, measuring the time. That time sets the maintenance window, and data surprises (old process versions, odd variables) only show up on real data.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Migration in waves</b></div><p>Instead of moving all processes at once, a team migrated one business area every few weeks. Each wave taught something that sped up the next, and the risk in each maintenance window was small. The price was running both platforms for half a year.</p></aside>
"""),
],
quiz=[
("Which C7 integration style carries over most easily?", ["JavaDelegate", "External tasks", "Groovy scripts", "Embedded forms"], 1, "External tasks already work much like job workers."),
("What does Diagram Converter do?", ["Moves instances", "Converts BPMN, DMN and forms and reports findings", "Rewrites Java code", "Creates a cluster"], 1, "The findings have the levels REVIEW, WARNING and TASK."),
("What does Data Migrator require of the C8 model?", ["A message start event", "A none start event with a migrator listener", "No user tasks", "A start form"], 1, "The listener lets the start logic be skipped for migrated instances."),
("What does processDefinitionKey mean in C8?", ["The id from the model", "The numeric key of a deployed version", "The file name", "The tenant"], 1, "The meanings of the keys are swapped compared with C7."),
("What is the right order on cut-over day?", ["Start C8, migrate, stop C7", "Stop C7, migrate instances, start C8, history, remove listeners", "Migrate history, then instances", "Everything in parallel"], 1, "An instance must not live in both systems at once."),
("When is draining C7 a good choice?", ["When processes take months", "When processes finish quickly", "Never", "Only in SaaS"], 1, "Short processes can finish in C7 while new ones start in C8."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm25_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
