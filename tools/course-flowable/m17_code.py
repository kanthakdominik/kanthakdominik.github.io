import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


VERSIONS = """
version 1:  start → Check order (check) → Pack (pack) → end

version 2:  start → Check order (check) → Approve large order (approve)
                  → Pack parcel (packParcel, boundary timer PT24H) → end
"""

VALIDATE = """
ProcessInstanceMigrationValidationResult result = processMigrationService
        .createProcessInstanceMigrationBuilder()
        .migrateToProcessDefinition(newDefinitionId)
        .validateMigration(processInstanceId);

// instance A at "check":  valid, no messages
// instance B at "pack":   not valid
//   Process instance (id:'909e…') has a running Activity (id:'pack')
//   that is not mapped for migration (Or its Multi-Instance parent)
"""

MIGRATE = """
processMigrationService.createProcessInstanceMigrationBuilder()
        .migrateToProcessDefinition("order", 2)
        .addActivityMigrationMapping(ActivityMigrationMapping.createMappingFor("pack", "packParcel"))
        .withProcessInstanceVariable("migratedFrom", 1)
        .migrate(processInstanceId);
"""

MIGRATE_LOG = """
before  B  pack       (Pack,         task 90a3, assignee anna)  version 1, timers 0
after   B  packParcel (Pack parcel,  task 90a3, assignee anna)  version 2, timers 1
           variables: migratedFrom = 1

before  A  check      (Check order,      task 909c)  version 1
after   A  check      (Check order (v2), task 909c)  version 2
"""

MAPPINGS = """
ActivityMigrationMapping.createMappingFor("pack", "packParcel")                  // one to one
ActivityMigrationMapping.createMappingFor("review", List.of("legal", "finance"))  // split into parallel
ActivityMigrationMapping.createMappingFor(List.of("legal", "finance"), "decide")  // merge
"""

DOC_JSON = """
{
  "toProcessDefinitionKey": "order",
  "toProcessDefinitionVersion": 2,
  "activityMappings": [
    { "fromActivityId": "pack", "toActivityId": "packParcel" }
  ],
  "enableActivityMappings": [],
  "processInstanceVariables": { "migratedFrom": 1 }
}
"""

DOC_REST = """
# one instance
POST /service/runtime/process-instances/{processInstanceId}/migrate
# all instances of a definition, in one transaction or as a batch
POST /service/repository/process-definitions/{processDefinitionId}/migrate
POST /service/repository/process-definitions/{processDefinitionId}/batch-migrate

body: the migration document above
"""

DOC_CODE = """
ProcessInstanceMigrationDocument doc = builder.getProcessInstanceMigrationDocument();
String json = doc.asJsonString();          // store it next to the model, review it like code

ProcessInstanceMigrationValidationResult all = processMigrationService
        .createProcessInstanceMigrationBuilderFromProcessInstanceMigrationDocument(doc)
        .validateMigrationOfProcessInstances(oldDefinitionId);
"""

BATCH = """
Batch batch = processMigrationService.createProcessInstanceMigrationBuilder()
        .migrateToProcessDefinition(newDefinitionId)
        .batchMigrateProcessInstances(oldDefinitionId);

// later
ProcessInstanceBatchMigrationResult result =
        processMigrationService.getResultsOfBatchProcessInstanceMigration(batch.getId());
result.getStatus();                    // completed
result.getSuccessfulMigrationParts();  // 2
result.getFailedMigrationParts();      // 2, each with getMigrationMessage()
"""

BATCH_LOG = """
batch processMigration, status inProgress
  jobs: 4 × migration part, timer: process-migration-status
after the jobs: status completed, successful 2, failed 2
  failed: Migration Activity mapping missing for activity definition Id:'pack' or its MI Parent

C1, C3  at check       → version 2
C0, C2  at pack        → still version 1
"""

CASE = """
version 1:  review
version 2:  review, callCustomer (no entry criterion: active from the start)

cmmnMigrationService.createCaseInstanceMigrationBuilder()
        .migrateToCaseDefinition("complaint", 2)
        .migrate(caseA);
// review=active                                 (callCustomer not created)

        .addActivatePlanItemDefinitionMapping(
                PlanItemDefinitionMappingBuilder.createActivatePlanItemDefinitionMappingFor("callCustomer"))
// callCustomer=active, review=active

        .enableAutomaticPlanItemInstanceCreation()
// callCustomer=active, review=active
"""
