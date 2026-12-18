M = dict(
n=24, t="Wydajność i skalowanie Zeebe", short="Wydajność", track="Operacje i jakość",
intro="Skąd bierze się przepustowość Zeebe i co ją ogranicza: partycje, brokery i replikacja, rozkład instancji i wiadomości między partycjami, backpressure, rozmiar zmiennych, workery i magazyn drugorzędny, a na koniec jak mierzyć zamiast zgadywać.",
lessons=[
("Partycje, brokery i replikacja", r"""
<p>Zeebe dzieli pracę na partycje. Każda partycja to osobny, uporządkowany log zdarzeń z własnym stanem, przetwarzany jednowątkowo przez lidera tej partycji. Partycje są rozłożone na brokery, a każda ma kopie na kilku brokerach zgodnie ze współczynnikiem replikacji. Lider zatwierdza rekord dopiero wtedy, gdy większość replik go zapisała (protokół Raft).</p>
<table>
<thead><tr><th>Parametr</th><th>Co daje</th><th>Typowa wartość na start</th></tr></thead>
<tbody>
<tr><td>Liczba partycji</td><td>równoległość przetwarzania</td><td>kilka, na przykład 3 do 6</td></tr>
<tr><td>Liczba brokerów</td><td>gdzie fizycznie leżą partycje</td><td>3</td></tr>
<tr><td>Współczynnik replikacji</td><td>odporność na awarię brokera</td><td>3 (przetrwa utratę jednego)</td></tr>
</tbody>
</table>
<p>Przepustowość rośnie w przybliżeniu z liczbą partycji, pod warunkiem że brokery mają dość CPU i szybkie dyski. Dodanie brokerów bez dodania partycji niewiele daje, bo pojedyncza partycja i tak jest przetwarzana przez jednego lidera.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Skalowanie przez bazę</b></div><p>W C7 dokładało się węzły aplikacji, ale wszystkie pisały do jednej bazy relacyjnej, która zwykle stawała się wąskim gardłem. W Zeebe nie ma wspólnej bazy: każda partycja ma swój log i stan, więc skaluje się przez dokładanie partycji.</p></aside>
"""),
("Jak instancje i wiadomości trafiają na partycje", r"""
<p>Nowa instancja procesu trafia na partycję wybraną przez gateway, rozdzielając ruch po kolei między partycje. Od tego momentu cała instancja, z jej zmiennymi, zadaniami i timerami, żyje na tej jednej partycji. Instancja wywołana przez call activity może trafić na inną partycję niż rodzic.</p>
<p>Wiadomości działają inaczej. Partycję dla wiadomości wybiera się na podstawie skrótu klucza korelacji, więc wszystkie wiadomości z tym samym kluczem trafiają na tę samą partycję, a subskrypcja instancji jest tam zapisywana. Dzięki temu korelacja nie wymaga pytania wszystkich partycji.</p>
<p>Wnioski praktyczne:</p>
<ul>
<li>Pojedyncza instancja nigdy nie jest szybsza niż jedna partycja, więc proces z ogromnym multi-instance (dziesiątki tysięcy elementów w jednej instancji) obciąża jedną partycję. Lepiej podzielić pracę na wiele instancji.</li>
<li>Bardzo popularny klucz korelacji (na przykład stała wartość dla wszystkich instancji) skupia wszystkie wiadomości na jednej partycji.</li>
</ul>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Liczbę partycji planuj z wyprzedzeniem</b></div><p>Przez lata liczby partycji nie dało się zmienić bez nowego klastra. Nowsze wersje wprowadzają operacje skalowania klastra, ale ich możliwości i ograniczenia sprawdź w dokumentacji swojej wersji, zanim na nie zaliczysz. Bezpieczniej zacząć z zapasem partycji niż liczyć na późniejsze skalowanie.</p></aside>
"""),
("Backpressure", r"""
<p>Gdy partycja dostaje więcej poleceń, niż jest w stanie przetworzyć, broker zaczyna je odrzucać, zamiast budować coraz dłuższą kolejkę. Klient dostaje wtedy błąd <code>RESOURCE_EXHAUSTED</code>. To zamierzone zachowanie: lepiej szybko odrzucić żądanie, niż przyjąć je i odpowiedzieć po minucie.</p>
<p>Po stronie aplikacji trzeba ten błąd obsłużyć ponowieniem z rosnącym opóźnieniem. Starter robi to dla poleceń workerów, ale dla własnych wywołań, na przykład tworzenia instancji z kolejki wiadomości, odpowiadasz sam. Ważne jest, żeby ponowienie nie było natychmiastowe, bo wtedy tylko dokłada obciążenia.</p>
<pre><code class="language-java">try {
    client.newCreateInstanceCommand()
        .bpmnProcessId("order").latestVersion()
        .variables(vars)
        .send().join();
} catch (ClientStatusException e) {
    if (e.getStatusCode() == Status.Code.RESOURCE_EXHAUSTED) {
        // oddaj wiadomość do kolejki z opóźnieniem, nie ponawiaj od razu
        throw new RetryLaterException(e);
    }
    throw e;
}
</code></pre>
<p>Przy wywołaniach przez REST API v2 odpowiednikiem jest status HTTP 503. Typ wyjątku zależy od protokołu klienta, więc sprawdź, którego używasz.</p>
"""),
("Rozmiar danych", r"""
<p>Każda zmiana zmiennej to rekord w logu, który trzeba zreplikować, przetworzyć i wyeksportować do magazynu drugorzędnego. Duże zmienne spowalniają więc wszystko po drodze. Jest też twardy limit: domyślny maksymalny rozmiar komunikatu to 4 MB i polecenie, które go przekracza, zostanie odrzucone, a w czasie wykonania może skończyć się incydentem <code>MESSAGE_SIZE_EXCEEDED</code>.</p>
<p>Zasady, które chronią przed problemami:</p>
<ul>
<li>W procesie trzymaj identyfikatory i dane potrzebne do decyzji w modelu, a duże dokumenty w zewnętrznym magazynie (albo w obsłudze dokumentów Camundy), z odnośnikiem w zmiennej.</li>
<li>W workerach pobieraj tylko potrzebne zmienne (<code>fetchVariables</code>), bo bez tego każda aktywacja joba przesyła wszystkie zmienne instancji.</li>
<li>Wyniki konektorów filtruj mapowaniem wyjścia, zamiast zapisywać całą odpowiedź HTTP.</li>
<li>Uważaj na listy rosnące w pętli, na przykład historię zmian dopisywaną przy każdym kroku.</li>
</ul>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Odpowiedź API w zmiennej</b></div><p>Konektor REST zapisywał całą odpowiedź systemu katalogowego, około 600 KB, do zmiennej <code>response</code>. Po kilku krokach instancja niosła kilka megabajtów, a eksport do Elasticsearch zaczął się opóźniać. Mapowanie wyjścia wybierające trzy pola zmniejszyło ruch kilkaset razy.</p></aside>
"""),
("Gdzie naprawdę jest wąskie gardło", r"""
<p>Przy problemach z wydajnością winny rzadko jest sam silnik. Częściej to jedno z tych miejsc:</p>
<table>
<thead><tr><th>Objaw</th><th>Najczęstsza przyczyna</th><th>Co zrobić</th></tr></thead>
<tbody>
<tr><td>Joby długo czekają na aktywację</td><td>za mało instancji workerów albo za niskie <code>max-jobs-active</code></td><td>skalować workery, rozważyć job streaming</td></tr>
<tr><td>Joby aktywowane, ale wolno kończone</td><td>wolny system zewnętrzny wołany przez worker</td><td>mierzyć czas wywołania, limitować równoległość, cache</td></tr>
<tr><td>Operate pokazuje stare dane</td><td>magazyn drugorzędny nie nadąża z eksportem</td><td>więcej zasobów dla Elasticsearch lub bazy, mniejsze zmienne</td></tr>
<tr><td>Backpressure przy stałym ruchu</td><td>za mało partycji lub CPU brokerów, wolne dyski</td><td>więcej partycji, szybsze dyski, mniej rekordów na instancję</td></tr>
<tr><td>Jedna partycja obciążona bardziej niż inne</td><td>ogromne instancje albo jeden gorący klucz korelacji</td><td>podzielić pracę, zmienić klucz</td></tr>
</tbody>
</table>
<p>Najważniejsza zasada: mierz, zanim zmienisz. Uruchom test obciążeniowy na środowisku zbliżonym do produkcyjnego, ze swoimi modelami i realistycznymi zmiennymi, i patrz na metryki z poprzedniego modułu. Liczby z cudzych benchmarków mówią niewiele, bo przepustowość zależy od tego, ile elementów ma proces i ile danych niesie.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Licz rekordy, nie instancje</b></div><p>Proces z dwudziestoma krokami generuje wielokrotnie więcej rekordów niż proces z trzema. Przy szacowaniu potrzebnych zasobów przelicz ruch na liczbę elementów wykonywanych na sekundę, a nie na liczbę instancji.</p></aside>
"""),
],
quiz=[
("Co głównie zwiększa przepustowość klastra Zeebe?", ["Więcej brokerów bez zmiany partycji", "Więcej partycji przy wystarczających zasobach", "Większa baza relacyjna", "Więcej Operate"], 1, "Partycja jest przetwarzana przez jednego lidera."),
("Na której partycji żyje instancja procesu?", ["Na wszystkich", "Na jednej, wybranej przy tworzeniu", "Na partycji 1", "Zmienia się co krok"], 1, "Cała instancja zostaje na jednej partycji."),
("Jak wybierana jest partycja dla wiadomości?", ["Losowo", "Według skrótu klucza korelacji", "Zawsze partycja 1", "Według nazwy procesu"], 1, "Ten sam klucz zawsze trafia na tę samą partycję."),
("Co oznacza RESOURCE_EXHAUSTED?", ["Brak licencji", "Backpressure: broker odrzuca polecenia, bo nie nadąża", "Brak dysku na laptopie", "Błąd modelu"], 1, "Trzeba ponowić z opóźnieniem."),
("Jaki jest domyślny maksymalny rozmiar komunikatu?", ["64 KB", "4 MB", "100 MB", "Bez limitu"], 1, "Przekroczenie kończy się odrzuceniem albo incydentem."),
("Operate pokazuje dane sprzed kilku minut, a silnik działa normalnie. Gdzie szukać?", ["W modelu BPMN", "W magazynie drugorzędnym i eksporcie", "W workerach", "W licencji"], 1, "Opóźnienie eksportu wpływa na widoki, nie na wykonanie."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm24_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
