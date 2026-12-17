import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm05_code.py'))
code = C['code']

M = dict(
n=5, t="Zadania serwisowe i skrypty", short="Zadania serwisowe", track="Modelowanie i wykonanie",
intro="Proces sam niczego nie robi: zleca pracę kodowi i innym systemom. jBPM daje na to cztery narzędzia: zadanie serwisowe wywołujące bean Javy, gotowe zadanie wywołujące REST, własny work item handler i zadanie skryptowe. W tym module budujemy proces wysyłki, który używa wszystkich czterech, a jeden z kroków czeka na odpowiedź przewoźnika, która przychodzi osobnym wywołaniem. Sprawdzamy też, co się dzieje, gdy każde z tych narzędzi zawiedzie.",
lessons=[
("Cztery sposoby wykonania pracy", r"""
<p>Proces wysyłki <code>shipping</code> przyjmuje zamówienie, sprawdza stan magazynu, pobiera wycenę od przewoźnika, zamawia odbiór i zapisuje wynik w dzienniku. Każdy krok wykonuje pracę innym narzędziem:</p>
<table>
<thead><tr><th>Krok</th><th>Element BPMN</th><th>Kto wykonuje pracę</th><th>Kiedy go używać</th></tr></thead>
<tbody>
<tr><td>Check stock</td><td>Zadanie serwisowe, <code>implementation="Java"</code></td><td>Metoda beana CDI w usłudze</td><td>Logika biznesowa i wywołania innych systemów przez własny kod</td></tr>
<tr><td>Get quote</td><td>Zadanie z <code>drools:taskName="Rest"</code></td><td>Wbudowany klient HTTP</td><td>Proste wywołanie REST bez pisania kodu</td></tr>
<tr><td>Book carrier</td><td>Zadanie z własną nazwą, <code>BookCarrier</code></td><td>Work item handler zarejestrowany w usłudze</td><td>Własny typ zadania, praca asynchroniczna, integracje wielokrotnego użytku</td></tr>
<tr><td>Log result</td><td>Zadanie skryptowe</td><td>Kod Javy wpisany w model</td><td>Krótkie przeliczenia i przypisania zmiennych</td></tr>
</tbody>
</table>
<p>Jedno wywołanie startu przeszło przez trzy pierwsze kroki w tym samym żądaniu HTTP, a zatrzymało się na zamówieniu odbioru, które czeka na przewoźnika:</p>
""" + code('text', C['RUN']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Bliżej Camundy 7 niż Camundy 8</b></div><p>Zadanie serwisowe wywołujące bean przypomina <code>JavaDelegate</code> albo wyrażenie z Camundy 7: praca dzieje się w tym samym procesie Javy i w tym samym żądaniu. Nie ma tu odpowiednika job workera z Camundy 8, który sam pobiera zadania z silnika; najbliżej jest work item handler, który oddaje pracę na zewnątrz i czeka na odpowiedź.</p></aside>
"""),
("Zadanie serwisowe wywołujące bean", r"""
<p>Zadanie serwisowe wskazuje operację interfejsu, a interfejs wskazuje klasę Javy. Te deklaracje leżą na poziomie definicji, poza procesem:</p>
""" + code('xml', C['IFACE']) + r"""
<p>Klasa jest zwykłym beanem CDI. Generator tworzy dla zadania klasę obsługi, która wstrzykuje ten bean i wywołuje metodę <code>check</code> z wejściem <code>Parameter</code>, a wynik zapisuje w wyjściu <code>Result</code>:</p>
""" + code('java', C['STOCK']) + r"""
<ol>
<li><strong>Nazwy wejścia i wyjścia są umowne.</strong> Pojedynczy argument metody trafia do wejścia o nazwie <code>Parameter</code>, a wartość zwracana do <code>Result</code>. Stąd mapowanie na zmienne procesu robi się przez skojarzenia danych.</li>
<li><strong>Typy są sprawdzane przy budowaniu.</strong> Wygenerowana klasa obsługi rzutuje wejście na <code>Order</code> i wywołuje metodę wprost, więc zmiana sygnatury metody bez zmiany modelu zatrzymuje kompilację.</li>
<li><strong>Bean może korzystać ze wszystkiego, co daje Quarkus.</strong> Klient REST, dostęp do bazy, konfiguracja, metryki: zadanie serwisowe to po prostu wywołanie twojego kodu.</li>
</ol>
<p>Wyjątek w beanie przerywa wykonanie i wraca do klienta jako błąd z identyfikatorem węzła:</p>
""" + code('text', C['FAIL']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Praca w beanie dzieje się w żądaniu klienta</b></div><p>Klient, który wystartował proces, czeka, aż wszystkie kroki do pierwszego stanu oczekiwania się wykonają. Wolne wywołanie w zadaniu serwisowym wydłuża czas odpowiedzi API, a jego błąd staje się błędem startu procesu. Długie albo zawodne operacje lepiej oddać do work item handlera, który działa asynchronicznie (lekcja 4), albo obsłużyć zdarzeniem błędu (moduł 9).</p></aside>
"""),
("Wywołanie REST bez kodu", r"""
<p>Do prostych wywołań HTTP jBPM ma gotowy work item handler o nazwie <code>Rest</code>, dostępny bez dodatkowych zależności. Zadanie podaje adres, metodę i parametry, a w adresie można wstawić wartości wejść w nawiasach klamrowych:</p>
""" + code('xml', C['REST']) + r"""
<p>W naszym przykładzie przewoźnika udaje zasób w tej samej usłudze. Wejście <code>customer</code> pobiera wartość z pola obiektu przez wyrażenie <code>#{order.customer}</code>, a odpowiedź JSON trafia do zmiennej typu <code>java.util.Map</code>:</p>
""" + code('java', C['CARRIER']) + r"""
<p>Pierwsze wywołanie z lekcji 1 zwróciło wycenę jako mapę <code>{"customer":"ACME","price":19.9}</code>. Gdy przewoźnik odpowiedział kodem 500, proces przerwał wykonanie na tym zadaniu:</p>
""" + code('text', C['REST_FAIL']) + r"""
<table>
<thead><tr><th></th><th>Zadanie <code>Rest</code></th><th>Zadanie serwisowe z własnym klientem</th></tr></thead>
<tbody>
<tr><td>Kod</td><td>Żadnego, wszystko w modelu</td><td>Bean z klientem REST Quarkusa</td></tr>
<tr><td>Wynik</td><td>Mapa albo prosty typ</td><td>Własna klasa z typami</td></tr>
<tr><td>Uwierzytelnianie, ponawianie, limity czasu</td><td>Podstawowe parametry handlera</td><td>Pełna kontrola w kodzie i konfiguracji</td></tr>
<tr><td>Testowanie</td><td>Trzeba podstawić serwer HTTP</td><td>Można podmienić bean</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Zadanie Rest do prototypu, bean do produkcji</b></div><p>Zadanie <code>Rest</code> pozwala szybko połączyć proces z istniejącym API. Gdy wywołanie wymaga tokenu, ponawiania, mapowania błędów albo typowanej odpowiedzi, przenieś je do beana: model zostaje czytelny, a zachowanie przy awariach jest pod twoją kontrolą.</p></aside>
"""),
("Własny work item handler i praca asynchroniczna", r"""
<p>Zadanie z dowolną nazwą w <code>drools:taskName</code> wykonuje handler zarejestrowany pod tą nazwą. Nasz handler nie kończy pracy od razu: zapisuje w dzienniku, czego potrzeba, i zwraca pusty wynik, więc zadanie zostaje aktywne:</p>
""" + code('java', C['HANDLER']) + r"""
""" + code('xml', C['TASK_XML']) + r"""
<p>Instancja czeka na tym kroku tak samo jak na zadaniu użytkownika i nawet pojawia się na liście zadań instancji:</p>
""" + code('text', C['WAITING']) + r"""
<p>Kiedy przewoźnik potwierdzi rezerwację, wywołuje nasz zasób zwrotny. Zasób wstrzykuje proces po nazwie, odnajduje instancję i kończy work item z wynikiem:</p>
""" + code('java', C['CALLBACK']) + r"""
""" + code('text', C['CALLBACK_RUN']) + r"""
<p>Status 2 oznacza instancję zakończoną. Skrypt na końcu procesu zobaczył numer przesyłki, a drugie wywołanie zwrotne dostało 404, bo instancja już nie istnieje.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Własny kod nie widzi wygenerowanych klas</b></div><p>Pierwsza wersja zasobu zwrotnego używała typu <code>Process&lt;ShippingModel&gt;</code> i nie skompilowała się:</p>""" + code('text', C['COMPILE_FAIL']) + r"""<p>Kompilator Mavena kompiluje twoje klasy, zanim Quarkus uruchomi generator Kogito, więc <code>ShippingModel</code> jeszcze nie istnieje. Pomaga ogólny typ <code>Process&lt;? extends Model&gt;</code> i mapa zmiennych zamiast wygenerowanej klasy.</p></aside>
<p>Na koniec sprawdziliśmy, co się stanie, gdy handler nie zostanie zarejestrowany. Build i start przeszły bez ostrzeżeń, a błąd pojawił się dopiero przy pierwszej instancji, która doszła do zadania:</p>
""" + code('text', C['NO_HANDLER']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Jak zadanie zewnętrzne, ale bez kolejki</b></div><p>Taki handler przypomina zadanie zewnętrzne z Camundy 7 albo job z Camundy 8: silnik zatrzymuje się i czeka, aż ktoś zgłosi wynik. Różnica polega na kierunku. Tam worker sam pyta silnik o pracę, tutaj silnik wywołuje handler, a handler musi przekazać pracę dalej, na przykład przez kolejkę albo wywołanie innego systemu, i przyjąć odpowiedź przez własne API.</p></aside>
"""),
("Zadania skryptowe i gdzie umieścić logikę", r"""
<p>Zadanie skryptowe wykonuje kod Javy zapisany w modelu. Zmienne procesu są w nim dostępne pod swoimi nazwami, a zapis odbywa się przez <code>kcontext.setVariable</code>, jak w modułach 3 i 4:</p>
""" + code('xml', C['SCRIPT']) + r"""
<p>Skrypty są wygodne, bo nie wymagają osobnej klasy, a generator sprawdza je przy budowaniu. Mają jednak wady, które rosną razem z procesem: kod w XML trudno czytać w przeglądzie zmian, nie da się go osobno przetestować ani wstrzyknąć do niego zależności, a znaki takie jak <code>&lt;</code> i <code>&amp;</code> trzeba kodować.</p>
<table>
<thead><tr><th>Rodzaj logiki</th><th>Gdzie ją umieścić</th><th>Dlaczego</th></tr></thead>
<tbody>
<tr><td>Przypisanie zmiennej, złożenie tekstu, proste przeliczenie</td><td>Zadanie skryptowe albo skojarzenie danych</td><td>Jedna, dwie linijki, które czyta się razem z modelem</td></tr>
<tr><td>Reguła biznesowa z wieloma przypadkami</td><td>Tabela DMN albo reguły Drools</td><td>Można ją pokazać biznesowi i testować osobno (moduły 11 i 12)</td></tr>
<tr><td>Wywołanie innego systemu</td><td>Zadanie serwisowe z beanem</td><td>Typy, testy, obsługa błędów, konfiguracja</td></tr>
<tr><td>Praca długa albo zależna od odpowiedzi z zewnątrz</td><td>Work item handler z wywołaniem zwrotnym albo zdarzenie wiadomości</td><td>Proces czeka bez blokowania żądania (moduł 10)</td></tr>
<tr><td>Warunek na bramce</td><td>Wyrażenie na przepływie</td><td>Krótkie, sprawdzane przy budowaniu</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Skrypt nie powinien niczego wywoływać</b></div><p>Jeśli skrypt zaczyna łączyć się z bazą, wysyłać wiadomości albo ma więcej niż kilka linijek, to znak, że powinien stać się beanem i zadaniem serwisowym. Model pokazuje wtedy, co proces robi, a kod pokazuje, jak.</p></aside>
"""),
],
quiz=[
("Jak nazywa się wejście, do którego trafia argument metody w zadaniu serwisowym Java?", ["Input", "Parameter", "Argument", "Data"], 1, "Wynik metody trafia do wyjścia Result."),
("Co zwróciło API, gdy bean w zadaniu serwisowym rzucił wyjątek?", ["200 z pustym wynikiem", "500 z failedNodeId wskazującym zadanie", "Instancja czekała", "404"], 1, "Wyjątek przerywa wykonanie w żądaniu startu."),
("Gdzie trafiła odpowiedź z zadania Rest?", ["Do pliku", "Do zmiennej typu java.util.Map", "Do Data Index", "Nigdzie"], 1, "Wyjście Result zawiera sparsowany JSON."),
("Co robi handler, który zwraca Optional.empty()?", ["Kończy zadanie z pustym wynikiem", "Zostawia work item aktywny, aż ktoś go zakończy", "Przerywa instancję", "Rzuca wyjątek"], 1, "Tak buduje się pracę asynchroniczną."),
("Jak zasób zwrotny zakończył work item?", ["Przez REST Data Index", "Przez process.instances().findById(...) i completeWorkItem", "Przez restart usługi", "Przez skrypt"], 1, "Instancja przeszła do statusu 2."),
("Kiedy wyszedł brak rejestracji handlera BookCarrier?", ["Przy kompilacji", "Dopiero gdy instancja doszła do zadania", "Przy starcie usługi", "Nigdy"], 1, "Build i start przeszły bez ostrzeżeń."),
("Dlaczego Process<ShippingModel> nie skompilował się we własnym kodzie?", ["Zła nazwa procesu", "Klasy Kogito są generowane po kompilacji twojego kodu", "Brak zależności", "Literówka"], 1, "Pomaga Process<? extends Model>."),
],
)
