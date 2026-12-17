import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


IFACE = """
<bpmn2:message id="inMsg" itemRef="_orderItem"/>
<bpmn2:message id="outMsg" itemRef="_booleanItem"/>
<bpmn2:interface id="stockIf" name="com.example.StockService"
                 implementationRef="com.example.StockService">
  <bpmn2:operation id="checkOp" name="check" implementationRef="check">
    <bpmn2:inMessageRef>inMsg</bpmn2:inMessageRef>
    <bpmn2:outMessageRef>outMsg</bpmn2:outMessageRef>
  </bpmn2:operation>
</bpmn2:interface>

<!-- inside the process -->
<bpmn2:serviceTask id="stock" name="Check stock" implementation="Java" operationRef="checkOp">
  <bpmn2:ioSpecification>
    <bpmn2:dataInput id="stock_in" itemSubjectRef="_orderItem" name="Parameter"/>
    <bpmn2:dataOutput id="stock_out" itemSubjectRef="_booleanItem" name="Result"/>
    ...
  </bpmn2:ioSpecification>
  <!-- order -> stock_in, stock_out -> inStock -->
</bpmn2:serviceTask>
"""

STOCK = """
@ApplicationScoped
public class StockService {

    public Boolean check(Order order) {
        if ("FAIL".equals(order.getCustomer())) {
            throw new IllegalStateException("stock system unavailable");
        }
        boolean ok = order.getAmount() < 5000;
        System.out.println("StockService.check(" + order.getNumber() + ") = " + ok);
        return ok;
    }
}
"""

RUN = """
$ curl -s -X POST localhost:8080/shipping -H 'Content-Type: application/json' \\
    -d '{"order":{"number":"S-1","customer":"ACME","amount":1200}}'
{"id":"b3957bd2-2d84-4008-8f57-6cebce1cf76d",
 "quote":{"customer":"ACME","price":19.9},"inStock":true,"trackingId":null}

# service log
StockService.check(S-1) = true
CarrierResource.quote(ACME)
BookCarrier requested: workItem=b69b18ab-346e-4015-abbe-3afe227c3e15
  process=b3957bd2-2d84-4008-8f57-6cebce1cf76d params=[order, TaskName, NodeName, UNIQUE_TASK_ID]
"""

FAIL = """
$ curl -s -i -X POST localhost:8080/shipping -H 'Content-Type: application/json' \\
    -d '{"order":{"number":"S-2","customer":"FAIL","amount":10}}'
HTTP/1.1 500 Internal Server Error
{"message":"[shipping:af1009cd-... - Check stock:[uuid=stock]] -- stock system unavailable",
 "failedNodeId":"stock","id":"af1009cd-7081-428d-bf96-7d2baf1ac7fa"}
"""

REST = """
<bpmn2:task id="quoteTask" name="Get quote" drools:taskName="Rest">
  <bpmn2:ioSpecification>
    <bpmn2:dataInput id="q_Url" itemSubjectRef="_stringItem" name="Url"/>
    <bpmn2:dataInput id="q_Method" itemSubjectRef="_stringItem" name="Method"/>
    <bpmn2:dataInput id="q_customer" itemSubjectRef="_stringItem" name="customer"/>
    <bpmn2:dataInput id="q_TaskName" itemSubjectRef="_stringItem" name="TaskName"/>
    <bpmn2:dataOutput id="q_Result" itemSubjectRef="_objectItem" name="Result"/>
    ...
  </bpmn2:ioSpecification>
  <!-- Url      = http://localhost:8080/carrier/quote/{customer}
       Method   = GET
       customer = #{order.customer}
       TaskName = Rest
       q_Result -> quote  (variable of type java.util.Map) -->
</bpmn2:task>
"""

CARRIER = """
// stands in for an external carrier API
@Path("/carrier")
public class CarrierResource {

    @GET
    @Path("/quote/{customer}")
    @Produces(MediaType.APPLICATION_JSON)
    public Map<String, Object> quote(@PathParam("customer") String customer) {
        if ("DOWN".equals(customer)) {
            throw new InternalServerErrorException("carrier down");
        }
        return Map.of("customer", customer, "price", 19.9);
    }
}
"""

REST_FAIL = """
$ curl -s -i -X POST localhost:8080/shipping -H 'Content-Type: application/json' \\
    -d '{"order":{"number":"S-3","customer":"DOWN","amount":10}}'
HTTP/1.1 500 Internal Server Error
{"errorCode":"500","failedNodeId":"quoteTask","id":"cbe98475-df0f-42e6-a7dc-e29aced27916",
 "message":"Request failed with message: Internal Server Error"}
"""

HANDLER = """
public class BookCarrierHandler extends DefaultKogitoWorkItemHandler {

    @Override
    public Optional<WorkItemTransition> activateWorkItemHandler(KogitoWorkItemManager manager,
            KogitoWorkItemHandler handler, KogitoWorkItem workItem, WorkItemTransition transition) {
        System.out.println("BookCarrier requested: workItem=" + workItem.getStringId()
            + " process=" + workItem.getProcessInstanceStringId()
            + " params=" + workItem.getParameters().keySet());
        // no transition: the work item stays active until someone completes it
        return Optional.empty();
    }
}

@ApplicationScoped
public class HandlerConfig extends DefaultWorkItemHandlerConfig {
    {
        register("BookCarrier", new BookCarrierHandler());
    }
}
"""

TASK_XML = """
<bpmn2:task id="book" name="Book carrier" drools:taskName="BookCarrier">
  <!-- input: order;  output: trackingId -> trackingId -->
</bpmn2:task>
"""

WAITING = """
$ curl -s localhost:8080/shipping/b3957bd2-.../tasks
[{"id":"b69b18ab-346e-4015-abbe-3afe227c3e15","name":"BookCarrier","state":1,
  "phase":"activate","phaseStatus":"Activated",
  "parameters":{"order":{"number":"S-1","customer":"ACME","amount":1200.0}},
  "results":{"trackingId":null}}]
"""

CALLBACK = """
// the carrier calls this when the booking is confirmed
@Path("/carrier/callback")
public class CarrierCallbackResource {

    @Inject
    @Named("shipping")
    Process<? extends Model> process;

    @POST
    @Path("/{processId}/{workItemId}/{trackingId}")
    public Response confirm(@PathParam("processId") String processId,
                            @PathParam("workItemId") String workItemId,
                            @PathParam("trackingId") String trackingId) {
        return process.instances().findById(processId)
            .<Response>map(pi -> {
                pi.completeWorkItem(workItemId, Map.of("trackingId", trackingId));
                return Response.ok(Map.of("status", pi.status())).build();
            })
            .orElse(Response.status(404).build());
    }
}
"""

CALLBACK_RUN = """
$ curl -s -i -X POST localhost:8080/carrier/callback/b3957bd2-.../b69b18ab-.../TRK-777
HTTP/1.1 200 OK
{"status":2}

# service log
shipped S-1 quote={customer=ACME, price=19.9} tracking=TRK-777

$ curl -s -o /dev/null -w "%{http_code}\\n" -X POST localhost:8080/carrier/callback/b3957bd2-.../b69b18ab-.../TRK-777
404
"""

COMPILE_FAIL = """
[ERROR] /tmp/ksvc/src/main/java/com/example/CarrierCallbackResource.java:[21,13] cannot find symbol
  symbol:   class ShippingModel
  location: class com.example.CarrierCallbackResource
"""

NO_HANDLER = """
# register("BookCarrier", ...) commented out; the build passes, the service starts
... service-jbpm 1.0 on JVM (powered by Quarkus 3.27.2) started in 0.969s.

$ curl -s -i -X POST localhost:8080/shipping -H 'Content-Type: application/json' \\
    -d '{"order":{"number":"S-4","customer":"ACME","amount":10}}'
HTTP/1.1 500 Internal Server Error
{"message":"Could not find work item handler for BookCarrier","failedNodeId":"book",
 "id":"13bb1d27-55f3-4e8b-a9c5-e537de0769fb"}
"""

SCRIPT = """
<bpmn2:scriptTask id="log" name="Log result" scriptFormat="http://www.java.com/java">
  <bpmn2:script>System.out.println("shipped " + order.getNumber()
    + " quote=" + quote + " tracking=" + trackingId);</bpmn2:script>
</bpmn2:scriptTask>
"""
