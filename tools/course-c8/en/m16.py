M = dict(
n=16, t="Custom connectors and element templates", short="Custom connectors", track="People, decisions and integrations",
intro="How a platform team standardises integrations: element templates in JSON, how they are versioned and distributed, a custom outbound connector with the Connector SDK, and templates generated from OpenAPI.",
lessons=[
("Element templates", r"""
<p>An <strong>element template</strong> is a JSON file that tells the modeler how to configure a BPMN element: which job type to set, which fields to show, which are required and which values to hide. Applied to a task, it replaces the general properties panel with a small form designed for one purpose.</p>
<pre><code class="language-json">{
  "$schema": "https://unpkg.com/@camunda/zeebe-element-templates-json-schema/resources/schema.json",
  "name": "Charge card",
  "id": "com.example.payments.charge-card",
  "version": 1,
  "appliesTo": ["bpmn:Task"],
  "elementType": { "value": "bpmn:ServiceTask" },
  "properties": [
    { "type": "Hidden", "value": "charge-card",
      "binding": { "type": "zeebe:taskDefinition", "property": "type" } },
    { "label": "Order number", "type": "String", "feel": "optional",
      "constraints": { "notEmpty": true },
      "binding": { "type": "zeebe:input", "name": "orderId" } }
  ]
}
</code></pre>
<p>The person modelling sees a "Charge card" step with one field. They do not need to know the job type or the variable names, and a mistake in the job type is impossible, because it is hidden in the template.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Templates as a service catalogue</b></div><p>A set of templates for the company's shared services (payments, customers, documents) is the simplest "integration catalogue". The modeller picks a step from the list, and the platform team can be sure every process calls the service the same way.</p></aside>
"""),
("Versioning and distributing templates", r"""
<p>Templates have <strong>versions</strong>. When a template changes, models that use an older version keep it until someone updates them in the modeler. This protects running processes from unexpected changes, but it means the platform team has to announce new versions and make sure the old ones can still be executed.</p>
<table>
<thead><tr><th>Tool</th><th>How to deliver templates</th></tr></thead>
<tbody>
<tr><td>Desktop Modeler</td><td>a folder of JSON files, ideally synchronised with a repository</td></tr>
<tr><td>Camunda Hub</td><td>publishing in a workspace or sharing through the catalog</td></tr>
</tbody>
</table>
<p>A change that keeps compatibility is, for example, a new optional field or a better description. A breaking change is a change of job type, the removal of a field, or renaming an input variable. With a breaking change, the worker has to support both versions as long as instances with the older one exist.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The template version in the job type</b></div><p>A good practice is to put the version number in the job type, for example <code>io.example:create-ticket:1</code>. A new, incompatible version gets <code>:2</code> and can run alongside the old one, and removing the old worker becomes a deliberate decision once no instances need it any more.</p></aside>
"""),
("A custom outbound connector", r"""
<p>When a call is too complex for the REST connector but should be used in many processes like a connector, you write a <strong>custom connector</strong> with the Connector SDK. It is a small Java class:</p>
<pre><code class="language-java">@OutboundConnector(
    name = "Create ticket",
    inputVariables = {"title", "priority"},
    type = "io.example:create-ticket:1")
public class CreateTicketConnector implements OutboundConnectorFunction {

    private final TicketClient tickets = new TicketClient();

    @Override
    public Object execute(OutboundConnectorContext context) {
        TicketRequest request = context.bindVariables(TicketRequest.class);
        String ticketId = tickets.create(request.title(), request.priority());
        return Map.of("ticketId", ticketId);
    }
}
</code></pre>
<p>The SDK binds the input fields to a record, validates them, resolves secrets and turns the result into variables. The class only deals with the call. On top of that comes an element template that describes the fields and the job type.</p>
<p>The connector runs in the connectors runtime: in Self-Managed you add it as an extra library to the image, or run your own runtime with the connectors you choose. You can also run it as a separate application, because at heart it is a worker with extras.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>The counterpart</b></div><p>In C7 a similar effect came from a pair: an element template for Camunda Modeler and a <code>JavaDelegate</code> in a library shared by applications. The difference is that a C8 connector runs outside the business application and can be used by processes of many teams without shared dependencies.</p></aside>
"""),
("Templates from OpenAPI and other generators", r"""
<p>For services that have an OpenAPI specification, you do not need to write templates by hand. Camunda provides a generator that creates element templates based on the REST connector from the API description: each API operation becomes a choice in the template, and its parameters become form fields.</p>
<ol>
<li>Take the service's OpenAPI specification.</li>
<li>Generate the templates, choosing the operations that should be available in models.</li>
<li>Add field descriptions in business language and hide technical parameters.</li>
<li>Publish the templates in Hub or in Desktop Modeler's template repository.</li>
</ol>
<p>The generator gives you a quick start, but a generated template mirrors the structure of the API, not the language of the process. The best integration catalogues come about when, after generating, someone reviews the fields and names them the way the modellers talk about them.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A template for your own worker</b></div><p>A template does not have to be tied to a connector. A template with a hidden job type and a few fields works very well for ordinary workers in your service: the modeller gets a form, and you get the certainty that the job type and the variables match.</p></aside>
"""),
],
quiz=[
("What does a hidden job type field in an element template give you?", ["Encryption of the type", "The modeller cannot get the job type wrong", "Faster execution", "Automatic deployment of the worker"], 1, "The job type is set by the template and not visible in the form."),
("What happens to models after a new template version is released?", ["They update automatically", "They keep the older version until someone updates them", "They can no longer be deployed", "They are deleted"], 1, "Versioning protects running processes from unexpected changes."),
("Which template change is breaking?", ["A better field description", "A new optional field", "A change of the job type", "A change of the icon"], 2, "A job type change requires a worker that supports both versions."),
("What is a custom outbound connector in the Connector SDK?", ["A BPMN file", "A class implementing OutboundConnectorFunction with the @OutboundConnector annotation", "A form in Tasklist", "A FEEL script"], 1, "The SDK handles variable binding and secrets; the class only makes the call."),
("What is generated from an OpenAPI specification?", ["Java workers", "Element templates based on the REST connector", "BPMN models", "CPT tests"], 1, "Each API operation becomes a choice in the template."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'm16_more.py'))
M['lessons'] = [(t, h + _X['EN'][i]) for i, (t, h) in enumerate(M['lessons'])]
