M = dict(
n=6, t="Zmienne, mapowania i Business ID", short="Zmienne i Business ID", track="Modelowanie",
intro="Jak Zeebe przechowuje dane procesu, jak działają zakresy zmiennych, mapowania wejściowe i wyjściowe, multi-instance i Business ID, nowy w wersji 8.10.",
lessons=[
("Zmienne i zakresy", r"""
<p>Dane procesu to <strong>zmienne</strong>, a ich wartości są JSON-em: napisy, liczby, wartości logiczne, null, listy i obiekty. Każda zmienna należy do jakiegoś <strong>zakresu</strong>. Instancja procesu to zakres główny, a każdy podproces, każda aktywność i każda instancja ciała multi-instance otwiera zakres podrzędny.</p>
<p>Reguły widoczności są proste:</p>
<ul>
<li>element widzi zmienne swojego zakresu i wszystkich zakresów nadrzędnych,</li>
<li>zmienna w zakresie podrzędnym przesłania tak samo nazwaną zmienną z zakresu nadrzędnego,</li>
<li>nowa zmienna, na przykład zwrócona przez workera, „wędruje w górę”, aż znajdzie zakres, w którym już istnieje zmienna o tej nazwie; jeśli nie znajdzie żadnej, powstaje w zakresie głównym.</li>
</ul>
<p>Ostatnia reguła wyjaśnia, dlaczego bez żadnej konfiguracji wszystko trafia do zakresu głównego: w małych procesach to wygodne, w dużych prowadzi do bałaganu, bo każde zadanie może nadpisać każdą zmienną.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Bez obiektów Javy</b></div><p>W C7 zmienna mogła być serializowanym obiektem Javy. W C8 wszystko jest JSON-em, czytelnym w Operate i niezależnym od języka. Klasy w workerach mapuje się na JSON i z powrotem, na przykład przez Jacksona.</p></aside>
"""),
("Mapowania wejściowe i wyjściowe", r"""
<p>Mapowania pozwalają każdemu zadaniu zadeklarować, co czyta i co zwraca. To najlepsze narzędzie do utrzymania porządku w danych procesu.</p>
<pre><code class="language-xml">&lt;zeebe:ioMapping&gt;
  &lt;zeebe:input source="=order.id" target="orderId" /&gt;
  &lt;zeebe:input source="=order.total" target="amount" /&gt;
  &lt;zeebe:output source="=paymentId" target="order.paymentId" /&gt;
&lt;/zeebe:ioMapping&gt;
</code></pre>
<p><strong>Mapowanie wejściowe</strong> liczy wyrażenie przy wejściu do elementu i tworzy <em>lokalną</em> zmienną tego elementu. Worker widzi ją jak każdą inną. <strong>Mapowanie wyjściowe</strong> działa przy wyjściu: liczy wyrażenie i zapisuje wynik w zakresie nadrzędnym. Gdy element ma choć jedno mapowanie wyjściowe, do zakresu nadrzędnego trafiają tylko zmienne zmapowane, a reszta wyników workera znika razem z zakresem elementu.</p>
<p>Cel mapowania może być ścieżką, jak <code>order.paymentId</code>: wtedy Zeebe zaktualizuje pole w istniejącym obiekcie <code>order</code>.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Zmienna lokalna znika</b></div><p>Jeśli mapowanie wejściowe utworzyło zmienną <code>amount</code>, a worker zwróci nową wartość <code>amount</code>, zaktualizuje on kopię lokalną. Po zakończeniu zadania kopia znika, a w zakresie głównym zostaje stara wartość. Zwracaj wyniki pod inną nazwą albo dodaj mapowanie wyjściowe.</p></aside>
"""),
("Multi-instance i zmienne", r"""
<p>Multi-instance uruchamia ciało aktywności raz dla każdego elementu kolekcji. Konfiguracja Zeebe ma cztery pola:</p>
<table>
<thead><tr><th>Pole</th><th>Znaczenie</th></tr></thead>
<tbody>
<tr><td><code>inputCollection</code></td><td>wyrażenie zwracające listę, na przykład <code>= order.items</code></td></tr>
<tr><td><code>inputElement</code></td><td>nazwa lokalnej zmiennej z bieżącym elementem, na przykład <code>item</code></td></tr>
<tr><td><code>outputElement</code></td><td>wyrażenie liczone na końcu każdej instancji, na przykład <code>= reservationId</code></td></tr>
<tr><td><code>outputCollection</code></td><td>nazwa listy wyników, zbieranej w kolejności elementów wejściowych</td></tr>
</tbody>
</table>
<p>Każda instancja ciała ma własny zakres, więc zmienne z jednej instancji nie mieszają się z innymi. Lista wyników powstaje automatycznie i trafia do zakresu nadrzędnego dopiero po zakończeniu wszystkich instancji. Można też ustawić warunek zakończenia, na przykład „wystarczy, że dwie z pięciu ofert zostaną przyjęte”.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Równoległe multi-instance i współdzielona zmienna</b></div><p>Zespół w równoległym multi-instance zapisywał wynik każdej pozycji do tej samej zmiennej <code>result</code> w zakresie głównym. W Operate wynik zmieniał się przy każdej instancji, a po zakończeniu został ostatni. Rozwiązanie: <code>outputElement</code> i <code>outputCollection</code> zamiast współdzielonej zmiennej.</p></aside>
"""),
("Business ID", r"""
<p>Przez lata osoby przechodzące z Camundy 7 pytały, gdzie jest business key. Wersja 8.10 odpowiada polem <strong>Business ID</strong>: identyfikatorem domenowym, na przykład numerem zamówienia, przypiętym do instancji obok jej technicznego klucza.</p>
<ul>
<li>Ustawia się go przy tworzeniu instancji albo jednorazowo później dla działającej instancji głównej.</li>
<li>Ma do 256 znaków.</li>
<li>Instancje potomne z call activity dziedziczą go, chyba że call activity go nadpisze.</li>
<li>Operate, Tasklist i search API potrafią po nim filtrować.</li>
<li>Unikalność jest opcjonalna. Gdy jest włączona, Zeebe odrzuca drugą <em>aktywną</em> instancję główną tego samego procesu z tym samym Business ID.</li>
</ul>
<p>Ta ostatnia cecha to proste zabezpieczenie przed podwójnym startem tej samej sprawy, na przykład gdy system źródłowy wyśle to samo zamówienie dwa razy.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Business key</b></div><p>Business key w C7 nie był unikalny, a unikalność trzeba było zapewniać samemu. Business ID w C8 może ją wymuszać, ale tylko wśród aktywnych instancji głównych; zakończona instancja z tym samym identyfikatorem nie blokuje nowej.</p></aside>
"""),
("Dobre praktyki dla danych procesu", r"""
<p>Dane procesu wpływają na wydajność, czytelność i bezpieczeństwo. Kilka zasad, które sprawdzają się w projektach:</p>
<table>
<thead><tr><th>Zasada</th><th>Dlaczego</th></tr></thead>
<tbody>
<tr><td>Trzymaj zmienne małe; celuj wyraźnie poniżej 1 MB na instancję</td><td>Limit to około 4 MB, a każdy krok przetwarza stan instancji</td></tr>
<tr><td>Dokumenty i duże wyniki poza silnikiem, w procesie tylko odwołanie</td><td>Log i eksport nie są magazynem plików</td></tr>
<tr><td>Nazwy z języka biznesu: <code>orderTotal</code>, a nie <code>val2</code></td><td>Zmienne czytają ludzie w Operate i analitycy w Optimize</td></tr>
<tr><td>Jawne mapowania na granicy zadań</td><td>Model dokumentuje przepływ danych, workery nie nadpisują sobie danych</td></tr>
<tr><td>Bez danych wrażliwych, jeśli nie są potrzebne do sterowania</td><td>Zmienne trafiają do secondary storage, Optimize i logów</td></tr>
</tbody>
</table>
<p>Zasada do zapamiętania: <strong>w procesie trzymaj dane, na podstawie których proces podejmuje decyzje, a resztę trzymaj w systemach, które za nie odpowiadają</strong>. Proces zamówienia potrzebuje numeru, kwoty i statusu płatności, ale nie całej historii klienta.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>fetchVariables w workerach</b></div><p>Worker może pobrać tylko wybrane zmienne zamiast wszystkich. To zmniejsza ruch sieciowy i chroni przed przypadkowym użyciem danych, których worker nie powinien znać.</p></aside>
"""),
],
quiz=[
("Gdzie trafia zmienna zwrócona przez workera, gdy w żadnym zakresie nie ma zmiennej o tej nazwie i zadanie nie ma mapowań wyjściowych?", ["Do zakresu zadania", "Do zakresu głównego instancji", "Nigdzie, jest odrzucana", "Do secondary storage tylko do odczytu"], 1, "Nowa zmienna wędruje w górę i powstaje w zakresie głównym."),
("Co się dzieje z wynikami workera, gdy zadanie ma choć jedno mapowanie wyjściowe?", ["Wszystkie trafiają do zakresu nadrzędnego", "Do zakresu nadrzędnego trafiają tylko zmapowane wartości", "Są zapisywane podwójnie", "Zadanie kończy się błędem"], 1, "Mapowania wyjściowe działają jak filtr: przechodzi tylko to, co zmapowano."),
("Dlaczego wartość zwrócona przez workera pod nazwą zmiennej z mapowania wejściowego może zginąć?", ["Bo mapowania są tylko do odczytu", "Bo aktualizuje lokalną kopię, która znika po zakończeniu zadania", "Bo Zeebe ignoruje zmienne workerów", "Bo FEEL nadpisuje wynik"], 1, "Mapowanie wejściowe tworzy zmienną lokalną; bez mapowania wyjściowego jej zmiana nie wychodzi poza zadanie."),
("Jak zebrać wyniki z równoległego multi-instance?", ["Zapisując do wspólnej zmiennej w zakresie głównym", "Przez outputElement i outputCollection", "Przez nagłówki zadania", "Nie da się, trzeba użyć pętli"], 1, "outputCollection zbiera wyniki każdej instancji w kolejności elementów wejściowych."),
("Co gwarantuje unikalny Business ID?", ["Że żadna instancja w historii nie miała tego samego ID", "Że nie wystartuje druga aktywna instancja główna tego samego procesu z tym ID", "Że instancje potomne mają inne ID", "Że zmienne są szyfrowane"], 1, "Unikalność dotyczy aktywnych instancji głównych tego samego procesu."),
("Jaki jest przybliżony limit danych jednej instancji procesu?", ["64 KB", "4 MB", "100 MB", "Brak limitu"], 1, "Instancja może mieć do około 4 MB, ale warto trzymać się dużo poniżej."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm06_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
