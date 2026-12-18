import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


WAIT_OUT = """
POST /v2/element-instances/wait-states/search  {"filter":{"processInstanceKey":"2251799813685950"}}
{"elementId": "paid", "elementType": "INTERMEDIATE_CATCH_EVENT",
 "details": {"waitStateType": "MESSAGE", "messageName": "paid", "correlationKey": "O-1"}}

GET /v2/process-instances/2251799813685950/statistics/wait-states
{"items": [{"elementId": "paid", "waitingCount": 1}]}
"""

VARS_OUT = """
PUT /v2/element-instances/{process instance}/variables {"variables":{"amount":120,"note":"poprawka"}}
    amount 120 (process)   note "poprawka" (process)
PUT /v2/element-instances/{task charge}/variables {"variables":{"amount":999},"local":true}
PUT /v2/element-instances/{task charge}/variables {"variables":{"amount":130}}
    amount 120 (process)   amount 130 (scope of charge)
"""

SEARCH_JSON = """
POST /v2/process-instances/search
{"filter": {"processDefinitionId": "m18-order",
            "variables": [{"name": "orderId", "value": "\\"O-6\\""}]}}
"""

MOD_OUT = """
POST /v2/process-instances/{key}/modification
{"terminateInstructions": [{"elementInstanceKey": "<charge>"}],
 "activateInstructions":  [{"elementId": "ship"}]}
  -> 204; ship has the input mapping receiptId = receipt.id
     receiptId null (scope of ship)          <- no incident, the worker gets null

{"activateInstructions": [{"elementId": "ship",
   "variableInstructions": [{"variables": {"receipt": {"id": "R-manual"}}}]}], ...}
  -> receipt {"id":"R-manual"} (process), receiptId "R-manual"
"""

MIG_OUT = """
POST /v2/process-instances/{key}/migration {"targetProcessDefinitionKey":"<v2>","mappingInstructions":[]}
  -> 400 "No mappingInstructions provided."
... {"mappingInstructions":[{"sourceElementId":"charge","targetElementId":"chargeCard"}]}
  -> 204, element chargeCard ACTIVE
GET jobs:  type m18-charge   element chargeCard   state MIGRATED   version 2
activation m18-charge-v2  -> {"jobs":[]}
activation m18-charge     -> job 2251799813686291, element chargeCard, version 2
"""

BATCH_OUT = """
POST /v2/process-instances/migration
{"filter": {"processDefinitionKey": "<v1>", "state": "ACTIVE"},
 "migrationPlan": {"targetProcessDefinitionKey": "<v2>",
   "mappingInstructions": [{"sourceElementId": "charge", "targetElementId": "chargeCard"}]}}
-> {"batchOperationKey":"2251799813686339","batchOperationType":"MIGRATE_PROCESS_INSTANCE"}

GET /v2/batch-operations/2251799813686339
{"state":"COMPLETED","operationsTotalCount":9,"operationsCompletedCount":2,"operationsFailedCount":7}

POST /v2/batch-operation-items/search {"filter":{"batchOperationKey":"...","state":"FAILED"}}
FAILED INVALID_STATE: ... no mapping instruction defined for active element with id 'paid'.
FAILED INVALID_STATE: ... no mapping instruction defined for active element with id 'ship'.
"""

AUDIT_OUT = """
POST /v2/audit-logs/search   (cluster with basic auth, user demo)
02:38:07.734Z USER demo RESOURCE         CREATE  SUCCESS
02:38:09.293Z USER demo PROCESS_INSTANCE CREATE  SUCCESS
02:38:10.908Z USER demo VARIABLE         UPDATE  SUCCESS
02:38:10.999Z USER demo PROCESS_INSTANCE SUSPEND SUCCESS
02:38:11.098Z USER demo PROCESS_INSTANCE RESUME  SUCCESS
02:38:11.194Z USER demo PROCESS_INSTANCE CANCEL  SUCCESS
...           USER demo JOB              COMPLETE SUCCESS
"""

PL = [
# 1
f"""
<h3>Stany oczekiwania i edycja zmiennych przez API</h3>
<p>Wszystko, co robi Operate, idzie przez REST API v2, więc każdą obserwację z tego modułu sprawdziłem bez interfejsu, na lokalnym klastrze 8.10.13. Proces testowy był prosty: zadanie <code>charge</code>, czekanie na komunikat <code>paid</code> z kluczem <code>orderId</code>, timer i zadanie <code>ship</code> z mapowaniem <code>receiptId = receipt.id</code>. Lista stanów oczekiwania, nowa w 8.10, ma własne zasoby:</p>
{code("text", WAIT_OUT)}
<p>To dokładnie ta informacja, której dyżurny zwykle szuka w zmiennych: jaki komunikat i z jakim kluczem musi przyjść, żeby instancja ruszyła. Statystyka po elementach odpowiada na pytanie „ile instancji czeka na płatność”.</p>
<p>Edycja zmiennych w Operate to wywołanie <code>PUT /v2/element-instances/{{key}}/variables</code>. Zachowanie przy zakresach potrafi zaskoczyć:</p>
{code("text", VARS_OUT)}
<p>Zapis z <code>local: true</code> na zadaniu utworzył kopię <code>amount</code> w zakresie zadania. Następny zapis bez <code>local</code> nie trafił już do zmiennej procesu, tylko do najbliższej istniejącej, czyli tej kopii. Proces dalej widział 120. Jeśli w Operate poprawiasz zmienną, upewnij się, w którym zakresie ją edytujesz, bo kopia lokalna przesłania wartość procesu dla wszystkiego, co działa w tym zadaniu.</p>
""",
# 2
f"""
<h3>Wyszukiwanie po zmiennej to porównanie JSON</h3>
<p>Filtr po zmiennej w API porównuje wartość zapisaną jako JSON. Tekst trzeba więc podać razem z cudzysłowami:</p>
{code("json", SEARCH_JSON)}
<p>Wartość <code>O-6</code> bez cudzysłowów nie pasuje do niczego, bo zmienna tekstowa jest przechowywana jako <code>"O-6"</code>. Liczba 450 to po prostu <code>"450"</code>. Moduł 13 pokazał podobne ograniczenie przy zadaniach użytkownika: filtr zmiennych procesu obsługuje tylko równość. Do szukania po fragmencie albo po zakresie lepszy jest Business ID ustawiany przy starcie albo osobny indeks w aplikacji.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Opóźnienie widoku</b></div><p>Na tym klastrze nowa instancja pojawiała się w wyszukiwaniu po 0,4 do 1 sekundy. Skrypt, który uruchamia instancję i od razu jej szuka, powinien ponawiać zapytanie, a nie uznawać pusty wynik za błąd.</p></aside>
""",
# 3
f"""
<h3>Modyfikacja i migracja na żywej instancji</h3>
<p>Modyfikacja, która przesuwa token przez krok produkujący dane, nie zgłasza błędu. Przesunąłem instancję z <code>charge</code> prosto na <code>ship</code>:</p>
{code("text", MOD_OUT)}
<p>Mapowanie wejścia z wyrażeniem <code>receipt.id</code> na nieistniejącej zmiennej dało null bez incydentu, więc worker wysyłki dostałby pusty numer pokwitowania. Zmienne, które wytworzyłby pominięty krok, trzeba podać w <code>variableInstructions</code>. Bez wskazania zakresu trafiają do procesu.</p>
<p>Migrację sprawdziłem na drugiej wersji procesu, w której zadanie <code>charge</code> nazywa się <code>chargeCard</code> i ma nowy typ joba <code>m18-charge-v2</code>:</p>
{code("text", MIG_OUT)}
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Job po migracji zachowuje stary typ</b></div><p>Instancja przeszła na wersję 2, ale istniejący job dalej miał typ <code>m18-charge</code>. Nowy worker go nie widział, a odebrał go stary worker, już z elementem <code>chargeCard</code> i wersją 2. Jeśli migracja zmienia typ zadania, stary worker musi działać do czasu obsłużenia przeniesionych jobów. Inną drogą jest modyfikacja, która anuluje element i aktywuje go od nowa: wtedy powstaje nowy job z nowym typem.</p></aside>
<p>Operate proponuje w kreatorze mapowanie elementów o tych samych id. API tego nie robi: każdy aktywny element musi mieć jawną instrukcję, także <code>paid</code> i <code>ship</code>, które w obu wersjach mają te same id. Skutki widać w następnej lekcji.</p>
""",
# 4
f"""
<h3>Operacja zbiorcza z błędami i wstrzymywanie</h3>
<p>Uruchomiłem migrację filtrem na wszystkich aktywnych instancjach wersji 1, z mapowaniem tylko dla <code>charge</code>:</p>
{code("text", BATCH_OUT)}
<p>Operacja ma stan COMPLETED, choć 7 z 9 pozycji się nie udało. COMPLETED znaczy „przetworzono wszystko”, a nie „wszystko się udało”. Runbook musi więc sprawdzać <code>operationsFailedCount</code> i przeglądać pozycje FAILED, zamiast patrzeć tylko na stan. Wstrzymanie 20 instancji filtrem zajęło 21 ms i skończyło się bez błędów.</p>
<p>Wstrzymanie (8.10) sprawdziłem na każdym rodzaju oczekiwania:</p>
<table>
<thead><tr><th>Co się dzieje w czasie wstrzymania</th><th>Wynik</th></tr></thead>
<tbody>
<tr><td>worker kończy job aktywowany przed wstrzymaniem</td><td>409 „the process instance is suspended”; po wznowieniu ten sam klucz kończy się poprawnie (204)</td></tr>
<tr><td>worker pyta o nowe joby</td><td>joby wstrzymanych instancji nie są wydawane</td></tr>
<tr><td>korelacja komunikatu</td><td>404, subskrypcja jest niewidoczna</td></tr>
<tr><td>publikacja komunikatu z TTL</td><td>komunikat czeka i koreluje zaraz po wznowieniu</td></tr>
<tr><td>publikacja bez TTL</td><td>komunikat ginie, instancja czeka dalej po wznowieniu</td></tr>
<tr><td>timer mija w czasie wstrzymania</td><td>odpala w niecałą sekundę po wznowieniu</td></tr>
<tr><td>edycja zmiennych</td><td>działa (204)</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Worker widzi 409</b></div><p>Worker, który trzyma job w chwili wstrzymania, dostaje przy kończeniu 409. Jeśli potraktuje to jak błąd biznesowy i zgłosi niepowodzenie, zmarnuje ponowienie, a jeśli zignoruje, job wróci po timeoucie. Przed planowanym wstrzymaniem lepiej zatrzymać workery danego typu albo dać im obsługę tego kodu.</p></aside>
""",
# 5
f"""
<h3>Co naprawdę trafia do dziennika audytu</h3>
<p>Na klastrze z niezabezpieczonym API dziennik audytu był pusty mimo kilkudziesięciu operacji: wpisy powstają tylko dla działań uwierzytelnionego aktora. Na drugim klastrze z logowaniem basic auth te same operacje wykonane jako użytkownik <code>demo</code> dały taki obraz:</p>
{code("text", AUDIT_OUT)}
<table>
<thead><tr><th>Zapisane</th><th>Niezapisane w moich próbach</th></tr></thead>
<tbody>
<tr><td>wdrożenie, start, wstrzymanie, wznowienie, anulowanie instancji</td><td>odrzucone polecenia, na przykład próba usunięcia aktywnej instancji (409)</td></tr>
<tr><td>zmiana zmiennej, ale bez starej i nowej wartości</td><td>korelacja komunikatu</td></tr>
<tr><td>zakończenie joba przez workera</td><td>wartości zmiennych</td></tr>
</tbody>
</table>
<p>Dziennik odpowiada więc na pytanie „kto i kiedy zmienił zmienną w tej instancji”, ale nie „z jakiej wartości na jaką”. Jeśli audytor wymaga wartości, trzeba je zapisać osobno, na przykład w zadaniu procesu, które loguje korektę.</p>
<p>Usuwanie historii też ma swoje zasady: <code>POST /v2/process-instances/{{key}}/deletion</code> na aktywnej instancji dało 409, po anulowaniu 204, a instancja zniknęła z wyszukiwania po około 3 sekundach, bo usuwanie działa w tle.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Konto techniczne bez nazwiska</b></div><p>Skrypty naprawcze uruchamiane ze wspólnego konta technicznego zostawiają w dzienniku jedno nazwisko dla wszystkich. Osobne konta klientów dla każdego runbooka albo uruchamianie skryptów z tokenem osoby dyżurnej sprawiają, że dziennik mówi coś użytecznego.</p></aside>
""",
]

EN = [
# 1
f"""
<h3>Wait states and editing variables through the API</h3>
<p>Everything Operate does goes through REST API v2, so I checked every observation in this module without the UI, on a local 8.10.13 cluster. The test process was simple: a <code>charge</code> task, waiting for a <code>paid</code> message keyed by <code>orderId</code>, a timer, and a <code>ship</code> task with the mapping <code>receiptId = receipt.id</code>. The wait-state list, new in 8.10, has its own resources:</p>
{code("text", WAIT_OUT)}
<p>This is exactly the information an on-call engineer usually digs for in variables: which message, with which key, must arrive for the instance to move. The per-element statistics answer "how many instances are waiting for payment".</p>
<p>Editing variables in Operate is a call to <code>PUT /v2/element-instances/{{key}}/variables</code>. Its behaviour with scopes can surprise you:</p>
{code("text", VARS_OUT)}
<p>The write with <code>local: true</code> on the task created a copy of <code>amount</code> in the task's scope. The next write without <code>local</code> no longer reached the process variable, only the nearest existing one, which was that copy. The process still saw 120. When you fix a variable in Operate, make sure which scope you are editing, because a local copy shadows the process value for everything running in that task.</p>
""",
# 2
f"""
<h3>Searching by variable compares JSON</h3>
<p>The variable filter in the API compares the value stored as JSON, so text must be given with its quotes:</p>
{code("json", SEARCH_JSON)}
<p>The value <code>O-6</code> without quotes matches nothing, because a text variable is stored as <code>"O-6"</code>. The number 450 is simply <code>"450"</code>. Module 13 showed a similar limit for user tasks: the process-variable filter supports only equality. For searching by a fragment or a range, a Business ID set at start or a separate index in your application works better.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>View lag</b></div><p>On this cluster a new instance appeared in search after 0.4 to 1 second. A script that starts an instance and immediately searches for it should retry the query, not treat an empty result as an error.</p></aside>
""",
# 3
f"""
<h3>Modification and migration on a live instance</h3>
<p>A modification that moves the token past a step that produces data raises no error. I moved an instance from <code>charge</code> straight to <code>ship</code>:</p>
{code("text", MOD_OUT)}
<p>The input mapping with the expression <code>receipt.id</code> on a missing variable gave null without an incident, so the shipping worker would get an empty receipt number. Variables the skipped step would have produced must be supplied in <code>variableInstructions</code>. Without a scope they go to the process.</p>
<p>I tested migration with a second process version in which the <code>charge</code> task is called <code>chargeCard</code> and has a new job type, <code>m18-charge-v2</code>:</p>
{code("text", MIG_OUT)}
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A migrated job keeps its old type</b></div><p>The instance moved to version 2, but the existing job still had type <code>m18-charge</code>. The new worker did not see it; the old worker picked it up, already with element <code>chargeCard</code> and version 2. If a migration changes a task's type, the old worker must keep running until the migrated jobs are done. Another way is a modification that cancels the element and activates it again: that creates a new job with the new type.</p></aside>
<p>Operate's wizard proposes mappings for elements with the same ids. The API does not: every active element needs an explicit instruction, including <code>paid</code> and <code>ship</code>, which have the same ids in both versions. The next lesson shows the consequences.</p>
""",
# 4
f"""
<h3>A batch operation with failures, and suspension</h3>
<p>I ran a migration by filter on all active version 1 instances, with a mapping for <code>charge</code> only:</p>
{code("text", BATCH_OUT)}
<p>The operation is COMPLETED although 7 of 9 items failed. COMPLETED means "everything was processed", not "everything succeeded". A runbook must therefore check <code>operationsFailedCount</code> and review the FAILED items instead of looking only at the state. Suspending 20 instances by filter took 21 ms and finished without errors.</p>
<p>I tested suspension (8.10) against every kind of waiting:</p>
<table>
<thead><tr><th>What happens during suspension</th><th>Result</th></tr></thead>
<tbody>
<tr><td>a worker completes a job activated before the suspension</td><td>409 "the process instance is suspended"; after resuming, the same key completes fine (204)</td></tr>
<tr><td>a worker asks for new jobs</td><td>jobs of suspended instances are not handed out</td></tr>
<tr><td>message correlation</td><td>404, the subscription is invisible</td></tr>
<tr><td>message published with a TTL</td><td>the message waits and correlates right after resuming</td></tr>
<tr><td>message published without a TTL</td><td>the message is lost; the instance keeps waiting after resuming</td></tr>
<tr><td>a timer falls due during suspension</td><td>fires less than a second after resuming</td></tr>
<tr><td>editing variables</td><td>works (204)</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The worker sees 409</b></div><p>A worker holding a job when the instance is suspended gets 409 on completion. If it treats this as a business error and reports a failure, it wastes a retry; if it ignores it, the job comes back after the timeout. Before a planned suspension, stop the workers of that type or teach them to handle this code.</p></aside>
""",
# 5
f"""
<h3>What really goes into the audit log</h3>
<p>On the cluster with an unprotected API the audit log stayed empty despite dozens of operations: entries are created only for actions of an authenticated actor. On a second cluster with basic auth, the same operations performed as user <code>demo</code> gave this picture:</p>
{code("text", AUDIT_OUT)}
<table>
<thead><tr><th>Recorded</th><th>Not recorded in my tests</th></tr></thead>
<tbody>
<tr><td>deployment, start, suspend, resume, cancel of an instance</td><td>rejected commands, for example an attempt to delete an active instance (409)</td></tr>
<tr><td>a variable change, but without the old and new value</td><td>message correlation</td></tr>
<tr><td>job completion by a worker</td><td>variable values</td></tr>
</tbody>
</table>
<p>So the log answers "who changed a variable in this instance and when", but not "from what value to what". If an auditor needs the values, record them separately, for example in a process task that logs the correction.</p>
<p>Deleting history has its own rules too: <code>POST /v2/process-instances/{{key}}/deletion</code> on an active instance gave 409, after cancelling it gave 204, and the instance disappeared from search after about 3 seconds, because deletion runs in the background.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>A technical account with no name</b></div><p>Repair scripts run from a shared technical account leave one name in the log for everybody. Separate client accounts per runbook, or running scripts with the on-call person's token, make the log say something useful.</p></aside>
""",
]
