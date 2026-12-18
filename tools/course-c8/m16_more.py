import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


REQ_JAVA = """
public record TicketRequest(
    @NotBlank
    @TemplateProperty(label = "Title", group = "ticket", description = "Short summary of the problem")
    String title,

    @NotBlank @Pattern(regexp = "low|normal|high")
    @TemplateProperty(label = "Priority", group = "ticket", type = PropertyType.Dropdown,
        defaultValue = "normal",
        choices = {@DropdownPropertyChoice(label = "Low", value = "low"),
                   @DropdownPropertyChoice(label = "Normal", value = "normal"),
                   @DropdownPropertyChoice(label = "High", value = "high")})
    String priority,

    @NotBlank
    @TemplateProperty(label = "API token", group = "auth", defaultValue = "{{secrets.TICKET_TOKEN}}")
    String token) {}
"""

CONN_JAVA = """
@OutboundConnector(name = "Create ticket", inputVariables = {"title", "priority", "token"},
                   type = "io.example:create-ticket:1")
@ElementTemplate(id = "com.example.create-ticket", name = "Create ticket", version = 1,
    description = "Opens a ticket in the service desk",
    propertyGroups = {@PropertyGroup(id = "ticket", label = "Ticket"),
                      @PropertyGroup(id = "auth", label = "Authentication")},
    inputDataClass = TicketRequest.class)
public class CreateTicketConnector implements OutboundConnectorFunction {
    @Override
    public Object execute(OutboundConnectorContext context) {
        TicketRequest request = context.bindVariables(TicketRequest.class);
        if (request.title().contains("duplicate")) {
            throw new ConnectorException("DUPLICATE", "A ticket with this title already exists");
        }
        return Map.of("ticketId", "T-" + Math.abs(request.title().hashCode() % 10000));
    }
}
"""

POM_XML = """
<dependency>
  <groupId>io.camunda.connector</groupId>
  <artifactId>spring-boot-starter-camunda-connectors</artifactId>
  <version>8.10.12</version>
</dependency>
...
<plugin>
  <groupId>io.camunda.connector</groupId>
  <artifactId>element-template-generator-maven-plugin</artifactId>
  <version>8.10.12</version>
  <executions><execution><goals><goal>generate-templates</goal></goals></execution></executions>
  <configuration>
    <connectors>
      <connector><connectorClass>com.example.ticket.CreateTicketConnector</connectorClass></connector>
    </connectors>
  </configuration>
</plugin>
"""

GEN_OUT = """
mvn package  (31 s)  ->  element-templates/create-ticket.json (4918 bytes)

id       type      label              value / binding                                   constraints
-        Hidden    -                  io.example:create-ticket:1  (zeebe:taskDefinition) -
title    String    Title              zeebe:input title                                 notEmpty
priority Dropdown  Priority           normal, zeebe:input priority                      notEmpty, pattern low|normal|high
token    String    API token          {{secrets.TICKET_TOKEN}}, zeebe:input token       notEmpty
version  Hidden    Version            1  (zeebe:taskHeader elementTemplateVersion)
id       Hidden    ID                 com.example.create-ticket  (zeebe:taskHeader elementTemplateId)
resultVariable, resultExpression, errorExpression        (taskHeaders)
retryCount 3 (zeebe:taskDefinition retries), retryBackoff PT30S, jobTimeout
"""

RUN_OUT = """
Starting job worker: Create ticket with type io.example:create-ticket:1 on client 'default'

summary "Printer on floor 3 is broken", prio "normal"
  -> COMPLETED, ticketId "T-1313"; log: creating ticket ... with token tk-1...
  -> in Operate: token "{{secrets.TICKET_TOKEN}}"
summary "Printer on floor 3 is broken", prio "urgent"
  -> incident JOB_NO_RETRIES jakarta.validation.ValidationException: Found constraints violated while
     validating input: - Property: priority: Validation failed. Original message: must match
     "low|normal|high"         (job FAILED with 0 retries 44 ms after creation, one attempt)
summary "", prio "high"
  -> incident: - Property: title: Validation failed. Original message: must not be blank
summary "VPN duplicate", prio "high"
  errorExpression = if error.code = "DUPLICATE" then bpmnError("DUPLICATE", error.message) else null
  -> [('t','TERMINATED'), ('dup','COMPLETED'), ('e2','COMPLETED')]
"""

OAPI_YAML = """
openapi: 3.0.3
info: {title: CRM API, version: "2.1"}
servers: [{url: "https://crm.example.com/api"}]
components:
  securitySchemes:
    bearer: {type: http, scheme: bearer}
security: [{bearer: []}]
paths:
  /customers/{customerId}:
    get:
      operationId: getCustomer
      parameters:
        - {name: customerId, in: path, required: true, schema: {type: string}}
        - {name: includeHistory, in: query, required: false, schema: {type: boolean}}
  /customers/{customerId}/notes:
    post:
      operationId: addNote
      requestBody:
        content:
          application/json:
            schema: {type: object, required: [text],
                     properties: {text: {type: string}, pinned: {type: boolean}}}
"""

OAPI_JAVA = """
var gen = new OpenApiOutboundTemplateGenerator();          // io.camunda.connector:openapi-parser:8.10.12
var src = gen.prepareInput(List.of("crm-openapi.yaml"));
List<ElementTemplate> templates = gen.generate(src, null);
"""

OAPI_OUT = """
id "CRM-API", name "CRM API", version 21, type io.camunda:http-json:1 (REST connector)
groups: server, authentication, operation, parameters, requestBody, url, output, error, retries

baseUrl                       String    https://crm.example.com/api
authentication.token          String    Bearer token (notEmpty)
operationId                   Dropdown  getCustomer | addNote
getCustomer_path_customerId   String    value "string"   (notEmpty, shown when operationId = getCustomer)
getCustomer_query_includeHistory Dropdown
getCustomer_$path             Hidden    ="/customers/"+customerId
addNote_body_text             String    value "string"   (notEmpty, shown when operationId = addNote)
addNote_$body                 Hidden    ={text:text,pinned:pinned}
url                           Hidden    = baseUrl + operationPath
"""

PL = [
# 1
f"""
<h3>Sprawdzone: silnik nie widzi szablonu</h3>
<p>Szablon żyje tylko w modelerze. Gdy zostanie zastosowany, w XML zostaje zwykłe zadanie serwisowe z typem joba, mapowaniami i nagłówkami, a obok dwa atrybuty informacyjne: <code>zeebe:modelerTemplate</code> z identyfikatorem szablonu i <code>zeebe:modelerTemplateVersion</code> z jego wersją. Silnik ich nie interpretuje. Wdrożyłem proces z szablonem w wersji, której nigdy nie było, i przeszedł bez uwag; wykonanie zależy wyłącznie od typu joba i wartości mapowań.</p>
<table><thead><tr><th>Co ustawia szablon</th><th>Gdzie ląduje w XML</th><th>Kto tego używa</th></tr></thead><tbody>
<tr><td>typ joba (pole ukryte)</td><td><code>zeebe:taskDefinition type</code></td><td>silnik i worker</td></tr>
<tr><td>pola formularza</td><td><code>zeebe:input</code> albo <code>zeebe:taskHeader</code></td><td>worker lub konektor</td></tr>
<tr><td>ograniczenia pól (wymagane, wzorzec)</td><td>nigdzie</td><td>tylko modeler, przy edycji</td></tr>
<tr><td>identyfikator i wersja szablonu</td><td>atrybuty <code>zeebe:modelerTemplate*</code></td><td>tylko modeler</td></tr>
</tbody></table>
<p>Trzeci wiersz ma praktyczne skutki. Ograniczenie „pole wymagane” chroni przed pustym polem w modelerze, ale nie przed wartością z wyrażenia FEEL, która w działaniu okaże się pusta. Jeśli wartość musi być poprawna, sprawdzać ją trzeba po stronie workera albo konektora, jak w lekcji o własnym konektorze.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Szablon to nie kontrakt w czasie działania</b></div><p>Traktuj szablon jak wygodny formularz dla modelujących, a typ joba i nazwy zmiennych wejściowych jak właściwy kontrakt między modelem a kodem. To ich zmiana łamie działające procesy, nie zmiana szablonu.</p></aside>
""",
# 2
f"""
<h3>Szablon generowany z kodu</h3>
<p>Ręczne utrzymywanie szablonu obok kodu kończy się rozjazdem: ktoś dodaje pole w klasie, a zapomina o szablonie. Connector SDK ma do tego wtyczkę Maven, która generuje szablon z adnotacji przy każdym buildzie. Wersja szablonu jest wtedy częścią kodu, a nowa wersja pojawia się razem z nowym wydaniem konektora.</p>
{code('xml', POM_XML)}
<p>Wynik generatora dla konektora z następnej lekcji pokazuje, jak adnotacje przekładają się na pola:</p>
{code('text', GEN_OUT)}
<p>Generator przeniósł ograniczenia Bean Validation do szablonu: <code>@NotBlank</code> stało się <code>notEmpty</code>, a <code>@Pattern</code> wzorcem. Ta sama reguła działa więc dwa razy: w modelerze, gdy ktoś wypełnia pole, i w konektorze, gdy przychodzi wartość. Do szablonu doszły też standardowe pola każdego konektora: zmienna i wyrażenie wyniku, wyrażenie błędu, liczba ponowień (3) i odstęp (domyślnie PT30S).</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Wersja szablonu a wersja typu joba</b></div><p>Generator ustawia wersję szablonu z adnotacji <code>@ElementTemplate(version = …)</code>, a typ joba z <code>@OutboundConnector(type = …)</code>. To dwie osobne liczby. Nowe opcjonalne pole podnosi tylko wersję szablonu; zmiana nazwy pola wejściowego powinna podnieść też wersję w typie joba, żeby stare modele trafiały do starego kodu.</p></aside>
""",
# 3
f"""
<h3>Sprawdzone: własny konektor od kodu do incydentu</h3>
<p>Napisałem konektor „Create ticket” na Connector SDK 8.10.12 i uruchomiłem go jako osobną aplikację Spring Boot (<code>spring-boot-starter-camunda-connectors</code>), czyli własne środowisko konektorów z jednym konektorem. Dane wejściowe opisuje rekord z adnotacjami walidacji i szablonu:</p>
{code('java', REQ_JAVA)}
{code('java', CONN_JAVA)}
<p>Jedna rzecz nie wynika z opisu SDK wprost: konektor nie został wykryty, dopóki nie dodałem pliku <code>META-INF/services/io.camunda.connector.api.outbound.OutboundConnectorFunction</code> z nazwą klasy. Po tym aplikacja wystartowała w 3,9 s i zarejestrowała worker typu <code>io.example:create-ticket:1</code>.</p>
{code('text', RUN_OUT)}
<table><thead><tr><th>Sytuacja</th><th>Co zrobił SDK</th></tr></thead><tbody>
<tr><td>poprawne dane</td><td>rozwiązał sekret, wywołał <code>execute</code>, wynik przez wyrażenie wyniku</td></tr>
<tr><td>niedozwolona wartość lub puste pole</td><td>od razu incydent z nazwą pola i regułą, bez ponowień</td></tr>
<tr><td><code>ConnectorException</code> z kodem</td><td>kod dostępny w wyrażeniu błędu jako <code>error.code</code></td></tr>
</tbody></table>
<p>Najcenniejszy jest drugi wiersz. Błąd walidacji nie zmieni się przy ponowieniu, więc SDK nie marnuje prób: job dostał od razu zero ponowień, a komunikat incydentu mówi dokładnie, które pole i dlaczego. Kod konektora nie ma ani jednej linii sprawdzania danych, a token w Operate nadal widać tylko jako nazwę sekretu.</p>
""",
# 4
f"""
<h3>Sprawdzone: szablon wygenerowany z OpenAPI</h3>
<p>Generator z tej lekcji jest dostępny jako biblioteka <code>io.camunda.connector:openapi-parser</code>. Uruchomiłem go na małej specyfikacji CRM z dwiema operacjami: pobranie klienta i dodanie notatki.</p>
{code('yaml', OAPI_YAML)}
{code('java', OAPI_JAVA)}
{code('text', OAPI_OUT)}
<p>Wynik to jeden szablon na całe API, oparty na konektorze REST: lista wyboru operacji, a pod nią pola widoczne tylko dla wybranej operacji. Adres składa się z ukrytych wyrażeń FEEL, a uwierzytelnienie bearer wynika ze schematu bezpieczeństwa. To duża oszczędność pracy, ale przegląd po generacji okazał się potrzebny z trzech konkretnych powodów:</p>
<table><thead><tr><th>Co wygenerował</th><th>Dlaczego trzeba poprawić</th></tr></thead><tbody>
<tr><td>wartość domyślna <code>"string"</code> w polach wymaganych</td><td>pole nie jest puste, więc ograniczenie <code>notEmpty</code> przepuści model, który wyśle do API klienta o identyfikatorze „string”</td></tr>
<tr><td>wersja 21 z <code>info.version: "2.1"</code></td><td>wersja szablonu wynika z wersji API, a nie z historii szablonu; przy wersji 2.10 dostałby 210</td></tr>
<tr><td>etykiety z nazw parametrów („Customer id”, „Text”)</td><td>modelujący mówią „numer klienta” i „treść notatki”</td></tr>
</tbody></table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Puste pole zamiast przykładu</b></div><p>Po wygenerowaniu usuń wartości domyślne z pól wymaganych. Lepiej, żeby modeler pokazał błąd „pole wymagane”, niż żeby proces wysłał na produkcję wartość przykładową ze schematu.</p></aside>
""",
]

EN = [
# 1
f"""
<h3>Checked: the engine does not see the template</h3>
<p>A template lives only in the modeler. Once applied, the XML holds an ordinary service task with a job type, mappings and headers, plus two informational attributes: <code>zeebe:modelerTemplate</code> with the template id and <code>zeebe:modelerTemplateVersion</code> with its version. The engine does not interpret them. I deployed a process with a template version that never existed and it went through without comment; execution depends only on the job type and the mapping values.</p>
<table><thead><tr><th>What the template sets</th><th>Where it lands in XML</th><th>Who uses it</th></tr></thead><tbody>
<tr><td>job type (hidden field)</td><td><code>zeebe:taskDefinition type</code></td><td>engine and worker</td></tr>
<tr><td>form fields</td><td><code>zeebe:input</code> or <code>zeebe:taskHeader</code></td><td>worker or connector</td></tr>
<tr><td>field constraints (required, pattern)</td><td>nowhere</td><td>only the modeler, while editing</td></tr>
<tr><td>template id and version</td><td><code>zeebe:modelerTemplate*</code> attributes</td><td>only the modeler</td></tr>
</tbody></table>
<p>The third row has practical consequences. A "required field" constraint protects against an empty field in the modeler, but not against a FEEL expression value that turns out empty at runtime. If a value has to be valid, check it on the worker or connector side, as in the lesson on your own connector.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A template is not a runtime contract</b></div><p>Treat the template as a convenient form for modellers, and the job type and input variable names as the real contract between model and code. Changing those breaks running processes, not changing the template.</p></aside>
""",
# 2
f"""
<h3>A template generated from code</h3>
<p>Maintaining a template by hand next to the code ends in drift: someone adds a field to the class and forgets the template. The Connector SDK has a Maven plugin for this that generates the template from annotations on every build. The template version is then part of the code, and a new version appears together with a new connector release.</p>
{code('xml', POM_XML)}
<p>The generator's output for the connector from the next lesson shows how annotations map to fields:</p>
{code('text', GEN_OUT)}
<p>The generator carried the Bean Validation constraints into the template: <code>@NotBlank</code> became <code>notEmpty</code>, and <code>@Pattern</code> a pattern. The same rule therefore applies twice: in the modeler when someone fills in the field, and in the connector when the value arrives. The template also got the standard fields of every connector: result variable and expression, error expression, retries (3) and back-off (PT30S by default).</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Template version versus job type version</b></div><p>The generator sets the template version from the <code>@ElementTemplate(version = …)</code> annotation, and the job type from <code>@OutboundConnector(type = …)</code>. They are two separate numbers. A new optional field raises only the template version; renaming an input field should also raise the version in the job type, so that old models reach the old code.</p></aside>
""",
# 3
f"""
<h3>Checked: your own connector from code to incident</h3>
<p>I wrote a "Create ticket" connector on Connector SDK 8.10.12 and ran it as a separate Spring Boot application (<code>spring-boot-starter-camunda-connectors</code>), that is, a connector runtime of your own with a single connector. The input is described by a record with validation and template annotations:</p>
{code('java', REQ_JAVA)}
{code('java', CONN_JAVA)}
<p>One thing does not follow directly from the SDK description: the connector was not discovered until I added a file <code>META-INF/services/io.camunda.connector.api.outbound.OutboundConnectorFunction</code> with the class name. After that the application started in 3.9 s and registered a worker of type <code>io.example:create-ticket:1</code>.</p>
{code('text', RUN_OUT)}
<table><thead><tr><th>Situation</th><th>What the SDK did</th></tr></thead><tbody>
<tr><td>valid data</td><td>resolved the secret, called <code>execute</code>, result through the result expression</td></tr>
<tr><td>a disallowed value or an empty field</td><td>an incident straight away with the field name and rule, no retries</td></tr>
<tr><td><code>ConnectorException</code> with a code</td><td>the code available in the error expression as <code>error.code</code></td></tr>
</tbody></table>
<p>The second row is the most valuable. A validation error will not change on retry, so the SDK does not waste attempts: the job got zero retries straight away, and the incident message says exactly which field and why. The connector code has not a single line of data checking, and the token in Operate is still shown only as the secret's name.</p>
""",
# 4
f"""
<h3>Checked: a template generated from OpenAPI</h3>
<p>The generator from this lesson is available as the library <code>io.camunda.connector:openapi-parser</code>. I ran it on a small CRM specification with two operations: get a customer and add a note.</p>
{code('yaml', OAPI_YAML)}
{code('java', OAPI_JAVA)}
{code('text', OAPI_OUT)}
<p>The result is one template for the whole API, based on the REST connector: a dropdown of operations with fields shown only for the selected operation. The address is built from hidden FEEL expressions, and bearer authentication comes from the security scheme. It saves a lot of work, but a review after generation turned out to be necessary for three concrete reasons:</p>
<table><thead><tr><th>What it generated</th><th>Why it needs fixing</th></tr></thead><tbody>
<tr><td>a default value <code>"string"</code> in required fields</td><td>the field is not empty, so the <code>notEmpty</code> constraint lets through a model that sends the API a customer with the id "string"</td></tr>
<tr><td>version 21 from <code>info.version: "2.1"</code></td><td>the template version follows the API version, not the template's history; version 2.10 would give 210</td></tr>
<tr><td>labels from parameter names ("Customer id", "Text")</td><td>modellers say "customer number" and "note text"</td></tr>
</tbody></table>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>An empty field instead of an example</b></div><p>After generating, remove default values from required fields. It is better for the modeler to show a "required field" error than for the process to send the schema's sample value to production.</p></aside>
""",
]
