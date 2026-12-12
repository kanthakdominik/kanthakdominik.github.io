import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm06_code.py'))
code = C['code']

M = dict(
n=6, t="Aktywności", short="Aktywności", track="Model programowania",
intro="Aktywności to miejsce, gdzie dzieje się prawdziwa praca i gdzie zdarzają się prawdziwe awarie. Ten moduł omawia cztery limity czasu, politykę ponowień, błędy nieponawialne, heartbeat z wznawianiem pracy, idempotencję, asynchroniczne zakończenie i aktywności lokalne. Każde zachowanie sprawdziliśmy na serwerze, łącznie z zabijaniem workera w trakcie aktywności.",
lessons=[
("Cztery limity czasu", r"""
<p>Serwer nie widzi, co robi worker. Wie tylko, kiedy zaplanował aktywność, kiedy worker ją pobrał i czy przyszedł wynik. Limity czasu to jedyny sposób, w jaki serwer może stwierdzić, że coś poszło nie tak: worker padł, sieć się rozłączyła albo zewnętrzny system zawiesił wywołanie.</p>
<table>
<thead><tr><th>Limit</th><th>Co mierzy</th><th>Po przekroczeniu</th></tr></thead>
<tbody>
<tr><td><code>startToCloseTimeout</code></td><td>Czas jednej próby, od pobrania przez workera do wyniku</td><td>Próba kończy się błędem i jest ponawiana</td></tr>
<tr><td><code>scheduleToCloseTimeout</code></td><td>Cały czas od zaplanowania do wyniku, ze wszystkimi próbami i przerwami</td><td>Aktywność kończy się błędem bez dalszych prób</td></tr>
<tr><td><code>scheduleToStartTimeout</code></td><td>Czas oczekiwania w kolejce, zanim jakiś worker pobierze zadanie</td><td>Aktywność kończy się błędem bez ponowień</td></tr>
<tr><td><code>heartbeatTimeout</code></td><td>Najdłuższy odstęp między dwoma heartbeatami w trakcie próby</td><td>Próba kończy się błędem i jest ponawiana</td></tr>
</tbody>
</table>
<p>Jak pokazał moduł 4, trzeba ustawić co najmniej <code>startToCloseTimeout</code> albo <code>scheduleToCloseTimeout</code>. W praktyce prawie zawsze ustawia się <code>startToCloseTimeout</code> nieco dłuższy niż najdłuższe rozsądne wykonanie, bo to on wykrywa martwego workera. Bez niego jedyną granicą byłby <code>scheduleToCloseTimeout</code>, a zawieszona próba trwałaby aż do niego.</p>
""" + code('java', C['OPTS']) + r"""
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Ogranicz próbę, a nie biznes</b></div><p><code>startToCloseTimeout</code> ustaw według technicznego czasu wywołania, na przykład 30 sekund dla wywołania API. Jeżeli proces biznesowy ma termin, na przykład płatność musi przejść w ciągu godziny, wyraź go przez <code>scheduleToCloseTimeout</code> albo timer w workflow, a nie przez długi limit pojedynczej próby.</p></aside>
<p><code>scheduleToStartTimeout</code> stosuje się rzadko. Przydaje się, gdy zadanie trafia na kolejkę konkretnej maszyny i po pewnym czasie lepiej je przekierować gdzie indziej (moduł 15). W zwykłej kolejce długie czekanie oznacza po prostu za mało workerów, a ponowienie nic by nie dało, bo trafiłoby do tej samej kolejki.</p>
"""),
("Ponowienia", r"""
<p>Każda aktywność ma politykę ponowień, nawet jeśli jej nie ustawisz. Domyślna ponawia bez końca, zaczynając od przerwy 1 sekundy i podwajając ją aż do 100 sekund. Dla naszego eksperymentu ustawiliśmy przerwę 2 sekundy, współczynnik 2 i najwyżej trzy próby, a aktywność <code>reserve</code> udaje bramkę płatniczą, która dwa razy odpowiada błędem 503:</p>
""" + code('java', C['FLAKY']) + code('text', C['RETRY_LOG']) + r"""
<table>
<thead><tr><th>Opcja</th><th>Domyślnie</th><th>Znaczenie</th></tr></thead>
<tbody>
<tr><td><code>initialInterval</code></td><td>1 s</td><td>Przerwa przed pierwszym ponowieniem</td></tr>
<tr><td><code>backoffCoefficient</code></td><td>2,0</td><td>Mnożnik przerwy przy każdej kolejnej próbie</td></tr>
<tr><td><code>maximumInterval</code></td><td>100 × initialInterval</td><td>Górna granica przerwy</td></tr>
<tr><td><code>maximumAttempts</code></td><td>0, czyli bez limitu</td><td>Łączna liczba prób, razem z pierwszą</td></tr>
<tr><td><code>doNotRetry</code></td><td>pusta lista</td><td>Typy błędów, których nie ponawiać</td></tr>
</tbody>
</table>
<p>Ponowienia aktywności obsługuje serwer, a nie kod workflow. Workflow nie wie, że coś się nie udało, dopóki nie skończą się próby. W trakcie oczekiwania stan aktywności widać w opisie wykonania, łącznie z numerem próby, czasem następnej i ostatnim błędem:</p>
""" + code('text', C['PENDING']) + r"""
<p>Co ciekawe, nieudane próby nie trafiają do historii. Między zaplanowaniem o 12:53:23 a startem o 12:53:29 minęło 6 sekund, czyli przerwy 2 i 4 sekundy, ale historia zawiera tylko jedno zdarzenie startu, za to z numerem próby i ostatnim błędem:</p>
""" + code('text', C['RETRY_HIST']) + r"""
<p>Dzięki temu aktywność ponawiana przez tydzień co kilka minut nie rozdmuchuje historii tysiącami zdarzeń. Ceną jest to, że po zakończeniu w historii nie ma pełnej listy błędów; jeżeli są potrzebne, trzeba je logować w samej aktywności.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Ponowienia zamiast incydentu</b></div><p>W Camundzie 7 job domyślnie próbuje trzy razy, a potem tworzy incydent, który ktoś musi ręcznie rozwiązać. W Temporalu domyślnie nie ma limitu prób, więc odpowiednikiem incydentu jest aktywność, która od godziny wisi w stanie oczekiwania na kolejną próbę z widocznym <code>LastFailure</code>. Po naprawie zewnętrznego systemu następna próba po prostu się udaje, bez żadnej akcji operatora.</p></aside>
"""),
("Błędy nieponawialne", r"""
<p>Nie każdy błąd ma sens ponawiać. Odrzucona karta, nieistniejący klient albo błędne dane nie naprawią się same po kilku sekundach. Takie błędy oznacza się jako nieponawialne na jeden z dwóch sposobów:</p>
""" + code('java', C['NONRETRY']) + r"""
<p>Typ błędu to drugi argument <code>ApplicationFailure</code>, a dla zwykłych wyjątków Javy pełna nazwa klasy. Po stronie workflow każdy ostateczny błąd aktywności przychodzi jako <code>ActivityFailure</code>, a właściwa przyczyna jest w <code>getCause()</code>:</p>
""" + code('java', C['CATCH']) + code('text', C['CATCH_OUT']) + r"""
<p>Wynik pokazuje dwie drogi do tego samego wyjątku w workflow. Aktywność <code>charge</code> wykonała się raz, bo błąd był nieponawialny, a historia zapisała <code>RETRY_STATE_NON_RETRYABLE_FAILURE</code>. Aktywność <code>refundLegacy</code> wykorzystała wszystkie trzy próby i skończyła się stanem <code>RETRY_STATE_MAXIMUM_ATTEMPTS_REACHED</code>. Pole <code>retryState</code> mówi workflow, dlaczego aktywność się poddała.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Złapany błąd aktywności nie kończy workflow</b></div><p>Jeśli workflow złapie <code>ActivityFailure</code>, sam decyduje, co dalej: może skompensować wcześniejsze kroki, spróbować innej drogi albo rzucić błąd dalej. Niezłapany <code>ActivityFailure</code> kończy workflow stanem <em>Failed</em>. Moduł 10 omawia wzorce obsługi błędów, w tym sagę.</p></aside>
"""),
("Heartbeat i wznawianie pracy", r"""
<p>Długa aktywność, na przykład import tysięcy wierszy, ma problem z limitem <code>startToCloseTimeout</code>. Jeśli ustawisz go na godzinę, martwy worker zostanie wykryty dopiero po godzinie. Heartbeat rozwiązuje ten problem: aktywność co jakiś czas zgłasza, że żyje, a serwer kończy próbę, gdy zgłoszenia przestają przychodzić dłużej niż <code>heartbeatTimeout</code>. Do heartbeatu można dołączyć szczegóły, które następna próba odczyta i dzięki którym będzie mogła kontynuować zamiast zaczynać od zera.</p>
""" + code('java', C['HB']) + r"""
<p>Eksperyment: import dziesięciu wierszy po sekundzie na wiersz, worker zabity po około trzech sekundach, potem drugi worker.</p>
""" + code('text', C['HB_RUN']) + r"""
<ol>
<li>Pierwszy worker zaimportował wiersze 1, 2 i 3, wysyłając heartbeat po każdym z nich, po czym zginął.</li>
<li>Po 3 sekundach bez heartbeatu serwer zakończył próbę błędem <code>TIMEOUT_TYPE_HEARTBEAT</code> i zaplanował drugą. Ostatnie zapisane szczegóły to <code>[1]</code>, a nie <code>[3]</code>.</li>
<li>Drugi worker odczytał 1 i zaczął od wiersza 2. Wiersze 2 i 3 zostały więc zaimportowane dwukrotnie.</li>
</ol>
<p>Dlaczego serwer znał tylko wiersz 1? SDK nie wysyła każdego wywołania <code>heartbeat</code> od razu. Pierwsze wysyła natychmiast, a kolejne zbiera i wysyła najwyżej co pewien czas, wyliczany z <code>heartbeatTimeout</code> (granice ustawia się opcjami workera <code>setDefaultHeartbeatThrottleInterval</code> i <code>setMaxHeartbeatThrottleInterval</code>). Wiersze 2 i 3 czekały w buforze, gdy proces zginął.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Szczegóły heartbeatu to podpowiedź, a nie dokładny stan</b></div><p>Następna próba dostaje ostatnie szczegóły, które dotarły do serwera, a nie ostatnie wysłane z kodu. Praca po tym punkcie może się powtórzyć, więc każdy krok musi być idempotentny, czyli dawać ten sam efekt przy powtórzeniu. Heartbeat skraca powtórkę, ale jej nie eliminuje.</p></aside>
<p>Heartbeat ma też drugą funkcję: jest kanałem, którym worker dowiaduje się o anulowaniu aktywności. Gdy workflow anuluje aktywność, najbliższe wywołanie <code>heartbeat</code> rzuca <code>ActivityCanceledException</code>. Aktywność bez heartbeatu nie dowie się o anulowaniu i będzie pracować do końca.</p>
"""),
("Idempotencja", r"""
<p>Temporal gwarantuje, że aktywność zakończy się sukcesem co najwyżej raz z punktu widzenia workflow, ale nie że jej kod wykona się tylko raz. Worker może wykonać wywołanie do bramki płatniczej i zginąć przed wysłaniem wyniku na serwer. Serwer po limicie czasu ponowi próbę, a bramka dostanie drugie żądanie. To jest semantyka „co najmniej raz” i dotyczy wszystkich systemów tego rodzaju, także silników BPMN.</p>
<p>Rozwiązaniem jest klucz idempotencji, który zewnętrzny system rozpozna przy powtórzeniu. Dobrym kluczem jest para identyfikatora workflow i identyfikatora aktywności, bo jest stała dla wszystkich prób tej samej aktywności. Widać to w logu z lekcji 2:</p>
""" + code('text', C['RETRY_LOG']) + r"""
<table>
<thead><tr><th>Wartość z <code>ActivityInfo</code></th><th>Stała między próbami?</th><th>Użycie</th></tr></thead>
<tbody>
<tr><td><code>getWorkflowId()</code> + <code>getActivityId()</code></td><td>Tak</td><td>Klucz idempotencji dla zewnętrznych API (nagłówek <code>Idempotency-Key</code>, unikalny klucz w bazie)</td></tr>
<tr><td><code>getAttempt()</code></td><td>Nie, rośnie z każdą próbą</td><td>Logowanie, inna strategia przy kolejnych próbach</td></tr>
<tr><td><code>getTaskToken()</code></td><td>Nie, ale wskazuje konkretną aktywność</td><td>Asynchroniczne zakończenie (lekcja 6)</td></tr>
</tbody>
</table>
<p>Gdy zewnętrzny system nie obsługuje kluczy idempotencji, aktywność może sama sprawdzić, czy operacja już się odbyła, na przykład wyszukując płatność po numerze zamówienia przed utworzeniem nowej. Przydaje się też dzielenie pracy na mniejsze aktywności: im mniejszy krok, tym mniej trzeba powtarzać.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Każda aktywność z efektem ubocznym musi znieść powtórzenie</b></div><p>Zakładaj, że każda aktywność wykona się więcej niż raz, i projektuj ją tak, by drugie wykonanie nie zrobiło szkody. To nie jest rzadki przypadek brzegowy, tylko zwykła codzienność przy wdrożeniach i restartach workerów.</p></aside>
"""),
("Asynchroniczne zakończenie", r"""
<p>Czasem wynik aktywności nie powstaje w workerze, tylko gdzie indziej: w innym systemie, który odpowie wywołaniem zwrotnym, albo u człowieka, który zatwierdzi wniosek. Aktywność może wtedy zakończyć metodę bez zakończenia samej aktywności, a wynik dostarczyć później ktoś inny.</p>
""" + code('java', C['ASYNC']) + code('text', C['ASYNC_RUN']) + r"""
<p>Po powrocie z metody aktywność dalej ma stan <em>Started</em>. Token zadania, 149 bajtów w naszym przypadku, jednoznacznie wskazuje tę aktywność i wystarcza, żeby ją zakończyć z dowolnego procesu, który ma połączenie z serwerem. Zamiast tokenu można użyć pary identyfikatora workflow i identyfikatora aktywności, co pokazuje wywołanie z CLI.</p>
<table>
<thead><tr><th>Do czego</th><th>Asynchroniczne zakończenie</th><th>Sygnał do workflow (moduł 7)</th></tr></thead>
<tbody>
<tr><td>Kto czeka</td><td>Aktywność z limitem czasu i ponowieniami</td><td>Kod workflow, na przykład <code>Workflow.await</code></td></tr>
<tr><td>Limit czasu</td><td><code>startToCloseTimeout</code> aktywności, opcjonalnie heartbeat</td><td>Dowolny timer w workflow</td></tr>
<tr><td>Typowy przypadek</td><td>Integracja z systemem, który odpowiada callbackiem</td><td>Decyzja człowieka, zdarzenie biznesowe, wiele możliwych odpowiedzi</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Limit czasu wciąż obowiązuje</b></div><p>Aktywność czekająca na zakończenie z zewnątrz podlega <code>startToCloseTimeout</code>. W przykładzie ustawiliśmy 3 dni. Jeśli nikt jej nie zakończy w tym czasie, próba skończy się błędem, a ponowienie wywoła metodę jeszcze raz i wygeneruje nowy token, więc stary przestanie działać. Do zadań dla ludzi zwykle lepiej pasuje sygnał.</p></aside>
"""),
("Aktywności lokalne", r"""
<p>Każda zwykła aktywność to trzy zdarzenia w historii i co najmniej dwie podróże do serwera: zadanie trafia do kolejki, worker je pobiera, wynik wraca. Dla bardzo krótkich operacji, na przykład odczytu ceny z lokalnej pamięci podręcznej, ten narzut jest większy niż sama praca. Aktywność lokalna wykonuje się w tym samym workerze co workflow, bez kolejki, a jej wynik trafia do historii jako jeden znacznik.</p>
""" + code('java', C['LOCAL']) + code('text', C['LOCAL_HIST']) + r"""
<p>Cały workflow zmieścił się w sześciu zdarzeniach, a wynik aktywności zapisał się w zdarzeniu <code>MarkerRecorded</code> o nazwie <code>LocalActivity</code>, razem z argumentami i typem. Przy odtwarzaniu worker czyta wynik ze znacznika i nie wykonuje aktywności ponownie.</p>
<table>
<thead><tr><th></th><th>Zwykła aktywność</th><th>Aktywność lokalna</th></tr></thead>
<tbody>
<tr><td>Gdzie się wykonuje</td><td>Na dowolnym workerze nasłuchującym na kolejce aktywności</td><td>W tym samym procesie co zadanie workflow</td></tr>
<tr><td>Historia</td><td>Trzy zdarzenia</td><td>Jeden znacznik</td></tr>
<tr><td>Heartbeat, asynchroniczne zakończenie, routing na inne kolejki</td><td>Tak</td><td>Nie</td></tr>
<tr><td>Rozsądny czas wykonania</td><td>Dowolny</td><td>Sekundy, łącznie z ponowieniami</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Aktywność lokalna to optymalizacja, a nie domyślny wybór</b></div><p>Aktywność lokalna trzyma otwarte zadanie workflow, dopóki się nie skończy, a jej wynik trafia na serwer dopiero razem z wynikiem zadania. Jeśli worker zginie w trakcie, cała praca od początku zadania się powtórzy. Używaj jej tylko do krótkich, tanich i idempotentnych operacji, a gdy masz wątpliwości, wybierz zwykłą aktywność.</p></aside>
"""),
],
quiz=[
("Który limit czasu wykrywa martwego workera w trakcie jednej próby?", ["scheduleToStartTimeout", "startToCloseTimeout (albo heartbeatTimeout)", "Żaden", "workflowRunTimeout"], 1, "Dlatego startToCloseTimeout ustawia się prawie zawsze."),
("Jaka jest domyślna liczba prób aktywności?", ["3", "Bez limitu", "1", "10"], 1, "maximumAttempts = 0 oznacza ponawianie bez końca."),
("Ile zdarzeń ActivityTaskStarted zapisała historia dla aktywności, która udała się za trzecim razem?", ["Trzy", "Jedno, z attempt=3 i ostatnim błędem", "Zero", "Sześć"], 1, "Nieudane próby nie trafiają do historii."),
("Jak oznaczyć błąd jako nieponawialny bez zmiany kodu aktywności?", ["Nie da się", "Wpisać jego typ w RetryOptions.setDoNotRetry po stronie workflow", "Ustawić scheduleToStartTimeout", "Złapać go w workerze"], 1, "Druga droga to ApplicationFailure.newNonRetryableFailure w aktywności."),
("Jaki wyjątek dostaje workflow, gdy aktywność ostatecznie się nie powiedzie?", ["ApplicationFailure", "ActivityFailure z przyczyną w getCause()", "RuntimeException", "TimeoutException"], 1, "Pole retryState mówi, dlaczego aktywność się poddała."),
("Dlaczego druga próba importu zaczęła od wiersza 2, a nie 4?", ["Błąd SDK", "Do serwera dotarł tylko pierwszy heartbeat, bo SDK zbiera kolejne i wysyła je co pewien czas", "Heartbeat działa tylko co drugi wiersz", "Worker zapisał zły numer"], 1, "Dlatego praca po ostatnim punkcie musi być idempotentna."),
("Co jest dobrym kluczem idempotencji aktywności?", ["Numer próby", "Identyfikator workflow i identyfikator aktywności", "Bieżący czas", "Losowy UUID w aktywności"], 1, "Są stałe dla wszystkich prób tej samej aktywności."),
("Co robi ctx.doNotCompleteOnReturn()?", ["Anuluje aktywność", "Sprawia, że powrót z metody nie kończy aktywności, a wynik dostarcza później ktoś inny", "Wyłącza ponowienia", "Zamienia aktywność na lokalną"], 1, "Wynik przychodzi przez ActivityCompletionClient albo CLI."),
("Jak w historii wygląda wynik aktywności lokalnej?", ["Trzy zdarzenia jak zwykle", "Jedno zdarzenie MarkerRecorded", "Nie jest zapisywany", "Osobny workflow"], 1, "Przy odtwarzaniu worker czyta wynik ze znacznika."),
],
)
