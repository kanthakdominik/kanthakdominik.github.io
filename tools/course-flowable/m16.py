import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm16_code.py'))
code = C['code']

M = dict(
n=16, t="Historia i zapytania", short="Historia", track="Operacje i jakość",
intro="Co silnik zapisuje w historii na każdym poziomie, poziom historii dla jednego procesu, dziennik zadań, zapytania przez API i zapytania natywne w SQL, a na koniec sprzątanie historii: wbudowane czyszczenie, usuwanie partiami i to, gdzie robić raporty, żeby nie obciążać silnika.",
lessons=[
("Poziomy historii", r"""
<p>Każde wykonanie procesu zostawia ślad w tabelach <code>ACT_HI_*</code>. Ile tego śladu będzie, decyduje ustawienie <code>flowable.history-level</code>. W aplikacji Spring Boot domyślny poziom to <code>audit</code>. Żeby zobaczyć różnice, ten sam krótki proces uruchomiliśmy na każdym poziomie i policzyliśmy nowe wiersze w tabelach historii:</p>
""" + code('text', C['LEVELS']) + r"""
<table>
<thead><tr><th>Poziom</th><th>Co dostajesz</th><th>Kiedy wybrać</th></tr></thead>
<tbody>
<tr><td><code>none</code></td><td>Nic. Po zakończeniu instancja znika bez śladu.</td><td>Procesy techniczne, w których liczy się tylko wynik</td></tr>
<tr><td><code>activity</code></td><td>Instancje, przebieg aktywności i ostatnie wartości zmiennych, ale bez zadań użytkownika i bez powiązań z ludźmi</td><td>Rzadko: brak zadań w historii to zwykle problem</td></tr>
<tr><td><code>audit</code></td><td>Do tego zadania i to, kto był kandydatem, kto przejął i kto zakończył</td><td>Domyślny wybór dla procesów biznesowych</td></tr>
<tr><td><code>full</code></td><td>Do tego każda zmiana każdej zmiennej osobno</td><td>Gdy trzeba odtworzyć, jak zmieniały się dane, na przykład w audycie</td></tr>
</tbody>
</table>
<p>Poziom ustawia się dla całego silnika, ale jeden proces może go zmienić we własnej definicji. Przy silniku na poziomie <code>full</code> proces techniczny z poziomem <code>none</code> nie zapisał w historii ani jednego wiersza. To przydatne dla procesów uruchamianych tysiące razy dziennie, na przykład dla okresowych zadań kontrolnych:</p>
""" + code('xml', C['PER_PROCESS']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Te same nazwy poziomów</b></div><p>Camunda 7 ma te same cztery poziomy, bo oba silniki wyrosły z Activiti. Różni się domyślny poziom w starterze Spring Boot (tam <code>full</code>) i to, że Camunda 7 pozwala też na własny poziom historii jako klasę. Zmieniając silnik, porównaj, czego twoje raporty naprawdę potrzebują.</p></aside>
"""),
("Co dokładnie trafia do historii", r"""
<p>Historia przebiegu to wiersz na każdy element, przez który przeszedł token, także na każdy przepływ sekwencji. Nasz proces z czterema elementami zostawił siedem wierszy:</p>
""" + code('text', C['ACTS']) + r"""
<p>Przy dużych procesach to szybko rośnie: proces ze stu elementami, wykonany milion razy, to ponad sto milionów wierszy w <code>ACT_HI_ACTINST</code>. Ta tabela zwykle pierwsza zajmuje najwięcej miejsca w bazie.</p>
<h4>Zmienne i ich zmiany</h4>
<p>Tabela <code>ACT_HI_VARINST</code> trzyma jedną wartość na zmienną: ostatnią. Na poziomie <code>full</code> dochodzi tabela <code>ACT_HI_DETAIL</code>, w której każde przypisanie jest osobnym wierszem. Skrypt w naszym procesie ustawiał <code>total</code> dwa razy i obie wartości zostały zapisane:</p>
""" + code('text', C['DETAILS']) + r"""
<h4>Dziennik zadań</h4>
<p>Historia zadań mówi, kto zakończył zadanie i kiedy. Nie mówi, kto je przejął, oddał, przekazał dalej, zmienił termin. Do tego służy dziennik zadań, który jest domyślnie wyłączony i nie ma ustawienia w pliku YAML. Włącza się go w konfiguracji silnika:</p>
""" + code('java', C['TASKLOG_CFG']) + code('text', C['TASKLOG']) + r"""
<p>W teście pole użytkownika w dzienniku było puste, bo żaden użytkownik nie był zalogowany. W aplikacji ze Spring Security z modułu 14 dziennik zapisuje, kto wykonał operację. Dziennik pozwala też dopisać własne wpisy przez <code>createHistoricTaskLogEntryBuilder</code>, na przykład zmianę statusu w systemie zewnętrznym.</p>
"""),
("Zapytania o historię", r"""
<p>Serwis historii ma zapytania dla każdego rodzaju danych: instancji, aktywności, zadań, zmiennych, szczegółów, dziennika zadań. Działają jak zapytania o dane bieżące z modułu 7: warunki łączysz wywołaniami metod, a wynik bierzesz jako liczbę, jeden wiersz, listę albo stronę listy.</p>
""" + code('java', C['QUERIES']) + r"""
<ol>
<li><code>includeProcessVariables()</code> dołącza zmienne do instancji jednym zapytaniem. Bez tego każda instancja na liście oznacza osobne zapytanie o jej zmienne.</li>
<li>Warunki na zmiennych zamieniają się w złączenia z tabelą zmiennych. Każdy kolejny warunek to kolejne złączenie, więc zapytanie z pięcioma warunkami na dużej historii potrafi być wolne.</li>
<li>Blok <code>or()</code> i <code>endOr()</code> łączy warunki alternatywą. Poza blokiem warunki łączą się koniunkcją.</li>
<li><code>listPage(od, ile)</code> zawsze z sortowaniem. Bez sortowania kolejność wierszy zależy od bazy i strony mogą się powtarzać.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Historia nie ma indeksów pod twoje zapytania</b></div><p>Flowable tworzy indeksy pod zapytania, których sam potrzebuje. Wyszukiwanie po wartości zmiennej albo po dacie zakończenia w dużej historii może skanować całe tabele. Jeśli ekran aplikacji regularnie szuka w historii, sprawdź plan zapytania w bazie i dodaj własny indeks albo przenieś to wyszukiwanie poza silnik.</p></aside>
"""),
("Zapytania natywne", r"""
<p>Gdy API nie wystarcza, każde zapytanie ma wersję natywną. Piszesz SQL, a silnik zamienia wynik na te same obiekty co zwykłe zapytanie. Nazwę tabeli warto pobrać z serwisu zarządzania zamiast wpisywać ją na sztywno, bo silnik może działać z prefiksem tabel albo w innym schemacie:</p>
""" + code('java', C['NATIVE']) + r"""
<p>Parametry podaje się w składni <code>#{nazwa}</code>, a nie przez sklejanie tekstu. Silnik przekazuje je do bazy jako parametry zapytania, więc nie ma ryzyka wstrzyknięcia SQL z danych użytkownika.</p>
<table>
<thead><tr><th>Zaleta</th><th>Koszt</th></tr></thead>
<tbody>
<tr><td>Dowolne złączenia, także z własnymi tabelami aplikacji</td><td>Zależność od wewnętrznego schematu, który może się zmienić przy aktualizacji</td></tr>
<tr><td>Wynik jako zwykłe obiekty Flowable</td><td>SQL musi zwracać wszystkie kolumny tabeli głównej</td></tr>
<tr><td>Pełna kontrola nad planem zapytania</td><td>Różnice składni między bazami (typy kolumn wartości zmiennych: <code>LONG_</code>, <code>DOUBLE_</code>, <code>TEXT_</code>)</td></tr>
</tbody>
</table>
<p>Zapytania natywne traktuj jak wyjątek, opisany testem. Test z modułu 15, który uruchamia takie zapytanie na prawdziwych danych, wyłapie zmianę schematu po aktualizacji Flowable, zanim zrobi to produkcja.</p>
"""),
("Sprzątanie historii", r"""
<p>Historia rośnie bez końca, dopóki ktoś jej nie usunie. Flowable ma wbudowane czyszczenie, które jest domyślnie wyłączone:</p>
""" + code('yaml', C['CLEAN_YAML']) + r"""
<p>Po włączeniu silnik zakłada timer, który codziennie o pierwszej w nocy tworzy partię (batch) usuwania instancji zakończonych dawniej niż podany okres. Usuwanie wykonują zwykłe joby asynchroniczne, po kawałku. Przebieg z przestawionym zegarem:</p>
""" + code('text', C['CLEAN_LOG']) + r"""
<ol>
<li>Usuwane są tylko instancje zakończone. Instancja, która trwa dwa lata, zostaje razem z całą swoją historią.</li>
<li>Okres liczy się od zakończenia instancji, a nie od startu.</li>
<li>Silnik spraw ma własny timer czyszczenia i sprząta historię spraw osobno.</li>
<li>Usuwanie idzie przez wykonawcę jobów, więc na węźle z wyłączonym wykonawcą nic się nie wydarzy.</li>
</ol>
<h4>Usuwanie ręczne</h4>
<p>Gdy potrzebujesz innej reguły, na przykład krótszego okresu dla jednego procesu, usuń historię sam. Zapytania o historię instancji mają trzy sposoby usuwania, zależnie od liczby wierszy:</p>
""" + code('java', C['DELETE']) + r"""
<p>W teście usunięcie partią po dwie instancje zostawiło tylko instancję, która jeszcze trwała, razem z jej zmiennymi. Usuwanie wielu instancji w jednej transakcji jest proste, ale przy setkach tysięcy wierszy zablokuje tabele i może przekroczyć limit czasu transakcji. Partia dzieli tę pracę na kawałki wykonywane przez joby.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Zdecyduj o retencji przed produkcją</b></div><p>Ustal z biznesem i działem prawnym, jak długo historia ma być dostępna, i włącz czyszczenie od pierwszego dnia. Usunięcie pierwszego roku historii z dużej bazy to operacja na wiele godzin, a włączone od początku czyszczenie co noc usuwa tylko jeden dzień.</p></aside>
"""),
("Historia a raporty", r"""
<p>Tabele historii są zaprojektowane pod potrzeby silnika: krótkie zapytania o jedną instancję, o zadania użytkownika, o przebieg. Raporty biznesowe zadają inne pytania: ile zamówień zakończyło się w zeszłym miesiącu, jaki był średni czas pakowania według magazynu, ile reklamacji przekroczyło termin. Takie zapytania czytają miliony wierszy i robią to w tej samej bazie, w której silnik wykonuje procesy.</p>
<table>
<thead><tr><th>Podejście</th><th>Zalety</th><th>Wady</th></tr></thead>
<tbody>
<tr><td>Raporty wprost na <code>ACT_HI_*</code></td><td>Nic nie trzeba budować</td><td>Obciąża bazę silnika, zależy od wewnętrznego schematu, przestaje działać po czyszczeniu historii</td></tr>
<tr><td>Kopia bazy do odczytu (replika)</td><td>Nie obciąża bazy głównej</td><td>Ten sam schemat i te same ograniczenia czyszczenia</td></tr>
<tr><td>Własne zdarzenia do hurtowni danych</td><td>Model danych pod raporty, historia niezależna od czyszczenia</td><td>Trzeba zbudować i utrzymać eksport</td></tr>
</tbody>
</table>
<p>Trzeci sposób jest najczystszy. Słuchacz zdarzeń silnika albo słuchacze wykonania z modułu 6 publikują fakty biznesowe (zamówienie przyjęte, spakowane, wysłane) do kolejki albo tabeli raportowej, w formacie, który rozumie zespół raportowy. Historia silnika służy wtedy do obsługi bieżących spraw i może być krótka.</p>
<aside class="call c7"><div class="call-h"><span class="tag">Porównanie</span><b>Camunda 7 i Camunda 8</b></div><p>Camunda 7 przechowuje historię w tej samej bazie, jak Flowable, i ma podobne czyszczenie, ale z czasem życia ustawianym dla każdej definicji procesu. Camunda 8 rozdziela wykonanie od historii: silnik eksportuje rekordy do osobnego magazynu danych, z którego korzystają Operate i Tasklist. To, co we Flowable trzeba zbudować samemu, w Camundzie 8 jest częścią architektury, ale też kolejnym systemem do utrzymania.</p></aside>
"""),
],
quiz=[
("Jaki poziom historii ma domyślnie Flowable w Spring Boot?", ["none", "activity", "audit", "full"], 2, "Camunda 7 w starterze Spring Boot ma domyślnie full."),
("Czego brakuje w historii na poziomie activity w porównaniu z audit?", ["Instancji procesów", "Zmiennych", "Zadań użytkownika i powiązań z ludźmi", "Przebiegu aktywności"], 2, "W teście: TASKINST=0 i IDENTITYLINK=0."),
("Gdzie trafia każda osobna zmiana zmiennej na poziomie full?", ["ACT_HI_VARINST", "ACT_HI_DETAIL", "ACT_HI_ACTINST", "ACT_RU_VARIABLE"], 1, "VARINST trzyma tylko ostatnią wartość."),
("Jak wyłączyć historię dla jednego procesu przy silniku na poziomie full?", ["Nie da się", "Rozszerzeniem flowable:historyLevel w definicji procesu", "Usuwając historię po zakończeniu", "Atrybutem isExecutable"], 1, "Proces z historyLevel none nie zapisał w teście ani jednego wiersza."),
("Jak bezpiecznie przekazać parametr do zapytania natywnego?", ["Skleić go z tekstem SQL", "Składnią #{nazwa} i metodą parameter", "Przez zmienną procesu", "Nie da się"], 1, "Silnik przekazuje go do bazy jako parametr zapytania."),
("Które instancje usuwa wbudowane czyszczenie historii?", ["Wszystkie starsze niż okres", "Tylko zakończone dawniej niż podany okres", "Tylko anulowane", "Tylko instancje z błędem"], 1, "Trwająca instancja zostaje z całą historią."),
("Dlaczego duże ilości historii usuwać partią, a nie jednym deleteWithRelatedData?", ["Partia jest dokładniejsza", "Jedna transakcja na setki tysięcy wierszy blokuje tabele i może przekroczyć limit czasu", "deleteWithRelatedData nie usuwa zmiennych", "Partia usuwa też instancje trwające"], 1, "Partia dzieli pracę na joby wykonywane kawałkami."),
],
)
