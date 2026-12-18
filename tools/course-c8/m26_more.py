import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


REVIEW_PY = """
# review.py (excerpt): an automatic first pass of the checklist over a BPMN file
for g in proc.iter(B + "exclusiveGateway"):
    outs = [f for f in flows if f.get("sourceRef") == g.get("id")]
    if len(outs) > 1 and not g.get("default"):
        report("Model", g, "no default flow")
timers = {b.get("attachedToRef") for b in boundaries if b.find(B + "timerEventDefinition") is not None}
for e in proc.iter(B + "userTask"):
    if e.get("id") not in timers:
        report("Model", e, "waits with no timer boundary event")
for m in root.iter(B + "message"):
    if m.find(f".//{Z}subscription") is None:
        report("Model", m, "no correlation key")
# ... output mappings, retries, assignment, embedded C7 forms, migrator listener, outputCollection
"""

REVIEW_OUT = """
== order.bpmn (module 20): 7 findings
  Data       serviceTask 'checkStock': job type 'check-stock' without output mapping: every worker variable lands in the process
  Code       serviceTask 'checkStock': retries not set: default 3, backoff only if the worker sets it
  Model      userTask 'Approve order': user task without assignee or candidate groups
  ...
== invoice-c8.bpmn (module 25, after conversion): 10 findings
  Model      userTask 'Approve invoice': waits with no timer boundary event
  Model      receiveTask 'Wait for payment': waits with no timer boundary event
  Operations startEvent 'start': migrator execution listener still present
  Model      userTask 'Approve invoice': C7 embedded form reference, not a working form
  Data       userTask 'Review': multi-instance without outputCollection
  ...
"""

PL = [
# 1
"""
<h3>Te same błędy, zmierzone w tym kursie</h3>
<p>Każdy wiersz tabeli z lekcji ma swój odpowiednik w eksperymencie, który zrobiliśmy na działającym klastrze 8.10. Liczby pomagają przekonać zespół, że to nie są teoretyczne ostrzeżenia:</p>
<table>
<thead><tr><th>Błąd</th><th>Co pokazał eksperyment</th><th>Moduł</th></tr></thead>
<tbody>
<tr><td>worker bez idempotencji</td><td>worker zabity po zapisie do bazy: po upływie timeoutu ten sam job przyszedł drugi raz i w tabeli były dwa wiersze</td><td>12</td></tr>
<tr><td>wszystkie zmienne w każdym jobie</td><td>przy zmiennej 100 KB odpowiedzi na aktywację urosły z 0,5 do 90 MB, a przepustowość spadła o prawie jedną trzecią</td><td>24</td></tr>
<tr><td>błędy biznesowe jako wyjątki</td><td>wyjątek w workerze ze startera to trzy natychmiastowe ponowienia i incydent ze stosem, zamiast ścieżki w modelu</td><td>9 i 11</td></tr>
<tr><td>brak testów procesu</td><td>literówka <code>approve</code> zamiast <code>approved</code> przeszła wdrożenie, a test CPT złapał ją z czytelnym komunikatem</td><td>20</td></tr>
<tr><td>monitoring tylko infrastruktury</td><td>po restarcie z pustą bazą zdrowie i gotowość były zielone, a wyszukiwanie nie widziało żadnej nowej instancji</td><td>23</td></tr>
<tr><td>zbyt duże dane w instancji</td><td>dwa ukończenia po 3 MB przeszły, trzeci job nie dał się aktywować i powstał incydent rozmiaru</td><td>24</td></tr>
</tbody>
</table>
<p>Wspólny mianownik jest jeden: żaden z tych błędów nie zatrzymał wdrożenia. Silnik przyjął model i kod, a problem wyszedł dopiero w czasie działania, często daleko od miejsca, które go spowodowało.</p>
""",
# 2
"""
<h3>Zasady modelowania w liczbach</h3>
<p>Dwie zasady z tej lekcji mają bezpośredni wpływ na wydajność, co pokazały pomiary z modułu 24:</p>
<table>
<thead><tr><th>Zasada</th><th>Pomiar</th></tr></thead>
<tbody>
<tr><td>jeden poziom szczegółowości, bez rozbijania pracy na drobne kroki techniczne</td><td>każde zadanie serwisowe to około dwunastu rekordów w logu; proces z dwudziestoma zadaniami osiągnął 20 instancji na sekundę, z trzema 89</td></tr>
<tr><td>dzielenie dużych porcji pracy na wiele instancji</td><td>10 000 elementów multi-instance w jednej instancji trwało 19,9 s, ta sama praca w dziesięciu instancjach 3,5 s</td></tr>
<tr><td>dane w procesie minimalne</td><td>limit 4 MB dotyczy sumy zmiennych przekazywanych do joba, a nie pojedynczego polecenia</td></tr>
</tbody>
</table>
<p>Czytelność i wydajność idą tu w parze: model opisujący pracę biznesową, a nie każde wywołanie techniczne, jest zarówno łatwiejszy do zrozumienia, jak i tańszy w wykonaniu.</p>
""",
# 3
"""
<h3>Zasady kodu potwierdzone eksperymentami</h3>
<p>Kilka zasad z listy wygląda na oczywiste, dopóki nie zobaczy się ich złamania na żywo:</p>
<table>
<thead><tr><th>Zasada</th><th>Co się stało, gdy jej zabrakło</th><th>Moduł</th></tr></thead>
<tbody>
<tr><td>timeout dłuższy niż obsługa</td><td>spóźniony worker A zakończył job po timeoucie z odpowiedzią 204, a worker B, który w międzyczasie dostał ten sam job, usłyszał 404; obie obsługi już się wykonały</td><td>10</td></tr>
<tr><td>świadoma konfiguracja workera</td><td>starter domyślnie obsługuje joby jednym wątkiem: 100 jobów po 200 ms trwało 21 s, z ośmioma wątkami 3,5 s</td><td>10</td></tr>
<tr><td>ponowienia z opóźnieniem</td><td>rozwiązanie incydentów dla całej instancji albo zbiorczo ustawia jobowi jedną próbę; bez naprawy przyczyny incydent wraca przy pierwszej porażce</td><td>11</td></tr>
<tr><td>aktualny klient i API</td><td>ścieżki <code>/v1/*</code> są jeszcze w specyfikacji, ale klaster 8.10 odpowiada na nie 404</td><td>19</td></tr>
<tr><td>runbook i kopie przed zmianą</td><td>jedna nieudana próba przeskoku z 8.8 na 8.10 zmieniła dane tak, że nie uruchomiła się już żadna wersja</td><td>23</td></tr>
</tbody>
</table>
""",
# 4
f"""
<h3>Pierwsze przejście listy jako skrypt</h3>
<p>Część pytań z listy da się sprawdzić automatycznie na samym pliku BPMN. Krótki skrypt w Pythonie przeszedł po modelach z modułów 20 i 25:</p>
{code("python", REVIEW_PY)}
{code("text", REVIEW_OUT)}
<p>Model po konwersji z Camundy 7 dostał dziesięć uwag, w tym pozostawiony listener migratora i odniesienie do formularza, którego C8 nie wyświetli. Część uwag to świadome decyzje, na przykład brak timeoutu przy zadaniu, które ma czekać do skutku. Skrypt nie zastąpi przeglądu, ale zamienia pytanie „czy ktoś o tym pomyślał?” w listę konkretnych miejsc do omówienia w pull requeście.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Wyjątki zapisuj w modelu</b></div><p>Gdy decyzja jest świadoma, zapisz ją w dokumentacji elementu, a skrypt niech pomija elementy z takim oznaczeniem. Za pół roku nikt nie będzie pamiętał, czy brak timeoutu był decyzją, czy przeoczeniem.</p></aside>
""",
# 5
"""
<h3>Na co zwrócić uwagę w odpowiedziach</h3>
<p>Dobra odpowiedź na pytania kontrolne nie powtarza definicji, tylko odwołuje się do zachowania, które da się pokazać. Dla kilku pytań podpowiedź, czego szukać:</p>
<table>
<thead><tr><th>Pytanie</th><th>Konkret, który warto przywołać</th></tr></thead>
<tbody>
<tr><td>1. skalowanie bez bazy relacyjnej</td><td>partycja to osobny log i stan przetwarzany przez jednego lidera; trzy partycje pomogły dopiero wtedy, gdy workery i CPU nadążały</td></tr>
<tr><td>2. worker pada w połowie joba</td><td>job wraca po timeoucie do innego workera, a ukończenie nie sprawdza, który worker go aktywował</td></tr>
<tr><td>4. wiadomość przed instancją</td><td>bez czasu życia wiadomość przepada, choć publikacja zwraca sukces; z czasem życia czeka w buforze</td></tr>
<tr><td>5. nieaktualny Operate</td><td>eksport do bazy relacyjnej domyślnie co 500 ms, mediana opóźnienia około pół sekundy</td></tr>
<tr><td>8. migracja delegatów</td><td>poza semantyką transakcji: zmienne w formacie Javy i listy JSON, których migrator nie przenosi, oraz nowe klucze korelacji</td></tr>
<tr><td>10. aktualizacja do 8.10</td><td>kolejno przez 8.9, kopia tuż przed, sprawdzenie <code>upgradeReadiness</code>, brak drogi powrotnej poza odtworzeniem</td></tr>
</tbody>
</table>
<p>Dziękuję za przejście kursu. Działające przykłady kodu i aktualizacje materiału znajdziesz w sekcji Camunda na tej stronie.</p>
""",
]

EN = [
# 1
"""
<h3>The same mistakes, measured in this course</h3>
<p>Every row of the lesson's table has a counterpart in an experiment we ran on a live 8.10 cluster. The numbers help convince a team that these are not theoretical warnings:</p>
<table>
<thead><tr><th>Mistake</th><th>What the experiment showed</th><th>Module</th></tr></thead>
<tbody>
<tr><td>a worker without idempotency</td><td>a worker killed after writing to its database: after the timeout the same job came a second time and the table had two rows</td><td>12</td></tr>
<tr><td>all variables in every job</td><td>with a 100 KB variable the activation responses grew from 0.5 to 90 MB and throughput fell by almost a third</td><td>24</td></tr>
<tr><td>business errors as exceptions</td><td>an exception in a starter worker means three immediate retries and an incident with a stack trace instead of a path in the model</td><td>9 and 11</td></tr>
<tr><td>no process tests</td><td>the typo <code>approve</code> instead of <code>approved</code> passed deployment, and a CPT test caught it with a readable message</td><td>20</td></tr>
<tr><td>infrastructure-only monitoring</td><td>after a restart with an empty database, health and readiness were green while search saw no new instance at all</td><td>23</td></tr>
<tr><td>too much data in an instance</td><td>two completions of 3 MB each went through, the third job could not be activated and a size incident was raised</td><td>24</td></tr>
</tbody>
</table>
<p>There is one common denominator: none of these mistakes stopped a deployment. The engine accepted the model and the code, and the problem surfaced only at runtime, often far from the place that caused it.</p>
""",
# 2
"""
<h3>Modelling principles in numbers</h3>
<p>Two of this lesson's principles directly affect performance, as the measurements in module 24 showed:</p>
<table>
<thead><tr><th>Principle</th><th>Measurement</th></tr></thead>
<tbody>
<tr><td>one level of detail, without splitting work into small technical steps</td><td>each service task is about twelve log records; a process with twenty tasks reached 20 instances per second, one with three reached 89</td></tr>
<tr><td>splitting large batches of work into many instances</td><td>10,000 multi-instance elements in one instance took 19.9 s, the same work in ten instances 3.5 s</td></tr>
<tr><td>minimal data in the process</td><td>the 4 MB limit applies to the sum of variables handed to a job, not to a single command</td></tr>
</tbody>
</table>
<p>Readability and performance go together here: a model that describes business work rather than every technical call is both easier to understand and cheaper to run.</p>
""",
# 3
"""
<h3>Code principles confirmed by experiments</h3>
<p>Some principles on the list look obvious until you see them broken live:</p>
<table>
<thead><tr><th>Principle</th><th>What happened without it</th><th>Module</th></tr></thead>
<tbody>
<tr><td>a timeout longer than the handling</td><td>late worker A completed the job after the timeout with a 204, while worker B, which had meanwhile received the same job, got a 404; both handlings had already run</td><td>10</td></tr>
<tr><td>deliberate worker configuration</td><td>the starter handles jobs on one thread by default: 100 jobs of 200 ms took 21 s, with eight threads 3.5 s</td><td>10</td></tr>
<tr><td>retries with a delay</td><td>resolving incidents for a whole instance or in a batch gives the job one retry; without fixing the cause the incident comes back on the first failure</td><td>11</td></tr>
<tr><td>a current client and API</td><td>the <code>/v1/*</code> paths are still in the specification, but an 8.10 cluster answers them with 404</td><td>19</td></tr>
<tr><td>a runbook and a backup before a change</td><td>one failed attempt to skip from 8.8 to 8.10 changed the data so that no version would start any more</td><td>23</td></tr>
</tbody>
</table>
""",
# 4
f"""
<h3>A first pass of the checklist as a script</h3>
<p>Some questions on the list can be checked automatically on the BPMN file itself. A short Python script went over the models from modules 20 and 25:</p>
{code("python", REVIEW_PY)}
{code("text", REVIEW_OUT)}
<p>The model converted from Camunda 7 received ten remarks, including the leftover migrator listener and a reference to a form C8 will not display. Some remarks are deliberate decisions, for example no timeout on a task that is meant to wait until done. The script does not replace a review, but it turns "did anyone think about this?" into a list of concrete places to discuss in the pull request.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Record exceptions in the model</b></div><p>When a decision is deliberate, write it into the element's documentation and let the script skip elements marked that way. In six months nobody will remember whether a missing timeout was a decision or an oversight.</p></aside>
""",
# 5
"""
<h3>What to look for in your answers</h3>
<p>A good answer to the self-check questions does not repeat a definition; it refers to behaviour that can be shown. For some of the questions, a hint of what to look for:</p>
<table>
<thead><tr><th>Question</th><th>A concrete point worth bringing up</th></tr></thead>
<tbody>
<tr><td>1. scaling without a relational database</td><td>a partition is a separate log and state processed by one leader; three partitions helped only once workers and CPU kept up</td></tr>
<tr><td>2. a worker dies halfway through a job</td><td>the job returns to another worker after the timeout, and completion does not check which worker activated it</td></tr>
<tr><td>4. a message before the instance</td><td>without a time to live the message is lost even though publishing returns success; with a time to live it waits in the buffer</td></tr>
<tr><td>5. Operate out of date</td><td>export to a relational database runs every 500 ms by default, a median lag of about half a second</td></tr>
<tr><td>8. migrating delegates</td><td>beyond transaction semantics: Java-format variables and JSON lists that the migrator does not move, and new correlation keys</td></tr>
<tr><td>10. upgrading to 8.10</td><td>step by step through 8.9, a backup right before, a check of <code>upgradeReadiness</code>, no way back except a restore</td></tr>
</tbody>
</table>
<p>Thank you for completing the course. You will find working code examples and updates to the material in the Camunda section of this site.</p>
""",
]
