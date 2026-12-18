import os, runpy
_C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm18_code.py'))
globals().update({k: v for k, v in _C.items() if not k.startswith('__')})

PL = [
# 1 typical project
f"""
<h3>Które przypadki odtworzyłem na laboratorium</h3>
<p>Każdy przypadek z tego modułu sprawdziłem na tym samym silniku 7.24.0 z PostgreSQL, na którym powstał cały kurs. Część odtworzyłem specjalnie dla tego modułu, część wynika z doświadczeń we wcześniejszych modułach. Tabela mówi, gdzie szukać pełnego wyniku:</p>
<table><thead><tr><th>Przypadek</th><th>Odtworzony</th><th>Najważniejszy wynik</th></tr></thead><tbody>
<tr><td>1. OptimisticLocking przy równoległych integracjach</td><td>tutaj</td><td>100 z 150 ukończeń odrzuconych, instancje wiszą</td></tr>
<tr><td>2. Proces stoi bez incydentów</td><td>tutaj</td><td>job z ponowieniem za 10 minut i job zawieszony</td></tr>
<tr><td>3. Incydenty po wdrożeniu</td><td>moduł 14</td><td>brak beana: ukończenie zadania wycofane</td></tr>
<tr><td>4. Zgubione komunikaty</td><td>moduły 10 i 17</td><td>odpowiedź przed commitem, ten sam wyjątek co duplikat</td></tr>
<tr><td>5. Rosnąca baza</td><td>moduł 15</td><td>25 wierszy historii na krótką instancję</td></tr>
<tr><td>6. Użytkownik czeka</td><td>tutaj</td><td>3032 ms zamiast 18 ms</td></tr>
<tr><td>7. Zmienne i klasy</td><td>moduł 5</td><td>limit 4000 znaków, brak klasy blokuje odczyt</td></tr>
<tr><td>8. Bezpieczeństwo i dostęp</td><td>moduł 16 i tutaj</td><td>anonimowy skrypt w JVM, wielkość liter w grupie</td></tr>
</tbody></table>
""",
# 2 case 1
f"""
<h3>Odtworzenie: trzy workery kończą w tej samej chwili</h3>
{code("text", PAR_MODEL)}
{code("text", PAR_OUT)}
<p>Bez asynchronicznego złączenia na każdą instancję dokładnie jedno ukończenie przeszło, a dwa dostały <code>OptimisticLockingException</code>. Wszystkie trzy próbowały w swojej transakcji przejść przez złączenie i zaktualizować tę samą execution; zapisać mogła tylko pierwsza. Najgorsze jest to, co zostało: 100 zadań zewnętrznych nadal otwartych i zablokowanych przez workera na dziesięć minut, 50 instancji stojących przed złączeniem i zero incydentów. W Cockpicie wygląda to jak powolny system, a nie jak błąd.</p>
<p>Z <code>asyncBefore</code> na złączeniu każde ukończenie kończy swoją transakcję przed złączeniem, a samo złączenie wykonuje job executor po kolei. Wszystkie 150 ukończeń przeszło, a instancje zakończyły się w ciągu kilku sekund.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Worker powinien ponowić complete po OLE</b></div><p>Nawet z asynchronicznym złączeniem worker przez REST może dostać błąd przy konflikcie. Klient powinien ponowić <code>complete</code> kilka razy z krótką przerwą, a nie porzucać zadania do końca blokady.</p></aside>
""",
# 3 case 2
f"""
<h3>Dwa joby, które wyglądają tak samo w Cockpicie</h3>
{code("text", JOB_OUT)}
<p>Żaden z dwóch jobów nie ma incydentu i żaden się nie wykonuje. Pierwszy ma przyczynę zapisaną w <code>EXCEPTION_MSG_</code> i termin za dziesięć minut, bo cykl ponowień jest długi. Drugi ma pusty komunikat i <code>SUSPENSION_STATE_ = 2</code>. To zapytanie warto mieć zapisane w podręczniku dyżurnego: rozróżnia przypadki szybciej niż przeglądanie instancji w Cockpicie jedna po drugiej.</p>
""",
# 4 case 3
f"""
<h3>Jak to wygląda na laboratorium</h3>
<p>W module 14 odtworzyłem sytuację z beanem, którego nie ma w kodzie. Instancja starej wersji doszła do zadania użytkownika przed krokiem z tym beanem, a próba ukończenia zadania zwróciła <code>Unknown property used in expression: ${{legacyPricing}}</code>. Ukończenie zostało wycofane, zadanie zostało otwarte. Incydent pojawia się dopiero wtedy, gdy krok ma <code>asyncBefore</code>; bez niego błąd widzi użytkownik w formularzu.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Sprawdzenie przed wydaniem</b></div><p>Prosty test w pipeline: dla każdej wersji definicji z niezerową liczbą instancji (statystyki definicji) wyciągnij z modelu wszystkie wyrażenia <code>${{...}}</code> i sprawdź, czy kontekst Springa nowej wersji aplikacji ma beany o tych nazwach. Taki test łapie ten przypadek, zanim trafi na produkcję.</p></aside>
""",
# 5 case 4
f"""
<h3>Wyścig i ten sam wyjątek dla trzech różnych sytuacji</h3>
<p>Wyścig opisany w tym przypadku odtworzyłem w module 10: odpowiedź wysłana po 50 ms przy transakcji trwającej 300 ms trafiła do silnika, zanim subskrypcja komunikatu została zapisana, i instancja czekała na zawsze. Rejestracja wysyłki w <code>afterCommit</code> rozwiązała problem.</p>
<p>W module 17 doszło drugie spostrzeżenie: duplikat, zdarzenie przed startem instancji i zdarzenie przy instancji stojącej na jobie dają dokładnie ten sam <code>MismatchingMessageCorrelationException</code>. Zespół z przypadku przeszedł na <code>correlateAll()</code>, żeby pozbyć się wyjątków przy duplikatach, i tym samym zaczął po cichu gubić zdarzenia, które przyszły za wcześnie.</p>
""",
# 6 case 5
f"""
<h3>Liczby z laboratorium</h3>
<p>W module 15 krótka instancja z dwiema zmianami zmiennej zostawiła 25 wierszy historii przy poziomie <code>full</code>, a sprzątanie usunęło 7500 wierszy w 295 ms, gdy tylko instancje miały czas usunięcia. Instancja bez <code>REMOVAL_TIME_</code>, czyli taka, która zakończyła się przed wprowadzeniem TTL, była dla sprzątania niewidzialna. Dokładnie to zdarzyło się w opisanym projekcie: po włączeniu TTL baza przestała rosnąć, ale nie zmalała, dopóki zespół nie uruchomił batcha ustawiającego czas usunięcia dla starych instancji.</p>
""",
# 7 case 6
f"""
<h3>Odtworzenie: trzy integracje po zadaniu użytkownika</h3>
{code("text", UX_OUT)}
<p>Bez <code>asyncAfter</code> wywołanie <code>complete</code> trwało tyle, ile trzy integracje razem, bo wszystkie wykonują się w wątku użytkownika aż do następnego stanu oczekiwania. Przy prawdziwych systemach i limicie czasu żądania HTTP 30 sekund wystarczy, że jedna integracja zwolni, żeby użytkownik dostał błąd, a jego ukończenie zostało wycofane. Z <code>asyncAfter</code> na zadaniu odpowiedź wróciła po 18 ms, a integracje wykonał job executor.</p>
""",
# 8 case 7
f"""
<h3>Co już sprawdziliśmy o zmiennych</h3>
<ol>
<li>Napis dłuższy niż 4000 znaków nie zapisał się: <code>BadUserRequestException</code> „Variable value is too long” (moduł 5).</li>
<li>Zmienna z obiektem klasy, której nie ma na ścieżce klas, zablokowała <code>getVariables()</code> całej instancji, a <code>getVariablesTyped(false)</code> działało (moduł 5).</li>
<li>Data wysłana przez REST bez milisekund i strefy w formacie <code>.SSSZ</code> dała 400, a odczyt zwracał czas w UTC (moduł 3).</li>
</ol>
<p>Wszystkie trzy przypadki mają wspólną przyczynę: zmienna procesu żyje dłużej niż kod i format, które ją zapisały. Im prostszy typ, tym mniej takich niespodzianek.</p>
""",
# 9 case 8
f"""
<h3>Wielkość liter w grupie kandydatów</h3>
{code("text", GRP_OUT)}
<p>Zapytanie o zadania grupy porównuje nazwy dokładnie, z wielkością liter. Jeśli model ma <code>Accounting</code>, a dostawca tożsamości (LDAP, Keycloak) zwraca grupę <code>accounting</code>, Tasklist nie pokaże zadania nikomu i nie zgłosi żadnego błędu. Otwarte REST API z tego samego przypadku odtworzyłem w module 16: anonimowy klient wdrożył skrypt Groovy i wykonał go w JVM aplikacji.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Jedna konwencja nazw grup</b></div><p>Ustal małe litery dla identyfikatorów grup w modelach i w dostawcy tożsamości, a nazwy wyświetlane trzymaj osobno. Prosty test, który dla każdej grupy z modeli sprawdza, czy istnieje w dostawcy tożsamości, oszczędza godzin szukania „znikających” zadań.</p></aside>
""",
]

EN = [
# 1
f"""
<h3>Which cases I reproduced in the lab</h3>
<p>I checked every case in this module on the same 7.24.0 engine with PostgreSQL that the whole course was built on. Some I reproduced specifically for this module, others follow from experiments in earlier modules. The table shows where to find the full result:</p>
<table><thead><tr><th>Case</th><th>Reproduced</th><th>Key result</th></tr></thead><tbody>
<tr><td>1. OptimisticLocking with parallel integrations</td><td>here</td><td>100 of 150 completions rejected, instances hang</td></tr>
<tr><td>2. Process stuck without incidents</td><td>here</td><td>a job retrying in 10 minutes and a suspended job</td></tr>
<tr><td>3. Incidents after deployment</td><td>module 14</td><td>missing bean: task completion rolled back</td></tr>
<tr><td>4. Lost messages</td><td>modules 10 and 17</td><td>reply before commit, same exception as a duplicate</td></tr>
<tr><td>5. Growing database</td><td>module 15</td><td>25 history rows for a short instance</td></tr>
<tr><td>6. User waits</td><td>here</td><td>3032 ms instead of 18 ms</td></tr>
<tr><td>7. Variables and classes</td><td>module 5</td><td>4000-character limit, missing class blocks reads</td></tr>
<tr><td>8. Security and access</td><td>module 16 and here</td><td>anonymous script in the JVM, group name case</td></tr>
</tbody></table>
""",
# 2
f"""
<h3>Reproduction: three workers complete at the same moment</h3>
{code("text", PAR_MODEL)}
{code("text", PAR_OUT)}
<p>Without an asynchronous join exactly one completion per instance went through, and two got <code>OptimisticLockingException</code>. All three tried to pass the join in their own transaction and update the same execution; only the first could commit. Worst is what was left behind: 100 external tasks still open and locked by the worker for ten minutes, 50 instances waiting before the join, and zero incidents. In Cockpit it looks like a slow system, not like an error.</p>
<p>With <code>asyncBefore</code> on the join every completion ends its transaction before the join, and the job executor runs the join itself one at a time. All 150 completions went through and the instances finished within seconds.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The worker should retry complete after an OLE</b></div><p>Even with an asynchronous join a worker using REST can get an error on a conflict. The client should retry <code>complete</code> a few times with a short pause instead of abandoning the task until the lock expires.</p></aside>
""",
# 3
f"""
<h3>Two jobs that look the same in Cockpit</h3>
{code("text", JOB_OUT)}
<p>Neither job has an incident and neither runs. The first has its cause in <code>EXCEPTION_MSG_</code> and a due date ten minutes ahead, because the retry cycle is long. The second has an empty message and <code>SUSPENSION_STATE_ = 2</code>. This query belongs in the on-call handbook: it tells the cases apart faster than browsing instances in Cockpit one by one.</p>
""",
# 4
f"""
<h3>What it looks like in the lab</h3>
<p>In module 14 I reproduced the case of a bean missing from the code. An instance of the old version reached the user task in front of the step with that bean, and completing the task returned <code>Unknown property used in expression: ${{legacyPricing}}</code>. The completion was rolled back and the task stayed open. An incident appears only when the step has <code>asyncBefore</code>; without it the user sees the error in the form.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>A check before release</b></div><p>A simple pipeline test: for every definition version with a non-zero instance count (definition statistics), extract all <code>${{...}}</code> expressions from the model and check that the new application's Spring context has beans with those names. Such a test catches this case before it reaches production.</p></aside>
""",
# 5
f"""
<h3>The race, and one exception for three different situations</h3>
<p>I reproduced the race from this case in module 10: a reply sent after 50 ms with a 300 ms transaction reached the engine before the message subscription was committed, and the instance waited forever. Registering the send in <code>afterCommit</code> solved it.</p>
<p>Module 17 added a second observation: a duplicate, an event before the instance starts, and an event while the instance sits at a job all give exactly the same <code>MismatchingMessageCorrelationException</code>. The team in this case switched to <code>correlateAll()</code> to get rid of exceptions on duplicates, and thereby started silently losing events that arrived too early.</p>
""",
# 6
f"""
<h3>Numbers from the lab</h3>
<p>In module 15 a short instance with two variable updates left 25 history rows at level <code>full</code>, and cleanup removed 7,500 rows in 295 ms as soon as the instances had a removal time. An instance without <code>REMOVAL_TIME_</code>, one that ended before the TTL was introduced, was invisible to cleanup. That is exactly what happened in the project described: after enabling TTL the database stopped growing but did not shrink until the team ran the removal-time batch for old instances.</p>
""",
# 7
f"""
<h3>Reproduction: three integrations after a user task</h3>
{code("text", UX_OUT)}
<p>Without <code>asyncAfter</code> the <code>complete</code> call took as long as the three integrations together, because they all run on the user's thread until the next wait state. With real systems and a 30-second HTTP timeout, one slow integration is enough for the user to get an error and have the completion rolled back. With <code>asyncAfter</code> on the task the response came back after 18 ms and the job executor ran the integrations.</p>
""",
# 8
f"""
<h3>What we already checked about variables</h3>
<ol>
<li>A string longer than 4,000 characters was not stored: <code>BadUserRequestException</code> "Variable value is too long" (module 5).</li>
<li>A variable holding an object whose class is not on the classpath blocked <code>getVariables()</code> for the whole instance, while <code>getVariablesTyped(false)</code> worked (module 5).</li>
<li>A date sent over REST without milliseconds and zone in the <code>.SSSZ</code> format gave 400, and reads returned UTC (module 3).</li>
</ol>
<p>All three share one cause: a process variable lives longer than the code and format that wrote it. The simpler the type, the fewer such surprises.</p>
""",
# 9
f"""
<h3>Letter case in the candidate group</h3>
{code("text", GRP_OUT)}
<p>The candidate group query compares names exactly, case included. If the model says <code>Accounting</code> and the identity provider (LDAP, Keycloak) returns group <code>accounting</code>, Tasklist shows the task to nobody and reports no error. The open REST API from the same case was reproduced in module 16: an anonymous client deployed a Groovy script and ran it inside the application's JVM.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>One naming convention for groups</b></div><p>Use lower case for group ids in models and in the identity provider, and keep display names separate. A simple test that checks every group used in models exists in the identity provider saves hours of hunting for "disappearing" tasks.</p></aside>
""",
]
