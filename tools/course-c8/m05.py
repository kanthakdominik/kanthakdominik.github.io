M = dict(
n=5, t="FEEL w praktyce", short="FEEL w praktyce", track="Modelowanie",
intro="Język wyrażeń Camundy 8: gdzie się go używa, typy danych, wyrażenia na listach i kontekstach, obsługa brakujących wartości i funkcje rozszerzeń Camundy.",
lessons=[
("Gdzie i jak pisze się FEEL", r"""
<p>FEEL (Friendly Enough Expression Language) powstał w standardzie DMN dla tabel decyzyjnych. Camunda 8 używa go wszędzie: w warunkach przepływów, mapowaniach zmiennych, kluczach korelacji, definicjach timerów, typach jobów i wielu innych właściwościach. Na serwerze wyrażenia oblicza silnik <strong>FEEL Scala</strong>, a w formularzach, w przeglądarce, implementacja JavaScript <strong>feelin</strong>.</p>
<p>Najważniejsza reguła: <strong>właściwość jest wyrażeniem, gdy zaczyna się od znaku <code>=</code></strong>. Bez niego wartość jest stała.</p>
<table>
<thead><tr><th>Wpisane w pole</th><th>Wynik</th></tr></thead>
<tbody>
<tr><td><code>charge-card</code></td><td>napis „charge-card” (bez cudzysłowów, bo to stała)</td></tr>
<tr><td><code>= "charge-card"</code></td><td>ten sam napis jako wyrażenie</td></tr>
<tr><td><code>= paymentType + "-worker"</code></td><td>napis wyliczony ze zmiennej</td></tr>
<tr><td><code>= amount &gt; 1000</code></td><td>wartość logiczna, typowy warunek przepływu</td></tr>
</tbody>
</table>
<p>Warunek na przepływie wychodzącym z bramki zawsze jest wyrażeniem. W innych polach modeler pokazuje przełącznik albo ikonę <em>fx</em>, która mówi, czy pole jest w trybie wyrażenia.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>JUEL zamiast FEEL</b></div><p>W C7 warunek wyglądał jak <code>${amount &gt; 1000}</code> i mógł wywołać dowolną metodę beana Springa. FEEL nie wywołuje kodu: działa tylko na zmiennych. Logika, która w C7 siedziała w wyrażeniu, w C8 przenosi się do workera, który zapisuje wynik w zmiennej.</p></aside>
"""),
("Typy danych i podstawowa składnia", r"""
<p>FEEL ma niewiele typów: null, liczba, napis, wartość logiczna, data, czas, data z czasem, dwa rodzaje czasu trwania, lista i kontekst. Zmienne procesu są JSON-em, więc obiekty JSON stają się kontekstami, a tablice listami.</p>
<pre><code class="language-text">order.customer.email                       // ścieżka w kontekście
if amount &gt; 1000 then "manual" else "auto" // warunek
firstName + " " + lastName                 // łączenie napisów
date("2026-12-08") + duration("P1D")       // arytmetyka dat
count(items) &gt; 0 and status = "OPEN"       // logika
</code></pre>
<p>Trzy szczegóły regularnie zaskakują programistów:</p>
<ul>
<li>równość to pojedyncze <code>=</code>, a nie <code>==</code>,</li>
<li>napisy są tylko w podwójnych cudzysłowach,</li>
<li>listy są indeksowane od 1, a <code>items[-1]</code> to ostatni element.</li>
</ul>
<p>Liczby to jeden typ, bez podziału na całkowite i zmiennoprzecinkowe. Logika jest trójwartościowa: oprócz true i false jest null, o czym więcej w lekcji 4.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Daty jako napisy ISO</b></div><p>Workery zwykle zapisują daty jako napisy w formacie ISO 8601. Zamień je na typ daty funkcją <code>date()</code> albo <code>date and time()</code>, zanim zaczniesz je porównywać, bo porównanie napisu z datą daje null.</p></aside>
"""),
("Listy i konteksty bez pętli", r"""
<p>Najmocniejszą stroną FEEL są operacje na listach. Wiele pętli, które programista napisałby w Javie, w FEEL mieści się w jednym wyrażeniu.</p>
<table>
<thead><tr><th>Cel</th><th>Wyrażenie</th><th>Wynik</th></tr></thead>
<tbody>
<tr><td>Filtrowanie</td><td><code>[1, 2, 3, 4][item &gt; 2]</code></td><td><code>[3, 4]</code></td></tr>
<tr><td>Filtrowanie obiektów</td><td><code>items[price &gt; 100]</code></td><td>pozycje droższe niż 100</td></tr>
<tr><td>Jedno pole z każdego</td><td><code>items.price</code></td><td>lista cen</td></tr>
<tr><td>Przekształcenie</td><td><code>for x in [1, 2, 3] return x * 2</code></td><td><code>[2, 4, 6]</code></td></tr>
<tr><td>Czy któryś</td><td><code>some x in scores satisfies x &gt; 90</code></td><td>true albo false</td></tr>
<tr><td>Czy wszystkie</td><td><code>every x in scores satisfies x &gt;= 50</code></td><td>true albo false</td></tr>
<tr><td>Agregacja</td><td><code>sum(items.price)</code></td><td>liczba</td></tr>
</tbody>
</table>
<p>Konteksty buduje się literałem <code>{name: "Anna", total: 120}</code> i czyta ścieżką <code>order.customer.name</code>. Do modyfikacji służą funkcje <code>context put()</code> i <code>context merge()</code>, przydatne w mapowaniach wyjściowych, gdy chcesz dopisać pole do istniejącego obiektu.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Kolekcja dla multi-instance</b></div><p>Pole <em>input collection</em> multi-instance to wyrażenie FEEL, więc możesz od razu przefiltrować listę: <code>= order.items[status = "NEW"]</code>. Instancje powstaną tylko dla nowych pozycji.</p></aside>
"""),
("Null i brakujące wartości", r"""
<p>FEEL jest zaprojektowany tak, by nie rzucać wyjątków. Gdy coś pójdzie nie tak, wyrażenie zwraca <strong>null</strong>: przy braku zmiennej, braku pola w kontekście, porównaniu różnych typów czy złych argumentach funkcji. <code>customer.address.city</code> daje null, gdy nie ma adresu, bez żadnego błędu.</p>
<p>W tabelach decyzyjnych to wygodne. W modelach procesów bywa groźne, bo problem ujawnia się daleko od przyczyny:</p>
<ol>
<li>Worker zapomniał ustawić zmienną <code>riskScore</code>.</li>
<li>Warunek <code>= riskScore &gt; 70</code> daje null, a null nie jest prawdą.</li>
<li>Drugi warunek <code>= riskScore &lt;= 70</code> też daje null.</li>
<li>Żaden przepływ nie pasuje, bramka zgłasza incydent, który wskazuje bramkę, a nie workera.</li>
</ol>
<p>Obrona jest prosta:</p>
<ul>
<li>dawaj bramkom rozłącznym <strong>przepływ domyślny</strong>, który przechwytuje nieoczekiwane przypadki,</li>
<li>mów, co ma się stać przy braku wartości: <code>get or else(riskScore, 100) &gt; 70</code>,</li>
<li>tam, gdzie brak wartości jest błędem, zgłoś go od razu: <code>assert(riskScore, riskScore != null)</code>.</li>
</ul>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Literówka w nazwie zmiennej też daje null</b></div><p>FEEL nie odróżnia „zmiennej, której nie ma” od „zmiennej z literówką”. <code>= ammount &gt; 1000</code> nigdy nie będzie prawdą i nikt o tym nie ostrzeże. Testy procesu (moduł 20) wyłapują takie błędy szybciej niż przegląd kodu.</p></aside>
"""),
("Funkcje rozszerzeń Camundy", r"""
<p>Oprócz funkcji ze standardu DMN, takich jak <code>count</code>, <code>sum</code>, <code>contains</code>, <code>upper case</code> czy <code>now()</code>, silnik FEEL w Camundzie 8 ma funkcje dodatkowe. Dokumentacja oznacza je jako rozszerzenia Camundy.</p>
<table>
<thead><tr><th>Funkcja</th><th>Do czego</th></tr></thead>
<tbody>
<tr><td><code>get or else(value, default)</code></td><td>wartość domyślna dla null</td></tr>
<tr><td><code>is defined(value)</code></td><td>czy zmienna lub pole istnieje</td></tr>
<tr><td><code>assert(value, condition)</code></td><td>przerwanie z incydentem, gdy warunek nie jest spełniony</td></tr>
<tr><td><code>is empty(list)</code>, <code>is blank(string)</code></td><td>pusta lista, pusty napis</td></tr>
<tr><td><code>extract(string, pattern)</code></td><td>dopasowania wyrażenia regularnego</td></tr>
<tr><td><code>partition(list, size)</code></td><td>podział listy na porcje</td></tr>
<tr><td><code>uuid()</code>, <code>trim()</code>, <code>to base64()</code></td><td>drobne pomoce</td></tr>
<tr><td><code>fromAi(...)</code></td><td>parametr narzędzia agenta AI uzupełniany przez model (moduł 17)</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Rozszerzenia nie działają w formularzach</b></div><p>Formularze liczą FEEL w przeglądarce biblioteką feelin, która nie ma rozszerzeń Camundy. Wyrażenie z <code>get or else</code> działa w mapowaniu, ale w formularzu zwróci błąd. W formularzach trzymaj się standardowego FEEL.</p></aside>
<p>Wyrażenia FEEL można sprawdzać bez wdrażania procesu w interaktywnym środowisku FEEL na stronie dokumentacji albo przez API klastra, które w 8.10 ma osobne polecenie obliczenia wyrażenia. To szybki sposób na przetestowanie skomplikowanego mapowania przed wpisaniem go w model.</p>
"""),
],
quiz=[
("Kiedy wartość właściwości w modelu jest wyrażeniem FEEL?", ["Zawsze", "Gdy zaczyna się od =", "Gdy jest w cudzysłowach", "Gdy zawiera nawiasy"], 1, "Wiodący znak = oznacza wyrażenie; bez niego wartość jest stała."),
("Jak zapisać w FEEL porównanie równości?", ["a == b", "a === b", "a = b", "a.equals(b)"], 2, "FEEL używa pojedynczego znaku równości."),
("Co zwraca [10, 20, 30][1]?", ["10", "20", "null", "błąd"], 0, "Listy w FEEL są indeksowane od 1."),
("Co zwraca warunek = riskScore > 70, gdy zmiennej riskScore nie ma?", ["false", "true", "null", "Rzuca wyjątek"], 2, "Brak zmiennej daje null, a porównanie z null też daje null."),
("Jak bezpiecznie podać wartość zastępczą dla brakującej zmiennej?", ["riskScore ?? 100", "get or else(riskScore, 100)", "default(riskScore, 100)", "riskScore || 100"], 1, "get or else to rozszerzenie Camundy zwracające wartość domyślną dla null."),
("Dlaczego wyrażenie z get or else może nie działać w formularzu?", ["Formularze nie obsługują FEEL", "Formularze używają feelin, który nie ma rozszerzeń Camundy", "Formularze wymagają JUEL", "Funkcja działa tylko w DMN"], 1, "W przeglądarce działa feelin bez funkcji rozszerzeń."),
("Co zwraca items.price, gdy items to lista obiektów z polem price?", ["Cenę pierwszego elementu", "Listę cen wszystkich elementów", "Sumę cen", "null"], 1, "Ścieżka na liście zwraca listę wartości pola z każdego elementu."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm05_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
