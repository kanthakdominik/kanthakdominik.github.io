M = dict(
n=19, t="Camunda 7 a Camunda 8: różnice i migracja", short="C7 a C8", track="C7 → C8",
intro="Systematyczne porównanie: architektura, model programistyczny, transakcje, wyrażenia i zmienne, pokrycie BPMN, komponenty i API, a na koniec strategie i narzędzia migracji.",
lessons=[
("Architektura", r"""
<table>
<thead>
<tr>
<th></th>
<th>Camunda 7</th>
<th>Camunda 8</th>
</tr>
</thead>
<tbody>
<tr>
<td>Silnik</td>
<td>biblioteka Java w Twojej JVM</td>
<td><strong>Zeebe</strong> – osobny klaster (brokery + gateway)</td>
</tr>
<tr>
<td>Stan</td>
<td>relacyjna baza (<code>ACT_*</code>) jest źródłem prawdy</td>
<td><strong>replikowany log zdarzeń</strong> na partycjach (Raft), RocksDB jako snapshot</td>
</tr>
<tr>
<td>Skalowanie</td>
<td>węzły bezstanowe + jedna baza (baza = sufit)</td>
<td>poziomo: partycje i brokery</td>
</tr>
<tr>
<td>Odczyt danych (UI, zapytania)</td>
<td>ta sama baza</td>
<td><strong>secondary storage</strong> zasilany exporterami: Elasticsearch/OpenSearch, od 8.9 także RDBMS</td>
</tr>
<tr>
<td>Spójność odczytu</td>
<td>natychmiastowa (ta sama transakcja)</td>
<td><strong>ostateczna</strong> – Operate/Tasklist/API wyszukiwania widzą dane z opóźnieniem</td>
</tr>
<tr>
<td>Komunikacja</td>
<td>wywołania Java / REST v1</td>
<td>gRPC i Orchestration Cluster REST API (v2)</td>
</tr>
<tr>
<td>Wdrożenie</td>
<td>JAR/obraz z aplikacją lub Run</td>
<td>Helm (wiele komponentów) lub SaaS</td>
</tr>
<tr>
<td>Licencja</td>
<td>CE Apache 2.0 (EOL 2025) / EE</td>
<td>Camunda License (produkcja self-managed wymaga licencji), SaaS</td>
</tr>
</tbody>
</table>
<p>Najważniejsza konsekwencja: w C8 <strong>nie ma</strong> „zapytaj silnik w tej samej transakcji i od razu zobacz wynik”. Przykład: po <code>createInstance</code> zapytanie wyszukiwania może jeszcze nie zwrócić instancji.</p>
"""),
("Model programistyczny i transakcje", r"""
<table>
<thead>
<tr>
<th>Zagadnienie</th>
<th>C7</th>
<th>C8</th>
</tr>
</thead>
<tbody>
<tr>
<td>Logika service taska</td>
<td>JavaDelegate w transakcji silnika (lub external task)</td>
<td><strong>job worker</strong> (zawsze zdalnie)</td>
</tr>
<tr>
<td>Transakcja z danymi biznesowymi</td>
<td>wspólna (atomowo)</td>
<td>brak – at-least-once, idempotencja</td>
</tr>
<tr>
<td>Granice transakcji</td>
<td>do wait state; sterowane <code>asyncBefore/After</code></td>
<td>każdy krok to osobny zapisany rekord; brak async continuations</td>
</tr>
<tr>
<td>Retry</td>
<td>Job Executor, <code>failedJobRetryTimeCycle</code></td>
<td><code>retries</code> w modelu (<code>zeebe:taskDefinition</code>), worker <code>failJob(retries, backoff)</code></td>
</tr>
<tr>
<td>Błąd techniczny</td>
<td>wyjątek → rollback → retry → incydent</td>
<td><code>failJob</code> → retry → incydent</td>
</tr>
<tr>
<td>Błąd biznesowy</td>
<td><code>throw new BpmnError</code></td>
<td><code>throwError(code)</code></td>
</tr>
<tr>
<td>Niezłapany błąd BPMN</td>
<td>cicho kończy ścieżkę (domyślnie)</td>
<td><strong>incydent</strong></td>
</tr>
<tr>
<td>Listenery</td>
<td>execution/task listeners w JVM (synchronicznie)</td>
<td>execution listeners (8.6), user task listeners (8.8) – jako joby</td>
</tr>
<tr>
<td>Pluginy silnika</td>
<td><code>ProcessEnginePlugin</code>, parse listenery, handlery</td>
<td>brak; exportery, interceptory, workery</td>
</tr>
<tr>
<td>Długie operacje</td>
<td>external task + extendLock</td>
<td>worker + <code>updateJobTimeout</code> / wzorzec send/receive</td>
</tr>
<tr>
<td>Testy</td>
<td>silnik in-memory w JUnit</td>
<td>Camunda Process Test (CPT) / zeebe-process-test</td>
</tr>
</tbody>
</table>
<p>Mapowanie API (dla developera):</p>
<table>
<thead>
<tr>
<th>C7</th>
<th>C8</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>runtimeService.startProcessInstanceByKey</code></td>
<td><code>client.newCreateInstanceCommand().bpmnProcessId(...)</code></td>
</tr>
<tr>
<td><code>runtimeService.createMessageCorrelation(...).correlate()</code></td>
<td><code>client.newPublishMessageCommand().messageName().correlationKey().timeToLive()</code> / <code>newCorrelateMessageCommand</code> (8.6+, synchroniczna korelacja z odpowiedzią)</td>
</tr>
<tr>
<td><code>taskService.complete</code></td>
<td>User Task API: <code>complete</code> (REST v2)</td>
</tr>
<tr>
<td><code>externalTaskService.fetchAndLock</code></td>
<td><code>ActivateJobs</code> / job streaming (<code>@JobWorker</code>)</td>
</tr>
<tr>
<td><code>managementService.setJobRetries</code></td>
<td><code>newUpdateRetriesCommand</code> / Operate</td>
</tr>
<tr>
<td><code>repositoryService.createDeployment()</code></td>
<td><code>newDeployResourceCommand()</code></td>
</tr>
<tr>
<td><code>historyService.create...Query()</code></td>
<td>Search API (v2) / Operate</td>
</tr>
<tr>
<td><code>runtimeService.createProcessInstanceModification</code></td>
<td><code>newModifyProcessInstanceCommand</code></td>
</tr>
<tr>
<td><code>runtimeService.newMigration</code></td>
<td><code>newMigrateProcessInstanceCommand</code></td>
</tr>
</tbody>
</table>
"""),
("Wyrażenia, zmienne i korelacja", r"""
<table>
<thead>
<tr>
<th></th>
<th>C7</th>
<th>C8</th>
</tr>
</thead>
<tbody>
<tr>
<td>Język wyrażeń</td>
<td><strong>JUEL</strong> (<code>${...}</code>), dostęp do beanów i <code>execution</code></td>
<td><strong>FEEL</strong> (<code>=...</code>), tylko zmienne</td>
</tr>
<tr>
<td>Skrypty w modelu</td>
<td>Groovy/JS/...</td>
<td>brak (FEEL; logika w workerach; script task z FEEL lub jako job)</td>
</tr>
<tr>
<td>Typy zmiennych</td>
<td>Java (prymitywy, Date, obiekty serializowane Java/JSON/XML, pliki)</td>
<td><strong>JSON</strong></td>
</tr>
<tr>
<td>Duże dane</td>
<td>bytearray w bazie</td>
<td>limit rozmiaru rekordu (ok. 4 MB) – <strong>dokumenty</strong> dla plików</td>
</tr>
<tr>
<td>Transient variables</td>
<td>tak</td>
<td>nie</td>
</tr>
<tr>
<td>Business key</td>
<td>tak (indeksowany)</td>
<td>brak klasycznego; zmienna korelacyjna (Camunda zapowiadała <em>business ID</em> w nowszych 8.x)</td>
</tr>
<tr>
<td>Korelacja komunikatu</td>
<td>zapytanie w momencie wysyłki (business key, dowolne zmienne)</td>
<td><code>correlationKey</code> zdefiniowany <strong>w modelu</strong> + publikacja z kluczem</td>
</tr>
<tr>
<td>Buforowanie komunikatów</td>
<td>brak (<code>Mismatching...</code>)</td>
<td><strong>TTL</strong> – broker buforuje</td>
</tr>
<tr>
<td>Unikalność</td>
<td><code>correlate()</code> = dokładnie 1 dopasowanie</td>
<td>publikacja koreluje do wszystkich pasujących subskrypcji; deduplikacja przez <code>messageId</code></td>
</tr>
</tbody>
</table>
<p>Typowe prace migracyjne w modelach: <code>${bean.method()}</code> → przeniesienie do workera; <code>${amount &gt; 1000}</code> → <code>=amount &gt; 1000</code>; skrypty Groovy → FEEL lub worker; <code>camunda:class</code> → <code>zeebe:taskDefinition type</code>; zmienne obiektowe Java → JSON.</p>
"""),
("Pokrycie BPMN i funkcje", r"""
<table>
<thead>
<tr>
<th>Element / funkcja</th>
<th>C7</th>
<th>C8</th>
</tr>
</thead>
<tbody>
<tr>
<td>Transaction subprocess, cancel event</td>
<td>✓</td>
<td>✗</td>
</tr>
<tr>
<td>Conditional events</td>
<td>✓</td>
<td>od 8.9</td>
</tr>
<tr>
<td>Compensation</td>
<td>✓</td>
<td>od 8.5</td>
</tr>
<tr>
<td>Signal events</td>
<td>✓</td>
<td>od 8.2–8.3</td>
</tr>
<tr>
<td>Escalation, link events</td>
<td>✓</td>
<td>od 8.2</td>
</tr>
<tr>
<td>Inclusive gateway (join)</td>
<td>✓</td>
<td>od 8.6</td>
</tr>
<tr>
<td>Ad-hoc subprocess</td>
<td>✗</td>
<td>✓ (kluczowe dla agentów AI)</td>
</tr>
<tr>
<td>CMMN</td>
<td>✓</td>
<td>✗</td>
</tr>
<tr>
<td>Task listeners</td>
<td>✓</td>
<td>od 8.8</td>
</tr>
<tr>
<td>Execution listeners</td>
<td>✓</td>
<td>od 8.6</td>
</tr>
<tr>
<td>Message TTL / buforowanie</td>
<td>✗</td>
<td>✓</td>
</tr>
<tr>
<td>Connectors (gotowe integracje)</td>
<td>prosty http-connector</td>
<td>rozbudowany ekosystem + element templates</td>
</tr>
<tr>
<td>Formularze</td>
<td>embedded/generated/Camunda Forms</td>
<td>Camunda Forms</td>
</tr>
<tr>
<td>Multi-tenancy</td>
<td>✓</td>
<td>od 8.3</td>
</tr>
<tr>
<td>Suspension instancji/definicji</td>
<td>✓</td>
<td>✗</td>
</tr>
<tr>
<td>Restart z historii</td>
<td>✓</td>
<td>✗</td>
</tr>
</tbody>
</table>
<p>(Wersje C8 orientacyjnie – przy konkretnej decyzji sprawdź release notes.)</p>
"""),
("Komponenty i narzędzia", r"""
<table>
<thead>
<tr>
<th>C7</th>
<th>C8</th>
<th>Uwagi</th>
</tr>
</thead>
<tbody>
<tr>
<td>Cockpit</td>
<td><strong>Operate</strong></td>
<td>incydenty, zmienne, modyfikacja, migracja, batch</td>
</tr>
<tr>
<td>Tasklist</td>
<td><strong>Tasklist</strong></td>
<td>nowy UI; zadania przez API v2</td>
</tr>
<tr>
<td>Admin</td>
<td><strong>Identity</strong> / Admin (8.8+)</td>
<td>OIDC, autoryzacje zasobów</td>
</tr>
<tr>
<td>Optimize</td>
<td>Optimize</td>
<td>ten sam produkt, inne źródło danych</td>
</tr>
<tr>
<td>Desktop Modeler</td>
<td>Desktop Modeler + <strong>Web Modeler</strong></td>
<td>Web Modeler: współpraca, deploy, Play</td>
</tr>
<tr>
<td>REST API <code>/engine-rest</code></td>
<td>Orchestration Cluster REST API v2</td>
<td>inne zasoby i formaty</td>
</tr>
<tr>
<td>External Task Client</td>
<td>Job worker (Java client, Spring starter)</td>
<td></td>
</tr>
<tr>
<td>Spring Boot starter (<code>camunda-bpm-spring-boot-starter</code>)</td>
<td>Camunda Spring Boot Starter (dawniej spring-zeebe)</td>
<td></td>
</tr>
<tr>
<td>HistoryEventHandler</td>
<td>exportery</td>
<td></td>
</tr>
<tr>
<td>Job Executor</td>
<td>brak (broker)</td>
<td></td>
</tr>
<tr>
<td>—</td>
<td>Connectors runtime, Console, Zeebe gateway</td>
<td></td>
</tr>
</tbody>
</table>
"""),
("Migracja C7 → C8", r"""
<p>Strategie:</p>
<ol>
<li><strong>Drain out</strong> (najpopularniejsza): nowe instancje startują w C8, stare dokańczają się w C7. Oba systemy działają równolegle przez czas życia najdłuższych instancji. Brak migracji danych, ale dwa systemy do utrzymania.</li>
<li><strong>Big bang z migracją danych</strong>: zatrzymanie C7, przeniesienie działających instancji (i historii) do C8 narzędziem, start C8.</li>
<li><strong>Proces po procesie</strong>: migracja kolejnych procesów/domen według ryzyka i wartości.</li>
</ol>
<p>Narzędzia od Camundy (Migration Tooling, rozwijane od 2025):</p>
<ul>
<li><strong>Migration Analyzer &amp; Diagram Converter</strong> – analiza modeli C7 (raport: co jest niewspierane, co wymaga zmian) i automatyczna konwersja BPMN/DMN do formatu C8.</li>
<li><strong>Code conversion</strong> – receptury <strong>OpenRewrite</strong> przepisujące kod (delegaty → workery, wywołania API C7 → klient C8), plus wzorce/przykłady.</li>
<li><strong>Data Migrator</strong> – przenosi <strong>działające instancje</strong> (od 8.8, wymaga C7 7.24) i <strong>historię</strong> (History Data Migrator od 8.9, wymaga RDBMS jako secondary storage); osobno migrator tożsamości/autoryzacji.</li>
<li>Społecznościowy <strong>Camunda 7 Adapter</strong> – uruchamianie JavaDelegate jako job workerów (przejściowo).</li>
</ul>
<p>Na co zwrócić uwagę przy migracji:</p>
<ul>
<li>Inwentaryzacja: liczba procesów, elementy niewspierane (transaction subprocess, CMMN, skrypty, JUEL z beanami), pluginy i listenery, własne UI na REST v1, zależność od wspólnej transakcji.</li>
<li><strong>Przeprojektowanie transakcyjności</strong>: każdy delegat, który polegał na wspólnej transakcji z JPA, potrzebuje idempotencji/outboxa.</li>
<li>Korelacja: business key → correlation key w modelu; zachowanie komunikatów (TTL) zmienia obsługę wyścigów.</li>
<li>Zmienne: obiekty Java → JSON, limity rozmiaru.</li>
<li>Raportowanie: zapytania SQL do <code>ACT_HI_*</code> przestaną działać – trzeba przejść na Search API/Optimize/eksport.</li>
<li>Operacje: Cockpit → Operate (nowe procedury dyżurne), infrastruktura (Elasticsearch/OpenSearch lub RDBMS, Helm).</li>
</ul>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Różnice w jednym akapicie</b></div><p>C7 to biblioteka z relacyjną bazą – kod działa w transakcji silnika, skalowanie ogranicza baza. C8 to rozproszony silnik oparty o log zdarzeń – cała logika w zdalnych workerach, brak wspólnej transakcji, więc idempotencja jest obowiązkowa, za to skalowanie poziome i buforowanie komunikatów są wbudowane.</p></aside>
"""),
],
quiz=[
("Jaka jest najważniejsza różnica architektoniczna między C7 a C8?", ["C8 nie wspiera BPMN", "C7 to biblioteka z relacyjną bazą jako źródłem prawdy; C8 to klaster z replikowanym logiem zdarzeń i osobnym magazynem do odczytu", "C7 działa tylko w chmurze", "C8 nie ma retry"], 1, "Z tej różnicy wynika wszystko inne: transakcje, skalowanie, spójność odczytu, model workerów."),
("Po utworzeniu instancji w C8 zapytanie Search API od razu jej nie zwraca. Dlaczego?", ["Błąd konfiguracji", "Secondary storage jest zasilany asynchronicznie przez exportery – spójność ostateczna", "Instancja nie została utworzona", "Trzeba włączyć historię"], 1, "W C7 odczyt był z tej samej bazy, więc natychmiastowy. W C8 dane do wyszukiwania pojawiają się z opóźnieniem."),
("Jak w C8 zapisać warunek, który w C7 był ${amount > 1000}?", ["${amount > 1000}", "=amount > 1000 (FEEL)", "#amount > 1000", "amount > 1000 bez prefiksu w JUEL"], 1, "C8 używa FEEL; wyrażenie zaczyna się od =."),
("Która strategia migracji nie wymaga przenoszenia działających instancji?", ["Drain out – nowe instancje w C8, stare kończą się w C7", "Big bang z Data Migratorem", "Migracja historii", "Konwersja diagramów"], 0, "Drain out to równoległa praca obu systemów do wygaśnięcia instancji C7."),
("Delegat C7 zapisywał encję JPA i przesuwał proces atomowo. Co trzeba zrobić przy migracji do C8?", ["Nic – C8 ma wspólne transakcje", "Zaprojektować idempotentnego workera (lub outbox), bo zapis i complete joba to osobne operacje", "Użyć asyncBefore", "Przenieść logikę do FEEL"], 1, "W C8 nie ma wspólnej transakcji z brokerem. At-least-once wymaga idempotencji."),
("Który element C7 nie ma odpowiednika w C8?", ["Compensation", "Inclusive gateway", "Transaction subprocess z cancel event", "Execution listener"], 2, "Kompensacja, inclusive join i listenery doszły w kolejnych wersjach C8. Transaction subprocess i cancel event nie są wspierane."),
],
mins=[4, 4, 4, 4, 4, 5],
qmin=4,
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm19_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
M['mins'] = [n + _X['extra'](_X['PL'][i]) for i, n in enumerate(M['mins'])]
