M = dict(
n=18, t="Z produkcji: typowe problemy i ich rozwiązania", short="Typowe problemy", track="Operations",
intro="Zestaw realistycznych historii „objaw → diagnoza → przyczyna → naprawa”. Każdy przypadek pokazuje, jak mechanizmy z poprzednich modułów zachowują się w działającym systemie.",
lessons=[
("Jak wyglądał typowy projekt C7", r"""
<p>Zanim przejdziemy do awarii – jak zwykle wygląda projekt oparty o C7:</p>
<ul>
<li><strong>Stack</strong>: Spring Boot + embedded C7 (7.15–7.22), PostgreSQL/Oracle/MSSQL, Cockpit wystawiony z jednej aplikacji, własny frontend zadań (React/Angular) na REST, czasem Tasklist dla back-office.</li>
<li><strong>Zespół</strong>: analityk/BA modeluje w Modelerze, developer „ożywia” model (ID elementów, delegaty, zmienne), review modelu w PR jak kodu (diff XML bywa bolesny – stąd ustalone ID elementów, np. <code>Task_ApproveInvoice</code>, a nie <code>Activity_0x8f3</code>).</li>
<li><strong>Konwencje</strong>: nazwy zmiennych, ID elementów i komunikatów, delegaty jako beany z <code>delegateExpression</code>, <code>asyncBefore</code> przed integracjami, <code>historyTimeToLive</code> w każdym modelu, testy modelu z camunda-bpm-assert w CI, raport pokrycia.</li>
<li><strong>Wydania</strong>: nowa wersja BPMN razem z aplikacją; decyzja „side-by-side czy migracja” przy każdym wydaniu zmieniającym model; checklista zgodności wstecz (nie usuwamy beanów używanych przez stare wersje).</li>
<li><strong>Operacje</strong>: dyżur patrzy w Cockpit (incydenty), Grafana (joby zaległe, incydenty), alerty z <code>IncidentHandler</code>; typowe akcje: retry wsadowe, poprawa zmiennej, modyfikacja instancji.</li>
<li><strong>Upgrade</strong>: raz–dwa razy w roku, minor po minorze, z testem skryptów na kopii produkcji.</li>
</ul>
"""),
("Przypadek 1: OptimisticLockingException po równoległych integracjach", r"""
<p><strong>Objaw:</strong> po dodaniu równoległego wywołania trzech systemów (parallel gateway → 3 × external task → join) workery co jakiś czas dostają HTTP 500 przy <code>complete</code>, a w logach pojawia się <code>OptimisticLockingException</code>. Część instancji ma incydenty, część „wisi” na jednym z tasków.</p>
<p><strong>Diagnoza:</strong> dwa lub trzy workery kończą swoje zadania niemal jednocześnie. Każde <code>complete</code> wykonuje synchronicznie przejście do parallel join, który aktualizuje tę samą execution rodzica. Przegrywająca transakcja dostaje OLE; worker nie ponawia <code>complete</code>, więc zadanie wraca do puli dopiero po wygaśnięciu lock duration i jest wykonywane <strong>ponownie</strong> (podwójne wywołanie systemu zewnętrznego).</p>
<p><strong>Naprawa:</strong> <code>asyncBefore</code> na bramce złączającej (join wykonuje Job Executor z automatycznym retry; <code>complete</code> kończy się na zapisie joba) + retry <code>complete</code> w kliencie przy OLE + idempotencja wywołań.</p>
<p><strong>Lekcja:</strong> każde złączenie po równoległych gałęziach kończonych z zewnątrz potrzebuje save pointu.</p>
"""),
("Przypadek 2: „Proces stoi, a incydentów brak”", r"""
<p><strong>Objaw:</strong> instancje nie idą dalej z kroku z <code>asyncBefore</code>, Cockpit nie pokazuje incydentów, joby istnieją.</p>
<p><strong>Diagnoza (zapytanie do <code>ACT_RU_JOB</code>):</strong></p>
<table>
<thead>
<tr>
<th>Co widzisz</th>
<th>Co to znaczy</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>RETRIES_ &gt; 0</code>, <code>DUEDATE_</code> przyszłość</td>
<td>job czeka na swój czas (retry z backoffem lub timer)</td>
</tr>
<tr>
<td><code>LOCK_OWNER_</code> ustawiony, <code>LOCK_EXP_TIME_</code> przyszłość</td>
<td>ktoś go wykonuje – albo węzeł padł i blokada wygaśnie</td>
</tr>
<tr>
<td><code>SUSPENSION_STATE_ = 2</code></td>
<td>job/definicja/instancja zawieszona</td>
</tr>
<tr>
<td>wszystko OK, brak lock</td>
<td>Job Executor nie bierze: wyłączony (<code>enabled: false</code> na wszystkich podach!), deployment-aware bez rejestracji deploymentu, wyczerpana pula/zakleszczone wątki</td>
</tr>
</tbody>
</table>
<p><strong>Najczęstsze przyczyny w praktyce:</strong> konfiguracja z wyłączonym Job Executorem skopiowana na wszystkie środowiska; deployment-aware i nowa wersja aplikacji bez <code>isResumePreviousVersions</code>; wszystkie wątki puli zablokowane przez delegaty czekające na nieodpowiadające API (brak timeoutów HTTP!).</p>
<p><strong>Lekcja:</strong> monitoruj liczbę zaległych jobów i wiek najstarszego, a nie tylko incydenty. Ustaw timeouty w klientach HTTP delegatów.</p>
"""),
("Przypadek 3: incydenty po wdrożeniu nowej wersji", r"""
<p><strong>Objaw:</strong> po deployu w Cockpicie setki incydentów: <code>Unknown property used in expression: ${legacyScoringDelegate}. Cause: Cannot resolve identifier 'legacyScoringDelegate'</code>.</p>
<p><strong>Przyczyna:</strong> w nowej wersji aplikacji usunięto bean, bo „nowa wersja procesu go nie używa”. Ale tysiące instancji poprzednich wersji wciąż są w trakcie i dochodzą do kroku, który go woła.</p>
<p><strong>Naprawa:</strong> przywrócenie beana (hotfix), retry wsadowy incydentów. Docelowo: migracja starych instancji albo utrzymywanie beanów do wygaśnięcia starych wersji; test „stare wersje modelu kontra bieżący kod” w CI.</p>
<p>Wariant: rolling update na Kubernetesie, gdzie <strong>stare</strong> pody nie znają beanów z <strong>nowej</strong> wersji modelu (moduł 16).</p>
"""),
("Przypadek 4: zgubione komunikaty i wyścigi", r"""
<p><strong>Objaw:</strong> ok. 0,5% zamówień „wisi” na <em>Oczekiwanie na potwierdzenie płatności</em>, mimo że system płatności potwierdził płatność (w jego logach jest event).</p>
<p><strong>Diagnoza:</strong> konsument Kafki używał <code>correlateAll()</code> (bez wyjątku przy 0 dopasowań). Płatność odpowiadała w kilkadziesiąt milisekund – zanim transakcja procesu z wysyłką żądania i utworzeniem subskrypcji się zatwierdziła. Komunikat trafiał w próżnię i był po cichu tracony.</p>
<p><strong>Naprawa:</strong> <code>correlate()</code> z obsługą <code>MismatchingMessageCorrelationException</code> (retry z backoffem, potem DLQ), wysyłka żądania po commicie (outbox), boundary timer na oczekiwaniu z ponowieniem zapytania o status (siatka bezpieczeństwa).</p>
<p><strong>Lekcja:</strong> w C7 komunikaty nie są buforowane – każda integracja asynchroniczna wymaga przemyślenia wyścigu i duplikatów.</p>
"""),
("Przypadek 5: baza rośnie, wszystko zwalnia", r"""
<p><strong>Objaw:</strong> po dwóch latach baza ma kilkaset GB, Tasklist ładuje się kilka sekund, nocne backupy nie mieszczą się w oknie, a upgrade schematu trwa godzinami.</p>
<p><strong>Diagnoza:</strong> <code>historyLevel=full</code> (domyślny w starterze), brak <code>historyTimeToLive</code> (przed 7.20 nie był wymagany), duże obiekty JSON w zmiennych modyfikowane w wielu krokach (każda zmiana w <code>ACT_HI_DETAIL</code> + <code>ACT_GE_BYTEARRAY</code>), stacktrace'y incydentów.</p>
<p><strong>Naprawa (wieloetapowa):</strong> TTL w modelach i włączony history cleanup w oknie nocnym; batch <code>setRemovalTimeToHistoricProcessInstances</code> dla starych danych; zejście do <code>audit</code> (lub custom level); refaktor zmiennych na referencje; dopiero potem <code>VACUUM</code>/rebuild tabel po stronie DBA.</p>
<p><strong>Lekcja:</strong> historia to element architektury, nie domyślne ustawienie. TTL od pierwszego dnia.</p>
"""),
("Przypadek 6: transakcje, deadlocki i timeouty", r"""
<p><strong>Objaw A (MSSQL):</strong> sporadyczne deadlocki w logach silnika przy dużym ruchu (<code>Transaction (Process ID ...) was deadlocked</code>).
<strong>Przyczyna:</strong> baza bez <code>READ_COMMITTED_SNAPSHOT ON</code>. <strong>Naprawa:</strong> włączenie snapshot isolation (wymagane przez Camundę dla MSSQL).</p>
<p><strong>Objaw B:</strong> użytkownicy klikają „Zakończ zadanie” i czekają 40 sekund, czasem dostają błąd i zadanie „nie chce się zamknąć”.
<strong>Przyczyna:</strong> po user tasku trzy synchroniczne integracje bez async – <code>complete</code> wykonuje je w wątku żądania; błąd którejkolwiek wycofuje complete.
<strong>Naprawa:</strong> <code>asyncAfter</code> na user tasku (lub <code>asyncBefore</code> na pierwszej integracji).</p>
<p><strong>Objaw C:</strong> <code>UnexpectedRollbackException</code> w serwisie, który „łapie wszystkie wyjątki”.
<strong>Przyczyna:</strong> wyjątek z komendy silnika oznaczył transakcję Springa jako rollback-only (moduł 06). <strong>Naprawa:</strong> korelacja w osobnej transakcji (<code>REQUIRES_NEW</code>) lub sprawdzenie warunku przed wywołaniem.</p>
<p><strong>Objaw D:</strong> parallel multi-instance na 10 000 elementów kończy się timeoutem transakcji i ogromnym zużyciem pamięci.
<strong>Naprawa:</strong> <code>asyncBefore</code> na wewnętrznej aktywności, podział na paczki (batching w modelu), rozważenie, czy to w ogóle praca dla procesu, a nie dla batcha w aplikacji.</p>
"""),
("Przypadek 7: zmienne, klasy i strefy czasowe", r"""
<p><strong>Serializacja:</strong> po refaktorze pakietu klasy <code>CreditApplication</code> stare instancje rzucają <code>ClassNotFoundException</code>/błędy Jacksona przy każdym odczycie zmiennej – Cockpit pokazuje surowy JSON, a delegaty padają. Naprawa: przywrócenie klasy pod starą nazwą (adapter) lub migracja danych zmiennych; docelowo trzymanie w procesie ID zamiast obiektów.</p>
<p><strong>String za długi:</strong> po zmianie formatu odpowiedzi API zmienna <code>responseBody</code> przekroczyła limit kolumny – <code>ProcessEngineException</code> przy zapisie i incydenty. Naprawa: zmienna transient lub <code>objectValue</code>/<code>json</code>, a najlepiej nie trzymać całej odpowiedzi.</p>
<p><strong>Strefa czasowa:</strong> po przeniesieniu do Kubernetesa (kontenery w UTC) przypomnienia „o 9:00” przychodzą o 10:00/11:00. Timer <code>0 0 9 * * ?</code> liczy się w strefie JVM. Naprawa: <code>-Duser.timezone=Europe/Warsaw</code> lub jawne daty w wyrażeniach.</p>
<p><strong>Cicho kończące się instancje:</strong> delegat rzucał <code>BpmnError</code> z kodem, którego nie łapał żaden event – instancje kończyły się bez śladu błędu (niezłapany BpmnError kończy ścieżkę). Naprawa: <code>enableExceptionsAfterUnhandledBpmnError=true</code>, przegląd kodów błędów w modelach.</p>
"""),
("Przypadek 8: bezpieczeństwo i dostęp", r"""
<ul>
<li><strong>Otwarte <code>/engine-rest</code></strong> na środowisku testowym wystawionym do internetu – ktoś wdrożył proces ze script taskiem. Naprawa: uwierzytelnianie REST, autoryzacje, ograniczenie skryptów, sieć.</li>
<li><strong>Losowe wylogowania z Cockpitu</strong> po przejściu na 3 repliki – brak sticky sessions. Naprawa: session affinity w Ingressie.</li>
<li><strong>Zadania, których nikt nie widzi</strong> – grupa kandydatów <code>Accounting</code> w modelu vs <code>accounting</code> w LDAP/Keycloak (wielkość liter), albo brak autoryzacji <code>READ</code> na filtrze. Naprawa: konwencja nazw grup, test modelu sprawdzający kandydatów.</li>
<li><strong>SSO z Entra ID</strong>: przejście z Keycloak na Entra wymagało nowego źródła grup (Entra nie oddaje grup tak jak LDAP) – własny identity provider lub mapowanie grup z tokenu do kontekstu <code>setAuthentication</code>.</li>
</ul>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Wspólny schemat</b></div><p>We wszystkich przypadkach diagnoza przebiega podobnie: objaw (Cockpit, logi, zgłoszenie użytkownika) → stan w bazie i logach (<code>ACT_RU_JOB</code>, incydenty, stacktrace) → mechanizm C7, który za tym stoi → zmiana w modelu, konfiguracji lub kodzie.</p></aside>
"""),
],
quiz=[
("Cockpit nie pokazuje incydentów, ale instancje nie wychodzą z kroku z asyncBefore. Co sprawdzasz najpierw?", ["Logi frontendu", "Wiersze w ACT_RU_JOB: RETRIES_, DUEDATE_, LOCK_OWNER_/LOCK_EXP_TIME_, SUSPENSION_STATE_ oraz czy Job Executor jest włączony i pobiera joby", "Tabelę ACT_RE_PROCDEF", "Uprawnienia użytkowników"], 1, "Stan joba mówi, czy czeka na czas, jest zablokowany, zawieszony, czy po prostu nikt go nie pobiera."),
("Po deployu pojawiły się incydenty „Cannot resolve identifier 'legacyScoringDelegate'”. Co jest najbardziej prawdopodobne?", ["Usunięto bean używany przez stare wersje modelu, w których wciąż są aktywne instancje", "Baza nie ma indeksów", "Job Executor jest wyłączony", "Komunikat nie został zbuforowany"], 0, "Side-by-side wymaga zgodności wstecz kodu. Usuwanie beanów to typowy błąd."),
("0,5% komunikatów z Kafki „ginie”, konsument używa correlateAll(). Dlaczego to złe narzędzie?", ["Bo jest wolne", "Bo przy braku subskrypcji (wyścig) nie rzuca wyjątku – komunikat przepada po cichu", "Bo nie przekazuje zmiennych", "Bo działa tylko z sygnałami"], 1, "correlateAll akceptuje 0 dopasowań. Gdy oczekujesz dokładnie jednej instancji, użyj correlate() i obsłuż wyjątek."),
("Użytkownicy czekają kilkadziesiąt sekund na zamknięcie zadania. Najprostsza poprawka w modelu?", ["Zmiana assignee na grupę", "asyncAfter na user tasku (lub asyncBefore na pierwszej integracji za nim)", "historyLevel=none", "Zawieszenie definicji"], 1, "complete wykonuje dalsze kroki synchronicznie. Save point oddziela kliknięcie użytkownika od integracji."),
("Timer cron 0 0 9 * * ? odpala o 10:00 po przeniesieniu aplikacji do kontenerów. Dlaczego?", ["Błąd w cron", "Timer liczy się w strefie czasowej JVM, a kontener działa w UTC", "Job Executor ma opóźnienie godzinę", "Baza jest w innej strefie"], 1, "Silnik używa domyślnej strefy JVM. Trzeba ją ustawić jawnie lub używać dat ze strefą."),
],
mins=[4, 4, 4, 4, 4, 4, 4, 4, 4],
qmin=3,
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm18_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
M['mins'] = [n + _X['extra'](_X['PL'][i]) for i, n in enumerate(M['mins'])]
