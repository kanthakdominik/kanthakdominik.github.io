import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm11_code.py'))
code = C['code']

M = dict(
n=11, t="DMN w procesie", short="DMN w procesie", track="Reguły i decyzje",
intro="Rabat zależny od poziomu klienta i kwoty to typowa decyzja, której nie warto zaszywać w bramkach procesu. W Apache KIE model DMN leży obok BPMN w zasobach aplikacji, a generator robi z niego osobny endpoint REST i pozwala wywołać go z zadania reguł biznesowych. W tym module piszemy mały model z tabelą decyzyjną i wyrażeniem FEEL, odpytujemy go bezpośrednio, a potem wpinamy w proces wyceny. Sprawdzamy też, jak silnik reaguje na brakujące dane, zły typ i dwie pasujące reguły, bo tu kryje się kilka niespodzianek.",
lessons=[
("Model DMN i jego endpoint", r"""
<p>Silnik decyzji przychodzi razem z silnikiem procesów, jeśli zamiast <code>jbpm-quarkus</code> użyjesz artefaktu z Droolsem. Wersję podaje <code>kogito-bom</code> z modułu 3:</p>
""" + code('xml', C['POM']) + r"""
<p>Model kładzie się obok procesu. Plik <code>.dmn</code> to zwykły XML w standardzie OMG, więc można go narysować w dowolnym edytorze DMN albo napisać ręcznie, jak tutaj:</p>
""" + code('text', C['TREE']) + r"""
""" + code('xml', C['DMN']) + r"""
<p>Model ma dwa wejścia i dwie decyzje. <em>Discount</em> to tabela decyzyjna, a <em>Needs approval</em> to jedno wyrażenie FEEL, które korzysta z wyniku pierwszej decyzji i z kwoty. Elementy <code>informationRequirement</code> mówią silnikowi, w jakiej kolejności liczyć.</p>
<p>Przy budowaniu generator utworzył zasób REST nazwany od modelu, a nie od pliku. Usługa wystartowała w 1,9 sekundy:</p>
""" + code('text', C['ENDPOINTS']) + r"""
""" + code('text', C['EVAL']) + r"""
<p>Krótka odpowiedź to cały kontekst DMN: wejścia i wyniki decyzji pod ich nazwami, także tą ze spacją. Gdy potrzebujesz wiedzieć, co się działo w środku, wołasz wariant <code>dmnresult</code>:</p>
""" + code('text', C['RESULT']) + r"""
<table>
<thead><tr><th>Pole</th><th>Co zawiera</th></tr></thead>
<tbody>
<tr><td><code>dmnContext</code></td><td>To samo, co krótka odpowiedź</td></tr>
<tr><td><code>messages</code></td><td>Wszystkie komunikaty z oceny modelu, z poziomem i typem</td></tr>
<tr><td><code>decisionResults</code></td><td>Każda decyzja osobno: wynik, własne komunikaty i <code>evaluationStatus</code> (<code>SUCCEEDED</code>, <code>SKIPPED</code>, <code>FAILED</code>)</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Ten sam standard, inny sposób wdrożenia</b></div><p>Camunda 7 i 8 czytają ten sam format DMN i ten sam język FEEL, więc model z tej lekcji przeniesiesz bez zmian w treści. Różni się wdrożenie: w Camundzie 8 model trafia do klastra i wywołuje się go po <code>decisionId</code>, a w Apache KIE staje się częścią kodu usługi i dostaje własny endpoint już przy budowaniu.</p></aside>
"""),
("Tabela decyzyjna i polityka trafień", r"""
<p>Tabela <em>Discount</em> ma politykę <code>FIRST</code>: reguły czyta się od góry, a wygrywa pierwsza pasująca. Dlatego złoty klient z kwotą 1200 dostaje 0,15, chociaż pasuje też do drugiej reguły.</p>
<table>
<thead><tr><th>#</th><th>Tier</th><th>Amount</th><th>Discount</th></tr></thead>
<tbody>
<tr><td>1</td><td><code>"gold"</code></td><td><code>&gt;= 1000</code></td><td>0.15</td></tr>
<tr><td>2</td><td><code>"gold"</code></td><td><code>-</code></td><td>0.10</td></tr>
<tr><td>3</td><td><code>"silver"</code></td><td><code>&gt;= 1000</code></td><td>0.05</td></tr>
<tr><td>4</td><td><code>-</code></td><td><code>-</code></td><td>0</td></tr>
</tbody>
</table>
<p>Ostatnia reguła łapie wszystko inne, więc nieznany poziom klienta po prostu dostaje zero. Wyrażenie <em>Needs approval</em> i tak wymaga akceptacji, bo kwota przekracza 5000:</p>
""" + code('text', C['PLATINUM']) + r"""
<p>Żeby zobaczyć, co robią inne polityki, dodałem drugi model z tymi samymi regułami bez ostatniej i z polityką <code>UNIQUE</code>, która zakłada, że pasuje dokładnie jedna reguła:</p>
""" + code('text', C['UNIQUE']) + r"""
<ol>
<li><strong>Nakładające się reguły to błąd, a nie wybór.</strong> Przy <code>UNIQUE</code> silnik nie zgaduje, którą regułę wziąć: odpowiada 500, decyzja ma stan <code>FAILED</code>, a zależna od niej <code>SKIPPED</code>. Komunikat podaje numery reguł, które się nałożyły.</li>
<li><strong>Brak dopasowania nie jest błędem.</strong> Klient <code>bronze</code> dostał <code>null</code> z kodem 200 i jedynie ostrzeżeniem w <code>messages</code>. Krótka odpowiedź <code>POST /Pricing</code> tego ostrzeżenia w ogóle nie pokazuje.</li>
<li><strong>Null rozchodzi się dalej.</strong> <code>null &gt; 0.1 or 10 &gt; 5000</code> to w FEEL <code>null</code>, a nie <code>false</code>, więc druga decyzja też zwróciła pustą wartość. FEEL używa logiki trójwartościowej.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Zawsze reguła domyślna albo wartość domyślna</b></div><p>Tabela, której wynik trafia do procesu, powinna mieć ostatnią regułę z samymi myślnikami albo wartość domyślną wyjścia. Inaczej przypadek, o którym nikt nie pomyślał, wraca jako <code>null</code> z kodem 200 i dopiero proces musi zgadywać, co to znaczy.</p></aside>
"""),
("Gdy dane wejściowe są złe", r"""
<p>Dwa najczęstsze problemy z danymi to brakujące pole i pole złego typu. Silnik traktuje je zupełnie inaczej. Brak kwoty kończy się błędem (wynik skrócony do najważniejszych pól):</p>
""" + code('text', C['MISSING']) + r"""
<p>Obie decyzje mają stan <code>SKIPPED</code>, a komunikaty typu <code>REQ_NOT_FOUND</code> mówią dokładnie, której zależności zabrakło. Odpowiedź ma kod 500, chociaż to błąd klienta, a nie serwera. Zupełnie inaczej wygląda tekst w miejscu liczby:</p>
""" + code('text', C['WRONG']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Zły typ znika po cichu</b></div><p>Napis <code>"lots"</code> zamienił się w <code>Amount: null</code>, a ocena przeszła z kodem 200, bez żadnego komunikatu. Tabela dopasowała regułę 2 z myślnikiem w kolumnie kwoty i zwróciła rabat 0,10. Wyrażenie <em>Needs approval</em> zwróciło <code>null</code>. Włączenie właściwości <code>-Dorg.kie.dmn.runtime.typecheck=true</code> przy starcie niczego tu nie zmieniło.</p></div>
<table>
<thead><tr><th>Sytuacja</th><th>Kod</th><th>Co widać</th></tr></thead>
<tbody>
<tr><td>Brak wymaganego wejścia</td><td>500</td><td><code>REQ_NOT_FOUND</code>, decyzje <code>SKIPPED</code></td></tr>
<tr><td>Zły typ wejścia</td><td>200</td><td>Wejście zamienione na <code>null</code>, brak komunikatu</td></tr>
<tr><td>Kilka reguł przy <code>UNIQUE</code></td><td>500</td><td><code>FEEL_EVALUATION_ERROR</code>, decyzja <code>FAILED</code></td></tr>
<tr><td>Żadna reguła nie pasuje</td><td>200</td><td><code>null</code> i ostrzeżenie tylko w <code>dmnresult</code></td></tr>
</tbody>
</table>
<p>Wniosek jest prosty: dane trzeba sprawdzić, zanim trafią do modelu. W procesie robi to typ zmiennej. Zmienna <code>amount</code> jest typu <code>BigDecimal</code>, więc napis zostałby odrzucony już przy tworzeniu instancji, a do DMN trafia zawsze liczba albo nic.</p>
"""),
("Zadanie reguł biznesowych w procesie", r"""
<p>Proces wyceny ma dwie zmienne wejściowe, <code>tier</code> i <code>amount</code>, zadanie reguł <em>Price</em> i bramkę, która kieruje drogie zamówienia do kierownika. Zadanie reguł wskazuje model DMN przez implementację <code>http://www.jboss.org/drools/dmn</code> i dwa wejścia o stałych nazwach:</p>
""" + code('xml', C['BPMN']) + r"""
<ol>
<li><strong><code>namespace</code> i <code>model</code></strong> to przestrzeń nazw i nazwa z elementu <code>definitions</code> modelu, podane jako stałe. Opcjonalne wejście <code>decision</code> zawęża ocenę do jednej decyzji, tu go nie podaję, więc liczą się wszystkie.</li>
<li><strong>Pozostałe wejścia</strong> mają nazwy elementów <code>inputData</code> z modelu, czyli <code>Tier</code> i <code>Amount</code>. Zmienne procesu mogą nazywać się inaczej, bo łączy je mapowanie.</li>
<li><strong>Wyjścia</strong> mają nazwy decyzji. Nazwa <code>Needs approval</code> ze spacją zadziałała bez żadnych zabiegów.</li>
</ol>
<p>Dalej bramka sprawdza wynik zwykłym warunkiem Javy. Sprawdzenie <code>null</code> nie jest tu ozdobą: poprzednia lekcja pokazała, że decyzja może zwrócić pustą wartość.</p>
""" + code('xml', C['COND']) + r"""
""" + code('text', C['PROC_RUN']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>decisionRef zamiast przestrzeni nazw</b></div><p>W Camundzie 7 zadanie reguł ma <code>camunda:decisionRef</code> z kluczem decyzji i <code>camunda:resultVariable</code> z mapowaniem wyniku, na przykład <code>singleEntry</code>. W Camundzie 8 element <code>zeebe:calledDecision</code> ma <code>decisionId</code> i <code>resultVariable</code>. W obu przypadkach wynik trafia do jednej zmiennej, a w Apache KIE każda decyzja ma osobne wyjście, które mapujesz na własną zmienną procesu.</p></aside>
"""),
("Błąd decyzji w procesie", r"""
<p>Ostatni eksperyment łączy dwa poprzednie: proces dostaje zamówienie bez kwoty, więc model DMN nie ma wymaganego wejścia.</p>
""" + code('text', C['PROC_ERR']) + r"""
<p>Odpowiedź na żądanie startu wskazuje węzeł <code>r</code>, czyli zadanie reguł, i przekazuje komunikaty DMN w treści wyjątku. Instancja zostaje na liście w stanie błędu, ale endpoint zarządzania przypisuje błąd do węzła <code>start</code>. To ten sam efekt co w module 9: błąd zdarzył się w tym samym żądaniu, które utworzyło instancję, więc silnik nie zdążył zapisać, że token dotarł dalej.</p>
<p>Brakującą kwotę można dopisać, a potem spróbować ponownie:</p>
""" + code('text', C['PROC_FIX']) + r"""
<ol>
<li><strong><code>PATCH</code> działa na instancji w błędzie.</strong> Zmienna została zapisana, chociaż odpowiedź pokazuje tylko zmienne wyjściowe.</li>
<li><strong><code>retrigger</code> odpada.</strong> Silnik próbuje ponowić węzeł startowy i odmawia z kodem 400.</li>
<li><strong><code>skip</code> wykonuje całość od nowa.</strong> Tym razem z kwotą 1200, więc decyzja dała rabat 0,15 i trasę do kierownika. Tutaj to wystarczy, bo przed zadaniem reguł nie ma kroków z efektami ubocznymi. W module 9 ta sama operacja zarezerwowała podróż drugi raz.</li>
</ol>
<div class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Instancja w błędzie zostaje tylko w pamięci</b></div><p>Tak było bez dodatku trwałości. W module 9 z trwałością JDBC to samo żądanie wycofało transakcję i instancji nie było wcale. Klient, który dostał 500, powinien więc traktować zamówienie jako nieprzyjęte w obu przypadkach.</p></div>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Decyzja nie powinna móc wywrócić procesu</b></div><p>Wymagane pola zabezpiecz typem zmiennej i walidacją przy starcie, a w tabeli zostaw regułę domyślną. Wtedy zadanie reguł zawsze zwraca wynik, a bramka za nim ma tylko dwie drogi do wyboru, zamiast trzeciej w postaci instancji w błędzie.</p></aside>
"""),
],
quiz=[
("Jaki adres dostał wygenerowany endpoint modelu z pliku pricing.dmn o nazwie Pricing?", ["/pricing.dmn", "/Pricing", "/dmn/pricing", "/decisions"], 1, "Zasób nazywa się od modelu, a /Pricing.dmn zwraca 404."),
("Czym różni się POST /Pricing/dmnresult od POST /Pricing?", ["Niczym", "Zwraca też komunikaty i stan każdej decyzji", "Zwraca XML modelu", "Działa tylko z procesu"], 1, "Ma pola messages i decisionResults z evaluationStatus."),
("Co zwrócił model przy polityce UNIQUE, gdy pasowały reguły 1 i 2?", ["Wynik reguły 1", "Wynik reguły 2", "Błąd 500 z numerami obu reguł", "null z kodem 200"], 2, "Decyzja dostała stan FAILED, a zależna SKIPPED."),
("Co się stało, gdy w miejscu liczby Amount przyszedł napis?", ["Błąd 400", "Błąd 500 z REQ_NOT_FOUND", "Amount zamienił się w null, kod 200, bez komunikatu", "Napis został przekonwertowany"], 2, "Typecheck nie pomógł, dane trzeba sprawdzić wcześniej."),
("Ile wynosi w FEEL wyrażenie null > 0.1 or false?", ["false", "true", "null", "Błąd"], 2, "FEEL używa logiki trójwartościowej."),
("Jak zadanie reguł biznesowych wskazuje model DMN?", ["Atrybutem decisionRef", "Wejściami namespace i model z wartościami z definitions", "Nazwą pliku", "Adresem URL endpointu"], 1, "Implementacja to http://www.jboss.org/drools/dmn."),
("Co pomogło dokończyć instancję po błędzie z brakującą kwotą?", ["retrigger", "PATCH kwoty, a potem skip", "Ponowny POST", "Nic, trzeba usunąć instancję"], 1, "retrigger odmówił z kodem 400, bo błąd przypisano do węzła startowego."),
],
)
