import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm10_code.py'))
code = C['code']

M = dict(
n=10, t="CMMN w praktyce", short="CMMN w praktyce", track="CMMN i DMN",
intro="Sprawa, która uruchamia proces, i proces, który uruchamia sprawę, powtarzanie elementów dla kolekcji, nasłuchiwacze zmiennych i timerów, reaktywacja zamkniętej sprawy oraz wskazówki, kiedy wybrać CMMN, a kiedy BPMN. Przykładem jest szkoda z kilkoma przedmiotami i wypłatą, sprawdzona na Flowable 8.0.0.",
lessons=[
("Sprawa uruchamia proces", r"""
<p>W prawdziwym projekcie sprawa rzadko robi wszystko sama. Ocena szkody wymaga decyzji człowieka i dobrze pasuje do CMMN, ale wypłata odszkodowania to powtarzalna sekwencja kroków, którą lepiej opisać procesem BPMN. Element <code>processTask</code> łączy jedno z drugim: gdy sentry pozwoli, silnik CMMN uruchamia proces i czeka na jego koniec.</p>
""" + code('xml', C['PROCESS_TASK']) + r"""
<p>Kilka szczegółów tego zapisu warto znać, zanim pierwszy raz się na nich potkniesz:</p>
<ol>
<li><strong>Proces wskazuje się pośrednio.</strong> Element <code>process</code> z atrybutem <code>externalRef</code> mówi, którego klucza definicji BPMN użyć, a <code>processTask</code> odwołuje się do tego elementu przez <code>processRef</code>.</li>
<li><strong>Kolejność w pliku ma znaczenie.</strong> Element <code>process</code> musi stać po elemencie <code>case</code>, bo tak każe schemat CMMN. Odwrotna kolejność kończy się przy wdrożeniu błędem walidacji XML, który zatrzymuje start całej aplikacji.</li>
<li><strong>Zmienne przechodzą tylko jawnie.</strong> Proces potomny dostaje tylko to, co wymienia <code>flowable:in</code>, a sprawa dostaje z powrotem tylko to, co wymienia <code>flowable:out</code>.</li>
</ol>
""" + code('text', C['XSD_ERROR']) + r"""
<p>W teście sprawa z kwotą 1200 po zatwierdzeniu uruchomiła proces wypłaty. Proces potomny wiedział, skąd pochodzi:</p>
""" + code('java', C['CHILD']) + r"""
<p>Element planu <code>payout</code> był w stanie <code>active</code> przez cały czas trwania procesu. Gdy proces się zakończył, wartość zmiennej <code>paid</code> trafiła do sprawy jako <code>paidAmount = 1200</code>, a element planu przeszedł do stanu <code>completed</code>. Tak działa domyślne, blokujące wywołanie. Atrybut <code>isBlocking="false"</code> zmienia to zachowanie. W drugim teście element planu zakończył się w chwili uruchomienia procesu, proces potomny nie miał <code>callbackId</code>, a po jego zakończeniu zmienna <code>paidAmount</code> w sprawie nie powstała. Wywołanie nieblokujące to więc „uruchom i zapomnij”: nic z procesu nie wraca do sprawy.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Zadania z procesu w skrzynce sprawy</b></div><p>Zadanie „Confirm transfer” z procesu wypłaty nie należy do sprawy: ma identyfikator instancji procesu, a nie sprawy. Jeśli ekran sprawy ma pokazywać wszystko, co się w niej dzieje, trzeba dołączyć zadania procesów potomnych, na przykład szukając instancji z <code>callbackId</code> wskazującym na elementy planu tej sprawy.</p></aside>
"""),
("Proces uruchamia sprawę", r"""
<p>Działa to także w drugą stronę. Proces przyjęcia zgłoszenia może w pewnym momencie otworzyć sprawę i poczekać, aż ktoś ją rozpatrzy. W BPMN robi to zadanie serwisowe typu <code>case</code>:</p>
""" + code('xml', C['CASE_TASK']) + code('java', C['CASE_TASK_JAVA']) + r"""
<p>Proces zatrzymał się na zadaniu <code>handleClaim</code> i czekał. Szkoda została odrzucona, więc wypłata nigdy nie wystartowała, a po obejrzeniu lampy sprawa zakończyła się sama dzięki <code>autoComplete</code>. Proces ruszył wtedy dalej i również się zakończył.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Co zostaje „dostępne” przy końcu sprawy</b></div><p>W chwili zakończenia sprawy w planie wciąż były elementy w stanie <code>available</code>: wypłata z niespełnionym warunkiem, timer przypomnienia, nasłuchiwacz dokumentów i zadanie ponaglenia. <code>autoComplete</code> ich nie czeka. Silnik zamknął je razem ze sprawą, a timer przypomnienia zniknął z tabeli jobów. To wygodne, ale oznacza też, że element, który powinien blokować koniec sprawy, musi mieć <code>requiredRule</code>.</p></aside>
<p>Para <code>processTask</code> i zadanie typu <code>case</code> pozwala dowolnie zagnieżdżać jedno w drugim. Dobrą praktyką jest jednak trzymanie się jednego kierunku w projekcie: sprawa na górze, procesy pod nią. Zagnieżdżanie w obie strony szybko tworzy strukturę, której nikt nie potrafi narysować na tablicy.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>caseTask i processTask</b></div><p>Camunda 7 także miała te dwa połączenia, ale z wycofywanym CMMN mało kto z nich korzystał. W Camunda 8 podobny podział robi się dziś procesem nadrzędnym z podprocesem ad hoc, a nie sprawą CMMN.</p></aside>
"""),
("Powtarzanie i kolekcje", r"""
<p>Moduł 9 pokazał powtarzanie z ręcznym uruchomieniem: po każdym telefonie do klienta pojawiała się możliwość kolejnego. Flowable ma jeszcze dwa przydatne warianty reguły powtarzania.</p>
<h4>Jeden element na każdy przedmiot</h4>
<p>Szkoda dotyczy kilku przedmiotów i każdy trzeba obejrzeć osobno. Rozszerzenie <code>flowable:collectionVariable</code> tworzy po jednej instancji elementu planu dla każdego elementu listy, a <code>flowable:elementVariable</code> udostępnia bieżący element w wyrażeniach:</p>
""" + code('xml', C['REPEAT_XML']) + r"""
<p>Sprawa wystartowała ze zmienną <code>items = [phone, charger]</code>. Po ocenie szkody w planie były trzy instancje elementu:</p>
""" + code('text', C['REPEAT_STATE']) + r"""
<p>Dwie aktywne instancje to zadania „Inspect phone” i „Inspect charger”, każde z własną zmienną <code>item</code>. Trzecia, w stanie <code>available</code>, to wzorzec, który czeka na kolejne powtórzenia. Nie blokuje on zakończenia etapu z <code>autoComplete</code>.</p>
<h4>Powtarzanie z licznikiem</h4>
<p>Reguła powtarzania może mieć warunek, który silnik sprawdza po każdym zakończeniu elementu. <code>flowable:counterVariable</code> daje dostęp do numeru bieżącego powtórzenia:</p>
""" + code('xml', C['REPEAT_COND']) + r"""
<p>W teście licznik zaczął się od 1 i był zapisany jako zmienna lokalna elementu planu. Zadanie „Contact attempt” pojawiło się trzy razy, z licznikiem 1, 2 i 3, a po trzecim zakończeniu warunek przestał być spełniony i sprawa się zakończyła.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Zakodowany znak „mniejsze”</b></div><p>Warunek jest wewnątrz XML, więc znak <code>&lt;</code> trzeba zapisać jako <code>&amp;lt;</code>. Inaczej plik nie przejdzie walidacji przy wdrożeniu.</p></aside>
"""),
("Zmienne, timery i zdarzenia w sprawie", r"""
<p>Sprawa często musi zareagować na coś, co nie jest zakończeniem zadania: na zmianę danych albo na upływ czasu. CMMN ma do tego nasłuchiwacze zdarzeń, a Flowable dodaje do standardu nasłuchiwacz zmiennej.</p>
""" + code('xml', C['LISTENERS']) + r"""
<p>W teście oba nasłuchiwacze zachowały się tak, jak się tego spodziewamy:</p>
<ol>
<li><strong>Nasłuchiwacz zmiennej.</strong> Wywołanie <code>setVariable(caseId, "documentsComplete", true)</code> wystarczyło, żeby zdarzenie zaszło, a kamień milowy „Documents received” został osiągnięty i zniknął z aktywnego planu.</li>
<li><strong>Nasłuchiwacz timera.</strong> Przy starcie sprawy powstał job timera z terminem 48 godzin później. Po jego przyspieszeniu w teście pojawiło się zadanie „Chase the customer”.</li>
</ol>
<h4>Warunek liczony za wcześnie</h4>
<p>Najciekawszy wynik tego modułu dotyczy warunków w sentry. Pierwsza wersja warunku wypłaty wyglądała tak:</p>
""" + code('xml', C['IFPART_BAD']) + r"""
<p>Wydawałoby się, że silnik sprawdzi zmienną <code>approved</code> dopiero po zakończeniu oceny. Tymczasem sam start sprawy zakończył się wyjątkiem:</p>
""" + code('java', C['IFPART_ERR']) + r"""
<p>Silnik ocenia część „if” sentry przy każdym cyklu oceny, także wtedy, gdy część „on” jeszcze nie zaszła, a brak zmiennej jest w wyrażeniach Flowable błędem (moduł 5). Pomaga funkcja z wartością domyślną albo ustawienie zmiennej przy starcie sprawy:</p>
""" + code('xml', C['IFPART_GOOD']) + r"""
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Każdy warunek sentry odporny na brak zmiennej</b></div><p>Ten błąd zwykle nie wychodzi w pierwszym teście, bo testy startują sprawę ze wszystkimi zmiennymi. Wychodzi na produkcji, gdy ktoś uruchomi sprawę z innego miejsca z mniejszym zestawem danych. Prosta zasada: w warunkach CMMN zawsze <code>vars:getOrDefault</code> albo <code>variables:exists</code>.</p></aside>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Zdarzenia z zewnątrz</b></div><p>Do reagowania na wiadomości z Kafki, JMS albo RabbitMQ sprawa używa Event Registry, tak samo jak proces. Pokazuje to moduł 12.</p></aside>
"""),
("Reaktywacja sprawy", r"""
<p>Zamknięte sprawy czasem wracają. Klient dosyła nowe dowody po decyzji, urząd uchyla rozstrzygnięcie, audyt znajduje błąd. W BPMN zakończonego procesu nie da się wznowić, trzeba uruchomić nowy. Flowable pozwala za to reaktywować zakończoną sprawę: ta sama sprawa, z tym samym identyfikatorem i tymi samymi zmiennymi, wraca do pracy.</p>
<p>Reaktywację trzeba przewidzieć w modelu. Sprawa bez nasłuchiwacza reaktywacji jej odmawia:</p>
""" + code('text', C['REACT_ERR']) + r"""
<p>Nasłuchiwacz typu <code>reactivate</code> jest nieaktywny (<code>unavailable</code>), dopóki sprawa trwa. Ożywa dopiero przy reaktywacji, a jego zdarzenie może uruchomić elementy, które mają sens tylko w takiej sytuacji:</p>
""" + code('xml', C['REACT_XML']) + code('java', C['REACT_JAVA']) + r"""
<p>Po reaktywacji sprawa miała stan <code>active</code> i ten sam identyfikator, a wszystkie zmienne, łącznie z wynikiem wypłaty, zostały zachowane. Zadanie „Reassess claim” powstało zgodnie z modelem. Pojawiło się też jednak ponownie „Assess claim”, bo domyślnie silnik odbudowuje plan, a elementy bez kryterium wejścia startują od nowa, tak jak przy pierwszym starcie. Inne elementy, na przykład wypłata, wróciły do stanu <code>available</code> i czekały na swoje sentry.</p>
<p>Jeśli to nie jest pożądane, zachowanie poszczególnych elementów zmienia reguła <code>reactivationRule</code> w ich <code>itemControl</code>, a całego planu reguła domyślna <code>defaultReactivationRule</code>. Przed włączeniem reaktywacji w projekcie warto przejść model element po elemencie i zdecydować, co ma się stać z każdym z nich po ponownym otwarciu.</p>
"""),
("Kiedy CMMN, a kiedy BPMN", r"""
<p>Po dwóch modułach o CMMN czas na praktyczną odpowiedź na pytanie, które pada w każdym projekcie na Flowable. Pomaga kilka pytań o samą pracę:</p>
<table>
<thead><tr><th>Pytanie</th><th>Odpowiedź wskazująca BPMN</th><th>Odpowiedź wskazująca CMMN</th></tr></thead>
<tbody>
<tr><td>Czy da się narysować kolejność kroków?</td><td>Tak, z kilkoma rozgałęzieniami</td><td>Tylko z bramkami na każdym kroku</td></tr>
<tr><td>Kto decyduje, co dalej?</td><td>Reguły i dane</td><td>Specjalista prowadzący sprawę</td></tr>
<tr><td>Czy kroki wracają w dowolnym momencie?</td><td>Rzadko</td><td>Często: telefon, prośba o dokument, konsultacja</td></tr>
<tr><td>Czy sprawa może wrócić po zamknięciu?</td><td>Nie, nowa instancja</td><td>Tak, reaktywacja</td></tr>
<tr><td>Jak długo trwa?</td><td>Sekundy do dni</td><td>Dni do miesięcy</td></tr>
</tbody>
</table>
<h4>Układ, który sprawdza się najczęściej</h4>
<ol>
<li><strong>Sprawa CMMN na górze.</strong> Opisuje etapy, kamienie milowe i działania dostępne dla specjalisty.</li>
<li><strong>Procesy BPMN pod spodem.</strong> Każdy powtarzalny fragment z ustaloną kolejnością (wypłata, korespondencja, integracja z systemem zewnętrznym) to osobny proces uruchamiany przez <code>processTask</code>.</li>
<li><strong>Decyzje w DMN.</strong> Reguły, takie jak próg kwoty dla rzeczoznawcy, trafiają do tabel decyzyjnych zamiast do warunków sentry. To temat modułu 11.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>CMMN ma swoją cenę</b></div><p>Plan sprawy trudniej czytać niż diagram procesu, bo kolejność wynika z sentry, a nie ze strzałek. Narzędzi jest mniej: bpmn.io nie ma edytora CMMN, a darmowe modelowanie oferuje praktycznie tylko Flowable Design w chmurze. Nie każdy zespół jest gotów na tę naukę i dla prostych przypadków proces z podprocesem ad hoc bywa wystarczający.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Gdzie jest ta różnica</b></div><p>CMMN to jeden z najmocniejszych argumentów za Flowable przy wyborze silnika. Kto przechodzi z Camundy 7, w której CMMN był na marginesie, zwykle zaczyna od czystego BPMN i dopiero z czasem przenosi do spraw te procesy, które zawsze były pełne obejść. Szersze porównanie jest w module 20.</p></aside>
"""),
],
quiz=[
("Gdzie w pliku CMMN musi stać element process z externalRef?", ["Przed elementem case", "Po elemencie case", "Wewnątrz casePlanModel", "Kolejność nie ma znaczenia"], 1, "Schemat CMMN wymaga tej kolejności, a błąd walidacji zatrzymuje start aplikacji."),
("Jakie zmienne dostał w teście proces potomny uruchomiony przez processTask?", ["Wszystkie zmienne sprawy", "Tylko te z flowable:in, czyli amount", "Żadnych", "Tylko klucz biznesowy"], 1, "Mapowanie jest jawne w obie strony."),
("Co stało się z timerem przypomnienia, gdy sprawa z autoComplete się zakończyła?", ["Zablokował zakończenie", "Został zamknięty razem ze sprawą", "Uruchomił się od razu", "Przeszedł do procesu nadrzędnego"], 1, "autoComplete nie czeka na elementy w stanie available."),
("Ile instancji elementu planu było po ocenie szkody z items = [phone, charger]?", ["Jedna", "Dwie aktywne", "Dwie aktywne i jedna dostępna jako wzorzec", "Trzy aktywne"], 2, "Wzorzec w stanie available czeka na kolejne powtórzenia."),
("Dlaczego sprawa z warunkiem ${approved} nie wystartowała?", ["Brakowało nasłuchiwacza", "Silnik ocenił warunek przy starcie, a brak zmiennej jest błędem", "Proces payout nie był wdrożony", "Warunek musi być w CDATA"], 1, "Część if jest oceniana w każdym cyklu, także przed zdarzeniem z części on."),
("Czego potrzebuje sprawa, żeby dało się ją reaktywować?", ["Niczego, każdą sprawę da się reaktywować", "Nasłuchiwacza zdarzeń typu reactivate w modelu", "Uprawnień administratora", "Wersji komercyjnej"], 1, "Bez niego silnik odmawia reaktywacji."),
("Co zachowuje reaktywowana sprawa?", ["Nic, to nowa sprawa", "Ten sam identyfikator i wszystkie zmienne", "Tylko klucz biznesowy", "Tylko historię zadań"], 1, "W teście identyfikator był ten sam, a zmienne zostały zachowane."),
],
)
