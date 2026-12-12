import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm14_code.py'))
code = C['code']

M = dict(
n=14, t="Nexus", short="Nexus", track="Zaawansowane",
intro="Gdy z Temporala korzysta kilka zespołów, każdy dostaje zwykle własną przestrzeń nazw. Child workflow z modułu 9 nie przekracza tej granicy, a sygnały między przestrzeniami wymagają klienta, uprawnień i wiedzy o cudzych identyfikatorach. Nexus rozwiązuje to kontraktem: zespół płatności publikuje usługę z operacjami, a sklep wywołuje je z workflow tak, jakby to były aktywności, nie wiedząc, w której przestrzeni nazw i na jakiej kolejce działa kod. Zbudowaliśmy obie strony na serwerze 1.32.3 i sprawdziliśmy wywołania synchroniczne, operacje oparte na workflow, awarię workera, błędy i anulowanie.",
lessons=[
("Po co Nexus", r"""
<p>Przestrzeń nazw w Temporalu to jednostka izolacji: osobne historie, osobne limity, osobne uprawnienia, a w Temporal Cloud także osobne certyfikaty i rozliczenie. Dlatego naturalnym układem w większej firmie jest jedna przestrzeń na zespół lub domenę. Problem pojawia się, gdy workflow sklepu musi skorzystać z procesu, który należy do zespołu płatności. Bez Nexusa zostają trzy złe wyjścia: wspólna przestrzeń nazw, w której zespoły wchodzą sobie w drogę, aktywność wywołująca cudze API przez HTTP, z ręcznym odpytywaniem o wynik długiego procesu, albo klient Temporala w aktywności, który uruchamia cudzy workflow i musi znać jego typ, kolejkę i przestrzeń nazw.</p>
<p>Nexus wprowadza trzy pojęcia, które oddzielają wywołującego od wykonawcy:</p>
<table>
<thead><tr><th>Pojęcie</th><th>Kto je definiuje</th><th>Czym jest</th></tr></thead>
<tbody>
<tr><td>Usługa i operacje</td><td>Zespół wykonawcy, wspólnie z wywołującymi</td><td>Kontrakt: nazwy operacji, typy wejścia i wyjścia. W Javie interfejs z adnotacją <code>@Service</code></td></tr>
<tr><td>Endpoint</td><td>Operator klastra</td><td>Nazwany adres w rejestrze serwera, który kieruje wywołania do przestrzeni nazw i kolejki wykonawcy</td></tr>
<tr><td>Handler</td><td>Zespół wykonawcy</td><td>Kod operacji zarejestrowany na workerze; może odpowiedzieć od razu albo uruchomić workflow</td></tr>
</tbody>
</table>
<p>Nexus jest dostępny produkcyjnie od 6 marca 2025 roku, zarówno w wersji open source, jak i w Temporal Cloud, najpierw dla SDK Go i Javy. Na Replay 2026 dołączył Python, a TypeScript i .NET są w wersji zapoznawczej. Serwer deweloperski 1.32 obsługuje go bez żadnej konfiguracji.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Call activity przez granicę zespołów</b></div><p>W Camundzie wywołanie procesu innego zespołu to call activity, jeśli oba procesy żyją w tym samym silniku, albo wiadomość i korelacja, jeśli żyją w różnych klastrach. Pierwsze wiąże zespoły wspólnym wdrożeniem, drugie wymaga ręcznego budowania kontraktu, adresów i obsługi odpowiedzi. Nexus to coś pomiędzy: wywołanie wygląda jak call activity, z czekaniem na wynik i anulowaniem, ale przechodzi przez granicę izolacji jak wiadomość, przez nazwany endpoint zamiast adresu procesu.</p></aside>
"""),
("Endpoint i przestrzenie nazw", r"""
<p>Zaczynamy od infrastruktury. Zespół płatności dostaje własną przestrzeń nazw <code>payments</code>, a w rejestrze serwera powstaje endpoint <code>payments-endpoint</code>, który kieruje wywołania na kolejkę <code>payments-nexus</code> w tej przestrzeni:</p>
""" + code('text', C['SETUP']) + r"""
<ol>
<li>Endpoint jest zasobem całego klastra, a nie jednej przestrzeni nazw. Tworzy go operator, a w Temporal Cloud także uprawnia, które przestrzenie nazw mogą przez niego wywoływać.</li>
<li>Wywołujący zna tylko nazwę endpointu. Jeśli zespół płatności przeniesie handler na inną kolejkę albo do innej przestrzeni nazw, operator zmienia cel endpointu, a kod sklepu się nie zmienia.</li>
<li>Opis endpointu to dokumentacja dla wywołujących. Warto w nim wymienić operacje, ich semantykę i kontakt do zespołu, bo to pierwsze miejsce, w którym ktoś szuka informacji.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Endpoint bez workera</b></div><p>Utworzenie endpointu nie sprawdza, czy na kolejce docelowej ktoś nasłuchuje. Tak jak przy aktywnościach, brakujący worker objawia się dopiero przy pierwszym wywołaniu, a co wtedy widać, pokazuje lekcja 5.</p></aside>
"""),
("Kontrakt i handler", r"""
<p>Kontrakt to zwykły interfejs Javy z adnotacjami z biblioteki <code>io.nexusrpc</code>, którą SDK 1.42 przynosi jako zależność. Obie strony muszą go znać, więc w praktyce trafia do małego, wspólnego modułu z rekordami wejścia i wyjścia:</p>
""" + code('java', C['CONTRACT']) + r"""
<p>Handler zespołu płatności implementuje każdą operację jedną z dwóch metod. Operacja synchroniczna liczy wynik od razu, w trakcie wywołania. Operacja oparta na workflow uruchamia zwykły workflow w przestrzeni <code>payments</code>, a wynik operacji to wynik tego workflow:</p>
""" + code('java', C['HANDLER']) + r"""
<table>
<thead><tr><th></th><th><code>OperationHandler.sync</code></th><th><code>WorkflowRunOperation.fromWorkflowMethod</code></th></tr></thead>
<tbody>
<tr><td>Czas trwania</td><td>Krótki, wywołanie czeka na odpowiedź</td><td>Dowolny: minuty, dni, miesiące</td></tr>
<tr><td>Trwałość po stronie wykonawcy</td><td>Brak, kod działa w workerze jak handler HTTP</td><td>Pełna: historia, retry, timery w workflow wykonawcy</td></tr>
<tr><td>Wynik dla wywołującego</td><td>Od razu w odpowiedzi</td><td>Najpierw token operacji, potem wynik przez wywołanie zwrotne</td></tr>
<tr><td>Typowe użycie</td><td>Odczyt, walidacja, wysłanie sygnału lub update do workflow</td><td>Proces biznesowy: płatność, wysyłka, weryfikacja</td></tr>
</tbody>
</table>
<p>Handler rejestruje się na workerze kolejki docelowej endpointu, obok workflow i aktywności, z których korzysta:</p>
""" + code('java', C['HANDLER_WORKER']) + r"""
<p>W aplikacji Spring Boot z modułu 13 to samo robi adnotacja <code>@NexusServiceImpl</code> na beanie handlera i właściwość <code>register-nexus-service-beans</code> w automatycznym wyszukiwaniu.</p>
"""),
("Wywołanie z workflow", r"""
<p>Workflow sklepu tworzy stub usługi z nazwą endpointu i limitem czasu operacji. Operację można wywołać wprost, jak aktywność, albo uruchomić przez <code>Workflow.startNexusOperation</code>, żeby dostać uchwyt i osobno poczekać na start i na wynik:</p>
""" + code('java', C['CALLER']) + r"""
<p>Uruchomiliśmy worker sklepu w przestrzeni <code>default</code>, worker płatności w przestrzeni <code>payments</code> i trzy zamówienia:</p>
""" + code('text', C['RUNS']) + r"""
<p>Zamówienie 4001 przeszło obie operacje i trwało około 5 sekund, z czego 3 sekundy to sen w workflow płatności. Zamówienie 4002 dostało wysoką ocenę ryzyka z operacji synchronicznej i w ogóle nie dotarło do płatności. Zamówienie 4003 skończyło się błędem banku, o czym więcej w następnej lekcji. Historia sklepu zawiera nowe rodzaje zdarzeń:</p>
""" + code('text', C['HIST']) + r"""
<p>Operacja synchroniczna ma tylko dwa zdarzenia, zaplanowanie i zakończenie. Operacja oparta na workflow ma jeszcze <code>NexusOperationStarted</code> z tokenem operacji. Token to zakodowany opis tego, co uruchomił handler, czyli przestrzeń nazw i identyfikator workflow. Sklep nie powinien go rozbierać, bo jego format należy do wykonawcy, ale do zrozumienia mechanizmu warto raz go zdekodować. Po drugiej stronie granicy workflow płatności ma zarejestrowane wywołanie zwrotne z odnośnikiem do zdarzenia 10 w historii sklepu:</p>
""" + code('text', C['CALLBACK']) + r"""
<p>Gdy workflow płatności się zakończył, serwer sam wykonał wywołanie zwrotne, z wyzwalaczem <code>WorkflowClosed</code>, i zapisał w historii sklepu <code>NexusOperationCompleted</code> z wynikiem. Adres <code>temporal://system</code> oznacza, że obie strony są w tym samym klastrze i wywołanie nie wychodzi poza serwer. Odnośnik w drugą stronę pozwala w Web UI przejść jednym kliknięciem z workflow płatności do zamówienia, które go wywołało.</p>
"""),
("Błędy i awarie", r"""
<p>Najpierw awaria infrastruktury. Zatrzymaliśmy worker płatności i uruchomiliśmy zamówienie 4006. Po około 20 sekundach opis workflow pokazywał operację w toku:</p>
""" + code('text', C['DOWN']) + r"""
<p>Serwer próbował dostarczyć wywołanie, nie doczekał się odpowiedzi handlera i oznaczył próbę błędem <code>UPSTREAM_TIMEOUT</code>. Taki błąd handlera jest ponawiany automatycznie, aż do limitu <code>ScheduleToCloseTimeout</code>, czyli w naszym przypadku przez 10 minut. Po ponownym uruchomieniu workera płatności kolejna próba się udała, a zamówienie dokończyło się bez żadnej interwencji, tak samo jak aktywność czekająca na workera.</p>
<p>Inaczej jest z błędami biznesowymi. Zamówienie 4003 trafiło na zablokowaną kartę, którą aktywność banku zgłasza błędem nieponawialnym. Zamówienie 4005 miało ujemną kwotę, którą odrzuciła już synchroniczna ocena ryzyka przez <code>OperationException.failed</code>. Łańcuchy przyczyn w historii sklepu wyglądają tak:</p>
""" + code('text', C['CHAINS']) + r"""
<ol>
<li>Każdy błąd operacji przychodzi do workflow jako <code>NexusOperationFailure</code>, z przyczyną od wykonawcy w środku. Wywołujący może więc rozróżnić błędy po typie <code>ApplicationFailure</code>, tak jak przy aktywnościach z modułu 6.</li>
<li>Błąd operacji nie jest ponawiany przez Nexusa. Ponawianie należy do wykonawcy: workflow płatności sam decyduje, czy aktywność banku ma kolejne próby.</li>
<li>W zamówieniu 4005 wyjątek nie został złapany, bo wywołanie <code>fraudScore</code> było poza blokiem <code>try</code>. <code>NexusOperationFailure</code> to błąd Temporala, więc workflow zakończył się stanem <code>Failed</code>, a nie ponawianiem zadania, zgodnie z zasadami z modułu 10.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Błędy są częścią kontraktu</b></div><p>Typy błędów biznesowych, takie jak <code>CardBlocked</code>, opisz w kontrakcie usługi obok typów wejścia i wyjścia. Wywołujący będzie na nie reagował w swoim kodzie, więc zmiana nazwy typu błędu po stronie wykonawcy to zmiana niezgodna wstecz, tak samo jak zmiana pola w rekordzie.</p></aside>
"""),
("Anulowanie i dobre praktyki", r"""
<p>Ostatni eksperyment: workflow płatności śpi 60 sekund, a w tym czasie klient anuluje zamówienie 4007. Anulowanie przeszło przez granicę przestrzeni nazw w ciągu sekundy:</p>
""" + code('text', C['CANCEL']) + r"""
<p>Anulowanie zamówienia przerwało oczekiwanie na wynik operacji, a SDK wysłało do wykonawcy żądanie anulowania. Handler oparty na workflow obsługuje je sam: serwer anulował workflow płatności, timer został odwołany, a oba workflow skończyły się stanem <code>Canceled</code>. Domyślnie wywołujący czeka, aż anulowanie po stronie wykonawcy się zakończy, co widać po kolejności zdarzeń: <code>NexusOperationCanceled</code> pojawiło się przed <code>WorkflowExecutionCanceled</code>. Opcja <code>setCancellationType</code> w <code>NexusOperationOptions</code> zmienia to zachowanie: <code>WAIT_REQUESTED</code> czeka tylko na przyjęcie żądania, <code>TRY_CANCEL</code> wysyła żądanie i nie czeka, a <code>ABANDON</code> w ogóle nie powiadamia wykonawcy.</p>
<table>
<thead><tr><th>Praktyka</th><th>Dlaczego</th></tr></thead>
<tbody>
<tr><td>Identyfikator workflow wykonawcy z klucza biznesowego, np. <code>charge-</code> i numer zamówienia</td><td>Ponowne dostarczenie tego samego wywołania nie uruchomi drugiej płatności</td></tr>
<tr><td>Operacje synchroniczne tylko dla krótkich rzeczy</td><td>Handler synchroniczny nie ma trwałości, a długie wywołanie skończy się przekroczeniem czasu i ponowieniem</td></tr>
<tr><td>Rekordy w kontrakcie zmieniane tylko przez dodawanie pól</td><td>Wywołujący i wykonawca wdrażają się niezależnie i przez jakiś czas działają w różnych wersjach</td></tr>
<tr><td>Rozsądny <code>ScheduleToCloseTimeout</code> na każdej operacji</td><td>To on ogranicza ponawianie przy awarii wykonawcy; bez niego sklep czekałby bardzo długo</td></tr>
<tr><td>Nexus także wewnątrz jednej przestrzeni nazw</td><td>Kontrakt usługi oddziela moduły tak samo dobrze jak zespoły i ułatwia późniejszy podział</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Dwie klasy o tej samej nazwie</b></div><p>W SDK 1.42 istnieją dwa interfejsy <code>NexusOperationHandle</code>: jeden w <code>io.temporal.workflow</code>, używany w kodzie workflow, i drugi w <code>io.temporal.client</code>, dla operacji uruchamianych spoza workflow przez <code>NexusClient</code>. Przy imporcie z gwiazdką z obu pakietów kompilator zgłasza niejednoznaczność, więc importuj właściwą klasę wprost.</p></aside>
"""),
],
quiz=[
("Jaki problem rozwiązuje Nexus?", ["Szybsze timery", "Wywoływanie procesów innych zespołów przez granicę przestrzeni nazw, przez kontrakt i endpoint", "Szyfrowanie danych", "Skalowanie bazy"], 1, "Wywołujący nie zna przestrzeni nazw ani kolejki wykonawcy."),
("Co zna wywołujący workflow?", ["Przestrzeń nazw i kolejkę wykonawcy", "Tylko nazwę endpointu i kontrakt usługi", "Typ workflow wykonawcy", "Adres bazy wykonawcy"], 1, "Cel endpointu może się zmienić bez zmiany kodu sklepu."),
("Czym różni się operacja synchroniczna od opartej na workflow?", ["Niczym", "Synchroniczna odpowiada od razu bez trwałości, oparta na workflow uruchamia trwały workflow i zwraca wynik przez wywołanie zwrotne", "Synchroniczna jest wolniejsza", "Oparta na workflow nie zwraca wyniku"], 1, "W historii widać to po zdarzeniu NexusOperationStarted."),
("Co zawierał token operacji po zdekodowaniu?", ["Hasło", "Przestrzeń nazw i identyfikator workflow wykonawcy", "Wynik płatności", "Adres IP workera"], 1, "Format należy do wykonawcy, wywołujący nie powinien go rozbierać."),
("Co się stało, gdy worker płatności był zatrzymany?", ["Zamówienie od razu się nie udało", "Serwer ponawiał próbę z UPSTREAM_TIMEOUT, a po starcie workera zamówienie się dokończyło", "Endpoint został usunięty", "Workflow sklepu się zawiesił na zawsze"], 1, "Ponawianie trwa do ScheduleToCloseTimeout."),
("Czy Nexus ponawia błąd biznesowy rzucony przez OperationException.failed?", ["Tak, bez końca", "Nie, ponawianie należy do wykonawcy", "Tak, trzy razy", "Tylko w Cloud"], 1, "Błąd przychodzi jako NexusOperationFailure z przyczyną."),
("Co się stało po anulowaniu zamówienia 4007?", ["Workflow płatności działał dalej", "Anulowanie przeszło do przestrzeni payments i oba workflow skończyły się stanem Canceled", "Serwer zgłosił błąd", "Zamówienie się zakończyło"], 1, "Domyślnie wywołujący czeka na zakończenie anulowania u wykonawcy."),
],
)
