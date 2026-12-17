import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


POM = """
<dependency>
  <groupId>io.quarkus</groupId>
  <artifactId>quarkus-junit5</artifactId>
  <scope>test</scope>
</dependency>
<dependency>
  <groupId>io.quarkus</groupId>
  <artifactId>quarkus-junit5-mockito</artifactId>
  <scope>test</scope>
</dependency>
<dependency>
  <groupId>io.rest-assured</groupId>
  <artifactId>rest-assured</artifactId>
  <scope>test</scope>
</dependency>

<plugin>
  <artifactId>maven-surefire-plugin</artifactId>
  <version>3.5.2</version>
  <configuration>
    <systemPropertyVariables>
      <java.util.logging.manager>org.jboss.logmanager.LogManager</java.util.logging.manager>
    </systemPropertyVariables>
  </configuration>
</plugin>
"""

PROCESS = """
payment:  start → Charge card (PaymentService.charge) → Paid?
            ├─ paid == true → Mark paid (status = "paid") → end
            └─ default      → Manual check (zadanie dla ops, wyjście decision)
                               → Apply decision (status = decision) → end
"""
PROCESS_EN = PROCESS.replace('zadanie dla ops, wyjście decision', 'task for ops, output decision')

SERVICE = 'package com.example;\n\nimport jakarta.enterprise.context.ApplicationScoped;\n\n@ApplicationScoped\npublic class PaymentService {\n\n    public Boolean charge(Double amount) {\n        // a real implementation would call the card gateway here\n        return amount < 1000;\n    }\n}'

REST = 'package com.example;\n\nimport io.quarkus.test.junit.QuarkusTest;\nimport io.restassured.http.ContentType;\nimport org.junit.jupiter.api.Test;\n\nimport static io.restassured.RestAssured.given;\nimport static org.hamcrest.Matchers.*;\n\n@QuarkusTest\nclass PaymentRestTest {\n\n    @Test\n    void smallAmountIsPaidAutomatically() {\n        given().contentType(ContentType.JSON).body("{\\"amount\\": 120.0}")\n            .when().post("/payment")\n            .then().statusCode(201)\n                   .body("status", equalTo("paid"))\n                   .body("paid", is(true));\n    }\n\n    @Test\n    void largeAmountWaitsForManualCheck() {\n        String id = given().contentType(ContentType.JSON).body("{\\"amount\\": 5000.0}")\n            .when().post("/payment")\n            .then().statusCode(201).body("status", nullValue())\n            .extract().path("id");\n\n        String taskId = given().queryParam("user", "ops")\n            .when().get("/payment/{id}/tasks", id)\n            .then().statusCode(200).body("size()", is(1))\n            .extract().path("[0].id");\n\n        given().contentType(ContentType.JSON).body("{\\"decision\\": \\"approved\\"}")\n            .queryParam("user", "ops")\n            .when().post("/payment/{id}/ManualCheck/{taskId}", id, taskId)\n            .then().statusCode(200).body("status", equalTo("approved"));\n\n        given().when().get("/payment/{id}", id).then().statusCode(404);\n    }\n}'

LOG = """
05:16:12.268 Starting workflow 'payment' (41f33ac4-...)
05:16:12.268 Variable 'amount' value: '50.0'
05:16:12.291 Triggered node 'Start' for process 'payment' (41f33ac4-...)
05:16:12.293 Triggered node 'Charge card' for process 'payment' (41f33ac4-...)
05:16:12.307 Variable 'paid' changed value from: 'null', to: 'false'
05:16:12.307 Triggered node 'Paid?' for process 'payment' (41f33ac4-...)
05:16:12.309 Triggered node 'Manual check' for process 'payment' (41f33ac4-...)
05:16:12.366 Workflow 'payment' (41f33ac4-...) was started, now 'Active'
"""

PROC = 'package com.example;\n\nimport io.quarkus.test.junit.QuarkusTest;\nimport jakarta.inject.Inject;\nimport jakarta.inject.Named;\nimport org.junit.jupiter.api.Test;\nimport org.kie.kogito.Model;\nimport org.kie.kogito.process.Process;\nimport org.kie.kogito.process.ProcessInstance;\nimport org.kie.kogito.process.WorkItem;\n\nimport java.util.List;\nimport java.util.Map;\n\nimport static org.junit.jupiter.api.Assertions.*;\n\n@QuarkusTest\nclass PaymentProcessTest {\n\n    @Inject\n    @Named("payment")\n    Process<? extends Model> process;\n\n    @SuppressWarnings({"unchecked", "rawtypes"})\n    private ProcessInstance<? extends Model> start(double amount) {\n        Model model = process.createModel();\n        model.fromMap(Map.of("amount", amount));\n        ProcessInstance pi = ((Process) process).createInstance(model);\n        pi.start();\n        return pi;\n    }\n\n    @Test\n    void manualCheckWithoutHttp() {\n        ProcessInstance<? extends Model> pi = start(2500.0);\n        assertEquals(ProcessInstance.STATE_ACTIVE, pi.status());\n        assertEquals(false, pi.variables().toMap().get("paid"));\n\n        List<WorkItem> items = pi.workItems();\n        assertEquals(1, items.size());\n        WorkItem task = items.get(0);\n        assertEquals("ManualCheck", task.getName());\n        assertEquals(2500.0, task.getParameters().get("amount"));\n\n        pi.completeWorkItem(task.getId(), Map.of("decision", "rejected"));\n        assertEquals(ProcessInstance.STATE_COMPLETED, pi.status());\n        assertEquals("rejected", pi.variables().toMap().get("status"));\n        System.out.println("TEST variables after completion: " + pi.variables().toMap());\n    }\n}'

MOCK = 'package com.example;\n\nimport io.quarkus.test.InjectMock;\nimport io.quarkus.test.junit.QuarkusTest;\nimport io.restassured.http.ContentType;\nimport org.junit.jupiter.api.Test;\n\nimport static io.restassured.RestAssured.given;\nimport static org.hamcrest.Matchers.*;\nimport static org.mockito.ArgumentMatchers.anyDouble;\nimport static org.mockito.Mockito.*;\n\n@QuarkusTest\nclass PaymentMockTest {\n\n    @InjectMock\n    PaymentService payments;\n\n    @Test\n    void declinedCardGoesToManualCheck() {\n        when(payments.charge(anyDouble())).thenReturn(false);\n        given().contentType(ContentType.JSON).body("{\\"amount\\": 50.0}")\n            .when().post("/payment")\n            .then().statusCode(201).body("paid", is(false)).body("status", nullValue());\n        verify(payments).charge(50.0);\n    }\n\n    @Test\n    void gatewayFailure() {\n        when(payments.charge(anyDouble())).thenThrow(new IllegalStateException("gateway down"));\n        String body = given().contentType(ContentType.JSON).body("{\\"amount\\": 50.0}")\n            .when().post("/payment")\n            .then().statusCode(500).body("failedNodeId", equalTo("charge"))\n            .extract().asString();\n        System.out.println("TEST error body: " + body);\n    }\n\n    @Test\n    void instancesFromOtherTestsAreStillThere() {\n        int active = given().when().get("/payment").then().statusCode(200).extract().path("size()");\n        System.out.println("TEST active payment instances visible: " + active);\n    }\n}'

RUN = """
$ mvn test
payment-jbpm 1.0 on JVM (powered by Quarkus 3.27.2) started in 6.107s. Listening on: http://localhost:8081
TEST active payment instances visible: 1
TEST error body: {"message":"[payment:429d2ff1-... - Charge card:[uuid=charge]] -- gateway down",
                  "failedNodeId":"charge","id":"429d2ff1-..."}
[INFO] Tests run: 3, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 4.098 s -- in com.example.PaymentMockTest
TEST variables after completion: {amount=2500.0, decision=rejected, paid=false, status=rejected}
[INFO] Tests run: 1, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.050 s -- in com.example.PaymentProcessTest
[INFO] Tests run: 2, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.316 s -- in com.example.PaymentRestTest
[INFO] Tests run: 6, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
[INFO] Total time:  14.808 s
"""
