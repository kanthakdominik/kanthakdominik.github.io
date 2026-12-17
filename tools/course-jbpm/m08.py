import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm08_code.py'))
code = C['code']

M = dict(
n=8, t="Czas: timery, terminy i kalendarz", short="Czas", track="Modelowanie i wykonanie",
intro="Procesy biznesowe czekają: na płatność, na decyzję, na koniec okresu. W tym module sprawdzamy timery BPMN w Apache KIE 10.2: startowy, pośredni i brzegowy, w wersji przerywającej i nieprzerywającej. Dochodzą do tego terminy zadań użytkownika, które przekazują zadanie komuś innemu, oraz kalendarz biznesowy. Na koniec pytamy, gdzie timery są przechowywane i co się z nimi dzieje, gdy usługa padnie w trakcie oczekiwania.",
lessons=[
("Trzy miejsca na timer", r"""
<p>Timer w BPMN może stać na początku procesu, w jego środku albo na krawędzi zadania. Zaczynamy od procesu <code>tick</code>, który uruchamia się sam według cyklu:</p>
""" + code('xml', C['TICK_XML']) + r"""
""" + code('text', C['TICK_RUN']) + r"""
<p>Zapis <code>R3/PT3S</code> to powtarzany interwał ISO 8601: trzy razy co trzy sekundy. Każde odpalenie utworzyło nową instancję, pierwsza powstała trzy sekundy po starcie usługi, a nie od razu. Bez żadnego dodatku timery działały, bo silnik ma wbudowany planista w pamięci.</p>
<p>Ciekawsze są timery brzegowe. Proces <code>invoice</code> czeka na opłacenie faktury i ma na zadaniu dwa timery naraz:</p>
""" + code('xml', C['INVOICE_XML']) + r"""
""" + code('text', C['INVOICE_RUN']) + r"""
<ol>
<li><strong>Timer nieprzerywający działa obok zadania.</strong> <code>cancelActivity="false"</code> sprawiło, że przypomnienia szły co dwie sekundy, a zadanie cały czas czekało.</li>
<li><strong>Timer przerywający kończy zadanie.</strong> Po siedmiu sekundach zadanie zostało anulowane, proces poszedł ścieżką eskalacji, a cykl przypomnień się zatrzymał.</li>
<li><strong>Zakończenie zadania anuluje oba timery.</strong> Gdy urzędnik opłacił fakturę przed czasem, w logu nie pojawiło się już nic:</li>
</ol>
""" + code('text', C['INVOICE_PAID']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Ta sama notacja, inny planista</b></div><p>Zapis ISO 8601 i semantyka timerów przerywających i nieprzerywających są takie same jak w Camundzie i Flowable. Różni się wykonawca: w Camundzie 7 timery są zadaniami job executora w bazie silnika, w Camundzie 8 rekordami w Zeebe, a w Apache KIE domyślnie żyją w pamięci usługi, o ile nie dodasz dodatku z ostatniej lekcji.</p></aside>
"""),
("Czas z danych procesu", r"""
<p>Stałe w modelu wystarczają rzadko. Proces <code>delay</code> bierze długość oczekiwania i datę z danych startowych:</p>
""" + code('xml', C['EXPR_XML']) + r"""
""" + code('text', C['EXPR_RUN']) + r"""
<p>Oba timery odpaliły dokładnie: pośredni po trzech sekundach, datowy o wskazanej godzinie. Ciekawsze jest to, co się dzieje przy złych danych:</p>
""" + code('text', C['EXPR_BAD']) + r"""
<table>
<thead><tr><th>Dane</th><th>Co zrobiła usługa</th><th>Czym to grozi</th></tr></thead>
<tbody>
<tr><td><code>"wait":"3 seconds"</code></td><td>500 przy starcie z identyfikatorem timera, instancja w stanie błędu</td><td>Mało: błąd widać od razu</td></tr>
<tr><td>Brak <code>wait</code></td><td>Timer odpalił natychmiast</td><td>Oczekiwanie znika bez śladu w odpowiedzi</td></tr>
<tr><td>Brak <code>until</code></td><td>201, potem błąd w logu; instancja na liście bez aktywnych węzłów i nie w stanie błędu</td><td>Instancja-zombie, której nie pokaże żadne zapytanie o błędy</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Sprawdź czas na wejściu, nie w timerze</b></div><p>Timer z wyrażeniem nie waliduje danych przy starcie procesu. Wartości czasu sprawdzaj przed startem albo w zadaniu skryptowym na początku procesu, gdzie błąd od razu zatrzyma instancję w czytelny sposób.</p></aside>
"""),
("Terminy zadań użytkownika", r"""
<p>Timer brzegowy reaguje w procesie. Czasem wystarczy jednak, żeby samo zadanie zmieniło właściciela, bez nowej ścieżki w modelu. Do tego służą terminy zadania, wpisywane jako wejścia o zarezerwowanych nazwach:</p>
""" + code('xml', C['DEADLINE_XML']) + r"""
""" + code('text', C['DEADLINE_RUN']) + r"""
<p>Nikt z urzędników nie przejął zadania w ciągu czterech sekund, więc lista kandydatów została zastąpiona szefem. Jedna osoba na liście oznacza od razu przypisanie, więc zadanie przeszło do stanu <code>Reserved</code>, a urzędnicy przestali je widzieć.</p>
<table>
<thead><tr><th>Wejście</th><th>Kiedy liczy się czas</th><th>Co robi</th></tr></thead>
<tbody>
<tr><td><code>NotStartedReassign</code></td><td>Dopóki nikt nie przejął zadania</td><td>Zmienia kandydatów, format <code>[users:a,b|groups:g]@[PT4S]</code></td></tr>
<tr><td><code>NotCompletedReassign</code></td><td>Dopóki zadanie nie jest zakończone</td><td>Jak wyżej, także dla przejętego zadania</td></tr>
<tr><td><code>NotStartedNotify</code>, <code>NotCompletedNotify</code></td><td>Jak wyżej</td><td>Wysyła powiadomienie, które trzeba obsłużyć osobnym dodatkiem (na przykład pocztą)</td></tr>
</tbody>
</table>
<p>Sprawdziliśmy przekazanie, powiadomień nie, bo wymagają serwera poczty albo Kafki. Format jest ten sam: lista par w nawiasach kwadratowych, znak <code>@</code> i czas w drugich nawiasach.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Terminy w zadaniu zamiast w modelu</b></div><p>W Camundzie 7 podobny efekt daje <code>dueDate</code> z własną logiką albo timer brzegowy z listenerem zmieniającym kandydatów, a w Camundzie 8 timer brzegowy. Apache KIE ma to wbudowane w samo zadanie, więc model nie rośnie od dodatkowych ścieżek.</p></aside>
"""),
("Kalendarz biznesowy", r"""
<p>Termin „trzy dni robocze” nie jest równy 72 godzinom. Apache KIE liczy czas według kalendarza biznesowego, jeśli w zasobach aplikacji jest plik <code>calendar.properties</code>:</p>
""" + code('properties', C['CALENDAR']) + r"""
<p>Dni tygodnia są numerowane od niedzieli (1) do soboty (7), a święta można podać pojedynczo albo jako zakres. Domyślne godziny pracy to 9–17, a strefa czasowa to strefa systemu, chyba że ustawisz <code>business.cal.timezone</code>. Zegar usługi wskazywał 4:01 UTC, czyli przed godzinami pracy:</p>
""" + code('text', C['CAL_OUT']) + r"""
<p>Żaden timer nie odpalił, łącznie z timerem startowym procesu <code>tick</code>. Kalendarz przesuwa każde odpalenie na najbliższy czas pracy. Żeby zobaczyć działanie w godzinach pracy, ustawiliśmy godziny obejmujące bieżący czas. Timery brzegowe i pośredni z czasem trwania zachowały się wtedy normalnie, ale wyszły dwa poważne problemy:</p>
""" + code('text', C['CAL_LOOP']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Kalendarz psuje timer startowy z cyklem i datę z wyrażenia</b></div><p>Z kalendarzem cykl <code>R3/PT3S</code> na zdarzeniu startowym nie skończył się po trzech razach: w osiem sekund powstało ponad 37 tysięcy instancji. Timer datowy z <code>#{until}</code> dostał wyrażenie dosłownie i wpadł w błąd parsowania. Jeśli używasz kalendarza, nie łącz go z timerami startowymi z cyklem ani z datami z wyrażeń, a każdy model z timerem sprawdź testem na tej samej konfiguracji co produkcja.</p></aside>
<p>Gdy reguły firmy są bardziej złożone niż godziny i święta, można podać własną klasę implementującą <code>BusinessCalendar</code> we właściwości <code>kogito.processes.businessCalendar</code>. Plik <code>calendar.properties</code> nie może wtedy istnieć.</p>
"""),
("Gdzie żyją timery", r"""
<p>Domyślny planista trzyma timery w pamięci, więc restart je kasuje razem z instancjami. Więcej uwagi wymaga konfiguracja, w której instancje są już w bazie, a timery nie:</p>
""" + code('text', C['JDBC_ONLY']) + r"""
<p>Instancja wróciła z bazy, ale jej timery zginęły. Nie przyszło żadne przypomnienie, eskalacja ani przekazanie do szefa, i nie przyjdzie już nigdy. Brakującym elementem jest planista zapisujący zadania czasowe w tej samej bazie:</p>
""" + code('xml', C['JOBS_POM']) + r"""
""" + code('text', C['JOBS_RUN']) + r"""
<ol>
<li><strong>Każdy timer to wiersz w <code>job_details</code>.</strong> Trzy zadania czasowe to eskalacja po siedmiu sekundach, następne przypomnienie i przekazanie zadania po czterech sekundach.</li>
<li><strong>Zaległy timer odpala po starcie.</strong> Usługa nie działała w chwili eskalacji, więc wykonała ją zaraz po ponownym uruchomieniu.</li>
<li><strong>Przegapione cykle nie są nadrabiane.</strong> Eskalacja przyszła pierwsza i anulowała zadanie razem z timerem przypomnień, więc licznik został na jednym.</li>
<li><strong>Stare instancje nie odzyskują timerów.</strong> Faktura z poprzedniej konfiguracji dalej wisi, bo jej timery nigdy nie trafiły do bazy.</li>
</ol>
<table>
<thead><tr><th>Konfiguracja</th><th>Instancje po restarcie</th><th>Timery po restarcie</th></tr></thead>
<tbody>
<tr><td>Bez dodatków</td><td>Znikają</td><td>Znikają</td></tr>
<tr><td><code>persistence-jdbc</code></td><td>Wracają</td><td>Znikają, instancje wiszą</td></tr>
<tr><td><code>persistence-jdbc</code> + <code>embedded-jobs-jpa</code></td><td>Wracają</td><td>Wracają, zaległe odpalają od razu</td></tr>
<tr><td>Osobny Jobs Service</td><td>Wracają</td><td>W osobnej usłudze (moduł 14)</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Trwałość procesów i timerów włączaj razem</b></div><p>Proces z timerem w usłudze z samym <code>persistence-jdbc</code> działa poprawnie aż do pierwszego restartu w trakcie oczekiwania. Potem instancje wiszą bez błędu. Dodatek trwałości procesów i planista z JPA powinny trafiać do projektu razem.</p></aside>
"""),
],
quiz=[
("Co znaczy timeCycle R3/PT3S na zdarzeniu startowym?", ["Jedna instancja co 3 minuty", "Trzy instancje co trzy sekundy", "Timer co 3 sekundy bez końca", "Start po 3 godzinach"], 1, "Pierwsza powstała trzy sekundy po starcie usługi."),
("Co robi timer brzegowy z cancelActivity=\"false\"?", ["Anuluje zadanie", "Uruchamia ścieżkę obok, zadanie dalej czeka", "Nic", "Restartuje zadanie"], 1, "Przypomnienia szły, a faktura dalej czekała na opłacenie."),
("Co się stało, gdy brakowało zmiennej z datą dla timeDate?", ["400 przy starcie", "201, potem błąd w logu i instancja bez węzłów, nie w stanie błędu", "Timer odpalił od razu", "Instancja się zakończyła"], 1, "Żadne zapytanie o błędy jej nie pokaże."),
("Co dał NotStartedReassign [users:boss]@[PT4S]?", ["E-mail do szefa", "Po 4 s zadanie przypisane szefowi, urzędnicy go nie widzą", "Eskalację procesu", "Błąd formatu"], 1, "Jeden kandydat oznacza od razu przypisanie."),
("Jak zachowały się timery z kalendarzem 9–17 o 4:01?", ["Normalnie", "Żaden nie odpalił, także startowy", "Odpaliły dwa razy szybciej", "Usługa nie wystartowała"], 1, "Kalendarz przesuwa odpalenia na czas pracy."),
("Co się stało z timerem startowym R3/PT3S przy kalendarzu obejmującym bieżącą godzinę?", ["Trzy instancje", "Zapętlił się i utworzył dziesiątki tysięcy instancji", "Nie odpalił", "Odpalił raz"], 1, "Nie łącz kalendarza z timerami startowymi z cyklem."),
("Co dzieje się z timerami po restarcie przy samym persistence-jdbc?", ["Wracają", "Giną, instancje wiszą", "Odpalają od razu", "Przechodzą do Data Index"], 1, "Potrzebny jest planista z JPA albo Jobs Service."),
],
)
