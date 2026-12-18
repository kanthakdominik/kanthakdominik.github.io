import html, re


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


def extra(h):
    if not h:
        return 0
    words = len(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).split())
    return round(words / 90 + h.count('<pre>') * 1.5)


ERP_MODEL = """
m14erp: start -> callErp (service task, asyncBefore, ${m14fail}, failedJobRetryTimeCycle R1/PT1S)
              -> ship (user task) -> end (end listener ${m14end})
        loose elements: manualErp (user task) -> ship
                        pack (subprocess, input parameter box = "M") with label (user task)
m14fail throws IllegalStateException("ERP returned 503 for order <bk>") unless erpUp = true
"""

MOD_JAVA = """
identityService.setAuthenticatedUserId("demo");          // otherwise the operation log has no user
runtimeService.createProcessInstanceModification(pi)
    .cancelAllForActivity("callErp")
    .startBeforeActivity("manualErp")
    .setVariable("erpSkipped", true)
    .setAnnotation("ERP decommissioned, booked by hand (ticket OPS-12)")
    .execute();
"""

MOD_OUT = """
M14 A incident: type=failedJob activity=callErp msg=ERP returned 503 for order R20684-A1
M14 A after cancel callErp + startBefore manualErp: active=[manualErp] incidents=0 jobs=0 erpSkipped=true
M14 A historic incident: deleted=true resolved=false open=false
M14 A op log: user=demo type=Create entity=ProcessInstance
M14 A op log: user=demo type=ModifyProcessInstance entity=ProcessInstance
              annotation=ERP decommissioned, booked by hand (ticket OPS-12)
"""

MOD2_OUT = """
startBeforeActivity("label")  (inside subprocess pack):     active=[manualErp, label] box=M
same with execute(false, true)  (skipIoMappings=true):      box=null
cancelAllForActivity("manualErp").cancelAllForActivity("label"):
    instance in runtime=0  history state=INTERNALLY_TERMINATED  deleteReason=null
    acts=[s, manualErp(canceled), pack(canceled), label(canceled)]
cancel callErp + ship, startAfterActivity("ship"):          state=COMPLETED acts=[s, callErp, ship(canceled), e]
    end listener ran:                                         "end listener R20684-A3 activity=e"
same with execute(true, false)  (skipCustomListeners=true): end listener did not run
startBeforeActivity("nope"):
    NotValidException: Cannot perform instruction: Start before activity 'nope'; Element 'nope' does not exist
    in process 'm14erp:2:72a1b537-...': element is null
"""

MIG_MODEL = """
v1: start -> approveOld (user task, managers) -> book (service, asyncBefore, ${m14a}) -> wait (user task) -> end
v2: start -> approve    (user task, managers, + boundary timer P3D -> end) -> book (${m14b}) -> wait -> end
instances on v1: 3 at approveOld, 2 waiting at the async job of book
"""

MIG_JAVA = """
MigrationPlan plan = runtimeService.createMigrationPlan(v1, v2)
    .mapEqualActivities().updateEventTriggers()
    .mapActivities("approveOld", "approve")
    .setVariables(Variables.putValue("migratedFrom", "v1"))
    .build();
runtimeService.newMigration(plan).processInstanceIds(atApprove, atBook).execute();
"""

MIG_OUT = """
mapEqualActivities() only: plan builds, instructions [book->book, wait->wait]
executing it on an instance at approveOld:
  MigratingProcessInstanceValidationException: ENGINE-23004 Cannot migrate process instance '7609...':
    Cannot migrate activity instance 'approveOld:7609...':
      There is no migration instruction for this instance's activity

.mapActivities("approveOld", "approve").updateEventTrigger():
  MigrationPlanValidationException: ENGINE-23001 ... is not valid:
    Migration instruction ...{sourceActivityId='approveOld', targetActivityId='approve', updateEventTrigger='true'}
    is not valid: Cannot update event trigger because the activity does not define a persistent event trigger

the plan above, 2 instances synchronously: 58 ms
migrated (was at approveOld): active=[approve] timers=1 migratedFrom=v1 taskDefinitionKey=approve candidate managers=1
new timer due=Mon Dec 21 08:05:06 UTC 2026 (now Fri Dec 18 08:05:06 UTC 2026)
delegate calls after executing the book job:  [m14b@v2/B4 (migrated), m14a@v1/B5 (not migrated)]

batch: newMigration(plan).processInstanceQuery(...processDefinitionId(v1)).executeAsync()
  created in 81 ms: type=instance-migration total=203 perSeed=100 invocationsPerJob=1
  done after 2218 ms, left on v1=0, batch still exists=1, remaining 0 failed 0

v3 wraps approve in a new subprocess sp: plan approve->approve builds and executes,
  active=[approve], executions=2 (the subprocess scope was created)
"""

RESTART_OUT = """
start with amount=100, then amount=250 and note="changed later", then deleteProcessInstance(id, "cancelled by mistake"):
  end listener of t1 ran: "end listener R239-C1 activity=t1"   deleteReason=cancelled by mistake state=INTERNALLY_TERMINATED
deleteProcessInstance(id, "cleanup", true)  (skipCustomListeners): no listener call

restartProcessInstances(pd).startBeforeActivity("t1").processInstanceIds(old).execute():
  new id=bfd99f36-...  old=bfadad1a-...  bk=R239-C1  vars={note=changed later, amount=250}
same with .initialSetOfVariables():
  bk=R239-C1  vars={amount=100}
restart of a running instance:
  ProcessEngineException: ENGINE-13040 Historic process instance 'bfe7...' cannot be restarted.
  It is not completed or terminated.
"""

SUSP_OUT = """
suspendProcessInstanceById(c3):
  task suspended=true, taskQuery().active() finds 0
  taskService.complete      -> SuspendedEntityInteractionException: ENGINE-03043 task with id '...' is suspended.
  taskService.setAssignee   -> SuspendedEntityInteractionException: ENGINE-03043 task with id '...' is suspended.
  runtimeService.setVariable -> OK
  correlate "Paid"          -> MismatchingMessageCorrelationException: Cannot correlate message 'Paid':
                               No process definition or execution matches the parameters
  after activate            -> correlate OK
suspendProcessDefinitionByKey("m14rs", true, null):
  start -> SuspendedEntityInteractionException: ENGINE-03043 Process Definition with id 'm14rs:1:...' is suspended.
  running instance c3 suspended=true  (includeProcessInstances=true)
"""

VER_OUT = """
v1 (versionTag 1.4.0) calls ${legacyPricing}; no bean legacyPricing exists in the current code (as if it had been removed):
completing the user task before it:
  ProcessEngineException: Unknown property used in expression: ${legacyPricing}.
  Cause: Cannot resolve identifier 'legacyPricing'
instance still at t? active=[t]       (the complete was rolled back, the task is still open)

managementService.createProcessDefinitionStatisticsQuery():
  m14mig v10 instances=404   m14mig v11 instances=1   m14mig v1..v9 instances=0
  m14ver v3 tag=1.4.0 instances=1
"""

INC_JAVA = """
String trace = managementService.getJobExceptionStacktrace(incident.getConfiguration());   // configuration = job id
runtimeService.setAnnotationForIncidentById(incident.getId(), "Anna: ERP down, waiting for vendor");
managementService.suspendJobDefinitionById(jobDefinitionId, true);   // true = also the existing jobs
// ... fix data: erpUp = true on all instances ...
Batch b = managementService.setJobRetriesAsync(processInstanceIds, (ProcessInstanceQuery) null, 1);
managementService.activateJobDefinitionById(jobDefinitionId, true);
"""

INC_OUT = """
E incidents after 509 ms; count=50                 (R1/PT1S: one attempt, then the incident)
E stacktrace length=10263 first line=java.lang.IllegalStateException: ERP returned 503 for order R20684-E0
E annotation=Anna: ERP down, waiting for vendor
E setJobRetriesAsync batch type=set-job-retries total=50
E with job definition suspended, 8 s later: incidents=0 jobs with retries>0=50
E after activate: 50 erp calls in 7612 ms; at ship=51
E historic incident: resolved=true end=Fri Dec 18 08:10:51 UTC 2026 annotation=Anna: ERP down, waiting for vendor
"""
