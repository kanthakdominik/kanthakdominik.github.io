import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm14_code.py'))
code = C['code']

M = dict(
n=14, t="Data Index i Jobs Service", short="Data Index i Jobs", track="Dane i operacje",
intro="Moduł 13 pokazał, że baza procesu trzyma tylko aktywne instancje jako binarne bloki, których nie da się przeszukać. Odpowiedzią Apache KIE jest Data Index: osobny model danych zasilany zdarzeniami z silnika, z API GraphQL do wyszukiwania instancji, zadań i zadań czasowych, także tych zakończonych. W tym module uruchamiamy go w architekturze kompaktowej, czyli w tej samej usłudze i bazie co procesy. Szukamy instancji po zmiennych, oglądamy historię, przestawiamy timer mutacją i trafiamy na mutację, która po cichu kasuje dane.",
lessons=[
("Data Index w tej samej usłudze", r"""
<p>W architekturze kompaktowej Data Index i silnik zadań czasowych są dodatkami do usługi procesu. Ich wersje podaje osobny BOM:</p>
""" + code('xml', C['POM']) + r"""
<p>Konfiguracja dokłada do zwykłego źródła danych adres reaktywny, z którego korzysta Data Index, i adresy usług, które w tym układzie wskazują na samą usługę. Bez wyłączenia OIDC usługa w ogóle nie startuje, co sprawdziliśmy w module 2:</p>
""" + code('properties', C['PROPS']) + r"""
<p>Start trwał 5 sekund zamiast 2, bo przy pierwszym uruchomieniu cztery dodatki wykonały własne migracje:</p>
""" + code('text', C['TABLES']) + r"""
<p>Każdy dodatek ma własną tabelę historii migracji, więc da się je dodawać i usuwać niezależnie. Tabele <code>processes</code>, <code>nodes</code>, <code>tasks</code> i <code>jobs</code> to model Data Indexu: zwykłe kolumny i wiersze, w przeciwieństwie do bloku <code>payload</code>.</p>
<table>
<thead><tr><th>Układ</th><th>Gdzie działa Data Index</th><th>Jak dostaje zdarzenia</th></tr></thead>
<tbody>
<tr><td>Kompaktowy (ten moduł)</td><td>W usłudze procesu, ta sama baza</td><td>Bezpośrednio, w tej samej transakcji</td></tr>
<tr><td>Rozproszony</td><td>Osobna usługa z obrazu <code>incubator-kie-kogito-data-index-postgresql:10.2.0</code></td><td>Zdarzenia wysyłane przez usługę procesu</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Jak Operate i Tasklist bez Elasticsearcha</b></div><p>W Camundzie 8 silnik eksportuje rekordy do osobnego magazynu, z którego czytają Operate, Tasklist i API wyszukiwania. Data Index pełni podobną rolę, ale w układzie kompaktowym siedzi w tej samej bazie PostgreSQL co procesy i nie wymaga osobnego klastra wyszukiwarki.</p></aside>
"""),
("Szukanie instancji przez GraphQL", r"""
<p>Endpoint <code>/graphql</code> przyjmuje zapytania z polem <code>query</code>. Po utworzeniu trzech zamówień z kluczami biznesowymi i wysłaniu sygnału do dwóch z nich zapytanie o wszystko wygląda tak:</p>
""" + code('text', C['ALL']) + r"""
<p>Zmienne są zwykłym obiektem JSON, a lista węzłów pokazuje, gdzie instancja była i gdzie jest teraz: węzeł bez czasu wyjścia jest aktywny. Instancja S-2 stoi na zdarzeniu <em>Paid</em>, a pozostałe na zadaniu <em>Ship</em>. Filtry działają na polach instancji i na zmiennych:</p>
""" + code('text', C['FILTERS']) + r"""
<ol>
<li><strong>Klucz biznesowy wreszcie działa.</strong> Endpoint procesu odrzucał go jako niepoprawny UUID, a tu jest zwykłym polem do filtrowania.</li>
<li><strong>Filtry po zmiennych znają typy.</strong> <code>greaterThan</code> na kwocie porównuje liczby, więc zostało tylko zamówienie na 900.</li>
<li><strong>Sortowanie, stronicowanie i liczenie są wbudowane.</strong> Do tego <code>CountProcessInstances</code>, <code>CountUserTaskInstances</code> i <code>CountJobs</code> z tymi samymi filtrami.</li>
</ol>
<p>Zadania użytkownika mają własne zapytanie, z grupami, właścicielem i odnośnikiem do instancji:</p>
""" + code('text', C['TASKS']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Introspekcja ma limit</b></div><p>Pełne zapytanie o schemat z wieloma polami <code>fields</code> naraz serwer odrzucił komunikatem <code>BadFaithIntrospection</code>. Pytaj o typ zapytań i typ mutacji osobno albo użyj narzędzia, które pobiera schemat w częściach.</p></div>
"""),
("Historia: zakończone i przerwane", r"""
<p>Zadanie S-1 przejął i zakończył użytkownik <code>piotr</code> z grupy <code>warehouse</code>, a instancję S-3 usunąłem metodą <code>DELETE</code>. Data Index pamięta obie:</p>
""" + code('text', C['HISTORY']) + r"""
<table>
<thead><tr><th>Zamówienie</th><th>W bazie procesu</th><th>W Data Indexie</th></tr></thead>
<tbody>
<tr><td>S-1, zakończone</td><td>Brak wiersza</td><td><code>COMPLETED</code>, czas końca, zadanie <code>Completed</code> z właścicielem, timer <code>CANCELED</code></td></tr>
<tr><td>S-2, aktywne</td><td>Wiersz z blokiem stanu</td><td><code>ACTIVE</code></td></tr>
<tr><td>S-3, przerwane</td><td>Brak wiersza</td><td><code>ABORTED</code>, zadanie <code>Obsolete</code>, timer <code>CANCELED</code></td></tr>
</tbody>
</table>
<p>W układzie kompaktowym Data Index zapisuje dane w tej samej transakcji co silnik. Widać to na nieudanym starcie z powtórzonym kluczem biznesowym: transakcja się wycofała i w Data Indexie nie został żaden ślad tej próby.</p>
""" + code('text', C['ROLLBACK']) + r"""
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Czytaj z Data Indexu, zmieniaj przez usługę</b></div><p>Ekrany list, raporty i wyszukiwanie kieruj do GraphQL, bo tylko tam są zakończone instancje i filtry po zmiennych. Zmiany stanu wysyłaj do wygenerowanych endpointów procesu i zadań. Ostatnia lekcja pokazuje, dlaczego ten podział ma znaczenie.</p></aside>
"""),
("Zadania czasowe", r"""
<p>Zadanie <em>Ship</em> ma nieprzerywający timer przypomnienia po godzinie. Każdy timer to zadanie w silniku zadań czasowych, widoczne w zapytaniu <code>Jobs</code>. Zamiast czekać godzinę, przestawiłem termin mutacją:</p>
""" + code('text', C['JOBS']) + r"""
<ol>
<li><strong>Mutacja zadziałała.</strong> Pięć sekund później skrypt <em>Remind</em> wypisał numer zamówienia, a zadanie czasowe ma stan <code>EXECUTED</code> i licznik wykonań 1.</li>
<li><strong>Odpowiedź mutacji myli.</strong> Zwrócony obiekt pokazuje stary termin z 05:51, więc o skutku trzeba się przekonać kolejnym zapytaniem, a nie z odpowiedzi.</li>
<li><strong>Stany zadań czasowych opowiadają historię.</strong> <code>SCHEDULED</code> czeka, <code>EXECUTED</code> odpalił, <code>CANCELED</code> został anulowany, bo zadanie zakończyło się wcześniej albo instancję przerwano.</li>
</ol>
<p>W układzie rozproszonym tę samą rolę pełni osobna usługa Jobs Service z obrazu <code>incubator-kie-kogito-jobs-service-postgresql:10.2.0</code>, a usługa procesu wysyła do niej żądania utworzenia i anulowania zadań. Dodatek <code>embedded-jobs</code> robi to samo w tym samym procesie Javy.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Timer jako job</b></div><p>W Camundzie 7 timer to wiersz w <code>ACT_RU_JOB</code> obsługiwany przez Job Executor, a termin zmienia się przez <code>ManagementService.setJobDuedate</code>. Apache KIE ma ten sam model, tylko zadania czasowe żyją w osobnym komponencie, a zmiana terminu idzie przez GraphQL albo REST Jobs Service.</p></aside>
"""),
("Mutacje i ich pułapki", r"""
<p>GraphQL Data Indexu ma też mutacje, które zmieniają stan instancji, zadań i timerów w usłudze procesu:</p>
""" + code('text', C['MUTATIONS']) + r"""
<p>To wygodne do narzędzi administracyjnych, ale jedna mutacja zachowuje się inaczej, niż sugeruje nazwa. Chciałem poprawić nazwisko klienta w instancji S-2:</p>
""" + code('text', C['UPDATE']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>UpdateVariables zastępuje wszystkie zmienne, a Data Index tego nie widzi</b></div><p>Silnik potraktował przekazany obiekt jak komplet zmiennych: kwota, numer zamówienia i status stały się <code>null</code>. Data Index dostał tylko zmianę klienta i nadal pokazuje stare wartości pozostałych pól. Od tej chwili ekran oparty na GraphQL pokazuje zamówienie na 900, którego kwoty silnik już nie zna.</p></div>
<ol>
<li><strong>Przy zmianie zmiennych przekaż komplet.</strong> Odczytaj wszystkie zmienne, zmień jedną i wyślij całość, albo użyj <code>PATCH</code> na endpoincie procesu z modułu 4, który zmienia tylko podane pola.</li>
<li><strong>Data Index jest kopią.</strong> Zwykle zgodną, ale budowaną ze zdarzeń. Gdy wynik musi być pewny, na przykład przed decyzją o płatności, odczytaj instancję z usługi procesu.</li>
<li><strong>Mutacje to narzędzie dla operatora.</strong> Konsola zarządzania z modułu 15 pracuje na tym samym GraphQL. W kodzie aplikacji lepiej wołać endpointy procesu, które znasz z poprzednich modułów.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Sprawdź mutację na kopii, zanim użyjesz jej na produkcji</b></div><p>Nazwa mutacji nie mówi, czy zmienia jedno pole, czy zastępuje całość. Każdą mutację, której zamierzasz używać w procedurach operacyjnych, wypróbuj na testowej instancji i porównaj wynik w usłudze procesu z wynikiem w Data Indexie.</p></aside>
"""),
],
quiz=[
("Czego nie da się zrobić bez Data Indexu w bazie z modułu 13?", ["Uruchomić procesu", "Wyszukać zakończonych instancji i filtrować po zmiennych", "Zakończyć zadania", "Wysłać sygnału"], 1, "Baza procesu trzyma tylko aktywne instancje jako bloki binarne."),
("Jak znaleźć instancję po kluczu biznesowym?", ["GET /shop/S-2", "ProcessInstances(where: {businessKey: {equal: \"S-2\"}})", "Tabela business_key_mapping przez REST", "Nie da się"], 1, "Endpoint procesu odrzuca klucz jako niepoprawny UUID."),
("Jaki stan miało w Data Indexie zadanie przerwanej instancji S-3?", ["Completed", "Obsolete", "Ready", "Zostało usunięte"], 1, "Timer tej instancji dostał stan CANCELED."),
("Co zostało w Data Indexie po starcie wycofanym z powodu duplikatu klucza?", ["Instancja w stanie ERROR", "Nic", "Instancja ABORTED", "Pusty wpis"], 1, "W układzie kompaktowym zapis idzie w tej samej transakcji."),
("Co pokazała odpowiedź mutacji JobReschedule?", ["Nowy termin", "Stary termin, choć timer odpalił w nowym", "Błąd", "Pusty wynik"], 1, "Skutek trzeba sprawdzić kolejnym zapytaniem."),
("Co zrobiła mutacja ProcessInstanceUpdateVariables z polem customer?", ["Zmieniła tylko customer", "Zastąpiła wszystkie zmienne, reszta stała się null", "Odrzuciła zmianę", "Utworzyła nową instancję"], 1, "Data Index nadal pokazywał stare wartości pozostałych pól."),
("Skąd czytać, gdy wynik musi być pewny?", ["Zawsze z Data Indexu", "Z usługi procesu", "Z tabeli payload", "Z logów"], 1, "Data Index to kopia budowana ze zdarzeń."),
],
)
