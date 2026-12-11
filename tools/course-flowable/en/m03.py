import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


COMPOSE = """
services:
  postgres:
    image: postgres:17-alpine
    environment:
      POSTGRES_DB: flowable
      POSTGRES_USER: flowable
      POSTGRES_PASSWORD: flowable
    ports:
      - "5432:5432"
    volumes:
      - ./db:/docker-entrypoint-initdb.d
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U flowable"]
      interval: 5s
      retries: 10

  flowable-rest:
    image: flowable/flowable-rest:8.0.0
    depends_on:
      postgres:
        condition: service_healthy
    environment:
      SPRING_DATASOURCE_URL: jdbc:postgresql://postgres:5432/flowable
      SPRING_DATASOURCE_USERNAME: flowable
      SPRING_DATASOURCE_PASSWORD: flowable
    ports:
      - "8080:8080"
"""

HELLO = """
<?xml version="1.0" encoding="UTF-8"?>
<definitions xmlns="http://www.omg.org/spec/BPMN/20100524/MODEL"
             xmlns:flowable="http://flowable.org/bpmn"
             targetNamespace="http://example.com/course">
  <process id="hello" name="Hello Flowable" isExecutable="true">
    <startEvent id="start"/>
    <sequenceFlow id="f1" sourceRef="start" targetRef="approve"/>
    <userTask id="approve" name="Approve the order"
              flowable:candidateGroups="sales"/>
    <sequenceFlow id="f2" sourceRef="approve" targetRef="end"/>
    <endEvent id="end"/>
  </process>
</definitions>
"""

POM = """
<parent>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-parent</artifactId>
  <version>4.0.10</version>
</parent>

<dependencies>
  <dependency>
    <groupId>org.flowable</groupId>
    <artifactId>flowable-spring-boot-starter-process</artifactId>
    <version>8.0.0</version>
  </dependency>
  <dependency>
    <groupId>org.postgresql</groupId>
    <artifactId>postgresql</artifactId>
    <scope>runtime</scope>
  </dependency>
  <dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-test</artifactId>
    <scope>test</scope>
  </dependency>
  <dependency>
    <groupId>com.h2database</groupId>
    <artifactId>h2</artifactId>
    <scope>test</scope>
  </dependency>
</dependencies>
"""

YAML = """
spring:
  datasource:
    url: jdbc:postgresql://localhost:5432/orders
    username: flowable
    password: flowable
flowable:
  database-schema-update: true
"""

TEST = """
@SpringBootTest
class HelloProcessTest {

    @Autowired RuntimeService runtimeService;
    @Autowired TaskService taskService;
    @Autowired HistoryService historyService;

    @Test
    void approvesTheOrder() {
        var pi = runtimeService.startProcessInstanceByKey(
                "hello", "ORD-1001", Map.of("amount", 120));

        Task task = taskService.createTaskQuery()
                .processInstanceId(pi.getId())
                .taskCandidateGroup("sales")
                .singleResult();
        assertThat(task.getName()).isEqualTo("Approve the order");

        taskService.complete(task.getId());

        var done = historyService.createHistoricProcessInstanceQuery()
                .processInstanceId(pi.getId()).singleResult();
        assertThat(done.getEndTime()).isNotNull();
    }
}
"""

M = dict(
n=3, t="A local environment", short="Local environment", track="Foundations",
intro="We run Flowable on your own computer: the REST server with a PostgreSQL database in Docker, a first model deployed and executed over REST, a look at the data in the database, and finally your own Spring Boot project with an embedded engine. Every command in this module has been checked on Flowable 8.0.0.",
lessons=[
("What we will run", r"""
<p>In this module you build the environment that the exercises of the whole course rely on. It has three parts, which you start one after another:</p>
<ol>
<li><strong>PostgreSQL in a container.</strong> One database server with two databases: <code>flowable</code> for the REST server and <code>orders</code> for your application.</li>
<li><strong>The <code>flowable-rest</code> server in a container.</strong> A ready application with the BPMN, CMMN, DMN and Event Registry engines and the full REST API. It is used for the first experiments, without writing code.</li>
<li><strong>Your own Spring Boot project.</strong> An application with an embedded engine, in which you will write delegates, listeners and tests from module 4 on.</li>
</ol>
<p>You need Docker with Docker Compose, Java 21 (Spring Boot 4 needs at least 17, but 21 is a sensible choice today), Maven and <code>curl</code>. To browse the database, <code>psql</code> is handy; it is already in the PostgreSQL image, so there is nothing extra to install.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Why not just H2</b></div><p>The Flowable engine runs perfectly well on an in-memory H2 database, and that is how we run tests. For learning, though, a real database is worth having, because only then can you look into the tables after every step and see what the engine has written. It is the fastest way to understand how it works.</p></aside>
"""),
("flowable-rest and PostgreSQL in Docker", r"""
<p>Create an empty folder with a file called <code>compose.yaml</code> in it. It describes two containers: the database and the Flowable server, which starts only once the database answers.</p>
""" + code('yaml', COMPOSE) + r"""
<p>Next to it, create a <code>db</code> folder with a file <code>create-orders.sql</code> containing one line: <code>CREATE DATABASE orders OWNER flowable;</code>. PostgreSQL runs the scripts from that folder only on its first start, on an empty volume, and this gives you a second database for the Spring Boot application straight away.</p>
<p>A few details of this setup are worth understanding, because they come back later:</p>
<ul>
<li>The image is pinned to version <code>8.0.0</code>. After the 8.1 release the <code>latest</code> tag would change the environment without you knowing.</li>
<li>The database connection is set with ordinary Spring Boot properties passed as environment variables. The REST server is simply a Spring Boot application with an embedded engine.</li>
<li>On the first start the engine creates its tables itself, because the server runs with the default <code>database-schema-update=true</code>.</li>
</ul>
<p>Start everything with <code>docker compose up -d</code>. After a dozen or so seconds the server is ready, which you can check with the simplest REST call. The server's default user is <code>rest-admin</code> with the password <code>test</code>; the server creates it itself when it does not find it in the database.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>This is a learning environment</b></div><p>A default password, an open port and a database without backups are fine on your own computer. The <code>flowable-rest</code> image is convenient for experiments, but in production you usually build your own application with the REST starter and your own authentication. We come back to this in modules 13 and 18.</p></aside>
"""),
("A first model over REST", r"""
<p>Time for the first process. Save the model below as <code>hello.bpmn20.xml</code>. It is the smallest sensible process: a start event, one user task for the <code>sales</code> group and an end event. The model has no graphical part (DI), so the engine runs it, but graphical tools will not know where to draw the elements.</p>
""" + code('xml', HELLO) + r"""
<p>Note two things. The namespace <code>http://flowable.org/bpmn</code> with the <code>flowable:</code> prefix is where Flowable's extensions go, such as <code>candidateGroups</code>. The file name ends in <code>.bpmn20.xml</code>; Flowable recognises BPMN models by the suffix <code>.bpmn20.xml</code> or <code>.bpmn</code>.</p>
<p>Now you go through the full life cycle of an instance over REST. Every call is authenticated as <code>rest-admin</code>, and all addresses start with <code>/flowable-rest/service</code>:</p>
<ol>
<li><strong>Deployment.</strong> You send the file as a multipart form to <code>/repository/deployments</code>. The engine creates a deployment and the process definition <code>hello:1</code>.</li>
<li><strong>Starting an instance.</strong> To <code>/runtime/process-instances</code> you send the definition key, a business key and variables as JSON.</li>
<li><strong>Reading tasks.</strong> <code>/runtime/tasks?processInstanceId=...</code> returns the task “Approve the order”, waiting for someone from the <code>sales</code> group.</li>
<li><strong>Completing the task.</strong> To <code>/runtime/tasks/{id}</code> you send the action <code>complete</code>. The token moves to the end event and the instance ends.</li>
<li><strong>History.</strong> <code>/history/historic-process-instances/{id}</code> shows the end time and the event at which the process ended.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>Similar resources, different details</b></div><p>If you know the Camunda 7 REST API, you will recognise the layout: deployments, instances, tasks and history. The paths differ (Flowable splits the API into <code>repository</code>, <code>runtime</code>, <code>history</code> and <code>management</code>), so does the variable format (a list of objects with <code>name</code>, <code>value</code> and an optional <code>type</code>), and so does completing a task: instead of a separate <code>/complete</code> endpoint you send an action in the request body.</p></aside>
"""),
("Swagger and a look into the database", r"""
<p>The REST server has built-in API documentation in Swagger at <code>http://localhost:8080/flowable-rest/docs/</code>. There you will find every resource of the process engine with its parameters described and the option to call it from the browser. It is a good place to check which filters the task query accepts or what the history response looks like.</p>
<p>What happens in the database is more interesting, though. Connect to it through the container: <code>docker compose exec postgres psql -U flowable</code>. After the server's first start the <code>flowable</code> database has 62 tables, the full set for all the engines the server runs.</p>
<p>Try repeating the previous lesson step by step and look into the tables after each step:</p>
<table>
<thead><tr><th>After</th><th>Query</th><th>What you will see</th></tr></thead>
<tbody>
<tr><td>Deployment</td><td><code>select key_, version_ from act_re_procdef;</code></td><td>The <code>hello</code> definition in version 1, next to a few sample processes the server deploys itself on start-up (for example <code>vacationRequest</code>); deploying the same file again over REST gives version 2</td></tr>
<tr><td>Starting the instance</td><td><code>select id_, act_id_, is_active_ from act_ru_execution;</code></td><td>Two rows: the process instance and the execution waiting at <code>approve</code></td></tr>
<tr><td>Starting the instance</td><td><code>select name_, assignee_ from act_ru_task;</code></td><td>The task, with nobody assigned</td></tr>
<tr><td>Starting the instance</td><td><code>select group_id_, type_ from act_ru_identitylink;</code></td><td>A link to the <code>sales</code> group of type <code>candidate</code></td></tr>
<tr><td>Completing the task</td><td><code>select count(*) from act_ru_execution;</code></td><td>Zero: runtime data disappears when the instance ends</td></tr>
<tr><td>Completing the task</td><td><code>select act_id_, act_type_ from act_hi_actinst;</code></td><td>The trace of the whole path: start, task, flows and end</td></tr>
</tbody>
</table>
<p>This exercise shows well the split described in module 2: the <code>ACT_RU_</code> tables hold only what is still going on, which is why they are small, while the <code>ACT_HI_</code> tables grow with every instance. When you one day see a Flowable database taking tens of gigabytes, history is almost certainly to blame, not runtime data.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Read, but do not fix</b></div><p>Looking into the tables is a great tool for learning and diagnosis. Always make changes through the API, though, even locally, so you do not get used to shortcuts that corrupt data in production.</p></aside>
"""),
("A Spring Boot project with the starter", r"""
<p>The REST server is convenient for experiments, but most work with Flowable means an engine embedded in your own application. Create an ordinary Maven project with Spring Boot 4.0 and add the process engine starter:</p>
""" + code('xml', POM) + r"""
<p>The <code>flowable-spring-boot-starter-process</code> brings in the process engine and, as child engines, the Event Registry and IDM. In the start-up log you will see their configurators and the message <code>ProcessEngine default created</code>. The configuration in <code>application.yaml</code> points at the <code>orders</code> database in the container:</p>
""" + code('yaml', YAML) + r"""
<p>Copy <code>hello.bpmn20.xml</code> into <code>src/main/resources/processes/</code>. That is the default auto-deployment location: on every start the starter deploys the <code>*.bpmn20.xml</code> and <code>*.bpmn</code> files from this folder, and creates a new definition version only when a file has changed. After the application starts, the <code>act_re_procdef</code> table in the <code>orders</code> database contains the <code>hello</code> definition.</p>
<p>The last step is a test. In the test resources, point the data source at an in-memory H2 database (<code>spring.datasource.url: jdbc:h2:mem:orders</code>) so the tests do not depend on Docker, and write a test that walks through the whole process:</p>
""" + code('java', TEST) + r"""
<p>This test does through the Java services exactly what you did over REST in lesson 3. Run with <code>mvn test</code>, it takes a few seconds, including creating the tables in H2. The exercises in the following modules build on this skeleton.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>No processes.xml and no web apps</b></div><p>The Camunda 7 starter usually added Cockpit and Tasklist, and deployment could be controlled with a <code>processes.xml</code> file. Flowable has neither: models are deployed from the <code>processes/</code> folder or through <code>RepositoryService</code>, and the screens are yours to build.</p></aside>
"""),
("What to model with, without Flowable UI", r"""
<p>Since open source no longer has a modeler, the question is what to draw processes with. There are four routes, and each has its place.</p>
<table>
<thead><tr><th>Tool</th><th>Strengths</th><th>Limitations</th></tr></thead>
<tbody>
<tr><td>Flowable Design in the cloud</td><td>Flowable's own modeler, understands all <code>flowable:</code> extensions, supports BPMN, CMMN and DMN; open source users create an account on the Flowable website</td><td>Runs in the vendor's cloud; running it yourself requires a paid licence</td></tr>
<tr><td>The bpmn.io modeler or Camunda Modeler</td><td>Free, well-known graphical tools, valid BPMN with a graphical part</td><td>They do not know the <code>flowable:</code> extensions; you add them in the XML, and the tools may add attributes of their own</td></tr>
<tr><td>Writing XML in an editor</td><td>Full control, easy reviews in Git, no dependencies</td><td>No drawing until you add the graphical part</td></tr>
<tr><td>Generating the model from code</td><td>Flowable has a Java model (<code>BpmnModel</code>) and an XML converter, useful for repetitive processes</td><td>The process becomes code, which makes conversations with analysts harder</td></tr>
</tbody>
</table>
<p>In this course the models are short and shown in full as XML, because the point is to understand what the engine does with them. When you want to see a model drawn, paste it into the BPMN viewer in the Playground section of this site; if the model has no graphical part, draw it in the bpmn.io modeler and then add the <code>flowable:</code> attributes by hand.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Agree on one source of truth</b></div><p>The worst case is a model drawn by an analyst in one tool and fixed by a developer in XML, with no clarity about which version is current. Teams for whom this works keep the models in the repository next to the code and treat the graphical tool purely as an editor of those files.</p></aside>
"""),
],
quiz=[
("Why is the flowable-rest image pinned to the 8.0.0 tag in compose.yaml rather than latest?", ["Because the latest tag does not exist", "So that a new release does not change the environment without us knowing", "Because 8.0.0 is faster", "Because only it works with PostgreSQL"], 1, "The latest tag points at the newest release; after 8.1 the environment would change by itself."),
("When does PostgreSQL run the scripts in /docker-entrypoint-initdb.d?", ["On every container start", "Only on the first start, on an empty volume", "After every process deployment", "Never, you have to run them by hand"], 1, "Initialisation scripts run once, when the data folder is empty."),
("Which file suffixes does Flowable recognise as BPMN models?", [".xml and .json", ".bpmn20.xml and .bpmn", "Only .bpmn", ".flowable"], 1, "The engine and Spring Boot auto-deployment handle .bpmn20.xml and .bpmn."),
("How do you complete a task through the Flowable REST API?", ["DELETE /runtime/tasks/{id}", "POST /runtime/tasks/{id} with the complete action in the body", "POST /runtime/tasks/{id}/complete", "PUT /history/tasks/{id}"], 1, "Flowable takes the action in the request body: {\"action\": \"complete\"}."),
("What happens to the rows in ACT_RU_EXECUTION when an instance ends?", ["They stay with an ended flag", "They are deleted; the trace stays in the ACT_HI_ tables", "They move to ACT_GE_BYTEARRAY", "They stay until cleaned up by hand"], 1, "Runtime tables hold only what is going on; history goes to ACT_HI_."),
("Where does the Spring Boot starter deploy models from by default?", ["From a bpmn/ folder in the home directory", "From classpath:/processes/", "From the database", "From the flowable-rest server"], 1, "The default prefix is classpath*:/processes/ and the suffixes are **.bpmn20.xml and **.bpmn."),
("What do you need to run Flowable Design on your own servers?", ["Nothing, it is open source", "A paid licence", "A GitHub account", "Flowable 6"], 1, "The cloud version is available to open source users, but running it yourself requires a licence."),
],
)
