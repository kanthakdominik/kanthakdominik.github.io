M = dict(
n=6, t="Transakcje, wait states i async continuations", short="Transakcje i async", track="Java Developer",
intro="Najważniejszy moduł kursu. Jak silnik wyznacza granice transakcji, co się wycofuje przy wyjątku, kiedy używać asyncBefore/asyncAfter, jak C7 integruje się z transakcjami Springa i skąd biorą się OptimisticLockingException.",
lessons=[
("Model wykonania: do najbliższego wait state", r"""
<p>Silnik C7 wykonuje proces <strong>synchronicznie, w wątku, który go wywołał</strong>, dopóki nie trafi na <strong>wait state</strong>. Wtedy kończy komendę: zapisuje (flush) zmiany do bazy i zatwierdza transakcję.</p>
<figure data-rep="1" class="vis diag"><svg viewBox="0 0 800 155" role="img"><defs><marker id="fm5" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--mute)"/></marker></defs><path class="ln" d="M120 65H158" marker-end="url(#fm5)"/><path class="ln" d="M270 65H298" marker-end="url(#fm5)"/><path class="ln" d="M410 65H438" marker-end="url(#fm5)"/><path class="ln" d="M570 65H638" marker-end="url(#fm5)"/><rect class="bx3" x="10" y="40" width="110" height="50" rx="8"/><text x="65.0" y="68.5" text-anchor="middle" font-weight="600">REST /start</text><rect class="bx" x="160" y="40" width="110" height="50" rx="8"/><text x="215.0" y="59.0" text-anchor="middle" font-weight="600">Service A</text><text class="mu" x="215.0" y="78.0" text-anchor="middle">JavaDelegate</text><rect class="bx" x="300" y="40" width="110" height="50" rx="8"/><text x="355.0" y="59.0" text-anchor="middle" font-weight="600">Service B</text><text class="mu" x="355.0" y="78.0" text-anchor="middle">JavaDelegate</text><rect class="bx2" x="440" y="40" width="130" height="50" rx="8"/><text x="505.0" y="59.0" text-anchor="middle" font-weight="600">User Task</text><text class="mu" x="505.0" y="78.0" text-anchor="middle">wait state</text><rect class="bx" x="640" y="40" width="150" height="50" rx="8"/><text x="715.0" y="59.0" text-anchor="middle" font-weight="600">commit</text><text class="mu" x="715.0" y="78.0" text-anchor="middle">odpowiedź HTTP</text><path d="M14 112V120H566V112" style="fill:none;stroke:var(--acc);stroke-width:2"/><text x="290.0" y="140" text-anchor="middle" style="font-size:13px" font-weight="600">jedna transakcja, jeden wątek (wątek żądania)</text></svg><figcaption>Od wywołania do pierwszego wait state silnik pracuje w wątku wywołującego. Wyjątek w Service B wycofuje wszystko na lewo od niego, łącznie z utworzeniem instancji; to, co Service A wysłał poza bazę, zostaje.</figcaption></figure>
<p><strong>Wait states</strong> w C7:</p>
<ul>
<li>user task, receive task,</li>
<li>zdarzenia pośrednie typu catch: message, timer, signal, conditional,</li>
<li>event-based gateway,</li>
<li>service task typu <strong>external</strong> (czeka na workera),</li>
<li><strong>async continuation</strong> (<code>asyncBefore</code>/<code>asyncAfter</code>) – sztuczny wait state,</li>
<li>call activity tylko pośrednio (jeśli podproces dojdzie do wait state).</li>
</ul>
<p><strong>Nie</strong> są wait states: service task z JavaDelegate, script task, business rule task (DMN), send task, bramki XOR/AND/OR (poza oczekiwaniem joinu na brakujące tokeny), manual task.</p>
<p>Konsekwencja: jeśli w Service B poleci wyjątek, <strong>cała transakcja się wycofuje</strong> – instancja procesu w ogóle nie powstanie (nie było commita), a wywołujący dostaje wyjątek (w REST: HTTP 500). Wynik Service A (zapisy w bazie Camundy) też znika. Jeśli Service A wywołało zewnętrzne API – tego silnik już nie cofnie.</p>
<p>Po zakończeniu user taska (<code>taskService.complete</code>) dzieje się to samo: silnik w wątku żądania wykonuje kolejne kroki aż do następnego wait state. Klikający użytkownik czeka, a błąd w kolejnym service tasku powoduje, że <strong>nie da się ukończyć taska</strong> (complete jest wycofany, użytkownik widzi błąd w Tasklist).</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>W skrócie</b></div><p>Silnik C7 przesuwa się od wait state do wait state w jednej transakcji. Wyjątek wycofuje do ostatniego zapisanego stanu. Jeśli błąd integracji nie powinien wracać do użytkownika ani cofać tego, co już się udało, stawia się save point przez async continuation.</p></aside>
"""),
("asyncBefore i asyncAfter", r"""
<p>Async continuation dzieli wykonanie na <strong>dwie transakcje</strong>: bieżąca kończy się zapisaniem <strong>joba</strong> (<code>ACT_RU_JOB</code>), a dalsze wykonanie bierze Job Executor w osobnym wątku i osobnej transakcji.</p>
<figure data-rep="1" class="vis diag"><svg viewBox="0 0 720 155" role="img"><defs><marker id="fm7" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--mute)"/></marker></defs><path class="ln" d="M110 65H148" marker-end="url(#fm7)"/><path class="ln" d="M250 65H288" marker-end="url(#fm7)"/><path class="ln" d="M390 65H428" marker-end="url(#fm7)"/><path class="ln" d="M530 65H568" marker-end="url(#fm7)"/><rect class="bx" x="10" y="40" width="100" height="50" rx="8"/><text x="60.0" y="68.5" text-anchor="middle" font-weight="600">A</text><rect class="bx" x="150" y="46" width="100" height="38" rx="8" stroke-dasharray="5 4"/><text x="200.0" y="59.0" text-anchor="middle" font-weight="600">job</text><text class="mu" x="200.0" y="78.0" text-anchor="middle">ACT_RU_JOB</text><rect class="bx3" x="290" y="40" width="100" height="50" rx="8"/><text x="340.0" y="59.0" text-anchor="middle" font-weight="600">B</text><text class="mu" x="340.0" y="78.0" text-anchor="middle">asyncBefore</text><rect class="bx" x="430" y="40" width="100" height="50" rx="8"/><text x="480.0" y="68.5" text-anchor="middle" font-weight="600">C</text><rect class="bx2" x="570" y="40" width="130" height="50" rx="8"/><text x="635.0" y="59.0" text-anchor="middle" font-weight="600">User Task</text><text class="mu" x="635.0" y="78.0" text-anchor="middle">wait state</text><path d="M14 112V120H246V112" style="fill:none;stroke:var(--fp);stroke-width:2"/><text x="130.0" y="140" text-anchor="middle" style="font-size:13px" font-weight="600">tx1: wątek żądania</text><path d="M290 112V120H696V112" style="fill:none;stroke:var(--acc);stroke-width:2"/><text x="493.0" y="140" text-anchor="middle" style="font-size:13px" font-weight="600">tx2: wątek Job Executora, z ponowieniami</text></svg><figcaption>asyncBefore na B dzieli wykonanie na dwie transakcje. Wywołujący dostaje odpowiedź po zapisaniu joba, a błąd w B albo C cofa tylko tx2 i zamienia się w ponowienie, a po wyczerpaniu prób w incydent.</figcaption></figure>
<ul>
<li><strong><code>asyncBefore</code></strong> – save point <strong>przed</strong> wejściem do aktywności. Job przy retry wykona aktywność ponownie (razem z listenerami start).</li>
<li><strong><code>asyncAfter</code></strong> – save point <strong>po</strong> zakończeniu aktywności. Jeśli dalsza część zawiedzie, retry zacznie się od wyjścia z tej aktywności – <strong>aktywność nie zostanie powtórzona</strong>.</li>
<li><strong><code>exclusive</code></strong> (domyślnie <code>true</code>) – joby tej samej instancji procesu nie są wykonywane współbieżnie (Job Executor wykonuje je po kolei). Wyłączenie <code>exclusive</code> przy równoległych gałęziach to proszenie się o OptimisticLockingException.</li>
<li>Async można ustawić na prawie każdym elemencie: aktywnościach, bramkach, zdarzeniach, start event (<strong>asynchroniczny start</strong> – <code>startProcessInstance</code> wraca od razu po utworzeniu instancji), multi-instance body.</li>
</ul>
<p>Co dzieje się, gdy job rzuci wyjątek:</p>
<ol>
<li>Transakcja joba jest wycofana – stan procesu wraca do momentu sprzed joba.</li>
<li>W osobnej transakcji silnik zmniejsza <code>RETRIES_</code> joba, zapisuje komunikat i stacktrace (<code>EXCEPTION_MSG_</code>, <code>EXCEPTION_STACK_ID_</code>) i zwalnia blokadę.</li>
<li>Domyślnie 3 próby; strategię zmienia <code>camunda:failedJobRetryTimeCycle</code> (np. <code>R5/PT10M</code> – 5 prób co 10 minut) albo globalne <code>failedJobRetryTimeCycle</code> w konfiguracji silnika.</li>
<li>Po wyczerpaniu prób (<code>RETRIES_ = 0</code>) powstaje <strong>incydent</strong> (<code>failedJob</code>) widoczny w Cockpicie. Instancja stoi, dopóki ktoś nie ustawi retries (Cockpit „Retry”, <code>managementService.setJobRetries</code>).</li>
</ol>
"""),
("Gdzie stawiać save pointy", r"""
<p>To jedna z najważniejszych decyzji projektowych w C7. Zasady, które Camunda podaje w <em>best practices</em>, a zespoły stosują:</p>
<ol>
<li><strong>Przed wywołaniem zewnętrznego systemu</strong> (<code>asyncBefore</code> na service tasku z HTTP/SOAP/kolejką) – błąd integracji nie wraca do użytkownika ani do wywołującego API, tylko staje się retry/incydentem.</li>
<li><strong>Po nieidempotentnej operacji</strong> (<code>asyncAfter</code>) – np. po wysłaniu maila/płatności; jeśli kolejny krok padnie, retry nie wyśle maila ponownie.</li>
<li><strong>Przed złączeniem równoległych gałęzi</strong> lub po rozgałęzieniu – rozdziela gałęzie na osobne joby (współbieżność + izolacja błędów).</li>
<li><strong>Na start event</strong> lub pierwszej aktywności, gdy proces startowany jest z API/kolejki – szybka odpowiedź i brak „wiszącego” wywołania.</li>
<li><strong>Na wewnętrznej aktywności multi-instance</strong> przy dużych kolekcjach.</li>
<li><strong>Po user tasku</strong> (<code>asyncAfter</code>), jeśli kolejne kroki są ciężkie – użytkownik w Tasklist nie czeka i nie widzi błędów technicznych.</li>
<li><strong>Na timerze/zdarzeniu kończącym długie oczekiwanie</strong> – zwykle nie trzeba, bo zdarzenia catch i tak są wait states.</li>
</ol>
<p>Koszt async: każdy save point to dodatkowy zapis joba, jego pobranie przez Job Executor i dodatkowa transakcja – opóźnienie rzędu milisekund–sekund (zależnie od <code>waitTimeInMillis</code> akwizycji) i obciążenie bazy. „Async wszędzie” spowalnia system i zatyka <code>ACT_RU_JOB</code>.</p>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>Nie ma asyncBefore/asyncAfter. <strong>Każdy service task jest wait state</strong>: broker zapisuje job, worker go wykonuje i odsyła complete. Zatem C8 zachowuje się tak, jakby wszystkie service taski miały async – nie da się „sklejać” kilku kroków w jedną transakcję i nie da się zrobić atomowego zapisu encji biznesowej z przesunięciem procesu. Stąd w C8 nacisk na <strong>idempotentne workery</strong>.</p></aside>
"""),
("Integracja z transakcjami Springa", r"""
<p>W embedded engine ze Springiem (<code>SpringProcessEngineConfiguration</code> – starter konfiguruje to automatycznie) silnik używa <strong>tego samego <code>PlatformTransactionManager</code> i <code>DataSource</code></strong> co aplikacja.</p>
<pre><code class="language-java">@Service
@RequiredArgsConstructor
class OrderService {
  private final OrderRepository orders;
  private final RuntimeService runtimeService;

  @Transactional
  public void placeOrder(Order o) {
    orders.save(o);                                       // JPA
    runtimeService.startProcessInstanceByKey(&quot;order-process&quot;, o.getId());
    // oba zapisy w JEDNEJ transakcji – albo oba, albo żaden
  }
}
</code></pre>
<p>Co z tego wynika:</p>
<ul>
<li>Komendy silnika <strong>dołączają</strong> do istniejącej transakcji (propagacja REQUIRED). Jeśli jej nie ma – silnik otwiera własną.</li>
<li>Delegat, który zapisuje encję przez JPA (ta sama baza i DataSource), robi to <strong>atomowo</strong> z przesunięciem procesu. To unikalna cecha C7 – w C8 tego nie ma.</li>
<li>Warunek: baza Camundy i baza domenowa to ta sama baza (inne schematy są OK, inne bazy wymagają JTA/XA).</li>
<li>Shared engine na serwerze aplikacyjnym używa JTA (<code>JtaProcessEngineConfiguration</code>).</li>
</ul>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Rollback-only i UnexpectedRollbackException</b></div><p>Jeśli wyjątek wyleci z komendy silnika wywołanej w Twojej metodzie <code>@Transactional</code>, Spring oznaczy transakcję jako <em>rollback-only</em>. Złapanie wyjątku i „kontynuowanie” skończy się <code>UnexpectedRollbackException</code> przy commit. Typowy przypadek: <code>try { runtimeService.correlateMessage(...) } catch (MismatchingMessageCorrelationException e) { log... }</code> w tej samej transakcji, co zapis encji – encja i tak się nie zapisze.</p></aside>
"""),
("Optimistic locking i OptimisticLockingException", r"""
<p>C7 nie używa blokad pesymistycznych na danych procesu. Każdy wiersz ma <code>REV_</code>; aktualizacja to:</p>
<pre><code class="language-sql">UPDATE ACT_RU_EXECUTION SET REV_ = 6, ... WHERE ID_ = ? AND REV_ = 5
</code></pre>
<p>Jeśli w międzyczasie inna transakcja podbiła <code>REV_</code>, update zmieni 0 wierszy i silnik rzuci <strong><code>OptimisticLockingException</code></strong> – cała transakcja jest wycofywana.</p>
<p>Typowe scenariusze:</p>
<ol>
<li><strong>Złączenie równoległych gałęzi</strong> – dwie gałęzie kończą się jednocześnie w różnych transakcjach (np. dwa external taski ukończone równolegle przez REST, dwa nieekskluzywne joby, dwie korelacje komunikatów). Obie próbują zaktualizować execution rodzica w parallel gateway → jedna dostaje OLE.</li>
<li><strong>Współbieżna korelacja komunikatów</strong> do tej samej instancji.</li>
<li><strong>Użytkownik kończy task w momencie, gdy timer boundary event odpala</strong> (obie transakcje dotykają tego samego scope).</li>
<li><strong>Zapis tej samej zmiennej</strong> z dwóch wątków.</li>
</ol>
<p>Jak sobie radzić:</p>
<ul>
<li><strong>Dla jobów</strong> – OLE jest normalne i niegroźne: job zostanie wycofany i wykonany ponownie. Zalecenie Camundy: <code>asyncBefore</code> na bramce złączającej (lub <code>asyncAfter</code> na gałęziach) + exclusive jobs – wtedy złączenie dzieje się w jobie, a nie w wątku workera/klienta.</li>
<li><strong>Dla wywołań API z zewnątrz</strong> (complete external taska, korelacja) – klient dostaje błąd (REST 500 z typem <code>OptimisticLockingException</code>) i <strong>musi ponowić</strong>. Dlatego przy złączeniach po external taskach stawia się async na bramce: complete taska kończy się na zapisie joba, a join wykonuje Job Executor.</li>
<li>Nie wyłączać <code>exclusive</code> bez powodu.</li>
<li>W logach OLE z Job Executora to szum – liczy się, czy powstają incydenty.</li>
</ul>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Pesymistyczne vs optymistyczne</b></div><p>W kontekście baz danych warto rozróżniać: optimistic locking (wersja wiersza, konflikt wykrywany przy zapisie, retry) vs pessimistic (<code>SELECT ... FOR UPDATE</code>, blokada od odczytu). C7 używa optimistic dla danych procesu, a akwizycja jobów używa update'u <code>LOCK_OWNER_</code>/<code>LOCK_EXP_TIME_</code> z kontrolą <code>REV_</code>.</p></aside>
"""),
],
quiz=[
("Proces: start → Service A (zapis do bazy domenowej przez JPA, ta sama DataSource) → Service B (wyjątek) → user task. Brak async. Klient wywołał start przez REST. Co zostanie w bazie?", ["Instancja procesu zatrzymana na Service B z incydentem", "Zapis z Service A, bez instancji procesu", "Nic – wszystko wycofane, klient dostaje błąd", "Instancja na user tasku"], 2, "Wszystko działo się w jednej transakcji (wspólny transaction manager). Wyjątek wycofuje zarówno instancję, jak i zapis JPA z A."),
("Service task wysyła maila (nieidempotentne), a następny krok często zawodzi. Gdzie postawić async, żeby retry nie wysłało maila ponownie?", ["asyncBefore na tasku z mailem", "asyncAfter na tasku z mailem", "asyncBefore na start event", "Nigdzie – retry nigdy nie powtarza"], 1, "asyncAfter zapisuje stan po zakończeniu aktywności. Retry kolejnego kroku zaczyna od tego punktu, nie wykonując ponownie wysyłki."),
("Co oznacza camunda:exclusive=\"true\" (domyślnie) na async continuation?", ["Job może wykonać tylko jeden węzeł klastra w historii", "Joby tej samej instancji procesu nie są wykonywane współbieżnie", "Job ma najwyższy priorytet", "Job nie ma retry"], 1, "Exclusive jobs tej samej instancji są wykonywane sekwencyjnie – to główny mechanizm unikania OLE między jobami jednej instancji."),
("Dwa external taski w równoległych gałęziach są kończone przez workery w tej samej milisekundzie, za nimi jest parallel join bez async. Co może się stać?", ["Nic, silnik zsynchronizuje gałęzie w pamięci", "Jedno z wywołań complete dostanie OptimisticLockingException i musi zostać ponowione", "Oba taski zostaną ukończone dwukrotnie", "Powstanie incydent"], 1, "Obie transakcje próbują zaktualizować execution rodzica przy joinie. Async na bramce przenosi join do joba (retry automatyczny), a complete kończy się na zapisie joba."),
("Która cecha C7 nie ma odpowiednika w C8?", ["Retry jobów", "Incydenty", "Atomowy zapis encji biznesowej i przesunięcia procesu w jednej transakcji bazy danych", "Timery"], 2, "W C7 delegat działa w transakcji silnika (wspólna DataSource). W C8 worker i broker to osobne systemy – potrzebna idempotencja lub outbox."),
("Metoda @Transactional łapie MismatchingMessageCorrelationException z runtimeService.correlateMessage i kontynuuje zapis encji. Co zobaczysz?", ["Encja zapisze się poprawnie", "UnexpectedRollbackException przy commit – transakcja była oznaczona jako rollback-only", "Deadlock", "Wyjątek zostanie zignorowany przez silnik"], 1, "Wyjątek z komendy silnika oznacza transakcję Springa jako rollback-only. Złapanie go nie cofa tego oznaczenia."),
],
mins=[5, 5, 4, 5, 5],
qmin=4,
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm06_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
M['mins'] = [n + _X['extra'](_X['PL'][i]) for i, n in enumerate(M['mins'])]
