import html, re


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


def extra(h):
    """Reading minutes of an addition (same formula as the Camunda 8 course, no minimum)."""
    if not h:
        return 0
    words = len(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).split())
    return round(words / 90 + h.count('<pre>') * 1.5)


STEP_JAVA = """
@Component("step")
public class Step implements JavaDelegate {
  public void execute(DelegateExecution ex) throws Exception {
    String act = ex.getCurrentActivityId(), bk = ex.getProcessBusinessKey();
    // 1) same transaction as the engine
    jdbc.update("insert into lab_log(bk, activity) values (?,?)", bk, act);
    // 2) own transaction (REQUIRES_NEW): survives every rollback, counts attempts
    newTx.executeWithoutResult(s -> jdbc.update(
        "insert into lab_audit(bk, activity, thread) values (?,?,?)", bk, act, Thread.currentThread().getName()));
    if (act.equals(ex.getVariable("failAt"))) throw new IllegalStateException("failure in " + act);
  }
}
// process: start -> s1 -> s2 -> s3 -> user task, started with failAt = "s2"
"""

SYNC_OUT = """
M06 B m06sync | start: exception: failure in s2
              | attempts (lab_audit, own tx): s1=1 s2=1 s3=0
              | lab_log rows kept:            s1=0 s2=0
              | incident=-
"""

VARIANTS_OUT = """
variant      async             start      attempts s1/s2/s3   lab_log s1   incident (activity)   failed job
m06sync      -                 exception  1 / 1 / 0           0            -                     -
m06before2   asyncBefore s2    200        1 / 3 / 0           1            s2                    s2, retries 0
m06before1   asyncBefore s1    200        3 / 3 / 0           0            s1                    s2, retries 0
m06after1    asyncAfter s1     200        1 / 3 / 0           1            s1                    s2, retries 0

threads in m06before2: s1@m06 (caller), s2@camundaTaskExecutor-2, -1, -3
"""

LAT_OUT = """
M06 C first: start call 5 ms
M06 C async latency start->s1 over 20 runs (ms): min=10 median=13 max=15
      all=[10, 10, 10, 11, 11, 11, 12, 12, 12, 13, 13, 13, 13, 13, 14, 14, 14, 14, 14, 15]
"""

PAR_JAVA = """
Bpmn.createExecutableProcess(key).camundaHistoryTimeToLive(1).startEvent().parallelGateway("fork")
  .serviceTask("p1").camundaDelegateExpression("${step}").camundaAsyncBefore().camundaExclusive(exclusive)
  .parallelGateway("join").userTask("wait").endEvent()
  .moveToNode("fork")
  .serviceTask("p2").camundaDelegateExpression("${step}").camundaAsyncBefore().camundaExclusive(exclusive)
  .connectTo("join");
// both tasks sleep 1000 ms
"""

PAR_OUT = """
M06 D exclusive=true:  user task after 2053 ms, attempts p1=1 p2=1,
      threads=[p1@camundaTaskExecutor-3, p2@camundaTaskExecutor-3]
M06 D exclusive=false: user task after 2084 ms, attempts p1=1 p2=2,
      threads=[p1@camundaTaskExecutor-2, p2@camundaTaskExecutor-1, p2@camundaTaskExecutor-3]

WARN [aTaskExecutor-1] org.camunda.bpm.engine.jobexecutor : ENGINE-14006 Exception while executing
     job 81136c20-...: OptimisticLockingException. To see the full stacktrace set logging level to DEBUG.
"""

PL = [
# 1 Model wykonania
f"""
<h3>Jedna transakcja do pierwszego wait state: pomiar</h3>
<p>Do sprawdzenia granic transakcji przyda się delegat, który zostawia dwa ślady. Pierwszy wiersz zapisuje w tej samej transakcji co silnik, drugi w osobnej transakcji <code>REQUIRES_NEW</code>, która przetrwa każde wycofanie i dzięki temu liczy próby:</p>
{code("java", STEP_JAVA)}
{code("text", SYNC_OUT)}
<p>Proces bez punktów asynchronicznych wykonał <code>s1</code> i <code>s2</code> w wątku wywołującym. Wyjątek w <code>s2</code> wycofał całość: nie ma instancji, a wiersz <code>lab_log</code> zapisany przez <code>s1</code> zniknął razem z nią, bo był w tej samej transakcji. Został tylko ślad w <code>lab_audit</code>, zapisany osobną transakcją. Tak samo zachowa się każdy efekt uboczny poza bazą, na przykład wysłany e-mail albo wywołanie REST: silnik go nie cofnie, chociaż z punktu widzenia procesu krok <code>s1</code> nigdy się nie wydarzył.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Wycofanie nie cofa świata</b></div><p>Wycofanie transakcji obejmuje tylko to, co zapisano w tej samej bazie i tej samej transakcji. Każde wywołanie zewnętrzne przed wait state może zostać powtórzone albo zostać „sierotą”, której proces nie pamięta.</p></aside>
""",
# 2 asyncBefore i asyncAfter
f"""
<h3>Gdzie wraca proces po błędzie: cztery warianty</h3>
<p>Ten sam łańcuch <code>s1 → s2 → s3</code> z błędem w <code>s2</code> wdrożyłem w czterech wariantach i po wyczerpaniu ponowień policzyłem próby każdego kroku:</p>
{code("text", VARIANTS_OUT)}
<p>Tabela pokazuje, że punkt asynchroniczny wyznacza miejsce, od którego job executor powtarza pracę.</p>
<ol>
<li>Z <code>asyncBefore</code> na <code>s2</code> krok <code>s1</code> wykonał się raz, w wątku wywołującym, i jego zapis został zatwierdzony. Ponawiane było tylko <code>s2</code>, za każdym razem w innym wątku job executora.</li>
<li>Z <code>asyncBefore</code> na <code>s1</code> job obejmuje oba kroki, więc każda z trzech prób wykonała <code>s1</code> od nowa. Jeśli <code>s1</code> obciąża kartę klienta, klient zapłacił trzy razy.</li>
<li><code>asyncAfter</code> na <code>s1</code> daje ten sam efekt co <code>asyncBefore</code> na <code>s2</code>: <code>s1</code> raz, <code>s2</code> trzy razy.</li>
</ol>
<p>Warto też spojrzeć na kolumnę incydentu. Przy <code>asyncBefore s1</code> i <code>asyncAfter s1</code> incydent jest przypisany do aktywności <code>s1</code>, bo tam stoi job, chociaż błąd wystąpił w <code>s2</code>. Właściwe miejsce błędu podaje dopiero pole <code>failedActivityId</code> joba. W Cockpicie oznacza to, że czerwona plamka stoi na innym zadaniu niż to, które rzuciło wyjątek.</p>

<h3>Opóźnienie kontynuacji</h3>
{code("text", LAT_OUT)}
<p>Od wywołania startu do wykonania <code>s1</code> w wątku job executora mijało od 10 do 15 ms. Job zapisany w tej samej aplikacji jest podpowiadany executorowi od razu po zatwierdzeniu transakcji, więc nie czeka na kolejny cykl odpytywania bazy. W klastrze kilku węzłów job może podjąć inny węzeł i wtedy opóźnienie zależy od jego cyklu.</p>
""",
# 3 Gdzie stawiać save pointy
f"""
<h3>Reguła z liczb</h3>
<p>Wyniki z poprzedniej lekcji dają prostą regułę doboru punktu zapisu: punkt asynchroniczny stawiamy tak, żeby ponowienie obejmowało tylko krok, który może się nie udać, i nic, co już się udało.</p>
<table><thead><tr><th>Sytuacja</th><th>Gdzie punkt zapisu</th><th>Dlaczego (z pomiaru)</th></tr></thead><tbody>
<tr><td>Wywołanie systemu, który może być niedostępny</td><td><code>asyncBefore</code> na tym zadaniu</td><td>błąd nie wraca do wywołującego, ponawiany jest tylko ten krok</td></tr>
<tr><td>Krok nieidempotentny, po którym jest coś ryzykownego</td><td><code>asyncAfter</code> na kroku nieidempotentnym</td><td>wariant <code>m06after1</code>: <code>s1</code> wykonało się raz mimo trzech prób <code>s2</code></td></tr>
<tr><td>Punkt asynchroniczny przed kilkoma krokami naraz</td><td>unikać</td><td>wariant <code>m06before1</code>: każdy krok powtórzony przy każdej próbie</td></tr>
<tr><td>Start z API, który ma szybko odpowiedzieć</td><td><code>asyncBefore</code> na pierwszym kroku</td><td>start trwał 5 ms, praca poszła do job executora</td></tr>
</tbody></table>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Diagnoza po incydencie</b></div><p>Przy incydencie na zadaniu z <code>asyncAfter</code> zajrzyj w szczegóły joba. <code>failedActivityId</code> powie, który krok rzucił wyjątek, a ślad stosu pokaże, czy to ten sam krok, na którym stoi incydent.</p></aside>
""",
# 4 Integracja z transakcjami Springa
f"""
<h3>Dwie transakcje w jednym delegacie</h3>
<p>Delegat <code>step</code> z tego modułu korzysta z obu możliwości naraz. Zapis do <code>lab_log</code> idzie przez ten sam <code>DataSource</code> i ten sam menedżer transakcji co silnik, więc dzieli z nim los. Zapis do <code>lab_audit</code> idzie przez <code>TransactionTemplate</code> z propagacją <code>REQUIRES_NEW</code>: Spring zawiesza bieżącą transakcję, otwiera nową i zatwierdza ją od razu.</p>
<table><thead><tr><th>Wariant</th><th>lab_log (wspólna transakcja)</th><th>lab_audit (REQUIRES_NEW)</th></tr></thead><tbody>
<tr><td>synchroniczny, błąd w <code>s2</code></td><td>0 wierszy: wycofane z instancją</td><td>s1 i s2 zapisane</td></tr>
<tr><td><code>asyncBefore s2</code>, trzy próby</td><td>1 wiersz z <code>s1</code>, żaden z <code>s2</code></td><td>s1 raz, s2 trzy razy</td></tr>
</tbody></table>
<p>To dobry wzorzec do dziennika prób i audytu, ale niebezpieczny jako sposób zapisu danych biznesowych. Dane zapisane w <code>REQUIRES_NEW</code> zostają, nawet gdy proces się wycofa, więc baza aplikacji i stan procesu przestają się zgadzać. Do danych biznesowych używaj wspólnej transakcji, a <code>REQUIRES_NEW</code> zostaw dla zapisów, które mają przetrwać właśnie dlatego, że coś się nie udało.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Osobna baza aplikacji</b></div><p>Jeśli aplikacja ma własną bazę z osobnym menedżerem transakcji, zapisy w delegacie zachowują się jak <code>lab_audit</code>, a nie jak <code>lab_log</code>. Wspólną transakcję masz tylko przy tym samym <code>DataSource</code>.</p></aside>
""",
# 5 Optimistic locking
f"""
<h3>Równoległe gałęzie bez exclusive: pomiar</h3>
<p>Proces z dwiema równoległymi gałęziami, każda z zadaniem asynchronicznym śpiącym sekundę, zbiega się na bramce równoległej. Uruchomiłem go raz z domyślnym <code>exclusive=true</code>, raz z <code>exclusive=false</code>:</p>
{code("java", PAR_JAVA)}
{code("text", PAR_OUT)}
<p>Przy <code>exclusive=true</code> oba joby wykonał ten sam wątek po kolei: dwie sekundy, po jednej próbie każdego zadania. Przy <code>exclusive=false</code> zadania ruszyły równolegle w dwóch wątkach, ale obie transakcje dotarły do bramki łączącej i próbowały zmienić to samo wykonanie nadrzędne. Druga dostała <code>OptimisticLockingException</code>, job executor zapisał ostrzeżenie ENGINE-14006 i ponowił job, więc <code>p2</code> wykonało się dwa razy. Łączny czas wyszedł taki sam jak przy wykonaniu sekwencyjnym, a jedno zadanie wykonało się podwójnie.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Zostaw exclusive włączone</b></div><p>Wyłączenie <code>exclusive</code> dla „przyspieszenia” równoległych gałęzi to częsty pomysł, który kończy się podwójnymi wywołaniami i ostrzeżeniami w logach. Prawdziwy zysk z równoległości dają dopiero zadania zewnętrzne (external tasks) albo osobne instancje procesu.</p></aside>
""",
]

EN = [
# 1
f"""
<h3>One transaction up to the first wait state: a measurement</h3>
<p>To check transaction boundaries, a delegate that leaves two traces helps. It writes the first row in the same transaction as the engine, and the second in a separate <code>REQUIRES_NEW</code> transaction, which survives every rollback and therefore counts attempts:</p>
{code("java", STEP_JAVA)}
{code("text", SYNC_OUT)}
<p>The process without asynchronous points ran <code>s1</code> and <code>s2</code> in the calling thread. The exception in <code>s2</code> rolled back everything: there is no instance, and the <code>lab_log</code> row written by <code>s1</code> disappeared with it, because it was in the same transaction. Only the <code>lab_audit</code> trace remains, written in a separate transaction. Any side effect outside the database behaves the same way, for example a sent e-mail or a REST call: the engine does not undo it, although from the process's point of view step <code>s1</code> never happened.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A rollback does not undo the world</b></div><p>A transaction rollback covers only what was written in the same database and the same transaction. Every external call before a wait state may be repeated or become an "orphan" the process does not remember.</p></aside>
""",
# 2
f"""
<h3>Where the process returns after an error: four variants</h3>
<p>I deployed the same chain <code>s1 → s2 → s3</code> with an error in <code>s2</code> in four variants and, after the retries were used up, counted the attempts of each step:</p>
{code("text", VARIANTS_OUT)}
<p>The table shows that the asynchronous point marks where the job executor repeats work from.</p>
<ol>
<li>With <code>asyncBefore</code> on <code>s2</code>, step <code>s1</code> ran once, in the calling thread, and its write was committed. Only <code>s2</code> was retried, each time in a different job executor thread.</li>
<li>With <code>asyncBefore</code> on <code>s1</code>, the job covers both steps, so each of the three attempts ran <code>s1</code> again. If <code>s1</code> charges the customer's card, the customer paid three times.</li>
<li><code>asyncAfter</code> on <code>s1</code> has the same effect as <code>asyncBefore</code> on <code>s2</code>: <code>s1</code> once, <code>s2</code> three times.</li>
</ol>
<p>The incident column is worth a look too. With <code>asyncBefore s1</code> and <code>asyncAfter s1</code> the incident is attached to activity <code>s1</code>, because that is where the job sits, although the error happened in <code>s2</code>. Only the job's <code>failedActivityId</code> field gives the real place of the error. In Cockpit this means the red marker sits on a different task from the one that threw the exception.</p>

<h3>Continuation latency</h3>
{code("text", LAT_OUT)}
<p>From the start call to the execution of <code>s1</code> in a job executor thread took 10 to 15 ms. A job created in the same application is hinted to the executor right after the transaction commits, so it does not wait for the next database polling cycle. In a cluster of several nodes another node may pick up the job, and then the latency depends on its cycle.</p>
""",
# 3
f"""
<h3>A rule from the numbers</h3>
<p>The results of the previous lesson give a simple rule for choosing a save point: place the asynchronous point so that a retry covers only the step that may fail, and nothing that has already succeeded.</p>
<table><thead><tr><th>Situation</th><th>Where the save point goes</th><th>Why (from the measurement)</th></tr></thead><tbody>
<tr><td>Calling a system that may be unavailable</td><td><code>asyncBefore</code> on that task</td><td>the error does not return to the caller; only this step is retried</td></tr>
<tr><td>A non-idempotent step followed by something risky</td><td><code>asyncAfter</code> on the non-idempotent step</td><td>variant <code>m06after1</code>: <code>s1</code> ran once despite three attempts of <code>s2</code></td></tr>
<tr><td>An asynchronous point before several steps at once</td><td>avoid</td><td>variant <code>m06before1</code>: every step repeated on every attempt</td></tr>
<tr><td>A start from an API that must answer quickly</td><td><code>asyncBefore</code> on the first step</td><td>the start took 5 ms; the work went to the job executor</td></tr>
</tbody></table>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Diagnosis after an incident</b></div><p>For an incident on a task with <code>asyncAfter</code>, look at the job details. <code>failedActivityId</code> tells you which step threw the exception, and the stack trace shows whether it is the same step the incident sits on.</p></aside>
""",
# 4
f"""
<h3>Two transactions in one delegate</h3>
<p>The <code>step</code> delegate in this module uses both options at once. The write to <code>lab_log</code> goes through the same <code>DataSource</code> and the same transaction manager as the engine, so it shares the engine's fate. The write to <code>lab_audit</code> goes through a <code>TransactionTemplate</code> with <code>REQUIRES_NEW</code> propagation: Spring suspends the current transaction, opens a new one and commits it at once.</p>
<table><thead><tr><th>Variant</th><th>lab_log (shared transaction)</th><th>lab_audit (REQUIRES_NEW)</th></tr></thead><tbody>
<tr><td>synchronous, error in <code>s2</code></td><td>0 rows: rolled back with the instance</td><td>s1 and s2 stored</td></tr>
<tr><td><code>asyncBefore s2</code>, three attempts</td><td>1 row from <code>s1</code>, none from <code>s2</code></td><td>s1 once, s2 three times</td></tr>
</tbody></table>
<p>This is a good pattern for an attempt log and auditing, but a dangerous way to store business data. Data written in <code>REQUIRES_NEW</code> stays even when the process rolls back, so the application database and the process state stop matching. Use the shared transaction for business data, and keep <code>REQUIRES_NEW</code> for writes that must survive precisely because something failed.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A separate application database</b></div><p>If the application has its own database with a separate transaction manager, writes in a delegate behave like <code>lab_audit</code>, not like <code>lab_log</code>. You get a shared transaction only with the same <code>DataSource</code>.</p></aside>
""",
# 5
f"""
<h3>Parallel branches without exclusive: a measurement</h3>
<p>A process with two parallel branches, each with an asynchronous task that sleeps for a second, joins at a parallel gateway. I ran it once with the default <code>exclusive=true</code> and once with <code>exclusive=false</code>:</p>
{code("java", PAR_JAVA)}
{code("text", PAR_OUT)}
<p>With <code>exclusive=true</code> the same thread ran both jobs one after the other: two seconds, one attempt per task. With <code>exclusive=false</code> the tasks started in parallel in two threads, but both transactions reached the joining gateway and tried to change the same parent execution. The second one got an <code>OptimisticLockingException</code>, the job executor logged warning ENGINE-14006 and retried the job, so <code>p2</code> ran twice. The total time was the same as with sequential execution, and one task ran twice.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Keep exclusive on</b></div><p>Turning off <code>exclusive</code> to "speed up" parallel branches is a common idea that ends with duplicate calls and warnings in the logs. Real gains from parallelism come from external tasks or separate process instances.</p></aside>
""",
]
