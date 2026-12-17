import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


POM = """
<dependency>
  <groupId>org.jbpm</groupId>
  <artifactId>jbpm-with-drools-quarkus</artifactId>
</dependency>
"""

TREE = """
src/main/resources/com/example/
├── pricing.dmn      model decyzji (DMN 1.5)
└── quote.bpmn       proces, który go wywołuje
"""

DMN = '<?xml version="1.0" encoding="UTF-8"?>\n<definitions xmlns="https://www.omg.org/spec/DMN/20230324/MODEL/"\n             xmlns:feel="https://www.omg.org/spec/DMN/20230324/FEEL/"\n             id="pricing" name="Pricing" namespace="https://example.com/pricing">\n  <inputData id="i_tier" name="Tier">\n    <variable id="v_tier" name="Tier" typeRef="string"/>\n  </inputData>\n  <inputData id="i_amount" name="Amount">\n    <variable id="v_amount" name="Amount" typeRef="number"/>\n  </inputData>\n  <decision id="d_discount" name="Discount">\n    <variable id="v_discount" name="Discount" typeRef="number"/>\n    <informationRequirement id="r1"><requiredInput href="#i_tier"/></informationRequirement>\n    <informationRequirement id="r2"><requiredInput href="#i_amount"/></informationRequirement>\n    <decisionTable id="dt" hitPolicy="FIRST">\n      <input id="in1" label="Tier"><inputExpression id="ie1" typeRef="string"><text>Tier</text></inputExpression></input>\n      <input id="in2" label="Amount"><inputExpression id="ie2" typeRef="number"><text>Amount</text></inputExpression></input>\n      <output id="out1" name="Discount" typeRef="number"/>\n      <rule id="ru1"><inputEntry id="a1"><text>"gold"</text></inputEntry><inputEntry id="a2"><text>&gt;= 1000</text></inputEntry><outputEntry id="o1"><text>0.15</text></outputEntry></rule>\n      <rule id="ru2"><inputEntry id="b1"><text>"gold"</text></inputEntry><inputEntry id="b2"><text>-</text></inputEntry><outputEntry id="o2"><text>0.10</text></outputEntry></rule>\n      <rule id="ru3"><inputEntry id="c1"><text>"silver"</text></inputEntry><inputEntry id="c2"><text>&gt;= 1000</text></inputEntry><outputEntry id="o3"><text>0.05</text></outputEntry></rule>\n      <rule id="ru4"><inputEntry id="d1"><text>-</text></inputEntry><inputEntry id="d2"><text>-</text></inputEntry><outputEntry id="o4"><text>0</text></outputEntry></rule>\n    </decisionTable>\n  </decision>\n  <decision id="d_approval" name="Needs approval">\n    <variable id="v_approval" name="Needs approval" typeRef="boolean"/>\n    <informationRequirement id="r3"><requiredDecision href="#d_discount"/></informationRequirement>\n    <informationRequirement id="r4"><requiredInput href="#i_amount"/></informationRequirement>\n    <literalExpression id="le1"><text>Discount &gt; 0.1 or Amount &gt; 5000</text></literalExpression>\n  </decision>\n</definitions>'

ENDPOINTS = """
POST /Pricing              wejście → kontekst z decyzjami
POST /Pricing/dmnresult    wejście → pełny wynik z komunikatami
GET  /Pricing              XML modelu
"""

EVAL = """
$ curl -s -H 'Content-Type: application/json' \\
    -d '{"Tier":"gold","Amount":1200}' localhost:8080/Pricing
{"Discount":0.15,"Needs approval":true,"Tier":"gold","Amount":1200}
"""

RESULT = """
$ curl -s -H 'Content-Type: application/json' \\
    -d '{"Tier":"silver","Amount":6000}' localhost:8080/Pricing/dmnresult
{
  "namespace": "https://example.com/pricing",
  "modelName": "Pricing",
  "dmnContext": {
    "Discount": 0.05,
    "Needs approval": true,
    "Tier": "silver",
    "Amount": 6000
  },
  "messages": [],
  "decisionResults": [
    {
      "decisionId": "d_discount",
      "decisionName": "Discount",
      "result": 0.05,
      "messages": [],
      "evaluationStatus": "SUCCEEDED"
    },
    {
      "decisionId": "d_approval",
      "decisionName": "Needs approval",
      "result": true,
      "messages": [],
      "evaluationStatus": "SUCCEEDED"
    }
  ]
}
"""

PLATINUM = """
$ curl -s ... -d '{"Tier":"platinum","Amount":9000}' localhost:8080/Pricing
{"Discount":0,"Needs approval":true,"Tier":"platinum","Amount":9000}
"""

UNIQUE = """
# PricingUnique: te same reguły bez ostatniej, hitPolicy="UNIQUE"
{"Tier":"gold","Amount":1200}   → HTTP 500
  ERROR FEEL_EVALUATION_ERROR: UNIQUE hit policy decision tables can only have
  one matching rule. Multiple matches found for decision table 'Discount'.
  Matched rules: [1, 2]
  Discount: FAILED, Needs approval: SKIPPED

{"Tier":"gold","Amount":10}     → HTTP 200, Discount 0.10, Needs approval false

{"Tier":"bronze","Amount":10}   → HTTP 200, Discount null, Needs approval null
  WARN: No rule matched for decision table 'Discount' and no default values
  were defined. Setting result to null.
"""

MISSING = """
$ curl -s ... -d '{"Tier":"gold"}' localhost:8080/Pricing     # HTTP 500
{
  "dmnContext": {
    "Tier": "gold"
  },
  "messages": [
    {
      "message": "Required dependency 'Amount' not found on node 'Discount'",
      "messageType": "REQ_NOT_FOUND"
    },
    {
      "message": "Unable to evaluate decision 'Needs approval' as it depends on decision 'Discount'",
      "messageType": "REQ_NOT_FOUND"
    },
    {
      "message": "Required dependency 'Amount' not found on node 'Needs approval'",
      "messageType": "REQ_NOT_FOUND"
    }
  ],
  "decisionResults": [
    {
      "decisionName": "Discount",
      "result": null,
      "evaluationStatus": "SKIPPED"
    },
    {
      "decisionName": "Needs approval",
      "result": null,
      "evaluationStatus": "SKIPPED"
    }
  ]
}
"""

WRONG = """
$ curl -s ... -d '{"Tier":"gold","Amount":"lots"}' localhost:8080/Pricing/dmnresult   # HTTP 200
{
  "dmnContext": {
    "Discount": 0.1,
    "Needs approval": null,
    "Tier": "gold",
    "Amount": null
  },
  "messages": [],
  "decisionResults": [
    {
      "decisionName": "Discount",
      "result": 0.1,
      "evaluationStatus": "SUCCEEDED"
    },
    {
      "decisionName": "Needs approval",
      "result": null,
      "evaluationStatus": "SUCCEEDED"
    }
  ]
}
"""

BPMN = """
<bpmn2:businessRuleTask id="r" name="Price"
    implementation="http://www.jboss.org/drools/dmn">
  <bpmn2:ioSpecification>
    <bpmn2:dataInput id="r_namespace" name="namespace" itemSubjectRef="_s"/>
    <bpmn2:dataInput id="r_model" name="model" itemSubjectRef="_s"/>
    <bpmn2:dataInput id="r_Tier" name="Tier" itemSubjectRef="_s"/>
    <bpmn2:dataInput id="r_Amount" name="Amount" itemSubjectRef="_n"/>
    <bpmn2:dataOutput id="r_Discount" name="Discount" itemSubjectRef="_n"/>
    <bpmn2:dataOutput id="r_Appr" name="Needs approval" itemSubjectRef="_b"/>
    <!-- inputSet / outputSet z tymi id -->
  </bpmn2:ioSpecification>
  <bpmn2:dataInputAssociation>
    <bpmn2:targetRef>r_namespace</bpmn2:targetRef>
    <bpmn2:assignment>
      <bpmn2:from xsi:type="bpmn2:tFormalExpression">https://example.com/pricing</bpmn2:from>
      <bpmn2:to xsi:type="bpmn2:tFormalExpression">r_namespace</bpmn2:to>
    </bpmn2:assignment>
  </bpmn2:dataInputAssociation>
  <!-- tak samo model = Pricing -->
  <bpmn2:dataInputAssociation>
    <bpmn2:sourceRef>tier</bpmn2:sourceRef><bpmn2:targetRef>r_Tier</bpmn2:targetRef>
  </bpmn2:dataInputAssociation>
  <bpmn2:dataInputAssociation>
    <bpmn2:sourceRef>amount</bpmn2:sourceRef><bpmn2:targetRef>r_Amount</bpmn2:targetRef>
  </bpmn2:dataInputAssociation>
  <bpmn2:dataOutputAssociation>
    <bpmn2:sourceRef>r_Discount</bpmn2:sourceRef><bpmn2:targetRef>discount</bpmn2:targetRef>
  </bpmn2:dataOutputAssociation>
  <bpmn2:dataOutputAssociation>
    <bpmn2:sourceRef>r_Appr</bpmn2:sourceRef><bpmn2:targetRef>approval</bpmn2:targetRef>
  </bpmn2:dataOutputAssociation>
</bpmn2:businessRuleTask>
"""

COND = """
<bpmn2:exclusiveGateway id="g" name="Approval?" default="auto"/>
<bpmn2:sequenceFlow id="man_f" sourceRef="g" targetRef="man">
  <bpmn2:conditionExpression xsi:type="bpmn2:tFormalExpression" language="http://www.java.com/java">
    return approval != null &amp;&amp; approval;
  </bpmn2:conditionExpression>
</bpmn2:sequenceFlow>
"""

PROC_RUN = """
$ curl -s ... -d '{"tier":"gold","amount":1200}' localhost:8080/quote
{"id":"383f37d7-cfa7-4fe2-bfee-578463206712","route":"manager","approval":true,"discount":0.15}     # HTTP 201

$ curl -s ... -d '{"tier":"silver","amount":300}' localhost:8080/quote
{"id":"bf274e5c-1cdc-4609-bbc6-029469476d38","route":"automatic","approval":false,"discount":0}   # HTTP 201
"""

PROC_ERR = """
$ curl -s ... -d '{"tier":"gold"}' localhost:8080/quote        # HTTP 500
{
  "message": "[quote:7e6d24b3-... - Price:[uuid=r]] -- DMN result errors::
     Message [... text=DMN: Required dependency 'Amount' not found on node
     'Discount' (DMN id: d_discount, ...)], ...",
  "failedNodeId": "r",
  "id": "7e6d24b3-9f52-488e-9ad8-33b8ae5a6d7a"
}

$ curl -s localhost:8080/management/processes/quote/instances/7e6d24b3-.../error
{"failedNodeId":"start","id":"7e6d24b3-...","message":"java.lang.RuntimeException - DMN result errors:: ..."}
"""

PROC_FIX = """
$ curl -s -X PATCH ... -d '{"amount":1200}' localhost:8080/quote/7e6d24b3-...
{"id":"7e6d24b3-...","route":null,"approval":null,"discount":null}      # HTTP 200

$ curl -s -X POST localhost:8080/management/processes/quote/instances/7e6d24b3-.../retrigger
{"message":"A StartNode does not accept incoming connections!","failedNodeId":"start",...}   # HTTP 400

$ curl -s -X POST localhost:8080/management/processes/quote/instances/7e6d24b3-.../skip
{"id":"7e6d24b3-...","amount":1200,"route":"manager","tier":"gold","approval":true,"discount":0.15}   # HTTP 200
"""

TREE_EN = """
src/main/resources/com/example/
├── pricing.dmn      decision model (DMN 1.5)
└── quote.bpmn       the process that calls it
"""

ENDPOINTS_EN = """
POST /Pricing              input → context with the decisions
POST /Pricing/dmnresult    input → full result with messages
GET  /Pricing              the model XML
"""

UNIQUE_EN = '\n# PricingUnique: the same rules without the last one, hitPolicy="UNIQUE"\n{"Tier":"gold","Amount":1200}   → HTTP 500\n  ERROR FEEL_EVALUATION_ERROR: UNIQUE hit policy decision tables can only have\n  one matching rule. Multiple matches found for decision table \'Discount\'.\n  Matched rules: [1, 2]\n  Discount: FAILED, Needs approval: SKIPPED\n\n{"Tier":"gold","Amount":10}     → HTTP 200, Discount 0.10, Needs approval false\n\n{"Tier":"bronze","Amount":10}   → HTTP 200, Discount null, Needs approval null\n  WARN: No rule matched for decision table \'Discount\' and no default values\n  were defined. Setting result to null.\n'

BPMN_EN = '\n<bpmn2:businessRuleTask id="r" name="Price"\n    implementation="http://www.jboss.org/drools/dmn">\n  <bpmn2:ioSpecification>\n    <bpmn2:dataInput id="r_namespace" name="namespace" itemSubjectRef="_s"/>\n    <bpmn2:dataInput id="r_model" name="model" itemSubjectRef="_s"/>\n    <bpmn2:dataInput id="r_Tier" name="Tier" itemSubjectRef="_s"/>\n    <bpmn2:dataInput id="r_Amount" name="Amount" itemSubjectRef="_n"/>\n    <bpmn2:dataOutput id="r_Discount" name="Discount" itemSubjectRef="_n"/>\n    <bpmn2:dataOutput id="r_Appr" name="Needs approval" itemSubjectRef="_b"/>\n    <!-- inputSet / outputSet with these ids -->\n  </bpmn2:ioSpecification>\n  <bpmn2:dataInputAssociation>\n    <bpmn2:targetRef>r_namespace</bpmn2:targetRef>\n    <bpmn2:assignment>\n      <bpmn2:from xsi:type="bpmn2:tFormalExpression">https://example.com/pricing</bpmn2:from>\n      <bpmn2:to xsi:type="bpmn2:tFormalExpression">r_namespace</bpmn2:to>\n    </bpmn2:assignment>\n  </bpmn2:dataInputAssociation>\n  <!-- model = Pricing the same way -->\n  <bpmn2:dataInputAssociation>\n    <bpmn2:sourceRef>tier</bpmn2:sourceRef><bpmn2:targetRef>r_Tier</bpmn2:targetRef>\n  </bpmn2:dataInputAssociation>\n  <bpmn2:dataInputAssociation>\n    <bpmn2:sourceRef>amount</bpmn2:sourceRef><bpmn2:targetRef>r_Amount</bpmn2:targetRef>\n  </bpmn2:dataInputAssociation>\n  <bpmn2:dataOutputAssociation>\n    <bpmn2:sourceRef>r_Discount</bpmn2:sourceRef><bpmn2:targetRef>discount</bpmn2:targetRef>\n  </bpmn2:dataOutputAssociation>\n  <bpmn2:dataOutputAssociation>\n    <bpmn2:sourceRef>r_Appr</bpmn2:sourceRef><bpmn2:targetRef>approval</bpmn2:targetRef>\n  </bpmn2:dataOutputAssociation>\n</bpmn2:businessRuleTask>\n'
