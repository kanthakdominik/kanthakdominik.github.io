import html, re


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


def extra(h):
    """Reading minutes of an addition (same formula as the Camunda 8 course, no minimum)."""
    if not h:
        return 0
    words = len(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).split())
    return round(words / 90 + h.count('<pre>') * 1.5)


CFG_OUT = """
STARTER-SB040 Setting up jobExecutor with corePoolSize=3, maxPoolSize:10
M07 A jobExecutor=SpringJobExecutor maxJobsPerAcquisition=3 waitTimeInMillis=5000 maxWait=60000
      lockTimeInMillis=300000 jobExecutorDeploymentAware=false defaultNumberOfRetries=3
      batchJobsPerSeed=100 invocationsPerBatchJob=1
"""

TP_OUT = """
M07 B 200 async jobs x 100 ms:  starts 3741 ms,  all done after 3858 ms,  [n1: 10 threads, 200 jobs]
M07 B 400 async jobs x 100 ms:  starts 6385 ms,  all done after 6400 ms,  [n1: 10 threads, 400 jobs]
M07 B 100 async jobs x 1000 ms: starts 11672 ms, all done after 11791 ms, [n1: 10 threads, 100 jobs]
same 100 x 100 ms with the job executor off on the starting node:  starts 1015-1137 ms
"""

TUNE_OUT = """
default (wait-time-in-millis 5000, max-wait 60000):
M07 D PT2S timer, 10 instances, delay before->after (ms): [5046, 5051, 5065, 5069, 5082, 5083, 5085, 5094, 5101, 5116]
M07 D R3/PT1S non-interrupting boundary (after 7 s and after 20 s): reminders=1 timer jobs left=0

--camunda.bpm.job-execution.wait-time-in-millis=500 --camunda.bpm.job-execution.max-wait=500:
M07 D PT2S timer, 10 instances, delay before->after (ms): [2049, 2062, 2080, 2088, 2122, 2137, 2147, 2159, 2173, 2173]
M07 D R3/PT1S non-interrupting boundary: reminders=3 timer jobs left=0
"""

CLUSTER_OUT = """
node n1 :8097 (starts the instances)    node n2 :8098, same PostgreSQL database
both with the job executor:
  100 x 1000 ms  -> n1: 100 jobs, n2: 0
  400 x 100 ms   -> n1: 400 jobs, n2: 0

n1 with --camunda.bpm.job-execution.enabled=false, n2 with Hikari default pool (10):
M07 B 100 async jobs x 100 ms: starts 1137 ms, all done after 396642 ms, [n2: 10 threads, 100 jobs]
  first job finished 07:13:24 (30 s after the start), last one 07:18:41
  n2 log: ENGINE-14006 Exception while executing job ...:
          CannotCreateTransactionException: Could not open JDBC Connection for transaction   (10 x)
  jstack n2: camundaTaskExecutor-1 ... HikariPool.getConnection ... DataSourceTransactionManager.doBegin

n2 with --spring.datasource.hikari.maximum-pool-size=25:
M07 B 100 async jobs x 100 ms: starts 1015 ms, all done after 4518 ms, [n2: 10 threads, 100 jobs]
"""

RETRY_OUT = """
M07 C m07retryDef (no cycle):          attempts at ms after start [24, 72, 96],      incident=1 retries=0
M07 C m07retry (R3/PT2S):              attempts at ms after start [14, 5038, 10067], incident=1 retries=0
M07 C after fixing the variable and setJobRetries(1): task=1 incidents=0 attempts total=4
"""

TIMER_OUT = """
M07 D timeDate in the past (2020-01-01T00:00:00Z): delay 59 ms
M07 D duration '2 minutes': deploy OK, at start:
      ProcessEngineException: ENGINE-09027 Exception while resolving duedate '2 minutes':
      Invalid format: "2 minutes" is malformed at " minutes"
"""

BATCH_OUT = """
List<String> ids = ... 1000 instances with a user task
Batch b = rs.deleteProcessInstancesAsync(ids, null, "cleanup test");

M07 F batch created in 137 ms: type=instance-deletion totalJobs=1000 jobsPerSeed=100 invocationsPerBatchJob=1
M07 F 1000 instances deleted after 6751 ms, left=0, batch still in runtime=1, historic batch end=false,
      historic instances deleted=1000
"""

PL = [
# 1 Czym jest job i Job Executor
f"""
<h3>Domyślne ustawienia i przepustowość w liczbach</h3>
<p>Laboratorium wypisuje konfigurację job executora prosto z obiektu silnika. Starter ustawia pulę od 3 do 10 wątków, a pobieranie jobów działa w paczkach po 3, z czekaniem do 5 sekund, gdy nie ma pracy:</p>
{code("text", CFG_OUT)}
<p>Następnie uruchomiłem serie instancji z jednym zadaniem asynchronicznym, które śpi 100 ms albo sekundę:</p>
{code("text", TP_OUT)}
<p>Job executor pracował na wszystkich 10 wątkach i kończył pracę zaraz po ostatnim starcie. Ciekawsza jest kolumna startów. 200 startów trwało 3,7 s, a 100 startów przy zadaniach sekundowych aż 11,7 s, podczas gdy te same starty z wyłączonym job executorem zajęły nieco ponad sekundę. Wątek startujący i wątki joba korzystają z tej samej puli 10 połączeń Hikari, a każdy job delegata z tego kursu bierze dwa połączenia (transakcja silnika i <code>REQUIRES_NEW</code>). Starty czekały więc na wolne połączenie. Lekcja o klastrze pokazuje, jak ta sama pula potrafi zatrzymać pracę zupełnie.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Pula połączeń razem z pulą wątków</b></div><p>Rozmiar puli połączeń dobieraj do sumy wątków job executora, wątków HTTP i liczby połączeń, które bierze jeden job. Dziesięć wątków joba przy dziesięciu połączeniach to za mało, jeśli cokolwiek otwiera drugą transakcję.</p></aside>
""",
# 2 Konfiguracja
f"""
<h3>wait-time-in-millis decyduje o punktualności timerów</h3>
<p>Timer <code>PT2S</code> powinien odpalić po dwóch sekundach. Zmierzyłem czas między krokiem przed timerem a krokiem po nim na dziesięciu instancjach, najpierw z domyślnymi ustawieniami, potem z krótszym czekaniem:</p>
{code("text", TUNE_OUT)}
<p>Przy domyślnej konfiguracji każdy dwusekundowy timer odpalił po około 5,1 s. Job timera nie jest podpowiadany executorowi tak jak kontynuacja asynchroniczna, więc czeka na kolejny cykl pobierania, a ten przy braku pracy trwa do 5 sekund. Po skróceniu <code>wait-time-in-millis</code> i <code>max-wait</code> do 500 ms opóźnienie spadło do 2,05–2,17 s.</p>
<p>Bardziej zaskakujący jest timer cykliczny <code>R3/PT1S</code> na nieprzerywającym zdarzeniu brzegowym. Z domyślnymi ustawieniami przypomnienie przyszło tylko raz, nawet po 20 sekundach, i nie został żaden job timera. Z czekaniem 500 ms przyszły trzy przypomnienia, zgodnie z modelem. Wygląda na to, że przy spóźnionym pierwszym odpaleniu kolejne terminy cyklu wypadły już w przeszłości i silnik uznał cykl za zakończony. Krótkie cykle (sekundy) są więc w C7 zawodne przy domyślnej konfiguracji; cykle liczone w minutach i godzinach nie mają tego problemu.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Krótsze czekanie to więcej zapytań</b></div><p>Każdy węzeł przy braku pracy odpytuje bazę co <code>wait-time-in-millis</code>. 500 ms na dziesięciu węzłach to 20 zapytań na sekundę do <code>ACT_RU_JOB</code>. W większości systemów lepiej zaakceptować kilkusekundową niedokładność timerów.</p></aside>
""",
# 3 Job Executor w klastrze
f"""
<h3>Dwa węzły, jedna baza i zakleszczenie puli połączeń</h3>
<p>Do klastra wystarczył drugi proces tej samej aplikacji na porcie 8098 podłączony do tej samej bazy PostgreSQL. Delegat zapisuje w dzienniku nazwę węzła, więc widać, kto wykonał który job:</p>
{code("text", CLUSTER_OUT)}
<p>Wyniki są trzy, każdy z innym morałem.</p>
<ol>
<li>Gdy oba węzły mają job executor, całą pracę wykonał węzeł, który tworzył instancje. Job utworzony lokalnie jest od razu podpowiadany lokalnemu executorowi, więc drugi węzeł dostaje pracę dopiero wtedy, gdy pierwszy nie nadąża i joby czekają w bazie. Równomierny rozkład pracy w klastrze nie jest więc gwarantowany.</li>
<li>Po wyłączeniu executora na pierwszym węźle wszystko przejął drugi, ale przez pierwsze 30 sekund nie wykonał nic. Dziesięć wątków wzięło po jednym połączeniu na transakcję silnika i czekało na drugie dla <code>REQUIRES_NEW</code>, a pula miała tylko 10 połączeń. Po 30 sekundach Hikari zgłosił błąd, joby się wycofały, ale nie zdołały zapisać zmniejszenia liczby ponowień, więc pozostały zablokowane do końca czasu blokady (5 minut). Ostatni job wykonał się po 396 sekundach.</li>
<li>Ten sam test z pulą 25 połączeń trwał 4,5 s. Część tego czasu to czekanie na cykl pobierania, bo drugi węzeł nie dostaje podpowiedzi o jobach utworzonych na pierwszym.</li>
</ol>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Proces, który „stoi” bez incydentu</b></div><p>Zakleszczenie puli nie daje incydentu ani zmniejszenia retries, tylko ostrzeżenia ENGINE-14006 i zablokowane joby z <code>LOCK_OWNER_</code>. Gdy instancje stoją na zadaniach asynchronicznych bez incydentów, sprawdź wątki w <code>jstack</code> i liczbę aktywnych połączeń.</p></aside>
""",
# 4 Retry, incydenty i operacje
f"""
<h3>Cykl ponowień w praktyce</h3>
<p>Dwa procesy z zadaniem asynchronicznym, które zawsze rzuca wyjątek: jeden bez konfiguracji ponowień, drugi z <code>camunda:failedJobRetryTimeCycle="R3/PT2S"</code>. Delegat zapisuje każdą próbę w osobnej transakcji, więc widać ich czasy:</p>
{code("text", RETRY_OUT)}
<p>Bez cyklu wszystkie trzy próby odbyły się w ciągu 100 ms, a incydent powstał od razu. Zewnętrzny system, który ma chwilową przerwę, nie ma szans się podnieść. Z cyklem <code>R3/PT2S</code> próby przyszły co 5 sekund, a nie co 2, z tego samego powodu co spóźnione timery: ponowienie to job z terminem w przyszłości, który czeka na cykl pobierania. Konfiguracja ponowień w minutach (na przykład <code>R5/PT5M</code>) zachowuje się zgodnie z oczekiwaniem, a sekundowe wartości warto czytać jako „nie wcześniej niż”.</p>
<p>Naprawa wygląda jak w Cockpicie: po usunięciu przyczyny (tu zmiana zmiennej) <code>setJobRetries(1)</code> ustawiło liczbę ponowień, job wykonał się czwarty raz, incydent zniknął, a instancja doszła do zadania użytkownika.</p>
""",
# 5 Timery
f"""
<h3>Termin w przeszłości i zły format</h3>
{code("text", TIMER_OUT)}
<p>Timer z datą z przeszłości nie jest błędem: odpalił 59 ms po wejściu w zdarzenie. Przydaje się to przy terminach liczonych z danych, na przykład „dzień przed wydarzeniem”, kiedy instancja startuje już po tym dniu; proces po prostu idzie dalej. Zły format czasu (<code>2 minutes</code> zamiast <code>PT2M</code>) wdraża się bez błędu, bo wartość mogłaby pochodzić z wyrażenia, i wybucha dopiero przy wejściu w zdarzenie. W tym przykładzie start się wycofał. Gdyby przed timerem był punkt asynchroniczny, skończyłoby się incydentem.</p>
<p>Pomiary z lekcji o konfiguracji uzupełniają obraz: przy domyślnych ustawieniach timer odpala z opóźnieniem do kilku sekund, a krótkie cykle mogą stracić powtórzenia.</p>
<table><thead><tr><th>Definicja</th><th>Wynik w laboratorium</th></tr></thead><tbody>
<tr><td><code>PT2S</code></td><td>około 5,1 s przy domyślnej konfiguracji, około 2,1 s przy czekaniu 500 ms</td></tr>
<tr><td><code>2020-01-01T00:00:00Z</code></td><td>natychmiast (59 ms)</td></tr>
<tr><td><code>R3/PT1S</code> na zdarzeniu nieprzerywającym</td><td>1 odpalenie przy domyślnej konfiguracji, 3 przy czekaniu 500 ms</td></tr>
<tr><td><code>2 minutes</code></td><td>wdrożenie przechodzi, błąd ENGINE-09027 przy wejściu w zdarzenie</td></tr>
</tbody></table>
""",
# 6 Batch
f"""
<h3>Usunięcie 1000 instancji batchem</h3>
{code("text", BATCH_OUT)}
<p>Wywołanie zwróciło się po 137 ms, bo tworzy tylko batch i job seed. Seed tworzy po 100 jobów naraz, a każdy job usuwa jedną instancję (<code>invocationsPerBatchJob=1</code>). Usunięcie tysiąca instancji zajęło 6,75 s pracy job executora, a w tym czasie aplikacja działała normalnie. Po usunięciu ostatniej instancji batch nadal był w runtime: kończy go dopiero job monitorujący, który sprawdza stan w kolejnym cyklu. Dla skryptów, które czekają na koniec, wiarygodnym sygnałem jest więc wpis w historii batcha z czasem zakończenia, a nie brak instancji.</p>
<p>Przy batchach na dziesiątki tysięcy instancji warto zwiększyć <code>invocationsPerBatchJob</code>, żeby jeden job obsługiwał kilka instancji, oraz pamiętać, że batch konkuruje z normalną pracą o te same wątki job executora.</p>
""",
]

EN = [
# 1
f"""
<h3>Default settings and throughput in numbers</h3>
<p>The lab prints the job executor configuration straight from the engine object. The starter sets a pool of 3 to 10 threads, and jobs are acquired in batches of 3, with a wait of up to 5 seconds when there is no work:</p>
{code("text", CFG_OUT)}
<p>Then I ran series of instances with one asynchronous task that sleeps 100 ms or a second:</p>
{code("text", TP_OUT)}
<p>The job executor worked on all 10 threads and finished right after the last start. The starts column is more interesting. 200 starts took 3.7 s, and 100 starts with one-second tasks as long as 11.7 s, while the same starts with the job executor turned off took just over a second. The starting thread and the job threads share the same pool of 10 Hikari connections, and each job of this course's delegate takes two connections (the engine transaction and <code>REQUIRES_NEW</code>). So the starts waited for a free connection. The cluster lesson shows how the same pool can stop work completely.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Size the connection pool together with the thread pool</b></div><p>Size the connection pool for the sum of job executor threads, HTTP threads and the number of connections one job takes. Ten job threads with ten connections are not enough if anything opens a second transaction.</p></aside>
""",
# 2
f"""
<h3>wait-time-in-millis decides how punctual timers are</h3>
<p>A <code>PT2S</code> timer should fire after two seconds. I measured the time between the step before the timer and the step after it on ten instances, first with the default settings, then with a shorter wait:</p>
{code("text", TUNE_OUT)}
<p>With the default configuration every two-second timer fired after about 5.1 s. A timer job is not hinted to the executor the way an asynchronous continuation is, so it waits for the next acquisition cycle, which lasts up to 5 seconds when there is no work. After shortening <code>wait-time-in-millis</code> and <code>max-wait</code> to 500 ms, the delay dropped to 2.05–2.17 s.</p>
<p>More surprising is the cyclic timer <code>R3/PT1S</code> on a non-interrupting boundary event. With the default settings the reminder came only once, even after 20 seconds, and no timer job remained. With a 500 ms wait three reminders came, as modelled. It looks as if, with the first firing late, the following dates of the cycle were already in the past and the engine considered the cycle finished. Short cycles (seconds) are therefore unreliable in C7 with the default configuration; cycles in minutes and hours do not have this problem.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A shorter wait means more queries</b></div><p>Each idle node queries the database every <code>wait-time-in-millis</code>. 500 ms on ten nodes is 20 queries per second against <code>ACT_RU_JOB</code>. In most systems it is better to accept timers that are a few seconds late.</p></aside>
""",
# 3
f"""
<h3>Two nodes, one database and a connection pool deadlock</h3>
<p>For a cluster, a second process of the same application on port 8098, connected to the same PostgreSQL database, was enough. The delegate writes the node name to the log, so you can see who ran which job:</p>
{code("text", CLUSTER_OUT)}
<p>There are three results, each with a different moral.</p>
<ol>
<li>When both nodes have a job executor, all the work was done by the node that created the instances. A job created locally is hinted to the local executor at once, so the second node gets work only when the first cannot keep up and jobs wait in the database. An even spread of work in a cluster is therefore not guaranteed.</li>
<li>After turning off the executor on the first node, the second took over everything, but for the first 30 seconds it did nothing. Ten threads each took one connection for the engine transaction and waited for a second one for <code>REQUIRES_NEW</code>, while the pool had only 10 connections. After 30 seconds Hikari reported an error and the jobs rolled back, but could not store the retry decrement, so they stayed locked until the lock time ran out (5 minutes). The last job ran after 396 seconds.</li>
<li>The same test with a pool of 25 connections took 4.5 s. Part of that is waiting for the acquisition cycle, because the second node gets no hint about jobs created on the first.</li>
</ol>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>A process that "stands still" without an incident</b></div><p>A pool deadlock gives no incident and no retry decrement, only ENGINE-14006 warnings and locked jobs with <code>LOCK_OWNER_</code> set. When instances stand on asynchronous tasks without incidents, check the threads with <code>jstack</code> and the number of active connections.</p></aside>
""",
# 4
f"""
<h3>The retry cycle in practice</h3>
<p>Two processes with an asynchronous task that always throws: one without retry configuration, the other with <code>camunda:failedJobRetryTimeCycle="R3/PT2S"</code>. The delegate records every attempt in a separate transaction, so their times are visible:</p>
{code("text", RETRY_OUT)}
<p>Without a cycle all three attempts happened within 100 ms, and the incident appeared at once. An external system with a brief outage has no chance to recover. With the <code>R3/PT2S</code> cycle the attempts came every 5 seconds, not every 2, for the same reason as the late timers: a retry is a job with a due date in the future that waits for the acquisition cycle. Retry settings in minutes (for example <code>R5/PT5M</code>) behave as expected; read values in seconds as "not earlier than".</p>
<p>The fix looks the same as in Cockpit: after removing the cause (here a variable change), <code>setJobRetries(1)</code> set the retries, the job ran a fourth time, the incident disappeared and the instance reached the user task.</p>
""",
# 5
f"""
<h3>A date in the past and a wrong format</h3>
{code("text", TIMER_OUT)}
<p>A timer with a date in the past is not an error: it fired 59 ms after entering the event. This helps with dates computed from data, for example "the day before the event", when the instance starts after that day; the process simply moves on. A wrong time format (<code>2 minutes</code> instead of <code>PT2M</code>) deploys without error, because the value might come from an expression, and fails only on entering the event. In this example the start rolled back. With an asynchronous point before the timer it would have ended as an incident.</p>
<p>The measurements from the configuration lesson complete the picture: with default settings a timer fires up to a few seconds late, and short cycles may lose repetitions.</p>
<table><thead><tr><th>Definition</th><th>Result in the lab</th></tr></thead><tbody>
<tr><td><code>PT2S</code></td><td>about 5.1 s with the default configuration, about 2.1 s with a 500 ms wait</td></tr>
<tr><td><code>2020-01-01T00:00:00Z</code></td><td>immediately (59 ms)</td></tr>
<tr><td><code>R3/PT1S</code> on a non-interrupting event</td><td>1 firing with the default configuration, 3 with a 500 ms wait</td></tr>
<tr><td><code>2 minutes</code></td><td>deploys; error ENGINE-09027 on entering the event</td></tr>
</tbody></table>
""",
# 6
f"""
<h3>Deleting 1000 instances with a batch</h3>
{code("text", BATCH_OUT)}
<p>The call returned after 137 ms, because it only creates the batch and a seed job. The seed creates 100 jobs at a time, and each job deletes one instance (<code>invocationsPerBatchJob=1</code>). Deleting a thousand instances took 6.75 s of job executor work, and the application ran normally in the meantime. After the last instance was deleted the batch was still in runtime: it is finished only by the monitor job, which checks the state in a later cycle. For scripts that wait for the end, the reliable signal is the batch history entry with an end time, not the absence of instances.</p>
<p>For batches over tens of thousands of instances, consider raising <code>invocationsPerBatchJob</code> so that one job handles several instances, and remember that a batch competes with normal work for the same job executor threads.</p>
""",
]
