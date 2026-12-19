import os, runpy
here = os.path.dirname(os.path.abspath(__file__))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm09_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=9, t="Trwające instancje i przełączenie", short="Przełączenie", track="Dane i przełączenie",
intro="W chwili przełączenia baza jest pełna rzeczy w toku: zadań użytkowników, timerów, zadań asynchronicznych, zadań zewnętrznych z blokadami i zmiennych. Ten moduł sprawdza, co z nich fork przejmuje bez słowa, a co wymaga przygotowania jeszcze na Camundzie. Najwięcej uwagi dostają zmienne serializowane z nazwą klasy z pakietu org.camunda, bo to one potrafią zatrzymać pracę po przełączeniu i zablokować drogę powrotu.",
lessons=[
("Co czeka w bazie w chwili przełączenia", r"""
<p>Kopia bazy z laboratorium ma zamówienia w trzech typowych stanach: W-200 i W-201 czekają na akceptację, a przy każdym zadaniu tyka trzydniowy timer brzegowy; W-203 ma zadanie asynchroniczne przed wysyłką. W tabeli zadań wygląda to tak:</p>
""" + code('text', C['STATE']) + r"""
<p>Żaden z tych wierszy nie zawiera niczego, co zmieniło nazwę w forku. Typy zadań i konfiguracje obsługi, takie jak <code>timer-transition</code> czy <code>async-continuation</code>, to wewnętrzne nazwy silnika, wspólne dla Camundy i obu forków. Tak samo jest z zadaniami użytkowników, subskrypcjami komunikatów i drzewem wykonań. Ryzyko leży gdzie indziej:</p>
<table>
<thead><tr><th>Co jest w bazie</th><th>Czy fork to przejmie</th><th>Na co uważać</th></tr></thead>
<tbody>
<tr><td>Zadania użytkowników, subskrypcje, wykonania</td><td>Tak, bez zmian</td><td>Nic</td></tr>
<tr><td>Timery</td><td>Tak</td><td>Timery, których termin minął w czasie przerwy, odpalą zaraz po starcie (lekcja 2)</td></tr>
<tr><td>Zadania asynchroniczne</td><td>Tak</td><td>Blokady zostawione przez zatrzymaną Camundę i zawieszone definicje zadań (lekcje 2 i 5)</td></tr>
<tr><td>Zadania zewnętrzne</td><td>Tak</td><td>Blokady workerów wygasają według własnego czasu, niezależnie od silnika</td></tr>
<tr><td>Delegaty i wyrażenia w modelach</td><td>Tak</td><td>Nazwy Twoich klas i beanów nie zmieniają się</td></tr>
<tr><td>Zmienne serializowane Javą</td><td>Zależy od klasy</td><td>Klasa z pakietu <code>org.camunda</code> nie istnieje w forku (lekcje 3 i 4)</td></tr>
</tbody>
</table>
"""),
("Timery i zadania asynchroniczne po zmianie silnika", r"""
<p>Żeby nie czekać trzech dni, przesunęliśmy termin timera zamówienia W-201 na wczoraj, gdy żaden silnik nie działał, i uruchomiliśmy Operatona z włączonym job executorem:</p>
""" + code('text', C['TIMER']) + r"""
<p>Timer odpalił 0,2 sekundy po starcie aplikacji, a zamówienie zakończyło się na zdarzeniu „Expired”. Zadanie asynchroniczne W-203, utworzone kiedyś przez Camundę, wykonało się w tej samej chwili. Fork nie odróżnia zadań utworzonych przez siebie od zadań utworzonych przez Camundę, bo w bazie nie ma takiej informacji.</p>
<p>Wynikają z tego trzy rzeczy do zaplanowania:</p>
<ol>
<li><strong>Zaległe timery odpalą wszystkie naraz.</strong> Jeśli przerwa trwa godzinę, wszystko, co miało się wydarzyć w tej godzinie, ruszy w pierwszych sekundach po starcie forka. Policz takie timery zapytaniem o <code>duedate_</code> w <code>act_ru_job</code> i sprawdź, czy systemy po drugiej stronie wytrzymają taki szczyt.</li>
<li><strong>Blokady zatrzymanej Camundy.</strong> Zadanie, które Camunda pobrała i nie skończyła przed zatrzymaniem, ma w bazie właściciela blokady i jej termin. Fork weźmie je dopiero po wygaśnięciu blokady, domyślnie po pięciu minutach. Najprościej zatrzymywać Camundę łagodnie, po wcześniejszym wyłączeniu job executora.</li>
<li><strong>Zadania zewnętrzne zablokowane przez workery.</strong> Worker, który pobrał zadanie od Camundy, może je dokończyć na forku, bo REST i identyfikatory są te same. Jeśli worker zginął razem z Camundą, zadanie wróci do puli po swoim czasie blokady.</li>
</ol>
"""),
("Zmienne z klasami Camundy", r"""
<p>Zmienna serializowana Javą przechowuje w bazie bajty obiektu, a w kolumnie <code>TEXT2_</code> nazwę jego klasy. Dopóki to klasa z Twojego kodu, jak <code>shop.Order</code>, fork czyta ją bez problemu. Kłopot zaczyna się, gdy w zmiennej siedzi obiekt klasy Camundy. Najczęstszy przykład to zapisanie w całości mapy zwróconej przez <code>execution.getVariables()</code>, która jest obiektem <code>VariableMapImpl</code>:</p>
""" + code('text', C['SNAPSHOT_C7']) + r"""
<p>Po przełączeniu na Operatona ta sama instancja zachowuje się tak:</p>
""" + code('text', C['SNAPSHOT_FORK']) + r"""
<table>
<thead><tr><th>Operacja</th><th>Wynik</th></tr></thead>
<tbody>
<tr><td>Odczyt wszystkich zmiennych z deserializacją (domyślnie w REST, Tasklist, Cockpit)</td><td>Błąd ENGINE-09017 dla całej instancji</td></tr>
<tr><td>Odczyt bez deserializacji albo pojedynczej innej zmiennej</td><td>Działa</td></tr>
<tr><td>Zmienne formularza zadania</td><td>Błąd</td></tr>
<tr><td>Zakończenie zadania bez odczytu tej zmiennej</td><td>Działa</td></tr>
<tr><td>Pobranie zadania zewnętrznego bez listy zmiennych</td><td>Działa, ale worker dostaje surowe bajty; z <code>deserializeValues</code> błąd</td></tr>
</tbody>
</table>
<p>Proces może więc iść dalej, ale każde narzędzie, które pokazuje wszystkie zmienne, przestaje działać dla tej instancji. W CIB seven jest tak samo, bo tam ta klasa nazywa się <code>org.cibseven.bpm.engine.variable.impl.VariableMapImpl</code>, a klasy o starej nazwie nie ma w żadnym archiwum.</p>
""" + frame('warn', 'Uwaga', 'Nie tylko VariableMap', r"""<p>Ten sam problem ma każdy obiekt z pakietu <code>org.camunda</code> w zmiennej serializowanej Javą, a także Twój obiekt, który zawiera pole takiego typu, na przykład wartość typowaną albo węzeł Spin. Nazwa klasy w <code>TEXT2_</code> pokazuje tylko klasę główną, więc obiekt z polem typu Camundy wyjdzie dopiero przy próbie odczytu na kopii bazy.</p>""") + r"""
"""),
("Konwersja przed przełączeniem i droga powrotu", r"""
<p>Takie zmienne trzeba znaleźć i przepisać jeszcze na Camundzie, bo tylko ona potrafi je odczytać. Zacznij od zapytania o <code>act_ru_variable</code> z <code>type_ = 'serializable'</code> i nazwą klasy z <code>org.camunda</code>, a następnie spróbuj odczytać wszystkie zmienne każdej trwającej instancji na kopii bazy z forkiem; to wyłapie także obiekty z polami typów Camundy. Samą konwersję najprościej zrobić przez REST albo Java API Camundy: odczytać wartość i zapisać ją z powrotem w formie, która nie zależy od klasy silnika:</p>
""" + code('text', C['CONVERT']) + r"""
<p>Po konwersji zmienna ma typ <code>json</code> i fork czyta całą instancję bez błędu. Bieżąca wartość w historii (<code>/history/variable-instance</code>) też ma już nową postać. Stary wpis zostaje tylko w szczegółach historii: <code>/history/detail</code> zwraca dla niego pole <code>errorMessage</code> z ENGINE-09017 zamiast wartości, ale nie przerywa całego zapytania. Zwykle można to zaakceptować i usunąć razem ze starą historią. Trzeba też poprawić kod, który takie zmienne zapisuje, bo inaczej po przełączeniu fork będzie tworzył nowe, tym razem z własną nazwą klasy.</p>
<p>Ta druga strona jest ważna dla drogi powrotu. Zmienna zapisana przez fork z klasą z jego pakietu jest nieczytelna dla Camundy:</p>
""" + code('text', C['REVERSE']) + r"""
<p>Dopóki chcesz zachować możliwość powrotu na Camundę, kod nie może zapisywać do zmiennych obiektów klas silnika, ani Camundy, ani forka. Najprościej to wymusić, wyłączając serializację Javy dla nowych zmiennych i używając JSON dla obiektów domenowych.</p>
"""),
("Kolejność kroków i przełączenie bez przestoju", r"""
<p>Najprostsze przełączenie to krótka przerwa: Camunda stop, skrypty, fork start. Czy da się bez przerwy? Uruchomiliśmy Camundę i Operatona jednocześnie na tej samej bazie, każde z job executorem i workerem wysyłki, i poprowadziliśmy przez nie 60 zamówień na krzyż:</p>
""" + code('text', C['DUAL']) + r"""
<p>Wszystkie zamówienia się zakończyły, bez incydentów i bez błędów zadań, a zadania asynchroniczne rozłożyły się między oba silniki. Krótki okres, w którym działają oba, jest więc technicznie możliwy i pozwala przełączać ruch stopniowo. Warunki są dwa: oba silniki muszą rozumieć te same modele (moduł 7), a żaden nie może zapisywać zmiennych z klasami silnika (poprzednia lekcja).</p>
""" + frame('warn', 'Uwaga', 'Zawieszone definicje zadań przechodzą na fork', r"""<p>Kuszący sposób na wyciszenie Camundy przed przełączeniem to zawieszenie definicji zadań. Ten stan jest jednak zapisany w bazie, więc fork go dziedziczy:</p>""" + code('text', C['SUSPEND']) + r"""<p>Jeśli używasz zawieszenia, aktywacja musi być w planie przełączenia jako osobny krok. Do wyciszenia samej Camundy lepiej nadaje się wyłączenie job executora w jej konfiguracji.</p>""") + r"""
<p>Kolejność, która sprawdziła się w laboratorium:</p>
<ol>
<li><strong>Dni wcześniej, na Camundzie.</strong> Konwersja zmiennych z klasami silnika, indeksy z <code>CONCURRENTLY</code> (moduł 8), próba całości na kopii bazy.</li>
<li><strong>Wyciszenie.</strong> Job executor Camundy wyłączony, ruch przychodzący wstrzymany albo skierowany do kolejki.</li>
<li><strong>Zatrzymanie i kopia.</strong> Łagodne zatrzymanie Camundy, kopia zapasowa bazy.</li>
<li><strong>Skrypty.</strong> W transakcji, z zatrzymaniem na błędzie, przed pierwszym startem forka.</li>
<li><strong>Start forka.</strong> Najpierw jedna instancja, przegląd logu startu (lista wtyczek, brak błędów), potem pozostałe.</li>
<li><strong>Sprawdzenie.</strong> Zaległe timery i zadania asynchroniczne wykonane, odczyt zmiennych kilku trwających instancji, jedno pełne przejście nowego procesu.</li>
<li><strong>Ruch.</strong> Wznowienie ruchu przychodzącego i workerów.</li>
</ol>
"""),
],
quiz=[
("Czy fork wykona zadanie asynchroniczne utworzone przez Camundę 7.24?", ["Nie, trzeba je utworzyć ponownie", "Tak, w bazie nie ma informacji, który silnik je utworzył", "Tylko po migracji instancji", "Tylko w CIB seven"], 1, "Typy zadań i konfiguracje obsługi są wspólne."),
("Co się stanie z timerami, których termin minął w czasie przerwy?", ["Przepadną", "Odpalą zaraz po starcie forka", "Zostaną przesunięte o czas przerwy", "Trzeba je aktywować ręcznie"], 1, "W laboratorium timer odpalił 0,2 s po starcie."),
("Co pokaże fork przy odczycie wszystkich zmiennych instancji ze zmienną klasy org.camunda...VariableMapImpl?", ["Pustą mapę", "Błąd ENGINE-09017 dla całej instancji", "Ostrzeżenie w logu", "Zmienną jako tekst"], 1, "Klasy o starej nazwie nie ma w forku."),
("Które działanie zadziałało mimo takiej zmiennej?", ["Zmienne formularza zadania", "Zakończenie zadania bez odczytu tej zmiennej", "Odczyt wszystkich zmiennych z deserializacją", "fetchAndLock z deserializeValues"], 1, "Proces może iść dalej, ale narzędzia pokazujące zmienne przestają działać."),
("Gdzie trzeba przepisać takie zmienne?", ["Na forku po przełączeniu", "Na Camundzie przed przełączeniem, bo tylko ona je odczyta", "W bazie zapytaniem UPDATE", "Nigdzie, fork je skonwertuje"], 1, "Na przykład odczyt przez REST i zapis jako Json."),
("Czy Camunda i Operaton mogą działać jednocześnie na tej samej bazie?", ["Nie, baza odrzuci drugi silnik", "Tak, 60 zamówień przeszło bez incydentów", "Tylko bez job executora", "Tylko w trybie tylko do odczytu"], 1, "Pod warunkiem wspólnych modeli i braku zmiennych z klasami silnika."),
("Co się stanie z definicjami zadań zawieszonymi na Camundzie przed przełączeniem?", ["Fork je aktywuje", "Zostaną zawieszone także na forku", "Zostaną usunięte", "Fork odmówi startu"], 1, "Stan zawieszenia jest zapisany w bazie."),
],
)
