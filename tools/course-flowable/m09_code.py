import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


SKELETON = """
<definitions xmlns="http://www.omg.org/spec/CMMN/20151109/MODEL"
             xmlns:flowable="http://flowable.org/cmmn"
             targetNamespace="http://example.com/course">
  <case id="complaint" name="Complaint">
    <casePlanModel id="plan" name="Complaint">
      <!-- plan items: what is used in this case and under which rules -->
      <!-- sentries: when they start or stop -->
      <!-- definitions: what each item is -->
    </casePlanModel>
  </case>
</definitions>
"""

PLAN = """
<planItem id="piReview" definitionRef="review"/>
<planItem id="piInvestigation" definitionRef="investigation">
  <entryCriterion id="ecInv" sentryRef="sReviewDone"/>
</planItem>
<planItem id="piDecided" definitionRef="decided">
  <entryCriterion id="ecDec" sentryRef="sInvDone"/>
</planItem>
<planItem id="piCall" definitionRef="callCustomer">
  <itemControl><repetitionRule/><manualActivationRule/></itemControl>
</planItem>
<planItem id="piWithdrew" definitionRef="withdrew"/>

<humanTask id="review" name="Review complaint" flowable:candidateGroups="support"/>
<milestone id="decided" name="Decision made"/>
<humanTask id="callCustomer" name="Call customer"/>
<userEventListener id="withdrew" name="Customer withdrew"/>
"""

STAGE = """
<stage id="investigation" name="Investigation" autoComplete="true">
  <planItem id="piPhotos" definitionRef="photos">
    <itemControl><manualActivationRule/></itemControl>
  </planItem>
  <planItem id="piInspect" definitionRef="inspect">
    <itemControl><requiredRule/></itemControl>
  </planItem>
  <planItem id="piExpert" definitionRef="expert">
    <entryCriterion id="ecExp" sentryRef="sHighValue"/>
  </planItem>
  <sentry id="sHighValue">
    <ifPart><condition>${amount > 1000}</condition></ifPart>
  </sentry>
  <humanTask id="photos" name="Request photos"/>
  <humanTask id="inspect" name="Inspect product"/>
  <humanTask id="expert" name="Expert opinion"/>
</stage>
"""

SENTRIES = """
<sentry id="sReviewDone">
  <planItemOnPart id="op1" sourceRef="piReview">
    <standardEvent>complete</standardEvent>
  </planItemOnPart>
</sentry>
<sentry id="sInvDone">
  <planItemOnPart id="op2" sourceRef="piInvestigation">
    <standardEvent>complete</standardEvent>
  </planItemOnPart>
</sentry>
<sentry id="sWithdrew">
  <planItemOnPart id="op3" sourceRef="piWithdrew">
    <standardEvent>occur</standardEvent>
  </planItemOnPart>
</sentry>

<exitCriterion id="exitPlan" sentryRef="sWithdrew"/>   <!-- on the case plan itself -->
"""

START = """
CaseInstance ci = cmmnRuntimeService.createCaseInstanceBuilder()
        .caseDefinitionKey("complaint")
        .businessKey("C-1")
        .variable("amount", 500)
        .start();

cmmnRuntimeService.createPlanItemInstanceQuery()
        .caseInstanceId(ci.getId())
        .orderByCreateTime().asc()
        .list();
"""

AFTER_START = """
review           humantask          active
investigation    stage              available
decided          milestone          available
callCustomer     humantask          enabled
withdrew         usereventlistener  available
"""

IFPART = """
cmmnTaskService.complete(reviewTaskId);
// investigation active, inspect active, photos enabled, expert available

cmmnRuntimeService.setVariable(caseId, "amount", 2000);
// expert active: tasks [Inspect product, Expert opinion]
"""

MANUAL = """
PlanItemInstance photos = cmmnRuntimeService.createPlanItemInstanceQuery()
        .caseInstanceId(caseId)
        .planItemDefinitionId("photos")
        .singleResult();                        // state: enabled

cmmnRuntimeService.startPlanItemInstance(photos.getId());     // creates the task
cmmnRuntimeService.disablePlanItemInstance(photos.getId());   // or: we do not need it
"""

USER_EVENT = """
PlanItemInstance withdrew = cmmnRuntimeService.createPlanItemInstanceQuery()
        .caseInstanceId(caseId)
        .planItemDefinitionId("withdrew")
        .singleResult();

cmmnRuntimeService.triggerPlanItemInstance(withdrew.getId());
// the case leaves the runtime tables, history state: terminated
"""

MILESTONE = """
cmmnHistoryService.createHistoricMilestoneInstanceQuery()
        .milestoneInstanceCaseInstanceId(caseId)
        .list();
// Decision made  at 11:45:32
"""

COMPLETE_STAGE = """
cmmnRuntimeService.completeStagePlanItemInstance(stagePlanItemId);
"""

TASKS = """
Task task = cmmnTaskService.createTaskQuery()
        .caseInstanceId(caseId)
        .taskName("Review complaint")
        .singleResult();

task.getScopeType();          // "cmmn"
task.getScopeId();            // the case instance id
task.getProcessInstanceId();  // null

cmmnTaskService.claim(task.getId(), "anna");
cmmnTaskService.complete(task.getId(), Map.of("valid", true));
"""

HISTORY = """
review           completed
inspect          completed
expert           completed
photos           completed
investigation    completed
decided          completed
callCustomer     completed
withdrew         completed
callCustomer     terminated     # the second, never started repetition
"""

PROPS = """
flowable:
  cmmn:
    enabled: true
    resource-location: classpath*:/cases/
    resource-suffixes: "**.cmmn,**.cmmn11,**.cmmn.xml,**.cmmn11.xml"
"""
