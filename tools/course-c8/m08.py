M = dict(
n=8, t="Timery, zdarzenia brzegowe i podprocesy zdarzeniowe", short="Timery i zdarzenia", track="Modelowanie",
intro="Jak modelować czas i nieoczekiwane sytuacje: timery, zdarzenia brzegowe przerywające i nieprzerywające, podprocesy zdarzeniowe, eskalacje, zdarzenia warunkowe i kompensacja.",
lessons=[
("Timery", r"""
<p>Timer w Zeebe przyjmuje trzy rodzaje definicji, wszystkie w formacie ISO 8601:</p>
<table>
<thead><tr><th>Rodzaj</th><th>Przykład</th><th>Znaczenie</th></tr></thead>
<tbody>
<tr><td>data</td><td><code>2027-01-01T09:00:00Z</code></td><td>konkretny moment</td></tr>
<tr><td>czas trwania</td><td><code>PT48H</code>, <code>P3D</code></td><td>po upływie czasu od wejścia w zdarzenie</td></tr>
<tr><td>cykl</td><td><code>R5/PT10M</code></td><td>powtarzanie, na przykład pięć razy co 10 minut</td></tr>
</tbody>
</table>
<p>Cykle można też zapisywać wyrażeniem cron. Każda z definicji może być wyrażeniem FEEL, na przykład <code>= deadline</code>, gdzie <code>deadline</code> to zmienna z datą; jest liczona w chwili tworzenia timera.</p>
<p>Timery występują jako zdarzenia startowe (proces uruchamiany według harmonogramu), pośrednie (czekaj do jutra 9:00) i brzegowe (limit czasu na zadanie).</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Strefa czasowa</b></div><p>Napis z datą bez strefy czasowej silnik odrzuca: w modelu już przy wdrożeniu, a ze zmiennej incydentem. Wartość <code>date and time</code> bez strefy, zbudowana w FEEL, jest przyjmowana i liczona w strefie klastra, która na serwerach zwykle jest UTC. Termin „do północy” dla klienta w Polsce zapisuj z jawną strefą albo przelicz w workerze.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Job executor</b></div><p>W C7 timery obsługiwał job executor odpytujący bazę. W C8 timery są częścią stanu partycji i wyzwalane przez silnik, więc nie trzeba stroić żadnej puli wątków ani interwału odpytywania.</p></aside>
"""),
("Zdarzenia brzegowe", r"""
<p>Zdarzenie brzegowe przypięte do aktywności reaguje na coś, co dzieje się, gdy aktywność trwa. Ma dwa tryby:</p>
<ul>
<li><strong>przerywające</strong> (ciągła linia) anuluje aktywność i prowadzi token alternatywną ścieżką,</li>
<li><strong>nieprzerywające</strong> (przerywana linia) uruchamia dodatkową ścieżkę, a aktywność trwa dalej.</li>
</ul>
<table>
<thead><tr><th>Sytuacja</th><th>Zdarzenie</th></tr></thead>
<tbody>
<tr><td>Po 48 godzinach eskaluj do kierownika, zadanie zostaje</td><td>timer nieprzerywający</td></tr>
<tr><td>Po 7 dniach zamknij wniosek jako przeterminowany</td><td>timer przerywający</td></tr>
<tr><td>Klient anulował zamówienie w trakcie realizacji</td><td>komunikat przerywający na podprocesie</td></tr>
<tr><td>Worker zgłosił błąd biznesowy</td><td>błąd (zawsze przerywający)</td></tr>
<tr><td>Klient dosłał dokument, a sprawa toczy się dalej</td><td>komunikat nieprzerywający</td></tr>
</tbody>
</table>
<p>Zdarzenie brzegowe na podprocesie obejmuje wszystko wewnątrz. To najczystszy sposób na „w dowolnym momencie realizacji zamówienia klient może je anulować”: jedno zdarzenie zamiast kilkunastu.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Przypomnienie powtarzane</b></div><p>Nieprzerywający timer z cyklem, na przykład <code>R3/PT24H</code>, wysyła trzy przypomnienia co dobę, dopóki zadanie nie zostanie wykonane. Gdy zadanie się kończy, timer znika razem z nim.</p></aside>
"""),
("Podprocesy zdarzeniowe", r"""
<p>Podproces zdarzeniowy leży wewnątrz procesu lub podprocesu, nie ma przepływów wejściowych i uruchamia się, gdy zajdzie jego zdarzenie startowe. Działa jak zdarzenie brzegowe na całym zakresie, ale jego obsługa jest narysowana w środku, przy logice, której dotyczy.</p>
<p>Zdarzenie startowe podprocesu zdarzeniowego może być przerywające albo nieprzerywające i mieć wyzwalacz: komunikat, timer, sygnał, błąd, eskalację albo warunek. Błąd i eskalacja w pozycji startowej istnieją tylko w podprocesach zdarzeniowych.</p>
<table>
<thead><tr><th></th><th>Zdarzenie brzegowe</th><th>Podproces zdarzeniowy</th></tr></thead>
<tbody>
<tr><td>Gdzie jest obsługa</td><td>poza aktywnością</td><td>wewnątrz zakresu</td></tr>
<tr><td>Dostęp do zmiennych zakresu</td><td>po przerwaniu: zmienne zakresu znikają</td><td>widzi zmienne zakresu, w którym leży</td></tr>
<tr><td>Kiedy wybrać</td><td>gdy reakcja jest kontynuacją procesu</td><td>gdy reakcja jest częścią tej samej logiki, na przykład obsługa błędu z użyciem danych zakresu</td></tr>
</tbody>
</table>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Jeden podproces błędu zamiast dziesięciu strzałek</b></div><p>Proces onboardingu miał zdarzenie brzegowe błędu na każdym z dziesięciu zadań, wszystkie prowadzące do tej samej obsługi. Zastąpienie ich jednym podprocesem zdarzeniowym błędu uprościło diagram o połowę i sprawiło, że nowe zadania automatycznie są objęte obsługą.</p></aside>
"""),
("Eskalacje i zdarzenia warunkowe", r"""
<p><strong>Eskalacja</strong> to sygnał „potrzebna uwaga wyżej”, który nie jest błędem. Rzuca się ją zdarzeniem pośrednim albo końcowym, a przechwytuje zdarzeniem brzegowym albo podprocesem zdarzeniowym w zakresie nadrzędnym, na przykład na call activity. W odróżnieniu od błędu eskalacja może być nieprzerywająca: proces potomny zgłasza, że kwota przekroczyła limit, rodzic powiadamia kierownika, a proces potomny działa dalej.</p>
<p><strong>Zdarzenie warunkowe</strong> czeka, aż warunek FEEL na zmiennych stanie się prawdziwy. Od 8.9 Zeebe obsługuje je w pozycji startowej, pośredniej i brzegowej.</p>
<ul>
<li>Warunek jest sprawdzany, gdy zmieniają się zmienne, a nie w regularnych odstępach czasu.</li>
<li>Warunek zależny od bieżącego czasu nigdy się nie „włączy” sam; do tego służy timer.</li>
<li>Dobry przykład: nieprzerywające zdarzenie warunkowe na długim zadaniu, które reaguje, gdy klient zmieni adres dostawy.</li>
</ul>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Błąd czy eskalacja</b></div><p>Błąd BPMN zawsze przerywa i mówi „ten krok się nie udał w przewidzianym sensie”. Eskalacja mówi „idzie dalej, ale ktoś powinien wiedzieć”. Używanie błędu tam, gdzie wystarczy eskalacja, prowadzi do niepotrzebnego przerywania pracy.</p></aside>
"""),
("Kompensacja", r"""
<p>Gdy proces wykonał już kilka kroków w różnych systemach, a dalej coś się nie udało, nie można po prostu „wycofać transakcji”, bo każdy krok został zatwierdzony osobno. <strong>Kompensacja</strong> modeluje cofanie: do aktywności dokleja się zdarzenie brzegowe kompensacji połączone asocjacją z aktywnością kompensującą, na przykład „Zarezerwuj hotel” z „Anuluj rezerwację”.</p>
<ol>
<li>Proces wykonuje kroki normalnie; aktywności kompensujące są uśpione.</li>
<li>Gdy dochodzi do zdarzenia rzucającego kompensację, Zeebe wywołuje aktywności kompensujące dla wszystkich <em>zakończonych</em> kroków w zakresie naraz, a nie po kolei od ostatniego (sprawdzone na 8.10 niżej).</li>
<li>Kroki, które się nie wykonały, nie są kompensowane.</li>
</ol>
<p>To wzorzec saga w notacji BPMN. Zeebe obsługuje kompensację od wersji 8.5 i jest to zamiennik podprocesu transakcyjnego z Camundy 7.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Aktywności kompensujące też muszą być idempotentne</b></div><p>Anulowanie rezerwacji może zostać wykonane dwa razy, jeśli worker zakończy pracę, ale potwierdzenie do silnika się nie powiedzie. Zaprojektuj je tak, by drugie anulowanie już anulowanej rezerwacji było niegroźne.</p></aside>
"""),
],
quiz=[
("Co oznacza definicja timera R3/PT24H?", ["Trzy dni od teraz", "Trzy powtórzenia co 24 godziny", "24 powtórzenia co 3 godziny", "Codziennie o 3:00"], 1, "R3 to liczba powtórzeń, PT24H to odstęp."),
("Jak zamodelować przypomnienie po 48 godzinach, gdy zadanie ma trwać dalej?", ["Timer przerywający", "Timer nieprzerywający", "Zdarzenie błędu", "Bramka oparta na zdarzeniach"], 1, "Nieprzerywające zdarzenie brzegowe uruchamia ścieżkę boczną bez anulowania zadania."),
("Gdzie może wystąpić startowe zdarzenie błędu?", ["Na początku każdego procesu", "Tylko w podprocesie zdarzeniowym", "W call activity", "Nigdzie w Zeebe"], 1, "Startowe zdarzenia błędu i eskalacji istnieją tylko w podprocesach zdarzeniowych."),
("Czym eskalacja różni się od błędu BPMN?", ["Eskalacja zawsze przerywa", "Eskalacja może być nieprzerywająca i nie oznacza niepowodzenia kroku", "Eskalacja działa tylko w DMN", "Niczym"], 1, "Błąd zawsze przerywa; eskalacja może zgłosić potrzebę uwagi bez przerywania."),
("Kiedy zdarzenie warunkowe sprawdza swój warunek?", ["Co sekundę", "Przy zmianie zmiennych", "Tylko przy starcie instancji", "Gdy ktoś kliknie w Operate"], 1, "Warunek jest liczony przy zmianach zmiennych; warunki czasowe wymagają timera."),
("Które kroki są kompensowane po rzuceniu kompensacji?", ["Wszystkie kroki procesu", "Tylko zakończone kroki w zakresie", "Tylko ostatni krok", "Kroki, które się nie udały"], 1, "Kompensuje się tylko to, co zostało wykonane; Zeebe uruchamia wszystkie aktywności kompensujące naraz."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm08_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
