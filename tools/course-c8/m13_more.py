import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


CLAIM_XML = """
<bpmn:userTask id="ut" name="Approve claim">
  <bpmn:extensionElements>
    <zeebe:userTask />
    <zeebe:assignmentDefinition candidateGroups="=[&quot;claims-&quot; + region]" />
    <zeebe:taskSchedule dueDate="=now() + duration(&quot;P3D&quot;)" />
    <zeebe:priorityDefinition priority="=if amount &gt; 10000 then 80 else 50" />
  </bpmn:extensionElements>
</bpmn:userTask>
"""

LIFE_OUT = """
start {"region":"north","amount":900}
task visible in search after 0.69 s
  {'state': 'CREATED', 'assignee': None, 'candidateGroups': ['claims-north'], 'priority': 50,
   'dueDate': '2026-12-20T18:44:47.224Z'}
POST /assignment {"assignee":"anna"}                         204
POST /assignment {"assignee":"piotr","allowOverride":false}  409 Expected to claim user task ...,
                                                              but it has already been assigned
POST /assignment {"assignee":"piotr"}                        204   (silently taken from anna)
DELETE /assignee                                             204
PATCH {"changeset":{"priority":150}}                         400 must be within the [0,100] range
PATCH {"changeset":{"priority":90,"candidateGroups":["claims-escalation"]}}   204
POST /completion {"variables":{"decision":"reject","comment":"duplicate"}}   204
POST /completion again                                       404 no such user task was found
"""

UNASSIGNED_OUT = """
start {"region":"north","amount":25000}  -> state CREATED, assignee None, priority 80
POST /v2/user-tasks/{userTaskKey}/completion {"variables":{"decision":"approve"}}   204
"""

TIMER_OUT = """
# boundary timer PT2S on the task, the task assigned to anna
{'state': 'CANCELED', 'assignee': 'anna', ...}
POST /completion   404 no such user task was found
"""

SEARCH_OUT = """
{"filter":{"candidateGroup":"claims-north","state":"CREATED"}}
  -> [('claims-north', 80, 'CL-25000'), ('claims-north', 50, 'CL-900')]
{"filter":{"priority":{"$gte":70},"state":"CREATED"}}
  -> [('claims-north', 80, 'CL-25000'), ('claims-south', 80, 'CL-15000')]
{"filter":{"businessId":"CL-900","state":"CREATED"}}
  -> [('claims-north', 50, 'CL-900')]
{"filter":{"processInstanceVariables":[{"name":"amount","value":"15000"}]}}
  -> [('claims-south', 80, 'CL-15000')]
{"filter":{"processInstanceVariables":[{"name":"amount","value":{"$gt":10000}}]}}
  -> 400 Request property [filter.processInstanceVariables.null.value.$gt] cannot be parsed
"""

FORM_JSON = """
{"id": "approve-claim", "type": "default", "schemaVersion": 18, "components": [
  {"type": "text", "text": "## Claim {{claimId}}"},
  {"type": "number", "key": "amount", "label": "Amount", "readonly": true},
  {"type": "radio", "key": "decision", "label": "Decision",
   "values": [{"label": "Approve", "value": "approve"}, {"label": "Reject", "value": "reject"}],
   "validate": {"required": true}},
  {"type": "textarea", "key": "comment", "label": "Reason",
   "conditional": {"hide": "=decision != \\"reject\\""}}
]}
"""

FORM_OUT = """
$ curl -F resources=@form.bpmn -F resources=@approve-claim.form localhost:8080/v2/deployments
"form":{"formId":"approve-claim","version":1,"resourceName":"approve-claim.form",
        "formKey":"2251799813772374"}                                       200

$ curl localhost:8080/v2/user-tasks/{userTaskKey}/form
{"formId": "approve-claim", "version": 1, "formKey": "2251799813772374",
 "schema": "{\\"id\\":\\"approve-claim\\",\\"type\\":\\"default\\", ..."}
"""

FORM_VER_OUT = """
task created before form v2 was deployed -> form version 1
task created after  form v2 was deployed -> form version 2

process with formId="no-such-form", deployed alone   -> 200
  at runtime: incident FORM_NOT_FOUND "Expected to find a form with id 'no-such-form' ..."
bindingType="deployment", process deployed without the form
  -> 400 Expected to find form with id 'approve-claim' in current deployment, but not found.
"""

LISTENER_XML = """
<bpmn:userTask id="ut" name="Approve claim">
  <bpmn:extensionElements>
    <zeebe:userTask />
    <zeebe:assignmentDefinition candidateGroups="approvers" />
    <zeebe:taskListeners>
      <zeebe:taskListener eventType="creating" type="m13-on-create" />
      <zeebe:taskListener eventType="completing" type="m13-four-eyes" />
    </zeebe:taskListeners>
  </bpmn:extensionElements>
</bpmn:userTask>
"""

LISTENER_JOB = """
{"type": "m13-on-create", "kind": "TASK_LISTENER", "listenerEventType": "CREATING",
 "userTask": {"userTaskKey": "2251799813772642", "assignee": null,
              "candidateGroups": ["approvers"], "priority": 50, "action": "", ...},
 "variables": {"requester": "anna", "amount": 500}, ...}
"""

LISTENER_OUT = """
task while the creating listener is pending: state CREATING
POST /assignment while CREATING           409 ... but it is in state 'CREATING'
listener completes with variables         400 Task Listener job completion with variables payload
                                              provided is not yet supported
listener completes with corrections       204
  {"result":{"type":"userTask","corrections":{"assignee":"anna","priority":70}}}
task: {'state': 'CREATED', 'assignee': 'anna', 'priority': 70}

POST /completion (task assigned to anna, requester anna) ... waits for the listener
completing listener sees: assignee anna | requester anna | action complete
listener completes with {"result":{"type":"userTask","denied":true,
                          "deniedReason":"requester cannot approve own claim"}}
completion request answered: 409 Completion of the User Task ... was denied by Task Listener.
                             Reason to deny: 'requester cannot approve own claim'
task stays CREATED, variable "decision" was not written
"""

STUCK_OUT = """
POST /completion with no listener worker running
  answered after 15.0 s: 504 Expected to handle request, but request timed out between gateway and broker
  task state: COMPLETING
listener job failed with retries 0
  incident ut TASK_LISTENER_NO_RETRIES audit service down
  task state: COMPLETING
"""

PL = [
# 1
f"""
<h3>Sprawdzone: cykl życia przez REST API</h3>
<p>Cały cykl życia zadania sprawdziłem bez Tasklist, samym REST API, na zadaniu, które kieruje sprawę do grupy według regionu, liczy termin i priorytet z danych.</p>
{code('xml', CLAIM_XML)}
{code('text', LIFE_OUT)}
<p>Kilka obserwacji z tego przebiegu ma znaczenie przy budowie własnego interfejsu. Zadanie pojawiło się w wyszukiwaniu po 0,7 sekundy, bo wyszukiwanie czyta z secondary storage. Przypisanie domyślnie nadpisuje poprzednie: Piotr przejął zadanie Anny bez żadnego ostrzeżenia. Dopiero <code>allowOverride: false</code> daje 409 i chroni przed sytuacją, w której dwie osoby klikną „Przejmij” w tej samej chwili. Priorytet spoza zakresu 0–100 zostaje odrzucony przy aktualizacji, a grupy kandydatów można zmienić w trakcie, na przykład przy eskalacji.</p>
<h3>Zakończenie bez przypisania</h3>
<p>Druga obserwacja zaskakuje częściej. API nie wymaga, by zadanie było komuś przypisane, zanim zostanie zakończone:</p>
{code('text', UNASSIGNED_OUT)}
<p>Tasklist prowadzi użytkownika przez przypisanie, ale własny interfejs albo skrypt może zakończyć dowolne zadanie, do którego ma uprawnienia. Jeśli proces wymaga, żeby ktoś najpierw wziął sprawę na siebie, trzeba to wymusić autoryzacjami albo listenerem na zakończeniu, który odmawia, gdy <code>assignee</code> jest puste.</p>
<table><thead><tr><th>Stan zadania</th><th>Kiedy</th><th>Zakończenie</th></tr></thead><tbody>
<tr><td><code>CREATING</code></td><td>trwa listener <code>creating</code></td><td>niemożliwe, przypisanie też (409)</td></tr>
<tr><td><code>CREATED</code></td><td>zadanie czeka na człowieka</td><td>204, także bez przypisania</td></tr>
<tr><td><code>COMPLETING</code></td><td>trwa listener <code>completing</code></td><td>czeka na listener</td></tr>
<tr><td><code>COMPLETED</code></td><td>po zakończeniu</td><td>404</td></tr>
<tr><td><code>CANCELED</code></td><td>przerwane zdarzeniem brzegowym lub anulowaniem instancji</td><td>404</td></tr>
</tbody></table>
{code('text', TIMER_OUT)}
<p>Zadanie przerwane timerem brzegowym ma stan <code>CANCELED</code> i zachowuje ostatnią osobę przypisaną, więc w historii widać, kto je miał, gdy czas minął.</p>
""",
# 2
f"""
<h3>Sprawdzone: wyrażenia w atrybutach</h3>
<p>Atrybuty zadania liczone z FEEL zachowują się różnie, gdy dane są niepełne, i warto znać te różnice, zanim model trafi na produkcję. Sprawdziłem priorytet, termin i osobę przypisaną z różnymi wartościami zmiennych.</p>
<table><thead><tr><th>Atrybut i wartość</th><th>Wynik</th></tr></thead><tbody>
<tr><td>priority = 150 albo -3</td><td>incydent: „Expected priority to be in the range [0,100]”</td></tr>
<tr><td>priority = 70.5</td><td>incydent: oczekiwano liczby całkowitej</td></tr>
<tr><td>priority = "high" albo null</td><td>incydent <code>EXTRACT_VALUE_ERROR</code></td></tr>
<tr><td>dueDate = "2026-12-24T12:00:00Z"</td><td>termin ustawiony</td></tr>
<tr><td>dueDate = "2026-12-24T12:00:00" (bez strefy)</td><td>incydent: „Invalid date-time format”</td></tr>
<tr><td>dueDate = "2026-12-24" (sama data)</td><td>incydent: „Invalid date-time format”</td></tr>
<tr><td>dueDate = null</td><td>zadanie bez terminu, bez błędu</td></tr>
<tr><td>assignee = "anna"</td><td>przypisane do anny</td></tr>
<tr><td>assignee = null</td><td>incydent: oczekiwano STRING, otrzymano NULL</td></tr>
<tr><td>assignee = ""</td><td>zadanie nieprzypisane, bez błędu</td></tr>
</tbody></table>
<p>Najbardziej podstępna jest asymetria między terminem a osobą przypisaną. Brak terminu (null) jest w porządku, a brak osoby (null) zatrzymuje proces incydentem, zanim zadanie w ogóle powstanie. Wyrażenie przypisania z danych powinno więc mieć wartość zastępczą, na przykład <code>=if owner = null then "" else owner</code>, a termin powinien mieć pełną datę ze strefą, najlepiej liczony w FEEL, jak <code>now() + duration("P3D")</code>.</p>
<h3>Wyszukiwanie zadań do własnej listy</h3>
<p>Filtry z wyszukiwania zadań odpowiadają atrybutom z tabeli wyżej. Sprawdziłem te, których najczęściej potrzebuje własna lista zadań, na trzech zgłoszeniach z różnych regionów:</p>
{code('text', SEARCH_OUT)}
<p>Grupa kandydatów, priorytet z porównaniem, Business ID i sortowanie działają tak, jak się można spodziewać. Filtr po zmiennej procesu przyjmuje tylko równość (wartość jako tekst JSON), a porównanie <code>$gt</code> zostało odrzucone. Jeśli lista ma pokazywać na przykład „kwota powyżej 10 000”, lepiej przełożyć to na priorytet albo grupę kandydatów już w modelu, niż szukać po zmiennych.</p>
""",
# 3
f"""
<h3>Sprawdzone: formularz wdrażany obok procesu</h3>
<p>Formularz to plik JSON z rozszerzeniem <code>.form</code>. Napisałem prosty formularz decyzji: nagłówek z numerem sprawy, kwota tylko do odczytu, wybór decyzji i pole uzasadnienia, które pojawia się tylko przy odrzuceniu.</p>
{code('json', FORM_JSON)}
<p>Zadanie odwołuje się do niego przez <code>&lt;zeebe:formDefinition formId="approve-claim"/&gt;</code>. Wdrożyłem oba pliki jednym żądaniem, a potem pobrałem formularz konkretnego zadania tak, jak robi to Tasklist albo własny interfejs:</p>
{code('text', FORM_OUT)}
<h3>Wersje formularza i brakujący formularz</h3>
<p>Formularz ma własne wersje, niezależne od procesu. Sprawdziłem, który formularz dostaje zadanie po wdrożeniu nowej wersji, i co się dzieje, gdy formularza nie ma.</p>
{code('text', FORM_VER_OUT)}
<p>Domyślne wiązanie (<code>latest</code>) wybiera formularz w chwili tworzenia zadania: zadania, które już czekały, zostają przy wersji 1, nowe dostają wersję 2. To zwykle pożądane, bo osoba, która otworzyła zadanie rano, nie zobaczy po południu innego formularza. Gorzej z literówką w <code>formId</code>: proces wdraża się bez błędu, a problem wychodzi dopiero w działaniu jako incydent <code>FORM_NOT_FOUND</code>. Wiązanie <code>bindingType="deployment"</code> przenosi tę kontrolę na wdrożenie: proces bez formularza w tym samym wdrożeniu zostaje odrzucony od razu.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Proces i formularze w jednym wdrożeniu</b></div><p>Jeśli formularz jest częścią procesu, a nie wspólnym zasobem wielu procesów, wdrażaj go razem z procesem i używaj <code>bindingType="deployment"</code>. Wersja procesu i wersja formularza zawsze do siebie pasują, a literówka zatrzyma wdrożenie, nie sprawę klienta.</p></aside>
""",
# 4
f"""
<h3>Co musi umieć własny interfejs</h3>
<p>Z przebiegów w tej sekcji wynika lista rzeczy, które Tasklist robi za Ciebie, a własny interfejs musi zrobić sam. Dobrze mieć ją przed oczami, gdy zespół rozważa budowę własnej listy zadań.</p>
<table><thead><tr><th>Sprawa</th><th>Co zrobić we własnym interfejsie</th></tr></thead><tbody>
<tr><td>opóźnienie wyszukiwania (ok. 0,7 s)</td><td>po starcie procesu lub zakończeniu zadania odświeżyć listę z opóźnieniem albo ponowić wyszukiwanie</td></tr>
<tr><td>wyścig przy przejmowaniu</td><td>wysyłać przypisanie z <code>allowOverride: false</code> i obsłużyć 409 komunikatem „ktoś już to wziął”</td></tr>
<tr><td>zakończenie bez przypisania</td><td>zdecydować, czy przycisk „Zakończ” jest dostępny bez przejęcia</td></tr>
<tr><td>formularz</td><td>pobrać schemat z <code>/form</code> i wyświetlić go biblioteką form-js albo własnym kodem</td></tr>
<tr><td>odmowa listenera</td><td>pokazać użytkownikowi powód z odpowiedzi 409, bo zadanie zostaje otwarte</td></tr>
<tr><td>długie oczekiwanie na listener</td><td>obsłużyć 504 po 15 s i stan <code>COMPLETING</code> (następna lekcja)</td></tr>
<tr><td>uprawnienia</td><td>pytać API w imieniu użytkownika, żeby autoryzacje z modułu 21 obowiązywały</td></tr>
</tbody></table>
<p>Lista nie jest długa, ale każdy punkt to kilka dni pracy z testami. Własny interfejs nadal ma sens dla klientów zewnętrznych i ekranów specjalistycznych, tylko warto policzyć go uczciwie.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>claim i setAssignee</b></div><p>W C7 <code>taskService.claim()</code> rzucał wyjątek, gdy zadanie miało już właściciela, a <code>setAssignee()</code> nadpisywał bez pytania. W C8 jeden endpoint przypisania pokrywa oba przypadki: domyślnie zachowuje się jak <code>setAssignee</code>, a z <code>allowOverride: false</code> jak <code>claim</code>.</p></aside>
""",
# 5
f"""
<h3>Sprawdzone: listener przypisania i zasada czterech oczu</h3>
<p>Listenery sprawdziłem na zadaniu z dwoma listenerami: <code>creating</code> ustala osobę i priorytet, <code>completing</code> pilnuje, żeby wnioskodawca nie zatwierdził własnej sprawy. Workerem był skrypt wołający REST API, żeby widać było każde polecenie.</p>
{code('xml', LISTENER_XML)}
<p>Job listenera różni się od zwykłego joba polem <code>kind: TASK_LISTENER</code>, typem zdarzenia i obiektem <code>userTask</code> z aktualnymi atrybutami zadania. Zmienne procesu też są dostępne.</p>
{code('json', LISTENER_JOB)}
{code('text', LISTENER_OUT)}
<p>Przebieg potwierdza opis z tej lekcji i dodaje szczegóły. Dopóki listener <code>creating</code> nie skończył, zadanie ma stan <code>CREATING</code> i nie da się go przypisać. Próba zakończenia joba listenera ze zmiennymi została odrzucona z wyraźnym komunikatem, że to jeszcze nie jest obsługiwane; korekty atrybutów przeszły i zadanie od razu miało osobę i priorytet 70. Przy zakończeniu żądanie HTTP czekało na listener, a odmowa wróciła do wołającego jako 409 z podanym powodem. Zmienna <code>decision</code> z odrzuconego zakończenia nie trafiła do procesu.</p>
<h3>Gdy listenera nikt nie obsługuje</h3>
{code('text', STUCK_OUT)}
<p>Bez działającego workera listenera żądanie zakończenia czekało 15 sekund i dostało 504, a zadanie utknęło w stanie <code>COMPLETING</code>. Użytkownik Tasklist widzi wtedy błąd, choć jego decyzja jest zapisana w poleceniu i zostanie przetworzona, gdy worker wróci. Listener, który zawiedzie bez ponowień, daje incydent <code>TASK_LISTENER_NO_RETRIES</code> na zadaniu, a zadanie nadal czeka.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Listener jest na ścieżce każdego kliknięcia</b></div><p>Worker listenera staje się częścią interfejsu użytkownika: jego dostępność i czas odpowiedzi decydują, czy przycisk „Zakończ” działa. Traktuj go jak usługę o wysokiej dostępności, z kilkoma replikami i krótkim timeoutem joba, a nie jak zadanie wsadowe.</p></aside>
""",
]

EN = [
# 1
f"""
<h3>Checked: the lifecycle over the REST API</h3>
<p>I checked the whole task lifecycle without Tasklist, using only the REST API, on a task that routes the case to a group by region and computes the due date and priority from data.</p>
{code('xml', CLAIM_XML)}
{code('text', LIFE_OUT)}
<p>A few observations from this run matter when you build your own interface. The task appeared in search after 0.7 seconds, because search reads from secondary storage. Assignment overwrites the previous one by default: Piotr took Anna's task without any warning. Only <code>allowOverride: false</code> gives 409 and protects against two people clicking "Claim" at the same moment. A priority outside 0–100 is rejected on update, and candidate groups can be changed along the way, for example on escalation.</p>
<h3>Completion without assignment</h3>
<p>The second observation surprises people more often. The API does not require the task to be assigned to anyone before it is completed:</p>
{code('text', UNASSIGNED_OUT)}
<p>Tasklist leads the user through assignment, but your own interface or a script can complete any task it is authorised for. If the process requires someone to take the case first, enforce it with authorizations or a completing listener that denies when <code>assignee</code> is empty.</p>
<table><thead><tr><th>Task state</th><th>When</th><th>Completion</th></tr></thead><tbody>
<tr><td><code>CREATING</code></td><td>a <code>creating</code> listener is running</td><td>impossible, assignment too (409)</td></tr>
<tr><td><code>CREATED</code></td><td>the task waits for a person</td><td>204, also without assignment</td></tr>
<tr><td><code>COMPLETING</code></td><td>a <code>completing</code> listener is running</td><td>waits for the listener</td></tr>
<tr><td><code>COMPLETED</code></td><td>after completion</td><td>404</td></tr>
<tr><td><code>CANCELED</code></td><td>interrupted by a boundary event or instance cancellation</td><td>404</td></tr>
</tbody></table>
{code('text', TIMER_OUT)}
<p>A task interrupted by a boundary timer has the state <code>CANCELED</code> and keeps its last assignee, so the history shows who had it when the time ran out.</p>
""",
# 2
f"""
<h3>Checked: expressions in attributes</h3>
<p>Task attributes computed with FEEL behave differently when data is incomplete, and these differences are worth knowing before the model reaches production. I checked priority, due date and assignee with different variable values.</p>
<table><thead><tr><th>Attribute and value</th><th>Result</th></tr></thead><tbody>
<tr><td>priority = 150 or -3</td><td>incident: "Expected priority to be in the range [0,100]"</td></tr>
<tr><td>priority = 70.5</td><td>incident: expected an integer</td></tr>
<tr><td>priority = "high" or null</td><td>incident <code>EXTRACT_VALUE_ERROR</code></td></tr>
<tr><td>dueDate = "2026-12-24T12:00:00Z"</td><td>due date set</td></tr>
<tr><td>dueDate = "2026-12-24T12:00:00" (no zone)</td><td>incident: "Invalid date-time format"</td></tr>
<tr><td>dueDate = "2026-12-24" (date only)</td><td>incident: "Invalid date-time format"</td></tr>
<tr><td>dueDate = null</td><td>task without a due date, no error</td></tr>
<tr><td>assignee = "anna"</td><td>assigned to anna</td></tr>
<tr><td>assignee = null</td><td>incident: expected STRING, got NULL</td></tr>
<tr><td>assignee = ""</td><td>unassigned task, no error</td></tr>
</tbody></table>
<p>The trickiest part is the asymmetry between due date and assignee. A missing due date (null) is fine, while a missing assignee (null) stops the process with an incident before the task is even created. An assignee expression based on data should therefore have a fallback, for example <code>=if owner = null then "" else owner</code>, and a due date should be a full date-time with a zone, ideally computed in FEEL, like <code>now() + duration("P3D")</code>.</p>
<h3>Searching tasks for your own list</h3>
<p>The task search filters match the attributes from the table above. I checked the ones a custom task list needs most often, on three claims from different regions:</p>
{code('text', SEARCH_OUT)}
<p>Candidate group, priority with a comparison, Business ID and sorting work as you would expect. The process variable filter accepts equality only (the value as JSON text), and the <code>$gt</code> comparison was rejected. If the list should show, say, "amount above 10,000", it is better to turn that into a priority or a candidate group in the model than to search by variables.</p>
""",
# 3
f"""
<h3>Checked: a form deployed next to the process</h3>
<p>A form is a JSON file with the <code>.form</code> extension. I wrote a simple decision form: a heading with the case number, a read-only amount, a choice of decision, and a reason field that appears only on rejection.</p>
{code('json', FORM_JSON)}
<p>The task refers to it with <code>&lt;zeebe:formDefinition formId="approve-claim"/&gt;</code>. I deployed both files in one request and then fetched the form of a specific task the way Tasklist or your own interface does:</p>
{code('text', FORM_OUT)}
<h3>Form versions and a missing form</h3>
<p>A form has its own versions, independent of the process. I checked which form a task gets after a new version is deployed, and what happens when the form is missing.</p>
{code('text', FORM_VER_OUT)}
<p>The default binding (<code>latest</code>) picks the form when the task is created: tasks already waiting stay on version 1, new ones get version 2. That is usually what you want, because a person who opened a task in the morning will not see a different form in the afternoon. A typo in <code>formId</code> is worse: the process deploys without an error, and the problem only shows at runtime as a <code>FORM_NOT_FOUND</code> incident. The <code>bindingType="deployment"</code> binding moves that check to deployment: a process without the form in the same deployment is rejected straight away.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Process and forms in one deployment</b></div><p>If a form is part of the process rather than a resource shared by many processes, deploy it with the process and use <code>bindingType="deployment"</code>. The process version and the form version always match, and a typo stops the deployment, not a customer's case.</p></aside>
""",
# 4
f"""
<h3>What your own interface has to handle</h3>
<p>The runs in this section produce a list of things Tasklist does for you and your own interface has to do itself. It is good to have it in front of you when the team considers building its own task list.</p>
<table><thead><tr><th>Concern</th><th>What to do in your own interface</th></tr></thead><tbody>
<tr><td>search delay (about 0.7 s)</td><td>after starting a process or completing a task, refresh the list with a delay or retry the search</td></tr>
<tr><td>claim race</td><td>send assignment with <code>allowOverride: false</code> and handle 409 with "someone already took it"</td></tr>
<tr><td>completion without assignment</td><td>decide whether the "Complete" button is available without claiming</td></tr>
<tr><td>form</td><td>fetch the schema from <code>/form</code> and render it with form-js or your own code</td></tr>
<tr><td>listener denial</td><td>show the user the reason from the 409 response, because the task stays open</td></tr>
<tr><td>long wait for a listener</td><td>handle a 504 after 15 s and the <code>COMPLETING</code> state (next lesson)</td></tr>
<tr><td>permissions</td><td>call the API on behalf of the user so the authorizations from module 21 apply</td></tr>
</tbody></table>
<p>The list is not long, but each item is several days of work with tests. A custom interface still makes sense for external customers and specialised screens; it is just worth costing it honestly.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>claim and setAssignee</b></div><p>In C7 <code>taskService.claim()</code> threw an exception when the task already had an owner, while <code>setAssignee()</code> overwrote without asking. In C8 one assignment endpoint covers both cases: by default it behaves like <code>setAssignee</code>, and with <code>allowOverride: false</code> like <code>claim</code>.</p></aside>
""",
# 5
f"""
<h3>Checked: an assignment listener and the four-eyes rule</h3>
<p>I checked listeners on a task with two of them: <code>creating</code> sets the assignee and priority, <code>completing</code> makes sure the requester cannot approve their own case. The worker was a script calling the REST API, so every command is visible.</p>
{code('xml', LISTENER_XML)}
<p>A listener job differs from an ordinary job by the field <code>kind: TASK_LISTENER</code>, the event type and a <code>userTask</code> object with the task's current attributes. Process variables are available too.</p>
{code('json', LISTENER_JOB)}
{code('text', LISTENER_OUT)}
<p>The run confirms the description in this lesson and adds details. Until the <code>creating</code> listener finished, the task had the state <code>CREATING</code> and could not be assigned. Completing the listener job with variables was rejected with a clear message that this is not supported yet; attribute corrections went through and the task immediately had an assignee and priority 70. On completion the HTTP request waited for the listener, and the denial came back to the caller as 409 with the given reason. The <code>decision</code> variable from the denied completion did not reach the process.</p>
<h3>When nobody handles the listener</h3>
{code('text', STUCK_OUT)}
<p>Without a running listener worker the completion request waited 15 seconds and got 504, and the task got stuck in the <code>COMPLETING</code> state. A Tasklist user then sees an error, even though their decision is recorded in the command and will be processed when the worker comes back. A listener that fails without retries produces a <code>TASK_LISTENER_NO_RETRIES</code> incident on the task, and the task keeps waiting.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A listener sits on the path of every click</b></div><p>A listener worker becomes part of the user interface: its availability and response time decide whether the "Complete" button works. Treat it as a highly available service, with several replicas and a short job timeout, not as a batch job.</p></aside>
""",
]
