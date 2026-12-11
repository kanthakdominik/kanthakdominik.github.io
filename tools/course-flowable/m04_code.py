import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


SVC_XML = """
<serviceTask id="checkStock"
             flowable:class="com.example.orders.CheckStock"/>

<serviceTask id="price"
             flowable:expression="${pricing.price(amount)}"
             flowable:resultVariable="price"/>

<serviceTask id="notify"
             flowable:delegateExpression="${notifier}"/>
"""

SVC_JAVA = """
public class CheckStock implements JavaDelegate {
    @Override
    public void execute(DelegateExecution execution) {
        String sku = (String) execution.getVariable("sku");
        execution.setVariable("inStock", !"OUT-1".equals(sku));
    }
}

@Component("pricing")
public class Pricing {
    public int price(int amount) { return amount * 2; }
}

@Component("notifier")
public class Notifier implements JavaDelegate {
    @Override
    public void execute(DelegateExecution execution) {
        execution.setVariable("notified", true);
    }
}
"""

FIELD_XML = """
<serviceTask id="sendReminder" flowable:class="com.example.orders.SendReminder">
  <extensionElements>
    <flowable:field name="channel" stringValue="email"/>
    <flowable:field name="recipient" expression="${customer.email}"/>
  </extensionElements>
</serviceTask>
"""

FIELD_JAVA = """
public class SendReminder implements JavaDelegate {

    private Expression channel;     // set once, shared by all instances
    private Expression recipient;

    @Override
    public void execute(DelegateExecution execution) {
        String ch = (String) channel.getValue(execution);
        String to = (String) recipient.getValue(execution);
        // ... send the reminder
    }
}
"""

HTTP_XML = """
<serviceTask id="http" flowable:type="http">
  <extensionElements>
    <flowable:field name="requestMethod" stringValue="GET"/>
    <flowable:field name="requestUrl" expression="${stockUrl}/stock/${sku}"/>
    <flowable:field name="responseVariableName" stringValue="stockResponse"/>
    <flowable:field name="saveResponseParameters" stringValue="true"/>
    <flowable:field name="saveResponseVariableAsJson" stringValue="true"/>
  </extensionElements>
</serviceTask>
"""

HTTP_DEP = """
<dependency>
  <groupId>org.flowable</groupId>
  <artifactId>flowable-http</artifactId>
  <version>8.0.0</version>
</dependency>
"""

SCRIPT_XML = """
<scriptTask id="label" scriptFormat="groovy">
  <script>execution.setVariable("label", "ORDER-" + sku.toUpperCase())</script>
</scriptTask>

<serviceTask id="shell" flowable:type="shell">
  <extensionElements>
    <flowable:field name="command" stringValue="echo"/>
    <flowable:field name="arg1" expression="${sku}"/>
    <flowable:field name="wait" stringValue="true"/>
    <flowable:field name="outputVariable" stringValue="shellOut"/>
  </extensionElements>
</serviceTask>

<serviceTask id="mail" flowable:type="mail">
  <extensionElements>
    <flowable:field name="to" expression="${customer.email}"/>
    <flowable:field name="subject" stringValue="Your order"/>
    <flowable:field name="text" expression="Order ${label} has been accepted."/>
  </extensionElements>
</serviceTask>
"""
