import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm15_code.py'))
code = C['code']

M = dict(
n=15, t="Samodzielne aktywności, priorytety i routing", short="Aktywności, priorytety, routing", track="Zaawansowane",
intro="Ten moduł zbiera trzy narzędzia, które decydują o tym, co i gdzie wykonuje się w pierwszej kolejności. Samodzielne aktywności, dostępne produkcyjnie od września 2026 roku, pozwalają uruchomić trwałe zadanie z ponawianiem bez pisania workflow. Priorytety i sprawiedliwy podział ustalają kolejność zadań czekających w kolejce, a routing na kolejki konkretnych workerów pozwala wykonać kilka kroków na tej samej maszynie. Każde z tych zachowań sprawdziliśmy na serwerze, a przy priorytetach trafiliśmy na szczegół, bez którego wyniki wyglądają losowo.",
lessons=[
("Samodzielne aktywności", r"""
<p>Dotąd aktywność zawsze była częścią workflow. Jeśli chciałeś po prostu wygenerować raport z ponawianiem przy błędach, musiałeś napisać workflow z jedną aktywnością. Samodzielna aktywność, czyli <em>Standalone Activity</em>, to aktywność uruchamiana wprost z klienta, z własnym identyfikatorem, limitami czasu i polityką ponawiania, bez workflow wokół. Ta funkcja jest dostępna produkcyjnie we wszystkich SDK od 15 września 2026 roku.</p>
""" + code('java', C['SA']) + r"""
<p>Worker rejestruje implementację <code>Reports</code> dokładnie tak samo jak dla aktywności w workflow, bo dla niego to zwykłe zadanie aktywności na kolejce <code>reports</code>. Uruchomiliśmy dwa raporty. Drugi korzysta z usługi PDF, która dwa pierwsze razy zwraca błąd:</p>
""" + code('text', C['SA_OUT']) + code('text', C['SA_DESC']) + r"""
<p>Kontekst wykonania pokazuje <code>workflowId=null</code>, bo żadnego workflow nie ma. Mimo to serwer ponowił aktywność dwa razy z odstępem jednej sekundy i zapamiętał ostatni błąd, numer próby i tożsamość workera. Trwałość jest taka sama jak w workflow: gdyby worker padł w trakcie, aktywność wróciłaby do kolejki po upływie <code>StartToCloseTimeout</code>.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Typy proste w sygnaturze</b></div><p>Pierwsza wersja interfejsu miała parametr <code>int month</code>. Wywołanie przez <code>ActivityClient</code> skończyło się błędem, zanim cokolwiek trafiło do serwera:</p>""" + code('text', C['PROBE']) + r"""<p>Klient rozpoznaje metodę, wywołując referencję <code>Reports::generate</code> na atrapie z pustymi argumentami, a <code>null</code> nie da się rozpakować do <code>int</code>. Po zmianie na <code>Integer</code> wszystko zadziałało. W workflow ten problem nie występuje, bo stub aktywności jest wywoływany z prawdziwymi wartościami.</p></aside>
"""),
("Zarządzanie samodzielnymi aktywnościami", r"""
<p>Samodzielne aktywności mają w CLI własny zestaw poleceń, podobny do poleceń dla workflow: <code>start</code>, <code>execute</code>, <code>result</code>, <code>describe</code>, <code>list</code>, <code>count</code>, <code>cancel</code>, <code>terminate</code> i <code>delete</code>:</p>
""" + code('text', C['CLI']) + r"""
<ol>
<li>Identyfikator aktywności działa jak identyfikator workflow. Po zakończeniu można go użyć ponownie i powstanie nowe uruchomienie, dlatego <code>report-acme-11</code> jest na liście dwa razy.</li>
<li>Gdy aktywność o tym identyfikatorze wciąż trwa, drugi start kończy się błędem <code>activity execution already started</code>. To ta sama ochrona przed duplikatami, którą znamy z workflow, a opcje <code>setIdReusePolicy</code> i <code>setIdConflictPolicy</code> pozwalają ją zmienić.</li>
<li>Listę można filtrować zapytaniem w tym samym języku co listę workflow, o czym więcej w module 16.</li>
</ol>
<table>
<thead><tr><th></th><th>Workflow z jedną aktywnością</th><th>Samodzielna aktywność</th></tr></thead>
<tbody>
<tr><td>Kod</td><td>Interfejs i implementacja workflow plus aktywność</td><td>Tylko aktywność</td></tr>
<tr><td>Zdarzenia w historii</td><td>Kilkanaście, w tym zadania workflow</td><td>Brak historii workflow, tylko stan wykonania aktywności</td></tr>
<tr><td>Ponawianie, limity czasu, heartbeat</td><td>Tak</td><td>Tak</td></tr>
<tr><td>Sygnały, timery, kolejne kroki</td><td>Tak</td><td>Nie; gdy potrzebny jest drugi krok, potrzebny jest workflow</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Job bez procesu</b></div><p>W Camundzie każde zadanie dla workera jest częścią instancji procesu, więc nawet pojedyncze zadanie techniczne wymaga modelu z jednym zadaniem serwisowym. Samodzielna aktywność to w Temporalu odpowiednik joba, który istnieje bez procesu: ma ponawianie i trwałość silnika, ale nie ma modelu ani instancji.</p></aside>
"""),
("Priorytety", r"""
<p>Domyślnie zadania w kolejce są wydawane workerom mniej więcej w kolejności dodania. Gdy workerów brakuje, pilne zadania czekają za długą serią nocnych zadań wsadowych. Priorytet to liczba od 1 do 5, przy czym mniejsza liczba oznacza pilniejsze zadanie, a zadanie bez klucza dostaje środek skali, czyli 3. Priorytet ustawia się w opcjach aktywności, samodzielnej aktywności albo workflow:</p>
""" + code('java', C['PRIO']) + r"""
<p>Test: bez działającego workera dodajemy najpierw sześć zadań wsadowych z kluczem 5, potem trzy pilne z kluczem 1, potem trzy zwykłe z kluczem 3. Następnie startuje worker z jednym miejscem na aktywności i zapisuje kolejność, w jakiej dostaje zadania:</p>
""" + code('text', C['PRIO_OUT']) + r"""
<p>Na serwerze deweloperskim z domyślnymi ustawieniami kolejność wyglądała na losową, choć priorytety działały. Każda kolejka jest podzielona na cztery partycje, bo tyle wynosi domyślna wartość <code>matching.numTaskqueueReadPartitions</code> i <code>matching.numTaskqueueWritePartitions</code> w kodzie serwera. Zadania rozkładają się na partycje, priorytety obowiązują wewnątrz każdej z nich, a worker pyta losową partycję. Po uruchomieniu drugiego serwera z jedną partycją kolejność była dokładnie taka, jak wynika z kluczy: najpierw wszystkie pilne, potem zwykłe, na końcu wsadowe, a wewnątrz poziomu w kolejności dodania.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Priorytet to nie gwarancja kolejności</b></div><p>Przy wielu partycjach i wielu workerach priorytet przesuwa pilne zadania do przodu statystycznie, a nie ściśle. To wystarcza, żeby nocny wsad nie blokował zamówień klientów, ale nie zastąpi logiki biznesowej, która wymaga ścisłej kolejności. Taką kolejność trzeba zapewnić w workflow, na przykład wykonując kroki jeden po drugim.</p></aside>
"""),
("Sprawiedliwy podział", r"""
<p>Priorytet rozwiązuje problem pilności, ale nie problem hałaśliwego sąsiada. Jeśli jeden klient w systemie wielu najemców wrzuci do kolejki tysiąc zadań, pozostali klienci z tym samym priorytetem czekają, aż wszystkie się wykonają. Klucz sprawiedliwości, czyli <em>fairness key</em>, mówi serwerowi, do kogo należy zadanie, a serwer wydaje zadania na zmianę, po równo dla każdego klucza w obrębie jednego poziomu priorytetu:</p>
""" + code('java', C['FAIR']) + r"""
<p>Najemca A dodał dwanaście zadań, potem B i C po trzy, wszystkie z kluczem priorytetu 3:</p>
""" + code('text', C['FAIR_OUT']) + r"""
<p>Bez sprawiedliwego podziału B i C czekały na wszystkie zadania A. Po włączeniu go zadania szły na zmianę A, B, C, a gdy B i C się skończyły, A dostało resztę. Waga pozwala dać niektórym kluczom większy udział, na przykład klientom w droższym planie.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Sprawiedliwy podział trzeba włączyć</b></div><p>W serwerze 1.32 priorytety działają od razu, bo nowy mechanizm dopasowywania zadań jest domyślnie włączony. Sprawiedliwy podział wymaga ustawienia <code>matching.enableFairness=true</code> w konfiguracji dynamicznej, domyślnie wyłączonego w kodzie serwera. Bez tego klucz sprawiedliwości jest zapisywany, ale ignorowany, co w testach wygląda jak zwykła kolejka.</p></aside>
"""),
("Routing na konkretnego workera", r"""
<p>Czasem kilka kroków musi wykonać się na tej samej maszynie: pierwszy pobiera duży plik na lokalny dysk, drugi go przetwarza, trzeci sprząta. Temporal nie ma do tego osobnej funkcji, bo wystarcza mu to, co już znamy: kolejka zadań to tylko nazwa, a workflow może wybrać ją dla każdej aktywności. Każdy proces workera nasłuchuje na kolejce wspólnej i na własnej, unikalnej kolejce, a pierwsza aktywność zwraca nazwę tej drugiej:</p>
""" + code('java', C['ROUTE']) + code('text', C['ROUTE_OUT']) + r"""
<p>Dwa procesy workerów obsłużyły po dwa importy, a przetwarzanie zawsze trafiło na tę samą maszynę, na której wcześniej pobrano plik. Nazwa kolejki trafia do historii jako wynik pierwszej aktywności, więc przy odtwarzaniu workflow wybierze tę samą kolejkę.</p>
<ol>
<li>Gdy maszyna z plikiem padnie, zadanie na jej kolejce nie zostanie odebrane. Ustaw na takich aktywnościach <code>ScheduleToStartTimeout</code>, a w workflow po przekroczeniu czasu zacznij od nowa od pobrania na innej maszynie.</li>
<li>Ten sam wzorzec służy do kierowania zadań na maszyny z GPU, do konkretnego regionu albo do workera z dostępem do określonej sieci. Wtedy zamiast kolejki na maszynę wystarczy kolejka na rodzaj maszyny.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Kolejka to adres, nie typ pracy</b></div><p>Kolejki projektuj według tego, kto może wykonać zadanie, a nie według rodzaju zadania. Osobna kolejka ma sens, gdy zadania potrzebują innych zasobów, innych limitów albo innej maszyny. Dzielenie kolejek na każdy typ aktywności tylko mnoży workery i utrudnia skalowanie.</p></aside>
"""),
],
quiz=[
("Czym jest samodzielna aktywność?", ["Aktywnością lokalną", "Aktywnością uruchamianą wprost z klienta, z ponawianiem i limitami, bez workflow", "Aktywnością bez workera", "Workflow bez aktywności"], 1, "Dostępna produkcyjnie od 15 września 2026."),
("Dlaczego wywołanie ActivityClient z parametrem int się nie udało?", ["Serwer nie obsługuje liczb", "Klient wywołuje referencję metody na atrapie z null, a null nie da się rozpakować do int", "Brak workera", "Zły limit czasu"], 1, "Rozwiązaniem jest Integer."),
("Co się stało przy drugim starcie aktywności o tym samym identyfikatorze, gdy pierwsza wciąż trwała?", ["Powstała druga", "Błąd activity execution already started", "Pierwsza została anulowana", "Nic"], 1, "Po zakończeniu identyfikator można użyć ponownie."),
("Który klucz priorytetu jest najpilniejszy?", ["5", "3", "1", "0"], 2, "Mniejsza liczba to wyższy priorytet; domyślnie 3."),
("Dlaczego na domyślnym serwerze kolejność wyglądała na losową?", ["Priorytety nie działały", "Kolejka ma 4 partycje, priorytet obowiązuje w każdej z nich, a worker pyta losową", "Worker miał za dużo miejsc", "Błąd SDK"], 1, "Z jedną partycją kolejność była dokładna."),
("Co daje klucz sprawiedliwości?", ["Wyższy priorytet", "Wydawanie zadań na zmianę dla różnych kluczy w obrębie poziomu priorytetu", "Szyfrowanie", "Osobną kolejkę"], 1, "Chroni przed hałaśliwym sąsiadem."),
("Co trzeba zrobić, żeby sprawiedliwy podział działał w serwerze 1.32?", ["Nic", "Włączyć matching.enableFairness w konfiguracji dynamicznej", "Kupić Cloud", "Zmienić SDK"], 1, "Domyślnie klucz jest ignorowany."),
("Jak wykonać kilka aktywności na tej samej maszynie?", ["Nie da się", "Worker nasłuchuje na własnej kolejce, a pierwsza aktywność zwraca jej nazwę dla kolejnych", "Aktywnością lokalną zawsze", "Przez sygnał"], 1, "Nazwa kolejki trafia do historii jako wynik."),
],
)
