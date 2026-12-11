import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm06_code.py'))
code = C['code']

M = dict(
n=6, t="Kod Java w procesie", short="Kod Java w procesie", track="BPMN w Flowable",
intro="Delegaty, błędy biznesowe i techniczne, delegaty z wywołaniem na osobnym wątku, listenery wykonania i zadań oraz globalne listenery zdarzeń silnika. Kolejność wywołań pokazana w lekcjach pochodzi z testu uruchomionego na Flowable 8.0.0.",
lessons=[
("Delegat i dwa rodzaje błędów", r"""
<p>Moduł 4 pokazał, jak wskazać delegata w modelu. Tutaj zajmiemy się tym, co dzieje się, gdy kod delegata się nie powiedzie, bo od tego zależy, jak proces zachowa się w prawdziwym życiu. Delegat może zakończyć się na trzy sposoby i każdy ma inne skutki:</p>
<ol>
<li><strong>Normalnie.</strong> Zmienne zapisane w delegacie zostają, a token przechodzi dalej.</li>
<li><strong>Wyjątkiem <code>BpmnError</code>.</strong> To sygnał, że zaszło coś przewidzianego w procesie, na przykład klient ma zbyt niską ocenę. Silnik szuka zdarzenia granicznego albo podprocesu zdarzeniowego z pasującym kodem błędu i kieruje token tam.</li>
<li><strong>Dowolnym innym wyjątkiem.</strong> To awaria techniczna. Silnik wycofuje całą bieżącą transakcję, a wyjątek trafia do kodu, który ją rozpoczął.</li>
</ol>
""" + code('java', C['VALIDATE']) + code('xml', C['VALIDATE_XML']) + r"""
<p>W teście instancja z niską oceną zakończyła się na zdarzeniu <code>rejected</code>, czyli błąd biznesowy został obsłużony przez model. Instancja, w której delegat rzucił <code>IllegalStateException</code>, nie powstała wcale: liczba instancji w historii była przed i po próbie taka sama, a wywołanie <code>startProcessInstanceByKey</code> zakończyło się tym samym wyjątkiem. Silnik wycofał wszystko od początku transakcji, łącznie ze startem procesu.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Gdzie kończy się transakcja</b></div><p>Wycofanie obejmuje wszystko od ostatniego punktu zapisu. Jeśli przed delegatem nie ma zadania użytkownika, timera ani znacznika asynchroniczności, punkt zapisu jest dopiero w kodzie, który wywołał silnik, i błąd cofa cały start instancji. Moduł 8 pokazuje, jak ustawić granice transakcji tak, żeby błąd techniczny dawał ponowienie zamiast utraty instancji.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>To samo rozróżnienie</b></div><p>Camunda 7 zachowuje się tak samo: <code>BpmnError</code> trafia do obsługi w modelu, a inny wyjątek wycofuje transakcję. Różni się tylko pakiet klasy (<code>org.flowable.engine.delegate.BpmnError</code>).</p></aside>
"""),
("Wywołanie na osobnym wątku", r"""
<p>Zwykły delegat wykonuje się na wątku silnika i blokuje go na czas całego wywołania. Jeśli proces ma w równoległych gałęziach trzy wywołania usług po sekundzie każde, zwykłe delegaty wykonają je jedno po drugim, w sumie przez trzy sekundy. Flowable ma na to osobny rodzaj delegata, <code>FlowableFutureJavaDelegate</code>, który dzieli pracę na trzy etapy:</p>
""" + code('java', C['FUTURE']) + r"""
<p>Podział na etapy jest celowy. Metody <code>prepareExecutionData</code> i <code>afterExecution</code> działają na wątku silnika i mogą czytać i zapisywać zmienne. Metoda <code>execute</code> dostaje tylko przygotowane dane i działa na wątku z puli silnika; w teście log pokazał <code>prepare on main</code>, <code>execute on flowable-async-task-invoker-1</code> i <code>after on main</code>. Dzięki temu wolne wywołania z równoległych gałęzi mogą biec jednocześnie, a silnik zbiera ich wyniki przed zakończeniem transakcji.</p>
<p>Taki delegat nie zmienia granic transakcji: silnik nadal czeka na wynik, zanim zapisze stan, a błąd w <code>execute</code> wycofuje transakcję tak samo jak w zwykłym delegacie. Zysk jest więc w czasie przy wielu równoległych wywołaniach, a nie w odporności na awarie.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Metoda execute nie widzi silnika</b></div><p>Nie przekazuj do <code>execute</code> obiektu <code>DelegateExecution</code> i nie wołaj z niej serwisów silnika. Działa na innym wątku, poza kontekstem polecenia silnika, więc takie wywołanie albo się nie uda, albo zadziała w innej transakcji niż reszta. Wszystko, czego potrzebuje, przygotuj w <code>prepareExecutionData</code>.</p></aside>
"""),
("Listenery wykonania", r"""
<p>Listener wykonania to kod, który silnik wywołuje przy określonym zdarzeniu w życiu elementu, bez dodawania do modelu nowego kroku. Przydaje się do rzeczy, które nie są częścią logiki biznesowej, ale muszą się wydarzyć: audytu, metryk, ustawienia zmiennej technicznej.</p>
<table>
<thead><tr><th>Zdarzenie</th><th>Gdzie można je podpiąć</th><th>Kiedy następuje</th></tr></thead>
<tbody>
<tr><td><code>start</code></td><td>Proces, czynność, zdarzenie, bramka</td><td>Gdy token wchodzi do elementu, przed jego zachowaniem</td></tr>
<tr><td><code>end</code></td><td>Proces, czynność, zdarzenie, bramka</td><td>Gdy element się kończy, zanim token przejdzie dalej</td></tr>
<tr><td><code>take</code></td><td>Przepływ sekwencji</td><td>Gdy token przechodzi przez przepływ</td></tr>
</tbody>
</table>
""" + code('xml', C['EXEC_LISTENERS']) + code('java', C['EXEC_JAVA']) + r"""
<p>Listener implementuje interfejs <code>ExecutionListener</code> i dostaje bieżące wykonanie, z którego odczyta nazwę zdarzenia i element. W teście listener na procesie zgłosił się na samym początku (<code>start</code>, jeszcze bez bieżącego elementu) i na samym końcu (<code>end</code>), a listener na przepływie zgłosił <code>take f2</code> pomiędzy zadaniami.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Listener jest częścią transakcji</b></div><p>Listener wykonuje się w tej samej transakcji co element, do którego jest podpięty. Wyjątek w listenerze audytowym wycofa więc krok procesu tak samo jak wyjątek w delegacie. Jeśli kod ma się wykonać dopiero po zatwierdzeniu transakcji, na przykład wysłać powiadomienie, Flowable pozwala dodać do listenera atrybut <code>onTransaction="committed"</code>.</p></aside>
"""),
("Listenery zadań", r"""
<p>Zadania użytkownika mają własny rodzaj listenerów, bo ich życie jest dłuższe i ciekawsze niż życie zadania serwisowego: zadanie powstaje, ktoś je przypisuje, przekazuje dalej, kończy albo zadanie zostaje usunięte razem z instancją. Listener zadania implementuje <code>TaskListener</code> i dostaje obiekt <code>DelegateTask</code>:</p>
""" + code('xml', C['TASK_LISTENERS']) + r"""
<table>
<thead><tr><th>Zdarzenie</th><th>Kiedy następuje</th><th>Typowe zastosowanie</th></tr></thead>
<tbody>
<tr><td><code>create</code></td><td>Po utworzeniu zadania, gdy ma już ustawione wszystkie właściwości</td><td>Wyliczenie terminu, przypisanie według własnych reguł</td></tr>
<tr><td><code>assignment</code></td><td>Gdy zmienia się osoba przypisana</td><td>Powiadomienie nowej osoby</td></tr>
<tr><td><code>complete</code></td><td>Przed zakończeniem zadania i usunięciem go z tabeli zadań</td><td>Walidacja danych, zapis decyzji</td></tr>
<tr><td><code>delete</code></td><td>Gdy zadanie jest usuwane bez zakończenia, na przykład przez przerwanie</td><td>Sprzątanie po zadaniu</td></tr>
</tbody>
</table>
<p>W teście kolejność była dokładnie taka: <code>create</code> bez osoby przypisanej, potem <code>assignment</code> z <code>anna</code> po wywołaniu <code>claim</code>, a na końcu <code>complete</code>. Wyjątek rzucony w listenerze <code>complete</code> wycofuje zakończenie zadania, więc to dobre miejsce na sprawdzenie, czy użytkownik podał wymagane dane.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Te same zdarzenia, plus timeout</b></div><p>Camunda 7 ma te same cztery zdarzenia i dodatkowo <code>update</code> oraz <code>timeout</code> z timerem. W Camundzie 8 listenery zadań działają zupełnie inaczej: są job workerami, które mogą zatwierdzić albo odrzucić zmianę.</p></aside>
"""),
("Globalne listenery zdarzeń", r"""
<p>Listenery w modelu trzeba dopisać do każdego elementu osobno. Gdy chcesz reagować na coś we wszystkich procesach naraz, na przykład zbierać metryki albo wysyłać zdarzenia do systemu monitoringu, lepiej podpiąć się do <strong>dyspozytora zdarzeń silnika</strong>. Silnik publikuje zdarzenia przy niemal każdej zmianie stanu, a listener implementujący <code>FlowableEventListener</code> dostaje te, które wybierze:</p>
""" + code('java', C['GLOBAL']) + r"""
<p>Dla jednej instancji z testu listener odebrał między innymi takie zdarzenia, w tej kolejności:</p>
<table>
<thead><tr><th>Krok procesu</th><th>Zdarzenia silnika</th></tr></thead>
<tbody>
<tr><td>Start instancji</td><td><code>HISTORIC_PROCESS_INSTANCE_CREATED</code>, <code>PROCESS_CREATED</code>, <code>PROCESS_STARTED</code></td></tr>
<tr><td>Powstanie zadania</td><td><code>TASK_CREATED</code> (po listenerze zadania <code>create</code>)</td></tr>
<tr><td>Zakończenie zadania</td><td><code>TASK_COMPLETED</code> (po listenerze zadania <code>complete</code>)</td></tr>
<tr><td>Koniec instancji</td><td><code>PROCESS_COMPLETED</code>, <code>HISTORIC_PROCESS_INSTANCE_ENDED</code></td></tr>
</tbody>
</table>
<p>Dwa szczegóły z tego przykładu warto zapamiętać. Metoda <code>getTypes()</code> nie może zwrócić <code>null</code>; w Flowable 8.0 kończy się to błędem <code>NullPointerException</code> przy starcie silnika, a pusty zbiór oznacza wszystkie typy. Metoda <code>isFailOnException()</code> decyduje, czy wyjątek w listenerze ma przerwać operację silnika; dla monitoringu prawie zawsze powinna zwracać <code>false</code>.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Listener można też dodać w czasie działania</b></div><p>Oprócz konfiguracji przy starcie listener można zarejestrować metodą <code>runtimeService.addEventListener(listener, typy...)</code>. To wygodne w testach i w modułach, które włączają się warunkowo, ale taki listener żyje tylko w pamięci jednego węzła i znika po restarcie.</p></aside>
"""),
("Dobre praktyki dla kodu w procesie", r"""
<p>Kod Javy w silniku osadzonym daje dużo swobody, a ta swoboda łatwo prowadzi do procesów, które trudno utrzymać. Te zasady sprawdzają się w projektach na silnikach z rodziny Activiti:</p>
<table>
<thead><tr><th>Błąd</th><th>Co się dzieje</th><th>Jak tego uniknąć</th></tr></thead>
<tbody>
<tr><td>Stan instancji w polach delegata</td><td>Równoległe instancje nadpisują sobie dane</td><td>Delegat bezstanowy; dane tylko w zmiennych</td></tr>
<tr><td>Błąd biznesowy jako zwykły wyjątek</td><td>Transakcja się wycofuje, model nie ma szansy zareagować</td><td><code>BpmnError</code> z kodem obsłużonym w modelu</td></tr>
<tr><td>Wolne wywołanie usługi w zwykłym delegacie bez asynchroniczności</td><td>Długie transakcje, blokady, utrata postępu przy awarii</td><td>Zadanie asynchroniczne (moduł 8) albo zewnętrzny worker (moduł 13)</td></tr>
<tr><td>Logika biznesowa w listenerach</td><td>Ukryte kroki, których nie widać na diagramie</td><td>Listenery tylko do spraw technicznych; logika w zadaniach</td></tr>
<tr><td>Wywołania serwisów silnika z delegata dla innych instancji</td><td>Zagnieżdżone transakcje i trudne do zrozumienia blokady</td><td>Komunikacja między instancjami przez wiadomości i sygnały</td></tr>
<tr><td>Duże obiekty w zmiennych</td><td>Rosnąca baza, wolne zapytania, kłopoty przy zmianie klas</td><td>Identyfikator w zmiennej, dane w bazie aplikacji</td></tr>
</tbody>
</table>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Delegat jako cienki adapter</b></div><p>Najłatwiej utrzymać projekty, w których delegat ma kilka linijek: czyta zmienne, wywołuje usługę domenową i zapisuje wynik. Usługa domenowa nie wie nic o Flowable i ma zwykłe testy jednostkowe, a delegat testuje się razem z procesem. Zmiana silnika albo wersji dotyka wtedy tylko cienkiej warstwy adapterów.</p></aside>
"""),
],
quiz=[
("Co robi silnik, gdy delegat rzuci BpmnError z kodem, który obsługuje zdarzenie graniczne?", ["Wycofuje transakcję", "Kieruje token do zdarzenia granicznego z pasującym kodem", "Tworzy incydent", "Ponawia zadanie trzy razy"], 1, "BpmnError to błąd biznesowy obsługiwany w modelu."),
("Co stało się w teście, gdy delegat rzucił IllegalStateException w pierwszej transakcji?", ["Instancja zatrzymała się na zadaniu", "Instancja zakończyła się na zdarzeniu rejected", "Instancja w ogóle nie powstała, bo transakcja została wycofana", "Powstał martwy job"], 2, "Bez wcześniejszego punktu zapisu wycofanie obejmuje start instancji."),
("Na jakim wątku działa metoda execute w FlowableFutureJavaDelegate?", ["Na wątku silnika", "Na wątku z puli silnika, osobnym od wątku wywołującego", "W przeglądarce", "Na wątku bazy danych"], 1, "W teście execute działało na flowable-async-task-invoker-1, a prepare i after na wątku silnika."),
("Które zdarzenie listenera wykonania podpina się do przepływu sekwencji?", ["start", "end", "take", "complete"], 2, "take następuje, gdy token przechodzi przez przepływ."),
("Kiedy następuje zdarzenie assignment listenera zadania?", ["Przy utworzeniu zadania", "Gdy zmienia się osoba przypisana", "Przy zakończeniu zadania", "Przy usunięciu instancji"], 1, "W teście assignment nastąpiło po claim z wartością anna."),
("Co musi zwrócić getTypes() globalnego listenera, żeby odbierał wszystkie zdarzenia?", ["null", "Pusty zbiór", "Zbiór ze wszystkimi typami wpisanymi ręcznie", "Listę nazw procesów"], 1, "null daje NullPointerException przy starcie silnika w Flowable 8.0; pusty zbiór oznacza wszystkie typy."),
("Gdzie najlepiej umieścić logikę biznesową w projekcie z Flowable?", ["W listenerach", "W skryptach w modelu", "W usługach domenowych wywoływanych przez cienkie delegaty", "W polach delegata"], 2, "Delegat jako adapter ułatwia testy i zmiany wersji."),
],
)
