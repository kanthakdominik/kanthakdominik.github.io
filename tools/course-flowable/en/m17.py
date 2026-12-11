import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm17_code.py'))
code = C['code']

M = dict(
n=17, t="Instance migration and batches", short="Migration", track="Operations and quality",
intro="What to do with instances that run on an old process version: migrating one instance, validation and activity mapping, the migration document in JSON and REST, migrating many instances in a batch, migrating CMMN cases, and a step-by-step plan for rolling out a new model version.",
lessons=[
("Old instances and new versions", r"""
<p>Deploying a new process version does not change instances that are already running. Each instance is tied to the version it started with, and it finishes according to that version. New instances start on the latest version. So several versions of the same process live in the database at once, sometimes for months if the process is long.</p>
<table>
<thead><tr><th>What to do with old instances</th><th>When it is a good choice</th></tr></thead>
<tbody>
<tr><td>Let them finish on the old version</td><td>The change only concerns new cases, or processes are short</td></tr>
<tr><td>Move them to the new version</td><td>A bug fix, a new legal requirement, a change that must cover all running cases</td></tr>
<tr><td>Cancel and start again</td><td>The model changed so much that mapping makes no sense, and there are few instances</td></tr>
</tbody>
</table>
<p>The first way is the safest, and worth choosing whenever possible. It does require the Java code the old version uses to still exist in the application. A delegate removed from the code because "the new version no longer uses it" will blow up old instances on its first call. This lesson and the next ones are about the second way: migration.</p>
<p>The example throughout the module is an order process in two versions. Version 2 adds approval of large orders, changes the id of the packing task and adds a timer to it:</p>
""" + code('text', C['VERSIONS']) + r"""
"""),
("Migrating one instance", r"""
<p>Migration switches an instance to another definition and moves its active elements to elements of the new model. Elements with the same id are matched by the engine itself. The rest need a mapping. Before you change anything, check whether the migration will succeed:</p>
""" + code('java', C['VALIDATE']) + r"""
<p>Instance A waits on the <code>check</code> task, which exists in both versions, so it moves without extra settings. Instance B waits on <code>pack</code>, which no longer exists in version 2. An attempt to migrate without a mapping ends in an exception and changes nothing. With a mapping it goes through:</p>
""" + code('java', C['MIGRATE']) + code('text', C['MIGRATE_LOG']) + r"""
<ol>
<li>The task kept its id and the person who claimed it. Anna still sees it on her list, now under the new name from version 2.</li>
<li>The timer attached to the packing task in version 2 was created during migration, so it counts 24 hours from the migration, not from when the task was created.</li>
<li>Instance A moved to version 2, and once the check is completed it will go to the new approval task that version 1 did not have.</li>
</ol>
<p>Besides one-to-one mapping, the API has forms for splitting one activity into several parallel ones and for merging several into one:</p>
""" + code('java', C['MAPPINGS']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Note</span><b>Migration does not run skipped steps</b></div><p>If version 2 added a task before the point where the instance waits, migration does not run it. The instance simply never passes through the new step. When the new step is mandatory, for example a legal check, map the instance right to it, or fill in the missing data with a script run during migration (<code>preUpgradeScript</code>, <code>postUpgradeJavaDelegate</code>).</p></aside>
"""),
("The migration document", r"""
<p>Everything you build in code can be saved as a JSON document. The document describes where to migrate, how to map activities and which variables to add. It is a good format for review by a second person and for keeping in the repository next to the model that introduced the change:</p>
""" + code('json', C['DOC_JSON']) + r"""
<p>The REST API from module 13 accepts the same document. So migration can be started from an operations tool or a deployment pipeline without writing Java. We checked this on the <code>flowable-rest</code> server: the instance moved to version 2 with the <code>packParcel</code> task.</p>
""" + code('text', C['DOC_REST']) + r"""
<p>In code, the document comes from the builder and can be used to validate all instances of the old version at once. The result holds a message for every instance that would fail:</p>
""" + code('java', C['DOC_CODE']) + r"""
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>The migration document is part of the change</b></div><p>When a model change alters the ids of active elements, the migration document should be written in the same code review as the model. Later nobody remembers which task was renamed to which.</p></aside>
"""),
("Batch migration", r"""
<p>Migrating all instances in one transaction works for a few dozen instances. With thousands, the transaction takes too long, locks tables, and one error rolls everything back. A batch splits the work: each instance is a separate part run by an asynchronous job, and each part's result is stored separately.</p>
""" + code('java', C['BATCH']) + r"""
<p>A test with four version 1 instances, two waiting on <code>check</code> and two on <code>pack</code>, with no mapping for <code>pack</code>:</p>
""" + code('text', C['BATCH_LOG']) + r"""
<ol>
<li>The batch ended with status <code>completed</code>, although half of the parts failed. The status says the work is finished, not that everything succeeded. Always check the list of failed parts.</li>
<li>Instances that could not be moved stayed on version 1 unchanged. You can fix the document and run a second batch just for them.</li>
<li>Parts are run by the job executor, so the migration pace depends on its settings, and the load spreads across the cluster nodes.</li>
</ol>
<p>A batch is a general engine mechanism, not only for migration. History deletion in module 16 worked the same way. All batches show up in <code>managementService.createBatchQuery()</code>, with their type, status and description.</p>
"""),
("Migrating CMMN cases", r"""
<p>Cases have their own migration service, <code>CmmnMigrationService</code>, built in a similar way. The difference comes from the nature of CMMN. In a process what matters is where the token is. In a case what matters is the state of each plan item, and a new version may add items that, by the new model, should already be active.</p>
""" + code('java', C['CASE']) + r"""
<p>Plain migration did not create the new task, although in version 2 it is active from the start of the case. The engine does not guess whether a running case should get it. You have to say so explicitly, in one of two ways:</p>
<table>
<thead><tr><th>Setting</th><th>What it does</th></tr></thead>
<tbody>
<tr><td><code>addActivatePlanItemDefinitionMapping</code></td><td>Activates the given item in the migrated case</td></tr>
<tr><td><code>enableAutomaticPlanItemInstanceCreation</code></td><td>Creates every new item whose state follows from the new model</td></tr>
<tr><td><code>addTerminatePlanItemDefinitionMapping</code></td><td>Ends an item that should not be there in the new version</td></tr>
<tr><td><code>addMoveToAvailablePlanItemDefinitionMapping</code></td><td>Moves an item back to "available", for example when the new version gave it an entry criterion</td></tr>
<tr><td><code>addChangePlanItemIdMapping</code></td><td>Moves an item to a new id, the counterpart of activity mapping in BPMN</td></tr>
</tbody>
</table>
<p>Automatic creation is convenient, but it acts on the whole difference between versions. When the new version adds several items and only some of them should appear in running cases, use explicit mappings.</p>
"""),
("A rollout plan for a new version", r"""
<p>Migration is an operation on production data and cannot be undone with one command. Going back from version 2 to version 1 is another migration, with its own mapping, and it is not always possible. So it pays to have a fixed plan:</p>
<ol>
<li><strong>Compare the models.</strong> List the elements that disappeared, changed id or got new boundary events. The version comparison in the Playground section of this site shows this on the diagram.</li>
<li><strong>Count instances by position.</strong> A query for active tasks and jobs of the old version shows how many instances stand at which element. Elements with no instances need no mapping.</li>
<li><strong>Write the migration document.</strong> Review it together with the model and add a test that migrates an instance at every important position, as in module 15.</li>
<li><strong>Deploy the new version and validate.</strong> Validating all old-version instances in production changes nothing, and shows cases the test did not foresee.</li>
<li><strong>Migrate in a batch and check the failed parts.</strong> For the remaining instances, fix the document or decide that they finish on the old version.</li>
<li><strong>Keep the old code until the end.</strong> Delegates, beans and classes used by the old version must exist as long as even one of its instances does.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>Same idea, different API</b></div><p>Camunda 7 has migration with a migration plan (<code>createMigrationPlan</code>, <code>mapEqualActivities</code>, <code>mapActivities</code>) and synchronous or batch execution, also with validation beforehand. The concepts carry over directly. The details differ, for example which elements and events can be migrated, so a plan from Camunda has to be checked with a test on Flowable, not rewritten blindly.</p></aside>
"""),
],
quiz=[
("What happens to running instances after a new process version is deployed?", ["They move to the new version", "They finish on the version they started with", "They are cancelled", "They stop"], 1, "Only migration moves them to the new version."),
("Why did migrating an instance waiting on pack to version 2 without a mapping fail?", ["Because the task was claimed", "Because version 2 has no activity with the id pack", "Because version 2 has a timer", "Because the instance had variables"], 1, "Elements with the same id are matched by the engine, others need a mapping."),
("What happened to the task after migration with the mapping pack → packParcel?", ["A new unassigned task was created", "It kept its id and assignee and got the new name", "It was completed", "It stayed on version 1"], 1, "Anna still saw it on her list."),
("How do you run a migration without writing Java?", ["You cannot", "Send the JSON migration document to a migrate endpoint in REST", "Change the version in the table", "Through the Actuator"], 1, "The same document works in code and in REST."),
("What does the completed status of a migration batch mean?", ["All instances were moved", "The work is finished; check the list of failed parts", "The batch failed", "The batch waits for the executor"], 1, "In the test, completed meant 2 successful and 2 failed parts."),
("Why did plain case migration not create the new task from version 2?", ["It is a bug", "The engine does not guess whether a running case should get a new item; you have to say so with a mapping", "Because the task had an entry criterion", "Because cases cannot be migrated"], 1, "addActivatePlanItemDefinitionMapping or enableAutomaticPlanItemInstanceCreation helped."),
("What must not be removed from the application after deploying a new version?", ["The old BPMN file from the repository", "Code used by the old version, while its instances exist", "History", "Tests"], 1, "A removed delegate blows up old instances on the first call."),
],
)
