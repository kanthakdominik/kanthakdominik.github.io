import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


ADHOC_XML = """
<bpmn:adHocSubProcess id="Checks">
  <bpmn:extensionElements>
    <zeebe:adHoc activeElementsCollection="=toRun"/>
  </bpmn:extensionElements>
  <bpmn:scriptTask id="A">...</bpmn:scriptTask>
  <bpmn:serviceTask id="B">...</bpmn:serviceTask>   <!-- job type m17-b -->
  <bpmn:scriptTask id="C">...</bpmn:scriptTask>     <!-- sets done = true -->
  <bpmn:completionCondition>=done = true</bpmn:completionCondition>
</bpmn:adHocSubProcess>
"""

ADHOC_OUT = """
toRun = ["A","B"]  ->  A COMPLETED, B ACTIVE, Checks ACTIVE
toRun = []         ->  Checks ACTIVE (waits)
toRun = ["X"]      ->  incident EXTRACT_VALUE_ERROR: ... the given elements [X] do not exist.

POST /v2/element-instances/ad-hoc-activities/{key}/activation {"elements":[{"elementId":"C"}]}
  -> 204; C sets done = true -> B TERMINATED, Checks COMPLETED
POST ... {"elements":[{"elementId":"Nope"}]}  -> 404 NOT_FOUND
"""

TOOLS_JSON = """
{"type": "function", "function": {
  "name": "RefundPreview",
  "description": "Liczy podgląd zwrotu dla kwoty.",
  "parameters": {"type": "object",
    "properties": {
      "orderId": {"type": "string", "description": "Numer zamówienia"},
      "amount":  {"type": "number", "description": "Kwota w złotych"}},
    "required": ["orderId", "amount"]}}}
"""

MSGS_JSON = """
{"role": "system",    "content": "Jesteś agentem obsługi reklamacji sklepu. Używaj narzędzi."}
{"role": "user",      "content": [{"type": "text", "text": "Klient pyta o zamówienie A-17"}]}
{"role": "assistant", "tool_calls": [{"id": "call_2", "type": "function",
   "function": {"name": "GetOrder", "arguments": "{\\"orderId\\":\\"A-17\\"}"}}]}
{"role": "tool",      "tool_call_id": "call_2",
   "content": "{\\"orderId\\":\\"A-17\\",\\"status\\":\\"delayed\\",\\"amount\\":450}"}
"""

VARS_OUT = """
toolCall        {"_meta":{"id":"call_2","name":"GetOrder"},"orderId":"A-17"}   (tool scope)
toolCallResult  {"orderId":"A-17","status":"delayed","amount":450}            (tool scope)
toolCallResults [{"id":"call_2","name":"GetOrder","content":{...},"completedAt":"2026-12-18T02:20:03.196Z[GMT]"}]
agent.responseText  "Gotowe. Ostatni wynik narzędzia: {...}"
agent.context.metrics {"modelCalls":2,"tokenUsage":{"inputTokenCount":260,"outputTokenCount":40},"toolCalls":1}
"""

LIMIT_XML = """
<zeebe:header key="errorExpression"
  value='=if error.code = "MAXIMUM_NUMBER_OF_MODEL_CALLS_REACHED"
          then bpmnError("AGENT_LIMIT", error.message) else null'/>
...
<bpmn:boundaryEvent id="lim" attachedToRef="Agent">
  <bpmn:errorEventDefinition errorRef="E1"/>   <!-- errorCode AGENT_LIMIT -> user task Manual -->
</bpmn:boundaryEvent>
"""

AGENTS_OUT = """
POST /v2/agent-instances/search
m17-agent  ...804  COMPLETED     modelCalls 2   toolCalls 2
m17-agent  ...715  THINKING      modelCalls 0   toolCalls 0    <- model unreachable, incident
m17-agent  ...851  TOOL_CALLING  modelCalls 10  toolCalls 10   <- call limit, incident
m17-agent  ...869  TOOL_CALLING  modelCalls 1   toolCalls 1    <- unknown tool, no incident
m17-limit  ...422  TOOL_CALLING  modelCalls 3   toolCalls 3    <- ended by error boundary

POST /v2/agent-instances/{key}/history/search
CONFIGURATION  model stub-model, provider openai/completions/custom, limits {maxModelCalls: 10, ...}
USER           "Klient pyta o zamówienie A-17"
ASSISTANT      toolCalls [GetOrder {orderId: A-17}]   metrics {inputTokens: 120, outputTokens: 20, durationMs: 146}
TOOL_RESULT    {orderId: A-17, status: delayed, amount: 450}
ASSISTANT      "Gotowe. ..."                          metrics {inputTokens: 140, outputTokens: 20, durationMs: 39}
"""

MCP_START_XML = """
<bpmn:startEvent id="s">
  <bpmn:extensionElements><zeebe:properties>
    <zeebe:property name="io.camunda.tool:name" value="requestRefund"/>
    <zeebe:property name="io.camunda.tool:purpose" value="Zakłada wniosek o zwrot płatności za zamówienie."/>
    <zeebe:property name="io.camunda.tool:inputs" value="orderId (tekst), amount (liczba w zł)"/>
    <zeebe:property name="io.camunda.tool:when_to_use" value="Gdy klient prosi o zwrot."/>
  </zeebe:properties></bpmn:extensionElements>
  <bpmn:messageEventDefinition messageRef="m1"/>
</bpmn:startEvent>
"""

MCP_OUT = """
/mcp/cluster    "Camunda 8 Orchestration API MCP Server" 8.10.13, 18 tools:
  getClusterStatus, getTopology, searchIncidents, resolveIncident, createProcessInstance,
  searchProcessInstances, searchUserTasks, assignUserTask, completeUserTask, searchVariables, ...
/mcp/processes  "Camunda 8 Orchestration API Processes MCP Server", tools:
  requestRefund_2251799813685374, searchIncidents, getProcessInstance, searchVariables

tools/call requestRefund_2251799813685374 {"orderId":"A-17","amount":450}
  -> {"processInstanceKey": 2251799813685423}
(new version deployed)
tools/list -> requestRefund_2251799813685435, ...
tools/call requestRefund_2251799813685374
  -> error -32602 "Tool requestRefund_2251799813685374 has been removed. Please refresh the tool list."
"""

PL = [
# 1
f"""
<h3>Podproces ad hoc bez żadnej AI</h3>
<p>Zanim dołożymy model językowy, warto zobaczyć sam mechanizm, na którym stoi agent. Podproces ad hoc to kontener, w którym elementy nie są połączone przepływami, a o tym, które z nich ruszą, decyduje ktoś z zewnątrz. Tym kimś może być wyrażenie FEEL, wywołanie REST API, człowiek w aplikacji albo agent AI. Zbudowałem na lokalnym klastrze 8.10 podproces z trzema elementami i bez żadnego konektora.</p>
{code("xml", ADHOC_XML)}
<p>Atrybut <code>activeElementsCollection</code> wskazuje listę id elementów do uruchomienia przy wejściu do podprocesu. Pozostałe można włączyć później przez API. Wyniki trzech uruchomień i dwóch aktywacji wyglądały tak:</p>
{code("text", ADHOC_OUT)}
<table>
<thead><tr><th>Obserwacja</th><th>Co z niej wynika</th></tr></thead>
<tbody>
<tr><td>Pusta lista nie kończy podprocesu</td><td>Podproces czeka na aktywację z zewnątrz. Bez warunku zakończenia i bez nikogo, kto aktywuje elementy, instancja wisi bez incydentu.</td></tr>
<tr><td>Nieznane id w liście daje incydent, w API 404</td><td>Silnik sprawdza nazwy elementów. Zapamiętaj to, bo w lekcji 3 zobaczysz, że agent zachowuje się inaczej.</td></tr>
<tr><td>Spełniony warunek kończy biegnące elementy</td><td>Zadanie B miało aktywny job, a mimo to zostało przerwane (TERMINATED), gdy C ustawiło <code>done</code>. Worker B dostałby 404 przy zakończeniu.</td></tr>
</tbody>
</table>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Ad hoc przydaje się także bez agenta</b></div><p>Lista kontrolna, w której pracownik sam wybiera kroki, albo zestaw weryfikacji wybieranych regułą DMN, to dobre zastosowania podprocesu ad hoc bez modelu językowego. Agent jest tylko jednym z możliwych „decydentów”.</p></aside>
""",
# 2
f"""
<h3>Pętla agenta na żywym klastrze</h3>
<p>Żeby pokazać dokładnie, co przechodzi między Camundą a modelem, postawiłem obok klastra prosty serwer zgodny z API OpenAI Chat Completions, który odpowiada według scenariusza: najpierw prosi o narzędzie, a po wyniku zwraca tekst. Konektor AI Agent (connectors-bundle 8.10.11) traktuje go jak każdego dostawcę ustawionego jako <code>openai</code> z własnym adresem. Dzięki temu każde żądanie da się zapisać i powtórzyć, czego z prawdziwym modelem nie da się zagwarantować. Agent miał cztery narzędzia: trzy zadania skryptowe i jedno zadanie użytkownika.</p>
<p>Pierwsze żądanie do modelu zawierało prompt systemowy, prompt użytkownika i definicje narzędzi. Tak wyglądała definicja wygenerowana z dokumentacji elementu i dwóch wywołań <code>fromAi()</code>:</p>
{code("json", TOOLS_JSON)}
<p>Dwie rzeczy nie są oczywiste. Każdy parametr z <code>fromAi()</code> trafia na listę <code>required</code>, a parametr bez podanego typu dostaje typ <code>string</code>. Konektor zawsze wysyłał <code>"stream": true</code>, więc serwer musi umieć odpowiadać strumieniem; zwykła odpowiedź JSON kończyła się błędem „Final chat completion chunk(s) not yet received”. Po wykonaniu narzędzia drugie żądanie niosło całą dotychczasową rozmowę:</p>
{code("json", MSGS_JSON)}
<p>Po stronie procesu każde narzędzie działało w swoim zakresie, a agent zebrał wyniki w kolekcji:</p>
{code("text", VARS_OUT)}
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>fromAi nie sprawdza typu</b></div><p>W scenariuszu, w którym model podał <code>"amount": "dużo"</code> dla parametru typu number, narzędzie wykonało się bez błędu: <code>amount</code> było null, wynik <code>refund</code> też null, a agent zakończył pracę na podstawie pustego wyniku. Typ w <code>fromAi()</code> to podpowiedź dla modelu, nie walidacja. Narzędzie, które coś zmienia, powinno samo sprawdzić wejście i zwrócić modelowi czytelny błąd.</p></aside>
<p>Gdy model w jednej odpowiedzi poprosił o dwa narzędzia naraz, oba wykonały się równolegle, a w logu konektora pojawił się jeden komunikat NOT_FOUND przy kończeniu joba. To nieszkodliwy wyścig: dwa narzędzia skończyły się prawie jednocześnie, a job agenta zakończył się tylko raz.</p>
""",
# 3
f"""
<h3>Limity, awarie i błędy modelu w praktyce</h3>
<p>Prawdziwy model czasem się zapętla, czasem wymyśla narzędzie, a czasem po prostu nie odpowiada. Każdy z tych przypadków zasymulowałem scenariuszem serwera modelu i sprawdziłem, co robi silnik.</p>
<table>
<thead><tr><th>Scenariusz</th><th>Co się stało</th><th>Stan instancji</th></tr></thead>
<tbody>
<tr><td>Model za każdym razem prosi o narzędzie, limit 10</td><td>10 wywołań modelu i 10 wykonań narzędzia, potem błąd <code>MAXIMUM_NUMBER_OF_MODEL_CALLS_REACHED</code></td><td>incydent na agencie</td></tr>
<tr><td>Serwer modelu nie działa</td><td>3 próby co sekundę (retries 3, retryBackoff PT1S), potem <code>FAILED_MODEL_CALL</code> „Failed to connect”</td><td>incydent na agencie</td></tr>
<tr><td>Model prosi o narzędzie, którego nie ma</td><td>brak błędu; job agenta wrócił po około 5,5 minuty i model został zapytany od nowa, z tym samym skutkiem</td><td>aktywna bez incydentu, w kółko</td></tr>
<tr><td>Timer brzegowy PT5S, agent czeka na człowieka</td><td>agent i zadanie użytkownika przerwane, proces poszedł ścieżką timera</td><td>zakończona</td></tr>
<tr><td>Format JSON ze schematem</td><td>schemat wysłany jako <code>response_format</code> ze <code>strict: true</code>; odpowiedź z dodatkowym polem i tak trafiła do <code>agent.responseJson</code></td><td>zakończona</td></tr>
</tbody>
</table>
<p>Najgroźniejszy jest trzeci wiersz. Podproces ad hoc bez agenta od razu zgłaszał incydent przy nieznanym elemencie, a agent w tej samej sytuacji po cichu ponawia całą pracę co kilka minut, płacąc za każde wywołanie modelu. Jedyną ochroną jest timer brzegowy na agencie. Limit wywołań warto z kolei zamienić w zwykły błąd BPMN, żeby proces mógł przekazać sprawę człowiekowi zamiast stawać na incydencie:</p>
{code("xml", LIMIT_XML)}
<p>Przy limicie 3 agent wykonał trzy wywołania i trzy narzędzia, a czwarta próba zakończyła się błędem przechwyconym przez zdarzenie brzegowe i zadaniem <code>Manual</code> dla człowieka. Nie było incydentu ani zmarnowanych ponowień.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Schemat JSON to prośba</b></div><p>Tryb strict zależy od dostawcy: jedni go egzekwują, inni traktują jako wskazówkę, a starsze modele w ogóle go nie znają. Konektor nie sprawdza odpowiedzi względem schematu, więc dalsza część procesu powinna założyć, że pola mogą brakować albo mieć zły typ.</p></aside>
""",
# 4
f"""
<h3>Co widać w API agentów i w MCP</h3>
<p>Wersja 8.10 ma osobne zasoby REST dla agentów: <code>/v2/agent-definitions</code> i <code>/v2/agent-instances</code>. Po moich eksperymentach wyszukiwanie wyglądało tak:</p>
{code("text", AGENTS_OUT)}
<p>Historia zawiera każdą wiadomość z rozmowy, zużycie tokenów i czas każdego wywołania modelu oraz token dzierżawy joba (mechanizm <code>withLease</code> z modułu 10). Status nie zawsze jest jednak stanem końcowym. Agent z niedziałającym modelem został w stanie THINKING, a agent przerwany zdarzeniem brzegowym błędu w stanie TOOL_CALLING. Do alertów lepiej więc brać incydenty i stan instancji procesu, a status agenta traktować jako opis ostatniego kroku.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Klucz API w zmiennej</b></div><p>Wejścia agenta, w tym klucz dostępu do modelu, są zmiennymi lokalnymi podprocesu i widać je w Operate. W przykładzie stał tam jawny tekst <code>DUMMY</code>. Na produkcji klucz musi pochodzić z sekretu (<code>{{{{secrets.OPENAI_KEY}}}}</code>), tak jak w module 15.</p></aside>
<p>Serwer MCP klastra włącza właściwość <code>camunda.mcp.enabled</code> (zmienna <code>CAMUNDA_MCP_ENABLED=true</code>). Udostępnia dwa adresy: <code>/mcp/cluster</code> z narzędziami do obsługi klastra i <code>/mcp/processes</code> z procesami jako narzędziami. Proces staje się narzędziem, gdy ma startowe zdarzenie komunikatu z właściwościami <code>io.camunda.tool:*</code>:</p>
{code("xml", MCP_START_XML)}
{code("text", MCP_OUT)}
<p>Nazwa narzędzia zawiera klucz definicji procesu, więc każda nowa wersja to nowe narzędzie, a klient MCP musi odświeżyć listę. Schemat wejścia zawiera tylko opcjonalne <code>businessId</code>; wszystkie inne argumenty trafiają do procesu jako zmienne bez żadnego sprawdzania. Opis „Which inputs it needs” jest tylko tekstem dla modelu, więc walidację danych trzeba umieścić na początku procesu.</p>
""",
# 5
f"""
<h3>Okno kontekstu i człowiek w pętli</h3>
<p>Pamięć agenta ma rozmiar okna (<code>contextWindowSize</code>, domyślnie 20 wiadomości). Ustawiłem 4 i uruchomiłem scenariusz, w którym model wywołuje narzędzia w pętli. Trzecie żądanie do modelu zawierało już tylko wiadomości system, assistant i tool: prompt użytkownika wypadł z okna. Skrypt modelu, który wybierał odpowiedź na podstawie tego promptu, przestał go widzieć i zakończył pracę inaczej, niż przewidywał scenariusz; prawdziwy model w tej sytuacji traci z oczu zadanie. Za małe okno nie kończy się błędem, tylko gorszą odpowiedzią, więc ustawiaj je z zapasem na najdłuższą spodziewaną serię narzędzi.</p>
<p>Zmienna kontekstu rośnie z każdą iteracją. Po 10 wywołaniach modelu <code>agentContext</code> miał 21 wiadomości i 7854 znaki przy bardzo krótkich wynikach narzędzi. Z prawdziwymi dokumentami szybko zbliżysz się do limitów rozmiaru zmiennych z modułu 6. Dla długich rozmów jest magazyn pamięci <code>camunda-document</code>, który trzyma rozmowę poza zmienną.</p>
<p>Człowiek w pętli zadziałał tak, jak opisuje lekcja: model poprosił o narzędzie <code>AskSupervisor</code> z pytaniem „Czy zwrócić 450 zł za A-17?”. Silnik utworzył zadanie użytkownika dla grupy <code>supervisors</code> ze zmienną <code>question</code>. Po zakończeniu zadania ze zmienną <code>answer</code> mapowanie wyjścia przekazało ją jako <code>toolCallResult</code>, a model dostał odpowiedź kierownika jako wynik narzędzia.</p>
<table>
<thead><tr><th>Ustawienie</th><th>Zalecenie po eksperymentach</th></tr></thead>
<tbody>
<tr><td>Timer brzegowy na agencie</td><td>zawsze; jedyna ochrona przed cichą pętlą przy nieznanym narzędziu</td></tr>
<tr><td>maxModelCalls</td><td>tak nisko, jak pozwala zadanie, z errorExpression zamieniającym limit w błąd BPMN</td></tr>
<tr><td>Walidacja wejść narzędzi</td><td>w samym narzędziu, z czytelnym komunikatem dla modelu</td></tr>
<tr><td>contextWindowSize</td><td>z zapasem; za małe okno gubi prompt użytkownika</td></tr>
<tr><td>Testy</td><td>serwer modelu ze scenariuszem albo podstawione odpowiedzi w Camunda Process Test (moduł 20)</td></tr>
</tbody>
</table>
""",
]

EN = [
# 1
f"""
<h3>An ad-hoc subprocess without any AI</h3>
<p>Before adding a language model, it is worth seeing the mechanism the agent is built on. An ad-hoc subprocess is a container whose elements are not connected by flows. Something outside decides which of them run: a FEEL expression, a REST API call, a person in an application or an AI agent. On a local 8.10 cluster I built a subprocess with three elements and no connector at all.</p>
{code("xml", ADHOC_XML)}
<p>The <code>activeElementsCollection</code> attribute names the list of element ids to start when the subprocess is entered. The others can be activated later through the API. Three runs and two activations gave this:</p>
{code("text", ADHOC_OUT)}
<table>
<thead><tr><th>Observation</th><th>What follows from it</th></tr></thead>
<tbody>
<tr><td>An empty list does not finish the subprocess</td><td>The subprocess waits for activation from outside. With no completion condition and nobody activating elements, the instance hangs without an incident.</td></tr>
<tr><td>An unknown id in the list gives an incident; in the API, 404</td><td>The engine checks element names. Remember this: in lesson 3 you will see the agent behave differently.</td></tr>
<tr><td>A met condition ends running elements</td><td>Task B had an active job, yet it was interrupted (TERMINATED) when C set <code>done</code>. B's worker would get 404 on completion.</td></tr>
</tbody>
</table>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Ad hoc is useful without an agent too</b></div><p>A checklist where an employee picks the steps, or a set of checks selected by a DMN rule, are good uses of an ad-hoc subprocess with no language model. The agent is just one possible decision-maker.</p></aside>
""",
# 2
f"""
<h3>The agent loop on a live cluster</h3>
<p>To show exactly what passes between Camunda and the model, I ran a small server next to the cluster that speaks the OpenAI Chat Completions API and answers according to a script: first it asks for a tool, and after the result it returns text. The AI Agent connector (connectors-bundle 8.10.11) treats it like any provider configured as <code>openai</code> with a custom address. This way every request can be recorded and repeated, which a real model cannot guarantee. The agent had four tools: three script tasks and one user task.</p>
<p>The first request to the model carried the system prompt, the user prompt and the tool definitions. This is the definition generated from the element's documentation and two <code>fromAi()</code> calls:</p>
{code("json", TOOLS_JSON)}
<p>Two things are not obvious. Every <code>fromAi()</code> parameter is put on the <code>required</code> list, and a parameter without a type gets type <code>string</code>. The connector always sent <code>"stream": true</code>, so the server must be able to stream; a plain JSON response ended in the error "Final chat completion chunk(s) not yet received". After the tool ran, the second request carried the whole conversation so far:</p>
{code("json", MSGS_JSON)}
<p>On the process side, each tool ran in its own scope, and the agent gathered the results in a collection:</p>
{code("text", VARS_OUT)}
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>fromAi does not check the type</b></div><p>In the scenario where the model sent <code>"amount": "dużo"</code> ("a lot") for a number parameter, the tool ran without an error: <code>amount</code> was null, the <code>refund</code> result was null too, and the agent finished based on the empty result. The type in <code>fromAi()</code> is a hint for the model, not validation. A tool that changes something should check its input itself and return a clear error to the model.</p></aside>
<p>When the model asked for two tools in one response, both ran in parallel, and the connector log showed one NOT_FOUND message on job completion. It is a harmless race: the two tools finished almost at the same time, and the agent job was completed only once.</p>
""",
# 3
f"""
<h3>Limits, outages and model mistakes in practice</h3>
<p>A real model sometimes loops, sometimes invents a tool and sometimes simply does not answer. I simulated each case with a model-server scenario and checked what the engine does.</p>
<table>
<thead><tr><th>Scenario</th><th>What happened</th><th>Instance state</th></tr></thead>
<tbody>
<tr><td>The model asks for a tool every time, limit 10</td><td>10 model calls and 10 tool runs, then error <code>MAXIMUM_NUMBER_OF_MODEL_CALLS_REACHED</code></td><td>incident on the agent</td></tr>
<tr><td>The model server is down</td><td>3 attempts one second apart (retries 3, retryBackoff PT1S), then <code>FAILED_MODEL_CALL</code> "Failed to connect"</td><td>incident on the agent</td></tr>
<tr><td>The model asks for a tool that does not exist</td><td>no error; the agent job came back after about 5.5 minutes and the model was asked again, with the same result</td><td>active with no incident, round and round</td></tr>
<tr><td>PT5S boundary timer while the agent waits for a person</td><td>agent and user task interrupted, process took the timer path</td><td>completed</td></tr>
<tr><td>JSON format with a schema</td><td>schema sent as <code>response_format</code> with <code>strict: true</code>; a response with an extra field still reached <code>agent.responseJson</code></td><td>completed</td></tr>
</tbody>
</table>
<p>The third row is the most dangerous. The ad-hoc subprocess without an agent raised an incident at once for an unknown element, while the agent in the same situation silently repeats all its work every few minutes and pays for every model call. The only protection is a boundary timer on the agent. The call limit, in turn, is worth turning into an ordinary BPMN error, so the process can hand the case to a person instead of stopping on an incident:</p>
{code("xml", LIMIT_XML)}
<p>With a limit of 3, the agent made three calls and ran three tools. The fourth attempt ended in an error caught by the boundary event and a <code>Manual</code> task for a person, with no incident and no wasted retries.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>A JSON schema is a request</b></div><p>Strict mode depends on the provider: some enforce it, some treat it as a hint, and older models do not know it at all. The connector does not check the response against the schema, so the rest of the process should assume fields may be missing or have the wrong type.</p></aside>
""",
# 4
f"""
<h3>What the agent API and MCP show</h3>
<p>Version 8.10 has separate REST resources for agents, <code>/v2/agent-definitions</code> and <code>/v2/agent-instances</code>. After my experiments the search looked like this:</p>
{code("text", AGENTS_OUT)}
<p>The history holds every message of the conversation, the token usage and duration of each model call, and the job lease token (the <code>withLease</code> mechanism from module 10). The status is not always a final state, though. The agent with an unreachable model stayed in THINKING, and the agent stopped by an error boundary event stayed in TOOL_CALLING. For alerts, use incidents and the process instance state, and treat the agent status as a description of the last step.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The API key in a variable</b></div><p>The agent's inputs, including the model access key, are local variables of the subprocess and are visible in Operate. In the example the plain text <code>DUMMY</code> sat there. In production the key must come from a secret (<code>{{{{secrets.OPENAI_KEY}}}}</code>), as in module 15.</p></aside>
<p>The cluster's MCP server is switched on with the <code>camunda.mcp.enabled</code> property (variable <code>CAMUNDA_MCP_ENABLED=true</code>). It exposes two addresses: <code>/mcp/cluster</code> with tools for working with the cluster and <code>/mcp/processes</code> with processes as tools. A process becomes a tool when it has a message start event with <code>io.camunda.tool:*</code> properties:</p>
{code("xml", MCP_START_XML)}
{code("text", MCP_OUT)}
<p>The tool name contains the process definition key, so every new version is a new tool and the MCP client must refresh its list. The input schema holds only an optional <code>businessId</code>; all other arguments reach the process as variables without any checks. The "Which inputs it needs" description is only text for the model, so data validation belongs at the start of the process.</p>
""",
# 5
f"""
<h3>The context window and the human in the loop</h3>
<p>Agent memory has a window size (<code>contextWindowSize</code>, 20 messages by default). I set it to 4 and ran a scenario in which the model calls tools in a loop. The third request to the model contained only system, assistant and tool messages: the user prompt had dropped out of the window. The model script, which chose its answer based on that prompt, could no longer see it and finished differently from the scenario; a real model in this situation loses sight of the task. Too small a window does not cause an error, just a worse answer, so set it with room for the longest series of tool calls you expect.</p>
<p>The context variable grows with every iteration. After 10 model calls, <code>agentContext</code> held 21 messages and 7,854 characters, with very short tool results. With real documents you will soon approach the variable size limits from module 6. For long conversations there is the <code>camunda-document</code> memory store, which keeps the conversation outside the variable.</p>
<p>The human in the loop worked as the lesson describes. The model asked for the <code>AskSupervisor</code> tool with the question "Czy zwrócić 450 zł za A-17?" ("Refund 450 PLN for A-17?"). The engine created a user task for the <code>supervisors</code> group with a <code>question</code> variable. When the task was completed with an <code>answer</code> variable, the output mapping passed it on as <code>toolCallResult</code>, and the model received the supervisor's answer as the tool result.</p>
<table>
<thead><tr><th>Setting</th><th>Recommendation after the experiments</th></tr></thead>
<tbody>
<tr><td>Boundary timer on the agent</td><td>always; the only protection against a silent loop on an unknown tool</td></tr>
<tr><td>maxModelCalls</td><td>as low as the task allows, with an errorExpression that turns the limit into a BPMN error</td></tr>
<tr><td>Tool input validation</td><td>in the tool itself, with a clear message for the model</td></tr>
<tr><td>contextWindowSize</td><td>with headroom; too small a window loses the user prompt</td></tr>
<tr><td>Tests</td><td>a scripted model server, or stubbed responses in Camunda Process Test (module 20)</td></tr>
</tbody>
</table>
""",
]
