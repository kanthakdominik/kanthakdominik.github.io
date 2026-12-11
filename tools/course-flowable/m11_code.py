import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


TABLE = """
<definitions xmlns="https://www.omg.org/spec/DMN/20191111/MODEL/"
             id="shippingDefs" name="Shipping" namespace="http://example.com/course">
  <decision id="shipping" name="Shipping">
    <decisionTable id="shippingTable" hitPolicy="FIRST">
      <input id="i1" label="Country">
        <inputExpression id="ie1" typeRef="string"><text>country</text></inputExpression>
      </input>
      <input id="i2" label="Weight (kg)">
        <inputExpression id="ie2" typeRef="number"><text>weight</text></inputExpression>
      </input>
      <output id="o1" name="carrier" typeRef="string"/>
      <output id="o2" name="cost" typeRef="number"/>
      <rule id="r1">
        <inputEntry id="r1i1"><text>"PL"</text></inputEntry>
        <inputEntry id="r1i2"><text>&lt; 5</text></inputEntry>
        <outputEntry id="r1o1"><text>"Parcel locker"</text></outputEntry>
        <outputEntry id="r1o2"><text>12</text></outputEntry>
      </rule>
      <rule id="r2">
        <inputEntry id="r2i1"><text>"PL"</text></inputEntry>
        <inputEntry id="r2i2"><text>${weight &gt;= 5 &amp;&amp; weight &lt;= 30}</text></inputEntry>
        ...
      </rule>
      <rule id="r3">
        <inputEntry id="r3i1"><text>${country == "DE" || country == "CZ"}</text></inputEntry>
        <inputEntry id="r3i2"><text>-</text></inputEntry>
        <outputEntry id="r3o1"><text>"EU courier"</text></outputEntry>
        <outputEntry id="r3o2"><text>${weight * 3}</text></outputEntry>
      </rule>
      <rule id="r4"> <!-- "-" in every input: the fallback --> ... </rule>
    </decisionTable>
  </decision>
</definitions>
"""

FEEL_ERR = """
Error parsing '#{weight == [5..30]}': syntax error at position 12, encountered '['
Error parsing '#{country == "DE","CZ"}': syntax error at position 17, encountered ','
"""

COLL = """
${collection:anyOf(country, '"DE","CZ"')}     <!-- CZ: hit,  PL: no hit -->
${collection:noneOf(country, '"DE","CZ"')}    <!-- CZ: no hit, PL: hit  -->
"""

COLLECT = """
<decisionTable id="discTable" hitPolicy="COLLECT" aggregation="SUM">
  ...
  <rule id="d1"> segment "VIP"           → discount 10 </rule>
  <rule id="d2"> total   &gt;= 1000         → discount 5  </rule>
  <rule id="d3"> segment != "BLOCKED"    → discount 1  </rule>
</decisionTable>
"""

RESULTS = """
shipping       FIRST              PL, 3 kg    [{carrier=Parcel locker, cost=12.0}]
shipping       FIRST              PL, 12 kg   [{carrier=Courier, cost=25.0}]
shipping       FIRST              CZ, 4 kg    [{carrier=EU courier, cost=12}]
shipping       FIRST              US, 4 kg    [{carrier=Freight, cost=100.0}]
discounts      COLLECT SUM        VIP, 1500   [{discount=16.0}]
discountList   RULE ORDER         VIP         [{reason=vip}, {reason=base}]
uniqueClash    UNIQUE             600         []    two rules matched
"""

API = """
List<Map<String, Object>> rows = dmnDecisionService.createExecuteDecisionBuilder()
        .decisionKey("shipping")
        .variable("country", "PL")
        .variable("weight", 12)
        .execute();                       // [{carrier=Courier, cost=25.0}]

Map<String, Object> one = dmnDecisionService.createExecuteDecisionBuilder()
        .decisionKey("shipping")
        .variables(Map.of("country", "PL", "weight", 3))
        .executeWithSingleResult();       // {carrier=Parcel locker, cost=12.0}

dmnDecisionService.createExecuteDecisionBuilder()
        .decisionKey("discountList").variable("segment", "VIP")
        .executeWithSingleResult();
// FlowableException: more than one result in decision: discountList
"""

SERVICE = """
<decisionService id="loanCheck" name="Loan check">
  <outputDecision href="#risk"/>
  <encapsulatedDecision href="#score"/>
  <inputData href="#income"/>
</decisionService>

<decision id="score"> ... income &lt; 3000 → 20, otherwise 70 ... </decision>
<decision id="risk">
  <informationRequirement id="ir1"><requiredDecision href="#score"/></informationRequirement>
  ... score &lt; 50 → "high", otherwise "low" ...
</decision>
"""

SERVICE_JAVA = """
dmnDecisionService.createExecuteDecisionBuilder()
        .decisionKey("loanCheck").variable("income", 4000)
        .executeDecisionService();            // {risk=[{risk=low}]}

dmnDecisionService.createExecuteDecisionBuilder()
        .decisionKey("loanCheck").variable("income", 2000)
        .executeWithSingleResult();           // {risk=high}
"""

BPMN_TASK = """
<serviceTask id="decide" flowable:type="dmn">
  <extensionElements>
    <flowable:field name="decisionTableReferenceKey">
      <flowable:string>shipping</flowable:string>
    </flowable:field>
    <flowable:field name="decisionTaskThrowErrorOnNoHits">
      <flowable:string>true</flowable:string>
    </flowable:field>
  </extensionElements>
</serviceTask>
"""

BPMN_VARS = """
shipping, one row:        {country=PL, weight=12, carrier=Courier, cost=25.0}
discountList, two rows:   {segment=VIP, discountList=[{"reason":"vip"},{"reason":"base"}]}
                          discountList is a tools.jackson.databind.node.ArrayNode
loanCheck (service):      {income=2000, risk=high}
"""

BPMN_ERRORS = """
// no rule matched, decisionTaskThrowErrorOnNoHits = true
FlowableException: DMN decision with key discounts did not hit any rules for the provided input.

// UNIQUE violated
FlowableException: DMN decision with key uniqueClash execution failed in Execution[...]
"""

CMMN_TASK = """
<planItem id="piDecide" definitionRef="decideShipping"/>
<decisionTask id="decideShipping" name="Decide shipping" decisionRef="shippingDecision"/>
...
</case>
<decision id="shippingDecision" externalRef="shipping"/>
"""

AUDIT = """
DecisionExecutionAuditContainer audit = dmnDecisionService.createExecuteDecisionBuilder()
        .decisionKey("uniqueClash").variable("total", 600)
        .executeWithAuditTrail();

audit.isFailed();               // true
audit.getExceptionMessage();    // HitPolicy UNIQUE violated.
audit.getRuleExecutions();      // per rule: number, valid, input and output entries
"""

TEST = """
@SpringBootTest
class ShippingDecisionTest {

    @Autowired DmnDecisionService dmn;

    @ParameterizedTest
    @CsvSource({
        "PL, 3,  Parcel locker",
        "PL, 5,  Courier",          // the boundary between rules 1 and 2
        "PL, 30, Courier",
        "CZ, 4,  EU courier",
        "US, 4,  Freight"
    })
    void picksCarrier(String country, int weight, String carrier) {
        var audit = dmn.createExecuteDecisionBuilder()
                .decisionKey("shipping")
                .variables(Map.of("country", country, "weight", weight))
                .executeWithAuditTrail();

        assertThat(audit.isFailed()).isFalse();
        assertThat(audit.getDecisionResult()).singleElement()
                .extracting(r -> r.get("carrier")).isEqualTo(carrier);
    }
}
"""

HISTORY = """
DmnHistoricDecisionExecution h = dmnHistoryService.createHistoricDecisionExecutionQuery()
        .instanceId(processInstanceId)
        .singleResult();

h.getDecisionKey();     // shipping
h.getActivityId();      // decide
h.isFailed();           // false
h.getExecutionJson();   // {"decisionKey":"shipping","decisionResult":[{"carrier":"Courier",...}],...}
"""

NO_HISTORY = """
dmnDecisionService.createExecuteDecisionBuilder()
        .decisionKey("shipping")
        .variables(input)
        .disableHistory()          // this call only
        .execute();
"""

NO_HISTORY_YAML = """
flowable:
  dmn:
    history-enabled: false         # the whole DMN engine
    strict-mode: true              # default: hit policy violations are errors
"""
