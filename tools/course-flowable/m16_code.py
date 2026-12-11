import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


LEVELS = """
one run: start (amount=100) → script sets total twice → user task (candidate group,
claim, setVariable comment) → end

level      PROCINST ACTINST TASKINST VARINST DETAIL IDENTITYLINK
none           0       0        0       0      0         0
activity       1       7        0       3      0         0
audit          1       7        1       3      0         3
full           1       7        1       3      4         3
"""

PER_PROCESS = """
<process id="ping" isExecutable="true">
  <extensionElements>
    <flowable:historyLevel>none</flowable:historyLevel>
  </extensionElements>
  ...
</process>

<!-- with flowable.history-level=full: claim → 19 history rows, ping → 0 -->
"""

ACTS = """
s        startEvent
f1       sequenceFlow
calc     scriptTask
f2       sequenceFlow
approve  userTask      assignee=anna
f3       sequenceFlow
e        endEvent
"""

DETAILS = """
// full: every write is a separate row in ACT_HI_DETAIL
amount  = 100
total   = 200
total   = 300
comment = ok

// ACT_HI_VARINST keeps only the last value
{amount=100, total=300, comment=ok}
"""

TASKLOG_CFG = """
@Bean
EngineConfigurationConfigurer<SpringProcessEngineConfiguration> taskLog() {
    return config -> config.setEnableHistoricTaskLogging(true);
}
"""

TASKLOG = """
historyService.createHistoricTaskLogEntryQuery().processInstanceId(id).list()

USER_TASK_CREATED
USER_TASK_IDENTITY_LINK_ADDED
USER_TASK_ASSIGNEE_CHANGED
USER_TASK_COMPLETED
"""

QUERIES = """
HistoricProcessInstance hpi = historyService.createHistoricProcessInstanceQuery()
        .processInstanceId(id)
        .includeProcessVariables()
        .singleResult();
// hpi.getProcessVariables() → {amount=100, total=300, comment=ok}
// hpi.getDurationInMillis(), hpi.getEndActivityId() → "e"

long big = historyService.createHistoricProcessInstanceQuery()
        .processDefinitionKey("claim")
        .variableValueGreaterThan("amount", 300)
        .count();                                       // 2

long either = historyService.createHistoricProcessInstanceQuery()
        .processDefinitionKey("claim")
        .or()
            .processInstanceBusinessKey("C-100")
            .variableValueEquals("amount", 2000)
        .endOr()
        .count();                                       // 2

List<HistoricProcessInstance> page = historyService.createHistoricProcessInstanceQuery()
        .processDefinitionKey("claim")
        .orderByProcessInstanceBusinessKey().asc()
        .listPage(20, 10);                              // from row 20, 10 rows
"""

NATIVE = """
String table = managementService.getTableName(HistoricProcessInstance.class);   // ACT_HI_PROCINST

List<HistoricProcessInstance> large = historyService.createNativeHistoricProcessInstanceQuery()
        .sql("select P.* from " + table + " P "
           + "join ACT_HI_VARINST V on V.PROC_INST_ID_ = P.ID_ "
           + "where V.NAME_ = 'amount' and V.LONG_ >= #{min}")
        .parameter("min", 500)
        .list();
// → C-500, C-2000
"""

CLEAN_YAML = """
flowable:
  enable-history-cleaning: true          # default false
  history-cleaning-after: 30d            # default 365d
  history-cleaning-cycle: 0 0 1 * * ?    # default: every day at 01:00
  history-cleaning-batch-size: 100       # default
"""

CLEAN_LOG = """
finished instances older than 30 days, clock now:       0
finished instances older than 30 days, clock +31 days:  3

timer bpmn-history-cleanup (due 01:00) executed
  → batch historicProcessDelete "Flowable BPMN History Cleanup"
  → jobs delete-historic-processes-sequential
history after the jobs: instances 0, variables 0, activities 0, tasks 0
"""

DELETE = """
historyService.deleteHistoricProcessInstance(id);           // one instance

historyService.createHistoricProcessInstanceQuery()         // small sets, one transaction
        .processDefinitionKey("claim")
        .finishedBefore(cutoff)
        .deleteWithRelatedData();

historyService.createHistoricProcessInstanceQuery()         // large sets, as a batch
        .processDefinitionKey("claim")
        .finishedBefore(cutoff)
        .deleteSequentiallyUsingBatch(100, "Delete old claims");
"""
