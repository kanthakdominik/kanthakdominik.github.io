import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


PROCESS_TASK = """
<case id="claim" name="Claim">
  <casePlanModel id="plan" name="Claim" autoComplete="true">
    ...
    <planItem id="piPayout" definitionRef="payout">
      <entryCriterion id="ecPayout" sentryRef="sApproved"/>
    </planItem>
    ...
    <processTask id="payout" name="Pay out" processRef="payoutProcess">
      <extensionElements>
        <flowable:in source="amount" target="amount"/>
        <flowable:out source="paid" target="paidAmount"/>
      </extensionElements>
    </processTask>
  </casePlanModel>
</case>
<process id="payoutProcess" externalRef="payout"/>   <!-- after the case element -->
"""

CHILD = """
ProcessInstance child = runtimeService.createProcessInstanceQuery()
        .processDefinitionKey("payout")
        .variableValueEquals("amount", 1200)
        .singleResult();

child.getCallbackType();               // cmmn-1.1-to-bpmn-2.0-child-process
child.getCallbackId();                 // id of the plan item instance in the case
runtimeService.getVariables(child.getId());   // {amount=1200}
"""

XSD_ERROR = """
cvc-complex-type.2.4.a: Invalid content was found starting with element 'case'.
One of '{process, decision, extensionElements, relationship, artifact, CMMNDI}' is expected.
"""

CASE_TASK = """
<serviceTask id="handleClaim" name="Handle claim"
             flowable:type="case" flowable:caseDefinitionKey="claim">
  <extensionElements>
    <flowable:in source="amount" target="amount"/>
    <flowable:in source="items" target="items"/>
    <flowable:out source="paidAmount" target="paidAmount"/>
  </extensionElements>
</serviceTask>
"""

CASE_TASK_JAVA = """
runtimeService.startProcessInstanceByKey("intake",
        Map.of("amount", 300, "items", List.of("lamp")));

CaseInstance claim = cmmnRuntimeService.createCaseInstanceQuery()
        .caseDefinitionKey("claim")
        .variableValueEquals("amount", 300)
        .singleResult();

claim.getCallbackType();                       // bpmn-2.0-to-cmmn-1.1-child-case
runtimeService.getActiveActivityIds(pi.getId());   // [handleClaim]
"""

REPEAT_XML = """
<planItem id="piInspect" definitionRef="inspectItem">
  <itemControl>
    <repetitionRule flowable:collectionVariable="items" flowable:elementVariable="item"/>
  </itemControl>
  <entryCriterion id="ecInspect" sentryRef="sAssessed"/>
</planItem>
...
<humanTask id="inspectItem" name="Inspect ${item}"/>
"""

REPEAT_STATE = """
inspectItem    humantask    available     # stays, ready for further repetitions
inspectItem    humantask    active        # Inspect phone
inspectItem    humantask    active        # Inspect charger
"""

REPEAT_COND = """
<repetitionRule flowable:counterVariable="attempt">
  <condition>${attempt &lt; 3}</condition>
</repetitionRule>
"""

LISTENERS = """
<planItem id="piDocs" definitionRef="docsListener"/>
<planItem id="piDocsMs" definitionRef="docsReceived">
  <entryCriterion id="ecDocs" sentryRef="sDocs"/>
</planItem>
<planItem id="piTimer" definitionRef="reminder"/>
<planItem id="piChase" definitionRef="chase">
  <entryCriterion id="ecChase" sentryRef="sTimer"/>
</planItem>

<eventListener id="docsListener" name="Documents complete"
               flowable:eventType="variable"
               flowable:variableName="documentsComplete"
               flowable:variableChangeType="all"/>
<milestone id="docsReceived" name="Documents received"/>

<timerEventListener id="reminder" name="48 hours passed">
  <timerExpression>PT48H</timerExpression>
</timerEventListener>
<humanTask id="chase" name="Chase the customer"/>
"""

IFPART_BAD = """
<sentry id="sApproved">
  <planItemOnPart id="o2" sourceRef="piAssess">
    <standardEvent>complete</standardEvent>
  </planItemOnPart>
  <ifPart><condition>${approved}</condition></ifPart>
</sentry>
"""

IFPART_ERR = """
cmmnRuntimeService.createCaseInstanceBuilder().caseDefinitionKey("claim")...start();
// FlowableException: Unknown property used in expression: ${approved}
//   with PlanItemInstance ... definitionId: payout, state: available
"""

IFPART_GOOD = """
<ifPart><condition>${vars:getOrDefault('approved', false)}</condition></ifPart>
"""

REACT_XML = """
<planItem id="piReopen" definitionRef="reopen"/>
<planItem id="piReassess" definitionRef="reassess">
  <entryCriterion id="ecReassess" sentryRef="sReopen"/>
</planItem>
<sentry id="sReopen">
  <planItemOnPart id="o5" sourceRef="piReopen"><standardEvent>occur</standardEvent></planItemOnPart>
</sentry>

<eventListener id="reopen" name="Reopen" flowable:eventType="reactivate"/>
<humanTask id="reassess" name="Reassess claim"/>
"""

REACT_JAVA = """
CaseInstance again = cmmnHistoryService.createCaseReactivationBuilder(caseId)
        .variable("reason", "new evidence")
        .reactivate();

again.getId().equals(caseId);   // true: the same case
again.getState();               // active
// tasks: [Assess claim, Reassess claim]
// variables: reason, approved, amount, documentsComplete, paidAmount, items
"""

REACT_ERR = """
FlowableIllegalStateException: The historic case instance ... cannot be reactivated
  as there is no reactivation event in its CMMN model. You need to explicitly model
  the reactivation event in order to support case reactivation.
"""
