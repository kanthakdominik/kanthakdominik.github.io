import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


POM = """
<properties>
  <maven.compiler.release>21</maven.compiler.release>
  <quarkus.version>3.27.2</quarkus.version>
  <kogito.version>10.2.0</kogito.version>
</properties>

<dependencyManagement>
  <dependencies>
    <dependency>
      <groupId>io.quarkus</groupId>
      <artifactId>quarkus-bom</artifactId>
      <version>${quarkus.version}</version>
      <type>pom</type>
      <scope>import</scope>
    </dependency>
    <dependency>
      <groupId>org.kie.kogito</groupId>
      <artifactId>kogito-bom</artifactId>
      <version>${kogito.version}</version>
      <type>pom</type>
      <scope>import</scope>
    </dependency>
  </dependencies>
</dependencyManagement>

<dependencies>
  <dependency>
    <groupId>org.jbpm</groupId>
    <artifactId>jbpm-quarkus</artifactId>
  </dependency>
  <dependency>
    <groupId>io.quarkus</groupId>
    <artifactId>quarkus-rest-jackson</artifactId>
  </dependency>
  <dependency>
    <groupId>io.quarkus</groupId>
    <artifactId>quarkus-smallrye-openapi</artifactId>
  </dependency>
</dependencies>

<build>
  <plugins>
    <plugin>
      <groupId>io.quarkus</groupId>
      <artifactId>quarkus-maven-plugin</artifactId>
      <version>${quarkus.version}</version>
      <extensions>true</extensions>
      <executions>
        <execution>
          <goals><goal>build</goal></goals>
        </execution>
      </executions>
    </plugin>
  </plugins>
</build>
"""

LAYOUT = """
hello-jbpm/
├── pom.xml
└── src/main/resources/
    ├── application.properties
    └── com/example/
        └── hello.bpmn
"""

BPMN = """
<bpmn2:itemDefinition id="_nameItem" structureRef="String"/>
<bpmn2:itemDefinition id="_greetingItem" structureRef="String"/>

<bpmn2:process id="hello" name="Hello" isExecutable="true"
               drools:packageName="com.example" drools:version="1.0">
  <bpmn2:property id="name" itemSubjectRef="_nameItem" name="name"/>
  <bpmn2:property id="greeting" itemSubjectRef="_greetingItem" name="greeting"/>

  <bpmn2:startEvent id="start" name="Start">
    <bpmn2:outgoing>f1</bpmn2:outgoing>
  </bpmn2:startEvent>
  <bpmn2:scriptTask id="greet" name="Greet" scriptFormat="http://www.java.com/java">
    <bpmn2:incoming>f1</bpmn2:incoming>
    <bpmn2:outgoing>f2</bpmn2:outgoing>
    <bpmn2:script>kcontext.setVariable("greeting", "Hello, " + name + "!");
System.out.println("greeting = " + kcontext.getVariable("greeting"));</bpmn2:script>
  </bpmn2:scriptTask>
  <bpmn2:endEvent id="end" name="End">
    <bpmn2:incoming>f2</bpmn2:incoming>
  </bpmn2:endEvent>
  <bpmn2:sequenceFlow id="f1" sourceRef="start" targetRef="greet"/>
  <bpmn2:sequenceFlow id="f2" sourceRef="greet" targetRef="end"/>
</bpmn2:process>
<!-- plus bpmndi:BPMNDiagram with the layout -->
"""

RUN = """
$ mvn package -DskipTests
$ java -jar target/quarkus-app/quarkus-run.jar
... hello-jbpm 1.0 on JVM (powered by Quarkus 3.27.2) started in 0.917s. Listening on: http://0.0.0.0:8080
... Installed features: [cdi, kogito-processes, narayana-jta, rest, rest-jackson,
    smallrye-context-propagation, smallrye-fault-tolerance, smallrye-health, smallrye-openapi, vertx]

$ curl -s -X POST localhost:8080/hello -H 'Content-Type: application/json' -d '{"name":"Dominik"}'
{"id":"322bf0f2-725e-4069-bf5b-7233bf19a4cc","greeting":"Hello, Dominik!","name":"Dominik"}

# in the service log:
greeting = Hello, Dominik!
"""

GENERATED = """
app/Application.java            com/example/HelloModel.java
app/ApplicationConfig.java      com/example/HelloModelInput.java
app/Processes.java              com/example/HelloModelOutput.java
app/ProcessConfig.java          com/example/HelloProcess.java
app/ProcessServiceProducer.java com/example/HelloProcessInstance.java
... (4 more in app/)            com/example/HelloResource.java
                                com/example/Hello_TaskModelFactory.java
"""

OPENAPI = """
$ curl -s localhost:8080/q/openapi
  /hello:
    get:          # list of active instances
    post:         # start a new instance
  /hello/schema:
    get:          # JSON Schema of the process variables
  /hello/{id}:
    put:          # replace the variables
    patch:        # update some of the variables
    get:          # read one instance
    delete:       # abort the instance
  /hello/{id}/tasks:
    get:          # user tasks of the instance

$ curl -s localhost:8080/hello/schema
{"$schema":"https://json-schema.org/draft/2019-09/schema","type":"object",
 "properties":{"greeting":{"type":"string"},"name":{"type":"string"}}}
"""

DEV_FAIL = """
$ mvn quarkus:dev
... Container testcontainers/ryuk:0.12.0 started
... Error during callback: NotFoundException: Status 404:
    failed to resolve reference "docker.io/apache/incubator-kie-kogito-data-index-ephemeral:10.2"
... at DevServicesProcessor.startDataIndexDevService(...)
ERROR [io.qua.dep.dev.IsolatedDevModeMain] Failed to start quarkus: ... Build failed due to errors
"""

DEV_FIX = """
# src/main/resources/application.properties
quarkus.kogito.devservices.image-name=apache/incubator-kie-kogito-data-index-ephemeral:10.2.0
# or, if you do not want Docker in dev mode at all:
# quarkus.kogito.devservices.enabled=false
"""

DEV_OK = """
$ mvn quarkus:dev
... Dev Services for Kogito Data Index using image apache/incubator-kie-kogito-data-index-ephemeral:10.2.0
... Dev Services for Kogito Data Index started at http://localhost:8180
... hello-jbpm 1.0 on JVM (powered by Quarkus 3.27.2) started in 24.447s. Listening on: http://localhost:8080
... Profile dev activated. Live Coding activated.
"""

RELOAD = """
# changed "Hello, " to "Hi, " in hello.bpmn and saved the file
$ curl -s -X POST localhost:8080/hello -H 'Content-Type: application/json' -d '{"name":"Dominik"}'
{"id":"cb3a49cb-...","greeting":"Hi, Dominik!","name":"Dominik"}

... Live reload total time: 1.559s
... DevModeWorkflowLogger  Starting workflow 'hello' (cb3a49cb-...)
... DevModeWorkflowLogger  Variable 'name' value: 'Dominik'
... DevModeWorkflowLogger  Triggered node 'Start' for process 'hello' (cb3a49cb-...)
... DevModeWorkflowLogger  Triggered node 'Greet' for process 'hello' (cb3a49cb-...)
... DevModeWorkflowLogger  Variable 'greeting' changed value from: 'null', to: 'Hi, Dominik!'
... DevModeWorkflowLogger  Triggered node 'End' for process 'hello' (cb3a49cb-...)
... DevModeWorkflowLogger  Workflow 'hello' (cb3a49cb-...) completed

$ curl -s localhost:8180/graphql -H 'Content-Type: application/json' \\
    -d '{"query":"{ ProcessInstances { id processId state } }"}'
{"data":{"ProcessInstances":[{"id":"13f71d3d-...","processId":"hello","state":"COMPLETED"}]}}
"""

TYPO = """
# typo in the script: nam instead of name
ERROR org.kie.kogito.codegen.process.JavaRuleFlowProcessValidator {
    kcontext.setVariable("greeting", "Hi, " + nam + "!");
}
ERROR ValidationLogDecorator Invalid process: '.../com/example/hello.bpmn'.
  Found error: ValidationException: Node 'Greet' [greet] uses unknown variable in the script: nam
"""

SB_POM = """
<parent>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-parent</artifactId>
  <version>3.5.10</version>
</parent>

<dependencyManagement>
  <dependencies>
    <dependency>
      <groupId>org.kie.kogito</groupId>
      <artifactId>kogito-spring-boot-bom</artifactId>
      <version>10.2.0</version>
      <type>pom</type>
      <scope>import</scope>
    </dependency>
  </dependencies>
</dependencyManagement>

<dependencies>
  <dependency>
    <groupId>org.jbpm</groupId>
    <artifactId>jbpm-spring-boot-starter</artifactId>
  </dependency>
  <dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-web</artifactId>
  </dependency>
</dependencies>

<build>
  <plugins>
    <plugin>
      <groupId>org.kie.kogito</groupId>
      <artifactId>kogito-maven-plugin</artifactId>
      <version>10.2.0</version>
      <executions>
        <execution>
          <goals><goal>generateModel</goal></goals>
        </execution>
      </executions>
    </plugin>
    <plugin>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-maven-plugin</artifactId>
    </plugin>
  </plugins>
</build>
"""

SB_APP = """
@SpringBootApplication(scanBasePackages = {"org.kie.kogito.**", "com.example.**"})
public class HelloApplication {
    public static void main(String[] args) {
        SpringApplication.run(HelloApplication.class, args);
    }
}
"""

SB_FAIL = """
APPLICATION FAILED TO START

Description:
Parameter 0 of constructor in org.kie.kogito.process.KogitoBeanProducer required a bean
of type 'org.kie.kogito.config.ConfigBean' that could not be found.
"""

SB_RUN = """
$ mvn package -DskipTests && java -jar target/hello-jbpm-sb-1.0.jar
... Tomcat started on port 8080 (http) with context path '/'
... Started HelloApplication in 5.01 seconds (process running for 5.597)

$ curl -s -X POST localhost:8080/hello -H 'Content-Type: application/json' -d '{"name":"Dominik"}'
{"id":"db986490-133d-4454-ae73-40cf17763575","greeting":"Hi, Dominik!","name":"Dominik"}

# target/generated-sources/kogito/com/example/HelloResource.java
@RestController
@RequestMapping("/hello")
public class HelloResource { ... @PostMapping(...) ... }
"""
