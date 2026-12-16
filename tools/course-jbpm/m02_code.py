import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


RESTART = """
$ curl -s -X POST localhost:8080/orders -H 'Content-Type: application/json' \\
    -d '{"approver":"john","order":{"orderNumber":"12345","shipped":false}}'
{"id":"31475a4a-83ff-4998-8928-867c361986f3","approver":"john",
 "order":{"orderNumber":"12345","shipped":false,"total":0.298769841319103}}

$ curl -s "localhost:8080/usertasks/instance?user=john"
[{"id":"059699d2-...","userTaskId":"UserTask_1","status":{"name":"Reserved"},
  "processInfo":{"processId":"demo.orderItems","rootProcessId":"demo.orders",...},
  "taskName":"Verify order","potentialUsers":["john"],"actualOwner":"john",...}]

# stop the service with Ctrl+C and start it again
$ java -jar target/quarkus-app/quarkus-run.jar
... kjbpm 1.0 on JVM (powered by Quarkus 3.27.2) started in 1.116s.

$ curl -s localhost:8080/orders
[]
$ curl -s "localhost:8080/usertasks/instance?user=john"
[]
"""

PROCESS_CLASS = """
@ApplicationScoped
@Named("demo.orders")
@Startup
public class OrdersProcess extends AbstractProcess<OrdersModel> {

    protected Process process() {
        RuleFlowProcessFactory factory = RuleFlowProcessFactory.createProcess("demo.orders", true);
        factory.variable("order", DataTypeResolver.fromClass(Order.class), ...);
        factory.variable("approver", DataTypeResolver.fromClass(String.class), ...);
        factory.name("orders");
        factory.version("1.0");

        ActionNodeFactory<?> actionNode_0617D7DF = factory.actionNode(...("_0617D7DF-047A-..."));
        actionNode_0617D7DF.name("Dump order");
        actionNode_0617D7DF.metaData("NodeType", "ScriptTask");
        actionNode_0617D7DF.action(kcontext -> {
            Order order = (Order) kcontext.getVariable("order");
            String approver = (String) kcontext.getVariable("approver");
            System.out.println("Order has been created " + order
                + " with assigned approver " + approver.toUpperCase());
        });
        actionNode_0617D7DF.done();

        SubProcessNodeFactory<?> subProcessNode_9484CB12 = factory.subProcessNode(...);
        subProcessNode_9484CB12.name("Add items");
        subProcessNode_9484CB12.processId("demo.orderItems");
        subProcessNode_9484CB12.waitForCompletion(true);
        // ... remaining nodes and the connections between them
    }
}
"""

HANDLER = """
public class CalculationService_calculateTotal_ServiceTask_1_Handler
        extends DefaultKogitoWorkItemHandler {

    CalculationService service;

    @Inject
    public CalculationService_calculateTotal_ServiceTask_1_Handler(CalculationService service) {
        this.service = service;
    }

    public Optional<WorkItemTransition> activateWorkItemHandler(..., KogitoWorkItem workItem, ...) {
        Order Parameter = (Order) workItem.getParameter("Parameter");
        Map<String, Object> result =
            Collections.singletonMap("Result", service.calculateTotal(Parameter));
        return Optional.of(this.workItemLifeCycle.newTransition("complete", workItem.getPhaseStatus(), result));
    }
}
"""

MANAGEMENT = """
$ curl -s localhost:8080/management/processes
["persons","demo.orderItems","demo.orders"]

$ curl -s localhost:8080/management/processes/demo.orders/nodes
[{"name":"Dump order","type":"ActionNode","metadata":{"NodeType":"ScriptTask",...}},
 {"name":"End","type":"EndNode",...},
 {"name":"Add items","type":"SubProcessNode",...}, ...]

$ curl -s localhost:8080/management/processes/demo.orderItems/instances/8e826cc7-.../nodeInstances
[{"name":"Verify order","state":1,"phase":"activate","phaseStatus":"Activated",
  "parameters":{"TaskName":"Verify order","ActorId":"john",...},
  "workItemHandlerName":"Human Task",...}]
"""

TOPICS = """
mp.messaging.outgoing.kogito-processinstances-events.topic=kogito-processinstances-events
mp.messaging.outgoing.kogito-usertaskinstances-events.topic=kogito-usertaskinstances-events
mp.messaging.outgoing.kogito-variables-events.topic=kogito-variables-events
mp.messaging.outgoing.kogito-processdefinitions-events.topic=kogito-processdefinitions-events
"""

COMPACT_POM = """
<dependency><groupId>org.kie.kogito</groupId><artifactId>kogito-apps-bom</artifactId>
  <version>10.2.0</version><type>pom</type><scope>import</scope></dependency>   <!-- in dependencyManagement -->

<dependency><groupId>org.kie</groupId><artifactId>kie-addons-quarkus-persistence-jdbc</artifactId></dependency>
<dependency><groupId>org.kie</groupId><artifactId>kogito-addons-quarkus-data-index-postgresql</artifactId></dependency>
<dependency><groupId>org.kie</groupId><artifactId>kogito-addons-quarkus-embedded-jobs</artifactId></dependency>
<dependency><groupId>org.kie</groupId><artifactId>kogito-addons-quarkus-embedded-jobs-jpa</artifactId></dependency>
<dependency><groupId>io.quarkus</groupId><artifactId>quarkus-jdbc-postgresql</artifactId></dependency>
<dependency><groupId>io.quarkus</groupId><artifactId>quarkus-agroal</artifactId></dependency>
"""

COMPACT_PROPS = """
kogito.persistence.type=jdbc
kie.flyway.enabled=true
kogito.service.url=http://localhost:8080
kogito.jobs-service.url=http://localhost:8080
kogito.dataindex.http.url=http://localhost:8080
quarkus.datasource.db-kind=postgresql
quarkus.datasource.username=kogito
quarkus.datasource.password=kogito
quarkus.datasource.jdbc.url=jdbc:postgresql://localhost:5432/kogito
quarkus.datasource.reactive.url=postgresql://localhost:5432/kogito
quarkus.oidc.enabled=false
"""

COMPACT_RUN = """
... Successfully applied 21 migrations to schema "public", now at version v1.49.0
... kcompact 1.0 on JVM (powered by Quarkus 3.27.2) started in 3.469s.

$ curl -s localhost:8080/graphql -H 'Content-Type: application/json' \\
    -d '{"query":"{ ProcessInstances { id processId state parentProcessInstanceId } }"}'
{"data":{"ProcessInstances":[
  {"id":"ab0993e6-...","processId":"demo.orders","state":"ACTIVE","parentProcessInstanceId":null},
  {"id":"f2903c4c-...","processId":"demo.orderItems","state":"ACTIVE",
   "parentProcessInstanceId":"ab0993e6-..."}]}}

$ psql -U kogito -c "select id, process_id, length(payload) bytes from process_instances"
                  id                  |   process_id    | bytes
--------------------------------------+-----------------+-------
 f2903c4c-b481-4168-bf6b-6e0e1743cd00 | demo.orderItems |  1404
 ab0993e6-5882-413a-a0e4-507d3036e4ad | demo.orders     |   641
"""

COMPACT_RESTART = """
# after a restart of the service
$ curl -s localhost:8080/orders
[{"id":"ab0993e6-5882-413a-a0e4-507d3036e4ad","approver":"john","order":{"orderNumber":"A-1",...}}]

$ curl -s "localhost:8080/usertasks/instance?user=john"
[]

$ psql -U kogito -c "select name, state, actual_owner from tasks"
     name     |  state   | actual_owner
--------------+----------+--------------
 Verify order | Reserved | john
"""
