M = dict(
n=9, t="User tasks, formularze, tożsamość i autoryzacje", short="User tasks i dostęp", track="Java Developer + Admin",
intro="Cykl życia zadania użytkownika, rodzaje formularzy, Tasklist i filtry, IdentityService (DB, LDAP, SSO/Keycloak), model autoryzacji i multi-tenancy.",
lessons=[
("User task i jego cykl życia", r"""
<pre><code class="language-xml">&lt;bpmn:userTask id=&quot;ApproveInvoice&quot; name=&quot;Zatwierdź fakturę&quot;
   camunda:candidateGroups=&quot;accounting,${department}&quot;
   camunda:candidateUsers=&quot;anna,piotr&quot;
   camunda:dueDate=&quot;${invoice.dueDate}&quot;
   camunda:followUpDate=&quot;${dateTime().plusDays(1).toDate()}&quot;
   camunda:priority=&quot;${amount &gt; 10000 ? 80 : 50}&quot;
   camunda:formKey=&quot;camunda-forms:deployment:approve-invoice.form&quot;/&gt;
</code></pre>
<p>Właściwości taska: <code>assignee</code> (wykonawca), <code>owner</code> (właściciel przy delegacji), <strong>candidate users/groups</strong> (kto może się przypisać, tabela <code>ACT_RU_IDENTITYLINK</code>), <code>dueDate</code> (termin), <code>followUpDate</code> (kiedy pokazać/wrócić – używane w filtrach), <code>priority</code> (domyślnie 50), <code>formKey</code>, zmienne lokalne.</p>
<p>Cykl życia i API:</p>
<pre><code class="language-java">taskService.claim(taskId, &quot;anna&quot;);          // przypisz siebie (rzuci wyjątek, jeśli ktoś już ma)
taskService.setAssignee(taskId, &quot;piotr&quot;);   // przypisz bez kontroli
taskService.claim(taskId, null);            // „unclaim”
taskService.delegateTask(taskId, &quot;ewa&quot;);    // owner=anna, assignee=ewa, delegationState=PENDING
taskService.resolveTask(taskId);            // wraca do ownera, delegationState=RESOLVED
taskService.complete(taskId, vars);         // proces idzie dalej (synchronicznie do wait state!)
taskService.createComment(taskId, piId, &quot;Brak podpisu&quot;);
taskService.createAttachment(...);
taskService.handleBpmnError(taskId, &quot;REJECTED&quot;);       // błąd BPMN z user taska (nowsze 7.x)
taskService.handleEscalation(taskId, &quot;NEEDS_REVIEW&quot;);
</code></pre>
<p>Uwagi z praktyki:</p>
<ul>
<li><strong><code>claim</code> vs <code>setAssignee</code></strong>: claim sprawdza, czy task nie jest już przypisany (<code>TaskAlreadyClaimedException</code>) – właściwe dla UI; <code>setAssignee</code> – dla przydziału systemowego.</li>
<li>Kandydaci to <strong>grupy z IdentityService</strong> (lub ze źródła tożsamości, np. LDAP). Literówka w nazwie grupy = zadanie, którego nikt nie widzi.</li>
<li><code>complete</code> uruchamia dalszą część procesu w wątku żądania – błąd w kolejnym service tasku blokuje ukończenie zadania (stąd <code>asyncAfter</code> na user taskach przed integracjami).</li>
<li>Standalone tasks (<code>taskService.newTask()</code>) – zadania bez procesu; rzadko używane.</li>
</ul>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>User task w C8 to od 8.5 natywny element silnika (<strong>Camunda user task</strong>, wcześniej job-based user task z typem <code>io.camunda.zeebe:userTask</code>). Przydział: <code>zeebe:assignmentDefinition</code> (assignee, candidateGroups, candidateUsers), terminy: <code>zeebe:taskSchedule</code> (dueDate, followUpDate). API zadań to Orchestration Cluster REST API / Tasklist API. Pojęcie delegacji (owner/delegationState) nie istnieje.</p></aside>
"""),
("Formularze", r"""
<p>C7 miała kilka generacji formularzy – w starszych projektach często spotyka się więcej niż jedną.</p>
<table>
<thead>
<tr>
<th>Rodzaj</th>
<th><code>formKey</code></th>
<th>Opis</th>
</tr>
</thead>
<tbody>
<tr>
<td><strong>Embedded forms</strong></td>
<td><code>embedded:app:forms/approve.html</code> lub <code>embedded:deployment:approve.html</code></td>
<td>HTML z atrybutami <code>cam-variable-name</code>, <code>cam-variable-type</code>, JS przez <code>camForm</code> (AngularJS). Wyświetlane w Tasklist. Długo najpopularniejsze.</td>
</tr>
<tr>
<td><strong>Generated task forms</strong></td>
<td>brak (definicja w <code>camunda:formData</code>)</td>
<td>pola zdefiniowane w BPMN (<code>camunda:formField id type label</code> + walidatory <code>required</code>, <code>minlength</code>…). Proste, ograniczone.</td>
</tr>
<tr>
<td><strong>Camunda Forms</strong></td>
<td><code>camunda-forms:deployment:approve.form</code> lub <code>camunda:formRef</code> + binding</td>
<td>formularze JSON budowane w Modelerze (od 7.15), wspólny format z C8.</td>
</tr>
<tr>
<td><strong>External task forms</strong></td>
<td><code>app:approve-invoice</code> / dowolny URL</td>
<td>Tasklist tylko linkuje do zewnętrznej aplikacji.</td>
</tr>
<tr>
<td><strong>Własny frontend</strong></td>
<td>dowolny</td>
<td>własna aplikacja (React/Angular) korzystająca z REST <code>/task</code>. <strong>Najczęstsze w dużych firmach.</strong></td>
</tr>
</tbody>
</table>
<p>Przykład embedded form:</p>
<pre><code class="language-html">&lt;form role=&quot;form&quot; name=&quot;approveForm&quot;&gt;
  &lt;input type=&quot;text&quot; cam-variable-name=&quot;invoiceNumber&quot; cam-variable-type=&quot;String&quot; readonly&gt;
  &lt;input type=&quot;checkbox&quot; cam-variable-name=&quot;approved&quot; cam-variable-type=&quot;Boolean&quot;&gt;
  &lt;script cam-script type=&quot;text/form-script&quot;&gt;
    camForm.on('submit', function(evt) { /* walidacja */ });
  &lt;/script&gt;
&lt;/form&gt;
</code></pre>
<p>Własny Tasklist przez REST to typowy obraz: <code>GET /task?candidateGroup=...&amp;assignee=...</code>, <code>GET /task/{id}/form-variables</code>, <code>POST /task/{id}/claim</code>, <code>POST /task/{id}/complete</code>. Wiele organizacji budowało własne „skrzynki zadań” zintegrowane z resztą systemu.</p>
"""),
("Tasklist i filtry", r"""
<p>Tasklist pokazuje zadania przez <strong>filtry</strong> – zapisane zapytania o zadania (<code>ACT_RU_FILTER</code>):</p>
<ul>
<li>kryteria (np. candidate group = <code>${currentUserGroups()}</code>, assignee = <code>${currentUser()}</code>, due date przed <code>${now()}</code>),</li>
<li>zmienne wyświetlane na liście,</li>
<li>kolor, priorytet, automatyczne odświeżanie,</li>
<li>uprawnienia (filtr widoczny dla grup/użytkowników przez autoryzacje na zasobie Filter).</li>
</ul>
<p>Spring Boot starter może utworzyć domyślny filtr: <code>camunda.bpm.filter.create: "All tasks"</code>.</p>
"""),
("Tożsamość: IdentityService, LDAP, SSO", r"""
<p><strong>Domyślnie</strong> użytkownicy, grupy i członkostwa są w bazie silnika (<code>ACT_ID_*</code>), zarządzane w Admin. Hasła hashowane (SHA-512 + sól w nowszych wersjach). Spring Boot: <code>camunda.bpm.admin-user</code> tworzy admina przy starcie, grupa <strong><code>camunda-admin</code></strong> ma pełne uprawnienia.</p>
<p>Integracje z firmową tożsamością:</p>
<ul>
<li><strong>LDAP Identity Provider Plugin</strong> (<code>LdapIdentityProviderPlugin</code>) – silnik czyta użytkowników i grupy z LDAP/AD (tylko odczyt; zarządzanie w Admin wyłączone). Dodatkowo <code>AdministratorAuthorizationPlugin</code> nadaje uprawnienia administratora wybranej grupie/użytkownikowi z LDAP.</li>
<li><strong>SSO dla webappów</strong> – webappy mają własne logowanie formularzem. SSO wymagało: filtra uwierzytelniającego (<code>ContainerBasedAuthenticationFilter</code>) z własnym <code>AuthenticationProvider</code>, który czyta użytkownika z kontekstu (np. Spring Security, nagłówek z reverse proxy).</li>
<li><strong>Keycloak</strong> – popularny community plugin <em>Keycloak Identity Provider</em> (czyta użytkowników/grupy z Keycloak przez Admin API) + Spring Security OAuth2 dla logowania. W nowszych wersjach (7.20+) Camunda dodała oficjalną integrację <strong>Spring Security OAuth2</strong> dla webappów w Spring Boot.</li>
<li><strong>Azure AD / Entra ID</strong> – zwykle przez OAuth2/OIDC (Spring Security) + własny identity provider (lub synchronizacja grup), bo plugin LDAP nie obsługuje Entra natywnie.</li>
</ul>
<pre><code class="language-java">// w kodzie (np. filtr HTTP / kontroler) – ustawienie kontekstu użytkownika dla autoryzacji
identityService.setAuthentication(&quot;anna&quot;, List.of(&quot;accounting&quot;), List.of(&quot;tenant-pl&quot;));
try { taskService.complete(taskId); } finally { identityService.clearAuthentication(); }
</code></pre>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>Identity w C8 od początku opiera się o OIDC: do 8.7 przez <strong>Management Identity + Keycloak</strong> (domyślnie dołączony do Helm charta), od 8.8 Orchestration Cluster ma własne Identity z autoryzacjami i może korzystać z zewnętrznego IdP (Entra ID, Okta, Keycloak) bezpośrednio. Pluginy identity C7 nie mają odpowiednika.</p></aside>
"""),
("Autoryzacje", r"""
<p>Domyślnie <strong>wyłączone</strong> – każdy zalogowany w webappach widzi wszystko, a API Java nie sprawdza uprawnień. Włączenie: <code>camunda.bpm.authorization.enabled: true</code>.</p>
<p>Model: <strong>autoryzacja = (typ, użytkownik/grupa, zasób, ID zasobu, uprawnienia)</strong>.</p>
<ul>
<li><strong>Typy:</strong> <code>GLOBAL</code> (dla wszystkich, <code>*</code>), <code>GRANT</code> (nadaj), <code>REVOKE</code> (odbierz).</li>
<li><strong>Zasoby (przykłady):</strong> Application (dostęp do Cockpit/Tasklist/Admin), Process Definition, Process Instance, Task, Historic Process Instance, Historic Task, Deployment, Decision Definition, Filter, Batch, User, Group, Tenant, Authorization, System.</li>
<li><strong>Uprawnienia (przykłady):</strong> <code>READ</code>, <code>UPDATE</code>, <code>CREATE</code>, <code>DELETE</code>, <code>ACCESS</code>, <code>CREATE_INSTANCE</code>, <code>READ_INSTANCE</code>, <code>UPDATE_INSTANCE</code>, <code>READ_TASK</code>, <code>UPDATE_TASK</code>, <code>TASK_WORK</code>, <code>TASK_ASSIGN</code>, <code>READ_HISTORY</code>.</li>
<li>ID zasobu: konkretne (np. klucz definicji <code>order-process</code>) lub <code>*</code>.</li>
</ul>
<pre><code class="language-java">Authorization auth = authorizationService.createNewAuthorization(AUTH_TYPE_GRANT);
auth.setGroupId(&quot;accounting&quot;);
auth.setResource(Resources.PROCESS_DEFINITION);
auth.setResourceId(&quot;invoice-process&quot;);
auth.addPermission(ProcessDefinitionPermissions.READ);
auth.addPermission(ProcessDefinitionPermissions.CREATE_INSTANCE);
authorizationService.saveAuthorization(auth);
</code></pre>
<p>Zachowania, które trzeba znać:</p>
<ul>
<li>Sprawdzanie działa tylko, gdy w kontekście jest <strong>uwierzytelniony użytkownik</strong> (<code>setAuthentication</code>). Kod systemowy (np. delegat w jobie) działa bez użytkownika → bez sprawdzeń.</li>
<li>Assignee i kandydaci dostają <strong>domyślne uprawnienia do taska</strong> (np. <code>TASK_WORK</code> / <code>UPDATE</code>).</li>
<li>Autoryzacje mają koszt – zapytania (np. lista zadań) dostają dodatkowe JOIN-y z <code>ACT_RU_AUTHORIZATION</code>. Przy tysiącach wpisów potrafią spowolnić Tasklist.</li>
<li>REVOKE ma pierwszeństwo przed GRANT; uprawnienia użytkownika przed grupowymi.</li>
</ul>
"""),
("Multi-tenancy", r"""
<p>Dwa podejścia:</p>
<ol>
<li><strong>Jeden silnik, tenant identifiers</strong> – deployment, definicje, instancje, taski mają <code>TENANT_ID_</code>. Użytkownik należy do tenantów (<code>ACT_ID_TENANT_MEMBER</code>), silnik filtruje dane (<em>tenant check</em>). Wspólne definicje dla wielu tenantów: deployment bez tenanta + <code>TenantIdProvider</code> przypisujący tenanta instancji przy starcie.</li>
<li><strong>Silnik/schemat na tenanta</strong> – pełna izolacja danych (osobne bazy/schematy, osobne silniki w jednej aplikacji lub osobne wdrożenia). Droższe operacyjnie, ale prostsze dla wymagań regulacyjnych.</li>
</ol>
<pre><code class="language-java">repositoryService.createDeployment().tenantId(&quot;tenant-pl&quot;).addClasspathResource(&quot;order.bpmn&quot;).deploy();
runtimeService.createProcessInstanceByKey(&quot;order-process&quot;).processDefinitionTenantId(&quot;tenant-pl&quot;).execute();
</code></pre>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>Multi-tenancy od 8.3 (Self-Managed) – tenant ID na deploymentach, instancjach i jobach, workery subskrybują konkretne tenanty. Koncepcyjnie odpowiada wariantowi 1.</p></aside>
"""),
],
quiz=[
("Czym różni się taskService.claim od setAssignee?", ["claim sprawdza, czy task nie ma już assignee (rzuca TaskAlreadyClaimedException); setAssignee nadpisuje bez kontroli", "claim działa tylko w Tasklist", "setAssignee wymaga autoryzacji, claim nie", "Niczym"], 0, "Claim modeluje „biorę to zadanie” i chroni przed wyścigiem dwóch użytkowników."),
("Autoryzacje są włączone, ale JavaDelegate w jobie wywołuje runtimeService bez problemu. Dlaczego?", ["Delegaty mają zawsze uprawnienia administratora", "Sprawdzanie autoryzacji działa tylko, gdy w kontekście jest uwierzytelniony użytkownik – job Job Executora go nie ma", "Autoryzacje nie dotyczą RuntimeService", "To błąd konfiguracji"], 1, "Authorization checks są wykonywane dla bieżącej Authentication. Kod systemowy bez użytkownika nie jest sprawdzany."),
("Jaki rodzaj formularza C7 korzysta z atrybutów cam-variable-name?", ["Camunda Forms", "Embedded forms (HTML w Tasklist)", "Generated forms", "External forms"], 1, "Embedded forms to HTML z atrybutami cam-* i API camForm, renderowane w Tasklist (AngularJS)."),
("Firma chce logowania do Cockpitu przez Keycloak/Entra ID. Jak to zwykle robiono w C7?", ["Wystarczy włączyć opcję sso=true", "Spring Security OAuth2/OIDC + filtr uwierzytelniający webappów (własny AuthenticationProvider lub oficjalna integracja 7.20+), a dla użytkowników/grup – identity provider plugin (np. Keycloak) lub synchronizacja", "Przez plugin LDAP", "Nie da się"], 1, "Webappy C7 mają własne logowanie. SSO wymaga podpięcia uwierzytelnienia z kontekstu (OAuth2) i źródła grup dla autoryzacji i kandydatów zadań."),
("Co oznacza followUpDate na user tasku?", ["Termin, po którym task jest automatycznie zamykany", "Datę, kiedy warto wrócić do zadania – używaną głównie w filtrach Tasklisty", "Datę utworzenia taska", "Termin eskalacji przez timer"], 1, "followUpDate nie ma zachowania wykonawczego. To atrybut organizacyjny wykorzystywany w filtrach i sortowaniu."),
],
mins=[6, 4, 4, 5, 4, 4],
qmin=3,
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm09_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
M['mins'] = [n + _X['extra'](_X['PL'][i]) for i, n in enumerate(M['mins'])]
