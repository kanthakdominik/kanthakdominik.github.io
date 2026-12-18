import html, re


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


def extra(h):
    """Reading minutes of an addition (same formula as the Camunda 8 course, no minimum)."""
    if not h:
        return 0
    words = len(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).split())
    return round(words / 90 + h.count('<pre>') * 1.5)


TASK_JAVA = """
.userTask("approve").camundaCandidateGroups("accounting,${dept}")
    .camundaDueDate("${due}").camundaPriority("${amount > 10000 ? 80 : 50}")
.userTask("archive").camundaAssignee("${initiator}")

start with dept=sales, due="2026-12-24T12:00:00", amount=20000, initiator=olek
"""

TASK_OUT = """
M09 A task approve: priority=80 due=Thu Dec 24 12:00:00 UTC 2026 candidates=[candidate:sales, candidate:accounting]
M09 A query taskCandidateGroup(accounting)=1 taskCandidateUser(olek)=1
M09 A after claim(anna): taskCandidateGroup(accounting)=0 with includeAssignedTasks=1
M09 A claim(olek) on anna's task -> TaskAlreadyClaimedException: Task '6cdd5dab-...' is already claimed by someone else.
M09 A setAssignee(olek) on anna's task -> OK, assignee=olek
M09 A delegateTask(anna): assignee=anna owner=olek delegationState=PENDING
M09 A resolveTask: assignee=olek delegationState=RESOLVED
M09 A complete while PENDING (delegated again to anna) -> OK, task gone=true
M09 A next task archive assignee=olek
M09 A dueDate 'next friday' -> ProcessEngineException: ENGINE-09027 Exception while resolving duedate 'next friday'
"""

FORM_XML = """
<bpmn:userTask id="u">
  <bpmn:extensionElements><camunda:formData>
    <camunda:formField id="amount" label="Amount" type="long">
      <camunda:validation>
        <camunda:constraint name="required"/>
        <camunda:constraint name="max" config="10000"/>
      </camunda:validation>
    </camunda:formField>
    <camunda:formField id="comment" label="Comment" type="string"/>
  </camunda:formData></bpmn:extensionElements>
</bpmn:userTask>
<bpmn:userTask id="u2" camunda:formKey="camunda-forms:deployment:missing.form"/>
"""

FORM_OUT = """
M09 B form fields=[amount:long[required, max=10000], comment:string[]]
M09 B submit {comment=x}    -> FormFieldValidatorException: ... 'amount': validation of required failed.
M09 B submit {amount=50000} -> FormFieldValidatorException: ... 'amount': validation of max(10000) failed.
M09 B submit {amount=abc}   -> FormFieldValidatorException: ... 'amount': validation of max(10000) failed.
M09 B taskService.complete without amount -> OK (no validation)
M09 B next task formKey=camunda-forms:deployment:missing.form          (the deployment had no such file)
M09 B getDeployedTaskForm(missing.form) -> NotFoundException: The form with the resource name
      'missing.form' cannot be found in deployment with id 91044780-...
"""

FILTER_JAVA = """
Filter f = filterService.newTaskFilter("My group tasks")
    .setQuery(taskService.createTaskQuery().taskCandidateGroupInExpression("${currentUserGroups()}"));
filterService.saveFilter(f);
identityService.setAuthentication("anna", List.of("accounting"));
filterService.count(f.getId());
"""

FILTER_OUT = """
M09 C anna reads the new filter -> AuthorizationException: The user with id 'anna' does not have 'READ'
      permission on resource 'd648fa63-...' of type 'Filter'.
M09 C after GLOBAL READ on the filter:
M09 C filter count as anna(accounting)=9 as olek(sales)=9
M09 C as nobody(no groups) -> ProcessEngineException: Unable to invoke method 'taskCandidateGroupIn' on class
      'org.camunda.bpm.engine.impl.TaskQueryImpl' / cause: Candidate group list is empty
M09 C filter without authentication -> ProcessEngineException: Unable to invoke method 'taskCandidateGroupIn' ...
"""

ID_OUT = """
M09 D password column for anna: {SHA-512}/bxQj6y19Z10a2YtXsWfR... salt=true
M09 D checkPassword(anna, pass-anna)=true wrong=false
M09 D password '1' accepted (policy false)
M09 D wrong password #1  -> false attempts=1 lockExp=2026-12-18 07:30:05.32
M09 D wrong password #2  -> false attempts=1 lockExp=2026-12-18 07:30:05.32
...
M09 D wrong password #12 -> false attempts=1 lockExp=2026-12-18 07:30:05.32
M09 D correct password while locked -> false
"""

AUTH_OUT = """
camunda.bpm.authorization.enabled=true, user anna in group accounting, no grants yet
M09 E anna start m09auth -> AuthorizationException: The user with id 'anna' does not have 'CREATE'
      permission on resource 'ProcessInstance'.
M09 E anna task query -> 1 (as admin: 1)           <- task with candidate group accounting
M09 E anna process instance query -> 0
M09 E after PROCESS_DEFINITION CREATE_INSTANCE+READ: anna start -> AuthorizationException: ...
      does not have 'CREATE' permission on resource 'ProcessInstance'.
M09 E + PROCESS_INSTANCE CREATE: anna start -> OK
M09 E anna task query now -> 2, instance query -> 0

act_ru_authorization for group accounting: resource_type 7 (Task), perms 6, one row per task

REST without an authentication filter, authorization still enabled:
GET  /engine-rest/task/count?processDefinitionKey=m09auth          -> {"count":2}   (no user)
POST /engine-rest/process-definition/key/m09auth/start             -> 200
GET  -u anna:pass-anna /engine-rest/task/count?...                 -> {"count":3}   (credentials ignored)
"""

MT_OUT = """
deploy mt.bpmn with tenant-id=north -> 200,  with tenant-id=south -> 200
GET /process-definition?key=m09mt -> [('north', 1), ('south', 1)]
POST /process-definition/key/m09mt/start
  -> 404 No matching process definition with key: m09mt and no tenant-id
POST /process-definition/key/m09mt/tenant-id/north/start -> 200
deploy the same file without tenant-id -> 200
POST /process-definition/key/m09mt/start -> 200   (uses the definition without a tenant)
"""

PL = [
# 1 User task i jego cykl życia
f"""
<h3>Cykl życia zadania na żywo</h3>
<p>Zadanie z grupami kandydatów z wyrażenia, terminem i priorytetem wyliczanym z kwoty przeszło przez wszystkie operacje <code>TaskService</code>:</p>
{code("java", TASK_JAVA)}
{code("text", TASK_OUT)}
<p>Kilka zachowań warto zapamiętać.</p>
<ol>
<li>Zapytanie <code>taskCandidateGroup</code> domyślnie pomija zadania przypisane. Po przejęciu przez annę zadanie zniknęło z listy grupy i wróciło dopiero z <code>includeAssignedTasks()</code>. Aplikacja, która pokazuje „wszystkie zadania działu”, musi o tym pamiętać.</li>
<li><code>claim</code> chroni przed podwójnym przejęciem, ale <code>setAssignee</code> nadpisuje przypisanie bez sprawdzania. To dwa różne narzędzia: pierwsze dla użytkownika, drugie dla administratora.</li>
<li>Delegowanie ustawia właściciela (<code>owner</code>) i stan PENDING, a <code>resolveTask</code> oddaje zadanie właścicielowi. Silnik pozwolił jednak ukończyć zadanie w stanie PENDING, więc „zwrot do zlecającego” jest konwencją, której pilnuje interfejs, a nie silnik.</li>
<li>Termin jako napis musi mieć format ISO; „next friday” skończył się błędem ENGINE-09027 przy tworzeniu zadania, a więc w transakcji startu.</li>
</ol>
""",
# 2 Formularze
f"""
<h3>Walidacja działa tylko przez FormService</h3>
{code("xml", FORM_XML)}
{code("text", FORM_OUT)}
<p>Walidatory formularza generowanego zadziałały przy <code>formService.submitTaskForm</code>: brak pola wymaganego i przekroczenie maksimum skończyły się <code>FormFieldValidatorException</code>. Komunikat dla wartości „abc” wskazuje walidator <code>max</code>, a nie błąd typu, co trzeba uwzględnić przy pokazywaniu błędów użytkownikowi. Ważniejsze jest jednak to, że <code>taskService.complete</code> z pominięciem formularza ukończył zadanie bez żadnej walidacji. Przez REST jest tak samo: <code>/task/{{id}}/submit-form</code> bez kwoty zwrócił 500 z błędem walidacji, a <code>/task/{{id}}/complete</code> z tymi samymi danymi 204.</p>
<p>Drugie doświadczenie dotyczy formularzy Camunda Forms. Klucz <code>camunda-forms:deployment:missing.form</code> wskazywał plik, którego nie było we wdrożeniu. Wdrożenie przeszło, zadanie powstało, a błąd pojawił się dopiero przy próbie pobrania formularza. W Tasklist użytkownik zobaczy zadanie, którego nie da się otworzyć.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Walidacja w procesie, nie tylko w formularzu</b></div><p>Jeśli wartość jest wymagana biznesowo, sprawdzaj ją także w listenerze <code>complete</code> albo w kroku po zadaniu. Formularz chroni tylko tych, którzy z niego korzystają.</p></aside>
""",
# 3 Tasklist i filtry
f"""
<h3>Filtr z wyrażeniem i jego autoryzacje</h3>
{code("java", FILTER_JAVA)}
{code("text", FILTER_OUT)}
<p>Przy włączonych autoryzacjach nowy filtr jest widoczny tylko dla twórcy. Anna dostała <code>AuthorizationException</code> na zasobie Filter, a po nadaniu globalnego prawa READ filtr zaczął działać i zwracał zadania jej grupy. Wyrażenie <code>${{currentUserGroups()}}</code> wymaga uwierzytelnionego użytkownika z co najmniej jedną grupą. Dla użytkownika bez grup i dla wywołania bez uwierzytelnienia filtr nie zwrócił pustej listy, tylko wyjątek „Candidate group list is empty”. Tasklist pokaże wtedy błąd zamiast pustej listy.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Filtry w konfiguracji</b></div><p>Filtry wspólne dla całej firmy najlepiej tworzyć skryptem przy wdrożeniu, razem z autoryzacją READ dla właściwych grup, zamiast klikać je w Tasklist na każdym środowisku.</p></aside>
""",
# 4 Tożsamość
f"""
<h3>Hasła i blokada po błędnym logowaniu</h3>
{code("text", ID_OUT)}
<p>Hasło jest zapisane jako SHA-512 z solą. Polityka haseł jest domyślnie wyłączona, więc hasło „1” zostało przyjęte bez ostrzeżenia. Ciekawsze jest zachowanie po błędnym haśle: już pierwsza pomyłka ustawiła <code>LOCK_EXP_TIME_</code> kilka sekund w przyszłość. Kolejne próby w tym czasie nie zwiększały licznika i zwracały false, nawet z poprawnym hasłem. To mechanizm opóźnienia po nieudanym logowaniu: chroni przed zgadywaniem haseł, ale skrypt, który loguje się w pętli i myli hasło, zablokuje sobie konto na rosnący czas.</p>
<table><thead><tr><th>Ustawienie</th><th>Domyślnie w starterze</th><th>Co zmienić w produkcji</th></tr></thead><tbody>
<tr><td>Polityka haseł</td><td>wyłączona, „1” przyjęte</td><td>włączyć (<code>enablePasswordPolicy</code>) albo użyć LDAP/SSO</td></tr>
<tr><td>Hasło administratora</td><td>z <code>camunda.bpm.admin-user</code> w pliku konfiguracji</td><td>zmienna środowiskowa lub sekret</td></tr>
<tr><td>Blokada po pomyłce</td><td>włączona, kilka sekund</td><td>zostawić; uwzględnić w kontach technicznych</td></tr>
</tbody></table>
""",
# 5 Autoryzacje
f"""
<h3>Co widzi anna bez uprawnień i co daje REST bez filtra</h3>
{code("text", AUTH_OUT)}
<p>Z tego zapisu wynika kilka rzeczy, które zaskakują przy pierwszym włączeniu autoryzacji.</p>
<ol>
<li>Start procesu wymaga dwóch uprawnień: <code>CREATE_INSTANCE</code> na definicji i <code>CREATE</code> na zasobie ProcessInstance. Samo pierwsze nie wystarczyło, a komunikat wymienił dopiero brakujące drugie.</li>
<li>Anna widziała zadanie swojej grupy, chociaż nie miała żadnych uprawnień. Silnik przy tworzeniu zadania sam zakłada autoryzację na zadanie dla kandydatów (w tabeli jeden wiersz typu Task na każde zadanie). Instancji procesu natomiast nie widziała, nawet tej, którą sama uruchomiła.</li>
<li>REST bez filtra uwierzytelniania nie ma użytkownika, a bez użytkownika silnik nie sprawdza autoryzacji. Anonimowe zapytanie widziało zadania i uruchomiło proces mimo włączonych autoryzacji, a podane dane logowania zostały zignorowane.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Autoryzacje bez uwierzytelnienia nic nie dają</b></div><p>Włączenie <code>authorization.enabled</code> ma sens dopiero razem z filtrem uwierzytelniania na <code>/engine-rest</code> i ustawianiem użytkownika w kodzie, który woła Java API w imieniu ludzi. Wątki job executora i kod bez <code>setAuthentication</code> działają zawsze bez ograniczeń.</p></aside>
""",
# 6 Multi-tenancy
f"""
<h3>Ten sam klucz w dwóch tenantach</h3>
{code("text", MT_OUT)}
<p>Po wdrożeniu tego samego procesu dla dwóch tenantów start po samym kluczu przez REST szuka definicji bez tenanta i zwraca 404, a nie błąd o niejednoznaczności. Trzeba użyć ścieżki z <code>/tenant-id/north/</code>. Gdy dołożyłem wersję bez tenanta, ten sam start po kluczu zaczął działać i użył wspólnej definicji. Zachowanie zmienia się więc zależnie od tego, co akurat jest wdrożone, a klient, który zapomni o tenancie, może po cichu trafić do wspólnej wersji procesu.</p>
""",
]

EN = [
# 1
f"""
<h3>The task lifecycle live</h3>
<p>A task with candidate groups from an expression, a due date and a priority computed from the amount went through all <code>TaskService</code> operations:</p>
{code("java", TASK_JAVA)}
{code("text", TASK_OUT)}
<p>A few behaviours are worth remembering.</p>
<ol>
<li>A <code>taskCandidateGroup</code> query skips assigned tasks by default. After anna claimed it, the task disappeared from the group list and came back only with <code>includeAssignedTasks()</code>. An application that shows "all tasks of the department" must keep this in mind.</li>
<li><code>claim</code> protects against double claiming, but <code>setAssignee</code> overwrites the assignment without checking. They are two different tools: the first for users, the second for administrators.</li>
<li>Delegation sets the <code>owner</code> and the PENDING state, and <code>resolveTask</code> hands the task back to the owner. The engine still allowed completing a task in PENDING state, so "returning to the requester" is a convention enforced by the UI, not by the engine.</li>
<li>A due date given as a string must be ISO; "next friday" failed with ENGINE-09027 when the task was created, so inside the start transaction.</li>
</ol>
""",
# 2
f"""
<h3>Validation works only through FormService</h3>
{code("xml", FORM_XML)}
{code("text", FORM_OUT)}
<p>The generated form's validators worked with <code>formService.submitTaskForm</code>: a missing required field and an exceeded maximum ended with <code>FormFieldValidatorException</code>. The message for "abc" names the <code>max</code> validator rather than a type error, which you must account for when showing errors to users. More important, <code>taskService.complete</code>, bypassing the form, completed the task with no validation at all. REST is the same: <code>/task/{{id}}/submit-form</code> without the amount returned 500 with the validation error, while <code>/task/{{id}}/complete</code> with the same data returned 204.</p>
<p>The second experiment concerns Camunda Forms. The key <code>camunda-forms:deployment:missing.form</code> pointed at a file that was not in the deployment. The deployment succeeded, the task was created, and the error appeared only when fetching the form. In Tasklist the user would see a task that cannot be opened.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Validate in the process, not only in the form</b></div><p>If a value is required by the business, also check it in a <code>complete</code> listener or in a step after the task. A form protects only those who use it.</p></aside>
""",
# 3
f"""
<h3>A filter with an expression and its authorizations</h3>
{code("java", FILTER_JAVA)}
{code("text", FILTER_OUT)}
<p>With authorizations enabled, a new filter is visible only to its creator. Anna got an <code>AuthorizationException</code> on the Filter resource, and after a global READ grant the filter started working and returned her group's tasks. The expression <code>${{currentUserGroups()}}</code> needs an authenticated user with at least one group. For a user with no groups, and for a call without authentication, the filter did not return an empty list but the exception "Candidate group list is empty". Tasklist will then show an error instead of an empty list.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Filters in configuration</b></div><p>Company-wide filters are best created by a script at deployment time, together with a READ authorization for the right groups, instead of clicking them together in Tasklist on every environment.</p></aside>
""",
# 4
f"""
<h3>Passwords and the lock after a failed login</h3>
{code("text", ID_OUT)}
<p>The password is stored as salted SHA-512. The password policy is off by default, so the password "1" was accepted without warning. The behaviour after a wrong password is more interesting: the very first mistake set <code>LOCK_EXP_TIME_</code> a few seconds into the future. Further attempts during that time did not increase the counter and returned false, even with the correct password. This is the delay after a failed login: it protects against password guessing, but a script that logs in in a loop with a wrong password locks its own account for growing periods.</p>
<table><thead><tr><th>Setting</th><th>Default in the starter</th><th>What to change in production</th></tr></thead><tbody>
<tr><td>Password policy</td><td>off, "1" accepted</td><td>turn on (<code>enablePasswordPolicy</code>) or use LDAP/SSO</td></tr>
<tr><td>Administrator password</td><td>from <code>camunda.bpm.admin-user</code> in the configuration file</td><td>an environment variable or a secret</td></tr>
<tr><td>Lock after a mistake</td><td>on, a few seconds</td><td>keep; take it into account for technical accounts</td></tr>
</tbody></table>
""",
# 5
f"""
<h3>What anna sees without permissions, and what REST without a filter gives</h3>
{code("text", AUTH_OUT)}
<p>Several things follow from this log that surprise people the first time they enable authorizations.</p>
<ol>
<li>Starting a process needs two permissions: <code>CREATE_INSTANCE</code> on the definition and <code>CREATE</code> on the ProcessInstance resource. The first alone was not enough, and the message named only the missing second one.</li>
<li>Anna saw her group's task although she had no permissions. When creating a task the engine itself adds a task authorization for the candidates (one Task row per task in the table). She did not, however, see the process instance, not even the one she started herself.</li>
<li>REST without an authentication filter has no user, and without a user the engine does not check authorizations. The anonymous request saw tasks and started a process despite authorizations being enabled, and the credentials sent were ignored.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Authorizations without authentication do nothing</b></div><p>Enabling <code>authorization.enabled</code> makes sense only together with an authentication filter on <code>/engine-rest</code> and setting the user in code that calls the Java API on behalf of people. Job executor threads and code without <code>setAuthentication</code> always run without restrictions.</p></aside>
""",
# 6
f"""
<h3>The same key in two tenants</h3>
{code("text", MT_OUT)}
<p>After deploying the same process for two tenants, a start by key alone through REST looks for a definition without a tenant and returns 404, not an ambiguity error. You must use the path with <code>/tenant-id/north/</code>. When I added a version without a tenant, the same start by key began to work and used the shared definition. The behaviour therefore changes depending on what happens to be deployed, and a client that forgets the tenant may silently land in the shared version of the process.</p>
""",
]
