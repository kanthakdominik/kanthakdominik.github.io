import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


VALIDATE = """
@Component("validate")
public class Validate implements JavaDelegate {
    @Override
    public void execute(DelegateExecution execution) {
        Integer rating = (Integer) execution.getVariable("rating");
        if (rating < 30) {
            throw new BpmnError("LOW_RATING", "rating too low");   // business outcome
        }
        if (ratingServiceIsDown()) {
            throw new IllegalStateException("rating service down");  // technical failure
        }
    }
}
"""

VALIDATE_XML = """
<error id="lowRating" errorCode="LOW_RATING"/>
...
<serviceTask id="validate" flowable:delegateExpression="${validate}"/>
<boundaryEvent id="low" attachedToRef="validate">
  <errorEventDefinition errorRef="lowRating"/>
</boundaryEvent>
<sequenceFlow id="f5" sourceRef="low" targetRef="rejected"/>
"""

FUTURE = """
@Component("fetchRating")
public class FetchRating implements FlowableFutureJavaDelegate<String, Integer> {

    @Override   // engine thread, inside the transaction
    public String prepareExecutionData(DelegateExecution execution) {
        return (String) execution.getVariable("customerId");
    }

    @Override   // another thread, no access to the engine
    public Integer execute(String customerId) {
        return ratingClient.fetch(customerId);
    }

    @Override   // engine thread again
    public void afterExecution(DelegateExecution execution, Integer rating) {
        execution.setVariable("rating", rating);
    }
}
"""

EXEC_LISTENERS = """
<process id="java" isExecutable="true">
  <extensionElements>
    <flowable:executionListener event="start" delegateExpression="${auditListener}"/>
    <flowable:executionListener event="end" delegateExpression="${auditListener}"/>
  </extensionElements>
  ...
  <sequenceFlow id="f2" sourceRef="fetchRating" targetRef="validate">
    <extensionElements>
      <flowable:executionListener event="take" delegateExpression="${auditListener}"/>
    </extensionElements>
  </sequenceFlow>
"""

EXEC_JAVA = """
@Component("auditListener")
public class Audit implements ExecutionListener {
    @Override
    public void notify(DelegateExecution execution) {
        log.info("{} {}", execution.getEventName(), execution.getCurrentActivityId());
    }
}
"""

TASK_LISTENERS = """
<userTask id="review" flowable:candidateGroups="sales">
  <extensionElements>
    <flowable:taskListener event="create" delegateExpression="${taskAudit}"/>
    <flowable:taskListener event="assignment" delegateExpression="${taskAudit}"/>
    <flowable:taskListener event="complete" delegateExpression="${taskAudit}"/>
  </extensionElements>
</userTask>
"""

GLOBAL = """
@Configuration
public class GlobalEvents {

    @Bean
    EngineConfigurationConfigurer<SpringProcessEngineConfiguration> eventListeners() {
        return cfg -> cfg.setEventListeners(List.of(new AbstractFlowableEventListener() {
            @Override
            public void onEvent(FlowableEvent event) {
                log.info("engine event {}", event.getType());
            }

            @Override
            public boolean isFailOnException() {
                return false;   // a broken listener must not break processes
            }

            @Override
            public Set<FlowableEventType> getTypes() {
                return Set.of();   // empty = all types; must not be null
            }
        }));
    }
}
"""
