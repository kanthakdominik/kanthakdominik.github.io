M = dict(
n=1, t="Camunda 7 w pigułce", short="Camunda 7 w pigułce", track="Foundation",
intro="Skąd się wzięła Camunda 7, z czego się składa, jak się ją uruchamia i gdzie trzyma stan. To mapa, do której będą wracać wszystkie kolejne moduły.",
lessons=[
("Historia, edycje i cykl życia", r"""
<p><strong>Camunda 7</strong> (wcześniej <em>Camunda BPM</em>, potem <em>Camunda Platform 7</em>) to silnik procesów BPMN 2.0, DMN 1.3 i CMMN 1.1 napisany w Javie. Powstał w 2013 roku jako <strong>fork Activiti</strong>: zespół Camundy współtworzył Activiti, a po rozjechaniu się wizji z Alfresco poszedł własną drogą. Dlatego wiele nazw (np. tabele <code>ACT_*</code>, pojęcie <em>execution</em>) jest wspólnych z Activiti i Flowable – kto zna Flowable, szybko odnajdzie się w C7 i odwrotnie.</p>
<p>Kluczowe fakty, które warto mieć w głowie:</p>
<table>
<thead>
<tr>
<th>Temat</th>
<th>Camunda 7</th>
</tr>
</thead>
<tbody>
<tr>
<td>Rdzeń</td>
<td>biblioteka Java (<code>camunda-engine</code>) + relacyjna baza danych</td>
</tr>
<tr>
<td>Licencja CE</td>
<td>Apache 2.0 (Community Edition)</td>
</tr>
<tr>
<td>EE</td>
<td>Enterprise Edition: płatna, dodatkowe funkcje Cockpitu, Optimize, wsparcie, patche</td>
</tr>
<tr>
<td>Cykl wydań</td>
<td>minor co pół roku (kwiecień / październik), np. 7.18, 7.19, 7.20…</td>
</tr>
<tr>
<td>Ostatni minor</td>
<td><strong>7.24</strong> (14.10.2025), wydanie LTS</td>
</tr>
<tr>
<td>Koniec CE</td>
<td>październik 2025 – brak dalszych wydań i poprawek bezpieczeństwa dla CE</td>
</tr>
<tr>
<td>Koniec EE</td>
<td>wsparcie i patche (kwiecień/październik) do <strong>kwietnia 2030</strong></td>
</tr>
<tr>
<td>Spring Boot</td>
<td>do 7.19 Spring Boot 2.x (javax); od 7.20 Spring Boot 3 (Jakarta EE)</td>
</tr>
</tbody>
</table>
<p>Co z tego wynika w praktyce: większość firm z C7 jest dziś w jednym z trzech stanów – (1) siedzi na EE i planuje migrację, (2) siedzi na CE bez wsparcia (ryzyko bezpieczeństwa) albo przechodzi na forki społecznościowe (np. Operaton, CIB seven), (3) już migruje do C8.</p>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>Dlaczego w ogóle powstała C8</b></div><p>C7 skaluje się w górę głównie przez bazę danych – wszystkie węzły silnika współdzielą jedną relacyjną bazę i to ona jest wąskim gardłem. Zeebe (C8) zrezygnował z relacyjnej bazy jako źródła prawdy: stan jest w replikowanym logu zdarzeń (event sourcing, Raft, partycje), więc skaluje się poziomo. Cena: brak wspólnej transakcji z kodem biznesowym i model „wszystko przez zdalnych workerów”.</p></aside>
"""),
("Architektura: silnik jako biblioteka", r"""
<p>Najważniejsza rzecz do zrozumienia: <strong>silnik C7 nie jest serwerem – jest biblioteką Java</strong>, która działa w wątku tego, kto ją wywołał, i zapisuje stan w relacyjnej bazie przez MyBatis.</p>
<figure data-rep="1" class="vis diag"><svg viewBox="0 0 820 300" role="img"><defs><marker id="fm1" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--mute)"/></marker></defs><rect class="bx" x="10" y="20" width="560" height="270" rx="8" stroke-dasharray="5 4"/><rect class="bx" x="50" y="140" width="480" height="130" rx="8" stroke-dasharray="5 4"/><path class="ln" d="M140 104V173" marker-end="url(#fm1)"/><text class="mu" x="250" y="130" text-anchor="middle">startProcessInstanceByKey(…)</text><path class="ln" d="M530 200H658" marker-end="url(#fm1)"/><text class="mu" x="594" y="192" text-anchor="middle">MyBatis</text><rect class="bx" x="30" y="60" width="520" height="44" rx="8"/><text x="290.0" y="85.5" text-anchor="middle" font-weight="600">Twój kod: kontroler REST, listener Kafki, scheduler</text><rect class="bx3" x="70" y="175" width="140" height="44" rx="8"/><text x="140.0" y="191.0" text-anchor="middle" font-weight="600">Services API</text><text class="mu" x="140.0" y="210.0" text-anchor="middle">runtimeService…</text><rect class="bx" x="230" y="175" width="140" height="44" rx="8"/><text x="300.0" y="191.0" text-anchor="middle" font-weight="600">Command Executor</text><text class="mu" x="300.0" y="210.0" text-anchor="middle">BPMN → PVM</text><rect class="bx" x="390" y="175" width="120" height="44" rx="8"/><text x="450.0" y="191.0" text-anchor="middle" font-weight="600">Job Executor</text><text class="mu" x="450.0" y="210.0" text-anchor="middle">wątki w tle</text><rect class="bx2" x="70" y="228" width="440" height="30" rx="8"/><text x="290.0" y="246.5" text-anchor="middle" font-weight="600">Delegaty i listenery: ten sam wątek i transakcja</text><rect class="bx" x="660" y="150" width="140" height="60" rx="8"/><text x="730.0" y="174.0" text-anchor="middle" font-weight="600">Relacyjna baza</text><text class="mu" x="730.0" y="193.0" text-anchor="middle">tabele ACT_*</text><text x="30" y="44" font-weight="700">Twoja aplikacja (jedna JVM)</text><text x="512" y="162" text-anchor="end" font-weight="700">Process Engine</text></svg><figcaption>Silnik C7 to biblioteka w Twojej JVM. Wywołanie API wykonuje proces w wątku wywołującego, a jedynym miejscem stanu jest baza: dlatego węzły są bezstanowe, a kod delegata dzieli transakcję z silnikiem.</figcaption></figure>
<p>Konsekwencje tego modelu (wrócimy do nich wielokrotnie):</p>
<ul>
<li><strong>Węzły silnika są bezstanowe</strong> – cały stan jest w bazie. Klaster to po prostu N instancji aplikacji podpiętych do tej samej bazy, bez komunikacji między sobą.</li>
<li>Kod biznesowy (JavaDelegate) wykonuje się <strong>w tej samej transakcji</strong> co zapis stanu procesu – można atomowo zapisać encję biznesową i przesunąć proces.</li>
<li>Silnik postępuje synchronicznie aż do <strong>wait state</strong> (user task, timer, message, async continuation). Dopiero wtedy commit.</li>
<li>Prace „w tle” (timery, async) wykonuje <strong>Job Executor</strong> – pula wątków w każdej instancji, która odpytuje bazę o zadania (tabela <code>ACT_RU_JOB</code>).</li>
<li>Współbieżność rozwiązuje <strong>optimistic locking</strong> (kolumna <code>REV_</code>) – stąd słynny <code>OptimisticLockingException</code>.</li>
</ul>
<p>Wewnętrznie BPMN jest tłumaczony na model <strong>PVM</strong> (Process Virtual Machine) – zbiór aktywności, przejść i <em>executions</em>. Nie trzeba znać PVM, ale nazwy z niego wyciekają do API (np. <code>ActivityExecution</code>, <em>activity instance</em>).</p>
"""),
("Modele wdrożenia i dystrybucje", r"""
<p>C7 można uruchomić na kilka sposobów. Wybór modelu wdrożenia wpływa na transakcje, testowanie, upgrade'y i sposób integracji z resztą systemu.</p>
<p><strong>1. Embedded engine (Spring Boot)</strong> – najpopularniejszy dziś wariant. Silnik jest zależnością Maven aplikacji (<code>camunda-bpm-spring-boot-starter</code>), aplikacja = silnik + procesy + delegaty. Opcjonalnie te same JAR-y wystawiają webappy (Cockpit, Tasklist, Admin) i REST API.
- Plusy: proste wdrożenie (jeden JAR/obraz), wspólne transakcje Springa, testy w JUnit, brak problemów z classloaderami.
- Minusy: każdy mikroserwis z procesami ma swój silnik i swoją bazę (lub schemat); upgrade silnika = redeploy aplikacji.</p>
<p><strong>2. Shared engine (serwer aplikacyjny)</strong> – klasyczny wariant z ery Java EE. Silnik zainstalowany na Tomcat/WildFly/JBoss (pre-packaged distribution), a procesy wdrażane jako <strong>process applications</strong> (WAR z <code>@ProcessApplication</code> i <code>META-INF/processes.xml</code>). Jeden silnik obsługuje wiele aplikacji.
- Minusy: problemy z classloaderami (deserializacja zmiennych, klasy delegatów), wspólny cykl życia, trudniejsze testy. Dziś raczej legacy.</p>
<p><strong>3. Camunda Run</strong> – gotowa, odchudzona dystrybucja (Spring Boot pod spodem) uruchamiana jako samodzielny proces/obraz Docker: silnik + REST + webappy, konfiguracja w <code>configuration/default.yml</code> / <code>production.yml</code>. Brak własnego kodu Java w środku (poza pluginami w <code>userlib</code>) – logika idzie przez <strong>external tasks</strong>.</p>
<p><strong>4. Remote engine + external tasks</strong> – wzorzec architektoniczny, nie dystrybucja: silnik (zwykle Camunda Run lub osobna aplikacja Spring Boot) jest centralny, a mikroserwisy komunikują się z nim tylko przez REST API (<code>/engine-rest</code>) i external task workers. To jest najbliższe modelowi C8.</p>
<p><strong>5. Quarkus extension</strong> – od 7.16 dostępne rozszerzenie dla Quarkusa; niszowe.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Typowe konfiguracje w praktyce</b></div><p>Najczęściej spotykany dziś układ to embedded engine w Spring Boot, gdzie każdy serwis ma swój schemat w bazie, a Cockpit jest wystawiony z jednej aplikacji. Shared engine na WildFly/Tomcat to zwykle starsze, korporacyjne systemy (classloadery, <code>processes.xml</code>, JNDI). Camunda Run z external task workerami w Node/Pythonie to nowsze podejście, najbliższe modelowi C8.</p></aside>
"""),
("Komponenty i aplikacje webowe", r"""
<table>
<thead>
<tr>
<th>Komponent</th>
<th>Do czego</th>
<th>CE/EE</th>
</tr>
</thead>
<tbody>
<tr>
<td><strong>Camunda Modeler</strong> (desktop)</td>
<td>modelowanie BPMN/DMN/Forms, deploy do silnika przez REST</td>
<td>CE</td>
</tr>
<tr>
<td><strong>Cockpit</strong></td>
<td>monitoring i operacje: instancje, incydenty, zmienne, retry jobów, modyfikacja instancji</td>
<td>CE + rozszerzenia EE</td>
</tr>
<tr>
<td><strong>Tasklist</strong></td>
<td>lista zadań użytkownika, formularze, filtry</td>
<td>CE</td>
</tr>
<tr>
<td><strong>Admin</strong></td>
<td>użytkownicy, grupy, tenanci, autoryzacje, konfiguracja systemu</td>
<td>CE</td>
</tr>
<tr>
<td><strong>Welcome</strong></td>
<td>strona startowa z profilem użytkownika</td>
<td>CE</td>
</tr>
<tr>
<td><strong>REST API</strong></td>
<td><code>/engine-rest</code> – wszystkie operacje silnika przez HTTP</td>
<td>CE</td>
</tr>
<tr>
<td><strong>Optimize</strong></td>
<td>raporty i analityka procesów (importuje dane z historii)</td>
<td>EE</td>
</tr>
</tbody>
</table>
<p>Cockpit w wersji EE dodaje m.in. widok historyczny zakończonych instancji, heatmapy, raporty, rozbudowane operacje wsadowe i wygodniejszą modyfikację/migrację instancji z UI. W CE wiele z tych operacji da się wykonać, ale przez API.</p>
<p>Webappy C7 są napisane w AngularJS (Tasklist/embedded forms – dlatego „formularze embedded” to HTML z atrybutami <code>cam-variable-name</code>). Webappy działają na <strong>sesji HTTP</strong> – za load balancerem potrzebne są sticky sessions.</p>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>Odpowiedniki</b></div><p>Cockpit → <strong>Operate</strong>, Tasklist → <strong>Tasklist</strong> (nowy), Admin → <strong>Identity</strong> / Admin w Orchestration Cluster (8.8+), Optimize → Optimize, REST API v1 (<code>/engine-rest</code>) → <strong>Orchestration Cluster REST API (v2)</strong>.</p></aside>
"""),
("Model danych: tabele ACT_*", r"""
<p>W C7 baza danych <strong>jest</strong> stanem procesu. Znajomość kluczowych tabel bardzo ułatwia diagnozę problemów na produkcji. Prefiksy:</p>
<table>
<thead>
<tr>
<th>Prefiks</th>
<th>Znaczenie</th>
<th>Przykłady</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>ACT_RE_</code></td>
<td><strong>RE</strong>pository – definicje i deploymenty</td>
<td><code>ACT_RE_DEPLOYMENT</code>, <code>ACT_RE_PROCDEF</code>, <code>ACT_RE_DECISION_DEF</code></td>
</tr>
<tr>
<td><code>ACT_RU_</code></td>
<td><strong>RU</strong>ntime – stan bieżący (usuwany po zakończeniu instancji)</td>
<td><code>ACT_RU_EXECUTION</code>, <code>ACT_RU_TASK</code>, <code>ACT_RU_VARIABLE</code>, <code>ACT_RU_JOB</code>, <code>ACT_RU_INCIDENT</code>, <code>ACT_RU_EXT_TASK</code>, <code>ACT_RU_EVENT_SUBSCR</code>, <code>ACT_RU_BATCH</code></td>
</tr>
<tr>
<td><code>ACT_HI_</code></td>
<td><strong>HI</strong>story – audyt, zostaje po zakończeniu</td>
<td><code>ACT_HI_PROCINST</code>, <code>ACT_HI_ACTINST</code>, <code>ACT_HI_TASKINST</code>, <code>ACT_HI_VARINST</code>, <code>ACT_HI_DETAIL</code>, <code>ACT_HI_INCIDENT</code>, <code>ACT_HI_JOB_LOG</code></td>
</tr>
<tr>
<td><code>ACT_GE_</code></td>
<td><strong>GE</strong>neral – dane binarne, właściwości</td>
<td><code>ACT_GE_BYTEARRAY</code> (XML BPMN, serializowane zmienne, stacktrace), <code>ACT_GE_PROPERTY</code> (wersja schematu)</td>
</tr>
<tr>
<td><code>ACT_ID_</code></td>
<td><strong>ID</strong>entity – użytkownicy/grupy</td>
<td><code>ACT_ID_USER</code>, <code>ACT_ID_GROUP</code>, <code>ACT_ID_MEMBERSHIP</code>, <code>ACT_ID_TENANT</code></td>
</tr>
<tr>
<td><code>ACT_RU_AUTHORIZATION</code></td>
<td>autoryzacje</td>
<td>–</td>
</tr>
</tbody>
</table>
<p>Ważne kolumny i zjawiska:</p>
<ul>
<li><strong><code>REV_</code></strong> – numer rewizji wiersza; każdy <code>UPDATE ... WHERE ID_ = ? AND REV_ = ?</code>. Jeśli zaktualizowano 0 wierszy → <code>OptimisticLockingException</code>.</li>
<li><strong><code>ACT_RU_EXECUTION</code></strong> – drzewo egzekucji. Instancja procesu to wiersz, którego <code>ID_ = PROC_INST_ID_</code>; równoległe gałęzie i scope'y to wiersze potomne (<code>PARENT_ID_</code>).</li>
<li><strong><code>ACT_RU_EVENT_SUBSCR</code></strong> – „na co czeka proces”: subskrypcje message/signal/conditional/compensate. Korelacja komunikatu to w praktyce zapytanie do tej tabeli.</li>
<li><strong><code>ACT_RU_JOB</code></strong> – kolejka pracy Job Executora: async continuations, timery, joby batchy, history cleanup. Kolumny <code>LOCK_OWNER_</code>, <code>LOCK_EXP_TIME_</code>, <code>RETRIES_</code>, <code>DUEDATE_</code>, <code>EXCEPTION_MSG_</code>.</li>
<li><strong><code>ACT_GE_BYTEARRAY</code></strong> – rośnie najbardziej nieoczywiście (serializowane obiekty, stacktrace'y incydentów, historia zmiennych).</li>
</ul>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Z życia</b></div><p>Klasyczna diagnoza „czemu proces stoi”: <code>select * from ACT_RU_JOB where PROCESS_INSTANCE_ID_ = ?</code> → patrzysz na <code>RETRIES_</code> (0 = incydent), <code>DUEDATE_</code> (w przyszłości = czeka), <code>LOCK_OWNER_</code>/<code>LOCK_EXP_TIME_</code> (zablokowany przez węzeł, który padł – zwolni się po wygaśnięciu blokady) i <code>SUSPENSION_STATE_</code>.</p></aside>
"""),
],
quiz=[
("Czym jest silnik Camunda 7 z perspektywy architektury aplikacji?", ["Osobnym serwerem komunikującym się wyłącznie przez gRPC", "Biblioteką Java działającą w wątku wywołującego i zapisującą stan w relacyjnej bazie", "Brokerem z replikowanym logiem zdarzeń (Raft)", "Usługą SaaS dostępną tylko w chmurze Camundy"], 1, "C7 to biblioteka (embedded) – nawet Camunda Run czy shared engine to tylko opakowania tej samej biblioteki. Model brokera z logiem zdarzeń to Zeebe (C8)."),
("Jak węzły klastra C7 koordynują pracę między sobą?", ["Przez protokół gossip i wybór lidera", "Przez Hazelcast", "Nie komunikują się bezpośrednio – współdzielą bazę danych i używają optimistic locking", "Przez Kafkę"], 2, "Węzły C7 są bezstanowe i nic o sobie nie wiedzą. Jedynym punktem wspólnym jest baza; konflikty wykrywa kolumna REV_ (optimistic locking), a joby są „rezerwowane” przez LOCK_OWNER_."),
("W której tabeli szukasz informacji, na jaki komunikat czeka instancja procesu?", ["ACT_RU_JOB", "ACT_HI_ACTINST", "ACT_RU_EVENT_SUBSCR", "ACT_RE_PROCDEF"], 2, "Subskrypcje zdarzeń (message, signal, conditional, compensate) są w ACT_RU_EVENT_SUBSCR. Korelacja komunikatu szuka pasującej subskrypcji właśnie tam."),
("Do kiedy Camunda 7 Enterprise Edition ma wsparcie i patche?", ["Do października 2025", "Do kwietnia 2027", "Do kwietnia 2030", "Bezterminowo"], 2, "CE zakończyła życie wraz z 7.24 (październik 2025). EE dostaje Environment Update Releases (kwiecień/październik) do kwietnia 2030."),
("Który model wdrożenia C7 jest koncepcyjnie najbliższy Camunda 8?", ["Shared engine na WildFly", "Embedded engine z JavaDelegate", "Centralny silnik (np. Camunda Run) + external task workers przez REST", "Silnik in-memory z H2"], 2, "W C8 cała logika jest w zdalnych job workerach. W C7 odpowiada temu centralny silnik i external tasks – kod nie działa w procesie silnika."),
("Dlaczego webappy C7 w klastrze za load balancerem wymagają zwykle sticky sessions?", ["Bo uwierzytelnienie Cockpitu/Tasklisty jest trzymane w sesji HTTP danej instancji", "Bo silnik trzyma stan procesów w pamięci", "Bo REST API jest stanowe", "Nie wymagają – C7 używa JWT"], 0, "Stan procesów jest w bazie, ale sesja logowania webappów to klasyczna sesja HTTP. Bez sticky sessions (lub współdzielonej sesji) użytkownicy są losowo wylogowywani."),
],
mins=[5, 6, 5, 4, 4],
qmin=4,
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm01_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
M['mins'] = [n + _X['extra'](_X['PL'][i]) for i, n in enumerate(M['mins'])]
