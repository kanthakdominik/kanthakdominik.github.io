import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


YAML = """
spring:
  datasource:
    url: jdbc:postgresql://localhost:5432/flowable
    username: flowable
    password: ${DB_PASSWORD}

flowable:
  database-schema-update: true          # default; in production: false or a migration tool
  history-level: audit                  # default in Spring Boot
  process-definition-location-prefix: classpath*:/processes/
  cmmn:
    enabled: false                      # this application has no cases
  dmn:
    resource-location: classpath*:/dmn/
  async-executor-activate: true
"""

ENGINES = """
full starter, default settings:
  engines   = flowableAppEngine, processEngine, idmEngine, cmmnEngine, dmnEngine, eventRegistryEngine
  executors = processAsyncExecutor, cmmnAsyncExecutor
  tables    = 62

flowable.cmmn/dmn/app/eventregistry/idm.enabled=false:
  engines   = processEngine
  executors = processAsyncExecutor
  tables    = 32
"""

TX = """
@Transactional
public void placeOrder(Order order) {
    orders.save(order);                                         // JPA or JDBC
    runtimeService.startProcessInstanceByKey("order", order.id(),
            Map.of("total", order.total()));
    payments.reserve(order);                                    // throws
}
// in the test an exception after the start left 0 process instances
"""

CONFIGURER = """
@Configuration
public class EngineConfig {

    @Bean
    EngineConfigurationConfigurer<SpringProcessEngineConfiguration> processEngineTuning() {
        return config -> config.setDeploymentMode("single-resource");
    }
}
"""

DEPLOY_LOG = """
run 1                         invoice v1, refund v1      1 deployment "SpringBootAutoDeployment"
run 2, nothing changed        invoice v1, refund v1      no new deployment
run 3, invoice changed        invoice v2, refund v2      1 new deployment with both files
-- deploymentMode = single-resource --
run 4, invoice changed        invoice v3, refund v3      1 deployment per file (mode switch)
run 5, nothing changed        no new versions
run 6, refund changed         refund v4 only
"""

APP_JSON = """
{
  "key": "ordersApp",
  "name": "Orders",
  "description": "Order handling: the order process and the complaint case",
  "theme": "theme-1",
  "icon": "glyphicon-shopping-cart"
}
"""

APP_ZIP = """
src/main/resources/apps/orders.zip     (or .bar)
├── orders.app
├── order.bpmn20.xml
└── complaint.cmmn
"""

APP_LOG = """
APPDEP  orders.zip                  id=49be6a2d
APPDEF  ordersApp v1                name=Orders
DEP     orders.zip  (BPMN)          parent=49be6a2d   appOrder v1
CMMNDEP orders.zip  (CMMN)          parent=49be6a2d   appComplaint v1
"""

APP_QUERY = """
String appDeploymentId = appRepositoryService.createAppDefinitionQuery()
        .appDefinitionKey("ordersApp").latestVersion().singleResult()
        .getDeploymentId();

List<ProcessDefinition> inApp = repositoryService.createProcessDefinitionQuery()
        .parentDeploymentId(appDeploymentId)
        .list();
"""

IDM_OFF = """
flowable.idm.enabled=false

taskService.createTaskQuery().taskCandidateUser("anna").count()   → 0, no error
identityService.createUserQuery().count()
  → FlowableException: Trying to use idm identity service when it is not initialized
"""

GROUPS_IN = """
List<String> groups = SecurityContextHolder.getContext().getAuthentication()
        .getAuthorities().stream()
        .map(GrantedAuthority::getAuthority)
        .filter(a -> a.startsWith("GROUP_"))
        .map(a -> a.substring(6))
        .toList();

List<Task> tasks = taskService.createTaskQuery()
        .or()
            .taskAssignee(userId)
            .taskCandidateUser(userId)
            .taskCandidateGroupIn(groups)
        .endOr()
        .list();
"""

DIRECTORY = """
public class DirectoryIdentityService extends IdmIdentityServiceImpl {

    private final CompanyDirectory directory;

    public DirectoryIdentityService(IdmEngineConfiguration config, CompanyDirectory directory) {
        super(config);
        this.directory = directory;
    }

    @Override
    public GroupQuery createGroupQuery() {
        return new DirectoryGroupQuery(getCommandExecutor(), directory);
    }

    static class DirectoryGroupQuery extends GroupQueryImpl {

        private final CompanyDirectory directory;

        DirectoryGroupQuery(CommandExecutor executor, CompanyDirectory directory) {
            super(executor);
            this.directory = directory;
        }

        @Override
        public List<Group> executeList(CommandContext commandContext) {
            return directory.groupsOf(getUserId()).stream().map(id -> {
                GroupEntityImpl group = new GroupEntityImpl();
                group.setId(id);
                group.setName(id);
                return (Group) group;
            }).toList();
        }

        @Override
        public long executeCount(CommandContext commandContext) {
            return executeList(commandContext).size();
        }
    }
}
"""

DIRECTORY_CFG = """
@Bean
EngineConfigurationConfigurer<SpringIdmEngineConfiguration> directoryGroups(CompanyDirectory directory) {
    return config -> config.setIdmIdentityService(new DirectoryIdentityService(config, directory));
}
"""

DIRECTORY_LOG = """
LOOKUP groups for anna        → sales, managers
anna  candidate tasks = 1     (task with candidateGroups="sales")
LOOKUP groups for piotr       → warehouse
piotr candidate tasks = 0
"""

SEC = """
SecurityContextHolder.getContext().setAuthentication(
        new UsernamePasswordAuthenticationToken("anna", null, List.of()));
runtimeService.startProcessInstanceByKey("quote");     // startUserId = anna

SecurityContextHolder.clearContext();
runtimeService.startProcessInstanceByKey("quote");     // startUserId = null
"""

ACT_YAML = """
management:
  endpoints:
    web:
      exposure:
        include: health,info,flowable
"""

ACT_OUT = """
GET /actuator/info
{"flowable":{"dbVersion":"8.0.0.0","version":"8.0.0"}}

GET /actuator/flowable
{
  "processDefinitionCount": 10,
  "cachedProcessDefinitionCount": 5,
  "deployedProcessDefinitions": ["appOrder (v1)", "invoice (v1)", "invoice (v2)", ...],
  "runningProcessInstanceCount": {"appOrder (v1)": 0, "invoice (v1)": 0, ...},
  "completedProcessInstanceCount": {"appOrder (v1)": 0, ...},
  "openTaskCount": 0,
  "completedTaskCount": 0,
  "completedTaskCountToday": 0,
  "completedActivities": 0
}
"""
