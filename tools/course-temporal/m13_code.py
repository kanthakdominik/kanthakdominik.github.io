import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


POM = """
<parent>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-parent</artifactId>
  <version>4.0.10</version>
</parent>

<dependencies>
  <dependency>
    <groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-webmvc</artifactId>
  </dependency>
  <dependency>
    <groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-actuator</artifactId>
  </dependency>
  <dependency>
    <groupId>io.micrometer</groupId><artifactId>micrometer-registry-prometheus</artifactId>
  </dependency>
  <dependency>
    <groupId>io.temporal</groupId><artifactId>temporal-spring-boot-starter</artifactId>
    <version>1.42.0</version>
  </dependency>
  <dependency>
    <groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-test</artifactId>
    <scope>test</scope>
  </dependency>
  <dependency>
    <groupId>io.temporal</groupId><artifactId>temporal-testing</artifactId>
    <version>1.42.0</version><scope>test</scope>
  </dependency>
</dependencies>
"""

CONN_YAML = """
spring:
  temporal:
    connection:
      target: my-ns.a1b2c.tmprl.cloud:7233   # host:port of the frontend
      api-key: ${TEMPORAL_API_KEY}            # or mtls.cert-chain-file + mtls.key-file
    namespace: my-ns.a1b2c
    start-workers: true                       # false = client only, no workers in this app
"""

YAML = """
shop:
  merchant: acme
spring:
  application:
    name: shop
  temporal:
    connection:
      target: localhost:7233
    namespace: default
    workers:
      - name: orders-worker
        task-queue: orders
        capacity:
          max-concurrent-workflow-task-executors: 50
          max-concurrent-activity-executors: 20
      - name: payments-worker
        task-queue: payments
        activity-beans: [paymentActivities]      # bean names
        capacity:
          max-concurrent-activity-executors: 5
        rate-limits:
          max-task-queue-activities-per-second: 10
    workers-auto-discovery:
      workflow-packages: [shop]
      register-activity-beans: true
management:
  endpoints:
    web:
      exposure:
        include: health,prometheus
"""

START_LOG = """
WorkersTemplate : Creating configured worker for a task queue orders
WorkersTemplate : Creating configured worker for a task queue payments
WorkersTemplate : Registering configured activity bean 'paymentActivities' of a class
                  shop.PaymentActivitiesImpl class on task queue 'payments'
WorkersTemplate : Registering auto-discovered activity bean 'shippingActivitiesImpl' of class
                  class shop.ShippingActivitiesImpl on a worker 'orders-worker'  with a task queue 'orders'
WorkersTemplate : Registering auto-discovered workflow class class shop.OrderWorkflowImpl
                  on a worker 'orders-worker'  with a task queue 'orders'
TomcatWebServer : Tomcat started on port 8080 (http) with context path '/'
shop.App        : Started App in 3.673 seconds (process running for 4.25)
"""

SLOTS = """
$ curl -s localhost:8080/actuator/prometheus | grep '^temporal_worker_task_slots_available'
...{task_queue="orders",worker_type="WorkflowWorker"}   50.0
...{task_queue="orders",worker_type="ActivityWorker"}   20.0
...{task_queue="payments",worker_type="ActivityWorker"}  5.0
...{task_queue="payments",worker_type="WorkflowWorker"} 200.0
"""

WF = """
@WorkflowImpl(workers = "orders-worker")          // the worker named in YAML
public class OrderWorkflowImpl implements OrderWorkflow {

    private final PaymentActivities payments = Workflow.newActivityStub(PaymentActivities.class,
            ActivityOptions.newBuilder()
                    .setTaskQueue("payments")                     // runs on the other worker
                    .setStartToCloseTimeout(Duration.ofSeconds(10)).build());
    private final ShippingActivities shipping = Workflow.newActivityStub(ShippingActivities.class,
            ActivityOptions.newBuilder()
                    .setStartToCloseTimeout(Duration.ofSeconds(10)).build());  // same queue: orders
    private String status = "NEW";
    private String approvedBy;

    @Override
    public String process(String orderId, long amount) {
        if (amount > 1000) {
            status = "WAITING_FOR_APPROVAL";
            if (!Workflow.await(Duration.ofDays(2), () -> approvedBy != null)) {
                status = "REJECTED";
                return "rejected " + orderId;
            }
        }
        status = "CHARGING";
        String payment = payments.charge(orderId, amount);
        status = "SHIPPING";
        String parcel = shipping.ship(orderId);
        status = "DONE";
        return payment + ", " + parcel;
    }

    @Override public void approve(String who) { approvedBy = who; }
    @Override public String status() { return status; }
}
"""

ACTS = """
@Component
@ActivityImpl(workers = "orders-worker")            // found by auto-discovery
public class ShippingActivitiesImpl implements ShippingActivities {
    @Override public String ship(String orderId) { return "parcel-" + orderId; }
}

@Component("paymentActivities")                     // no annotation: named in YAML activity-beans
public class PaymentActivitiesImpl implements PaymentActivities {
    private final PaymentGateway gateway;           // ordinary constructor injection
    public PaymentActivitiesImpl(PaymentGateway gateway) { this.gateway = gateway; }

    @Override public String charge(String orderId, long amount) {
        String q = Activity.getExecutionContext().getInfo().getActivityTaskQueue();
        System.out.println("charge " + orderId + " on queue " + q + " in " + Thread.currentThread().getName());
        return gateway.pay(orderId, amount);
    }
}

@Service
public class PaymentGateway {
    private final String merchant;
    public PaymentGateway(@Value("${shop.merchant}") String merchant) { this.merchant = merchant; }
    public String pay(String orderId, long amount) { return merchant + "/pay-" + orderId + "/" + amount; }
}
"""

CHARGE_LOG = """
charge 3001 on queue payments in Activity Executor taskQueue="payments", namespace="default": 1
"""

TRAP_YAML = """
    workers-auto-discovery:
      workflow-packages: [shop]
      # register-activity-beans: true   <- missing
"""

TRAP_OUT = """
$ curl -s -XPOST 'localhost:8080/orders/3001?amount=200'
01a26a78-ad78-7731-b7fb-a7eb16d1cbf8
$ curl -s localhost:8080/orders/3001
SHIPPING
$ temporal workflow describe -w order-3001
Pending Activities: 1
  ActivityId       3365a943-d517-3375-9cfe-412e27fb86a0
  Type             Ship
  State            Scheduled
  Attempt          1
"""

CTRL = """
@RestController
@RequestMapping("/orders")
public class OrderController {
    private final WorkflowClient client;                  // a bean from the starter
    public OrderController(WorkflowClient client) { this.client = client; }

    @PostMapping("/{id}")
    public String start(@PathVariable String id, @RequestParam long amount) {
        OrderWorkflow wf = client.newWorkflowStub(OrderWorkflow.class, WorkflowOptions.newBuilder()
                .setTaskQueue("orders").setWorkflowId("order-" + id).build());
        return WorkflowClient.start(wf::process, id, amount).getRunId();   // does not wait
    }

    @PostMapping("/{id}/approve")
    public void approve(@PathVariable String id, @RequestParam String who) {
        client.newWorkflowStub(OrderWorkflow.class, "order-" + id).approve(who);   // signal
    }

    @GetMapping("/{id}")
    public String status(@PathVariable String id) {
        return client.newWorkflowStub(OrderWorkflow.class, "order-" + id).status(); // query
    }
}
"""

CURL = """
$ curl -s -XPOST 'localhost:8080/orders/3002?amount=5000'
01a26a79-3351-7998-9d41-398e8af2d3da
$ curl -s localhost:8080/orders/3002
WAITING_FOR_APPROVAL
$ curl -s -XPOST 'localhost:8080/orders/3002/approve?who=anna' -w '%{http_code}'
200
$ curl -s localhost:8080/orders/3002
DONE
$ temporal workflow show -w order-3002
    6  2026-12-12T13:37:39Z  WorkflowExecutionSignaled
  ...
  Result          "acme/pay-3002/5000, parcel-3002"
"""

TEST_YAML = """
# src/test/resources/application-test.yaml
spring:
  temporal:
    test-server:
      enabled: true          # in-memory server with time skipping instead of localhost:7233
"""

TEST = """
@SpringBootTest
@ActiveProfiles("test")
class OrderWorkflowSpringTest {
    @Autowired TestWorkflowEnvironment env;     // created by the starter
    @Autowired WorkflowClient client;           // already points at the test server
    @MockitoBean(name = "paymentActivities") PaymentActivities payments;  // replaces the bean by name

    private OrderWorkflow order(String id) {
        return client.newWorkflowStub(OrderWorkflow.class,
                WorkflowOptions.newBuilder().setTaskQueue("orders").setWorkflowId("order-" + id).build());
    }

    @Test
    void smallOrderIsChargedAndShipped() {
        when(payments.charge("1", 200)).thenReturn("pay-1");
        assertEquals("pay-1, parcel-1", order("1").process("1", 200));
        verify(payments).charge("1", 200);
    }

    @Test
    void bigOrderWithoutApprovalIsRejectedAfterTwoDays() {
        long t0 = System.currentTimeMillis();
        assertEquals("rejected 2", order("2").process("2", 5000));
        System.out.println("two days took " + (System.currentTimeMillis() - t0) + " ms");
        verifyNoInteractions(payments);
    }

    @Test
    void approvedOrderGoesOn() {
        when(payments.charge(anyString(), anyLong())).thenReturn("pay-3");
        OrderWorkflow wf = order("3");
        WorkflowClient.start(wf::process, "3", 5000L);
        env.sleep(Duration.ofHours(5));
        assertEquals("WAITING_FOR_APPROVAL", wf.status());
        wf.approve("anna");
        assertEquals("pay-3, parcel-3", client.newUntypedWorkflowStub("order-3").getResult(String.class));
    }
}
"""

TEST_OUT = """
WorkersTemplate : Registering configured activity bean 'paymentActivities' of a class
                  shop.PaymentActivities$MockitoMock$8YFJZrEN class on task queue 'payments'
two days took 19 ms
Tests run: 3, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 6.154 s -- in shop.OrderWorkflowSpringTest
"""

MOCK_TRAP = """
@MockitoBean ShippingActivities shipping;   // replaces the @ActivityImpl bean by type

// the log no longer shows "Registering auto-discovered activity bean 'shippingActivitiesImpl'"
RESULT io.temporal.client.WorkflowFailedException: Workflow execution {workflowId='order-9', ...}
       timed out. ... / io.temporal.failure.TimeoutFailure: timeoutType=TIMEOUT_TYPE_START_TO_CLOSE
"""

NEG_TIMER = """
java.lang.IllegalArgumentException: Timer measurements cannot be negative
    at io.micrometer.core.instrument.AbstractTimer.record(AbstractTimer.java:268)
    at io.temporal.common.reporter.MicrometerClientStatsReporter.reportTimer(...)
"""

PROM = """
$ curl -s localhost:8080/actuator/prometheus | grep '^temporal_activity_succeed_endtoend_latency_seconds_count'
temporal_activity_succeed_endtoend_latency_seconds_count{activity_type="Charge",namespace="default",
    task_queue="payments",worker_type="ActivityWorker",workflow_type="OrderWorkflow"} 1
temporal_activity_succeed_endtoend_latency_seconds_count{activity_type="Ship",namespace="default",
    task_queue="orders",worker_type="ActivityWorker",workflow_type="OrderWorkflow"} 2
"""

CUSTOM = """
@Configuration
public class TemporalConfig {
    @Bean
    WorkerOptionsCustomizer workerOptions() {
        return new WorkerOptionsCustomizer() {
            @Override
            public WorkerOptions.Builder customize(WorkerOptions.Builder b, String workerName, String taskQueue) {
                System.out.println("customizing " + workerName + " / " + taskQueue);
                if (taskQueue.equals("payments"))
                    b.setIdentity("payments@" + System.getenv().getOrDefault("HOSTNAME", "local"));
                return b;
            }
        };
    }
}
"""

CUSTOM_OUT = """
customizing orders-worker / orders
customizing payments-worker / payments

$ temporal task-queue describe --task-queue payments
Pollers:
    BuildID    TaskQueueType     Identity     LastAccessTime  RatePerSecond
  UNVERSIONED  activity       payments@local  9 seconds ago              10
"""
