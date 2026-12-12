import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm16_code.py'))
code = C['code']

M = dict(
n=16, t="Dane: szyfrowanie, atrybuty wyszukiwania, memo", short="Dane", track="Zaawansowane",
intro="Wszystko, co przekazujesz do workflow i aktywności, ląduje w historii na serwerze, czyli w bazie, której często nie kontroluje twój zespół, a w Temporal Cloud nawet twoja firma. Ten moduł pokazuje, jak dane przechodzą przez konwerter i kodek, jak je zaszyfrować tak, żeby serwer widział tylko szyfrogram, jak mimo to oglądać je w CLI przez serwer kodeka, oraz jak wyszukiwać wykonania po danych biznesowych dzięki atrybutom wyszukiwania i memo. Wszystkie wyniki pochodzą z serwera 1.32.3.",
lessons=[
("Jak dane trafiają do historii", r"""
<p>Każdy argument, wynik, sygnał czy update przechodzi w SDK przez dwa etapy, zanim opuści proces. Najpierw konwerter danych zamienia obiekt Javy na <em>payload</em>, czyli bajty z metadanymi, z których najważniejsza jest nazwa kodowania. Domyślnie rekord staje się JSON-em z kodowaniem <code>json/plain</code>. Potem opcjonalny kodek przekształca gotowe payloady: kompresuje je, szyfruje albo robi z nimi cokolwiek, co da się odwrócić. W drugą stronę dzieje się to samo w odwrotnej kolejności.</p>
<p>Bez kodeka serwer przechowuje dane czytelne dla każdego, kto ma dostęp do bazy, CLI albo Web UI. Zamówienie z numerem karty w argumencie wygląda w historii tak:</p>
""" + code('text', C['PLAIN']) + r"""
<table>
<thead><tr><th>Co</th><th>Przechodzi przez kodek</th></tr></thead>
<tbody>
<tr><td>Argumenty i wyniki workflow, aktywności, operacji Nexus</td><td>Tak</td></tr>
<tr><td>Sygnały, zapytania, update, szczegóły heartbeatu</td><td>Tak</td></tr>
<tr><td>Memo</td><td>Tak</td></tr>
<tr><td>Komunikaty i stosy wywołań błędów</td><td>Tylko po włączeniu <code>encodeFailureAttributes</code> w <code>CodecDataConverter</code></td></tr>
<tr><td>Atrybuty wyszukiwania</td><td>Nie, serwer musi je czytać, żeby po nich szukać</td></tr>
<tr><td>Identyfikatory, typy workflow i aktywności, nazwy kolejek</td><td>Nie</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Zmienne procesu w bazie silnika</b></div><p>W Camundzie zmienne procesu leżą w bazie silnika w postaci czytelnej i są widoczne w Cockpicie lub Operate. Szyfrowanie trzeba zrobić samemu, zwykle trzymając w zmiennych tylko identyfikatory, a dane wrażliwe w osobnym systemie. W Temporalu ta sama zasada nadal jest dobra, ale kodek daje drugą możliwość: dane mogą przejść przez serwer, a serwer i tak ich nie przeczyta.</p></aside>
"""),
("Szyfrowanie kodekiem", r"""
<p>Kodek to implementacja interfejsu <code>PayloadCodec</code> z dwiema metodami: <code>encode</code> i <code>decode</code>. Nasz szyfruje cały payload, razem z metadanymi, algorytmem AES-GCM i dopisuje identyfikator klucza, żeby później dało się klucze wymieniać:</p>
""" + code('java', C['CODEC']) + r"""
<p>Konwerter z kodekiem ustawia się na kliencie. Worker dziedziczy go z klienta, z którego powstała fabryka workerów, więc klient uruchamiający workflow i wszystkie workery muszą mieć ten sam kodek i dostęp do tych samych kluczy. Po uruchomieniu zamówienia 5005 z szyfrowaniem serwer widzi tylko szyfrogram:</p>
""" + code('text', C['ENC_OUT']) + r"""
<p>Argumenty, wynik i memo są nieczytelne. Atrybuty wyszukiwania zostały jawne, bo serwer musi je indeksować. To ważne ograniczenie: dane wrażliwe nigdy nie powinny trafiać do atrybutów wyszukiwania, nawet jeśli wszystko inne jest szyfrowane.</p>
<p>Co się dzieje, gdy jeden z workerów nie ma kodeka? Uruchomiliśmy zaszyfrowane zamówienie, gdy działał tylko worker bez szyfrowania:</p>
""" + code('text', C['WRONG']) + r"""
<p>Worker nie umiał zamienić payloadu z kodowaniem <code>binary/encrypted</code> na obiekt, więc zadanie workflow się nie udało. Workflow nie przeszedł w stan błędu, tylko czekał, ponawiając zadanie, dokładnie tak jak przy błędzie w kodzie workflow z modułu 10. Po wdrożeniu workera z kodekiem wykonanie poszłoby dalej.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Kodek wdrażaj przed danymi</b></div><p>Wprowadzając szyfrowanie do działającego systemu, najpierw wdróż wszędzie kodek, który umie odczytać oba formaty, a dopiero potem włącz szyfrowanie nowych danych. Metoda <code>decode</code> z przykładu przepuszcza payloady z innym kodowaniem bez zmian właśnie po to, żeby stare, nieszyfrowane historie dalej się odtwarzały.</p></aside>
"""),
("Serwer kodeka", r"""
<p>Szyfrowanie ma koszt: CLI i Web UI pokazują szyfrogram, więc nikt nie zobaczy, z jakimi danymi utknął workflow. Rozwiązaniem jest serwer kodeka, czyli mała usługa HTTP z dwoma endpointami, <code>/encode</code> i <code>/decode</code>, które przyjmują i zwracają payloady w JSON-ie. CLI i Web UI wysyłają do niego dane do odszyfrowania, a klucz nigdy nie trafia do serwera Temporala:</p>
""" + code('java', C['SERVER']) + r"""
<p>Ten sam obiekt kodeka, którego używają workery, odszyfrowuje teraz dane dla ludzi. CLI dostaje adres serwera kodeka opcją <code>--codec-endpoint</code>, a Web UI w ustawieniach w przeglądarce:</p>
""" + code('text', C['SERVER_OUT']) + r"""
<ol>
<li>Zapytania do serwera kodeka wysyła przeglądarka albo CLI użytkownika, a nie serwer Temporala. Dlatego serwer kodeka może stać w sieci firmowej, do której Temporal Cloud nie ma dostępu.</li>
<li>Web UI wywołuje go z przeglądarki, więc serwer musi odpowiadać nagłówkami CORS dla adresu Web UI, jak w przykładzie.</li>
<li>Serwer kodeka odszyfrowuje dane każdemu, kto może go wywołać. W produkcji musi sprawdzać tożsamość użytkownika, na przykład token przekazywany przez Web UI w nagłówku <code>Authorization</code>, i przestrzeń nazw z nagłówka <code>X-Namespace</code>.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Kompresja przed szyfrowaniem</b></div><p>SDK ma gotowy <code>ZlibPayloadCodec</code>. Szyfrogramu nie da się skompresować, więc jeśli chcesz obu, lista kodeków w <code>CodecDataConverter</code> musi zaczynać się od kompresji. Pamiętaj też, że szyfrowanie nie zmniejsza limitów rozmiaru z modułu 9, a nawet nieco powiększa payload.</p></aside>
"""),
("Atrybuty wyszukiwania", r"""
<p>Lista workflow w CLI i Web UI pozwala filtrować po polach systemowych: typie, stanie, czasie startu. Żeby szukać po danych biznesowych, na przykład po kliencie albo kwocie, potrzebne są własne atrybuty wyszukiwania. Najpierw rejestruje się je w przestrzeni nazw, z typem:</p>
""" + code('text', C['SA_CREATE']) + r"""
<p>Typy to <code>Keyword</code> do dokładnego porównania, <code>Text</code> do wyszukiwania pełnotekstowego, <code>Int</code>, <code>Double</code>, <code>Bool</code>, <code>Datetime</code> i <code>KeywordList</code>. Wartości ustawia klient przy starcie, a workflow może je zmieniać w trakcie działania:</p>
""" + code('java', C['SA_CODE']) + r"""
<p>Workflow aktualizuje <code>OrderStatus</code> przy każdym kroku, więc lista workflow staje się panelem stanu zamówień. Uruchomiliśmy cztery zamówienia dla trzech klientów:</p>
""" + code('text', C['QUERIES']) + r"""
<ol>
<li>Zapytania łączą atrybuty własne i systemowe operatorami <code>AND</code>, <code>OR</code>, porównaniami, <code>IN</code>, <code>BETWEEN</code> i <code>IS NULL</code>.</li>
<li>Grupowanie <code>GROUP BY</code> działało tylko dla <code>ExecutionStatus</code>. Grupowanie po własnym atrybucie serwer odrzucił.</li>
<li>Nazwa, która nie jest zarejestrowanym atrybutem, kończy się błędem <code>invalid search attribute</code>, także wtedy, gdy jest kluczem memo.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Atrybuty to indeks, nie magazyn</b></div><p>Każda zmiana atrybutu to zdarzenie <code>UpsertWorkflowSearchAttributes</code> w historii i zapis w bazie widoczności. Indeks jest aktualizowany z niewielkim opóźnieniem, więc lista może przez chwilę pokazywać poprzedni stan. Nie używaj więc listy workflow jako źródła prawdy w logice biznesowej, a stan potrzebny w kodzie odczytuj zapytaniem do konkretnego workflow.</p></aside>
"""),
("Memo i wybór miejsca na dane", r"""
<p>Memo to mapa dodatkowych informacji przypiętych do wykonania. W przeciwieństwie do atrybutów wyszukiwania nie jest indeksowane, nie wymaga rejestracji, przechodzi przez kodek i może zawierać dowolny obiekt. Pokazuje się w opisie workflow i w Web UI:</p>
""" + code('text', C['DESCRIBE']) + r"""
<table>
<thead><tr><th>Miejsce</th><th>Szukanie</th><th>Szyfrowanie kodekiem</th><th>Do czego</th></tr></thead>
<tbody>
<tr><td>Argumenty i wyniki</td><td>Nie</td><td>Tak</td><td>Dane potrzebne kodowi workflow</td></tr>
<tr><td>Atrybuty wyszukiwania</td><td>Tak</td><td>Nie</td><td>Kilka pól do filtrowania listy: klient, stan, kwota, region</td></tr>
<tr><td>Memo</td><td>Nie</td><td>Tak</td><td>Opis dla ludzi: notatka, link do zgłoszenia, podsumowanie</td></tr>
<tr><td>Zewnętrzny magazyn i identyfikator w historii</td><td>W tym magazynie</td><td>Według magazynu</td><td>Duże pliki, dane osobowe, które trzeba umieć usunąć</td></tr>
</tbody>
</table>
<p>Ostatni wiersz wymaga komentarza. Historia jest niezmienna, więc danych osobowych zapisanych w niej nie da się usunąć na żądanie klienta inaczej niż przez usunięcie całego wykonania po okresie retencji. Jeśli prawo wymaga możliwości usunięcia danych, trzymaj je poza Temporalem i przekazuj tylko identyfikator. Szyfrowanie kodekiem pomaga tylko pośrednio: usunięcie klucza czyni dane nieczytelnymi, ale wtedy nieczytelne stają się wszystkie dane zaszyfrowane tym kluczem.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Mało atrybutów, dobrze dobranych</b></div><p>Liczba własnych atrybutów w przestrzeni nazw jest ograniczona, a każdy upsert to zdarzenie w historii. Wybierz kilka pól, po których naprawdę ktoś będzie szukał w czasie incydentu albo w codziennej obsłudze, i ustal je dla całej przestrzeni nazw, bo atrybuty są wspólne dla wszystkich typów workflow.</p></aside>
"""),
],
quiz=[
("Co domyślnie widzi serwer w historii?", ["Szyfrogram", "Dane w JSON-ie z kodowaniem json/plain, czytelne dla każdego z dostępem", "Tylko identyfikatory", "Nic"], 1, "Bez kodeka numer karty był w historii jawnie."),
("Czego kodek nie szyfruje?", ["Argumentów", "Memo", "Atrybutów wyszukiwania", "Wyniku"], 2, "Serwer musi je czytać, żeby po nich szukać."),
("Co się stało, gdy worker bez kodeka dostał zaszyfrowany workflow?", ["Workflow zakończył się błędem", "Zadanie workflow się nie udało (No PayloadConverter for binary/encrypted) i było ponawiane", "Worker odszyfrował dane", "Serwer odrzucił start"], 1, "Po wdrożeniu workera z kodekiem wykonanie pójdzie dalej."),
("Kto wysyła dane do serwera kodeka?", ["Serwer Temporala", "CLI lub przeglądarka użytkownika", "Worker", "Baza danych"], 1, "Klucz nigdy nie trafia do serwera Temporala."),
("W jakiej kolejności łączyć kompresję i szyfrowanie?", ["Najpierw szyfrowanie", "Najpierw kompresja", "Obojętnie", "Nie da się łączyć"], 1, "Szyfrogramu nie da się skompresować."),
("Po czym serwer pozwolił grupować w count?", ["Po każdym atrybucie", "Tylko po ExecutionStatus", "Po memo", "Po niczym"], 1, "GROUP BY po OrderStatus został odrzucony."),
("Gdzie trzymać notatkę dla obsługi, której nikt nie będzie wyszukiwał?", ["W atrybucie wyszukiwania", "W memo", "W nazwie workflow", "W nazwie kolejki"], 1, "Memo nie jest indeksowane i przechodzi przez kodek."),
("Jak postąpić z danymi osobowymi, które trzeba umieć usunąć?", ["Wpisać je do atrybutów", "Trzymać poza Temporalem i przekazywać identyfikator", "Wpisać do memo", "Nie da się nic zrobić"], 1, "Historia jest niezmienna."),
],
)
