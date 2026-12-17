import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


POM = """
<dependency>
  <groupId>org.jbpm</groupId>
  <artifactId>jbpm-with-drools-quarkus</artifactId>
</dependency>
"""

ORDER = 'package com.example;\n\npublic class Order {\n    private String id;\n    private double amount;\n    private String country;\n    private boolean newCustomer;\n    private int score;      // ustawia reguła\n    private String risk;    // ustawia reguła\n    // gettery i settery\n}'
ORDER_EN = ORDER.replace('ustawia reguła', 'set by a rule').replace('gettery i settery', 'getters and setters')

UNIT = 'package com.example;\n\nimport org.drools.ruleunits.api.DataSource;\nimport org.drools.ruleunits.api.DataStore;\nimport org.drools.ruleunits.api.RuleUnitData;\n\npublic class RiskUnit implements RuleUnitData {\n    private DataStore<Order> orders = DataSource.createStore();\n    private int highScore = 70;\n\n    public DataStore<Order> getOrders() { return orders; }\n    public void setOrders(DataStore<Order> orders) { this.orders = orders; }\n    public int getHighScore() { return highScore; }\n    public void setHighScore(int highScore) { this.highScore = highScore; }\n}'

RULES = 'package com.example;\nunit RiskUnit;\n\nrule "Large amount"\nwhen\n    $o: /orders[ amount > 1000 ]\nthen\n    modify($o) { setScore($o.getScore() + 40) };\nend\n\nrule "New customer"\nwhen\n    $o: /orders[ newCustomer ]\nthen\n    modify($o) { setScore($o.getScore() + 30) };\nend\n\nrule "Risky country"\nwhen\n    $o: /orders[ country in ("XX", "YY") ]\nthen\n    modify($o) { setScore($o.getScore() + 50) };\nend\n\nrule "High risk"\nwhen\n    $o: /orders[ score >= highScore ]\nthen\n    modify($o) { setRisk("high") };\nend\n\nrule "Low risk"\nwhen\n    $o: /orders[ score < highScore ]\nthen\n    modify($o) { setRisk("low") };\nend'

QUERIES = 'query HighRisk\n    $o: /orders[ risk == "high" ]\nend\n\nquery AllOrders\n    $o: /orders\nend'

GENERATED = """
RiskUnitRuleUnit.java                 jednostka gotowa do uruchomienia
RiskUnitQueryHighRiskEndpoint.java    POST /high-risk, POST /high-risk/first
RiskUnitQueryAllOrdersEndpoint.java   POST /all-orders, POST /all-orders/first
Rules..._RiskUnit_rule_High_32risk.java   jedna klasa na regułę (model wykonywalny)
"""
GENERATED_EN = GENERATED.replace('jednostka gotowa do uruchomienia', 'the unit, ready to run').replace('jedna klasa na regułę (model wykonywalny)', 'one class per rule (executable model)')

BODY = '{"orders":[{"id":"A","amount":1500,"country":"PL","newCustomer":true},{"id":"B","amount":200,"country":"PL","newCustomer":false},{"id":"C","amount":50,"country":"XX","newCustomer":true}]}'

QUERY_RUN = """
$ curl -s -H 'Content-Type: application/json' -d "$BODY" localhost:8080/high-risk
[{"id":"A","amount":1500.0,"country":"PL","newCustomer":true,"score":70,"risk":"high"},
 {"id":"C","amount":50.0,"country":"XX","newCustomer":true,"score":80,"risk":"high"}]

$ curl -s ... -d "$BODY" localhost:8080/all-orders
[{"id":"B","amount":200.0,"country":"PL","newCustomer":false,"score":0,"risk":"low"},
 {"id":"C","amount":50.0,"country":"XX","newCustomer":true,"score":80,"risk":"high"},
 {"id":"A","amount":1500.0,"country":"PL","newCustomer":true,"score":70,"risk":"high"}]

$ curl -s ... -d "$BODY" localhost:8080/high-risk/first
{"id":"A","amount":1500.0,"country":"PL","newCustomer":true,"score":70,"risk":"high"}

$ curl -s ... -d '{"highScore":90,"orders":[...te same trzy...]}' localhost:8080/high-risk
[]
"""
QUERY_RUN_EN = QUERY_RUN.replace('te same trzy', 'the same three')

LOOP1 = """
rule "Large amount"
when
    $o: /orders[ amount > 1000, score < 100 ]     // nowy warunek na score
then
    modify($o) { setScore($o.getScore() + 40) };
end
"""
LOOP1_EN = LOOP1.replace('nowy warunek na score', 'new condition on score')

LOOP1_RUN = """
$ curl -s ... -d '{"orders":[{"id":"A","amount":1500,"country":"PL","newCustomer":true}]}' \\
    localhost:8080/all-orders
[{"id":"A","amount":1500.0,"country":"PL","newCustomer":true,"score":150,"risk":"high"}]
"""

LOOP2_RUN = """
# warunek: amount > 1000, score >= 0
$ curl -s -w ' %{http_code} %{time_total}\\n' ... localhost:8080/all-orders
[{"id":"A","amount":1500.0,"country":"PL","newCustomer":true,"score":-2147483586,"risk":"low"}] 200 25.962645
"""
LOOP2_RUN_EN = LOOP2_RUN.replace('# warunek', '# condition')

BPMN = """
<bpmn2:businessRuleTask id="rules" name="Score order"
    implementation="http://www.jboss.org/drools/rule"
    drools:ruleFlowGroup="unit:com.example.RiskUnit">
  <bpmn2:ioSpecification>
    <bpmn2:dataInput id="rules_in" name="orders" itemSubjectRef="_o"/>
    <bpmn2:inputSet><bpmn2:dataInputRefs>rules_in</bpmn2:dataInputRefs></bpmn2:inputSet>
    <bpmn2:outputSet/>
  </bpmn2:ioSpecification>
  <bpmn2:dataInputAssociation>
    <bpmn2:sourceRef>order</bpmn2:sourceRef>
    <bpmn2:targetRef>rules_in</bpmn2:targetRef>
  </bpmn2:dataInputAssociation>
</bpmn2:businessRuleTask>

<bpmn2:sequenceFlow id="high" sourceRef="g" targetRef="rev">
  <bpmn2:conditionExpression xsi:type="bpmn2:tFormalExpression" language="http://www.java.com/java">
    return "high".equals(order.getRisk());
  </bpmn2:conditionExpression>
</bpmn2:sequenceFlow>
"""

PROC_RUN = """
$ curl -s ... -d '{"order":{"id":"A","amount":1500,"country":"PL","newCustomer":true}}' localhost:8080/risk
{"id":"4d31db29-...","route":"review",
 "order":{"id":"A","amount":1500.0,"country":"PL","newCustomer":true,"score":70,"risk":"high"}}   # HTTP 201

$ curl -s ... -d '{"order":{"id":"B","amount":200,"country":"PL"}}' localhost:8080/risk
{"id":"5759e746-...","route":"accept",
 "order":{"id":"B","amount":200.0,"country":"PL","newCustomer":false,"score":0,"risk":"low"}}   # HTTP 201
"""

PROC_ERR = """
[ERROR] ... Error while elaborating process id = "risk", packageName = "com.example":
        Unknown variable 'order' for rule unit 'com.example.RiskUnit'
[ERROR] Caused by: org.drools.ruleunits.impl.UndefinedRuleUnitVariableException:
        Unknown variable 'order' for rule unit 'com.example.RiskUnit'
"""

JAVA = 'package com.example;\n\nimport jakarta.inject.Inject;\nimport jakarta.ws.rs.POST;\nimport jakarta.ws.rs.Path;\nimport java.util.Map;\nimport org.drools.ruleunits.api.RuleUnit;\nimport org.drools.ruleunits.api.RuleUnitInstance;\n\n@Path("/score")\npublic class ScoreResource {\n\n    @Inject\n    RuleUnit<RiskUnit> riskUnit;\n\n    @POST\n    public Map<String, Object> score(Order order) {\n        RiskUnit data = new RiskUnit();\n        data.getOrders().add(order);\n        try (RuleUnitInstance<RiskUnit> instance = riskUnit.createInstance(data)) {\n            int fired = instance.fire();\n            return Map.of("fired", fired, "order", order,\n                          "highRisk", instance.executeQuery("HighRisk").toList().size());\n        }\n    }\n}'

JAVA_RUN = """
$ curl -s ... -d '{"id":"A","amount":1500,"country":"XX","newCustomer":true}' localhost:8080/score
{"fired":4,"order":{"id":"A","amount":1500.0,"country":"XX","newCustomer":true,"score":120,"risk":"high"},"highRisk":1}

$ curl -s ... -d '{"id":"B","amount":20,"country":"PL"}' localhost:8080/score
{"fired":1,"order":{"id":"B","amount":20.0,"country":"PL","newCustomer":false,"score":0,"risk":"low"},"highRisk":0}
"""
