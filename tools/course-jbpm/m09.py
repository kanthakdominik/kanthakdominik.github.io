import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm09_code.py'))
code = C['code']

M = dict(
n=9, t="Błędy i kompensacja", short="Błędy i kompensacja", track="Modelowanie i wykonanie",
intro="Ten moduł dzieli błędy na dwie grupy. Błędy przewidziane w modelu, czyli zdarzenia błędu BPMN, wyjątki Javy zamienione na błędy i kompensacja, działają w Apache KIE 10.2 dokładnie i przewidywalnie. Błędy, których model nie obsługuje, zachowują się różnie w zależności od tego, gdzie wystąpiły i jaką trwałość ma usługa. Narzędzia naprawcze z API zarządzania okazały się przy nich zawodne. Wszystko sprawdziliśmy na procesie rezerwacji podróży z płatnością, która potrafi się nie udać na dwa sposoby.",
lessons=[
("Błąd biznesowy w modelu", r"""
<p>Najprostszy błąd to taki, który proces zgłasza sam, bo dane nie spełniają reguły. Proces <code>verify</code> sprawdza kwotę w podprocesie osadzonym. Gdy kwota jest niepoprawna, podproces kończy się zdarzeniem końcowym błędu z kodem <code>INVALID</code>. Zdarzenie brzegowe na podprocesie łapie ten kod:</p>
""" + code('xml', C['VERIFY_XML']) + r"""
""" + code('text', C['VERIFY_RUN']) + r"""
<ol>
<li><strong>Błąd łączy się przez <code>errorRef</code>.</strong> Zdarzenie końcowe i brzegowe wskazują ten sam element <code>bpmn2:error</code>, a o dopasowaniu decyduje jego <code>errorCode</code>.</li>
<li><strong>Zdarzenie końcowe błędu przerywa podproces.</strong> Ścieżka normalna za podprocesem się nie wykonała, proces poszedł gałęzią „Reject”.</li>
<li><strong>To zwykła ścieżka procesu.</strong> Odpowiedź przyszła z kodem 201, instancja zakończyła się poprawnie, a o błędzie mówi tylko wynik.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>BpmnError bez klasy wyjątku</b></div><p>W Camundzie ten sam efekt daje zdarzenie końcowe błędu albo <code>BpmnError</code> rzucony z delegata lub job workera. Semantyka zdarzeń błędu BPMN jest w obu silnikach taka sama, różni się tylko sposób zgłaszania błędu z kodu, który pokazujemy w następnej lekcji.</p></aside>
"""),
("Wyjątek Javy jako błąd BPMN", r"""
<p>Proces <code>trip</code> rezerwuje hotel i lot, a potem obciąża kartę przez bean Javy. Bean ma dwa sposoby, żeby się nie udać:</p>
""" + code('java', C['PAYMENTS']) + r"""
<p>Odrzucona karta to sytuacja biznesowa, na którą proces ma odpowiedź. W Apache KIE nie trzeba do tego specjalnej klasy wyjątku: wystarczy, że <code>errorCode</code> zdarzenia błędu jest pełną nazwą klasy rzucanego wyjątku:</p>
""" + code('xml', C['EXC_XML']) + r"""
<p>Dla kwoty 2000 zdarzenie brzegowe złapało wyjątek, a proces poszedł ścieżką odrzucenia, którą opisujemy w następnej lekcji. W logu zostaje przy tym ślad złapanego wyjątku, na poziomie INFO, z pełnym stosem wywołań:</p>
""" + code('text', C['EXC_LOG']) + r"""
<table>
<thead><tr><th>Wyjątek z beana</th><th>Jest zdarzenie z pasującym <code>errorCode</code></th><th>Wynik</th></tr></thead>
<tbody>
<tr><td><code>IllegalStateException</code></td><td>Tak</td><td>Ścieżka z modelu, 201</td></tr>
<tr><td><code>RuntimeException</code></td><td>Nie</td><td>Błąd techniczny, lekcje 4 i 5</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Własna klasa wyjątku na każdy błąd biznesowy</b></div><p>Skoro dopasowanie idzie po nazwie klasy, wyjątki biznesowe powinny mieć własne klasy, na przykład <code>CardDeclinedException</code>. Ogólne <code>IllegalStateException</code> rzuca też wiele bibliotek, więc zdarzenie błędu złapałoby przypadkiem także usterki techniczne.</p></aside>
"""),
("Kompensacja i saga", r"""
<p>Gdy płatność się nie uda, hotel i lot są już zarezerwowane. Trzeba je odwołać, i to jest zadanie kompensacji. Każde zadanie, które da się cofnąć, dostaje zdarzenie brzegowe kompensacji połączone asocjacją z zadaniem cofającym:</p>
""" + code('xml', C['COMP_XML']) + r"""
""" + code('text', C['COMP_RUN']) + r"""
<ol>
<li><strong>Zadanie kompensujące nie leży na żadnej ścieżce.</strong> Atrybut <code>isForCompensation="true"</code> sprawia, że wykonuje się tylko na żądanie kompensacji.</li>
<li><strong>Kompensowane są tylko zakończone zadania.</strong> Przy udanej płatności żadne zadanie cofające się nie wykonało.</li>
<li><strong>Kolejność jest odwrotna.</strong> Najpierw odwołano lot, potem hotel, tak jak przy wycofywaniu kroków sagi.</li>
<li><strong>Zdarzenie rzucające bez <code>activityRef</code> kompensuje wszystko.</strong> Gdyby trzeba było cofnąć tylko jedno zadanie, wskazuje się je atrybutem <code>activityRef</code>.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Ta sama saga, bez zmian w modelu</b></div><p>Kompensacja działa jak w Camundzie 7 i 8 oraz we Flowable, więc model sagi przenosi się między silnikami bez przeróbek logiki. Trzeba tylko przepisać wywołania: skrypty Javy w jBPM, delegaty w Camundzie 7, job workery w Camundzie 8.</p></aside>
"""),
("Nieobsłużony wyjątek przy starcie", r"""
<p>Kwota 13 przy wyłączonej bramce płatności daje <code>RuntimeException</code>, którego nie łapie żadne zdarzenie w modelu. Hotel i lot zostały zarezerwowane w tym samym żądaniu, a potem płatność padła:</p>
""" + code('text', C['START_ERR']) + r"""
<p>Ta seria wywołań pokazuje trzy problemy naraz.</p>
<table>
<thead><tr><th>Krok</th><th>Co się stało</th><th>Dlaczego to ważne</th></tr></thead>
<tbody>
<tr><td>Odczyt błędu</td><td>API zarządzania podaje węzeł <code>start</code>, choć odpowiedź startu wskazywała <code>charge</code></td><td>Błąd zapisano na węźle, od którego zaczęła się transakcja</td></tr>
<tr><td><code>retrigger</code></td><td>400: węzeł startowy nie przyjmuje wejścia</td><td>Instancji, która padła w żądaniu startu, nie da się ponowić</td></tr>
<tr><td><code>skip</code></td><td>Proces ruszył od nowa od startu: drugi raz hotel, drugi raz lot, potem płatność</td><td>Podwójne rezerwacje u dostawców, gdyby to były prawdziwe wywołania</td></tr>
</tbody>
</table>
<p>Z dodatkiem trwałości to samo żądanie kończy się inaczej:</p>
""" + code('text', C['START_ERR_DB']) + r"""
<p>Transakcja startu została wycofana i instancji w ogóle nie ma. Zostały za to skutki uboczne, które zdążyły się wykonać: w naszym przykładzie tylko wypisy na konsolę, w prawdziwym systemie rezerwacje u zewnętrznych dostawców, o których proces już nic nie wie.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Bez punktu oczekiwania wszystko dzieje się w jednej transakcji</b></div><p>Od startu do pierwszego punktu oczekiwania proces wykonuje się w żądaniu HTTP klienta. Wyjątek w tym odcinku albo zostawia instancję, której nie da się naprawić, albo cofa ją całą. Kroki z efektami zewnętrznymi warto oddzielić od startu punktem oczekiwania lub zadaniem asynchronicznym, a ich błędy łapać zdarzeniami w modelu.</p></aside>
"""),
("Błąd po punkcie oczekiwania", r"""
<p>Proces <code>pay</code> przygotowuje płatność, czeka sekundę na timerze i dopiero wtedy obciąża kartę. Błąd wystąpi więc w wątku planisty, a nie w żądaniu klienta. Zaczynamy od usługi bez trwałości:</p>
""" + code('text', C['ASYNC_MEM']) + r"""
<p>Instancja nie jest w stanie błędu, choć w logu jest błąd, a węzeł płatności wisi jako aktywny. Ponowienie tego jednego węzła przez <code>POST .../nodeInstances/{id}</code> zadziałało: płatność przeszła i proces się zakończył. Z trwałością i planistą z modułu 8 obraz jest inny:</p>
""" + code('text', C['ASYNC_JOBS']) + r"""
<table>
<thead><tr><th>Konfiguracja</th><th>Stan po błędzie</th><th>Naprawa przez API zarządzania</th></tr></thead>
<tbody>
<tr><td>W pamięci</td><td>Nie w stanie błędu, węzeł aktywny</td><td>Ponowienie węzła działa</td></tr>
<tr><td><code>persistence-jdbc</code> bez planisty</td><td>Stan cofnięty do timera, timer zniknął</td><td>Brak: instancja wisi bez błędu</td></tr>
<tr><td><code>persistence-jdbc</code> + <code>embedded-jobs-jpa</code></td><td>Jedno ponowienie zadania czasowego, potem błąd na węźle timera</td><td><code>retrigger</code> kończy się wyjątkiem w silniku</td></tr>
</tbody>
</table>
<p>Uruchomienie samego węzła płatności przez <code>POST .../nodes/charge</code> wywołało bean, ale instancja i tak została w stanie błędu. W wersji 10.2 narzędzia naprawcze nie są czymś, na czym można oprzeć obsługę błędów.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Obsługuj błędy w modelu i w kodzie, nie w konsoli</b></div><p>Błędy biznesowe łap zdarzeniami błędu, a przejściowe usterki techniczne ponawiaj w kodzie wywołania, na przykład adnotacją <code>@Retry</code> z MicroProfile Fault Tolerance na metodzie klienta. Gdy proces ma czekać na naprawę przez człowieka, zamodeluj to: zdarzenie błędu prowadzące do zadania użytkownika „sprawdź płatność” jest pewniejsze niż ponawianie instancji przez API.</p></aside>
"""),
],
quiz=[
("Jak zdarzenie brzegowe łapie zdarzenie końcowe błędu z podprocesu?", ["Po nazwie zadania", "Oba wskazują ten sam bpmn2:error, decyduje errorCode", "Po kolejności w XML", "Nie da się tego zrobić"], 1, "Kod INVALID poprowadził proces gałęzią Reject."),
("Jak złapać w modelu wyjątek rzucony przez bean Javy?", ["Nie da się", "errorCode zdarzenia błędu to pełna nazwa klasy wyjątku", "Trzeba rzucić BpmnError", "Przez Data Index"], 1, "java.lang.IllegalStateException trafiło na ścieżkę odrzucenia."),
("W jakiej kolejności wykonała się kompensacja hotelu i lotu?", ["Hotel, potem lot", "Lot, potem hotel", "Równocześnie", "Tylko lot"], 1, "Odwrotnie do kolejności wykonania."),
("Co dał retrigger instancji, która padła w żądaniu startu?", ["Ponowił płatność", "400: StartNode does not accept incoming connections", "Zakończył instancję", "404"], 1, "Błąd zapisano na węźle startowym."),
("Co zrobił skip na takiej instancji?", ["Pominął płatność", "Uruchomił proces od nowa od startu, rezerwując drugi raz", "Nic", "Usunął instancję"], 1, "W logu dwa razy pojawiły się hotel i lot."),
("Co się stało z instancją po błędzie w żądaniu startu przy persistence-jdbc?", ["Została w stanie błędu", "Transakcję wycofano, instancji nie ma", "Ponowiła się", "Przeszła do Data Index"], 1, "Skutki uboczne zostały, instancja nie."),
("Co zadziałało przy błędzie po timerze w usłudze bez trwałości?", ["retrigger", "Ponowienie węzła przez POST .../nodeInstances/{id}", "skip", "Restart usługi"], 1, "Instancja nie była w stanie błędu, ale węzeł dało się ponowić."),
],
)
