import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


ENV = """
CAMUNDA_SECURITY_INITIALIZATION_USERS_0_USERNAME=demo
CAMUNDA_SECURITY_INITIALIZATION_USERS_0_PASSWORD=demo
CAMUNDA_SECURITY_INITIALIZATION_DEFAULTROLES_ADMIN_USERS_0=demo
CAMUNDA_SECURITY_MULTITENANCY_CHECKSENABLED=true
"""

ROLES_OUT = """
POST /v2/roles/search           -> admin, app-integrations, connectors, readonly-admin, rpa, task-worker
POST /v2/authorizations/search  -> 59 authorizations: admin 23, readonly-admin 21, connectors 7,
                                   task-worker 3, rpa 2, app-integrations 2, demo 1
"""

ANNA_OUT = """
POST /v2/users {"username":"anna","password":"...","name":"Anna"}             -> 201

as anna, no authorizations:
POST /v2/process-instances {"processDefinitionId":"order","tenantId":"brand-north"}
  -> 403 Insufficient permissions to perform operation 'CREATE_PROCESS_INSTANCE' on resource
         'PROCESS_DEFINITION', required resource identifiers are one of '[*, order]'
POST /v2/process-instances/search   -> 200 {"items":[], "totalItems":0}
POST /v2/process-definitions/search -> 200 {"items":[], "totalItems":0}

POST /v2/authorizations {"ownerId":"anna","ownerType":"USER","resourceType":"PROCESS_DEFINITION",
                         "resourceId":"order","permissionTypes":["CREATE_PROCESS_INSTANCE"]}
  start                -> 200
  search               -> 0 instances (she started one herself)
+ "READ_PROCESS_INSTANCE"
  search               -> [brand-north ACTIVE]   (demo sees brand-north and brand-south)
"""

TASK_OUT = """
role task-worker:
  USER_TASK  property assignee        [CLAIM, READ, COMPLETE]
  USER_TASK  property candidateUsers  [CLAIM, READ, COMPLETE]
  USER_TASK  property candidateGroups [CLAIM, READ, COMPLETE]

anna in role task-worker, task T1 assigned to anna, task T2 unassigned:
  search user tasks      -> only T1
  complete T1            -> 204
  GET T2                 -> 403 Unauthorized to perform any of the operations: 'READ_USER_TASK' on
                            'PROCESS_DEFINITION' or 'READ' on 'USER_TASK'
  claim T2 / complete T2 -> 403 ... 'UPDATE_USER_TASK' on resource 'PROCESS_DEFINITION' ...
"""

MT_OUT = """
demo (admin) deploys to brand-north before joining the tenant
  -> 403 Expected to perform operation 'CREATE' on resource 'RESOURCE' for tenant 'brand-north',
         but user is not assigned to this tenant
deploy / start / publish / activate without tenantId
  -> 400 Expected to handle request ... with multi-tenancy enabled, but no tenant identifier was provided.
anna (member of brand-north only) starts "order" in brand-south
  -> 404 Expected to create an instance of process with key '-1', but no such process was found
anna activates jobs for [brand-north, brand-south]
  -> 401 ... user is not authorized. Authorized tenants are '[brand-north]'
anna activates jobs for [brand-north] (member, but no permission on the process)
  -> 200 {"jobs":[]}
message "paid", key X-1, published in brand-north
  -> instance in brand-north moves on, instance with the same key in brand-south keeps waiting
"""

PL = [
# 1
f"""
<h3>Klaster z logowaniem i autoryzacjami na żywo</h3>
<p>Wszystkie obserwacje z tego modułu pochodzą z osobnego klastra 8.10.13 uruchomionego z uwierzytelnianiem basic, włączonymi autoryzacjami i sprawdzaniem tenantów:</p>
{code("properties", ENV)}
<p>Zaraz po starcie klaster ma gotowy zestaw ról i autoryzacji, więc nie zaczyna się od pustej kartki:</p>
{code("text", ROLES_OUT)}
<p>Rola <code>connectors</code> to uprawnienia, których potrzebuje runtime konektorów (między innymi start instancji, publikacja komunikatów i odczyt sekretów), <code>task-worker</code> to typowy pracownik wykonujący zadania, a <code>readonly-admin</code> to wgląd bez prawa zmian. Warto je przejrzeć przed projektowaniem własnych ról: często wystarczy przypisać użytkownika albo klienta do gotowej roli zamiast budować autoryzacje od zera.</p>
""",
# 2
"",
# 3
f"""
<h3>Autoryzacje krok po kroku: przypadek Anny</h3>
<p>Założyłem użytkowniczkę <code>anna</code> bez żadnych uprawnień i dokładałem je po jednym:</p>
{code("text", ANNA_OUT)}
<p>Polecenie bez uprawnienia kończy się 403 z bardzo konkretnym komunikatem: jaka operacja, na jakim typie zasobu i jakie identyfikatory by wystarczyły. Wyszukiwanie bez uprawnienia nie zwraca błędu, tylko pustą listę, dokładnie tak, jak ostrzega ramka powyżej. Ciekawy jest środkowy krok: Anna mogła uruchomić instancję, ale nie mogła jej potem znaleźć. Tworzenie i odczyt to osobne uprawnienia, więc aplikacja, która startuje proces i pokazuje użytkownikowi jego stan, potrzebuje obu.</p>
<p>Zadania użytkownika mają drugi rodzaj autoryzacji: oparte na właściwości zadania, a nie na identyfikatorze zasobu. Tak działa gotowa rola <code>task-worker</code>:</p>
{code("text", TASK_OUT)}
<p>Anna w roli <code>task-worker</code> widziała i kończyła tylko zadanie przypisane do siebie. Do nieprzypisanego zadania nie mogła nawet zajrzeć ani go przejąć, bo przejęcie wymaga uprawnienia na całym procesie. Jeśli zespół ma sam brać zadania z kolejki, zadania muszą mieć grupy kandydatów (moduł 13), a użytkownicy członkostwo w tych grupach. Inaczej kolejka będzie dla nich pusta.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Komunikat 403 jako dokumentacja</b></div><p>Gdy nie wiesz, jakiej autoryzacji brakuje, wykonaj operację jako dany użytkownik i przeczytaj treść 403. Nazwa uprawnienia i typ zasobu z komunikatu to dokładnie to, co trzeba nadać.</p></aside>
""",
# 4
f"""
<h3>Tenanty w praktyce: co odrzuca, a co milczy</h3>
<p>Na tym samym klastrze założyłem tenanty <code>brand-north</code> i <code>brand-south</code>, przypisałem Annę tylko do pierwszego i wdrożyłem procesy do obu:</p>
{code("text", MT_OUT)}
<table>
<thead><tr><th>Obserwacja</th><th>Wniosek</th></tr></thead>
<tbody>
<tr><td>admin bez członkostwa w tenancie nie może do niego wdrażać</td><td>rola admina nie zastępuje przypisania do tenanta; konta techniczne do wdrożeń trzeba dopisać do każdego tenanta</td></tr>
<tr><td>po włączeniu tenantów każde polecenie bez <code>tenantId</code> dostaje 400</td><td>włączenie multi-tenancy na istniejącym systemie wymaga zmiany wszystkich klientów, także tych, które używały tenanta domyślnego</td></tr>
<tr><td>start w cudzym tenancie daje 404, nie 403</td><td>klaster nie zdradza, że proces w ogóle istnieje w innym tenancie</td></tr>
<tr><td>worker bez uprawnień do procesu dostaje pustą listę jobów</td><td>źle skonfigurowany worker nie zgłasza błędu, tylko stoi; patrz na liczbę aktywnych jobów (moduł 11)</td></tr>
</tbody>
</table>
""",
# 5
f"""
<h3>Ślad tenantów fizycznych w API</h3>
<p>Specyfikacja OpenAPI klastra 8.10.13 ma 396 ścieżek, z czego 185 zaczyna się od <code>/physical-tenants/{{physicalTenantId}}/v2/</code> i powtarza zwykłe endpointy <code>/v2/</code>. Na klastrze bez dodatkowej konfiguracji działa tenant fizyczny <code>default</code>: wyszukiwanie przez <code>/physical-tenants/default/v2/process-instances/search</code> zwróciło 200, a przez <code>/physical-tenants/other/...</code> 404. Klient, który od początku pozwala ustawić prefiks ścieżki (oficjalne biblioteki mają do tego osobną właściwość), nie będzie wymagał przeróbek, gdy organizacja przejdzie na tenanty fizyczne.</p>
""",
# 6
f"""
<h3>Sekrety: co sprawdziłem w module 15</h3>
<p>Zachowanie sekretów przetestowałem przy konektorach na tym samym klastrze. Zapis <code>{{{{secrets.CRM_TOKEN}}}}</code> był widoczny w Operate jako nazwa, a wartość pojawiała się tylko w żądaniu wysłanym przez runtime. Literówka w nazwie sekretu kończyła się incydentem, a nie pustym nagłówkiem, co jest dobrą wiadomością. Wyrażenie <code>=camunda.secrets.CRM_TOKEN</code> dało jednak incydent <code>SECRET_RESOLUTION_ERROR</code>, bo ten zapis rozwiązuje sekrety po stronie klastra i wymaga skonfigurowanego tam magazynu sekretów; zmienne środowiskowe runtime'u konektorów mu nie wystarczą. Uprawnienie do odczytu sekretów (<code>SECRET</code> / <code>REVEAL</code>) ma w gotowych rolach tylko rola <code>connectors</code>.</p>
""",
]

EN = [
# 1
f"""
<h3>A cluster with login and authorizations, live</h3>
<p>Every observation in this module comes from a separate 8.10.13 cluster started with basic authentication, authorizations on, and tenant checks enabled:</p>
{code("properties", ENV)}
<p>Right after start, the cluster has a ready set of roles and authorizations, so you do not start from a blank page:</p>
{code("text", ROLES_OUT)}
<p>The <code>connectors</code> role holds the permissions the connector runtime needs (among others starting instances, publishing messages and reading secrets), <code>task-worker</code> is a typical person doing tasks, and <code>readonly-admin</code> gives insight without the right to change anything. Review them before designing your own roles: assigning a user or client to a ready role is often enough, instead of building authorizations from scratch.</p>
""",
# 2
"",
# 3
f"""
<h3>Authorizations step by step: Anna's case</h3>
<p>I created a user <code>anna</code> with no permissions and added them one at a time:</p>
{code("text", ANNA_OUT)}
<p>A command without permission ends in 403 with a very specific message: which operation, on which resource type, and which identifiers would be enough. A search without permission returns no error, just an empty list, exactly as the box above warns. The middle step is interesting: Anna could start an instance but could not find it afterwards. Creating and reading are separate permissions, so an application that starts a process and shows the user its state needs both.</p>
<p>User tasks have a second kind of authorization: based on a property of the task rather than on a resource identifier. This is how the ready-made <code>task-worker</code> role works:</p>
{code("text", TASK_OUT)}
<p>Anna in the <code>task-worker</code> role saw and completed only the task assigned to her. She could not even look at the unassigned task or claim it, because claiming requires a permission on the whole process. If a team should pick tasks from a queue itself, the tasks need candidate groups (module 13) and the users need membership in those groups. Otherwise the queue will be empty for them.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The 403 message as documentation</b></div><p>When you do not know which authorization is missing, perform the operation as that user and read the 403 body. The permission name and resource type in the message are exactly what you need to grant.</p></aside>
""",
# 4
f"""
<h3>Tenants in practice: what is rejected and what stays silent</h3>
<p>On the same cluster I created tenants <code>brand-north</code> and <code>brand-south</code>, assigned Anna to the first one only, and deployed processes to both:</p>
{code("text", MT_OUT)}
<table>
<thead><tr><th>Observation</th><th>Conclusion</th></tr></thead>
<tbody>
<tr><td>an admin without tenant membership cannot deploy to it</td><td>the admin role does not replace tenant assignment; technical deployment accounts must be added to every tenant</td></tr>
<tr><td>with tenants enabled, every command without <code>tenantId</code> gets 400</td><td>enabling multi-tenancy on an existing system means changing all clients, including those that used the default tenant</td></tr>
<tr><td>starting in someone else's tenant gives 404, not 403</td><td>the cluster does not reveal that the process exists in another tenant at all</td></tr>
<tr><td>a worker with no permission on the process gets an empty job list</td><td>a misconfigured worker reports no error, it just idles; watch the number of active jobs (module 11)</td></tr>
</tbody>
</table>
""",
# 5
f"""
<h3>Traces of physical tenants in the API</h3>
<p>The OpenAPI specification of an 8.10.13 cluster has 396 paths, 185 of which start with <code>/physical-tenants/{{physicalTenantId}}/v2/</code> and mirror the ordinary <code>/v2/</code> endpoints. On a cluster without extra configuration the physical tenant <code>default</code> works: a search through <code>/physical-tenants/default/v2/process-instances/search</code> returned 200, and through <code>/physical-tenants/other/...</code> 404. A client that lets you set a path prefix from the start (the official libraries have a separate property for it) will not need rework when the organisation moves to physical tenants.</p>
""",
# 6
f"""
<h3>Secrets: what I verified in module 15</h3>
<p>I tested secret behaviour with connectors on the same cluster. The notation <code>{{{{secrets.CRM_TOKEN}}}}</code> was visible in Operate as a name, and the value appeared only in the request the runtime sent. A typo in the secret name ended in an incident rather than an empty header, which is good news. The expression <code>=camunda.secrets.CRM_TOKEN</code>, however, gave a <code>SECRET_RESOLUTION_ERROR</code> incident, because this notation resolves secrets on the cluster side and requires a secret store configured there; the connector runtime's environment variables are not enough for it. Among the ready-made roles, only <code>connectors</code> has the permission to read secrets (<code>SECRET</code> / <code>REVEAL</code>).</p>
""",
]
