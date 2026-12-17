import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm12_code.py'))
code = C['code']

M = dict(
n=12, t="Reguły Drools", short="Reguły Drools", track="Reguły i decyzje",
intro="Tabela DMN wystarcza, dopóki decyzja jest jedną tabelą albo kilkoma prostymi wyrażeniami. Gdy wynik powstaje z wielu niezależnych reguł, które dokładają punkty, oznaczają obiekty i odpalają kolejne reguły, wygodniej jest sięgnąć po Drools, czyli silnik reguł, z którego wyrósł jBPM. W Apache KIE reguły zamyka się w jednostkach reguł, a generator robi z ich zapytań endpointy REST. W tym module budujemy ocenę ryzyka zamówienia, uruchamiamy ją z REST, z procesu i z własnego kodu, i sprawdzamy, jak jedna źle napisana reguła potrafi kręcić się przez 26 sekund.",
lessons=[
("Jednostka reguł i plik DRL", r"""
<p>Silnik reguł przychodzi w tym samym artefakcie co DMN w module 11, więc pom się nie zmienia:</p>
""" + code('xml', C['POM']) + r"""
<p>Reguły będą pracować na zwykłej klasie zamówienia. Dwa ostatnie pola wypełnią reguły:</p>
""" + code('java', C['ORDER']) + r"""
<p>Jednostka reguł to klasa, która mówi, na jakich danych reguły pracują. Każde pole typu <code>DataStore</code> jest źródłem faktów, a zwykłe pole, tu <code>highScore</code>, staje się parametrem, którego reguły mogą używać w warunkach:</p>
""" + code('java', C['UNIT']) + r"""
<p>Plik DRL deklaruje, do której jednostki należy, i zawiera reguły. Każda ma część <code>when</code> z warunkiem i część <code>then</code> z akcją:</p>
""" + code('text', C['RULES']) + r"""
<ol>
<li><strong><code>/orders[ ... ]</code> to ścieżka OOPath.</strong> Wskazuje źródło danych z jednostki i filtruje jego elementy. Reguła odpala się osobno dla każdego zamówienia, które spełnia warunek.</li>
<li><strong><code>modify</code> mówi silnikowi, że fakt się zmienił.</strong> Silnik ponownie sprawdza reguły, których warunki mogą od tej zmiany zależeć. Dlatego reguły <em>High risk</em> i <em>Low risk</em> widzą punkty dodane przez trzy pierwsze reguły.</li>
<li><strong>Kolejność w pliku nie ma znaczenia.</strong> Reguły nie są listą kroków, tylko zbiorem warunków. O tym, która odpali się pierwsza, decyduje silnik, a nie pozycja w pliku.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Tylko DMN</b></div><p>Camunda 7 i 8 mają wbudowany wyłącznie silnik DMN. Kto potrzebował reguł w stylu Drools, wywoływał je z delegata albo workera jako zwykłą bibliotekę. W Apache KIE silnik reguł jest częścią tej samej usługi co procesy, a zadanie reguł biznesowych potrafi uruchomić jednostkę bez kodu klejącego.</p></aside>
"""),
("Zapytania jako endpointy REST", r"""
<p>Wynik reguł odczytuje się zapytaniami. W tym samym pliku DRL dodałem dwa:</p>
""" + code('text', C['QUERIES']) + r"""
<p>Przy budowaniu generator zrobił z każdego zapytania osobny endpoint, nazwany od zapytania w zapisie z myślnikami. Usługa wystartowała w niecałą sekundę:</p>
""" + code('text', C['GENERATED']) + r"""
<p>Ciało żądania to pola jednostki: tablica <code>orders</code> i opcjonalnie <code>highScore</code>. Każde żądanie tworzy nową jednostkę, wrzuca do niej fakty, odpala wszystkie reguły i dopiero wtedy wykonuje zapytanie:</p>
""" + code('text', C['QUERY_RUN']) + r"""
<table>
<thead><tr><th>Zamówienie</th><th>Reguły, które dodały punkty</th><th>Wynik</th></tr></thead>
<tbody>
<tr><td>A: 1500, PL, nowy klient</td><td><em>Large amount</em> (40), <em>New customer</em> (30)</td><td>70, high</td></tr>
<tr><td>B: 200, PL</td><td>żadna</td><td>0, low</td></tr>
<tr><td>C: 50, XX, nowy klient</td><td><em>New customer</em> (30), <em>Risky country</em> (50)</td><td>80, high</td></tr>
</tbody>
</table>
<p>Ostatnie wywołanie podniosło próg do 90, więc żadne zamówienie nie dostało oceny <code>high</code>. Parametr jednostki działa więc jak ustawienie, które klient może zmienić przy każdym żądaniu. Warto też zauważyć, że kolejność wyników <code>all-orders</code> nie odpowiada kolejności w żądaniu: zapytanie zwraca zbiór, a nie listę.</p>
<div class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Wygenerowany endpoint przyjmuje dowolny próg</b></div><p>Pole <code>highScore</code> jest zwykłym polem jednostki, więc każdy klient endpointu może je nadpisać. Jeśli próg jest decyzją biznesową, a nie parametrem dla klienta, trzymaj go w regule albo wywołuj jednostkę z własnego kodu, jak w ostatniej lekcji.</p></div>
"""),
("Łańcuch reguł i pętle", r"""
<p>Reguła <em>Large amount</em> zmienia punkty, a <code>modify</code> każe silnikowi sprawdzić reguły jeszcze raz. Mogłoby się wydawać, że ta sama reguła odpali się wtedy ponownie, bo kwota nadal przekracza 1000. Tak się nie stało, bo Drools domyślnie śledzi, które pola obiektu zmieniła akcja. Ponownie sprawdza tylko warunki na tych polach, a warunek tej reguły dotyczy tylko kwoty.</p>
<p>Wystarczy jednak dopisać do warunku pole, które reguła sama zmienia:</p>
""" + code('text', C['LOOP1']) + r"""
""" + code('text', C['LOOP1_RUN']) + r"""
<p>Zamiast 70 punktów zamówienie dostało 150. Po każdym dodaniu 40 punktów warunek <code>score &lt; 100</code> był sprawdzany od nowa i dopóki był spełniony, reguła odpalała się jeszcze raz. Pętla zatrzymała się sama dopiero po przekroczeniu 100. Gorzej, gdy warunek nigdy nie przestaje być prawdziwy:</p>
""" + code('text', C['LOOP2_RUN']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Pętla bez końca kończy się dopiero przepełnieniem</b></div><p>Z warunkiem <code>score &gt;= 0</code> reguła dodawała punkty, aż liczba typu <code>int</code> przekroczyła zakres i stała się ujemna. Trwało to 26 sekund, a jeden rdzeń procesora był w tym czasie zajęty. Health check odpowiadał <code>UP</code>, a inne żądania obsługiwane były normalnie, więc z zewnątrz problem wyglądał jak wolny endpoint. Odpowiedź przyszła z kodem 200 i punktami -2147483586.</p></div>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Reguła nie powinna zmieniać tego, co sprawdza</b></div><p>Jeśli reguła musi zmienić pole ze swojego warunku, dodaj warunek, który po zmianie przestaje być spełniony, na przykład znacznik „już policzone”. Przy każdej nowej regule zapytaj, czy jej akcja może znowu uczynić warunek prawdziwym.</p></aside>
"""),
("Reguły uruchamiane z procesu", r"""
<p>Proces <code>risk</code> ma zmienną <code>order</code>, zadanie reguł <em>Score order</em> i bramkę, która kieruje zamówienia wysokiego ryzyka do ręcznego sprawdzenia. Zadanie reguł wskazuje jednostkę w atrybucie <code>drools:ruleFlowGroup</code> z przedrostkiem <code>unit:</code>:</p>
""" + code('xml', C['BPMN']) + r"""
<ol>
<li><strong>Nazwa wejścia to nazwa źródła danych w jednostce.</strong> Wejście nazywa się <code>orders</code>, tak jak pole <code>DataStore</code>. Obiekt ze zmiennej procesu trafia do tego źródła jako fakt.</li>
<li><strong>Zadanie nie ma wyjść.</strong> Reguły zmieniają obiekt w miejscu, a zmienna procesu wskazuje na ten sam obiekt, więc po zadaniu ma już punkty i ocenę.</li>
<li><strong>Każde wykonanie zadania to nowa jednostka.</strong> Drugie zamówienie dostało 0 punktów, a nie punkty doliczone do poprzedniego. Instancje procesu nie dzielą faktów.</li>
</ol>
""" + code('text', C['PROC_RUN']) + r"""
<p>Zmienna <code>order</code> nie ma tu oznaczenia <code>input</code>, więc odpowiedź pokazuje ją razem z wynikiem reguł. Pomyłkę w nazwie wejścia silnik wykrywa przy budowaniu. Tak wygląda błąd, gdy wejście nazywa się <code>order</code> zamiast <code>orders</code>:</p>
""" + code('text', C['PROC_ERR']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Błąd przy budowaniu zamiast przy wdrożeniu</b></div><p>W Camundzie zła nazwa decyzji w zadaniu reguł wychodzi dopiero, gdy instancja dotrze do tego zadania, i kończy się błędem albo incydentem. Tutaj proces i reguły są kompilowane razem, więc niezgodność nazw zatrzymuje budowanie, zanim cokolwiek trafi na serwer.</p></aside>
"""),
("Reguły z własnego kodu", r"""
<p>Jednostkę można też uruchomić z dowolnego beana. Wstrzykujesz <code>RuleUnit</code> dla swojej klasy danych, tworzysz instancję z faktami, odpalasz reguły i odpytujesz wynik:</p>
""" + code('java', C['JAVA']) + r"""
""" + code('text', C['JAVA_RUN']) + r"""
<p>Metoda <code>fire()</code> zwraca liczbę odpalonych reguł. Dla zamówienia A odpaliły się trzy reguły dodające punkty i <em>High risk</em>, dla B tylko <em>Low risk</em>. Instancję zamyka <code>try</code> z zasobami, bo każda trzyma własną pamięć faktów.</p>
<table>
<thead><tr><th>Sposób uruchomienia</th><th>Kiedy pasuje</th></tr></thead>
<tbody>
<tr><td>Wygenerowany endpoint zapytania</td><td>Inna usługa potrzebuje wyniku reguł i może przesłać wszystkie fakty w jednym żądaniu</td></tr>
<tr><td>Zadanie reguł w procesie</td><td>Wynik decyduje o dalszej drodze procesu, a fakty są w zmiennych instancji</td></tr>
<tr><td>Własny kod z <code>RuleUnit</code></td><td>Potrzebujesz kontroli: stałych parametrów, liczby odpaleń, kilku zapytań, własnego formatu odpowiedzi</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>DMN dla decyzji, DRL dla wnioskowania</b></div><p>Jeśli decyzję da się pokazać analitykowi jako tabelę, wybierz DMN: jest standardem, ma edytory i czytają ją Camunda, Flowable i Apache KIE. Po DRL sięgaj, gdy reguły dokładają się do siebie, zmieniają fakty i odpalają kolejne reguły, czyli tam, gdzie tabela musiałaby mieć dziesiątki kolumn.</p></aside>
"""),
],
quiz=[
("Czym jest pole typu DataStore w jednostce reguł?", ["Tabelą w bazie danych", "Źródłem faktów, po którym chodzą ścieżki OOPath", "Wynikiem zapytania", "Kolejką Kafki"], 1, "Reguły piszą /orders[...] i filtrują jego elementy."),
("Jaki endpoint powstał z zapytania HighRisk?", ["GET /queries/HighRisk", "POST /high-risk i POST /high-risk/first", "POST /RiskUnit", "Żaden, trzeba go napisać"], 1, "Nazwa zapytania w zapisie z myślnikami."),
("Dlaczego reguła Large amount nie odpaliła się ponownie po zmianie punktów?", ["Ma no-loop", "Drools sprawdza ponownie tylko warunki na zmienionych polach", "Reguły odpalają się raz", "Przez kolejność w pliku"], 1, "Jej warunek dotyczył tylko kwoty."),
("Co się stało, gdy reguła z warunkiem score >= 0 dodawała punkty?", ["Błąd kompilacji", "Pętla trwała 26 s, aż int się przepełnił", "Silnik przerwał po 1000 odpaleń", "Health check zwrócił DOWN"], 1, "Odpowiedź przyszła z kodem 200 i ujemnymi punktami."),
("Jak zadanie reguł w procesie wskazuje jednostkę?", ["decisionRef", "drools:ruleFlowGroup z przedrostkiem unit:", "Nazwą pliku DRL", "Wejściem namespace"], 1, "Implementacja to http://www.jboss.org/drools/rule."),
("Co stało się, gdy wejście zadania nazywało się order zamiast orders?", ["Fakty zostały pominięte", "Build przerwał się z Unknown variable 'order'", "Błąd 500 w runtime", "Nic"], 1, "Proces i reguły są kompilowane razem."),
("Co zwraca metoda fire() instancji jednostki?", ["Wynik zapytania", "Liczbę odpalonych reguł", "Listę faktów", "Nic"], 1, "Dla zamówienia A było to 4."),
],
)
