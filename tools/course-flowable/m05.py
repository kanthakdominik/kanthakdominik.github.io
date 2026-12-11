import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm05_code.py'))
code = C['code']

M = dict(
n=5, t="Wyrażenia, zmienne i skrypty", short="Wyrażenia i zmienne", track="BPMN w Flowable",
intro="Język wyrażeń Flowable, funkcje do bezpiecznej pracy ze zmiennymi, lambdy i rekordy z wersji 8.0, typy zmiennych i to, jak trafiają do bazy, zakresy zmiennych oraz zmienne JSON na Jacksonie 3. Przykłady i wyniki pochodzą z testów uruchomionych na Flowable 8.0.0.",
lessons=[
("Język wyrażeń", r"""
<p>Prawie każde miejsce w modelu Flowable, w którym coś zależy od danych, przyjmuje <strong>wyrażenie</strong>. Silnik używa języka UEL (Unified Expression Language, ten sam, który zna się z JSP i JSF) w implementacji JUEL, rozszerzonej przez Flowable o własne funkcje. Wyrażenie zapisuje się w nawiasach <code>${...}</code>:</p>
""" + code('xml', C['WHERE']) + r"""
<p>W wyrażeniu można używać zmiennych procesu po nazwie, operatorów porównania i arytmetyki (<code>${amount * 1.23}</code> daje <code>147.6</code>), wywołań metod (<code>${'ORD-'.concat(order.id)}</code>) i beanów Springa po nazwie. Dostępny jest też obiekt <code>execution</code>, czyli bieżące wykonanie, z jego identyfikatorami i metodami.</p>
<p>Silnik rozwiązuje nazwę w wyrażeniu w ustalonej kolejności: najpierw szuka zmiennej o tej nazwie w bieżącym zakresie i zakresach nadrzędnych, potem beana w kontekście Springa. Jeśli nie znajdzie ani jednego, ani drugiego, wykonanie kończy się wyjątkiem <code>Unknown property used in expression</code>. Dotyczy to także operatora <code>empty</code>: wyrażenie <code>${empty discount}</code> przy braku zmiennej <code>discount</code> nie zwraca <code>true</code>, tylko rzuca ten sam wyjątek.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Zmienna o nazwie beana</b></div><p>Ponieważ zmienne mają pierwszeństwo przed beanami, zmienna procesu nazwana tak jak bean (na przykład <code>pricing</code>) przesłoni go we wszystkich wyrażeniach tej instancji. Taki błąd jest trudny do znalezienia, bo model i kod wyglądają poprawnie. Dobrą praktyką są nazwy beanów, które nie wyglądają jak dane, na przykład z końcówką <code>Service</code>.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Ten sam język, inne rozszerzenia</b></div><p>Camunda 7 też używa JUEL, więc składnia i większość zachowań są takie same. Różnią się dodatki: funkcje <code>variables:</code> i lambdy są specyficzne dla Flowable, a Camunda 7 miała własne funkcje, takie jak <code>dateTime()</code>. W Camundzie 8 nie ma JUEL wcale; tam wszystkie wyrażenia pisze się w FEEL.</p></aside>
"""),
("Funkcje variables:", r"""
<p>Wyjątek przy brakującej zmiennej jest dobrym zabezpieczeniem przed literówkami, ale bywa uciążliwy, gdy zmienna naprawdę jest opcjonalna. Do takich sytuacji Flowable dodaje do języka wyrażeń zestaw funkcji z prefiksem <code>variables:</code> (albo krótszym <code>vars:</code>). Ich wspólną cechą jest to, że pierwszym argumentem jest <em>nazwa</em> zmiennej, a nie jej wartość, więc brak zmiennej nie powoduje błędu:</p>
""" + code('xml', C['FUNCS']) + r"""
<table>
<thead><tr><th>Funkcja</th><th>Co zwraca</th></tr></thead>
<tbody>
<tr><td><code>get</code>, <code>getOrDefault</code></td><td>Wartość zmiennej; druga wersja zwraca wartość domyślną, gdy zmiennej nie ma</td></tr>
<tr><td><code>exists</code></td><td>Czy zmienna istnieje</td></tr>
<tr><td><code>isEmpty</code>, <code>isNotEmpty</code></td><td>Czy zmienna jest pusta: brak, <code>null</code>, pusty tekst albo pusta kolekcja</td></tr>
<tr><td><code>equals</code>, <code>notEquals</code></td><td>Porównanie z wartością, z rozsądnym traktowaniem różnych typów liczbowych</td></tr>
<tr><td><code>lowerThan</code>, <code>lowerThanOrEquals</code>, <code>greaterThan</code>, <code>greaterThanOrEquals</code></td><td>Porównania; mają krótkie formy, takie jak <code>gt</code></td></tr>
<tr><td><code>contains</code>, <code>containsAny</code></td><td>Czy kolekcja, tekst albo tablica JSON zawiera podane wartości</td></tr>
</tbody>
</table>
<p>Najczęstsze zastosowanie to warunki na przepływach. Warunek <code>${variables:getOrDefault(discount, 0) &gt; 10}</code> działa niezależnie od tego, czy ktoś ustawił rabat, a <code>${variables:contains(tags, 'vip')}</code> sprawdza listę bez pisania pętli.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Nazwa zmiennej, nie ścieżka</b></div><p>Funkcje <code>variables:</code> oczekują nazwy zmiennej procesu. Ścieżka do pola obiektu, na przykład <code>customer.tags</code>, nie zadziała tak, jak można by się spodziewać: w teście na Flowable 8.0 <code>variables:contains(customer.tags, 'gold')</code> zwróciło <code>false</code>, choć tablica zawierała tę wartość. Jeśli potrzebujesz pola obiektu, odwołaj się do niego zwykłym wyrażeniem albo zapisz je wcześniej jako osobną zmienną.</p></aside>
"""),
("Lambdy i rekordy w wersji 8.0", r"""
<p>Flowable 8.0 rozszerzył język wyrażeń o dwie rzeczy, które wcześniej wymagały pisania beanów pomocniczych: <strong>lambdy</strong> i obsługę <strong>rekordów Javy</strong>. Weźmy rekord zamówienia i listę trzech zamówień o kwotach 50, 150 i 300:</p>
""" + code('java', C['LAMBDA']) + code('xml', C['LAMBDA_EXPR']) + r"""
<p>Lambdy działają z metodą <code>stream()</code> na kolekcjach, więc filtrowanie, mapowanie i sumowanie da się zapisać bezpośrednio w warunku albo w wyrażeniu zadania. Pola rekordu można czytać na dwa sposoby: jak właściwość (<code>order.amount</code>) albo przez wywołanie metody dostępowej (<code>order.amount()</code>); oba dają ten sam wynik.</p>
<p>Zwróć uwagę na <code>implements Serializable</code> w definicji rekordu. Bez tego Flowable nie zapisze rekordu jako zmiennej: start instancji kończy się błędem <em>couldn't find a variable type that is able to serialize</em>. Rekordy nie są serializowalne domyślnie, a silnik musi zapisać każdą zmienną w bazie.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Lambda w modelu to nadal logika w modelu</b></div><p>Proste filtrowanie w warunku bramki jest czytelne. Gdy wyrażenie zaczyna mieć trzy operacje na strumieniu i zagnieżdżone warunki, przenieś je do metody beana z testem jednostkowym i wywołaj w modelu jedną linijką. Analityk czytający diagram zobaczy wtedy nazwę reguły, a nie jej implementację.</p></aside>
"""),
("Typy zmiennych", r"""
<p>Każda zmienna procesu trafia do tabeli <code>ACT_RU_VARIABLE</code> (a jej historia do <code>ACT_HI_VARINST</code>) z typem, który silnik dobiera sam na podstawie klasy wartości. Test, który zapisał po jednej zmiennej każdego rodzaju, pokazał w kolumnie <code>TYPE_</code> takie typy:</p>
<table>
<thead><tr><th>Wartość w Javie</th><th>Typ w bazie</th><th>Uwagi</th></tr></thead>
<tbody>
<tr><td><code>String</code></td><td><code>string</code>, <code>longString</code></td><td>Długi tekst (tu 5000 znaków) trafia do osobnej tabeli binarnej</td></tr>
<tr><td><code>Integer</code>, <code>Long</code>, <code>Double</code>, <code>Boolean</code></td><td><code>integer</code>, <code>long</code>, <code>double</code>, <code>boolean</code></td><td>Przechowywane w kolumnach, więc dają się wyszukiwać</td></tr>
<tr><td><code>Date</code>, <code>LocalDate</code>, <code>LocalDateTime</code>, <code>Instant</code></td><td><code>date</code>, <code>localdate</code>, <code>localdatetime</code>, <code>instant</code></td><td>Typy dat z <code>java.time</code> mają własne typy</td></tr>
<tr><td><code>UUID</code>, <code>byte[]</code></td><td><code>uuid</code>, <code>bytes</code></td><td></td></tr>
<tr><td>Węzeł JSON Jacksona</td><td><code>json</code></td><td>Zapisany jako tekst JSON; pola są dostępne w wyrażeniach</td></tr>
<tr><td><code>ArrayList</code>, <code>HashMap</code>, rekord <code>Serializable</code></td><td><code>serializable</code></td><td>Zapisane serializacją Javy jako blob</td></tr>
</tbody>
</table>
<p>Ostatni wiersz jest najważniejszy w praktyce. Lista, mapa czy własny obiekt są zapisywane <strong>serializacją Javy</strong>: w bazie leży binarny blob, którego nie da się przeszukać zapytaniem ani przeczytać spoza Javy, a zmiana klasy (nowe pole, zmieniony pakiet) potrafi uniemożliwić odczyt zmiennych zapisanych wcześniej. Instancje procesów żyją często miesiącami, więc ten problem pojawia się przy pierwszym poważniejszym wdrożeniu.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Proste typy i JSON zamiast obiektów</b></div><p>Zespoły, które dobrze znoszą lata utrzymania, trzymają w procesie proste wartości (identyfikatory, kwoty, statusy, daty), a złożone dane jako JSON albo w ogóle poza silnikiem, w bazie aplikacji, z identyfikatorem w zmiennej. Serializowane obiekty Javy to najczęstsza przyczyna nieudanych aktualizacji, jaką spotyka się w projektach na silnikach z rodziny Activiti.</p></aside>
"""),
("Zakres zmiennych: lokalne i przejściowe", r"""
<p>Zmienne nie należą po prostu do instancji procesu. Należą do <strong>wykonania</strong> (execution), a wykonania tworzą drzewo: instancja procesu jest korzeniem, podproces ma własne wykonanie, a w środku podprocesu działa jeszcze jedno, które przechodzi przez zadania. Kod delegata ma trzy sposoby zapisu i każdy trafia gdzie indziej:</p>
""" + code('java', C['SCOPE']) + r"""
<ol>
<li><strong><code>setVariable</code></strong> szuka zmiennej o tej nazwie w górę drzewa. Jeśli ją znajdzie, nadpisuje ją tam, gdzie leży; jeśli nie, tworzy ją na poziomie instancji procesu. Dlatego w teście zmienna <code>status</code> ustawiona w zadaniu wewnątrz podprocesu była widoczna na poziomie całego procesu.</li>
<li><strong><code>setVariableLocal</code></strong> zapisuje zmienną na bieżącym wykonaniu i nigdzie wyżej. W teście zmienna <code>attempt</code> była widoczna tylko na wykonaniu wewnątrz podprocesu i zniknęła razem z nim.</li>
<li><strong><code>setTransientVariable</code></strong> w ogóle nie trafia do bazy. Żyje tylko do najbliższego punktu zapisu, czyli do końca bieżącej transakcji, i przydaje się do dużych danych pośrednich, na przykład surowej odpowiedzi usługi, z której kolejny krok wyciągnie dwa pola.</li>
</ol>
<p>Zmienne lokalne są niezbędne przy pętlach wielokrotnych: każda instancja zadania wielokrotnego ma własne wykonanie, a zmienna zapisana zwykłym <code>setVariable</code> trafiłaby do wspólnej instancji procesu, gdzie równoległe gałęzie nadpisywałyby ją sobie nawzajem.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Ten sam model zakresów</b></div><p>Drzewo wykonań i reguły <code>setVariable</code> kontra <code>setVariableLocal</code> są w Camundzie 7 takie same, bo pochodzą ze wspólnego przodka. Zmienne przejściowe Camunda 7 obsługiwała przez <code>Variables.objectValue(..., true)</code> i podobne, a Flowable ma dla nich osobne metody <code>setTransientVariable</code>; to jedna z pierwszych funkcji, które Flowable dodał po forku.</p></aside>
"""),
("JSON na Jacksonie 3", r"""
<p>Zmienna typu <code>json</code> to węzeł drzewa Jacksona zapisany w bazie jako tekst. W Flowable 8.0 domyślnym Jacksonem jest wersja 3, której klasy leżą w pakiecie <code>tools.jackson.databind</code>, a nie w dawnym <code>com.fasterxml.jackson.databind</code>:</p>
""" + code('java', C['JSON']) + r"""
<p>W wyrażeniach pola takiego obiektu czyta się jak właściwości: <code>${customer.vip}</code> zwraca <code>true</code>, a <code>${customer.name}</code> zwraca <code>Anna</code>. Po odczycie z silnika zmienna jest znowu obiektem <code>tools.jackson.databind.node.ObjectNode</code>, więc kod, który z nią pracuje, musi używać Jacksona 3.</p>
<p>Przy aktualizacji z Flowable 7 ta zmiana dotyka każdego miejsca, w którym kod tworzy albo czyta zmienne JSON, i każdego skryptu, który wywołuje metody węzłów, bo część z nich zmieniła nazwy. Flowable daje na to okres przejściowy: właściwość <code>flowable.variable-json-mapper=jackson2</code> przywraca Jacksona 2 dla zmiennych, dopóki kod nie zostanie przeniesiony.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>JSON jako kontrakt danych procesu</b></div><p>Jeśli proces potrzebuje złożonej struktury, na przykład danych klienta z adresem i listą zgód, zapisz ją jako JSON zamiast serializowanego obiektu. Taki JSON przeczytasz z REST API, z historii i z SQL, przeżyje zmianę klas w aplikacji, a w wyrażeniach dostęp do pól jest tak samo wygodny.</p></aside>
"""),
],
quiz=[
("Co się stanie, gdy wyrażenie ${discount > 0} trafi na brak zmiennej discount?", ["Zwróci false", "Potraktuje discount jako 0", "Wykonanie skończy się wyjątkiem Unknown property used in expression", "Pominie przepływ"], 2, "Brak zmiennej i beana o tej nazwie to wyjątek; dla zmiennych opcjonalnych są funkcje variables:."),
("Które wyrażenie bezpiecznie obsłuży brak zmiennej discount?", ["${discount ?: 0}", "${variables:getOrDefault(discount, 0)}", "${empty discount}", "${discount == null}"], 1, "Funkcje variables: przyjmują nazwę zmiennej, więc jej brak nie jest błędem."),
("Dlaczego rekord Order musiał implementować Serializable?", ["Bo lambdy wymagają Serializable", "Bo silnik musi zapisać zmienną w bazie, a dla zwykłego obiektu używa serializacji Javy", "Bo rekordy nie działają w wyrażeniach", "Bo Jackson 3 tego wymaga"], 1, "Bez Serializable silnik nie ma typu zmiennej, który zapisze rekord."),
("Jak w bazie ląduje zmienna typu ArrayList?", ["Jako JSON", "Jako osobne wiersze", "Jako blob serializacji Javy (typ serializable)", "Nie da się jej zapisać"], 2, "Listy i mapy są serializowane; takiego bloba nie da się przeszukać ani przeczytać spoza Javy."),
("Gdzie trafia zmienna zapisana przez setVariable w zadaniu wewnątrz podprocesu, jeśli nigdzie wcześniej nie istniała?", ["Na bieżące wykonanie", "Na wykonanie podprocesu", "Na instancję procesu", "Do zmiennych przejściowych"], 2, "setVariable szuka zmiennej w górę drzewa, a gdy jej nie ma, tworzy ją na poziomie instancji procesu."),
("Czym różni się zmienna przejściowa od zwykłej?", ["Jest widoczna tylko w historii", "Nie trafia do bazy i żyje do końca bieżącej transakcji", "Jest zawsze lokalna dla zadania", "Jest szyfrowana"], 1, "Zmienne przejściowe służą do danych pośrednich, których nie trzeba utrwalać."),
("W jakim pakiecie są klasy JSON zmiennych w Flowable 8.0?", ["com.fasterxml.jackson.databind", "tools.jackson.databind", "org.flowable.json", "jakarta.json"], 1, "Domyślny jest Jackson 3 z pakietem tools.jackson; jackson2 można przywrócić właściwością flowable.variable-json-mapper."),
],
)
