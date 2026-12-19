# Real outputs from the module 7 lab (19.12.2026): the same BPMN/DMN files on Camunda 7.24.0, Operaton 2.2.3, CIB seven 3.0.0

TEST_FILE = """
<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL"
  xmlns:camunda="http://camunda.org/schema/1.0/bpmn"
  xmlns:modeler="http://camunda.org/schema/modeler/1.0"
  modeler:executionPlatform="Camunda Platform" modeler:executionPlatformVersion="7.24.0"
  targetNamespace="http://shop">
  <bpmn:process id="m7camunda" isExecutable="true" camunda:historyTimeToLive="30">
    <bpmn:startEvent id="s"/>
    <bpmn:sequenceFlow id="f1" sourceRef="s" targetRef="calc"/>
    <bpmn:serviceTask id="calc" camunda:expression="${amount * 2}"
        camunda:resultVariable="doubled" camunda:asyncBefore="true"/>
    <bpmn:sequenceFlow id="f2" sourceRef="calc" targetRef="t"/>
    <bpmn:userTask id="t" camunda:assignee="anna" camunda:candidateGroups="sales"
        camunda:formKey="embedded:app:forms/t.html" camunda:modelerTemplate="shop.approval">
      <bpmn:extensionElements>
        <camunda:inputOutput>
          <camunda:inputParameter name="note">${doubled + 1}</camunda:inputParameter>
        </camunda:inputOutput>
      </bpmn:extensionElements>
    </bpmn:userTask>
    ...
"""

RUN_ALL = """
== C7: {"version":"7.24.0"}
m7-camunda.bpmn: deploy HTTP 200 ['m7camunda v1 ttl=30']
m7.dmn: deploy HTTP 200 ['discount v1 ttl=30']
m7camunda: async jobs=1 task=[('t', 'anna', 'embedded:app:forms/t.html')] in group sales=1
           vars={'amount': 600, 'doubled': 1200} local={'note': 1201}
[{"discount":{"type":"Double","value":0.1,"valueInfo":{}}}]

== Operaton: {"version":"2.2.3"}
m7-camunda.bpmn: deploy HTTP 200 ['m7camunda v1 ttl=30']
m7.dmn: deploy HTTP 200 ['discount v1 ttl=30']
m7camunda: async jobs=1 task=[('t', 'anna', 'embedded:app:forms/t.html')] in group sales=1
           vars={'amount': 600, 'doubled': 1200} local={'note': 1201}
[{"discount":{"type":"Double","value":0.1,"valueInfo":{}}}]

== CIB seven: {"version":"3.0.0"}
m7-camunda.bpmn: deploy HTTP 200 ['m7camunda v1 ttl=30']
m7.dmn: deploy HTTP 200 ['discount v1 ttl=30']
m7camunda: async jobs=1 task=[('t', 'anna', 'embedded:app:forms/t.html')] in group sales=1
           vars={'amount': 600, 'doubled': 1200} local={'note': 1201}
[{"discount":{"type":"Double","value":0.1,"valueInfo":{}}}]
"""

OPERATON_FILE = """
== C7: {"version":"7.24.0"}
m7-operaton.bpmn: deploy HTTP 400 ENGINE-09005 Could not parse BPMN process. Errors:
* ENGINE-12018 History Time To Live (TTL) cannot be null. ... | resource m7-operaton.bpmn | line 5
* One of the attributes 'class', 'delegateExpression', 'type', or 'expression' is mandatory
  on serviceTask. ... | resource m7-operaton.bpmn | line 8

== Operaton: {"version":"2.2.3"}
m7-operaton.bpmn: deploy HTTP 200 ['m7operaton v1 ttl=30']
m7operaton: async jobs=1 task=[('t', 'anna', 'embedded:app:forms/t.html')] in group sales=1

== CIB seven: {"version":"3.0.0"}
m7-operaton.bpmn: deploy HTTP 400 ENGINE-09005 Could not parse BPMN process. Errors:
* ENGINE-12018 History Time To Live (TTL) cannot be null. ...
"""

MIXED = """
<bpmn:userTask id="t" camunda:assignee="anna" operaton:assignee="olaf" camunda:candidateGroups="sales" ...>

== C7          m7mixed: task=[('t', 'anna', ...)]
== CIB seven   m7mixed: task=[('t', 'anna', ...)]
== Operaton    m7mixed: task=[('t', 'olaf', ...)]
"""

SAME_BYTES = """
# Operaton 2.2.3 started on the database where Camunda 7.24 deployed m7-mixed.bpmn
m7-mixed.bpmn: deploy HTTP 200 []                 # duplicate filtering: no new version
m7mixed: async jobs=1 task=[('t', 'olaf', 'embedded:app:forms/t.html')]

c7=# select key_, version_, deployment_id_ from act_re_procdef order by key_;
    key_    | version_ |            deployment_id_
------------+----------+--------------------------------------
 m7camunda  |        1 | 50821166-fbc0-11f1-8a11-02fc00000001
 m7mixed    |        1 | 50960e9c-fbc0-11f1-8a11-02fc00000001    # deployed by Camunda 7.24
 m7operaton |        1 | a4713067-fbc0-11f1-a140-02fc00000001    # deployed by Operaton
 order      |        1 | 4f9bf721-fbc0-11f1-8a11-02fc00000001
"""

MODEL_API = """
// Operaton 2.2.3: a new model from the fluent builder
BpmnModelInstance m = Bpmn.createExecutableProcess("gen").operatonHistoryTimeToLive(30)
    .startEvent().userTask("t").operatonAssignee("anna").endEvent().done();
Bpmn.convertToString(m);
"""

MODEL_API_OUT = """
<definitions ... xmlns:operaton="http://operaton.org/schema/1.0/bpmn" ...>
  <process id="gen" isExecutable="true" operaton:historyTimeToLive="30">
    <userTask id="t" name="t" operaton:assignee="anna">

// the same API reading and editing an existing camunda: file
camunda file, getOperatonAssignee() = anna
mixed file,   getOperatonAssignee() = olaf
after setOperatonAssignee("bob"):
<bpmn:userTask camunda:assignee="bob" camunda:candidateGroups="sales" ...>

// CIB seven 3.0.0: the builder keeps its old names
$ javap -cp cibseven-bpmn-model-3.0.0.jar org.cibseven.bpm.model.bpmn.builder.AbstractUserTaskBuilder | grep -i assignee
  public B camundaAssignee(java.lang.String);
"""

PROCESSES_XML = """
<process-application xmlns="http://www.camunda.org/schema/1.0/ProcessApplication" ...>
  <process-archive name="orders"> ...

$ java -jar target/orders-1.0.jar        # Operaton 2.2.3, @EnableProcessApplication("orders")
ENGINE-08024 Found processes.xml file at jar:file:.../orders-1.0.jar!/META-INF/processes.xml
ERROR o.s.boot.SpringApplication : Application run failed
org.operaton.bpm.engine.ProcessEngineException: ENGINE-08043 Exception while performing
  'Deployment of Process Application orders' => 'Parse processes.xml deployment descriptor files.':
  ENGINE-09005 Could not parse BPMN process. Errors:
* cvc-elt.1.a: Cannot find the declaration of element 'process-application'.
  | resource jar:file:.../orders-1.0.jar!/META-INF/processes.xml | line 3 | column 59

# after changing the namespace to http://www.operaton.org/schema/1.0/ProcessApplication
ENGINE-08023 Deployment summary for process archive 'orders':
ENGINE-07021 ProcessApplication 'orders' registered for DB deployments [9b41f72b-...]
ENGINE-08050 Process application orders successfully deployed
"""

PLUGINS = """
C7 7.24.0   ENGINE-12003 Plugin 'CompositeProcessEnginePlugin[genericPropertiesConfiguration,
  camundaProcessEngineConfiguration, camundaDatasourceConfiguration, camundaHistoryConfiguration,
  camundaMetricsConfiguration, camundaAuthorizationConfiguration, camundaDeploymentConfiguration,
  createAdminUserConfiguration, failedJobConfiguration, AuditPlugin, eventPublisherPlugin,
  ApplicationContextClassloaderSwitchPlugin, SpringBootSpinProcessEnginePlugin]'

Operaton    ENGINE-12003 Plugin 'CompositeProcessEnginePlugin[genericPropertiesConfiguration,
  operatonProcessEngineConfiguration, operatonDatasourceConfiguration, operatonHistoryConfiguration,
  operatonMetricsConfiguration, operatonAuthorizationConfiguration, operatonDeploymentConfiguration,
  createAdminUserConfiguration, failedJobConfiguration, AuditPlugin, eventPublisherPlugin,
  ApplicationContextClassloaderSwitchPlugin, SpringBootSpinProcessEnginePlugin]'

CIB seven   ENGINE-12003 Plugin 'CompositeProcessEnginePlugin[genericPropertiesConfiguration,
  camundaProcessEngineConfiguration, camundaDatasourceConfiguration, ... the same as C7 ...]'
"""
