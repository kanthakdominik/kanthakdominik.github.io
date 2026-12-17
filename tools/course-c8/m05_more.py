import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


FEEL_PY = """
import json, urllib.request, urllib.error

def ev(expr, variables=None, scope=None):
    body = {"expression": expr}
    if variables is not None: body["variables"] = variables
    if scope: body["scopeKey"] = scope          # a process or element instance key
    req = urllib.request.Request("http://localhost:8080/v2/expression/evaluation",
                                 json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        r = json.load(urllib.request.urlopen(req))
        return json.dumps(r["result"], ensure_ascii=False), r["warnings"]
    except urllib.error.HTTPError as e:
        return f"HTTP {e.code} {json.loads(e.read())['title']}", []
"""

L1_RUN = """
charge-card                    -> "charge-card"
= "charge-card"                -> "charge-card"
=paymentType + "-worker"       -> null   ! No variable found with name 'paymentType';
                                           Can't add '"-worker"' to 'null'
=amount > 1000                 -> null   ! No variable found with name 'amount';
                                           Can't compare 'null' with '1000'
# the same two with variables {"paymentType": "card", "amount": 1500}
=paymentType + "-worker"       -> "card-worker"
=amount > 1000                 -> true
"""

L1_SCOPE = """
# scopeKey = the running instance of "pay" from module 4
=order                  -> {"id": "A-7", "total": 129.9, "customer": "Ola", "paymentId": "PAY-881"}
=order.total * 1.23     -> 159.777
=order.paymentId        -> "PAY-881"
=amount                 -> null   ! No variable found with name 'amount'
"""

L2_RUN = """
=1 = 1                                         -> true
=1 == 1                                        -> HTTP 400: failed to parse expression '1 == 1'
='abc'                                         -> HTTP 400: failed to parse expression ''abc''
=[10,20,30][1]                                 -> 10
=[10,20,30][-1]                                -> 30
=[10,20,30][0]                                 -> null
=[10,20,30][4]                                 -> null
=10 / 3                                        -> 3.3333333333333335
=0.1 + 0.2                                     -> 0.3
=1 / 0                                         -> null   ! Can't divide '1' by '0'
="A-" + 1                                      -> null   ! Can't add '1' to '"A-"'
="A-" + string(1)                              -> "A-1"
=date("2026-12-31") + duration("P2M")          -> "2027-02-28"
=date("2026-12-08") - date("2026-01-01")       -> "P341D"
=years and months duration(date("2020-03-15"), date("2026-12-08"))  -> "P6Y8M"
="2026-12-9" < "2026-12-10"                    -> false
=date("2026-12-09") < date("2026-12-10")       -> true
=date("2026-12-9")                             -> null
"""

L3_VARS = """
{"items": [{"sku": "A", "price": 120, "qty": 1},
           {"sku": "B", "price": 40,  "qty": 3},
           {"sku": "C", "price": 250, "qty": 2}],
 "scores": [95, 72, 51],
 "order": {"id": "A-7", "total": 129.9}}
"""

L3_RUN = """
=items[price > 100].sku                              -> ["A", "C"]
=items.price                                         -> [120, 40, 250]
=for i in items return i.price * i.qty               -> [120, 120, 500]
=sum(for i in items return i.price * i.qty)          -> 740
=some x in scores satisfies x > 90                   -> true
=every x in scores satisfies x >= 60                 -> false
=sort(items, function(a, b) a.price < b.price).sku   -> ["B", "A", "C"]
=index of(scores, 72)                                -> [2]
=list contains(items.sku, "B")                       -> true
=context put(order, "status", "PAID")                -> {"id": "A-7", "total": 129.9, "status": "PAID"}
=context merge(order, {total: 150, currency: "PLN"}) -> {"id": "A-7", "total": 150, "currency": "PLN"}
=items[sku = "X"]                                    -> []
=items[sku = "X"][1].price                           -> null   ! No context entry found with key
                                                                 'price'. The context is null
"""

L4_RUN = """
# variables: {"customer": {"name": "Ola"}}, no riskScore
=riskScore > 70                              -> null   ! No variable found with name 'riskScore'
=riskScore <= 70                             -> null
=not(riskScore > 70)                         -> null
=if riskScore > 70 then "manual" else "auto" -> "auto" ! Expected boolean but found 'null'
=riskScore = null                            -> true
=get or else(riskScore, 100) > 70            -> true
=customer.address.city                       -> null   ! No context entry found with key 'address'.
                                                         Available keys: 'name'
="5" > 3                                     -> null   ! Can't compare '"5"' with '3'
=true and null                               -> null
=false and null                              -> false
"""

L4_PROCESS = """
# gateway "Ryzyko?" with =riskScore > 70 and =riskScore <= 70, started without riskScore
g      EXTRACT_VALUE_ERROR Expected result of the expression 'riskScore <= 70' to be 'BOOLEAN',
       but was 'NULL'. [NO_VARIABLE_FOUND] No variable found with name 'riskScore'
       [NOT_COMPARABLE] Can't compare 'null' with '70'

# script task: =assert(riskScore, riskScore != null, "riskScore missing: scoring worker did not set it")
check  EXTRACT_VALUE_ERROR Assertion failure on evaluate the expression 'assert(riskScore, ...)':
       riskScore missing: scoring worker did not set it
"""

L4_DEFINED = """
# instance started with {"x": null}; y does not exist
=is defined(x)    -> false
=x = null         -> true
=is defined(y)    -> false   ! No variable found with name 'y'
"""

L5_RUN = """
=get or else(null, "brak")                   -> "brak"
=is empty([])                                -> true
=is blank("  ")                              -> true
=extract("FV/2026/12/0042", "[0-9]+")        -> ["2026", "12", "0042"]
=partition([1,2,3,4,5], 2)                   -> [[1, 2], [3, 4], [5]]
=uuid()                                      -> "01a2850f-b038-7e71-80f0-acd69ec3daa5"
=trim("  A-7  ")                             -> "A-7"
=to base64("Camunda")                        -> "Q2FtdW5kYQ=="
=duplicate values([1,2,2,3,3])               -> [2, 3]
=last day of month(date("2026-02-10"))       -> "2026-02-28"
=round half up(2.345, 2)                     -> 2.35
=matches("A-17", "^[A-Z]-[0-9]+$")           -> true
"""

FEELIN = """
// node, feelin 8.7.0: the same expressions as in the browser
get or else(riskScore, 100)            -> ERROR Unrecognized token in <Disjunction>
is defined(riskScore)                  -> null  ! Variable 'is defined' not found
is empty([])                           -> null  ! Variable 'is empty' not found
extract("FV/2026/12/0042", "[0-9]+")   -> null  ! Variable 'extract' not found
partition([1,2,3], 2)                  -> null  ! Variable 'partition' not found
uuid()                                 -> null  ! Variable 'uuid' not found
items[price > 100]                     -> [{"price":120}]
string join(["a","b"], ", ")           -> "a, b"
0.1 + 0.2                              -> 0.30000000000000004
"""

PL = [
# 1 ─ Gdzie i jak pisze się FEEL
r"""
<h3>Wyrażenia sprawdzane na klastrze</h3>
<p>W wersji 8.10 REST API ma endpoint <code>/v2/expression/evaluation</code>, który oblicza wyrażenie FEEL tym samym silnikiem, którego używa Zeebe. To najwygodniejsze miejsce do nauki i do sprawdzania wyrażeń przed wpisaniem ich do modelu. Cały moduł korzysta z małej funkcji pomocniczej:</p>
""" + code('python', FEEL_PY) + r"""
<p>Najpierw przykłady z tabeli powyżej, za pierwszym razem bez zmiennych, a potem ze zmiennymi przekazanymi w żądaniu:</p>
""" + code('text', L1_RUN) + r"""
<ol>
<li><strong>Tekst bez znaku równości jest stałą.</strong> Wynik jest napisem „charge-card”, tak samo jak przy wyrażeniu w cudzysłowie.</li>
<li><strong>Brak zmiennej nie przerywa obliczenia.</strong> Wyrażenie zwraca null i dołącza ostrzeżenia, które mówią, której zmiennej zabrakło i która operacja się nie udała.</li>
<li><strong>Ze zmiennymi wszystko działa.</strong> Ten sam napis daje <code>card-worker</code>, a warunek <code>true</code>.</li>
</ol>
<p>Najciekawsza możliwość to parametr <code>scopeKey</code>. Podany klucz instancji sprawia, że wyrażenie widzi jej zmienne, więc można sprawdzić warunek na żywych danych, zanim wpisze się go do nowej wersji modelu. Tak wygląda instancja procesu <code>pay</code> z modułu 4, która wciąż czeka na drugim zadaniu:</p>
""" + code('text', L1_SCOPE) + r"""
<p>Zmienna <code>amount</code> była zmienną lokalną zadania płatności i zniknęła razem z nim, więc w zakresie instancji jej nie ma. To dobry sposób, żeby przekonać się, jakie zmienne naprawdę są dostępne w danym miejscu procesu.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Testuj warunek na prawdziwej instancji</b></div><p>Gdy w Operate widzisz instancję, która poszła nie tą gałęzią, wywołaj ewaluację warunku z kluczem tej instancji. W kilka sekund zobaczysz wartość i ostrzeżenia, bez wdrażania czegokolwiek i bez zgadywania, jakie zmienne miała.</p></aside>
""",
# 2 ─ Typy danych i podstawowa składnia
r"""
<h3>Składnia sprawdzona na silniku</h3>
<p>Wszystkie przykłady z tej lekcji i kilka dodatkowych policzył silnik w klastrze 8.10:</p>
""" + code('text', L2_RUN) + r"""
<table>
<thead><tr><th>Obserwacja</th><th>Co z niej wynika</th></tr></thead>
<tbody>
<tr><td><code>==</code> i pojedyncze cudzysłowy dają błąd składni 400</td><td>to jedyne błędy, które wychodzą od razu; wdrożenie modelu z takim warunkiem też się nie uda</td></tr>
<tr><td>indeks 0 i indeks poza listą dają null</td><td>pomyłka o jeden nie rzuca wyjątku, tylko po cichu daje pusty wynik</td></tr>
<tr><td><code>0.1 + 0.2</code> daje dokładnie 0.3</td><td>FEEL liczy na liczbach dziesiętnych, nie zmiennoprzecinkowych, więc kwoty się nie rozjeżdżają</td></tr>
<tr><td>dzielenie przez zero i napis plus liczba dają null</td><td>błędy typów i arytmetyki nie przerywają obliczenia</td></tr>
<tr><td>31 grudnia plus dwa miesiące to 28 lutego</td><td>arytmetyka dat przycina do ostatniego dnia miesiąca</td></tr>
<tr><td>napis „2026-12-9” jest „większy” niż „2026-12-10”</td><td>napisy porównuje się znak po znaku; daty porównuj tylko jako daty</td></tr>
<tr><td><code>date("2026-12-9")</code> daje null</td><td>funkcja <code>date</code> wymaga dwucyfrowego dnia i miesiąca</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Porównanie dat zapisanych jako napisy</b></div><p>Gdy daty mają pełny format ISO z zerami, porównanie napisów przypadkiem daje dobry wynik, dlatego błąd długo pozostaje niewidoczny. Wystarczy jeden system, który wyśle „2026-12-9”, żeby warunek zaczął się mylić. Zamieniaj napisy na daty funkcją <code>date()</code> i sprawdzaj wynik na null.</p></aside>
""",
# 3 ─ Listy i konteksty bez pętli
r"""
<h3>Operacje na listach na prawdziwych danych</h3>
<p>Wyrażenia z tabeli sprawdziliśmy na małym zamówieniu z trzema pozycjami i liście ocen:</p>
""" + code('json', L3_VARS) + code('text', L3_RUN) + r"""
<ol>
<li><strong>Filtr i ścieżka łączą się w jedno wyrażenie.</strong> <code>items[price &gt; 100].sku</code> najpierw wybiera pozycje, a potem z każdej bierze kod.</li>
<li><strong><code>for</code> zwraca listę, a <code>sum</code> ją sumuje.</strong> Wartość zamówienia 740 powstaje bez pętli w kodzie workera.</li>
<li><strong>Sortowanie przyjmuje funkcję porównującą.</strong> Funkcja mówi, kiedy pierwszy element ma być przed drugim; tutaj tańsze przed droższymi.</li>
<li><strong>Indeksy w wynikach liczą się od 1.</strong> <code>index of</code> zwraca listę pozycji, bo wartość może wystąpić kilka razy.</li>
<li><strong><code>context merge</code> nadpisuje istniejące pola.</strong> Kwota zmieniła się na 150, a waluta doszła jako nowe pole.</li>
<li><strong>Pusty filtr i dalsza ścieżka dają null z ostrzeżeniem.</strong> To typowy objaw literówki w kodzie produktu: wyrażenie nie zgłasza błędu, tylko traci wartość.</li>
</ol>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Liczenie w mapowaniu zamiast osobnego workera</b></div><p>Sumy, filtry i przekształcenia list mieszczą się w mapowaniach wejścia i wyjścia. Osobny worker tylko po to, żeby policzyć wartość zamówienia, dodaje job, sieć i kod do utrzymania. Zostaw workerom pracę z systemami zewnętrznymi, a proste obliczenia na danych procesu rób w FEEL.</p></aside>
""",
# 4 ─ Null i brakujące wartości
r"""
<h3>Null krok po kroku</h3>
<p>Scenariusz z tej lekcji, w którym worker nie ustawił <code>riskScore</code>, sprawdziliśmy najpierw na pojedynczych wyrażeniach:</p>
""" + code('text', L4_RUN) + r"""
<p>Dwa wyniki zasługują na uwagę. Wyrażenie <code>if</code> z warunkiem null wybrało gałąź <code>else</code>, więc brak oceny ryzyka cicho zamienił się w akceptację automatyczną. Z kolei <code>false and null</code> daje <code>false</code>, a <code>true and null</code> daje null, co wynika z logiki trójwartościowej. Teraz ten sam brak zmiennej w procesie:</p>
""" + code('text', L4_PROCESS) + r"""
<p>Bramka zatrzymała się z incydentem <code>EXTRACT_VALUE_ERROR</code>, a nie <code>CONDITION_ERROR</code> z modułu 4: warunek, który daje null, sam jest błędem, zanim silnik zdąży sprawdzić pozostałe przepływy. Komunikat zawiera ostrzeżenia FEEL, więc od razu widać, której zmiennej zabrakło. Asercja w zadaniu skryptowym tuż po workerze daje incydent z naszym własnym komunikatem i w miejscu, które wskazuje przyczynę.</p>
""" + code('text', L4_DEFINED) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b><code>is defined</code> nie odróżnia null od braku</b></div><p>Zmienna, która istnieje, ale ma wartość null, dla <code>is defined</code> jest niezdefiniowana. Różnicę widać tylko w ostrzeżeniach: dla brakującej zmiennej pojawia się „No variable found”, dla zmiennej null nie. Jeśli logika procesu ma odróżniać „worker zwrócił null” od „worker niczego nie zwrócił”, przekaż to osobną zmienną, na przykład flagą statusu.</p></aside>
""",
# 5 ─ Funkcje rozszerzeń Camundy
r"""
<h3>Rozszerzenia na silniku i w przeglądarce</h3>
<p>Na klastrze 8.10 wszystkie funkcje z tabeli działają tak, jak opisuje dokumentacja:</p>
""" + code('text', L5_RUN) + r"""
<p>Ostrzeżenie o formularzach sprawdziliśmy, uruchamiając te same wyrażenia w bibliotece <code>feelin</code>, której używa przeglądarka:</p>
""" + code('text', FEELIN) + r"""
<table>
<thead><tr><th>Wyrażenie</th><th>Silnik (Scala)</th><th>Przeglądarka (feelin)</th></tr></thead>
<tbody>
<tr><td><code>get or else</code></td><td>działa</td><td>błąd składni</td></tr>
<tr><td><code>is defined</code>, <code>is empty</code>, <code>extract</code>, <code>partition</code>, <code>uuid</code></td><td>działają</td><td>null z ostrzeżeniem „not found”</td></tr>
<tr><td>filtry, <code>sum</code>, <code>string join</code></td><td>działają</td><td>działają</td></tr>
<tr><td><code>0.1 + 0.2</code></td><td>0.3</td><td>0.30000000000000004</td></tr>
</tbody>
</table>
<p>Funkcja <code>get or else</code> nie tylko nie istnieje w przeglądarce, ale psuje parsowanie całego wyrażenia, bo słowo <code>or</code> jest operatorem. Pozostałe rozszerzenia dają po cichu null. Do tego dochodzi arytmetyka: przeglądarka liczy na liczbach zmiennoprzecinkowych, więc suma kwot w formularzu może się różnić od tej samej sumy policzonej w procesie.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Ten sam FEEL, dwa zestawy reguł</b></div><p>Wyrażenia w formularzach pisz z funkcji standardu DMN i sprawdzaj w podglądzie formularza. Kwoty, które mają się zgadzać co do grosza, licz w procesie, a w formularzu tylko je wyświetlaj. W mapowaniach i warunkach procesu możesz swobodnie używać rozszerzeń Camundy.</p></aside>
""",
]

EN = [
# 1
r"""
<h3>Expressions checked on the cluster</h3>
<p>In 8.10 the REST API has an endpoint, <code>/v2/expression/evaluation</code>, that evaluates a FEEL expression with the same engine Zeebe uses. It is the most convenient place to learn and to check expressions before putting them into a model. The whole module uses a small helper function:</p>
""" + code('python', FEEL_PY) + r"""
<p>First, the examples from the table above, once without variables and then with variables passed in the request:</p>
""" + code('text', L1_RUN) + r"""
<ol>
<li><strong>Text without an equals sign is a constant.</strong> The result is the string “charge-card”, the same as the quoted expression.</li>
<li><strong>A missing variable does not stop evaluation.</strong> The expression returns null with warnings that say which variable was missing and which operation failed.</li>
<li><strong>With variables everything works.</strong> The same string gives <code>card-worker</code>, and the condition gives <code>true</code>.</li>
</ol>
<p>The most interesting option is the <code>scopeKey</code> parameter. Given an instance key, the expression sees that instance's variables, so you can check a condition on live data before writing it into a new model version. This is the instance of the <code>pay</code> process from module 4, still waiting at its second task:</p>
""" + code('text', L1_SCOPE) + r"""
<p>The variable <code>amount</code> was local to the payment task and disappeared with it, so it does not exist in the instance scope. This is a good way to find out which variables are really available at a given point in the process.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Test a condition on a real instance</b></div><p>When Operate shows an instance that took the wrong branch, evaluate the condition with that instance's key. In a few seconds you see the value and the warnings, without deploying anything and without guessing which variables it had.</p></aside>
""",
# 2
r"""
<h3>Syntax checked on the engine</h3>
<p>The engine in an 8.10 cluster evaluated every example from this lesson and a few more:</p>
""" + code('text', L2_RUN) + r"""
<table>
<thead><tr><th>Observation</th><th>What follows from it</th></tr></thead>
<tbody>
<tr><td><code>==</code> and single quotes give a 400 syntax error</td><td>these are the only errors that show at once; deploying a model with such a condition fails too</td></tr>
<tr><td>index 0 and an index past the end give null</td><td>an off-by-one mistake throws nothing and quietly gives an empty result</td></tr>
<tr><td><code>0.1 + 0.2</code> gives exactly 0.3</td><td>FEEL uses decimal numbers, not floating point, so amounts do not drift</td></tr>
<tr><td>division by zero and string plus number give null</td><td>type and arithmetic errors do not stop evaluation</td></tr>
<tr><td>31 December plus two months is 28 February</td><td>date arithmetic clamps to the last day of the month</td></tr>
<tr><td>the string “2026-12-9” is “greater” than “2026-12-10”</td><td>strings compare character by character; compare dates only as dates</td></tr>
<tr><td><code>date("2026-12-9")</code> gives null</td><td>the <code>date</code> function needs a two-digit day and month</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Comparing dates stored as strings</b></div><p>When dates are in full ISO format with leading zeros, comparing strings happens to give the right answer, so the bug stays hidden for a long time. One system that sends “2026-12-9” is enough for the condition to start getting it wrong. Convert strings to dates with <code>date()</code> and check the result for null.</p></aside>
""",
# 3
r"""
<h3>List operations on real data</h3>
<p>We checked the expressions from the table on a small order with three items and a list of scores:</p>
""" + code('json', L3_VARS) + code('text', L3_RUN) + r"""
<ol>
<li><strong>A filter and a path combine into one expression.</strong> <code>items[price &gt; 100].sku</code> first selects items, then takes the code from each.</li>
<li><strong><code>for</code> returns a list, and <code>sum</code> adds it up.</strong> The order value of 740 comes without a loop in worker code.</li>
<li><strong>Sorting takes a comparison function.</strong> The function says when the first element should come before the second; here cheaper before more expensive.</li>
<li><strong>Indexes in results count from 1.</strong> <code>index of</code> returns a list of positions, because a value can occur several times.</li>
<li><strong><code>context merge</code> overwrites existing fields.</strong> The total changed to 150, and the currency was added as a new field.</li>
<li><strong>An empty filter followed by a path gives null with a warning.</strong> This is the typical symptom of a typo in a product code: the expression does not fail, it just loses the value.</li>
</ol>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Compute in a mapping instead of a separate worker</b></div><p>Sums, filters and list transformations fit into input and output mappings. A separate worker just to compute an order value adds a job, a network hop and code to maintain. Leave workers the work with external systems, and do simple calculations on process data in FEEL.</p></aside>
""",
# 4
r"""
<h3>Null step by step</h3>
<p>We first checked this lesson's scenario, where a worker did not set <code>riskScore</code>, on individual expressions:</p>
""" + code('text', L4_RUN) + r"""
<p>Two results deserve attention. The <code>if</code> expression with a null condition took the <code>else</code> branch, so a missing risk score silently turned into automatic approval. And <code>false and null</code> gives <code>false</code> while <code>true and null</code> gives null, which follows from three-valued logic. Now the same missing variable in a process:</p>
""" + code('text', L4_PROCESS) + r"""
<p>The gateway stopped with an <code>EXTRACT_VALUE_ERROR</code> incident, not the <code>CONDITION_ERROR</code> from module 4: a condition that yields null is itself an error before the engine even checks the other flows. The message includes the FEEL warnings, so you immediately see which variable was missing. An assertion in a script task right after the worker gives an incident with our own message, at the place that points to the cause.</p>
""" + code('text', L4_DEFINED) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b><code>is defined</code> does not tell null from missing</b></div><p>A variable that exists but holds null is undefined for <code>is defined</code>. The difference only shows in the warnings: a missing variable produces “No variable found”, a null one does not. If process logic must distinguish “the worker returned null” from “the worker returned nothing”, pass that in a separate variable, for example a status flag.</p></aside>
""",
# 5
r"""
<h3>Extensions on the engine and in the browser</h3>
<p>On an 8.10 cluster every function in the table works as the documentation describes:</p>
""" + code('text', L5_RUN) + r"""
<p>We checked the warning about forms by running the same expressions in the <code>feelin</code> library that the browser uses:</p>
""" + code('text', FEELIN) + r"""
<table>
<thead><tr><th>Expression</th><th>Engine (Scala)</th><th>Browser (feelin)</th></tr></thead>
<tbody>
<tr><td><code>get or else</code></td><td>works</td><td>syntax error</td></tr>
<tr><td><code>is defined</code>, <code>is empty</code>, <code>extract</code>, <code>partition</code>, <code>uuid</code></td><td>work</td><td>null with a “not found” warning</td></tr>
<tr><td>filters, <code>sum</code>, <code>string join</code></td><td>work</td><td>work</td></tr>
<tr><td><code>0.1 + 0.2</code></td><td>0.3</td><td>0.30000000000000004</td></tr>
</tbody>
</table>
<p><code>get or else</code> not only does not exist in the browser, it breaks parsing of the whole expression, because <code>or</code> is an operator. The other extensions silently give null. Then there is arithmetic: the browser uses floating point, so a sum of amounts in a form can differ from the same sum computed in the process.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The same FEEL, two rule sets</b></div><p>Write form expressions with DMN standard functions and check them in the form preview. Compute amounts that must match to the cent in the process and only display them in the form. In process mappings and conditions you can use Camunda's extensions freely.</p></aside>
""",
]
