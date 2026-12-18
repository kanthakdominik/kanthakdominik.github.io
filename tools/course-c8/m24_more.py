import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


BENCH_PY = """
# bench.py (excerpt): N instances of a chain of service tasks, worker threads complete the jobs
def worker():
    while not stop:
        r = post("/v2/jobs/activation", {"type": "step", "worker": "b", "timeout": 30000,
                                         "maxJobsToActivate": 32, "requestTimeout": 1000})
        for job in r["jobs"]:
            post(f"/v2/jobs/{job['jobKey']}/completion", {})

records_before = metric("zeebe_log_appender_record_appended_total")
# ... create N instances with 16 threads, wait until N * STEPS jobs are completed ...
"""

PART_OUT = """
                              1 partition                 3 partitions
steps3,  16 worker threads    89 inst/s, 268 jobs/s       82 inst/s, 245 jobs/s
steps20, 16 worker threads    20 inst/s, 410 jobs/s       24 inst/s, 487 jobs/s
steps20, 32 worker threads    334 / 478 jobs/s (2 runs)   611 jobs/s
broker CPU at 32 workers      244 %                       316 %   (machine: 4 cores)
"""

RECORDS_OUT = """
steps3:  1000 instances x 3 jobs   records appended: 57328  (57 per instance)
steps20:  300 instances x 20 jobs  records appended: 79058  (264 per instance)
"""

MSG_OUT = """
key order-1  -> messageKey 6755399441084994 partition 3
key order-2  -> messageKey 4503599627399817 partition 2
key order-3  -> messageKey 2251799813714650 partition 1
key order-1  -> messageKey 6755399441084996 partition 3
key order-1  -> messageKey 6755399441084997 partition 3

3000 messages, distinct keys:  log growth per partition {'1': 3000, '2': 3000, '3': 3000}
3000 messages, one key "ALL":  log growth per partition {'1': 0, '2': 9000, '3': 0}
"""

MI_XML = """
<bpmn:task id="each">
  <bpmn:multiInstanceLoopCharacteristics>
    <bpmn:extensionElements>
      <zeebe:loopCharacteristics inputCollection="=for i in 1..n return i" inputElement="item"/>
    </bpmn:extensionElements>
  </bpmn:multiInstanceLoopCharacteristics>
</bpmn:task>
"""

MI_OUT = """
1 instance  x  1000 items:   0.8 s   one partition
1 instance  x  5000 items:   5.4 s   one partition
1 instance  x 10000 items:  19.9 s   one partition (log +90031 positions, the others +0)
1 instance  x 20000 items:  70.7 s   one partition
10 instances x 1000 items:   3.5 s   partitions 1, 2, 3
"""

FLOW_OUT = """
$ curl localhost:9600/actuator/flowControl
{"1":{"requestLimiter":{"delegate":{"limit":100,"minLimit":1,"maxLimit":1000,"backoffRatio":0.9,
      "expectedRTT":200000000}},"writeRateLimit":null}, "2":{...}, "3":{...}}

$ curl -XPOST -H 'Content-Type: application/json' \\
    -d '{"write":{"enabled":true,"limit":300,"rampUp":"PT0S"}}' localhost:9600/actuator/flowControl

2000 creations, 16 threads:  200: 162   503: 1838
  503: {"title":"RESOURCE_EXHAUSTED","detail":"Expected to handle request, but all retries have been exhausted"}
zeebe_flow_control_total{context="userCommand",outcome="writeRateLimitExhausted",partition="1"} 1862.0

write limit off again:       200: 2000   727 creations/s
"""

SIZE_OUT = """
steps3, 300 instances, 16 worker threads
no payload                         391 jobs/s   activation responses   0.5 MB
100 KB variable, all variables     278 jobs/s   activation responses  90.5 MB
100 KB variable, fetchVariable     370 jobs/s   activation responses   0.5 MB
  ["orderId"]
"""

BIG_OUT = """
step 1: activation 200, jobs 1     complete with a = 3 MB -> OK
step 2: activation 200, jobs 1     complete with b = 3 MB -> OK
step 3: activation 200, jobs 0
incident MESSAGE_SIZE_EXCEEDED t3 The job with key '4503599627447120' can not be activated, because
with 5.7MiB it is larger than the configured message size (per default is 4 MB). Try to reduce the
size by reducing the number of fetched variables or modifying the variable values.

resolve without a fix              -> the incident comes back, still 0 jobs
PUT /v2/element-instances/{pi}/variables {"variables":{"a":null}}, then resolve
                                   -> activation 1 job, variables a (4 chars), b (3000000 chars)
"""

PL = [
# 1
f"""
<h3>Pomiar: czy więcej partycji przyspiesza</h3>
<p>Na maszynie z czterema rdzeniami porównałem klaster z jedną i z trzema partycjami. Proces to łańcuch zadań serwisowych, joby kończą wątki workera w Pythonie przez REST, a skrypt liczy też rekordy dopisane do logu:</p>
{code("python", BENCH_PY)}
{code("text", PART_OUT)}
<p>Przy szesnastu wątkach workera trzy partycje nie dały nic, bo wąskim gardłem byli workerzy, a nie broker. Dopiero przy trzydziestu dwóch wątkach różnica się pojawiła: trzy partycje przetworzyły 611 jobów na sekundę, jedna od 334 do 478 w dwóch przebiegach. Rozrzut między przebiegami pokazuje przy okazji, jak bardzo wyniki na współdzielonej maszynie zależą od tła. Broker zajął przy trzech partycjach ponad trzy rdzenie z czterech, więc kolejne partycje na tej maszynie już by nie pomogły.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Partycje skalują tylko z zasobami</b></div><p>Partycja to jednowątkowe przetwarzanie, które potrzebuje własnego rdzenia. Dokładanie partycji bez dokładania CPU i bez wystarczającej liczby workerów nie zwiększa przepustowości, tylko komplikuje klaster.</p></aside>
""",
# 2
f"""
<h3>Klucz korelacji wybiera partycję</h3>
<p>Na klastrze z trzema partycjami opublikowałem wiadomości z różnymi kluczami. Partycję widać w kluczu wiadomości, tak samo jak w kluczu instancji:</p>
{code("text", MSG_OUT)}
<p>Ten sam klucz zawsze trafia na tę samą partycję. Przy różnych kluczach log każdej partycji urósł tak samo, przy jednym wspólnym kluczu cała praca spadła na partycję 2, a pozostałe stały bezczynnie. W tym teście przepustowość publikacji była podobna, bo ograniczał ją klient, ale przy prawdziwym obciążeniu taka partycja nasyca się pierwsza.</p>
<h3>Wielkie multi-instance w jednej instancji</h3>
<p>Proces z zadaniem bez joba, wykonywanym równolegle dla każdego elementu listy, pokazał, ile kosztuje praca skupiona w jednej instancji:</p>
{code("xml", MI_XML)}
{code("text", MI_OUT)}
<p>Czas rośnie szybciej niż liczba elementów: dziesięć razy więcej elementów to dwadzieścia pięć razy dłużej, dwadzieścia razy więcej to prawie dziewięćdziesiąt razy dłużej. Ta sama praca podzielona na dziesięć instancji po tysiąc elementów rozłożyła się na trzy partycje i skończyła się w 3,5 sekundy zamiast prawie dwudziestu. Przy listach liczonych w tysiącach warto więc tworzyć osobne instancje dla porcji danych, zamiast jednej instancji z ogromną kolekcją.</p>
""",
# 3
f"""
<h3>Ograniczniki przepływu na żywym brokerze</h3>
<p>Endpoint <code>/actuator/flowControl</code> pokazuje stan ogranicznika żądań każdej partycji i pozwala w locie włączyć limit zapisu, czyli maksymalną liczbę rekordów na sekundę:</p>
{code("text", FLOW_OUT)}
<p>Limit 300 rekordów na sekundę na partycję przepuścił 162 z 2000 utworzeń, resztę broker odrzucił z tym samym błędem <code>RESOURCE_EXHAUSTED</code>, który znasz z przeciążenia. Metryka <code>zeebe_flow_control_total</code> mówi jednak, który ogranicznik zadziałał: etykieta <code>writeRateLimitExhausted</code> oznacza limit zapisu, a nie przeciążenie. Limit zapisu przydaje się, gdy magazyn drugorzędny albo dyski nie nadążają i lepiej spowolnić klientów, niż pozwolić, żeby opóźnienie eksportu rosło bez końca.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Ustawienie z Actuatora nie jest konfiguracją</b></div><p>Zmiana przez endpoint działa od razu na działającym brokerze i świetnie nadaje się do gaszenia pożaru. Stałe ustawienie powinno trafić do konfiguracji wdrożenia, żeby było widoczne w repozytorium i nie zależało od tego, kto i kiedy wywołał endpoint.</p></aside>
""",
# 4
f"""
<h3>Ile kosztuje duża zmienna</h3>
<p>Ten sam test co w pierwszej lekcji, tym razem ze zmienną o rozmiarze 100 KB w każdej instancji:</p>
{code("text", SIZE_OUT)}
<p>Bez ograniczenia pobieranych zmiennych odpowiedzi na aktywację jobów urosły z 0,5 do 90 MB, a przepustowość spadła o prawie jedną trzecią. Jedna linijka <code>fetchVariable</code> przywróciła wynik prawie do poziomu bez zmiennej. W starterze Spring Boot ten sam efekt daje lista zmiennych w adnotacji workera albo parametry metody z <code>@Variable</code>.</p>
<h3>Limit rozmiaru w czasie wykonania</h3>
<p>Każde pojedyncze polecenie mieściło się w limicie 4 MB, ale suma zmiennych instancji już nie:</p>
{code("text", BIG_OUT)}
<p>Dwa ukończenia jobów po 3 MB przeszły bez problemu. Trzeciego joba nie dało się już aktywować, bo razem ze wszystkimi zmiennymi miał 5,7 MB, i powstał incydent. Samo rozwiązanie incydentu nic nie dało. Pomogło dopiero zmniejszenie zmiennej i ponowne rozwiązanie. Ten błąd pojawia się więc daleko od miejsca, które go spowodowało, i zwykle dopiero na produkcji, gdy dane urosną.</p>
""",
# 5
f"""
<h3>Licz rekordy: pomiar dla krótkiego i długiego procesu</h3>
<p>Wskazówkę z lekcji łatwo sprawdzić licznikiem dopisanych rekordów:</p>
{code("text", RECORDS_OUT)}
<p>Każde zadanie serwisowe to około dwunastu rekordów w logu, między innymi aktywacja elementu, utworzenie joba, aktywacja, ukończenie, zakończenie elementu, przepływ sekwencji i kilka rekordów pomocniczych. Proces z dwudziestoma zadaniami generuje więc prawie pięć razy więcej pracy niż proces z trzema i w tym samym teście osiągnął 20 instancji na sekundę zamiast 89.</p>
<table>
<thead><tr><th>Wniosek z pomiarów</th><th>Co zrobić w projekcie</th></tr></thead>
<tbody>
<tr><td>ograniczeniem był najpierw worker, nie broker</td><td>zanim dołożysz partycji, sprawdź wykorzystanie CPU brokera i czas obsługi jobów</td></tr>
<tr><td>wyniki różnią się między przebiegami</td><td>powtarzaj test kilka razy i porównuj zakresy, nie pojedyncze liczby</td></tr>
<tr><td>zalegające joby z poprzedniego testu zawyżyły wynik</td><td>przed każdym pomiarem upewnij się, że kolejka jobów jest pusta, albo używaj nowych typów</td></tr>
<tr><td>praca rośnie z liczbą elementów</td><td>szacuj zasoby w rekordach na sekundę, mierzonych na własnych modelach</td></tr>
</tbody>
</table>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Fałszywy rekord prędkości</b></div><p>Pierwszy pomiar wpływu dużych zmiennych pokazał zaskakująco dobry wynik, bo workery kończyły joby z wcześniejszego testu przeciążeniowego, utworzone bez zmiennych. Licznik dobił do celu na cudzych jobach. Dopiero po opróżnieniu kolejki liczby miały sens.</p></aside>
""",
]

EN = [
# 1
f"""
<h3>Measured: do more partitions make it faster</h3>
<p>On a four-core machine I compared a cluster with one and with three partitions. The process is a chain of service tasks, jobs are completed by Python worker threads over REST, and the script also counts the records appended to the log:</p>
{code("python", BENCH_PY)}
{code("text", PART_OUT)}
<p>With sixteen worker threads three partitions gave nothing, because the workers were the bottleneck, not the broker. Only with thirty-two threads did a difference appear: three partitions processed 611 jobs per second, one partition between 334 and 478 in two runs. The spread between runs also shows how much results on a shared machine depend on background load. With three partitions the broker used more than three of the four cores, so further partitions would not help on this machine.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Partitions only scale with resources</b></div><p>A partition is single-threaded processing that needs a core of its own. Adding partitions without adding CPU and without enough workers does not raise throughput; it only complicates the cluster.</p></aside>
""",
# 2
f"""
<h3>The correlation key picks the partition</h3>
<p>On a cluster with three partitions I published messages with different keys. The partition shows in the message key, just as it does in an instance key:</p>
{code("text", MSG_OUT)}
<p>The same key always lands on the same partition. With distinct keys every partition's log grew equally; with one shared key all the work fell on partition 2 while the others sat idle. In this test publishing throughput was similar, because the client was the limit, but under real load such a partition saturates first.</p>
<h3>A huge multi-instance in one instance</h3>
<p>A process with a job-less task, run in parallel for each element of a list, showed what work concentrated in a single instance costs:</p>
{code("xml", MI_XML)}
{code("text", MI_OUT)}
<p>Time grows faster than the number of elements: ten times more elements took twenty-five times longer, twenty times more took almost ninety times longer. The same work split into ten instances of a thousand elements spread over three partitions and finished in 3.5 seconds instead of almost twenty. For lists counted in thousands, create separate instances for chunks of data rather than one instance with a huge collection.</p>
""",
# 3
f"""
<h3>Flow control on a live broker</h3>
<p>The <code>/actuator/flowControl</code> endpoint shows each partition's request limiter and lets you switch on a write limit, a maximum number of records per second, on the fly:</p>
{code("text", FLOW_OUT)}
<p>A limit of 300 records per second per partition let 162 of 2000 creations through; the broker rejected the rest with the same <code>RESOURCE_EXHAUSTED</code> error you know from overload. The <code>zeebe_flow_control_total</code> metric, however, says which limiter fired: the <code>writeRateLimitExhausted</code> label means the write limit, not overload. A write limit is useful when secondary storage or the disks cannot keep up and it is better to slow clients down than to let export lag grow without end.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>An Actuator setting is not configuration</b></div><p>A change through the endpoint takes effect immediately on a running broker and is great for firefighting. The permanent setting belongs in the deployment configuration, so it is visible in the repository and does not depend on who called the endpoint and when.</p></aside>
""",
# 4
f"""
<h3>What a large variable costs</h3>
<p>The same test as in the first lesson, this time with a 100 KB variable in every instance:</p>
{code("text", SIZE_OUT)}
<p>Without limiting the fetched variables, the job activation responses grew from 0.5 to 90 MB and throughput fell by almost a third. One line of <code>fetchVariable</code> brought the result back close to the no-variable level. In the Spring Boot starter the same effect comes from the variable list in the worker annotation or from method parameters with <code>@Variable</code>.</p>
<h3>The size limit at runtime</h3>
<p>Every single command fitted within the 4 MB limit, but the instance's variables taken together did not:</p>
{code("text", BIG_OUT)}
<p>Two job completions of 3 MB each went through without trouble. The third job could no longer be activated, because together with all variables it was 5.7 MB, and an incident was raised. Resolving the incident alone did nothing; only shrinking the variable and resolving again helped. This error therefore shows up far from the place that caused it, and usually only in production, once the data has grown.</p>
""",
# 5
f"""
<h3>Count records: a short and a long process measured</h3>
<p>The lesson's tip is easy to check with the appended-records counter:</p>
{code("text", RECORDS_OUT)}
<p>Each service task is about twelve records in the log, among them element activation, job creation, activation, completion, element completion, the sequence flow and a few auxiliary records. A process with twenty tasks therefore generates almost five times more work than one with three, and in the same test reached 20 instances per second instead of 89.</p>
<table>
<thead><tr><th>Finding from the measurements</th><th>What to do in a project</th></tr></thead>
<tbody>
<tr><td>the worker was the limit first, not the broker</td><td>before adding partitions, check broker CPU use and job handling time</td></tr>
<tr><td>results differ between runs</td><td>repeat a test several times and compare ranges, not single numbers</td></tr>
<tr><td>leftover jobs from a previous test inflated a result</td><td>before each measurement make sure the job queue is empty, or use new job types</td></tr>
<tr><td>work grows with the number of elements</td><td>estimate resources in records per second, measured on your own models</td></tr>
</tbody>
</table>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>A false speed record</b></div><p>The first measurement of the effect of large variables showed a surprisingly good result, because the workers were completing jobs from an earlier overload test, created without variables. The counter reached its target on someone else's jobs. Only after the queue had been drained did the numbers make sense.</p></aside>
""",
]
