import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


C7_MODEL = """
<definitions xmlns="http://www.omg.org/spec/BPMN/20100524/MODEL"
             xmlns:camunda="http://camunda.org/schema/1.0/bpmn" ...>
  <process id="order" isExecutable="true">
    <startEvent id="start"/>
    <serviceTask id="check" camunda:class="shop.CheckStock"
                 camunda:asyncBefore="true"/>
    <userTask id="approve" camunda:assignee="anna"
              camunda:candidateGroups="sales"
              camunda:formKey="embedded:app:forms/approve.html">
      <extensionElements>
        <camunda:taskListener event="create" expression="${audit.created(task)}"/>
      </extensionElements>
    </userTask>
    <serviceTask id="pay" camunda:type="external" camunda:topic="payment"/>
    ...
"""

C7_RESULTS = """
camunda:class, camunda:expression + resultVariable   deployed, ran
camunda:asyncBefore / asyncAfter                     deployed, created a job
camunda:assignee, candidateGroups, formKey, dueDate  deployed, task with the same values
camunda:executionListener, taskListener              deployed, ran
camunda:type="external" camunda:topic                deployed, external worker job (module 13)
camunda:inputOutput                                  deployed, mapping IGNORED:
    Unknown property used in expression: ${execution.setVariable('seen', amount)}
camunda:connector                                    NOT deployed:
    flowable-servicetask-missing-implementation
"""

DELEGATE = """
// Camunda 7
import org.camunda.bpm.engine.delegate.DelegateExecution;
import org.camunda.bpm.engine.delegate.JavaDelegate;

public class CheckStock implements JavaDelegate {
    public void execute(DelegateExecution execution) throws Exception { ... }
}

// Flowable 8
import org.flowable.engine.delegate.DelegateExecution;
import org.flowable.engine.delegate.JavaDelegate;

public class CheckStock implements JavaDelegate {
    public void execute(DelegateExecution execution) { ... }   // no "throws Exception"
}
"""

UNHANDLED = """
Flowable 8, error end event without any catching event, started synchronously:

org.flowable.engine.delegate.BpmnError:
  No catching boundary event found for error with errorCode 'err',
  neither in same process nor in parent process

-> the exception reaches the caller, the transaction rolls back, no instance exists
"""
