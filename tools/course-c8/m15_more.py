import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


RUN_SH = """
# connector runtime next to the local cluster (same network namespace)
docker run -d --name c8conn --network container:c8 --env-file conn.env \\
  camunda/connectors-bundle:8.10.11

# conn.env
SERVER_PORT=8085
CAMUNDA_CLIENT_MODE=self-managed
CAMUNDA_CLIENT_GRPCADDRESS=http://localhost:26500
CAMUNDA_CLIENT_RESTADDRESS=http://localhost:8080
CAMUNDA_CONNECTOR_SECRETPROVIDER_ENVIRONMENT_PREFIX=CONNECTORS_SECRET_
CONNECTORS_SECRET_CRM_TOKEN=s3cr3t-crm
"""

RUN_OUT = """
ready after 17 s, 47 x "Starting job worker", among them:
  Starting job worker: ... with type io.camunda:http-json:1
  Starting job worker: Slack Outbound with type io.camunda:slack:1
  Starting job worker: AWS SQS Outbound with type io.camunda:aws-sqs:1
"""

REST_XML = """
<bpmn:serviceTask id="t" name="Get customer"
                  zeebe:modelerTemplate="io.camunda.connectors.HttpJson.v2">
  <bpmn:extensionElements>
    <zeebe:taskDefinition type="io.camunda:http-json:1" retries="3" />
    <zeebe:ioMapping>
      <zeebe:input source="GET" target="method" />
      <zeebe:input source="=&quot;http://crm:9099/customers/&quot; + customerId" target="url" />
      <zeebe:input source="bearer" target="authentication.type" />
      <zeebe:input source="{{secrets.CRM_TOKEN}}" target="authentication.token" />
    </zeebe:ioMapping>
    <zeebe:taskHeaders>
      <zeebe:header key="resultExpression"
                    value="={customerId: response.body.id, tier: response.body.tier}" />
      <zeebe:header key="retryBackoff" value="PT2S" />
    </zeebe:taskHeaders>
  </bpmn:extensionElements>
</bpmn:serviceTask>
"""

VARS_OUT = """
# resultVariable "crm", no result expression
customerId      "C-2"                                            (process)
authentication  {"type":"bearer","token":"{{secrets.CRM_TOKEN}}"} (scope of the task)
url             "http://172.17.0.1:9099/customers/C-2"           (scope of the task)
method          "GET"                                            (scope of the task)
crm             {"status":200,"headers":{...},"body":{...}}  5436 characters  (process)

# result expression ={customerId: response.body.id, tier: response.body.tier}
tier            "gold"                                           (process)
"""

ERR_OUT = """
errorExpression = if response.status = 404 then bpmnError(...) else null
  -> 3 calls, incident JOB_NO_RETRIES "Not Found | Error variables: {error={type=...ConnectorException,
     code=404, variables={response={headers={...}, body={error=no such customer}}}, ..."

errorExpression = if error.code = 404 then ...            (number)  -> the same incident
errorExpression = if error.code = "404" then bpmnError("NOT_FOUND", "no customer " + customerId) ...
  -> incident: Parameter 'errorMessage' of function 'bpmnError' must be a String
     (evaluated "with variables [{error}, {response}, <ErrorExpressionJobContext>]")
errorExpression = if error.code = "404" then bpmnError("NOT_FOUND", "customer not found",
                    {crmMessage: error.variables.response.body.error}) else null
  -> [('t','TERMINATED'), ('nf','COMPLETED'), ('e2','COMPLETED')]
     crmMessage "no such customer" (process, through the output mapping of the boundary event)
"""

FAIL_OUT = """
503 from the CRM, retries 3, retryBackoff PT2S:
02:06:56 GET /customers/C-503
02:06:57 GET /customers/C-503
02:06:59 GET /customers/C-503
02:07:00 GET /customers/C-503
02:07:03 GET /customers/C-503
02:07:04 GET /customers/C-503
  -> incident JOB_NO_RETRIES "Service Unavailable | Error variables: {error={..., code=503, ...}}"

the CRM answers after 25 s, readTimeoutInSeconds 5:
02:07:08 GET /customers/C-SLOW
02:07:15 GET /customers/C-SLOW
02:07:22 GET /customers/C-SLOW
  -> incident JOB_NO_RETRIES "The request timed out. Please try increasing the read and
     connection timeouts. | Error variables: {error={code=408, ...}}"
"""

WH_XML = """
<bpmn:startEvent id="s" zeebe:modelerTemplate="io.camunda.connectors.webhook.WebhookConnector.v1">
  <bpmn:extensionElements>
    <zeebe:properties>
      <zeebe:property name="inbound.type" value="io.camunda:webhook:1" />
      <zeebe:property name="inbound.context" value="orders" />
      <zeebe:property name="inbound.method" value="post" />
      <zeebe:property name="inbound.shouldValidateHmac" value="enabled" />
      <zeebe:property name="inbound.hmacSecret" value="{{secrets.WEBHOOK_HMAC}}" />
      <zeebe:property name="inbound.hmacHeader" value="X-Signature" />
      <zeebe:property name="inbound.hmacAlgorithm" value="sha_256" />
      <zeebe:property name="activationCondition" value="=request.body.type = &quot;order.paid&quot;" />
      <zeebe:property name="resultExpression"
                      value="={orderId: request.body.orderId, total: request.body.total}" />
    </zeebe:properties>
  </bpmn:extensionElements>
</bpmn:startEvent>
"""

WH_OUT = """
B='{"type":"order.paid","orderId":"A-501","total":129.9}'
SIG=$(printf '%s' "$B" | openssl dgst -sha256 -hmac "$HMAC_KEY" | awk '{print $2}')

POST /inbound/orders-open (no HMAC)                 200  -> instance, orderId "A-501", total 129.9
same request again                                  200  -> a second instance
POST /inbound/orders without X-Signature            500  (log: Expected HMAC header X-Signature,
                                                          but was not present)
POST /inbound/orders with X-Signature: deadbeef     401  {"reason":"Reason: INVALID_SIGNATURE. ..."}
POST /inbound/orders with a correct signature       200  -> instance
correct signature, "type":"order.created"           422  {"consumeUnmatched":false}
POST /inbound/nothing                               404
"""

SECRET_OUT = """
token {{secrets.CRM_TOKEN}}       -> 200 from the CRM; in Operate: "token":"{{secrets.CRM_TOKEN}}"
token {{secrets.CRM_TOKN}}        -> incident JOB_NO_RETRIES "Secret with name 'CRM_TOKN' is not available"
token =camunda.secrets.CRM_TOKEN  -> incident SECRET_RESOLUTION_ERROR "Failed to resolve secret
                                     'CRM_TOKEN'. No secret store is configured. Configure a secret
                                     store, then resolve the incident to retry."
token s3cr3t-crm (typed in)       -> 200 from the CRM; in Operate: "token":"s3cr3t-crm"
"""

PL = [
# 1
f"""
<h3>Sprawdzone: środowisko konektorów obok lokalnego klastra</h3>
<p>Wszystkie przebiegi w tym module pochodzą z oficjalnego obrazu środowiska konektorów 8.10.11, uruchomionego obok lokalnego klastra 8.10.13. Wystarczy kilka zmiennych środowiskowych: adres klastra i sekrety z prefiksem.</p>
{code('bash', RUN_SH)}
{code('text', RUN_OUT)}
<p>Po 17 sekundach aplikacja zarejestrowała 47 workerów, po jednym na każdy wbudowany konektor wychodzący. To dobrze pokazuje, czym jest środowisko konektorów: zwykłą aplikacją z workerami, które odpytują klaster o joby swoich typów. Konektor REST to worker typu <code>io.camunda:http-json:1</code>, a konektor Slacka worker typu <code>io.camunda:slack:1</code>.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Konektor czyta model z secondary storage</b></div><p>Przy pierwszym jobie nowo wdrożonego procesu środowisko konektorów pobiera XML definicji przez REST API, czyli z secondary storage. Gdy secondary storage nie działa albo jeszcze nie ma definicji, w logu pojawiają się kolejne „Attempt 1/4 to fetch BPMN XML failed”, a konektor nie wywołuje systemu docelowego. Zobaczyłem to na klastrze, którego baza odczytu po restarcie była pusta: joby czekały, a CRM nie dostał ani jednego żądania.</p></aside>
""",
# 2
f"""
<h3>Sprawdzone: konektor REST bez linii kodu</h3>
<p>Jako system docelowy posłużył mały serwer w Pythonie udający CRM: zwraca klienta z długą historią zamówień, 404 dla <code>C-404</code>, 503 dla <code>C-503</code> i odpowiada po 25 sekundach dla <code>C-SLOW</code>. Zadanie wygląda w XML tak, jak opisuje to lekcja: typ joba, mapowania wejściowe z wartościami z modelera i nagłówki.</p>
{code('xml', REST_XML)}
{code('text', VARS_OUT)}
<p>Bez wyrażenia wyniku zmienna <code>crm</code> zawierała całą odpowiedź, z nagłówkami i 200 pozycjami historii: 5436 znaków na jedno wywołanie. Wyrażenie wyniku zostawiło w procesie jedną zmienną <code>tier</code>. Pola konfiguracji konektora (adres, metoda, uwierzytelnienie) trafiły do zakresu zadania, więc nie zaśmiecają procesu, ale widać je w Operate.</p>
<h3>Wyrażenie błędu: error, nie response</h3>
<p>Przy odpowiedzi innej niż 2xx sprawdziłem kilka wersji wyrażenia błędu. Wynik pokazuje szczegół, o który łatwo się potknąć:</p>
{code('text', ERR_OUT)}
<p>Przy błędzie HTTP w kontekście wyrażenia nie ma <code>response.status</code>: jest obiekt <code>error</code> z polem <code>code</code> jako tekstem (<code>"404"</code>) i odpowiedzią w <code>error.variables.response</code>. Porównanie z liczbą 404 nie pasuje, a konektor zwyczajnie ponawia i kończy incydentem. Drugi szczegół: wyrażenie błędu widzi tylko <code>error</code>, <code>response</code> i kontekst joba, nie zmienne procesu, więc <code>customerId</code> był tam pusty. Przykład z lekcji wyżej poprawiłem na podstawie tego przebiegu.</p>
<h3>Ponowienia i timeout</h3>
{code('text', FAIL_OUT)}
<p>Przy 503 serwer dostał sześć żądań przy trzech ponowieniach: każda próba joba to dwa wywołania w odstępie sekundy, a między próbami minął ustawiony odstęp 2 s. Przy wolnej odpowiedzi konektor przerwał czekanie po 5 sekundach z kodem 408, ale serwer i tak przetwarzał każde z trzech żądań do końca. Jeśli wywołanie zmienia stan w systemie docelowym, timeout po stronie konektora oznacza możliwe trzykrotne wykonanie, dokładnie jak przy własnym workerze z modułu 12.</p>
""",
# 3
f"""
<h3>Sprawdzone: webhook z podpisem HMAC i warunkiem aktywacji</h3>
<p>Wdrożyłem dwa procesy ze zdarzeniem startowym typu webhook: jeden otwarty, bez weryfikacji, drugi z podpisem HMAC, warunkiem aktywacji i wyrażeniem wyniku. Webhook jest dostępny w środowisku konektorów pod ścieżką <code>/inbound/&lt;context&gt;</code>.</p>
{code('xml', WH_XML)}
{code('text', WH_OUT)}
<table><thead><tr><th>Żądanie</th><th>Odpowiedź</th><th>Instancja</th></tr></thead><tbody>
<tr><td>bez nagłówka podpisu</td><td>500 (pusta treść)</td><td>nie</td></tr>
<tr><td>zły podpis</td><td>401 <code>INVALID_SIGNATURE</code></td><td>nie</td></tr>
<tr><td>dobry podpis, zdarzenie spełnia warunek</td><td>200</td><td>tak</td></tr>
<tr><td>dobry podpis, zdarzenie nie spełnia warunku</td><td>422</td><td>nie</td></tr>
<tr><td>to samo żądanie drugi raz</td><td>200</td><td>druga instancja</td></tr>
</tbody></table>
<p>Dwie rzeczy z tej tabeli warto przekazać zespołowi, który wysyła zdarzenia. Brak nagłówka daje 500, a nie 401, więc nadawca może uznać to za awarię po stronie Camundy i ponawiać bez końca. Ważniejsze: powtórzone żądanie tworzy kolejną instancję. Większość systemów ponawia webhooki po błędzie sieci, więc proces startowany webhookiem potrzebuje ochrony przed duplikatem, na przykład Business ID z unikalnością (moduł 6) wyliczonego z identyfikatora zdarzenia.</p>
""",
# 4
f"""
<h3>Sprawdzone: co trafia do Operate i co się dzieje bez sekretu</h3>
<p>Ten sam konektor REST uruchomiłem z czterema wariantami tokenu:</p>
{code('text', SECRET_OUT)}
<p>Zapis <code>{{{{secrets.CRM_TOKEN}}}}</code> zostaje w zmiennych jako tekst z nazwą sekretu, a wartość rozwiązuje środowisko konektorów dopiero w chwili wywołania. Token wpisany wprost w model działa tak samo, ale jego wartość widzi każdy, kto otworzy instancję w Operate, i każdy, kto zobaczy eksport modelu. Literówka w nazwie sekretu daje incydent z czytelnym komunikatem.</p>
<p>Zapis <code>camunda.secrets.CRM_TOKEN</code> działa inaczej: to wyrażenie liczone przez sam klaster, nie przez środowisko konektorów. Lokalny klaster bez skonfigurowanego magazynu sekretów odpowiedział incydentem <code>SECRET_RESOLUTION_ERROR</code>, mimo że środowisko konektorów miało sekret w zmiennej środowiskowej. Przed przejściem na nowy zapis trzeba więc skonfigurować magazyn sekretów w klastrze, a nie tylko w konektorach.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Szukaj sekretów w modelach</b></div><p>Proste wyszukiwanie w repozytorium modeli słów <code>token</code>, <code>password</code> i <code>apiKey</code> w atrybutach <code>source</code> i <code>value</code>, które nie zaczynają się od <code>{{{{secrets.</code>, wyłapuje większość sekretów wpisanych wprost. Warto dodać je jako krok w CI.</p></aside>
""",
# 5
f"""
<h3>Co pokazały przebiegi tego modułu</h3>
<p>Przebiegi z poprzednich lekcji dają konkretną listę kontrolną dla zadania z konektorem, zanim trafi na produkcję. Każdy punkt odpowiada zachowaniu, które naprawdę wystąpiło na klastrze.</p>
<table><thead><tr><th>Sprawdź</th><th>Bo w przebiegu</th></tr></thead><tbody>
<tr><td>wyrażenie wyniku wybiera tylko potrzebne pola</td><td>cała odpowiedź to 5436 znaków na wywołanie</td></tr>
<tr><td>wyrażenie błędu używa <code>error.code</code> jako tekstu</td><td><code>response.status</code> i liczba 404 nie zadziałały</td></tr>
<tr><td>wyrażenie błędu nie odwołuje się do zmiennych procesu</td><td><code>customerId</code> był pusty i wyrażenie się wysypało</td></tr>
<tr><td>timeout i ponowienia pasują do idempotencji API</td><td>trzy wywołania przy timeoucie, sześć przy 503</td></tr>
<tr><td>sekret przez nazwę, nie wartość</td><td>wpisany token widać w Operate</td></tr>
<tr><td>webhook ma podpis, warunek i ochronę przed duplikatem</td><td>powtórzone żądanie utworzyło drugą instancję</td></tr>
</tbody></table>
<p>Jeśli któregoś punktu nie da się spełnić samym konektorem, na przykład wywołanie wymaga klucza idempotencji liczonego z kilku zmiennych albo logiki ponowień zależnej od treści błędu, to sygnał, że lepszy będzie własny worker albo własny konektor z modułu 16.</p>
""",
]

EN = [
# 1
f"""
<h3>Checked: a connector runtime next to the local cluster</h3>
<p>All runs in this module come from the official connector runtime image 8.10.11, started next to a local 8.10.13 cluster. A few environment variables are enough: the cluster address and secrets with a prefix.</p>
{code('bash', RUN_SH)}
{code('text', RUN_OUT)}
<p>After 17 seconds the application had registered 47 workers, one for each built-in outbound connector. That shows well what the connector runtime is: an ordinary application with workers that poll the cluster for jobs of their types. The REST connector is a worker of type <code>io.camunda:http-json:1</code>, and the Slack connector a worker of type <code>io.camunda:slack:1</code>.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The connector reads the model from secondary storage</b></div><p>On the first job of a newly deployed process, the connector runtime fetches the definition XML through the REST API, that is from secondary storage. When secondary storage is down or does not have the definition yet, the log shows repeated "Attempt 1/4 to fetch BPMN XML failed", and the connector does not call the target system. I saw this on a cluster whose read store was empty after a restart: jobs waited and the CRM did not receive a single request.</p></aside>
""",
# 2
f"""
<h3>Checked: the REST connector without a line of code</h3>
<p>The target system was a small Python server pretending to be a CRM: it returns a customer with a long order history, 404 for <code>C-404</code>, 503 for <code>C-503</code>, and answers after 25 seconds for <code>C-SLOW</code>. The task looks in XML exactly as the lesson describes: a job type, input mappings with the values from the modeler, and headers.</p>
{code('xml', REST_XML)}
{code('text', VARS_OUT)}
<p>Without a result expression the variable <code>crm</code> held the whole response, with headers and 200 history entries: 5,436 characters per call. The result expression left a single variable <code>tier</code> in the process. The connector's configuration fields (address, method, authentication) went into the task scope, so they do not clutter the process, but they are visible in Operate.</p>
<h3>The error expression: error, not response</h3>
<p>For a non-2xx response I checked several versions of the error expression. The result shows a detail that is easy to trip over:</p>
{code('text', ERR_OUT)}
<p>On an HTTP error there is no <code>response.status</code> in the expression's context: there is an <code>error</code> object with a <code>code</code> field as text (<code>"404"</code>) and the response in <code>error.variables.response</code>. Comparing with the number 404 does not match, and the connector simply retries and ends with an incident. The second detail: the error expression sees only <code>error</code>, <code>response</code> and the job context, not process variables, so <code>customerId</code> was empty there. I corrected the example in the lesson above based on this run.</p>
<h3>Retries and timeout</h3>
{code('text', FAIL_OUT)}
<p>With a 503 the server received six requests for three retries: each job attempt is two calls a second apart, and the configured 2 s back-off passed between attempts. With a slow answer the connector stopped waiting after 5 seconds with code 408, but the server still processed each of the three requests to the end. If the call changes state in the target system, a timeout on the connector side means a possible triple execution, exactly as with your own worker in module 12.</p>
""",
# 3
f"""
<h3>Checked: a webhook with an HMAC signature and an activation condition</h3>
<p>I deployed two processes with a webhook start event: one open, without verification, the other with an HMAC signature, an activation condition and a result expression. The webhook is available in the connector runtime under the path <code>/inbound/&lt;context&gt;</code>.</p>
{code('xml', WH_XML)}
{code('text', WH_OUT)}
<table><thead><tr><th>Request</th><th>Response</th><th>Instance</th></tr></thead><tbody>
<tr><td>without the signature header</td><td>500 (empty body)</td><td>no</td></tr>
<tr><td>wrong signature</td><td>401 <code>INVALID_SIGNATURE</code></td><td>no</td></tr>
<tr><td>correct signature, the event meets the condition</td><td>200</td><td>yes</td></tr>
<tr><td>correct signature, the event does not meet the condition</td><td>422</td><td>no</td></tr>
<tr><td>the same request a second time</td><td>200</td><td>a second instance</td></tr>
</tbody></table>
<p>Two things from this table are worth passing on to the team that sends the events. A missing header gives 500, not 401, so the sender may take it for an outage on Camunda's side and retry forever. More importantly, a repeated request creates another instance. Most systems retry webhooks after a network error, so a process started by a webhook needs protection against duplicates, for example a Business ID with uniqueness (module 6) derived from the event id.</p>
""",
# 4
f"""
<h3>Checked: what reaches Operate and what happens without a secret</h3>
<p>I ran the same REST connector with four variants of the token:</p>
{code('text', SECRET_OUT)}
<p>The <code>{{{{secrets.CRM_TOKEN}}}}</code> notation stays in the variables as text with the secret's name, and the connector runtime resolves the value only at call time. A token typed directly into the model works just the same, but its value is visible to anyone who opens the instance in Operate and anyone who sees an export of the model. A typo in the secret's name gives an incident with a readable message.</p>
<p>The <code>camunda.secrets.CRM_TOKEN</code> notation works differently: it is an expression evaluated by the cluster itself, not by the connector runtime. The local cluster without a configured secret store answered with a <code>SECRET_RESOLUTION_ERROR</code> incident, even though the connector runtime had the secret in an environment variable. Before switching to the new notation you therefore have to configure a secret store in the cluster, not only in the connectors.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Look for secrets in models</b></div><p>A simple search of the model repository for the words <code>token</code>, <code>password</code> and <code>apiKey</code> in <code>source</code> and <code>value</code> attributes that do not start with <code>{{{{secrets.</code> catches most secrets typed in directly. It is worth adding as a CI step.</p></aside>
""",
# 5
f"""
<h3>What the runs in this module showed</h3>
<p>The runs from the previous lessons give a concrete checklist for a task with a connector before it reaches production. Each item corresponds to behaviour that actually occurred on the cluster.</p>
<table><thead><tr><th>Check</th><th>Because in the run</th></tr></thead><tbody>
<tr><td>the result expression picks only the fields you need</td><td>the whole response was 5,436 characters per call</td></tr>
<tr><td>the error expression uses <code>error.code</code> as text</td><td><code>response.status</code> and the number 404 did not work</td></tr>
<tr><td>the error expression does not refer to process variables</td><td><code>customerId</code> was empty and the expression failed</td></tr>
<tr><td>timeout and retries fit the API's idempotency</td><td>three calls on a timeout, six on a 503</td></tr>
<tr><td>secrets by name, not by value</td><td>a typed-in token is visible in Operate</td></tr>
<tr><td>the webhook has a signature, a condition and duplicate protection</td><td>a repeated request created a second instance</td></tr>
</tbody></table>
<p>If an item cannot be met with the connector alone, for example the call needs an idempotency key computed from several variables, or retry logic that depends on the error's content, that is a sign that your own worker or your own connector from module 16 will be the better choice.</p>
""",
]
