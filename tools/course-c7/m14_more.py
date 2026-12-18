import os, runpy
_C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm14_code.py'))
globals().update({k: v for k, v in _C.items() if not k.startswith('__')})

PL = [
# 1 modification
f"""
<h3>Modyfikacja na działającym silniku</h3>
<p>W laboratorium proces <code>m14erp</code> wywołuje ERP w kroku asynchronicznym, który zawsze kończy się błędem, dopóki zmienna <code>erpUp</code> nie jest ustawiona. Obok głównej ścieżki leżą dwa elementy, do których nie prowadzi żaden przepływ: ręczne księgowanie i podproces pakowania. Modyfikacja pozwala do nich wejść.</p>
{code("text", ERP_MODEL)}
{code("java", MOD_JAVA)}
{code("text", MOD_OUT)}
<p>Po modyfikacji incydent zniknął razem z jobem, a w historii został oznaczony jako usunięty (<code>deleted=true</code>), a nie rozwiązany. To ważne przy raportach: incydent zamknięty modyfikacją nie liczy się jako naprawiony. W dzienniku operacji widać, kto wykonał modyfikację i z jakim uzasadnieniem, pod warunkiem że wątek miał ustawionego uwierzytelnionego użytkownika; przy wywołaniu z kodu bez <code>setAuthenticatedUserId</code> wpisu w dzienniku nie ma wcale.</p>
<h3>Co jeszcze pokazało doświadczenie</h3>
{code("text", MOD2_OUT)}
<table><thead><tr><th>Instrukcja</th><th>Wynik w laboratorium</th></tr></thead><tbody>
<tr><td>start w środku podprocesu</td><td>silnik tworzy brakujący zakres i uruchamia jego mapowanie wejścia (<code>box=M</code>)</td></tr>
<tr><td>to samo ze <code>skipIoMappings</code></td><td>zakres powstaje, zmiennej z mapowania nie ma</td></tr>
<tr><td>anulowanie ostatnich tokenów</td><td>instancja znika, stan <code>INTERNALLY_TERMINATED</code>, bez powodu usunięcia</td></tr>
<tr><td><code>startAfterActivity</code></td><td>token rusza dalej od przepływu wychodzącego, listener końca procesu działa</td></tr>
<tr><td><code>skipCustomListeners</code></td><td>listener końca procesu pominięty</td></tr>
</tbody></table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Modyfikacja nie sprawdza sensu biznesowego</b></div><p>Silnik odrzuca tylko instrukcje technicznie niemożliwe, na przykład nieistniejący element. Start za krokiem płatności przy nieopłaconym zamówieniu przejdzie bez słowa. Dlatego zespoły dopuszczają modyfikację tylko z uzasadnieniem w adnotacji i najczęściej przez dwie osoby.</p></aside>
""",
# 2 migration
f"""
<h3>Migracja z prawdziwymi błędami walidacji</h3>
<p>Wersja 2 procesu zmienia identyfikator zadania akceptacji, dodaje do niego timer brzegowy P3D i podmienia delegata w kroku księgowania. Na wersji 1 czekają trzy instancje przy akceptacji i dwie przy jobie księgowania.</p>
{code("text", MIG_MODEL)}
{code("java", MIG_JAVA)}
{code("text", MIG_OUT)}
<p>Pięć obserwacji z tego przebiegu:</p>
<ol>
<li>Plan z samym <code>mapEqualActivities()</code> buduje się poprawnie, bo walidacja planu nie wie, gdzie stoją instancje. Błąd pojawia się dopiero przy wykonaniu, dla konkretnej instancji, która stoi w niezmapowanej aktywności.</li>
<li><code>updateEventTrigger()</code> ma sens tylko dla aktywności z trwałym wyzwalaczem (timer, komunikat, sygnał). Dla zwykłego zadania użytkownika plan jest odrzucony.</li>
<li>Timer brzegowy, którego nie było w wersji 1, powstał przy migracji i liczy trzy dni od chwili migracji, a nie od wejścia do zadania.</li>
<li>Instancja, która czekała na job kroku <code>book</code>, po migracji wykonała delegata z wersji 2 (<code>m14b</code>). Job wskazuje aktywność w nowej definicji, więc obowiązuje nowa konfiguracja. To odwrotnie niż w Camunda 8, gdzie job po migracji zachowuje stary typ.</li>
<li>Owinięcie zadania nowym podprocesem dało się zmigrować; silnik utworzył brakujący zakres tak samo jak przy modyfikacji.</li>
</ol>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Najpierw jedna instancja, potem batch</b></div><p>Migrację 203 instancji batch wykonał w 2,2 sekundy, ale błąd jednej instancji w batchu oznacza job z incydentem, który trzeba potem szukać. Wykonaj plan synchronicznie na jednej instancji z każdego stanu, sprawdź wynik i dopiero wtedy uruchom batch na całym zapytaniu.</p></aside>
""",
# 3 restart, suspension, delete
f"""
<h3>Usuwanie i restart z historii</h3>
{code("text", RESTART_OUT)}
<p>Restart utworzył nową instancję z nowym identyfikatorem, ale z tym samym kluczem biznesowym. Domyślnie bierze ostatnie wartości zmiennych z historii; <code>initialSetOfVariables()</code> wraca do wartości ze startu i pomija zmienne dodane później. To rozróżnienie decyduje o tym, czy restart po błędnym anulowaniu odtworzy stan sprzed anulowania, czy zacznie proces od zera. Restart działającej instancji jest odrzucony: najpierw trzeba ją zakończyć albo anulować.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Listenery przy usuwaniu</b></div><p>Zwykłe <code>deleteProcessInstance</code> uruchomiło listener końca zadania. Jeśli listener wysyła powiadomienie albo zwalnia rezerwację, sprzątanie testowych instancji na produkcji wyśle klientom wiadomości. Przy sprzątaniu podawaj <code>skipCustomListeners=true</code>.</p></aside>
<h3>Zawieszenie: co jest blokowane, a co nie</h3>
{code("text", SUSP_OUT)}
<table><thead><tr><th>Operacja na zawieszonej instancji</th><th>Wynik</th></tr></thead><tbody>
<tr><td>ukończenie i przypisanie zadania</td><td>ENGINE-03043</td></tr>
<tr><td>zmiana zmiennej</td><td>dozwolona</td></tr>
<tr><td>korelacja komunikatu</td><td>MismatchingMessageCorrelationException, komunikat nie jest buforowany</td></tr>
<tr><td>start na zawieszonej definicji</td><td>ENGINE-03043</td></tr>
</tbody></table>
<p>Najważniejsza różnica wobec intuicji dotyczy komunikatów. Zawieszona instancja nie „przechowa” komunikatu na później: nadawca dostaje wyjątek, a jeśli go zignoruje, komunikat przepada. Przed zawieszeniem instancji, które czekają na odpowiedzi z zewnątrz, trzeba wiedzieć, co zrobi nadawca.</p>
""",
# 4 versioning
f"""
<h3>Stara wersja, nowy kod</h3>
<p>Strategia „side-by-side” działa tylko wtedy, gdy kod nadal obsługuje wszystko, do czego odwołują się stare wersje modelu. Doświadczenie z beanem, którego nie ma w kodzie, pokazuje, jak wygląda złamanie tej zasady:</p>
{code("text", VER_OUT)}
<p>Błąd nie pojawił się przy wdrożeniu nowej wersji aplikacji, tylko u użytkownika, który próbował ukończyć zadanie przed krokiem ze starym beanem. Ukończenie zostało wycofane, zadanie zostało otwarte, a użytkownik widzi błąd, którego nie rozumie. Gdyby krok był asynchroniczny, skończyłoby się incydentem.</p>
<ol>
<li>Przed usunięciem beana, klasy delegata albo pola klasy zmiennej sprawdź statystyki definicji: ile instancji stoi na każdej wersji.</li>
<li>Usuwaj kod dopiero wtedy, gdy wszystkie wersje, które go używają, mają zero instancji, albo zmigruj te instancje.</li>
<li>Ustaw <code>versionTag</code> na numer wydania aplikacji; w statystykach widać wtedy od razu, które wydanie trzyma stare instancje.</li>
</ol>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Wersje się mnożą</b></div><p>W samym laboratorium, po kilku uruchomieniach, proces <code>m14mig</code> miał 11 wersji, z czego 9 bez żadnej instancji. Na produkcji wygląda to podobnie po roku wdrożeń. Puste wersje nie przeszkadzają silnikowi, ale utrudniają odpowiedź na pytanie, czego jeszcze potrzebuje kod. Statystyki definicji z filtrem <code>instances &gt; 0</code> to najprostszy raport, który warto mieć w każdym wydaniu.</p></aside>
""",
# 5 incidents
f"""
<h3>Playbook przećwiczony na 50 incydentach</h3>
<p>Pięćdziesiąt instancji procesu ERP dostało incydent w pół sekundy. Procedura z lekcji, wykonana z kodu:</p>
{code("java", INC_JAVA)}
{code("text", INC_OUT)}
<ol>
<li>Stos wyjątku ma ponad 10 tysięcy znaków; pierwsza linia zwykle wystarcza do klasyfikacji, reszta jest potrzebna dopiero programiście.</li>
<li>Adnotacja trafia do incydentu i zostaje w historii po jego rozwiązaniu, więc później wiadomo, kto się nim zajmował.</li>
<li>Ustawienie ponowień usunęło incydenty od razu, choć żaden job jeszcze się nie wykonał, bo definicja joba była zawieszona. Liczba incydentów równa zero nie oznacza więc, że problem jest rozwiązany, tylko że silnik spróbuje jeszcze raz.</li>
<li>Po aktywacji definicji joba 50 wywołań ERP przeszło w 7,6 sekundy: job executor podejmuje joby partiami, a pierwsza partia czekała na koniec przerwy w pobieraniu (moduł 7).</li>
</ol>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Zawieś przed ponowieniem</b></div><p>Gdy system zewnętrzny jeszcze nie działa, masowe ponowienie od razu stworzy te same incydenty. Zawieszenie definicji joba, poprawa danych, ustawienie ponowień i dopiero wtedy aktywacja pozwalają wypuścić ruch w chwili, którą wybierasz, na przykład po potwierdzeniu od dostawcy.</p></aside>
""",
]

EN = [
# 1
f"""
<h3>Modification on a running engine</h3>
<p>In the lab, process <code>m14erp</code> calls the ERP in an asynchronous step that always fails until variable <code>erpUp</code> is set. Next to the main path there are two elements no flow leads to: manual booking and a packing subprocess. Modification lets you enter them.</p>
{code("text", ERP_MODEL)}
{code("java", MOD_JAVA)}
{code("text", MOD_OUT)}
<p>After the modification the incident disappeared together with its job, and history marks it as deleted (<code>deleted=true</code>), not resolved. This matters for reports: an incident closed by modification does not count as fixed. The operation log shows who modified the instance and why, provided the thread had an authenticated user; when code calls it without <code>setAuthenticatedUserId</code>, there is no log entry at all.</p>
<h3>What else the experiment showed</h3>
{code("text", MOD2_OUT)}
<table><thead><tr><th>Instruction</th><th>Result in the lab</th></tr></thead><tbody>
<tr><td>start inside a subprocess</td><td>the engine creates the missing scope and runs its input mapping (<code>box=M</code>)</td></tr>
<tr><td>same with <code>skipIoMappings</code></td><td>the scope exists, the mapped variable does not</td></tr>
<tr><td>cancelling the last tokens</td><td>the instance disappears, state <code>INTERNALLY_TERMINATED</code>, no delete reason</td></tr>
<tr><td><code>startAfterActivity</code></td><td>the token continues from the outgoing flow, the process end listener runs</td></tr>
<tr><td><code>skipCustomListeners</code></td><td>the process end listener is skipped</td></tr>
</tbody></table>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Modification does not check business sense</b></div><p>The engine rejects only technically impossible instructions, such as a missing element. Starting after the payment step for an unpaid order goes through silently. That is why teams allow modification only with a justification in the annotation, and usually with two people.</p></aside>
""",
# 2
f"""
<h3>Migration with real validation errors</h3>
<p>Version 2 of the process renames the approval task, adds a P3D boundary timer to it and swaps the delegate in the booking step. On version 1, three instances wait at approval and two at the booking job.</p>
{code("text", MIG_MODEL)}
{code("java", MIG_JAVA)}
{code("text", MIG_OUT)}
<p>Five observations from this run:</p>
<ol>
<li>A plan with only <code>mapEqualActivities()</code> builds fine, because plan validation does not know where instances wait. The error appears only at execution, for the specific instance waiting in an unmapped activity.</li>
<li><code>updateEventTrigger()</code> makes sense only for activities with a persistent trigger (timer, message, signal). For a plain user task the plan is rejected.</li>
<li>The boundary timer that did not exist in version 1 was created at migration and counts three days from the migration, not from entering the task.</li>
<li>The instance waiting for the <code>book</code> job ran the version 2 delegate (<code>m14b</code>) after migration. The job points at the activity in the new definition, so the new configuration applies. This is the opposite of Camunda 8, where a job keeps its old type after migration.</li>
<li>Wrapping the task in a new subprocess migrated fine; the engine created the missing scope just as with modification.</li>
</ol>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>One instance first, then the batch</b></div><p>The batch migrated 203 instances in 2.2 seconds, but a failure of one instance in a batch means a job with an incident that you then have to find. Run the plan synchronously on one instance from each state, check the result, and only then start the batch on the whole query.</p></aside>
""",
# 3
f"""
<h3>Deleting and restarting from history</h3>
{code("text", RESTART_OUT)}
<p>The restart created a new instance with a new id but the same business key. By default it takes the latest variable values from history; <code>initialSetOfVariables()</code> goes back to the start values and drops variables added later. This decides whether a restart after a mistaken cancellation restores the state before the cancellation or starts the process from scratch. Restarting a running instance is rejected: it has to end or be cancelled first.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Listeners on delete</b></div><p>A plain <code>deleteProcessInstance</code> ran the task's end listener. If the listener sends a notification or releases a reservation, cleaning up test instances in production will message customers. Pass <code>skipCustomListeners=true</code> when cleaning up.</p></aside>
<h3>Suspension: what is blocked and what is not</h3>
{code("text", SUSP_OUT)}
<table><thead><tr><th>Operation on a suspended instance</th><th>Result</th></tr></thead><tbody>
<tr><td>completing and assigning a task</td><td>ENGINE-03043</td></tr>
<tr><td>changing a variable</td><td>allowed</td></tr>
<tr><td>correlating a message</td><td>MismatchingMessageCorrelationException, the message is not buffered</td></tr>
<tr><td>start on a suspended definition</td><td>ENGINE-03043</td></tr>
</tbody></table>
<p>The biggest surprise concerns messages. A suspended instance does not "keep" a message for later: the sender gets an exception, and if it ignores it, the message is lost. Before suspending instances that wait for external replies, you need to know what the sender will do.</p>
""",
# 4
f"""
<h3>Old version, new code</h3>
<p>The side-by-side strategy works only while the code still supports everything older model versions refer to. The experiment with a bean missing from the code shows what breaking that rule looks like:</p>
{code("text", VER_OUT)}
<p>The error did not show up when the new application version was deployed, but for the user who tried to complete the task in front of the step with the old bean. The completion was rolled back, the task stayed open, and the user sees an error they do not understand. Had the step been asynchronous, it would have ended in an incident.</p>
<ol>
<li>Before removing a bean, a delegate class or a field of a variable class, check the definition statistics: how many instances sit on each version.</li>
<li>Remove code only when every version using it has zero instances, or migrate those instances.</li>
<li>Set <code>versionTag</code> to the application release number; the statistics then show at once which release still holds old instances.</li>
</ol>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Versions multiply</b></div><p>In the lab alone, after a few runs, process <code>m14mig</code> had 11 versions, 9 of them without a single instance. Production looks similar after a year of releases. Empty versions do not bother the engine, but they make it harder to answer what the code still needs. Definition statistics filtered to <code>instances &gt; 0</code> are the simplest report worth having for every release.</p></aside>
""",
# 5
f"""
<h3>The playbook rehearsed on 50 incidents</h3>
<p>Fifty instances of the ERP process got an incident within half a second. The procedure from the lesson, run from code:</p>
{code("java", INC_JAVA)}
{code("text", INC_OUT)}
<ol>
<li>The stack trace has over 10,000 characters; the first line usually suffices for classification, the rest is for the developer.</li>
<li>The annotation is stored on the incident and stays in history after it is resolved, so you know later who handled it.</li>
<li>Setting retries removed the incidents at once, although no job had run yet, because the job definition was suspended. Zero incidents therefore does not mean the problem is solved, only that the engine will try again.</li>
<li>After activating the job definition, 50 ERP calls went through in 7.6 seconds: the job executor acquires jobs in batches, and the first batch waited for the end of the acquisition pause (module 7).</li>
</ol>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Suspend before retrying</b></div><p>When the external system is still down, a mass retry immediately recreates the same incidents. Suspending the job definition, fixing the data, setting retries and only then activating lets you release the traffic at a moment you choose, for example after the vendor confirms.</p></aside>
""",
]
