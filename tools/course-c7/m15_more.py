import os, runpy
_C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm15_code.py'))
globals().update({k: v for k, v in _C.items() if not k.startswith('__')})

PL = [
# 1 history levels
f"""
<h3>Ile wierszy zostawia jedna instancja</h3>
<p>Żeby poziom historii przestał być abstrakcją, policzyłem wiersze jednej krótkiej instancji na poziomie <code>full</code>: start z dwiema zmiennymi, krok asynchroniczny, dwie zmiany zmiennej, przejęcie i ukończenie zadania.</p>
{code("text", ROWS_OUT)}
<p>Po zakończeniu w tabelach runtime nie ma ani jednego wiersza tej instancji, za to w historii jest ich 25. Najwięcej dokładają <code>ACT_HI_DETAIL</code> (każda zmiana zmiennej osobno, sześć wierszy na cztery zmienne i dwie zmiany) oraz dziennik operacji użytkownika (pięć wpisów, bo wątek miał uwierzytelnionego użytkownika). Na poziomie <code>audit</code> te same kroki nie dają ani jednego wiersza w <code>ACT_HI_DETAIL</code> (moduł 12).</p>
<table><thead><tr><th>Tabela</th><th>Wiersze</th><th>Skąd się biorą</th></tr></thead><tbody>
<tr><td><code>act_hi_actinst</code></td><td>4</td><td>zdarzenie startowe, krok, zadanie, zdarzenie końcowe</td></tr>
<tr><td><code>act_hi_varinst</code></td><td>4</td><td>amount, customer, score, approved: ostatnia wartość każdej</td></tr>
<tr><td><code>act_hi_detail</code></td><td>6</td><td>każde ustawienie i zmiana wartości</td></tr>
<tr><td><code>act_hi_op_log</code></td><td>5</td><td>start, zmiany zmiennych, przejęcie i ukończenie przez demo</td></tr>
<tr><td><code>act_hi_job_log</code></td><td>2</td><td>utworzenie i wykonanie joba kroku asynchronicznego</td></tr>
<tr><td><code>act_hi_identitylink</code></td><td>2</td><td>grupa kandydatów i przypisanie</td></tr>
</tbody></table>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Policz swoje procesy, zanim wybierzesz poziom</b></div><p>Pomnóż liczbę wierszy jednej typowej instancji przez liczbę instancji dziennie i przez TTL w dniach. Dla 25 wierszy, 50 tysięcy instancji dziennie i 180 dni wychodzi 225 milionów wierszy historii. Taki rachunek lepiej uzasadnia wybór <code>audit</code> albo krótszego TTL niż ogólne „historia rośnie”.</p></aside>
""",
# 2 cleanup
f"""
<h3>Czas usunięcia liczony przy końcu instancji</h3>
{code("text", RT_OUT)}
<p>Silnik wpisał tę samą wartość <code>REMOVAL_TIME_</code> do każdego wiersza historii instancji w chwili jej zakończenia. Dzięki temu sprzątanie nie musi łączyć tabel: usuwa wiersze po jednej kolumnie z indeksem. Trwająca instancja nie ma czasu usunięcia wcale, więc sprzątanie nigdy nie dotknie historii procesu, który jeszcze działa.</p>
<h3>Sprzątanie uruchomione ręcznie</h3>
{code("java", CLEAN_JAVA)}
{code("text", CLEAN_OUT)}
<ol>
<li>Bez skonfigurowanego okna czasowego silnik nie zaplanował żadnego joba sprzątania. Na produkcji trzeba ustawić okno, inaczej historia rośnie mimo TTL w każdym modelu.</li>
<li>Wywołanie z <code>true</code> uruchamia sprzątanie natychmiast, poza oknem. 7500 wierszy z 300 instancji zniknęło w 295 ms; instancja z TTL jednego dnia została.</li>
<li>Instancja bez czasu usunięcia jest dla sprzątania niewidzialna. Tak wyglądają instancje zakończone, zanim w modelu pojawił się TTL. Batch <code>setRemovalTimeToHistoricProcessInstances</code> policzył czas od nowa i zapisał go także w tabelach podrzędnych.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>TTL dopisany po fakcie nie działa wstecz</b></div><p>Zmiana TTL w modelu albo przez <code>updateProcessDefinitionHistoryTimeToLive</code> dotyczy instancji, które zakończą się później. Dla zakończonych wcześniej trzeba osobno uruchomić batch ustawiający czas usunięcia, najlepiej porcjami i poza godzinami szczytu.</p></aside>
""",
# 3 history outside DB
f"""
<h3>Dodatkowy odbiorca zdarzeń historii</h3>
<p>W laboratorium dołożyłem drugi handler obok zapisu do bazy przez <code>CompositeDbHistoryEventHandler</code>. Handler liczy zdarzenia według typu, a na żądanie rzuca wyjątek przy starcie instancji, udając niedostępną Kafkę.</p>
{code("java", HANDLER_JAVA)}
{code("text", HANDLER_OUT)}
<p>Liczby pokazują, że zdarzeń jest więcej niż wierszy: aktywność dostaje zdarzenie przy starcie, przy końcu i czasem przy aktualizacji, a do bazy trafia jeden wiersz, który jest potem aktualizowany. Odbiorca poza bazą musi więc umieć scalać zdarzenia po identyfikatorze, a nie tylko je dopisywać.</p>
<p>Ważniejszy jest drugi wynik. Wyjątek w handlerze wycofał cały start: instancja nie powstała, a wywołujący dostał błąd Kafki. Handler działa w transakcji silnika, więc awaria systemu raportowego zatrzymuje procesy biznesowe.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Bufor zamiast wysyłki w transakcji</b></div><p>Sprawdzony wzorzec to zapis zdarzeń do lokalnej tabeli lub kolejki w tej samej transakcji (outbox) i wysyłka do Kafki osobnym procesem. Wtedy niedostępna Kafka oznacza opóźnienie raportów, a nie zatrzymanie sprzedaży.</p></aside>
""",
# 4 databases
f"""
<h3>Co widać w bazie laboratorium</h3>
{code("text", SCHEMA_OUT)}
<p>PostgreSQL działa domyślnie na poziomie izolacji <code>READ COMMITTED</code>, którego wymaga silnik, więc dla tej bazy nie trzeba nic zmieniać. Na SQL Server ten sam poziom bez <code>READ_COMMITTED_SNAPSHOT</code> oznacza blokady odczytu, stąd osobna uwaga w lekcji.</p>
<p>Dwie rzeczy w <code>ACT_GE_PROPERTY</code> mylą przy pierwszym kontakcie. <code>schema.version</code> ma wartość <code>fox</code>, pozostałość po poprzedniku Camundy, i nie mówi nic o wersji; prawdziwa wersja schematu jest w <code>ACT_GE_SCHEMA_LOG</code>. Wiersze <code>*.lock</code> to blokady, które silnik bierze przy starcie, wdrożeniu i planowaniu sprzątania, żeby kilka węzłów klastra nie robiło tego naraz.</p>
<p>Po całym kursie największa jest <code>act_hi_actinst</code> (24 MB przy 15 tysiącach wierszy), a dziennik jobów jest drugi. To typowy obraz: historia aktywności i jobów rośnie najszybciej, a tabele runtime pozostają małe, jeśli instancje się kończą.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Nie dodawaj indeksów w ciemno</b></div><p>Schemat 7.24 ma już 281 indeksów na tabelach Camundy. Zanim dołożysz własny, sprawdź plan zapytania (<code>EXPLAIN ANALYZE</code>) dla konkretnego wolnego zapytania. Każdy indeks spowalnia wstawianie, a silnik wstawia kilka wierszy na każdy krok procesu.</p></aside>
""",
# 5 upgrade
f"""
<h3>Skrypty aktualizacji w jarze silnika</h3>
<p>Skrypty nie są osobnym pobraniem: leżą w jarze <code>camunda-engine</code>, dla każdej bazy osobno, w dwóch kopiach (zwykłej i dla Liquibase). Treść ostatnich czterech pokazuje, jak duże są zmiany między wersjami minor:</p>
{code("text", UPG_OUT)}
<p>Każdy skrypt zaczyna się od wpisu do <code>ACT_GE_SCHEMA_LOG</code>, więc po aktualizacji tabela pokazuje całą drogę bazy. W tej bazie jest jeden wiersz z 7.24.0, bo schemat utworzył od razu starter. Skrypt 7.23 → 7.24 nie zmienia żadnej tabeli, dodaje tylko ten wpis. Wcześniejsze dodają kolumny i indeksy, przy czym <code>create index</code> na dużej tabeli historii potrafi trwać długo i blokować zapisy.</p>
<ol>
<li>Uruchom skrypty po kolei dla każdej wersji pośredniej, nigdy nie przeskakuj.</li>
<li>Zmierz czas skryptów na kopii produkcyjnej bazy; dodanie indeksu do tabeli z milionami wierszy jest tu zwykle najdłuższe.</li>
<li>Sprawdź <code>ACT_GE_SCHEMA_LOG</code> po aktualizacji: ostatni wiersz powinien mieć docelową wersję.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>7.24 to koniec drogi w wersji społecznościowej</b></div><p>7.24.0 z października 2025 jest ostatnim wydaniem społecznościowym, a poprawki 7.24.x wychodzą tylko jako Enterprise. Kolejny „upgrade” dla projektu bez subskrypcji to przejście na fork (Operaton, CIB seven) albo migracja na Camunda 8, o czym jest moduł 20.</p></aside>
""",
# 6 performance
f"""
<h3>Ile pracy ma baza na jedną instancję</h3>
<p>Prosty pomiar z liczników PostgreSQL daje wyczucie skali. Proces z jednym zadaniem użytkownika, sto instancji uruchomionych i ukończonych przez REST z jednego wątku:</p>
{code("text", PERF_OUT)}
<p>Na każdą instancję przypada około dziesięciu wstawionych wierszy i tyle samo aktualizacji, nawet przy tak krótkim procesie. Różnica między przebiegami bierze się z pracy w tle (job executor, metryki), która też trafia do liczników. Taki pomiar warto zrobić dla własnego typowego procesu przed rozmową z administratorem bazy o wymaganej wydajności.</p>
<table><thead><tr><th>Liczba</th><th>Skąd ją wziąć</th><th>Co mówi</th></tr></thead><tbody>
<tr><td>wiersze na instancję</td><td><code>pg_stat_database</code>, <code>getTableCount()</code> przed i po</td><td>obciążenie zapisu i wzrost bazy</td></tr>
<tr><td>czas wywołania REST</td><td>pomiar po stronie klienta</td><td>tu 13–18 ms na wywołanie z jednym wątkiem</td></tr>
<tr><td>joby z opóźnieniem</td><td>zapytanie o joby z <code>duedate</code> w przeszłości</td><td>czy job executor nadąża (moduł 7)</td></tr>
<tr><td>rozmiar tabel</td><td><code>pg_total_relation_size</code></td><td>czy sprzątanie historii działa</td></tr>
</tbody></table>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Najpierw sprzątanie, potem strojenie</b></div><p>Większość zgłoszeń „Camunda zwalnia” w dojrzałych systemach sprowadzała się do historii bez sprzątania i tabel runtime pełnych instancji, które nigdy się nie kończą. Zanim zaczniesz stroić pulę wątków i indeksy, sprawdź, czy działa job sprzątania i ile instancji wisi dłużej niż typowy czas procesu.</p></aside>
""",
]

EN = [
# 1
f"""
<h3>How many rows one instance leaves</h3>
<p>To make the history level concrete, I counted the rows of one short instance at level <code>full</code>: start with two variables, an asynchronous step, two variable updates, claiming and completing a task.</p>
{code("text", ROWS_OUT)}
<p>After the end there is not a single runtime row of this instance left, but history holds 25. The biggest contributors are <code>ACT_HI_DETAIL</code> (every variable change separately, six rows for four variables and two updates) and the user operation log (five entries, because the thread had an authenticated user). At level <code>audit</code> the same steps produce no row in <code>ACT_HI_DETAIL</code> at all (module 12).</p>
<table><thead><tr><th>Table</th><th>Rows</th><th>Where they come from</th></tr></thead><tbody>
<tr><td><code>act_hi_actinst</code></td><td>4</td><td>start event, step, task, end event</td></tr>
<tr><td><code>act_hi_varinst</code></td><td>4</td><td>amount, customer, score, approved: the last value of each</td></tr>
<tr><td><code>act_hi_detail</code></td><td>6</td><td>every value set and change</td></tr>
<tr><td><code>act_hi_op_log</code></td><td>5</td><td>start, variable changes, claim and completion by demo</td></tr>
<tr><td><code>act_hi_job_log</code></td><td>2</td><td>creation and execution of the asynchronous step's job</td></tr>
<tr><td><code>act_hi_identitylink</code></td><td>2</td><td>candidate group and assignment</td></tr>
</tbody></table>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Count your own processes before choosing a level</b></div><p>Multiply the rows of one typical instance by instances per day and by the TTL in days. For 25 rows, 50,000 instances a day and 180 days you get 225 million history rows. Such a calculation justifies <code>audit</code> or a shorter TTL better than a vague "history grows".</p></aside>
""",
# 2
f"""
<h3>Removal time computed at the end of the instance</h3>
{code("text", RT_OUT)}
<p>The engine wrote the same <code>REMOVAL_TIME_</code> into every history row of the instance when it ended. Cleanup therefore needs no joins: it deletes rows by one indexed column. A running instance has no removal time at all, so cleanup never touches the history of a process that is still running.</p>
<h3>Cleanup triggered by hand</h3>
{code("java", CLEAN_JAVA)}
{code("text", CLEAN_OUT)}
<ol>
<li>Without a configured batch window the engine scheduled no cleanup job. In production you must set the window, otherwise history keeps growing despite a TTL in every model.</li>
<li>Calling with <code>true</code> runs cleanup immediately, outside the window. 7,500 rows of 300 instances disappeared in 295 ms; the instance with a one-day TTL stayed.</li>
<li>An instance without a removal time is invisible to cleanup. That is what instances finished before the model had a TTL look like. The <code>setRemovalTimeToHistoricProcessInstances</code> batch recomputed the time and wrote it into the dependent tables as well.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A TTL added later does not work backwards</b></div><p>Changing the TTL in the model or via <code>updateProcessDefinitionHistoryTimeToLive</code> affects instances that end later. For those already finished you have to run the removal-time batch separately, ideally in chunks and outside peak hours.</p></aside>
""",
# 3
f"""
<h3>An extra receiver of history events</h3>
<p>In the lab I added a second handler next to the database writer with <code>CompositeDbHistoryEventHandler</code>. The handler counts events by type and, on demand, throws on instance start, pretending Kafka is down.</p>
{code("java", HANDLER_JAVA)}
{code("text", HANDLER_OUT)}
<p>The numbers show there are more events than rows: an activity gets an event at start, at end and sometimes on update, while the database gets one row that is updated later. A receiver outside the database must therefore merge events by id, not just append them.</p>
<p>The second result matters more. The exception in the handler rolled back the whole start: the instance was not created and the caller got the Kafka error. The handler runs inside the engine transaction, so a reporting outage stops business processes.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>A buffer instead of sending inside the transaction</b></div><p>The proven pattern is to write events to a local table or queue in the same transaction (outbox) and send them to Kafka from a separate process. Then an unavailable Kafka means delayed reports, not stopped sales.</p></aside>
""",
# 4
f"""
<h3>What the lab database shows</h3>
{code("text", SCHEMA_OUT)}
<p>PostgreSQL runs at isolation level <code>READ COMMITTED</code> by default, which is what the engine needs, so nothing has to change for this database. On SQL Server the same level without <code>READ_COMMITTED_SNAPSHOT</code> means read locks, hence the separate note in the lesson.</p>
<p>Two entries in <code>ACT_GE_PROPERTY</code> confuse people at first. <code>schema.version</code> holds <code>fox</code>, a leftover from Camunda's predecessor, and says nothing about the version; the real schema version is in <code>ACT_GE_SCHEMA_LOG</code>. The <code>*.lock</code> rows are locks the engine takes at startup, deployment and cleanup scheduling, so that several cluster nodes do not do it at once.</p>
<p>After the whole course the largest table is <code>act_hi_actinst</code> (24 MB for 15,000 rows), with the job log second. That is the typical picture: activity and job history grow fastest, while runtime tables stay small as long as instances end.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Do not add indexes blindly</b></div><p>The 7.24 schema already has 281 indexes on Camunda tables. Before adding your own, check the plan (<code>EXPLAIN ANALYZE</code>) of a specific slow query. Every index slows inserts, and the engine inserts several rows for every process step.</p></aside>
""",
# 5
f"""
<h3>Upgrade scripts inside the engine jar</h3>
<p>The scripts are not a separate download: they sit in the <code>camunda-engine</code> jar, per database, in two copies (plain and for Liquibase). The last four show how large the changes between minor versions are:</p>
{code("text", UPG_OUT)}
<p>Every script starts with an entry in <code>ACT_GE_SCHEMA_LOG</code>, so after upgrades the table shows the database's whole path. This database has a single 7.24.0 row because the starter created the schema directly. The 7.23 → 7.24 script changes no table and only adds that entry. Earlier ones add columns and indexes, and a <code>create index</code> on a large history table can take long and block writes.</p>
<ol>
<li>Run the scripts in order for every intermediate version, never skip one.</li>
<li>Time the scripts on a copy of the production database; adding an index to a table with millions of rows is usually the longest part.</li>
<li>Check <code>ACT_GE_SCHEMA_LOG</code> after the upgrade: the last row should show the target version.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>7.24 is the end of the road for the community edition</b></div><p>7.24.0 from October 2025 is the last community release, and 7.24.x fixes ship only as Enterprise. The next "upgrade" for a project without a subscription is a move to a fork (Operaton, CIB seven) or a migration to Camunda 8, covered in module 20.</p></aside>
""",
# 6
f"""
<h3>How much work one instance gives the database</h3>
<p>A simple measurement from PostgreSQL's counters gives a feel for scale. A process with one user task, a hundred instances started and completed over REST from one thread:</p>
{code("text", PERF_OUT)}
<p>Each instance accounts for about ten inserted rows and as many updates, even for such a short process. The difference between runs comes from background work (job executor, metrics), which also lands in the counters. It is worth doing this measurement for your own typical process before talking to the database administrator about required throughput.</p>
<table><thead><tr><th>Number</th><th>Where to get it</th><th>What it tells you</th></tr></thead><tbody>
<tr><td>rows per instance</td><td><code>pg_stat_database</code>, <code>getTableCount()</code> before and after</td><td>write load and database growth</td></tr>
<tr><td>REST call time</td><td>measured on the client</td><td>here 13–18 ms per call from one thread</td></tr>
<tr><td>late jobs</td><td>query for jobs with a past <code>duedate</code></td><td>whether the job executor keeps up (module 7)</td></tr>
<tr><td>table size</td><td><code>pg_total_relation_size</code></td><td>whether history cleanup works</td></tr>
</tbody></table>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Cleanup first, tuning second</b></div><p>Most "Camunda is getting slow" reports in mature systems came down to history without cleanup and runtime tables full of instances that never end. Before tuning the thread pool and indexes, check that the cleanup job runs and how many instances have been waiting longer than the typical process duration.</p></aside>
""",
]
