import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm16_code.py'))
code = C['code']

M = dict(
n=16, t="Versioning and instance migration", short="Versions and migration", track="Change and testing",
intro="A process changes faster than its instances finish. In Camunda every model change is a new version next to the old one, and old instances finish on theirs. In Apache KIE the model is compiled into the service code, so once the new version is deployed the old one is simply gone. In this module we check, on a PostgreSQL database, what happens to waiting instances after a model change, after a node id change and after a change of the version attribute. Finally we move instances to a new definition with the migration add-on and a plan that maps nodes.",
lessons=[
("One definition per service", r"""
<p>The <code>order</code> process registers an order, waits for the <code>paid</code> signal and ships the parcel. The service has JDBC persistence from module 13, and the model has an explicit version attribute:</p>
""" + code('xml', C['PROC_EN']) + r"""
""" + code('text', C['START']) + r"""
<p>Four instances are waiting on the <code>wait</code> event. Now I change the model: a <em>Notify</em> script comes after <em>Ship</em>, and the ids of the other nodes and the version attribute stay the same. After a rebuild and restart I send the signal to A1:</p>
""" + code('text', C['NOTIFY_EN']) + r"""
<p>An instance started on the old model went through the new node. The service knows only one definition of the <code>order</code> process and runs every loaded instance according to it, and the instance state stores only the ids of the nodes where tokens stand. The other cases follow from this mechanism:</p>
<table>
<thead><tr><th>Model change</th><th>What a waiting instance does</th></tr></thead>
<tbody>
<tr><td>A new node after the point where it waits</td><td>Goes through it, like A1</td></tr>
<tr><td>A new node before the point where it waits</td><td>Never visits it</td></tr>
<tr><td>A changed condition on a gateway before it</td><td>Nothing, the decision has been made</td></tr>
<tr><td>A changed condition on a gateway after it</td><td>Evaluates the new condition</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>Versions side by side</b></div><p>In Camunda 7 and 8 every deployment of a changed model creates a new definition version, and running instances stay on theirs. Changing the behaviour of old instances needs an explicit migration. Apache KIE is the other way round by default: the new model applies to everyone at once, and what you have to watch is that old instances can still run it.</p></aside>
"""),
("When a node changes its id", r"""
<p>The most common mismatch comes from an editor that gives an element a new id when it is redrawn. I simulated it by changing the event id from <code>wait</code> to <code>waitPay</code>, and sent the signal to instance A2:</p>
""" + code('text', C['RENAMED_EN']) + r"""
<ol>
<li><strong>Reading works.</strong> Variables are in the state block and do not depend on nodes, so <code>GET</code> returns the instance as usual.</li>
<li><strong>Every action on the instance fails.</strong> The state points at node <code>wait</code>, which does not exist in the new definition, so the engine cannot rebuild the instance.</li>
<li><strong>The instance is not in an error state.</strong> It is still active and waiting, it just cannot be moved. Without monitoring of such 400 answers it is easy to miss.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Node ids are a contract</b></div><p>Treat the ids of events, tasks and gateways where instances may wait like column names in a database. Give them readable values by hand, do not change them when reworking the diagram, and check id differences in code review before the change reaches production.</p></aside>
"""),
("The version attribute and orphaned instances", r"""
<p>Since the model has a <code>drools:version</code> attribute, it is tempting to bump it to 2.0 with the change. I rebuilt the service with the <em>Notify</em> model and version 2.0:</p>
""" + code('text', C['VERSION_EN']) + r"""
<p>The three old instances disappeared from the list, reading returns 404 and the signal 412. The rows are still in the database with version 1.0, but the service looks only for instances of the current version. After going back to version 1.0 and another restart they were visible again, and instance B1 became invisible instead.</p>
<p>So the version is only useful when instances are deliberately moved. The migration add-on, described in the next lesson, has endpoints for that, but with the same process id it gave misleading results:</p>
""" + code('text', C['FALSE_OK']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Trap</span><b>Migration reports a success that did not happen</b></div><p>The bulk migration counted one instance, B1, which was already at version 2.0. Migrating the single instance A3 answered <code>instance migrated</code>, yet nothing changed in the database and the instance still returned 404. Check the result of every migration in the database or by reading the instance, not by the text of the answer.</p></div>
<p>Conclusion: with a single process id, do not change the version attribute while instances of the previous one exist. Deploy compatible changes in the same version, and incompatible ones as a new process to which instances are moved by migration.</p>
"""),
("Migrating to a new definition", r"""
<p>Instance migration is handled by a separate add-on. It adds endpoints to the process management API we used in earlier modules, and reads migration plans from the application resources:</p>
""" + code('xml', C['POM']) + r"""
<p>I deployed the new model under a new id, <code>orderv2</code>, next to the old <code>order</code> process. In the new model the event has the id <code>waitPay</code>. First a migration without a plan:</p>
""" + code('text', C['MIG1_EN']) + r"""
<p>The instance moved to the new process but still points at node <code>wait</code>, so it is stuck just as in lesson 2. The engine has to know which node of the old model matches which in the new one. A migration plan tells it, a JSON file with the <code>.mpf</code> extension:</p>
""" + code('text', C['MPF_PATH']) + r"""
""" + code('json', C['MPF']) + r"""
""" + code('text', C['MIG2_EN']) + r"""
<ol>
<li><strong>With the plan the instance carries on.</strong> After migration A4 took the signal on the new node and reached the end.</li>
<li><strong>The plan works retroactively too.</strong> A3, moved earlier without a plan, started moving once the file was added. The plan is applied when the engine loads the instance, not when the endpoint is called.</li>
<li><strong>The bulk endpoint moves all active instances of the process.</strong> The single one is useful for a trial on one instance before migrating everything.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>A migration plan in the API, not in a file</b></div><p>In Camunda 7 a migration plan is built through the API or in the Enterprise Cockpit, with an activity mapping, and the engine validates it before running. In Camunda 8 the element mapping is passed in the migration command. In Apache KIE the plan is a file in the service code, so it reaches production together with the new model and goes through code review.</p></aside>
"""),
("A change strategy in practice", r"""
<p>The experiments give three kinds of change, and each needs a different approach:</p>
<table>
<thead><tr><th>Kind of change</th><th>Example</th><th>How to deploy</th></tr></thead>
<tbody>
<tr><td>Compatible</td><td>A new node after the waiting points, a new variable, a new condition further on</td><td>Same id and same version, an ordinary deployment</td></tr>
<tr><td>Incompatible, with a mapping</td><td>A changed id of a waiting node, a new task instead of an old one</td><td>New process id, an <code>.mpf</code> plan, a trial migration of one instance, then the bulk one</td></tr>
<tr><td>Incompatible, with no sensible mapping</td><td>A completely different flow</td><td>New process id without migration, the old one stays in the service until its instances end</td></tr>
</tbody>
</table>
<p>The order of steps for an incompatible change is worth writing down, because a mistake in it means instances that cannot be moved:</p>
<ol>
<li><strong>Keep the old process in the service.</strong> Without its definition, instances cannot be loaded or moved.</li>
<li><strong>Add the new process under a new id, plus the migration plan.</strong> The plan maps every node where instances may wait, and new instances already start in the new process.</li>
<li><strong>Move one instance and check it.</strong> Read it from the new endpoint and run a step on it in a test environment with a copy of the data.</li>
<li><strong>Move the rest and remove the old process later.</strong> Only when a query to the database or the Data Index returns no instance of the old process.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>Every model change is a question about waiting instances</b></div><p>When reviewing a change to a BPMN file, ask three questions: did the id of any waiting node change, did the version attribute change, and will instances at the waiting points go through the new logic the way you want. The file diff answers the first two, the table from lesson 1 the third.</p></aside>
"""),
],
quiz=[
("What did instance A1 do after a model with a new Notify node after its waiting point was deployed?", ["Finished on the old model", "Went through Notify", "Got stuck", "Got a 400 error"], 1, "The service knows only one definition of the order process."),
("What did the signal return after the event id changed from wait to waitPay?", ["200", "400 Unknown node id: [uuid=wait]", "404", "The instance went into error"], 1, "Reading the instance still worked."),
("What happened to old instances after drools:version changed from 1.0 to 2.0?", ["They moved to 2.0", "They vanished from the list, GET 404, signal 412, rows stayed in the database", "They were deleted", "They worked as before"], 1, "After going back to 1.0 they were visible again."),
("What did migrating a single instance with the same process id report?", ["An error", "instance migrated, although nothing changed in the database", "An empty answer", "A request for a plan"], 1, "Check the migration result in the database or by reading."),
("Where does an .mpf migration plan live?", ["In the Data Index", "In src/main/resources/META-INF/migration-plan/", "In the migrate request body", "In the console"], 1, "It reaches production with the service code."),
("When does the engine apply a migration plan?", ["When the migrate endpoint is called", "When the instance is loaded", "When the service restarts", "Every hour"], 1, "That is why A3 started moving once the file was added."),
("How do you deploy a compatible change, such as a node after the waiting points?", ["New id and migration", "Same id and same version", "Bump the version", "Delete old instances"], 1, "Waiting instances will go through the new node."),
],
)
