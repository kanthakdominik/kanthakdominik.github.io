import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


WHERE = """
<sequenceFlow id="big" sourceRef="check" targetRef="approve">
  <conditionExpression xsi:type="tFormalExpression">${amount > 1000}</conditionExpression>
</sequenceFlow>

<userTask id="approve" flowable:assignee="${initiator}"
          flowable:candidateGroups="${region}-managers"/>

<serviceTask id="price" flowable:expression="${pricing.price(amount)}"
             flowable:resultVariable="price"/>
"""

FUNCS = """
${variables:get(amount)}                       <!-- 120 -->
${variables:getOrDefault(discount, 0)}          <!-- 0 when discount does not exist -->
${variables:exists(discount)}                   <!-- false -->
${variables:greaterThan(amount, 100)}           <!-- true; short form: variables:gt -->
${variables:contains(tags, 'vip')}              <!-- for a collection or a JSON array -->
${vars:get(amount)}                             <!-- vars: is a shorter prefix -->
"""

LAMBDA = """
public record Order(String id, int amount, String status)
        implements Serializable {}
"""

LAMBDA_EXPR = """
${orders.stream().filter(o -> o.amount() > 100).count()}              <!-- 2 -->
${orders.stream().filter(o -> o.amount > 100).map(o -> o.id).toList()} <!-- [B, C] -->
${orders.stream().mapToInt(o -> o.amount()).sum()}                    <!-- 500 -->
${order.amount}  ${order.amount()}                                    <!-- both: 50 -->
"""

SCOPE = """
// in a delegate running inside the sub-process
execution.setVariable("status", "CHECKED");        // goes up to where "status" lives,
                                                   // or to the process instance
execution.setVariableLocal("attempt", 1);          // stays on this execution
execution.setTransientVariable("raw", response);   // not stored at all
"""

JSON = """
ObjectNode customer = jsonMapper.createObjectNode()   // tools.jackson.databind
        .put("name", "Anna")
        .put("vip", true);
runtimeService.setVariable(processInstanceId, "customer", customer);
"""
