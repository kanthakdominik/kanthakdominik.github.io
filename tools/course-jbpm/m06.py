import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm06_code.py'))
code = C['code']

M = dict(
n=6, t="Bramki, zdarzenia i podprocesy", short="Bramki i podprocesy", track="Modelowanie i wykonanie",
intro="Ten moduł przechodzi przez elementy, które nadają procesowi kształt: bramki wykluczające, równoległe i inkluzywne, podproces osadzony, aktywność wywołującą inny proces, sygnały i bramkę zdarzeniową. Wszystkie sprawdziliśmy na trzech procesach w jednej usłudze, łącznie z przypadkami brzegowymi: bramką, której żaden warunek nie pasuje, sygnałem wysłanym do zakończonej instancji i bramką złożoną, której jBPM nie obsługuje. Na końcu zbieramy, co z BPMN działa w Apache KIE 10.2.",
lessons=[
("Bramka wykluczająca i przepływ domyślny", r"""
<p>Proces <code>fulfil</code> wybiera sposób wysyłki. Bramka wykluczająca ma jeden przepływ z warunkiem i jeden domyślny, wskazany atrybutem <code>default</code> na samej bramce:</p>
""" + code('xml', C['XOR']) + r"""
<ol>
<li><strong>Warunek jest wyrażeniem Javy.</strong> Musi zwrócić wartość logiczną instrukcją <code>return</code> i ma dostęp do zmiennych procesu. Sprawdzenie <code>express != null</code> chroni przed brakującą zmienną, bo <code>Boolean</code> może być <code>null</code>.</li>
<li><strong>Przepływ domyślny nie ma warunku.</strong> Silnik wybiera go, gdy żaden inny warunek nie jest spełniony. Przy wywołaniu z pustym JSON proces poszedł właśnie nim.</li>
<li><strong>Kolejność warunków nie ma znaczenia dla poprawnego modelu.</strong> Warunki bramki wykluczającej powinny się wzajemnie wykluczać; jeśli spełnione są dwa, model jest niejednoznaczny, nawet jeśli silnik coś wybierze.</li>
</ol>
<p>Co się dzieje bez przepływu domyślnego, sprawdziliśmy na osobnym procesie <code>nomatch</code> z warunkami „powyżej 1000” i „poniżej 100”:</p>
""" + code('text', C['NOMATCH']) + r"""
<p>Kwota 500 nie pasuje do żadnego warunku, więc start zakończył się kodem 400 z identyfikatorem bramki. Instancja jednak powstała i została na liście w stanie błędu, podobnie jak w module 4.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Każda bramka wykluczająca dostaje przepływ domyślny</b></div><p>Nawet jeśli dziś warunki pokrywają wszystkie przypadki, jutro ktoś doda nowy typ zamówienia. Przepływ domyślny do zadania „wyjaśnij ręcznie” albo do zdarzenia błędu zamienia nieprzewidziany przypadek w obsłużoną ścieżkę zamiast w zawieszoną instancję.</p></aside>
"""),
("Bramki równoległe i inkluzywne", r"""
<p>Dalej proces <code>fulfil</code> pakuje i wystawia fakturę równolegle, a potem dodaje opcje, które klient zaznaczył. Bramka inkluzywna uruchamia wszystkie gałęzie, których warunek jest spełniony, a gdy żaden nie jest, gałąź domyślną:</p>
""" + code('xml', C['PARALLEL']) + r"""
<p>Każdy skrypt dopisuje swoją nazwę do zmiennej <code>log</code>, więc odpowiedź pokazuje przebytą drogę. Trzy wywołania z różnymi danymi:</p>
""" + code('text', C['RUNS']) + r"""
<table>
<thead><tr><th>Obserwacja</th><th>Co oznacza</th></tr></thead>
<tbody>
<tr><td>Obie gałęzie równoległe wykonały się w jednym żądaniu, jedna po drugiej</td><td>Bramka równoległa nie tworzy wątków. Gałęzie są niezależne logicznie, ale silnik przechodzi je kolejno w tym samym wątku</td></tr>
<tr><td>Raz „Pack > Invoice”, raz „Invoice > Pack”</td><td>Kolejność gałęzi nie jest gwarantowana. Kod w gałęziach nie może zakładać, że druga już się wykonała</td></tr>
<tr><td>Przy dwóch zaznaczonych opcjach wykonały się obie gałęzie inkluzywne</td><td>Bramka zbierająca poczekała na obie, zanim proces poszedł dalej</td></tr>
<tr><td>Przy braku opcji wykonało się „No extras”</td><td>Przepływ domyślny bramki inkluzywnej działa tak jak przy wykluczającej</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Ta sama semantyka, inne wyrażenia</b></div><p>Zachowanie bramek odpowiada specyfikacji tak samo jak w Camundzie i Flowable, łącznie z brakiem prawdziwej równoległości bez punktów oczekiwania. Różnią się wyrażenia: w Camundzie 7 i Flowable piszesz JUEL, w Camundzie 8 FEEL, a w jBPM kod Javy z <code>return</code>. Przy przenoszeniu modeli warunki trzeba przepisać.</p></aside>
"""),
("Podproces osadzony i aktywność wywołująca", r"""
<p>Proces <code>review</code> zaczyna się od podprocesu osadzonego „Quality check”. Taki podproces jest częścią modelu rodzica: widzi jego zmienne i nie ma własnego API.</p>
""" + code('xml', C['SUB']) + r"""
<p>Następnie aktywność wywołująca uruchamia osobny proces <code>notify</code>. Dane przekazuje się jawnie: zmienna rodzica <code>customer</code> trafia do zmiennej dziecka <code>message</code>, a wynik dziecka <code>receipt</code> wraca do rodzica:</p>
""" + code('xml', C['CALL']) + r"""
""" + code('text', C['SUB_RUN']) + r"""
<ol>
<li><strong><code>waitForCompletion="true"</code></strong> sprawia, że rodzic czeka na zakończenie dziecka i dopiero wtedy przejmuje jego wyniki. Dziecko w naszym przykładzie skończyło się od razu, więc wynik był gotowy w tym samym żądaniu.</li>
<li><strong><code>independent="false"</code></strong> wiąże cykl życia dziecka z rodzicem, tak że przerwanie rodzica przerywa także dziecko.</li>
<li><strong>Dziecko jest pełnoprawnym procesem.</strong> Ma własne wygenerowane REST API, a po zakończeniu znika z listy, tak jak każda instancja.</li>
</ol>
<p>To, że proces podrzędny ma publiczne API, nie zawsze jest pożądane. Atrybut <code>processType="Private"</code> usuwa metodę startu:</p>
""" + code('text', C['PRIVATE']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Prywatny proces nadal ma część API</b></div><p>Po oznaczeniu procesu jako prywatny zniknął tylko <code>POST</code>. Odczyt, zmiana zmiennych i przerwanie instancji przez <code>DELETE</code> zostały. Jeśli dziecko nie powinno być dostępne z zewnątrz w ogóle, trzeba to zabezpieczyć na poziomie uprawnień (moduł 19).</p></aside>
"""),
("Sygnały i bramka zdarzeniowa", r"""
<p>Po powiadomieniu klienta proces czeka na jedno z dwóch zdarzeń: odbiór przesyłki albo anulowanie. Bramka zdarzeniowa wybiera to, które przyjdzie pierwsze:</p>
""" + code('xml', C['SIGNALS']) + r"""
<p>Dla każdego sygnału, na który proces może czekać, generator utworzył osobną ścieżkę REST:</p>
""" + code('text', C['SIG_API']) + r"""
""" + code('text', C['SIG_RUN']) + r"""
<p>Sygnał <code>pickedUp</code> poprowadził instancję gałęzią „Mark shipped” do końca. Drugi sygnał do tej samej, już zakończonej instancji dostał odpowiedź 412. Wygenerowany kod pokazuje, skąd ten kod:</p>
""" + code('java', C['SIG_SRC']) + r"""
<ol>
<li><strong>412 znaczy „instancja teraz na to nie czeka”.</strong> To samo dostaniesz, gdy instancja jeszcze nie doszła do zdarzenia albo poszła już inną gałęzią bramki zdarzeniowej.</li>
<li><strong>Ciało żądania jest opcjonalne.</strong> Wartość wysłana w ciele jest danymi sygnału; można ją zapisać w zmiennej przez wyjście zdarzenia.</li>
<li><strong>Sygnał REST dotyczy jednej instancji.</strong> Ścieżka zawiera identyfikator, więc wywołujący musi go znać. Zdarzenia, które mają same odnaleźć właściwą instancję, to wiadomości z korelacją z modułu 10.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Sygnał z adresem instancji</b></div><p>W Camundzie sygnał wysłany przez API jest domyślnie rozgłaszany do wszystkich instancji, które na niego czekają. Wygenerowane REST w jBPM kieruje sygnał do jednej, wskazanej instancji, więc zachowuje się bliżej wiadomości z jawnym celem niż rozgłoszenia.</p></aside>
"""),
("Co z BPMN działa w Apache KIE 10.2", r"""
<p>jBPM nie obsługuje całej specyfikacji BPMN 2.0, podobnie jak żaden inny silnik. Poniższa tabela zbiera elementy, które w tym kursie uruchomiliśmy na wersji 10.2.0, oraz te, które omawiamy w kolejnych modułach:</p>
<table>
<thead><tr><th>Element</th><th>Stan</th><th>Gdzie</th></tr></thead>
<tbody>
<tr><td>Zdarzenie startowe i końcowe, zadania skryptowe, serwisowe, użytkownika, własne zadania</td><td>Działa</td><td>Moduły 3–5</td></tr>
<tr><td>Bramki wykluczająca, równoległa, inkluzywna, z przepływem domyślnym</td><td>Działa</td><td>Lekcje 1–2</td></tr>
<tr><td>Bramka zdarzeniowa, pośrednie zdarzenie sygnału</td><td>Działa, z ścieżką REST na każdy sygnał</td><td>Lekcja 4</td></tr>
<tr><td>Podproces osadzony, aktywność wywołująca</td><td>Działa</td><td>Lekcja 3</td></tr>
<tr><td>Timery, zdarzenia brzegowe</td><td>Omawiamy dalej</td><td>Moduł 8</td></tr>
<tr><td>Zdarzenia błędu, kompensacja</td><td>Omawiamy dalej</td><td>Moduł 9</td></tr>
<tr><td>Zdarzenia wiadomości</td><td>Omawiamy dalej</td><td>Moduł 10</td></tr>
<tr><td>Bramka złożona (complex)</td><td>Nie działa: build kończy się błędem</td><td>Poniżej</td></tr>
</tbody>
</table>
<p>Bramka złożona nie przechodzi walidacji generatora:</p>
""" + code('text', C['COMPLEX']) + r"""
<p>To dobra wiadomość w złym opakowaniu: model z nieobsługiwanym elementem nie trafi na produkcję, bo zatrzyma go build. Komunikat bywa jednak mało czytelny, jak tu „Split has no type”, więc warto znać listę obsługiwanych elementów, zanim zacznie się modelować.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Aktywności wielokrotne lepiej modelować w edytorze</b></div><p>Silnik ma aktywności wielokrotne (multi-instance), ale wymagają one dokładnej struktury wejść, którą generuje edytor. Nasze dwie próby napisania jej ręcznie w XML nie przeszły: raz podproces wykonał się tylko raz z pustym elementem, raz wygenerowany kod się nie skompilował. Jeśli potrzebujesz pętli po kolekcji, narysuj ją w edytorze Apache KIE i sprawdź testem (moduł 17).</p></aside>
"""),
],
quiz=[
("Jak wskazuje się przepływ domyślny bramki wykluczającej w jBPM?", ["Warunkiem return true", "Atrybutem default na bramce", "Nazwą przepływu", "Nie da się"], 1, "Przepływ domyślny nie ma warunku."),
("Co zwrócił start, gdy żaden warunek bramki nie pasował, a przepływu domyślnego nie było?", ["201", "400 z komunikatem o braku poprawnego wyjścia", "Instancja czekała", "404"], 1, "Instancja została na liście w stanie błędu."),
("Co pokazała zmieniająca się kolejność Pack i Invoice?", ["Błąd silnika", "Kolejność gałęzi równoległych nie jest gwarantowana", "Gałęzie działają w osobnych wątkach", "Bramka zbierająca nie działa"], 1, "Silnik przechodzi gałęzie kolejno w jednym wątku."),
("Jak dane trafiają do procesu wywoływanego przez aktywność wywołującą?", ["Dziecko widzi wszystkie zmienne rodzica", "Przez jawne mapowanie wejść i wyjść", "Przez Data Index", "Przez sygnał"], 1, "customer stał się message, a receipt wrócił do rodzica."),
("Co usuwa processType=\"Private\"?", ["Cały REST procesu", "Tylko metodę startu POST", "Data Index", "Sygnały"], 1, "Odczyt, zmiana i DELETE zostały."),
("Co oznacza kod 412 przy wysłaniu sygnału?", ["Błąd serwera", "Instancja teraz nie czeka na ten sygnał", "Brak uprawnień", "Zła nazwa procesu"], 1, "Na przykład gdy jest już zakończona."),
("Co się stało z modelem zawierającym bramkę złożoną?", ["Działał jak inkluzywna", "Build zakończył się błędem walidacji", "Silnik ją pominął", "Działał bez zmian"], 1, "Komunikat brzmiał: Split has no type."),
],
)
