import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


POM = """
<dependencyManagement>
  <dependencies>
    <dependency>
      <groupId>io.quarkus</groupId>
      <artifactId>quarkus-bom</artifactId>
      <version>3.27.2</version>
      <type>pom</type>
      <scope>import</scope>
    </dependency>
    <dependency>
      <groupId>org.kie.kogito</groupId>
      <artifactId>kogito-bom</artifactId>
      <version>10.2.0</version>
      <type>pom</type>
      <scope>import</scope>
    </dependency>
  </dependencies>
</dependencyManagement>

<dependencies>
  <dependency>
    <groupId>org.jbpm</groupId>
    <artifactId>jbpm-with-drools-quarkus</artifactId>   <!-- processes + rules + decisions -->
  </dependency>
  <dependency>
    <groupId>io.quarkus</groupId>
    <artifactId>quarkus-resteasy-jackson</artifactId>
  </dependency>
</dependencies>
"""

RUN = """
$ mvn package -DskipTests
$ java -jar target/quarkus-app/quarkus-run.jar
... kjbpm 1.0 on JVM (powered by Quarkus 3.27.2) started in 1.261s. Listening on: http://0.0.0.0:8080
... Installed features: [cdi, kie-addon-process-management-extension, kogito-decisions,
    kogito-predictions, kogito-processes, kogito-rules, narayana-jta, resteasy, resteasy-jackson, ...]

$ curl -X POST localhost:8080/orders -H 'Content-Type: application/json' \\
       -d '{"approver":"john","order":{"orderNumber":"12345","shipped":false}}'
{"id":"3d36cd9a-f590-4371-b0ca-1d809dda294d","approver":"john",
 "order":{"orderNumber":"12345","shipped":false,"total":0.6888820693035708}}

$ curl localhost:8080/orders
[{"id":"3d36cd9a-f590-4371-b0ca-1d809dda294d","approver":"john","order":{...}}]
"""

GENERATED = """
$ find target/generated-sources/kogito -name '*.java' | wc -l
58
$ ls target/generated-sources/kogito/org/kie/kogito/examples/ | grep Orders
OrdersModel.java            OrdersModelInput.java      OrdersModelOutput.java
OrdersProcess.java          OrdersProcessInstance.java OrdersResource.java

# OrdersResource.java (generated from orders.bpmn2)
@Path("/orders")
    @POST                       start an instance
    @GET                        list instances
    @GET    @Path("/{id}")      read one instance
    @PUT    @Path("/{id}")      replace its variables
    @DELETE @Path("/{id}")      abort it
    @GET    @Path("/{id}/tasks") its open user tasks
"""

ARTIFACTS = """
org.jbpm:jbpm-with-drools-quarkus     10.2.0       (April 2026)
org.jbpm:jbpm-quarkus                 10.2.0
org.jbpm:jbpm-spring-boot-starter     10.2.0
org.kie.kogito:kogito-bom             10.2.0
org.drools:drools-core                10.2.0
org.jbpm:jbpm-flow                    7.74.1.Final (July 2023, the last jBPM 7)
org.jbpm:jbpm-bpmn2                   7.74.1.Final
org.kie.kogito:jbpm-flow              10.2.0       (the same core, new group)
org.kie.kogito:jbpm-bpmn2             10.2.0
"""
