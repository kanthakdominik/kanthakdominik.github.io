M = dict(
n=20, t="Powtórka: ściąga, słowniczek i egzamin końcowy", short="Powtórka i egzamin", track="Review",
intro="Jedna strona z najważniejszymi rzeczami do szybkiego odświeżenia, słowniczek pojęć C7 i egzamin końcowy z całego kursu.",
lessons=[
("Ściąga: 25 rzeczy, które trzeba wiedzieć", r"""
<ol>
<li>C7 = <strong>biblioteka</strong> Java + relacyjna baza; węzły bezstanowe, klaster przez wspólną bazę.</li>
<li>Wykonanie <strong>synchroniczne do wait state</strong>, jedna transakcja; wyjątek = rollback do ostatniego save pointu.</li>
<li><strong>Wait states</strong>: user/receive task, catch events, event-based gateway, external task, async continuation.</li>
<li><strong><code>asyncBefore</code></strong> przed integracjami, <strong><code>asyncAfter</code></strong> po operacjach nieidempotentnych; <code>exclusive=true</code> serializuje joby instancji.</li>
<li><strong>Wspólna transakcja ze Springiem</strong> – delegat może atomowo zapisać encję i przesunąć proces.</li>
<li><strong>Optimistic locking</strong> (<code>REV_</code>) → <code>OptimisticLockingException</code> przy równoległych joinach, korelacjach; async na joinie.</li>
<li><strong>Job Executor</strong>: akwizycja z <code>ACT_RU_JOB</code>, lock 5 min, pula 3/10/3; deployment-aware w klastrach heterogenicznych.</li>
<li><strong>Retry</strong>: 3 próby domyślnie, <code>failedJobRetryTimeCycle</code> (<code>R5/PT10M</code> lub <code>PT1M,PT5M</code>), potem <strong>incydent</strong>.</li>
<li><strong>External task</strong>: fetchAndLock, lockDuration, long polling, retries ustala worker, at-least-once; <code>complete</code> wykonuje dalszy proces synchronicznie.</li>
<li><strong>Delegaty</strong>: <code>class</code> (nowa instancja co wykonanie), <code>delegateExpression</code> (bean – singleton, bez stanu), <code>expression</code>, <code>external</code>.</li>
<li><strong>Listenery</strong>: execution (start/end/take), task (create/assignment/update/complete/delete/timeout).</li>
<li><strong>Zmienne</strong>: scope i propagacja, <code>setVariableLocal</code>, input/output izoluje scope, transient variables.</li>
<li><strong>Serializacja</strong>: JSON przez Spin; Java serialization wyłączona od 7.9 (blokada dotyczy REST, API Javy nadal zapisze format JAVA, moduł 5); uwaga na zmiany klas i rozmiar; limit ~4000 znaków dla string.</li>
<li><strong>JUEL</strong> w modelu (<code>${}</code>), dostęp do beanów; DMN z FEEL (feel-scala od 7.13).</li>
<li><strong>Korelacja</strong>: <code>correlate()</code> = dokładnie jedno dopasowanie; <strong>brak buforowania</strong>; wyścig send/receive; <code>correlateAll()</code> gubi po cichu.</li>
<li><strong>BpmnError</strong> = biznes, bez rollbacku; wyjątek = technika, rollback/retry/incydent; niezłapany BpmnError cicho kończy ścieżkę.</li>
<li><strong>Kompensacja</strong> cofa ukończone kroki z handlerem w odwrotnej kolejności, jeden po drugim (w C8 równolegle) – SAGA w BPMN; transaction subprocess + cancel tylko w C7.</li>
<li><strong>Wersjonowanie</strong>: instancje zostają na swojej wersji; side-by-side vs <strong>migracja</strong> (MigrationPlan); nowy deploy usuwa timer start joby starej wersji.</li>
<li><strong>Modyfikacja instancji</strong> do przestawiania tokenów; <strong>restart</strong> z historii; <strong>suspension</strong>.</li>
<li><strong>Historia</strong>: none/activity/audit/full (starter: full); <strong>TTL wymagany od 7.20</strong>; removal-time-based cleanup w oknie czasowym.</li>
<li><strong>Baza</strong>: READ COMMITTED; MSSQL <code>READ_COMMITTED_SNAPSHOT ON</code>; upgrade skryptami minor po minorze; Liquibase od 7.16.</li>
<li><strong>REST <code>/engine-rest</code> domyślnie bez uwierzytelniania</strong>; autoryzacje domyślnie wyłączone; webappy na sesji HTTP (sticky sessions).</li>
<li><strong>Testy</strong>: silnik in-memory, <code>@Deployment</code>, camunda-bpm-assert (<code>isWaitingAt</code>, <code>execute(job())</code>, <code>complete(task())</code>), mocki, coverage.</li>
<li><strong>Rozszerzenia</strong>: <code>ProcessEnginePlugin</code>, <code>BpmnParseListener</code>, <code>IncidentHandler</code>, <code>HistoryEventHandler</code>, eventing bridge Springa.</li>
<li><strong>Cykl życia</strong>: ostatni minor 7.24 (X 2025), CE EOL, EE do IV 2030 → migracja do C8 (drain out, Data Migrator, OpenRewrite).</li>
</ol>
"""),
("Słowniczek", r"""
<table>
<thead>
<tr>
<th>Pojęcie</th>
<th>Znaczenie</th>
</tr>
</thead>
<tbody>
<tr>
<td><strong>Process engine</strong></td>
<td>silnik procesów C7 (<code>ProcessEngine</code>)</td>
</tr>
<tr>
<td><strong>Process definition</strong></td>
<td>wdrożona, wersjonowana definicja procesu (<code>key:version:id</code>)</td>
</tr>
<tr>
<td><strong>Deployment</strong></td>
<td>paczka zasobów (BPMN/DMN/formularze) wdrożona razem</td>
</tr>
<tr>
<td><strong>Process instance</strong></td>
<td>wykonanie definicji; korzeń drzewa executions</td>
</tr>
<tr>
<td><strong>Execution</strong></td>
<td>„ścieżka wykonania” w drzewie (concurrent, scope)</td>
</tr>
<tr>
<td><strong>Activity instance</strong></td>
<td>logiczna instancja aktywności (drzewo do modyfikacji/Cockpitu)</td>
</tr>
<tr>
<td><strong>Wait state</strong></td>
<td>punkt, w którym silnik zapisuje stan i kończy transakcję</td>
</tr>
<tr>
<td><strong>Async continuation</strong></td>
<td>sztuczny wait state (<code>asyncBefore/After</code>) realizowany jobem</td>
</tr>
<tr>
<td><strong>Job / Job definition</strong></td>
<td>praca w tle (<code>ACT_RU_JOB</code>) / jej definicja per element</td>
</tr>
<tr>
<td><strong>Job Executor</strong></td>
<td>pula wątków pobierająca i wykonująca joby</td>
</tr>
<tr>
<td><strong>Incident</strong></td>
<td>„problem wymagający człowieka” (np. job bez retries)</td>
</tr>
<tr>
<td><strong>External task</strong></td>
<td>zadanie do pobrania przez zewnętrznego workera (topic)</td>
</tr>
<tr>
<td><strong>Event subscription</strong></td>
<td>subskrypcja message/signal/conditional/compensate</td>
</tr>
<tr>
<td><strong>Business key</strong></td>
<td>identyfikator domenowy instancji</td>
</tr>
<tr>
<td><strong>Process application</strong></td>
<td>aplikacja z procesami (<code>@ProcessApplication</code>, <code>processes.xml</code>)</td>
</tr>
<tr>
<td><strong>Embedded / shared / remote engine</strong></td>
<td>silnik w aplikacji / na serwerze / dostępny przez REST</td>
</tr>
<tr>
<td><strong>Camunda Run</strong></td>
<td>gotowa dystrybucja silnika + REST + webappy (w 2026 obraz zniknął z Docker Hub, moduł 16)</td>
</tr>
<tr>
<td><strong>Spin</strong></td>
<td>biblioteka do JSON/XML (serializacja, wyrażenia)</td>
</tr>
<tr>
<td><strong>JUEL / FEEL</strong></td>
<td>języki wyrażeń: model BPMN C7 / DMN (i całe C8)</td>
</tr>
<tr>
<td><strong>History level / TTL / removal time</strong></td>
<td>ile historii, jak długo, kiedy usunąć</td>
</tr>
<tr>
<td><strong>Batch</strong></td>
<td>operacja wsadowa (seed, execution, monitor jobs)</td>
</tr>
<tr>
<td><strong>Migration plan</strong></td>
<td>mapowanie aktywności do migracji instancji</td>
</tr>
<tr>
<td><strong>Tenant</strong></td>
<td>izolacja danych w jednym silniku</td>
</tr>
<tr>
<td><strong>Cockpit / Tasklist / Admin / Optimize</strong></td>
<td>monitoring / zadania / użytkownicy i uprawnienia / analityka</td>
</tr>
</tbody>
</table>
"""),
],
quiz=[
("Klient REST startuje proces z trzema synchronicznymi service taskami przed user taskiem, a odpowiedź trwa 20 s. Co zmienić w modelu?", ["historyLevel=none", "asyncBefore na start event lub pierwszym service tasku – start wróci po zapisaniu instancji", "Zamienić user task na receive task", "Włączyć autoryzacje"], 1, "Async continuation oddziela wywołanie API od ciężkich kroków, które wykona Job Executor."),
("Który zestaw to wait states w C7?", ["Service task z JavaDelegate, script task, XOR", "User task, receive task, timer catch event, external task", "Business rule task, send task, manual task", "Parallel gateway fork, call activity, script task"], 1, "JavaDelegate, skrypty, DMN, send i manual task wykonują się synchronicznie bez zapisu stanu."),
("Bean singleton użyty przez delegateExpression trzyma stan w polu. Jaki problem?", ["Wyścigi między wątkami (Job Executor, żądania HTTP) – singleton jest współdzielony", "Bean zostanie zserializowany do zmiennej", "Silnik utworzy kopię beana per instancja", "Brak problemu"], 0, "delegateExpression używa beana z kontekstu Springa – zwykle singletona. Stan w polach to błąd współbieżności."),
("Co oznacza RETRIES_ = 0 w ACT_RU_JOB?", ["Job wykonano z sukcesem", "Job wyczerpał próby – istnieje incydent, instancja czeka na interwencję", "Job jest zawieszony", "Job czeka na timer"], 1, "Incydent failedJob powstaje, gdy retries spadną do 0. Naprawa: ustawienie retries po usunięciu przyczyny."),
("Instancje wersji 5 i 6 działają równolegle. Usuwasz bean używany tylko w wersji 5. Co się stanie?", ["Instancje wersji 5 automatycznie przejdą na 6", "Instancje wersji 5 dostaną incydenty (nie da się rozwiązać wyrażenia), gdy dojdą do tego kroku", "Nic", "Deployment wersji 6 się nie powiedzie"], 1, "Side-by-side wymaga zgodności wstecz kodu do czasu wygaśnięcia lub migracji starych instancji."),
("Komunikat z odpowiedzią przychodzi szybciej, niż proces zatwierdzi transakcję z subskrypcją. Które rozwiązanie NIE pomoże?", ["Retry korelacji po stronie konsumenta", "Wysyłka żądania po commicie (outbox / afterCommit)", "Zamiana correlate() na correlateAll()", "Boundary timer z ponownym sprawdzeniem statusu"], 2, "correlateAll po prostu nie rzuci wyjątku – komunikat zginie po cichu."),
("Dwa external taski w równoległych gałęziach są kończone równocześnie. Jak ograniczyć OLE po stronie workerów?", ["Ustawić exclusive=false", "asyncBefore na bramce złączającej (join w jobie z automatycznym retry)", "Wyłączyć historię", "Zwiększyć lockDuration"], 1, "Save point na joinie sprawia, że complete kończy się na zapisie joba, a konflikt rozwiązuje retry Job Executora."),
("Ile prób wykona domyślnie Job Executor dla nieudanego joba?", ["1", "3", "5", "nieskończenie wiele"], 1, "Domyślnie 3, potem incydent. Strategię zmienia failedJobRetryTimeCycle."),
("Która operacja tworzy nowe instancje na podstawie danych historycznych?", ["Modification", "Migration", "Restart", "Suspension"], 2, "Restart odtwarza zakończone/anulowane instancje z historii, z nowymi ID."),
("Jaki język wyrażeń jest domyślny w tabelach DMN od 7.13?", ["JUEL", "FEEL (feel-scala)", "Groovy", "JavaScript"], 1, "Ta sama biblioteka FEEL jest używana w C8."),
("Gdzie zapisuje się każda zmiana zmiennej przy historyLevel=full?", ["ACT_RU_VARIABLE", "ACT_HI_VARINST", "ACT_HI_DETAIL", "ACT_GE_PROPERTY"], 2, "ACT_HI_DETAIL rośnie szybko przy częstych zmianach dużych zmiennych."),
("Co jest wymagane w SQL Server, aby C7 nie generował deadlocków?", ["Partycjonowanie", "READ_COMMITTED_SNAPSHOT ON", "SERIALIZABLE", "Wyłączenie indeksów"], 1, "Wymóg z dokumentacji wspieranych środowisk."),
("Worker external taska przy pierwszym błędzie widzi task.getRetries() równe…", ["null – worker sam ustala liczbę prób", "3", "0", "1"], 0, "W C7 retries external taska ustawia worker przy pierwszym handleFailure."),
("W którym miejscu C7 pojawia się JUEL, a w C8 jego odpowiednik?", ["Wszędzie FEEL", "JUEL w warunkach przepływów, assignee, delegateExpression, mapowaniach; w C8 FEEL z prefiksem =", "JUEL tylko w DMN", "C8 używa JUEL"], 1, "JUEL to język modelu BPMN w C7, FEEL – w DMN C7 i w całym C8."),
("Który mechanizm służy do „globalnego” dodania listenerów do wszystkich procesów?", ["camunda:properties", "BpmnParseListener w ProcessEnginePlugin (lub eventing bridge w Spring Boot)", "IncidentHandler", "TenantIdProvider"], 1, "Parse listener modyfikuje model przy wdrożeniu; eventing bridge publikuje zdarzenia silnika jako zdarzenia Springa."),
("Po upgradzie do 7.20 nowe deploymenty są odrzucane. Co dodać do modeli?", ["camunda:historyTimeToLive", "camunda:versionTag", "camunda:asyncBefore", "camunda:candidateStarterGroups"], 0, "Od 7.20 enforceHistoryTimeToLive jest domyślnie włączone."),
("Jaki model wdrożenia C7 jest najbliższy C8?", ["Shared engine", "Centralny silnik (np. Run) + external task workers", "Embedded z JavaDelegate", "Silnik z H2"], 1, "Logika poza silnikiem, komunikacja przez API, workery na topicach – jak job workery w C8."),
("Co zrobi niezłapany BpmnError w C8?", ["Zakończy cicho ścieżkę", "Utworzy incydent", "Wycofa transakcję", "Zrestartuje instancję"], 1, "To jedna z różnic zachowania: C7 domyślnie kończy ścieżkę, C8 tworzy incydent."),
("Kiedy wygasa wsparcie Camunda 7 Enterprise Edition?", ["X 2025", "IV 2027", "IV 2030", "Nigdy"], 2, "CE: EOL październik 2025 (7.24). EE: patche i wsparcie do kwietnia 2030."),
("Jakie narzędzie migracji przepisuje kod Java (delegaty, wywołania API) do C8?", ["Data Migrator", "Diagram Converter", "Receptury OpenRewrite (Code conversion)", "Optimize"], 2, "Diagram Converter dotyczy modeli, Data Migrator – danych instancji i historii, a OpenRewrite – kodu."),
],
mins=[6, 4],
qmin=12,
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm20_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
M['mins'] = [n + _X['extra'](_X['PL'][i]) for i, n in enumerate(M['mins'])]
