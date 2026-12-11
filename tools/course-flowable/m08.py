import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm08_code.py'))
code = C['code']

M = dict(
n=8, t="Czas, zdarzenia i transakcje", short="Czas i transakcje", track="BPMN w Flowable",
intro="Timery, wiadomości i sygnały, błędy i kompensacja, a potem to, co dzieje się pod spodem: joby, async executor, granice transakcji, ponowienia i wyłączność. Logi i wyjątki w lekcjach pochodzą z testów na Flowable 8.0.0 z włączonym async executorem.",
lessons=[
("Timery", r"""
<p>Każdy timer w Flowable to wiersz w tabeli <code>ACT_RU_TIMER_JOB</code> z datą wykonania. Silnik nie trzyma w pamięci żadnego zegara: async executor co jakiś czas pyta bazę, które timery są już wymagalne, i wykonuje je. Dzięki temu timer przetrwa restart aplikacji, a w klastrze wykona go dokładnie jeden węzeł.</p>
<p>Definicja timera ma jedną z trzech postaci:</p>
<table>
<thead><tr><th>Element</th><th>Przykład</th><th>Znaczenie</th></tr></thead>
<tbody>
<tr><td><code>timeDate</code></td><td><code>2026-12-24T18:00:00</code></td><td>Konkretna chwila w formacie ISO 8601</td></tr>
<tr><td><code>timeDuration</code></td><td><code>PT2H</code>, <code>P3D</code></td><td>Czas od wejścia tokenu do zdarzenia</td></tr>
<tr><td><code>timeCycle</code></td><td><code>R2/PT1H</code> albo <code>0 0 2 * * ?</code></td><td>Powtarzanie: liczba powtórzeń i odstęp albo wyrażenie cron</td></tr>
</tbody>
</table>
<p>Każda z tych wartości może być wyrażeniem, na przykład <code>${approvalTimeout}</code>. To dobra praktyka, bo czasy oczekiwania lubią się zmieniać, a zmiana zmiennej nie wymaga nowej wersji procesu.</p>
<h4>Przypomnienie i eskalacja</h4>
<p>Najczęstszy wzorzec to zadanie użytkownika z dwoma timerami granicznymi. Timer nieprzerywający (<code>cancelActivity="false"</code>) wysyła przypomnienie, a zadanie zostaje. Timer przerywający kończy zadanie i kieruje token gdzie indziej:</p>
""" + code('xml', C['TIMER_XML']) + r"""
<p>W teście po starcie instancji powstały dwa timery, a przyspieszenie przypomnienia dało dokładnie to, czego się spodziewamy:</p>
""" + code('java', C['TIMER_TEST']) + r"""
<p>Po przypomnieniu zadanie „Approve” nadal czekało, a silnik od razu założył kolejny timer przypomnienia na następną godzinę, bo cykl <code>R2</code> pozwala na dwa powtórzenia. Przyspieszenie timera eskalacji zamknęło zadanie i jednocześnie usunęło wszystkie timery przypięte do niego: po eskalacji w instancji nie było już ani jednego timera, a zadanie przeszło do kierownika sprzedaży.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Timer startowy</b></div><p>Proces może też startować z timera, na przykład co noc. Wtedy timer należy do definicji procesu, a nie do instancji. Przy wdrożeniu nowej wersji silnik usuwa timer startowy poprzedniej wersji i zakłada nowy, więc nocne zadanie nie uruchomi się dwa razy.</p></aside>
""" + code('xml', C['START_TIMER']) + r"""
<p>Flowable przyjmuje w <code>timeCycle</code> wyrażenia cron w formacie z polem sekund na początku, takim jak w bibliotece Quartz. W teście wyrażenie <code>0 0 2 * * ?</code> dało timer na drugą w nocy następnego dnia, a pięciopolowe <code>0 2 * * *</code> znane z Linuksa zostało odrzucone przy wdrożeniu komunikatem <code>Failed to parse cron expression</code>. Po wdrożeniu drugiej wersji procesu został jeden timer, należący do nowej wersji.</p>
"""),
("Wiadomości i sygnały", r"""
<p>Wiadomość i sygnał to dwa sposoby, w jakie świat zewnętrzny może obudzić proces. Różnią się tym, do kogo trafiają:</p>
<table>
<thead><tr><th></th><th>Wiadomość</th><th>Sygnał</th></tr></thead>
<tbody>
<tr><td>Odbiorca</td><td>Jedno konkretne wykonanie</td><td>Wszystkie instancje, które w tej chwili czekają na sygnał</td></tr>
<tr><td>Wywołanie</td><td><code>messageEventReceived(nazwa, executionId)</code></td><td><code>signalEventReceived(nazwa)</code></td></tr>
<tr><td>Start procesu</td><td><code>startProcessInstanceByMessage</code></td><td>Zdarzenie startowe sygnału uruchamia nową instancję</td></tr>
<tr><td>Typowe użycie</td><td>Płatność dla zamówienia ORD-1</td><td>Aktualizacja cennika dla wszystkich otwartych zamówień</td></tr>
</tbody>
</table>
""" + code('xml', C['MSG_XML']) + r"""
<h4>Korelacja to Twoje zadanie</h4>
<p>Flowable open source nie ma metody, która sama znajdzie instancję po kluczu biznesowym i doręczy jej wiadomość. Najpierw trzeba znaleźć wykonanie, które ma subskrypcję na daną wiadomość, a potem doręczyć ją temu wykonaniu:</p>
""" + code('java', C['MSG_JAVA']) + r"""
<p>Subskrypcje widać w tabeli <code>ACT_RU_EVENT_SUBSCR</code> i w zapytaniu <code>createEventSubscriptionQuery()</code>. W teście instancja czekająca na płatność miała jedną subskrypcję: <code>message paymentReceived</code> na zdarzeniu <code>payment</code>.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Klucz biznesowy jest na instancji, a subskrypcja na wykonaniu podrzędnym</b></div><p>Pierwsza próba korelacji po kluczu biznesowym zwróciła w teście zero wyników. Zapytanie o wykonania domyślnie porównuje klucz tylko z wykonaniem instancji, a zdarzenie pośrednie czeka na wykonaniu podrzędnym. Działa wariant z drugim argumentem <code>true</code>, który obejmuje wykonania podrzędne:</p></aside>
""" + code('java', C['BK_QUERY']) + r"""
<h4>Nic nie czeka w kolejce</h4>
<p>Ani wiadomość, ani sygnał nie są nigdzie przechowywane. Jeśli w chwili wywołania nikt na nie nie czeka, przepadają albo kończą się wyjątkiem:</p>
""" + code('text', C['MSG_ERRORS']) + r"""
<p>Sygnał w ogóle nie zgłasza błędu. W teście druga instancja czekała jeszcze na płatność, więc sygnał <code>stockUpdated</code> wysłany w tym czasie jej nie dotyczył, a gdy później doszła do zdarzenia sygnału, czekała na kolejny. Jeśli zdarzenie może przyjść wcześniej, niż proces będzie na nie gotowy, potrzebne jest buforowanie po stronie aplikacji albo Event Registry z modułu 12.</p>
""" + code('java', C['SIGNAL']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>createMessageCorrelation</b></div><p>Camunda 7 ma <code>runtimeService.createMessageCorrelation(nazwa).processInstanceBusinessKey(...)</code>, które samo szuka odbiorcy. W Flowable ten krok trzeba napisać, ale w zamian Event Registry daje korelację opisaną w modelu, bez kodu w aplikacji.</p></aside>
"""),
("Błędy i kompensacja", r"""
<p>Moduł 6 pokazał <code>BpmnError</code> rzucony z kodu. Ten sam błąd biznesowy może też wynikać z samego modelu: podproces kończy się zdarzeniem końcowym błędu, a zdarzenie graniczne na podprocesie go łapie.</p>
""" + code('xml', C['ERROR_XML']) + r"""
<p>Atrybut <code>flowable:errorVariableName</code> zapisuje kod błędu w zmiennej. W teście instancja z <code>stock = 0</code> trafiła do zadania „Backorder”, a zmienna <code>errCode</code> miała wartość <code>NO_STOCK</code>.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Błąd bez obsługi przerywa wywołanie</b></div><p>Według specyfikacji BPMN nieobsłużony błąd powinien zakończyć proces. Flowable rzuca wtedy wyjątek do kodu, który wywołał silnik, a transakcja się wycofuje:</p></aside>
""" + code('java', C['UNCAUGHT']) + r"""
<p>Zwróć uwagę, że komunikat podaje identyfikator elementu <code>error</code> (<code>noStock</code>), a nie jego kod. Każde zdarzenie końcowe błędu powinno mieć więc pasujące zdarzenie graniczne albo podproces zdarzeniowy, który je złapie.</p>
<h4>Kompensacja</h4>
<p>Kompensacja cofa skutki kroków, które już się zakończyły, na przykład anuluje rezerwację hotelu, gdy nie udało się kupić biletu. Każdy krok, który da się cofnąć, dostaje zdarzenie graniczne kompensacji i zadanie oznaczone <code>isForCompensation="true"</code>, połączone asocjacją. Zdarzenie rzucające kompensację uruchamia wszystkie zarejestrowane procedury cofania:</p>
""" + code('xml', C['COMP_XML']) + r"""
<p>Każdy krok dopisywał swoją nazwę do zmiennej <code>log</code>. Po zakończeniu instancji miała ona wartość <code>bookHotel;bookFlight;cancelFlight;cancelHotel;</code>. Flowable wykonał procedury cofania w kolejności odwrotnej do kroków, tak jak opisuje to specyfikacja.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Te same zasady</b></div><p>Camunda 7 także rzuca wyjątek dla nieobsłużonego błędu i wykonuje kompensację w odwrotnej kolejności. Camunda 8 obsługuje nieobsłużony błąd inaczej, tworząc incydent, o czym więcej w module 20.</p></aside>
"""),
("Async i async executor", r"""
<p>Do tej pory proces wykonywał się na wątku, który go wywołał, aż do najbliższego punktu zapisu. Znacznik <code>flowable:async="true"</code> zmienia to: przed wejściem do elementu silnik zapisuje job w tabeli <code>ACT_RU_JOB</code>, kończy transakcję i oddaje sterowanie. Dalszą część wykonuje async executor na własnym wątku.</p>
""" + code('xml', C['ASYNC_XML']) + r"""
<p>W teście <code>startProcessInstanceByKey</code> wróciło po 19 milisekundach, a zmienna <code>prepared</code> była już zapisana. Usługa płatności wykonała się później, na wątku <code>task-1</code>.</p>
<h4>Cztery tabele jobów</h4>
<p>Job w każdej chwili leży w jednej z czterech tabel, a każda ma własne zapytanie w <code>ManagementService</code>:</p>
""" + code('java', C['JOB_TABLES']) + r"""
<p>Async executor ma dwa niezależne cykle. Pierwszy pobiera gotowe joby z <code>ACT_RU_JOB</code>, blokuje je na swój węzeł i oddaje wątkom z puli. Drugi co jakiś czas przenosi wymagalne timery z <code>ACT_RU_TIMER_JOB</code> do <code>ACT_RU_JOB</code>. Nowy job asynchroniczny nie czeka na pierwszy cykl: po zatwierdzeniu transakcji silnik od razu przekazuje go wykonawcy, więc w teście pierwsza próba nastąpiła natychmiast.</p>
<h4>Ustawienia w Spring Boot</h4>
""" + code('yaml', C['PROPS']) + r"""
<p>W aplikacji Spring Boot joby działają w puli wątków Springa: w teście wątki nazywały się <code>task-1</code>, <code>task-2</code> i tak dalej, czyli należały do wspólnego wykonawcy aplikacji. Jeśli ta sama pula obsługuje też metody <code>@Async</code> w Twoim kodzie, długie zadania procesu i reszta aplikacji będą o nią rywalizować. Własną pulę dla Flowable konfiguruje moduł 18.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Węzły bez executora</b></div><p><code>flowable.async-executor-activate: false</code> wyłącza wykonywanie jobów na danym węźle. Węzeł nadal tworzy joby, ale wykonają je inne węzły. Tak można oddzielić węzły obsługujące REST i interfejs od węzłów, które przetwarzają pracę w tle.</p></aside>
"""),
("Granice transakcji i ponowienia", r"""
<p>Granica transakcji wyznacza, ile pracy przepadnie przy błędzie. Silnik wycofuje wszystko od ostatniego punktu zapisu, a punkty zapisu powstają w trzech miejscach:</p>
<ol>
<li><strong>Na elementach, które czekają.</strong> Zadanie użytkownika, zdarzenie pośrednie timera, wiadomości i sygnału oraz zadanie odbierające kończą transakcję, bo proces i tak musi poczekać.</li>
<li><strong>Na elementach oznaczonych <code>flowable:async</code>.</strong> Transakcja kończy się przed elementem, a element wykonuje się w nowej transakcji jobu.</li>
<li><strong>Na końcu instancji.</strong> Gdy proces dojdzie do końca bez czekania, cała praca od ostatniego punktu zapisu trafia do bazy naraz.</li>
</ol>
<p>W module 6 błąd techniczny w pierwszej transakcji cofał start instancji. Tutaj przed usługą płatności jest znacznik async, więc ta sama sytuacja wygląda inaczej: instancja istnieje, zmienna <code>prepared</code> jest zapisana, a nieudana płatność to job, który czeka na ponowienie.</p>
<h4>Ponowienia</h4>
<p>Każdy job ma licznik <code>retries</code>, domyślnie 3. Przy każdym niepowodzeniu silnik zmniejsza licznik, zapisuje komunikat wyjątku i przenosi job do tabeli timerów z opóźnieniem. Gdy licznik dojdzie do zera, job trafia do <code>ACT_RU_DEADLETTER_JOB</code> i czeka na człowieka. Element <code>failedJobRetryTimeCycle</code> zmienia liczbę prób i odstęp. W naszym modelu <code>R2/PT1S</code> oznacza dwie próby w odstępie sekundy:</p>
""" + code('text', C['RETRY_LOG']) + r"""
<p>Druga próba nastąpiła jednak po dziewięciu sekundach, a nie po jednej. Nieudany job czeka jako timer, a async executor szuka wymagalnych timerów domyślnie co 10 sekund. Odstęp ponowienia jest więc w praktyce zaokrąglany w górę do najbliższego cyklu pobierania timerów.</p>
<h4>Martwe joby</h4>
""" + code('java', C['DEADLETTER']) + r"""
<p>Po usunięciu przyczyny i przeniesieniu jobu z powrotem do kolejki instancja zakończyła się w teście w ciągu sekundy, a zmienna <code>charged</code> miała wartość <code>true</code>. Flowable open source nie ma Cockpitu, więc listę martwych jobów i przycisk „ponów” trzeba udostępnić samemu, na przykład przez REST (<code>/management/deadletter-jobs</code>) albo własny ekran administracyjny.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Async przed każdym wywołaniem usługi</b></div><p>Prosta zasada sprawdza się w większości projektów: znacznik async przed każdym wywołaniem systemu zewnętrznego. Błąd usługi daje wtedy ponowienie w tle zamiast błędu na ekranie użytkownika, a przy wyczerpaniu prób powstaje martwy job, który widać w monitoringu. Koszt to dodatkowy wiersz w tabeli jobów i chwila opóźnienia na każdym takim kroku.</p></aside>
"""),
("Wyłączność i optimistic locking", r"""
<p>Joby asynchroniczne są domyślnie wyłączne (<code>flowable:exclusive="true"</code>). Async executor nie wykona naraz dwóch wyłącznych jobów tej samej instancji procesu. Brzmi to jak ograniczenie, ale chroni przed konfliktami przy zapisie. Sprawdźmy to na procesie z dwiema równoległymi gałęziami, w których każde zadanie trwa sekundę:</p>
""" + code('xml', C['EXCL_XML']) + r"""
<p>Przy jobach wyłącznych gałęzie wykonały się jedna po drugiej, a zadanie <code>b</code> czekało na kolejny cykl executora. Bez wyłączności obie gałęzie ruszyły w tej samej milisekundzie, ale przy bramce łączącej obie transakcje próbowały zmienić tę samą instancję i jedna z nich przegrała:</p>
<p>Silnik potraktował <code>FlowableOptimisticLockingException</code> jak każdy inny błąd jobu: wycofał transakcję przegranej gałęzi, zmniejszył licznik prób i powtórzył zadanie <code>qa</code> kilkanaście sekund później. Proces się zakończył, ale zadanie <code>qa</code> wykonało się dwa razy. Gdyby wywoływało płatność, klient zapłaciłby dwukrotnie.</p>
<table>
<thead><tr><th></th><th>Wyłączne (domyślnie)</th><th>Niewyłączne</th></tr></thead>
<tbody>
<tr><td>Równoległość w jednej instancji</td><td>Brak, gałęzie po kolei</td><td>Pełna</td></tr>
<tr><td>Konflikt przy złączeniu</td><td>Nie występuje</td><td>Optimistic locking i ponowienie całego kroku</td></tr>
<tr><td>Kiedy wybrać</td><td>Prawie zawsze</td><td>Kroki idempotentne, długie i niezależne, gdy liczy się czas</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Wyłączność działa w obrębie instancji</b></div><p>Różne instancje procesu wykonują się równolegle niezależnie od tego ustawienia. Wyłączność nie chroni więc przed dwoma instancjami, które zmieniają ten sam rekord w Twojej bazie. To trzeba rozwiązać po stronie aplikacji, na przykład wersjonowaniem rekordu.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Ten sam mechanizm</b></div><p>Camunda 7 ma te same znaczniki i ten sam domyślny wybór. W Camunda 8 problem znika, bo Zeebe przetwarza każdą instancję na jednej partycji jednym strumieniem rekordów, bez blokad w bazie.</p></aside>
"""),
],
quiz=[
("Gdzie Flowable przechowuje timer graniczny czekającego zadania?", ["W pamięci węzła", "W tabeli ACT_RU_TIMER_JOB", "W ACT_RU_TASK", "W pliku harmonogramu"], 1, "Timer to job z datą wykonania, dlatego przetrwa restart."),
("Co stało się w teście z timerami po wykonaniu timera przerywającego?", ["Zostały wszystkie", "Zostały usunięte razem z zadaniem", "Przeszły do nowego zadania", "Stały się martwymi jobami"], 1, "Po eskalacji instancja nie miała już ani jednego timera."),
("Jak w Flowable open source doręczyć wiadomość instancji o danym kluczu biznesowym?", ["createMessageCorrelation", "Znaleźć wykonanie z subskrypcją i wywołać messageEventReceived", "signalEventReceived z kluczem", "Wiadomość sama znajdzie instancję"], 1, "Korelację pisze aplikacja; klucz trzeba szukać z includeChildExecutions = true."),
("Co się stanie z sygnałem wysłanym, gdy żadna instancja na niego nie czeka?", ["Zostanie zapisany i doręczony później", "Przepadnie bez błędu", "Silnik rzuci wyjątek", "Utworzy nową instancję każdego procesu"], 1, "Sygnały i wiadomości nie są buforowane."),
("W jakiej kolejności Flowable wykonał w teście procedury kompensacji dla kroków bookHotel i bookFlight?", ["cancelHotel, cancelFlight", "cancelFlight, cancelHotel", "Równolegle, bez kolejności", "Tylko ostatnią"], 1, "Kompensacja idzie w odwrotnej kolejności do kroków."),
("Dlaczego druga próba jobu z R2/PT1S nastąpiła po około 10 sekundach?", ["Bo R2 oznacza 10 sekund", "Bo nieudany job czeka jako timer, a executor szuka timerów domyślnie co 10 sekund", "Bo baza H2 jest wolna", "Bo job był wyłączny"], 1, "Odstęp ponowienia jest zaokrąglany do cyklu pobierania timerów."),
("Co się stało w teście z gałęziami bez wyłączności przy bramce łączącej?", ["Nic, obie zakończyły się poprawnie za pierwszym razem", "FlowableOptimisticLockingException i ponowienie jednego kroku", "Instancja się zawiesiła", "Powstały dwie instancje"], 1, "Dlatego joby są domyślnie wyłączne."),
],
)
