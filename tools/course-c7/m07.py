M = dict(
n=7, t="Job Executor, timery i batche", short="Job Executor i timery", track="Java Developer",
intro="Jak C7 wykonuje pracę w tle: akwizycja jobów, konfiguracja puli, praca w klastrze, retry i incydenty, timery w ISO 8601 oraz operacje wsadowe (batch).",
lessons=[
("Czym jest job i Job Executor", r"""
<p><strong>Job</strong> to wiersz w <code>ACT_RU_JOB</code> oznaczający „pracę do wykonania w tle”. Rodzaje:</p>
<table>
<thead>
<tr>
<th>Typ (<code>TYPE_</code>/handler)</th>
<th>Skąd</th>
</tr>
</thead>
<tbody>
<tr>
<td>async continuation (<code>message</code>)</td>
<td><code>asyncBefore</code>/<code>asyncAfter</code></td>
</tr>
<tr>
<td>timer (<code>timer</code>)</td>
<td>timer start/boundary/intermediate event, timeout task listenera</td>
</tr>
<tr>
<td>zdarzenia asynchroniczne</td>
<td>np. asynchroniczne wyzwalanie sygnałów, kompensacji</td>
</tr>
<tr>
<td>batch seed / execution / monitor</td>
<td>operacje wsadowe (moduł niżej)</td>
</tr>
<tr>
<td>history cleanup</td>
<td>sprzątanie historii</td>
</tr>
</tbody>
</table>
<p>Każdy job ma swoją <strong>job definition</strong> (<code>ACT_RU_JOBDEF</code>) – jedną na element modelu i typ. Przez job definition można zawiesić wszystkie joby danego elementu (<code>managementService.suspendJobDefinitionById</code>) lub nadpisać im priorytet – przydatne operacyjnie („wstrzymaj wysyłkę do systemu X, bo leży”).</p>
<p><strong>Job Executor</strong> to komponent działający w <strong>każdej</strong> instancji silnika (o ile włączony):</p>
<figure data-rep="1" class="vis diag"><svg viewBox="0 0 820 285" role="img"><defs><marker id="fm9" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--mute)"/></marker></defs><rect class="bx" x="10" y="20" width="560" height="250" rx="8" stroke-dasharray="5 4"/><path class="ln" d="M270 92H308" marker-end="url(#fm9)"/><path class="ln" d="M430 124V168" marker-end="url(#fm9)"/><text class="mu" x="468" y="150" text-anchor="middle">ID jobów</text><path class="ln" d="M150 124V168" stroke-dasharray="5 4" marker-end="url(#fm9)"/><path class="ln" d="M550 92H600V130H658" stroke-dasharray="5 4" marker-end="url(#fm9)"/><text class="mu" x="628" y="122" text-anchor="middle">blokada</text><path class="ln" d="M550 202H600V156H658" stroke-dasharray="5 4" marker-end="url(#fm9)"/><text class="mu" x="628" y="176" text-anchor="middle">commit</text><rect class="bx" x="30" y="60" width="240" height="64" rx="8"/><text x="150.0" y="78.5" text-anchor="middle" font-weight="600">1. SELECT jobów</text><text class="mu" x="150.0" y="97.5" text-anchor="middle">termin minął, bez blokady,</text><text class="mu" x="150.0" y="112.5" text-anchor="middle">RETRIES_ &gt; 0, nie zawieszone</text><rect class="bx3" x="310" y="60" width="240" height="64" rx="8"/><text x="430.0" y="78.5" text-anchor="middle" font-weight="600">2. UPDATE blokady</text><text class="mu" x="430.0" y="97.5" text-anchor="middle">LOCK_OWNER_ = A, LOCK_EXP_TIME_,</text><text class="mu" x="430.0" y="112.5" text-anchor="middle">kontrola REV_</text><rect class="bx2" x="310" y="170" width="240" height="64" rx="8"/><text x="430.0" y="196.0" text-anchor="middle" font-weight="600">3. Pula wątków</text><text class="mu" x="430.0" y="215.0" text-anchor="middle">wykonaj job: commit albo porażka</text><rect class="bx" x="30" y="170" width="240" height="64" rx="8"/><text x="150.0" y="196.0" text-anchor="middle" font-weight="600">nic nie znaleziono</text><text class="mu" x="150.0" y="215.0" text-anchor="middle">śpij, odstęp rośnie do maxWait</text><rect class="bx" x="660" y="110" width="140" height="64" rx="8"/><text x="730.0" y="136.0" text-anchor="middle" font-weight="600">ACT_RU_JOB</text><text class="mu" x="730.0" y="155.0" text-anchor="middle">wspólna baza</text><text x="30" y="44" font-weight="700">Job Executor na węźle A</text></svg><figcaption>Cykl akwizycji. Węzły nie rozmawiają ze sobą: jedyną koordynacją jest blokada zapisana w bazie z kontrolą wersji, więc dwa węzły, które wybrały ten sam job, nie wykonają go oba; przegrany dostaje OptimisticLockingException i bierze inne.</figcaption></figure>
<p>Gdy akwizycja nie znajdzie nic – śpi (<code>waitTimeInMillis</code>, z rosnącym odstępem do <code>maxWait</code>). Gdy dostaje OLE przy blokowaniu jobów (inny węzeł był szybszy) – może stosować <strong>backoff</strong>.</p>
"""),
("Konfiguracja (Spring Boot)", r"""
<pre><code class="language-yaml">camunda:
  bpm:
    job-execution:
      enabled: true              # false np. w testach albo na węzłach „tylko API”
      core-pool-size: 3          # domyślnie 3
      max-pool-size: 10          # domyślnie 10
      queue-capacity: 3          # domyślnie 3
      max-jobs-per-acquisition: 3
      wait-time-in-millis: 5000  # przerwa, gdy nie ma jobów
      lock-time-in-millis: 300000  # 5 minut blokady joba
      backoff-time-in-millis: 0  # &gt;0 włącza backoff przy konfliktach akwizycji
      deployment-aware: false
    generic-properties:
      properties:
        jobExecutorAcquireByPriority: true
        jobExecutorPreferTimerJobs: false
        failedJobRetryTimeCycle: R3/PT5M
</code></pre>
<p>Rzeczy, które trzeba rozumieć:</p>
<ul>
<li><strong>Wydajność = wątki × czas wykonania joba.</strong> Delegat, który synchronicznie czeka 30 s na zewnętrzne API, blokuje wątek puli. 10 wątków → 20 takich jobów na minutę. Dlatego długie operacje lepiej robić jako external task albo asynchronicznie (send + receive).</li>
<li><strong>Lock time</strong> – jeśli job trwa <strong>dłużej niż <code>lockTimeInMillis</code></strong>, blokada wygasa i inny węzeł może pobrać ten sam job → <strong>podwójne wykonanie</strong>. Przy długich jobach zwiększa się lock time (lub skraca joby).</li>
<li><strong>Pula połączeń DB</strong> musi mieć zapas na wątki Job Executora + żądania HTTP. Zbyt mała pula = joby czekają na połączenie, transakcje się wydłużają.</li>
<li><strong>Kolejność</strong> – domyślnie bez gwarancji. Priorytety (<code>camunda:jobPriority</code> na elemencie/procesie + <code>jobExecutorAcquireByPriority</code>) lub <code>jobExecutorAcquireByDueDate</code>.</li>
<li><strong>Zatrzymanie Job Executora na jednym węźle</strong> (np. <code>enabled: false</code>) to standardowy sposób na rozdzielenie węzłów „API/Tasklist” i „workerów”.</li>
</ul>
"""),
("Job Executor w klastrze", r"""
<p>Ponieważ każdy węzeł ma własny Job Executor, a koordynacja jest tylko przez bazę:</p>
<ul>
<li><strong>Klaster homogeniczny</strong> – wszystkie węzły mają te same procesy i klasy. Każdy może wykonać każdy job. Najprostszy i najczęstszy wariant.</li>
<li><strong>Klaster heterogeniczny</strong> – różne węzły mają różne process applications (np. shared engine). Wtedy węzeł nie może brać jobów, do których nie ma klas → <strong>deployment-aware Job Executor</strong> (<code>jobExecutorDeploymentAware=true</code>): węzeł bierze tylko joby z deploymentów zarejestrowanych lokalnie.</li>
</ul>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Pułapka deployment-aware</b></div><p>Z deployment-aware węzeł rejestruje deploymenty przy starcie aplikacji. Jeśli nowa wersja aplikacji nie „wznowi” starych deploymentów (np. brak <code>isResumePreviousVersions</code> w <code>processes.xml</code> lub inny <code>name</code> deploymentu) – joby instancji starych wersji <strong>nie są przez nikogo pobierane</strong>. Proces „wisi” bez incydentu. Diagnoza: joby z <code>RETRIES_ &gt; 0</code>, <code>DUEDATE_</code> w przeszłości, brak <code>LOCK_OWNER_</code>. Ręczna naprawa: <code>managementService.registerDeploymentForJobExecutor(deploymentId)</code>.</p></aside>
<p>Inne zjawiska klastrowe:</p>
<ul>
<li>Więcej węzłów ≠ liniowo więcej przepustowości – akwizycje konkurują o te same wiersze (OLE przy blokowaniu), baza staje się wąskim gardłem. Pomaga backoff i rozsądne <code>max-jobs-per-acquisition</code>.</li>
<li>Węzeł, który padł z zablokowanymi jobami, „trzyma” je do wygaśnięcia blokady (domyślnie do 5 minut).</li>
</ul>
"""),
("Retry, incydenty i operacje", r"""
<p>Przypomnienie z modułu 06: wyjątek w jobie → rollback → <code>RETRIES_ - 1</code> + zapis wyjątku → po wyczerpaniu <strong>incydent</strong>.</p>
<pre><code class="language-xml">&lt;bpmn:serviceTask id=&quot;CallErp&quot; camunda:asyncBefore=&quot;true&quot; camunda:delegateExpression=&quot;${erpDelegate}&quot;&gt;
  &lt;bpmn:extensionElements&gt;
    &lt;!-- 3 próby: po 1 min, po 5 min i po 30 min --&gt;
    &lt;camunda:failedJobRetryTimeCycle&gt;PT1M,PT5M,PT30M&lt;/camunda:failedJobRetryTimeCycle&gt;
  &lt;/bpmn:extensionElements&gt;
&lt;/bpmn:serviceTask&gt;
</code></pre>
<p><code>failedJobRetryTimeCycle</code> przyjmuje cykl ISO 8601 (<code>R5/PT10M</code>) albo listę odstępów oddzieloną przecinkami (<code>PT1M,PT5M,PT30M</code>). Przy async continuation ustawia się go na elemencie, którego dotyczy job (dla <code>asyncAfter</code> – też na tym elemencie).</p>
<p>Operacje na incydentach (Cockpit lub API):</p>
<pre><code class="language-java">managementService.setJobRetries(jobId, 1);                // ponów (incydent znika przy kolejnej próbie)
managementService.setJobRetriesAsync(jobIds, 3);          // wsadowo jako batch
managementService.executeJob(jobId);                      // wykonaj teraz, w bieżącym wątku
managementService.setJobDuedate(jobId, newDate);          // przesuń timer
runtimeService.createIncidentQuery().incidentType(&quot;failedJob&quot;).list();
runtimeService.setAnnotationForIncidentById(incidentId, &quot;Czekamy na fix ERP&quot;);   // od 7.15
</code></pre>
<p>Typy incydentów: <code>failedJob</code>, <code>failedExternalTask</code>, własne (<code>execution.createIncident(...)</code>). Dla incydentów można zarejestrować własny <strong><code>IncidentHandler</code></strong> (np. powiadomienie na Slack/Teams/do systemu ticketowego) – to częsty element „produkcyjnego” C7.</p>
<p>Incydent w call activity: Cockpit pokazuje go w podprocesie i propaguje „w górę” (instancja-rodzic ma oznaczenie incydentu w drzewie).</p>
"""),
("Timery", r"""
<p>Trzy rodzaje definicji (ISO 8601):</p>
<table>
<thead>
<tr>
<th>Definicja</th>
<th>Przykład</th>
<th>Znaczenie</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>timeDate</code></td>
<td><code>2026-12-24T18:00:00</code></td>
<td>konkretny moment</td>
</tr>
<tr>
<td><code>timeDuration</code></td>
<td><code>PT15M</code>, <code>P2D</code>, <code>${slaDuration}</code></td>
<td>czas od wejścia w zdarzenie</td>
</tr>
<tr>
<td><code>timeCycle</code></td>
<td><code>R3/PT10H</code>, <code>R/P1D</code>, <code>0 0 9 * * ?</code></td>
<td>cykl ISO (powtórzenia) lub <strong>cron</strong> (format Quartz, z sekundami)</td>
</tr>
</tbody>
</table>
<p>Miejsca użycia:</p>
<ul>
<li><strong>Timer start event</strong> – cykliczne uruchamianie procesu (job per definicja; usuwany przy deployu nowej wersji – patrz moduł 02).</li>
<li><strong>Boundary timer</strong> – przerywający (SLA → eskalacja, anuluj zadanie) lub nieprzerywający (przypomnienie co dzień: <code>R/P1D</code>).</li>
<li><strong>Intermediate timer</strong> – „poczekaj 3 dni”.</li>
<li><strong>Timeout task listenera</strong> – przypomnienie bez rysowania boundary eventu.</li>
</ul>
<pre><code class="language-xml">&lt;bpmn:boundaryEvent id=&quot;Reminder&quot; attachedToRef=&quot;Approve&quot; cancelActivity=&quot;false&quot;&gt;
  &lt;bpmn:timerEventDefinition&gt;
    &lt;bpmn:timeCycle&gt;R3/P1D&lt;/bpmn:timeCycle&gt;
  &lt;/bpmn:timerEventDefinition&gt;
&lt;/bpmn:boundaryEvent&gt;
</code></pre>
<p>Praktyka:</p>
<ul>
<li>Timer to job z <code>DUEDATE_</code>. Odpali <strong>nie wcześniej</strong> niż due date – realnie z opóźnieniem zależnym od akwizycji i obciążenia.</li>
<li>Wyrażenia w timerach liczone są w momencie tworzenia joba. Zmiana zmiennej później <strong>nie</strong> przelicza timera – trzeba <code>managementService.setJobDuedate</code> (lub od nowszych wersji <code>recalculateJobDuedate</code>).</li>
<li>Strefa czasowa: domyślna JVM. Kontenery w UTC vs biznes w Europe/Warsaw → timery „9:00” odpalają o 10:00 lub 11:00. Klasyka.</li>
<li>Masowe timery (np. 100 tys. instancji z timerem na 00:00) = szczyt obciążenia Job Executora o północy.</li>
</ul>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>Timery działają podobnie (ISO 8601 i cron), ale są obsługiwane przez broker, bez Job Executora i bez polling'u bazy. Nie ma odpowiednika „job definitions” do zawieszania; w Operate operuje się na instancjach i incydentach.</p></aside>
"""),
("Batch – operacje wsadowe", r"""
<p>Operacje na wielu instancjach (migracja, modyfikacja, usuwanie, ustawianie retries, zmiennych, removal time) wykonuje się jako <strong>batch</strong>, żeby nie robić tego w jednej gigantycznej transakcji.</p>
<pre><code class="language-java">Batch batch = runtimeService.deleteProcessInstancesAsync(
    processInstanceIds, null, &quot;Anulowane przez operatora&quot;, false, true);
</code></pre>
<p>Budowa batcha (<code>ACT_RU_BATCH</code>, <code>ACT_HI_BATCH</code>):</p>
<ol>
<li><strong>Seed job</strong> – tworzy porcjami joby wykonawcze (<code>batchJobsPerSeed</code>, domyślnie 100).</li>
<li><strong>Execution jobs</strong> – każdy przetwarza <code>invocationsPerBatchJob</code> elementów (domyślnie 1).</li>
<li><strong>Monitor job</strong> – sprawdza zakończenie i sprząta.</li>
</ol>
<p>Batch wykonuje Job Executor, więc widać go w Cockpicie (zakładka Batches), można go zawiesić, a nieudane joby batcha stają się incydentami. Typowe batche w życiu projektu: masowe anulowanie instancji po błędnym wdrożeniu, migracja instancji do nowej wersji, ustawienie removal time dla starej historii, masowe retry po awarii systemu zewnętrznego.</p>
"""),
],
quiz=[
("Job wykonuje się 7 minut, lock-time-in-millis = 300000 (5 min), klaster ma 3 węzły. Jakie jest ryzyko?", ["Brak ryzyka – job jest exclusive", "Po wygaśnięciu blokady inny węzeł może pobrać i wykonać ten sam job równolegle", "Job zostanie automatycznie anulowany", "Job dostanie incydent po 5 minutach"], 1, "Blokada joba wygasa po lock time. Kolejna akwizycja traktuje go jak wolny. Wynik: podwójne wykonanie i zwykle OLE przy commicie jednej z prób."),
("Proces stoi bez incydentu. Job ma RETRIES_=3, DUEDATE_ w przeszłości, LOCK_OWNER_ pusty, a Job Executor jest deployment-aware. Najbardziej prawdopodobna przyczyna?", ["Baza jest przeciążona", "Deployment tej wersji procesu nie jest zarejestrowany w żadnym Job Executorze (np. nowa wersja aplikacji nie wznowiła starych deploymentów)", "Timer ma złą strefę czasową", "Job jest exclusive"], 1, "Deployment-aware Job Executor bierze tylko joby z zarejestrowanych deploymentów. Brak rejestracji starych wersji = joby nikogo nie interesują."),
("Jak zapisać „3 próby: po 1, 5 i 30 minutach” dla joba?", ["R3/PT1M", "PT1M,PT5M,PT30M w camunda:failedJobRetryTimeCycle", "retries=\"1,5,30\"", "Nie da się – C7 obsługuje tylko stały odstęp"], 1, "failedJobRetryTimeCycle przyjmuje cykl ISO 8601 albo listę odstępów oddzielonych przecinkami."),
("Co dzieje się z wyrażeniem ${slaDuration} w timerze, gdy po utworzeniu timera zmienisz zmienną slaDuration?", ["Timer automatycznie się przeliczy", "Nic – due date wyliczono przy tworzeniu joba; trzeba go zmienić przez API (setJobDuedate / recalculate)", "Timer zostanie usunięty", "Instancja dostanie incydent"], 1, "Wyrażenie jest ewaluowane raz, przy tworzeniu joba timera."),
("Po co batch składa się z seed, execution i monitor jobów?", ["To wymóg licencji EE", "Żeby rozbić operację na wiele małych transakcji wykonywanych przez Job Executor i śledzić postęp", "Żeby wykonać operację synchronicznie", "Żeby ominąć autoryzacje"], 1, "Seed tworzy porcjami joby wykonawcze, każdy przetwarza kilka elementów, monitor wykrywa koniec. Dzięki temu masowe operacje nie blokują bazy jedną transakcją."),
],
mins=[5, 5, 4, 4, 5, 4],
qmin=3,
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm07_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
M['mins'] = [n + _X['extra'](_X['PL'][i]) for i, n in enumerate(M['mins'])]
