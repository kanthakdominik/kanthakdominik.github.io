import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'm03_code.py'))
code = C['code']

M = dict(
n=3, t="Getting started", short="Getting started", track="Foundations",
intro="In this module we build a service with a process from an empty directory, without a ready-made example: first on Quarkus, then on Spring Boot. We show a minimal pom.xml, the simplest BPMN model written by hand, the generated REST API with OpenAPI, dev mode reloading the model in a second and a half, and the tools for drawing processes. Along the way we ran into two traps that stop a project from starting, and we describe both together with the fix.",
lessons=[
("A Quarkus project from scratch", r"""
<p>The smallest service with a process needs three files: <code>pom.xml</code>, a BPMN model and an (empty for now) <code>application.properties</code>. The model goes into resources, in a directory matching a Java package:</p>
""" + code('text', C['LAYOUT']) + r"""
<p>In <code>pom.xml</code> we import two version lists, Quarkus and Kogito, and there are only three dependencies:</p>
""" + code('xml', C['POM']) + r"""
<table>
<thead><tr><th>Dependency</th><th>Why</th></tr></thead>
<tbody>
<tr><td><code>jbpm-quarkus</code></td><td>The process engine and the BPMN code generator. The <code>jbpm-with-drools-quarkus</code> variant from module 1 adds rules, DMN and PMML; take it only when the process uses rules or decisions</td></tr>
<tr><td><code>quarkus-rest-jackson</code></td><td>The REST server and JSON serialisation the generated API runs on</td></tr>
<tr><td><code>quarkus-smallrye-openapi</code></td><td>An API description at <code>/q/openapi</code> and Swagger UI in dev mode</td></tr>
</tbody>
</table>
<p>The <code>quarkus-maven-plugin</code> with <code>extensions</code> set to <code>true</code> runs the Kogito generator during the build, so no separate plugin is needed. The finished application in <code>target/quarkus-app</code> took 59 MB including 245 libraries.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>Like a Spring Boot starter, but without a database</b></div><p>A Camunda 7 project on Spring Boot also starts with a single starter dependency, but it needs a data source right away, even if only an in-memory H2. Here the service starts without any database, because it keeps state in memory, as we saw in module 2.</p></aside>
"""),
("A first model written by hand", r"""
<p>Processes are usually drawn in an editor, but it is worth writing one by hand once to see what jBPM really needs. Here is the whole executable part of <code>hello.bpmn</code>, without the diagram layout section:</p>
""" + code('xml', C['BPMN']) + r"""
<ol>
<li><strong>Process variables are <code>property</code> elements.</strong> Each points to an <code>itemDefinition</code> with a type, here <code>String</code>. The data model is built from them, and they are the JSON fields of the REST API.</li>
<li><strong>The script is Java.</strong> <code>scriptFormat</code> points to Java; inside the script process variables can be read by name and are written with <code>kcontext.setVariable</code>.</li>
<li><strong>The <code>drools:</code> attributes are optional.</strong> <code>drools:packageName</code> chooses the package of the generated classes. We removed it as a test: the service still built, but the classes went to the <code>org.drools.bpmn2</code> package, and the process version took the default "1.0".</li>
</ol>
<p>After building and starting, the process responds straight away:</p>
""" + code('text', C['RUN']) + r"""
<p>The generator created 16 files: seven for the process itself in the <code>com.example</code> package and nine shared application classes in <code>org.kie.kogito.app</code>:</p>
""" + code('text', C['GENERATED']) + r"""
<p>The OpenAPI extension shows which API the process got without a single line of REST code:</p>
""" + code('text', C['OPENAPI']) + r"""
<aside class="call"><div class="call-h"><span class="tag">Rule</span><b>The process id is the API address</b></div><p>The process <code>id</code> attribute becomes the REST path (<code>/hello</code>) and the class names. Changing the id changes the service's public API, so choose it carefully from the start and stick to simple names without dots or spaces.</p></aside>
"""),
("Dev mode", r"""
<p>Quarkus has a dev mode (<code>mvn quarkus:dev</code>) in which a file change is visible on the next request, without a manual build. On the first attempt the service did not start at all:</p>
""" + code('text', C['DEV_FAIL']) + r"""
<p>In dev mode Kogito starts Data Index in a container (a Dev Service), so you can browse instances straight away. In version 10.2.0 the default image has the tag <code>10.2</code>, which does not exist on Docker Hub; only <code>10.2.0</code> was published. It is enough to name the image explicitly or switch the Dev Service off:</p>
""" + code('properties', C['DEV_FIX']) + r"""
""" + code('text', C['DEV_OK']) + r"""
<p>The first start took 24 seconds, because it pulled the image. Then we changed the greeting in the model and sent a request:</p>
""" + code('text', C['RELOAD']) + r"""
<ol>
<li><strong>The reload took 1.6 seconds.</strong> Quarkus noticed the change in the BPMN file, regenerated the code and swapped the application on the first request.</li>
<li><strong>A run log.</strong> In dev mode <code>DevModeWorkflowLogger</code> prints every node and every variable change. It is the quickest way to see which way the process went.</li>
<li><strong>Data Index runs alongside.</strong> On port 8180 you can run a GraphQL query right away and see the completed instance. Dev UI at <code>/q/dev-ui</code> and Swagger UI at <code>/q/swagger-ui</code> are only available in this mode.</li>
</ol>
<p>Finally we made a deliberate typo in the script. Instead of a runtime error we got an error page and a precise validation message:</p>
""" + code('text', C['TYPO']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Trap</span><b>Dev mode needs Docker</b></div><p>The Dev Service starts through Testcontainers, so without a running Docker or Podman dev mode will not start even with the correct image tag. On a machine without containers set <code>quarkus.kogito.devservices.enabled=false</code>; the process then works the same, just without Data Index.</p></aside>
"""),
("The same service on Spring Boot", r"""
<p>Apache KIE also supports Spring Boot 3.5. We moved the same <code>hello.bpmn</code> into a new project. Instead of a Quarkus extension, a separate Maven plugin runs the generator:</p>
""" + code('xml', C['SB_POM']) + r"""
<p>The main class must scan the <code>org.kie.kogito</code> package, where the shared generated classes live:</p>
""" + code('java', C['SB_APP']) + r"""
<p>The first version of <code>pom.xml</code> had the Kogito plugin without an <code>executions</code> section. The build passed, but the application did not come up:</p>
""" + code('text', C['SB_FAIL']) + r"""
<p>Without an explicit <code>generateModel</code> goal the plugin generated nothing: <code>target/classes</code> held only the main class. After adding the goal everything worked, and the generated resource is an ordinary Spring MVC controller:</p>
""" + code('text', C['SB_RUN']) + r"""
<table>
<thead><tr><th></th><th>Quarkus 3.27</th><th>Spring Boot 3.5</th></tr></thead>
<tbody>
<tr><td>Generator</td><td>Quarkus extension, no separate plugin</td><td><code>kogito-maven-plugin</code> with the <code>generateModel</code> goal</td></tr>
<tr><td>Generated REST</td><td>JAX-RS (<code>@Path</code>)</td><td>Spring MVC (<code>@RestController</code>)</td></tr>
<tr><td>Startup of our service</td><td>0.9 s</td><td>5.0 s</td></tr>
<tr><td>Model reload</td><td>Dev mode, 1.6 s</td><td>Rebuild and restart</td></tr>
<tr><td>Dev Services with Data Index</td><td>Yes</td><td>No</td></tr>
<tr><td>Examples in the project repository</td><td>Most</td><td>Fewer, some features Quarkus only</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>For Spring Boot teams</b></div><p>If your organisation knows Spring Boot from Camunda 7 or Flowable, the Spring Boot variant is a natural choice, and the concepts of process, model and resource are identical. In the rest of the course we work on Quarkus and point out where Spring Boot behaves differently.</p></aside>
"""),
("Modelling tools", r"""
<p>BPMN files for jBPM can be drawn in several places. They all use the same Apache KIE editor, which was replaced with a new one in version 10.2:</p>
<table>
<thead><tr><th>Tool</th><th>Where it runs</th><th>What for</th></tr></thead>
<tbody>
<tr><td>Apache KIE BPMN Editor</td><td>VS Code extension (on its own or in the Business Automation Bundle)</td><td>Everyday developer work: a <code>.bpmn</code> file opens as a diagram next to the code</td></tr>
<tr><td>KIE Sandbox</td><td>Browser application, also as the image <code>apache/incubator-kie-sandbox-webapp:10.2.0</code></td><td>Modelling without installation, working with Git repositories, running DMN decisions</td></tr>
<tr><td>Chrome extension for GitHub</td><td>Browser</td><td>Viewing and editing BPMN, DMN and test scenarios right in GitHub</td></tr>
<tr><td>Any XML editor</td><td>Everywhere</td><td>Small fixes, reviewing changes in Git, models like <code>hello.bpmn</code> in this lesson</td></tr>
</tbody>
</table>
<p>The 10.2.0 release announcement calls the new BPMN editor the most significant change of the release. It replaced the older GWT-based editors, which were removed together with the classic DMN editor. If documentation or screenshots show an editor that looks different, it is most often the old editor from earlier versions.</p>
<ol>
<li><strong>The model is source code.</strong> The BPMN file lives in the service's repository, goes through code review and is built with it. The editor is just a convenient view of that file.</li>
<li><strong>Models from other tools.</strong> jBPM will execute standard BPMN elements drawn in another modeler, but extensions of other engines, such as <code>camunda:</code> or <code>zeebe:</code>, mean nothing to it. Variable types, scripts and task settings then have to be filled in using jBPM's notation.</li>
<li><strong>The diagram layout is part of the file.</strong> Without the <code>bpmndi</code> section the engine will run the process, but editors will not show a diagram. A model written by hand is worth opening in an editor once and saving, so that it gets a layout.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda</span><b>No counterpart to Web Modeler with deployment</b></div><p>In Camunda 8 an analyst can draw a process in Web Modeler and deploy it with one button. In Apache KIE the editor saves a file, but the road to production always goes through building the service. KIE Sandbox can work with a Git repository, so an analyst can propose a change as a commit, which then goes through the normal deployment process.</p></aside>
"""),
],
quiz=[
("Which dependency provides just the process engine and BPMN generator on Quarkus?", ["quarkus-rest-jackson", "jbpm-quarkus", "kogito-maven-plugin", "drools-core"], 1, "jbpm-with-drools-quarkus adds rules and decisions to it."),
("What happened after removing the drools:packageName attribute from the model?", ["The build failed", "The classes went to the org.drools.bpmn2 package", "The process lost its REST API", "The variables disappeared"], 1, "The attribute is optional and only chooses the class package."),
("Why did mvn quarkus:dev not start on the first attempt?", ["A database was missing", "The Data Index Dev Service tried to pull a non-existent image tagged 10.2", "An error in the BPMN file", "Wrong port"], 1, "Setting the 10.2.0 image or disabling Dev Services helped."),
("What did dev mode do after a typo in the script?", ["The process ran with an error", "It stopped the reload with a message about an unknown variable", "It ignored the script", "It removed the task"], 1, "The validator pointed to the Greet node and the variable nam."),
("What does code generation on Spring Boot require?", ["A Quarkus extension", "kogito-maven-plugin with the generateModel goal", "Nothing, it works on its own", "Business Central"], 1, "Without the goal the plugin generates nothing and the application does not start."),
("Which REST path was created for the process with id hello?", ["/process/hello", "/hello", "/rest/hello/start", "/kie-server/hello"], 1, "The process id becomes the resource path."),
("What does the 10.2.0 announcement call the most significant change of the release?", ["A new rule engine", "The new BPMN editor", "Java 25 support", "Business Central"], 1, "It replaced the older GWT-based editors."),
],
)
