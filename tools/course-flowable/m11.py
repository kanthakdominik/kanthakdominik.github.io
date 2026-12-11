import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm11_code.py'))
code = C['code']

M = dict(
n=11, t="DMN w Flowable", short="DMN", track="CMMN i DMN",
intro="Tabele decyzyjne i język ich komórek, polityki trafień, wywołanie decyzji z kodu, usługi decyzyjne, zadania DMN w procesach i sprawach, testowanie decyzji oraz historia wykonań. Moduł pokazuje też miejsca, w których DMN we Flowable różni się od tego, co zna się z Camundy, bo kilka z nich daje błędne wyniki bez żadnego komunikatu.",
lessons=[
("Tabela decyzyjna i język komórek", r"""
<p>Silnik DMN uruchamia się w Spring Boot razem z pozostałymi i wdraża pliki <code>.dmn</code> z katalogu <code>dmn/</code>. Flowable przyjmuje przestrzeń nazw DMN 1.3 i rozumie tabele decyzyjne, wymagania informacyjne między decyzjami i usługi decyzyjne. Nasz przykład wybiera przewoźnika na podstawie kraju i wagi paczki:</p>
""" + code('xml', C['TABLE']) + r"""
<h4>Komórki to nie FEEL</h4>
<p>To najważniejsza rzecz w całym module. Specyfikacja DMN opisuje komórki tabel w języku FEEL i tak działa to w Camundzie. Flowable zamienia każdą komórkę wejściową na wyrażenie JUEL: do tekstu komórki dokleja nazwę wejścia i operator. Komórka <code>&lt; 5</code> w kolumnie wagi staje się wyrażeniem <code>#{weight &lt; 5}</code>, a komórka <code>"PL"</code> staje się <code>#{country == "PL"}</code>. Konstrukcje znane z FEEL, które nie pasują do tego schematu, nie działają:</p>
<table>
<thead><tr><th>Komórka</th><th>Wynik w Flowable 8.0</th></tr></thead>
<tbody>
<tr><td><code>"PL"</code>, <code>&lt; 5</code>, <code>&gt;= 1000</code>, <code>!= "BLOCKED"</code></td><td>Działa</td></tr>
<tr><td><code>-</code></td><td>Działa: dowolna wartość</td></tr>
<tr><td><code>${weight &gt;= 5 &amp;&amp; weight &lt;= 30}</code></td><td>Działa: komórka zaczynająca się od <code>${</code> jest całym wyrażeniem</td></tr>
<tr><td><code>${collection:anyOf(country, '"DE","CZ"')}</code></td><td>Działa, tak samo <code>noneOf</code>, <code>allOf</code>, <code>contains</code></td></tr>
<tr><td><code>[5..30]</code>, <code>"DE","CZ"</code></td><td>Błąd parsowania przy wykonaniu</td></tr>
<tr><td><code>not("BLOCKED")</code></td><td>Brak błędu, ale reguła nigdy nie pasuje</td></tr>
</tbody>
</table>
""" + code('text', C['FEEL_ERR']) + code('xml', C['COLL']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Cicha pomyłka z not()</b></div><p>Komórka <code>not("BLOCKED")</code> zamienia się w <code>segment == not("BLOCKED")</code>. JUEL próbuje zanegować napis, porównuje wynik z segmentem i zawsze dostaje fałsz. W teście rabat dla klienta VIP wyszedł 15 zamiast 16, bez wyjątku i bez ostrzeżenia. Tabela przeniesiona z Camundy albo napisana według przykładów FEEL z internetu może więc działać, ale liczyć źle.</p></aside>
<p>Komórki wyjściowe działają podobnie: literał albo wyrażenie <code>${...}</code>. Zwróć uwagę na typy. Literał <code>12</code> w kolumnie typu <code>number</code> wrócił jako <code>12.0</code>, ale wynik wyrażenia <code>${weight * 3}</code> dla 4 kg wrócił jako liczba całkowita <code>12</code>. Kod, który porównuje wyniki, musi być na to przygotowany.</p>
"""),
("Polityki trafień", r"""
<p>Polityka trafień mówi, co zrobić, gdy pasuje więcej niż jedna reguła. Flowable obsługuje polityki ze specyfikacji: <code>UNIQUE</code>, <code>ANY</code>, <code>FIRST</code>, <code>PRIORITY</code>, <code>RULE ORDER</code>, <code>OUTPUT ORDER</code> i <code>COLLECT</code>, ta ostatnia także z agregacją <code>SUM</code>, <code>MIN</code>, <code>MAX</code> i <code>COUNT</code>. Cztery z nich sprawdziłem na przykładach:</p>
""" + code('text', C['RESULTS']) + r"""
<ol>
<li><strong><code>FIRST</code></strong> zwraca wynik pierwszej pasującej reguły w kolejności tabeli. Dlatego reguła „Freight” z samymi kreskami stoi na końcu i łapie wszystko, czego nie złapały wcześniejsze.</li>
<li><strong><code>COLLECT</code> z <code>SUM</code></strong> zbiera wszystkie pasujące reguły i sumuje ich wyniki. Klient VIP z zamówieniem na 1500 dostał 10 + 5 + 1 = 16 punktów rabatu.</li>
<li><strong><code>RULE ORDER</code></strong> zwraca wszystkie pasujące wiersze w kolejności tabeli, bez agregacji.</li>
<li><strong><code>UNIQUE</code></strong> wymaga, żeby pasowała co najwyżej jedna reguła. Dla kwoty 600 pasowały obie, więc wynik był pusty.</li>
</ol>
<h4>Naruszenie polityki</h4>
<p>Domyślnie (<code>flowable.dmn.strict-mode: true</code>) naruszenie polityki trafień to błąd. Wywołanie przez API zwróciło jednak pustą listę, a nie wyjątek. Dopiero ślad audytu pokazał <code>failed = true</code> i komunikat <code>HitPolicy UNIQUE violated.</code>. W procesie ta sama sytuacja kończy się wyjątkiem, o czym w lekcji 4.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Która polityka na start</b></div><p>W większości tabel wystarcza <code>UNIQUE</code> albo <code>FIRST</code> z regułą domyślną na końcu. <code>UNIQUE</code> wymusza porządek w regułach i zgłasza nakładanie się przedziałów. <code>FIRST</code> jest wygodniejszy, ale ukrywa nakładanie się reguł, bo zawsze wygrywa ta wyżej. <code>COLLECT</code> warto zostawić na sytuacje, w których wyniki naprawdę się sumują, takie jak punkty ryzyka czy rabaty.</p></aside>
"""),
("Wywołanie z kodu i usługi decyzyjne", r"""
<p>Decyzję można wywołać bez procesu, bezpośrednio z kodu. Przydaje się to w kontrolerze REST, który ma tylko policzyć cenę wysyłki, albo w testach. Służy do tego <code>DmnDecisionService</code> z budowniczym wywołania:</p>
""" + code('java', C['API']) + r"""
<table>
<thead><tr><th>Metoda</th><th>Wynik</th></tr></thead>
<tbody>
<tr><td><code>execute()</code></td><td>Lista wierszy, każdy jako mapa wyjść</td></tr>
<tr><td><code>executeWithSingleResult()</code></td><td>Jeden wiersz; wyjątek, gdy wierszy jest więcej</td></tr>
<tr><td><code>executeDecisionService()</code></td><td>Mapa: decyzja wyjściowa usługi → lista wierszy</td></tr>
<tr><td><code>executeWithAuditTrail()</code></td><td>Pełny ślad: wynik, każda reguła, błędy</td></tr>
</tbody>
</table>
<h4>Usługa decyzyjna</h4>
<p>Gdy decyzja zależy od innej decyzji, DMN opisuje to wymaganiem informacyjnym (<code>requiredDecision</code>). Usługa decyzyjna (<code>decisionService</code>) zbiera kilka powiązanych decyzji w jedną całość z jasnym wejściem i wyjściem. W naszym przykładzie ryzyko kredytowe zależy od punktacji, a punktacja od dochodu:</p>
""" + code('xml', C['SERVICE']) + code('java', C['SERVICE_JAVA']) + r"""
<p>Wywołujący podaje tylko dochód i dostaje ryzyko. Punktacja jest liczona w środku jako decyzja zamknięta (<code>encapsulatedDecision</code>) i nie pojawia się w wyniku. Usługa ma w repozytorium typ <code>decision_service</code>, a pojedyncze tabele typ <code>decision_table</code>.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>DecisionService i FEEL</b></div><p>Camunda 7 wywołuje decyzje przez <code>decisionService.evaluateDecisionByKey</code> i liczy komórki w FEEL (Scala FEEL w nowszych wersjach). Tabele z Camundy działają we Flowable tylko wtedy, gdy używają prostych porównań. Zakresy, listy i funkcje FEEL trzeba przepisać na wyrażenia, o czym przypomina moduł 20.</p></aside>
"""),
("Decyzje w procesach i sprawach", r"""
<p>W procesie BPMN decyzję wywołuje zadanie serwisowe typu <code>dmn</code>:</p>
""" + code('xml', C['BPMN_TASK']) + r"""
<p>Wynik trafia do zmiennych procesu, ale sposób zależy od liczby wierszy:</p>
""" + code('text', C['BPMN_VARS']) + r"""
<ol>
<li><strong>Jeden wiersz.</strong> Każde wyjście staje się osobną zmienną: <code>carrier</code> i <code>cost</code>.</li>
<li><strong>Kilka wierszy.</strong> Cała lista trafia do jednej zmiennej nazwanej kluczem decyzji, jako tablica JSON z Jacksona 3.</li>
<li><strong>Usługa decyzyjna.</strong> Też przez pole <code>decisionTableReferenceKey</code>: w Flowable 8.0 to pole jest wymagane, a podanie w nim klucza usługi decyzyjnej działa. Pole <code>decisionServiceReferenceKey</code> bez niego kończyło się wyjątkiem <code>decisionTableReferenceKey is a required field extension</code>.</li>
</ol>
<p>Kod, który czyta wynik, musi wiedzieć, której postaci się spodziewać. Tabela, która zwykle zwraca jeden wiersz, a czasem dwa, zmieni typ zmiennej w zależności od danych, dlatego zadania DMN najlepiej używać z politykami gwarantującymi jeden wiersz albo z agregacją.</p>
<h4>Gdy nic nie pasuje albo coś się nie uda</h4>
""" + code('text', C['BPMN_ERRORS']) + r"""
<p>W procesie oba przypadki kończą się wyjątkiem i wycofaniem transakcji, tak jak każdy błąd techniczny z modułu 8. Bez <code>decisionTaskThrowErrorOnNoHits</code> brak trafienia nie jest błędem, a proces idzie dalej bez nowych zmiennych, co zwykle wychodzi dopiero na następnej bramce.</p>
<h4>Decyzja w sprawie CMMN</h4>
""" + code('xml', C['CMMN_TASK']) + r"""
<p>Zadanie decyzyjne w sprawie działa tak samo: dla Czech i 10 kg sprawa dostała zmienne <code>carrier = EU courier</code> i <code>cost = 30</code>. Element <code>decision</code> z <code>externalRef</code> stoi po elemencie <code>case</code>, tak jak <code>process</code> w module 10.</p>
"""),
("Testowanie decyzji", r"""
<p>Tabele decyzyjne wyglądają niewinnie, ale to logika biznesowa jak każda inna i błędy w nich kosztują. Moduł pokazał już trzy sposoby, w jakie tabela może się pomylić bez wyjątku: niewspierana składnia FEEL, naruszenie polityki trafień i brak zmiennej wejściowej. We wszystkich trzech <code>execute()</code> zwraca pustą listę, jakby żadna reguła nie pasowała.</p>
<p>Brakująca zmienna wygląda w śladzie audytu tak samo jak inne błędy:</p>
""" + code('java', C['AUDIT']) + r"""
<p>Dlatego testy decyzji powinny zawsze używać <code>executeWithAuditTrail()</code> i sprawdzać <code>isFailed()</code>, zanim sprawdzą wynik. Test parametryzowany z JUnit 5 pozwala opisać tabelę przypadków obok tabeli reguł:</p>
""" + code('java', C['TEST']) + r"""
<p>Ten test przechodzi na naszej tabeli w Flowable 8.0. Dobrze dobrane przypadki obejmują każdą regułę co najmniej raz i każdą granicę przedziału z obu stron: 5 kg to już kurier, a 30 kg jeszcze kurier.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Analityk pisze przypadki, programista test</b></div><p>Tabele decyzyjne często zmienia ktoś z biznesu. Dobrze działa układ, w którym ta sama osoba dopisuje wiersz do pliku CSV z przypadkami testowymi, a test parametryzowany czyta ten plik przez <code>@CsvFileSource</code>. Zmiana reguły bez dopisania przypadku od razu wychodzi w przeglądzie, a zmiana, która psuje stary przypadek, zatrzymuje build.</p></aside>
"""),
("Historia decyzji", r"""
<p>Każde wykonanie decyzji zapisuje się w tabeli <code>ACT_DMN_HI_DECISION_EXECUTION</code> razem z pełnym śladem w JSON: wejściami, wynikiem każdej reguły i wynikiem końcowym. Gdy decyzję wywołał proces, wpis ma identyfikator instancji i aktywności, więc łatwo znaleźć, dlaczego dane zamówienie dostało danego przewoźnika:</p>
""" + code('java', C['HISTORY']) + r"""
<p>Ślad jednej decyzji z dwiema kolumnami wejściowymi i czterema regułami zajął w teście 944 bajty. Przy milionach decyzji dziennie to szybko rosnąca tabela. Historię można wyłączyć dla pojedynczego wywołania albo dla całego silnika:</p>
""" + code('java', C['NO_HISTORY']) + code('yaml', C['NO_HISTORY_YAML']) + r"""
<p>Wywołanie z <code>disableHistory()</code> nie dodało w teście żadnego wpisu do historii.</p>
<table>
<thead><tr><th>Sytuacja</th><th>Historia decyzji</th></tr></thead>
<tbody>
<tr><td>Decyzje z wpływem na klienta: cena, zgoda, odmowa</td><td>Włączona, bo trzeba umieć wyjaśnić wynik</td></tr>
<tr><td>Decyzje techniczne wywoływane bardzo często, na przykład routing</td><td>Wyłączona per wywołanie</td></tr>
<tr><td>Środowisko testów wydajności</td><td>Wyłączona globalnie</td></tr>
</tbody>
</table>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Czyszczenie historii</b></div><p>Historia DMN podlega tym samym zasadom czyszczenia co historia procesów, którymi zajmuje się moduł 16. Jeśli ślad jest potrzebny dłużej niż dane silnika, lepiej przepisać istotne pola do własnej tabeli audytowej niż trzymać latami całą historię Flowable.</p></aside>
"""),
],
quiz=[
("Jak Flowable interpretuje komórkę wejściową \"< 5\" w kolumnie weight?", ["Jako unary test FEEL", "Jako wyrażenie JUEL #{weight < 5}", "Jako skrypt Groovy", "Jako zapytanie SQL"], 1, "Flowable dokleja nazwę wejścia i operator do tekstu komórki."),
("Co się stanie z komórką [5..30] w Flowable 8.0?", ["Zadziała jak przedział", "Błąd parsowania przy wykonaniu", "Zostanie zignorowana", "Zamieni się na >= 5"], 1, "Zakresy FEEL nie są wspierane; zamiast nich ${weight >= 5 && weight <= 30}."),
("Dlaczego reguła z not(\"BLOCKED\") jest niebezpieczna?", ["Rzuca wyjątek przy wdrożeniu", "Nigdy nie pasuje i nie zgłasza błędu", "Pasuje zawsze", "Działa tylko w COLLECT"], 1, "W teście rabat wyszedł 15 zamiast 16 bez żadnego komunikatu."),
("Co zwróciło execute() przy naruszeniu polityki UNIQUE?", ["Wyjątek", "Pierwszy pasujący wiersz", "Pustą listę, a błąd był widoczny tylko w śladzie audytu", "Oba wiersze"], 2, "Testy decyzji powinny sprawdzać isFailed() w śladzie audytu."),
("Gdzie trafia wynik zadania DMN, gdy decyzja zwróci dwa wiersze?", ["Do dwóch zmiennych na każde wyjście", "Do jednej zmiennej nazwanej kluczem decyzji, jako tablica JSON", "Nigdzie, to błąd", "Do zmiennej result"], 1, "Jeden wiersz daje osobne zmienne, kilka wierszy jedną listę."),
("Które pole zadania DMN było w Flowable 8.0 wymagane także przy usłudze decyzyjnej?", ["decisionServiceReferenceKey", "decisionTableReferenceKey", "decisionRef", "decisionKey"], 1, "Klucz usługi decyzyjnej podany w decisionTableReferenceKey działa."),
("Jak wyłączyć historię dla jednego wywołania decyzji z kodu?", ["flowable.dmn.history-enabled=false", "disableHistory() na budowniczym wywołania", "Usunąć wpis z tabeli po wykonaniu", "Nie da się"], 1, "Ustawienie globalne wyłącza historię dla całego silnika."),
],
)
