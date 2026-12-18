import os, runpy
_C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm19_code.py'))
globals().update({k: v for k, v in _C.items() if not k.startswith('__')})

PL = [
# 1 architecture
f"""
<h3>Dwa silniki uruchomione obok siebie</h3>
<p>Na koniec kursu uruchomiłem obok siebie laboratorium C7 i pojedynczy kontener Camunda 8.10.13, ten sam, którego używa kurs C8. Liczby nie są benchmarkiem, bo oba startowały jednocześnie na jednej maszynie, ale dobrze pokazują różnicę skali:</p>
{code("text", START_OUT)}
<p>C7 to aplikacja Spring Boot z biblioteką silnika; większość czasu startu i pamięci to Spring, Tomcat i webappy. Kontener C8 zawiera broker z partycją, gateway, Operate, Tasklist i Admin oraz eksporter do secondary storage, czyli kilka komponentów, które w C7 nie istnieją albo są tą samą bazą. W klastrze produkcyjnym C8 dochodzą jeszcze osobne brokery i baza odczytu, a w C7 tylko kolejne węzły aplikacji przy jednej bazie.</p>
""",
# 2 programming model
f"""
<h3>Te same sytuacje, różne zachowanie</h3>
<p>Kurs C7 i kurs C8 sprawdzały wiele sytuacji na obu silnikach. Zebrane razem pokazują, że różnice nie kończą się na API, tylko dotyczą tego, co silnik robi w sytuacjach brzegowych:</p>
{code("text", BEHAV)}
<p>Przy migracji każdy wiersz tej tabeli to miejsce, w którym proces przeniesiony 1:1 zachowa się inaczej. Najbardziej podstępne są dwa pierwsze: proces C7, który kończył się „po cichu” przy nieobsłużonym błędzie, w C8 zatrzyma się na incydencie, a saga licząca na kolejność kompensacji w C8 uruchomi wszystkie anulowania naraz.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Testy zachowania przed migracją</b></div><p>Zanim przeniesiesz proces, spisz, na których z tych zachowań polega: kolejność kompensacji, ciche zakończenie, buforowanie komunikatów. Każde z nich potrzebuje testu w nowym silniku, bo konwerter modeli tego nie wykryje.</p></aside>
""",
# 3 expressions
f"""
<h3>JUEL i FEEL na tych samych danych</h3>
<p>Te same wyrażenia policzyłem oboma silnikami: w C7 menedżerem wyrażeń silnika na prawdziwej instancji, w C8 endpointem, który używa silnika FEEL klastra.</p>
{code("java", JUEL_JAVA)}
{code("text", FEEL_PY)}
{code("text", EXPR_OUT)}
<ol>
<li>JUEL konwertuje typy: tekst „1500” porównany z liczbą i dodany do liczby zachowuje się jak liczba. FEEL nie konwertuje i zwraca <code>null</code> z ostrzeżeniem. Warunek bramki, który w C7 działał na zmiennej tekstowej, w C8 da incydent.</li>
<li>Brak zmiennej w JUEL to wyjątek i wycofanie transakcji, w FEEL to <code>null</code> z ostrzeżeniem, który w warunku bramki też kończy się incydentem.</li>
<li>FEEL liczy dziesiętnie (0,3), JUEL w liczbach zmiennoprzecinkowych (0,30000000000000004). Przy kwotach to różnica widoczna w warunkach typu „równa się”.</li>
<li>Sprawdzenie pustej wartości ma odwrotną logikę: <code>empty</code> zwraca true dla null, <code>is defined</code> zwraca false.</li>
</ol>
""",
# 4 BPMN coverage
f"""
<h3>Elementy przyjęte, ale pominięte</h3>
<p>Oba silniki mają tę samą pułapkę przy elementach, których nie wykonują, choć w innych miejscach zachowują się różnie: <code>standardLoopCharacteristics</code> przeszła wdrożenie w C7 (moduł 2) i w C8 (kurs C8, moduł 4), a zadanie wykonało się raz. Brak błędu przy wdrożeniu nie oznacza więc, że element działa. Przy migracji z C7 warto przejrzeć modele pod kątem elementów z tabeli powyżej, a nie polegać na tym, że silnik odrzuci model z czymś nieobsługiwanym.</p>
<table><thead><tr><th>Sytuacja</th><th>C7 7.24</th><th>C8 8.10</th></tr></thead><tbody>
<tr><td>standard loop</td><td>przyjęta, pominięta</td><td>przyjęta, pominięta</td></tr>
<tr><td><code>isExecutable="false"</code></td><td>wdrożenie przechodzi, definicji brak</td><td>400 z nazwą pliku i elementu</td></tr>
</tbody></table>
""",
# 5 components
f"""
<h3>Co odpowiada czemu przy codziennej pracy</h3>
<table><thead><tr><th>Czynność</th><th>C7 (sprawdzone w tym kursie)</th><th>C8 (sprawdzone w kursie C8)</th></tr></thead><tbody>
<tr><td>widoczność nowej instancji w zapytaniu</td><td>natychmiast, ta sama baza</td><td>po ok. 0,5 s (eksport do secondary storage)</td></tr>
<tr><td>zawieszenie instancji</td><td>tak, korelacja odrzucona</td><td>od 8.10, komunikat z TTL czeka</td></tr>
<tr><td>restart z historii</td><td>tak</td><td>nie</td></tr>
<tr><td>dziennik operacji użytkownika</td><td>tylko z uwierzytelnionym użytkownikiem</td><td>tylko przy włączonym uwierzytelnianiu API</td></tr>
<tr><td>test procesu</td><td>silnik w JUnit, pierwszy test 0,6 s</td><td>kontener CPT, ok. 14 s na klasę</td></tr>
</tbody></table>
<p>Największa zmiana w codziennej pracy to druga kolumna pierwszego wiersza. W C7 aplikacja może zapisać i od razu odczytać stan procesu w tej samej transakcji; w C8 odczyt zawsze jest trochę spóźniony i kod oraz testy muszą na to czekać.</p>
""",
# 6 migration
f"""
<h3>Co z laboratorium przyda się przy migracji</h3>
<ol>
<li>Statystyki definicji (moduł 14) mówią, ile instancji stoi na każdej wersji. To podstawa wyboru między „drain out” a przenoszeniem instancji.</li>
<li>Lista wyrażeń JUEL w modelach z odwołaniami do beanów i z konwersją typów to lista miejsc do przepisania na FEEL i na workery; tabela z lekcji o wyrażeniach pokazuje, które z nich zmienią wynik.</li>
<li>Kroki z <code>asyncBefore</code> to w C8 po prostu joby; kroki bez async, które polegały na wspólnej transakcji z danymi aplikacji (moduł 6), wymagają przemyślenia idempotencji.</li>
<li>Historia nie przenosi się sama: tabele <code>ACT_HI_*</code> zostają w bazie C7 i trzeba zdecydować, czy je archiwizować, czy migrować (moduł 15 pokazuje, ile jej jest).</li>
</ol>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Najpierw zachowanie, potem narzędzia</b></div><p>Narzędzia migracyjne Camundy przenoszą modele i dane, ale nie zmieniają zachowania silnika. Zespoły, którym migracja przeszła gładko, zaczynały od testów zachowania na obu silnikach, takich jak tabele w tym module, a dopiero potem uruchamiały konwertery.</p></aside>
""",
]

EN = [
# 1
f"""
<h3>Two engines side by side</h3>
<p>At the end of the course I ran the C7 lab next to a single Camunda 8.10.13 container, the one the C8 course uses. The numbers are not a benchmark, since both started simultaneously on one machine, but they show the difference in scale well:</p>
{code("text", START_OUT)}
<p>C7 is a Spring Boot application with the engine library; most of the startup time and memory is Spring, Tomcat and the webapps. The C8 container holds a broker with a partition, the gateway, Operate, Tasklist and Admin, and an exporter to secondary storage, several components that in C7 either do not exist or are the same database. A production C8 cluster adds separate brokers and a read database, while C7 only adds application nodes on one database.</p>
""",
# 2
f"""
<h3>The same situations, different behaviour</h3>
<p>The C7 and C8 courses checked many situations on both engines. Put together, they show that the differences are not just API, but what the engine does in edge cases:</p>
{code("text", BEHAV)}
<p>In a migration each row of this table is a place where a process moved 1:1 behaves differently. The first two are the most treacherous: a C7 process that ended "quietly" on an unhandled error will stop at an incident in C8, and a saga relying on compensation order will run all cancellations at once in C8.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Behaviour tests before migrating</b></div><p>Before moving a process, write down which of these behaviours it relies on: compensation order, silent completion, message buffering. Each needs a test on the new engine, because the model converter will not detect it.</p></aside>
""",
# 3
f"""
<h3>JUEL and FEEL on the same data</h3>
<p>I evaluated the same expressions on both engines: in C7 with the engine's expression manager against a real instance, in C8 with the endpoint that uses the cluster's FEEL engine.</p>
{code("java", JUEL_JAVA)}
{code("text", FEEL_PY)}
{code("text", EXPR_OUT)}
<ol>
<li>JUEL converts types: the text "1500" compared with or added to a number behaves like a number. FEEL does not convert and returns <code>null</code> with a warning. A gateway condition that worked on a text variable in C7 will cause an incident in C8.</li>
<li>A missing variable is an exception and a rollback in JUEL, and <code>null</code> with a warning in FEEL, which in a gateway condition also ends in an incident.</li>
<li>FEEL computes in decimals (0.3), JUEL in floating point (0.30000000000000004). With amounts the difference shows in equality conditions.</li>
<li>The empty check has opposite logic: <code>empty</code> returns true for null, <code>is defined</code> returns false.</li>
</ol>
""",
# 4
f"""
<h3>Elements accepted but skipped</h3>
<p>Both engines share the same trap with elements they do not execute, while elsewhere they behave differently: <code>standardLoopCharacteristics</code> passed deployment in C7 (module 2) and in C8 (C8 course, module 4), and the task ran once. No deployment error therefore does not mean the element works. When migrating from C7, review the models for the elements in the table above rather than relying on the engine to reject a model with something unsupported.</p>
<table><thead><tr><th>Situation</th><th>C7 7.24</th><th>C8 8.10</th></tr></thead><tbody>
<tr><td>standard loop</td><td>accepted, skipped</td><td>accepted, skipped</td></tr>
<tr><td><code>isExecutable="false"</code></td><td>deployment passes, no definition</td><td>400 naming the file and element</td></tr>
</tbody></table>
""",
# 5
f"""
<h3>What corresponds to what in daily work</h3>
<table><thead><tr><th>Activity</th><th>C7 (checked in this course)</th><th>C8 (checked in the C8 course)</th></tr></thead><tbody>
<tr><td>new instance visible in a query</td><td>immediately, same database</td><td>after about 0.5 s (export to secondary storage)</td></tr>
<tr><td>suspending an instance</td><td>yes, correlation rejected</td><td>since 8.10, a message with TTL waits</td></tr>
<tr><td>restart from history</td><td>yes</td><td>no</td></tr>
<tr><td>user operation log</td><td>only with an authenticated user</td><td>only with API authentication enabled</td></tr>
<tr><td>process test</td><td>engine in JUnit, first test 0.6 s</td><td>CPT container, about 14 s per class</td></tr>
</tbody></table>
<p>The biggest change in daily work is the second column of the first row. In C7 an application can write and immediately read process state in the same transaction; in C8 reads always lag a little, and code and tests have to wait for them.</p>
""",
# 6
f"""
<h3>What from the lab helps in a migration</h3>
<ol>
<li>Definition statistics (module 14) show how many instances sit on each version. That is the basis for choosing between drain-out and moving instances.</li>
<li>A list of JUEL expressions in the models with bean references and type conversions is the list of places to rewrite into FEEL and workers; the expressions lesson table shows which of them will change their result.</li>
<li>Steps with <code>asyncBefore</code> are simply jobs in C8; steps without async that relied on a shared transaction with application data (module 6) need idempotency thought through.</li>
<li>History does not move by itself: the <code>ACT_HI_*</code> tables stay in the C7 database, and you have to decide whether to archive or migrate them (module 15 shows how much there is).</li>
</ol>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Behaviour first, tools second</b></div><p>Camunda's migration tools move models and data, but they do not change engine behaviour. Teams whose migration went smoothly started with behaviour tests on both engines, like the tables in this module, and only then ran the converters.</p></aside>
""",
]
