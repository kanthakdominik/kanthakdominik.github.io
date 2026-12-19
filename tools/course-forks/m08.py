import os, runpy
here = os.path.dirname(os.path.abspath(__file__))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm08_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=8, t="Baza danych", short="Baza danych", track="Dane i przełączenie",
intro="Oba forki pracują na tych samych tabelach ACT_ co Camunda 7.24, więc migracja bazy nie polega na przenoszeniu danych, tylko na kilku skryptach i jednym wpisie w dzienniku schematu. Ten moduł porównuje schematy tworzone przez trzy silniki, uruchamia skrypty obu forków na kopii bazy z trwającymi instancjami, pokazuje trzy pułapki, na które trafiliśmy w laboratorium, przejście z Liquibase i sprawdza najważniejsze: czy da się wrócić na Camundę.",
lessons=[
("Te same tabele, inna numeracja", r"""
<p>Zanim uruchomimy jakikolwiek skrypt, warto wiedzieć, jak bardzo różnią się schematy. Najuczciwsze porównanie to trzy puste bazy, z których każdą utworzył inny silnik przy <code>schema-update: true</code>. Porównaliśmy listy tabel, wszystkie kolumny z typem, długością i informacją o <code>NULL</code> oraz definicje indeksów:</p>
""" + code('text', C['FRESH']) + r"""
<p>Kolumny są identyczne we wszystkich trzech bazach. Schemat Operatona 2.2 nie różni się od schematu Camundy niczym poza dziennikiem, a CIB seven 3.0 dodaje dwa indeksy. Pusta baza CIB seven 3.0 nie ma tabel modelera ani czatu, bo rozszerzenia klienta webowego są domyślnie wyłączone. Różnice są tylko w dwóch miejscach:</p>
<table>
<thead><tr><th>Miejsce</th><th>Camunda 7.24</th><th>Operaton</th><th>CIB seven</th></tr></thead>
<tbody>
<tr><td>Numeracja w <code>ACT_GE_SCHEMA_LOG</code></td><td>7.24.0</td><td>Kontynuacja numeracji Camundy: 7.25.0 w 2.2, 7.26.0 w gałęzi rozwojowej</td><td>Własna numeracja wersji: 2.1.0, 2.2.0, 3.0.0, w gałęzi rozwojowej 3.1.0</td></tr>
<tr><td>Identyfikator instalacji w <code>ACT_GE_PROPERTY</code></td><td><code>camunda.installation.id</code></td><td>Dopisuje <code>operaton.installation.id</code>, stary zostaje</td><td><code>camunda.installation.id</code></td></tr>
<tr><td>Wpis <code>schema.version</code></td><td colspan="3"><code>fox</code>, pozostałość po silniku, z którego wyrosła Camunda, nieużywana przy aktualizacjach</td></tr>
</tbody>
</table>
""" + frame('tip', 'Wskazówka', 'Dziennik to jedyne źródło prawdy o wersji', r"""<p>Silnik nie sprawdza przy starcie, czy dziennik pasuje do jego wersji. Wszystkie trzy silniki wystartowały w laboratorium na bazie z wpisem 7.24.0 bez słowa skargi. Dziennik jest więc informacją dla ludzi i narzędzi, nie blokadą, i to od Ciebie zależy, czy mówi prawdę.</p>""") + r"""
"""),
("Skrypty aktualizacji obu forków", r"""
<p>Skrypty leżą w archiwum silnika, w katalogu <code>org/operaton/bpm/engine/db/upgrade/</code> albo <code>org/cibseven/bpm/engine/db/upgrade/</code>, osobno dla każdej bazy danych. Dla Operatona 2.2 z Camundy 7.24 jest jeden plik:</p>
""" + code('sql', C['OP_SCRIPT']) + r"""
<p>To cała zmiana: wpis do dziennika, bez żadnej zmiany tabel. CIB seven ma dłuższy łańcuch, bo każda linia wydań ma własny krok, a od 2.2 dochodzą tabele klienta webowego:</p>
""" + code('text', C['CIB_SCRIPTS']) + r"""
<p>Uruchomiliśmy cały łańcuch na kopii bazy z trwającymi instancjami z kursu: zamówieniem W-201 czekającym na akceptację i W-203 z zadaniem asynchronicznym. Każdy skrypt w osobnej transakcji (<code>-1</code>) i z zatrzymaniem na pierwszym błędzie (<code>ON_ERROR_STOP</code>):</p>
""" + code('text', C['CIB_RUN']) + r"""
<p>Każdy skrypt trwał kilkadziesiąt milisekund, bo na małej bazie tworzy tylko puste tabele i dwa indeksy. Po nich CIB seven 3.0.0 wystartował bez błędów, dokończył W-201 i przyjął nowe zamówienie.</p>
""" + frame('warn', 'Uwaga', 'Wybór forka jest wyborem numeracji', r"""<p>Pierwszy skrypt Operatona i pierwszy skrypt CIB seven wstawiają do dziennika wiersz o tym samym kluczu <code>1400</code>. Baza zaktualizowana jednym forkiem nie przyjmie skryptów drugiego:</p>""" + code('text', C['COLLISION']) + r"""<p>Ten sam konflikt czeka na klucz <code>1500</code>: w Operatonie to przyszła wersja 7.26.0, w CIB seven to 2.2.0. Próba obu forków na tej samej bazie wymaga osobnych kopii, a zmiana forka po przełączeniu oznacza ręczne porządki w dzienniku.</p>""") + r"""
"""),
("Pułapki: schema-update i duży indeks", r"""
<h3>Silnik pierwszy, skrypty potem</h3>
<p>Najłatwiej o błąd w kolejności. Jeśli CIB seven 2.2 wystartuje na bazie Camundy z <code>schema-update: true</code>, zanim ktoś uruchomi skrypty, sam utworzy brakujące tabele klienta webowego, ale nie dopisze niczego do dziennika. Skrypty uruchomione później napotkają gotowe tabele:</p>
""" + code('text', C['AUTO_FIRST']) + r"""
<p>Bez opcji <code>-1</code> psql zatwierdza każde polecenie osobno. Wpis do dziennika jest pierwszym poleceniem skryptu, więc zostaje, choć reszta skryptu się nie wykonała, i dziennik zaczyna kłamać. Z <code>-1</code> cały skrypt cofa się razem z wpisem i można spokojnie zdecydować, co dalej. Wnioski są dwa: skrypty uruchamia się przed pierwszym startem forka, a na produkcji <code>schema-update</code> ma wartość <code>false</code>.</p>
<h3>Indeks na dużej tabeli historii</h3>
<p>Skrypt <code>2.2_to_3.0</code> tworzy indeks na <code>ACT_HI_JOB_LOG</code>, jednej z największych tabel w bazach z długą historią. Zwykłe <code>CREATE INDEX</code> blokuje zapisy do tabeli na czas budowy, a każdy wykonany job dopisuje do niej wiersz. Zmierzyliśmy to na tabeli z trzema milionami wierszy:</p>
""" + code('text', C['INDEX']) + r"""
<p>Na 1,3 GB to półtorej sekundy. Dokumentacja CIB seven podaje około 25 minut dla bazy PostgreSQL o rozmiarze 61 GB i to jest rząd wielkości, z którym trzeba liczyć się na produkcji. Bezpieczniej jest zbudować oba indeksy wcześniej, przy działającej Camundzie, z <code>CONCURRENTLY</code>, które nie blokuje zapisów, a potem uruchomić skrypt bez tych dwóch poleceń. Indeks nie przeszkadza Camundzie, więc ten krok można zrobić na kilka dni przed przełączeniem.</p>
"""),
("Liquibase zamiast ręcznych skryptów", r"""
<p>Camunda 7 od wersji 7.16 dostarcza changelog Liquibase w archiwum silnika i wiele zespołów zarządza nim schematem. Oba forki też go mają, ale zachowują się na bazie z historią Liquibase z Camundy zupełnie inaczej. Liquibase rozpoznaje changeset po trójce: identyfikator, autor i ścieżka pliku changelogu. Ścieżka zmieniła się w obu forkach razem z pakietem, więc z punktu widzenia Liquibase wszystkie changesety są nowe:</p>
""" + code('text', C['LIQUIBASE']) + r"""
<table>
<thead><tr><th></th><th>Operaton 2.2.3</th><th>CIB seven 3.0.0</th></tr></thead>
<tbody>
<tr><td>Plik</td><td><code>org/operaton/.../operaton-changelog.xml</code></td><td><code>org/cibseven/.../camunda-changelog.xml</code></td></tr>
<tr><td>Na bazie z historią Camundy</td><td>Próbuje od nowa utworzyć schemat i kończy się błędem</td><td>Przechodzi: kroki Camundy mają warunki wstępne na <code>ACT_GE_SCHEMA_LOG</code> i wykonują się tylko wtedy, gdy wersji docelowej brak</td></tr>
<tr><td>Co zrobić</td><td>Jednorazowo <code>changelog-sync-to-tag --tag=7.24.0</code>, potem zwykłe <code>update</code></td><td>Nic, zwykłe <code>update</code></td></tr>
</tbody>
</table>
<p>Polecenie <code>changelog-sync-to-tag</code> zapisuje w tabeli <code>DATABASECHANGELOG</code>, że wszystkie changesety do znacznika 7.24.0 zostały wykonane, niczego nie uruchamiając. Uruchom je tylko na bazie, która naprawdę jest w wersji 7.24, i sprawdź to wcześniej w dzienniku schematu.</p>
""" + frame('c7', 'CIB seven', 'Changelog przygotowany na migrację', r"""<p>W changelogu CIB seven jest komentarz, który opisuje dokładnie ten problem: historia Liquibase z Camundy jest zapisana pod ścieżką <code>org/camunda/...</code>, więc bez warunków wstępnych Liquibase próbowałby utworzyć schemat jeszcze raz. Changelog sprawdza też na początku, czy baza nie jest starsza niż 7.16, i wtedy zatrzymuje się z komunikatem, żeby najpierw zaktualizować ją do 7.24.</p>""") + r"""
"""),
("Próba na kopii i droga powrotu", r"""
<p>Skrypty i pierwszy start forka zawsze najpierw na kopii bazy produkcyjnej. W PostgreSQL najszybciej robi to <code>createdb -T produkcja kopia</code>, ale wymaga braku połączeń z bazą źródłową, więc na żywej bazie zostaje <code>pg_dump</code> i <code>pg_restore</code> albo kopia z kopii zapasowej. Przy dużej historii warto przy okazji zmierzyć czas skryptów, szczególnie indeksów z poprzedniej lekcji.</p>
<p>Ważniejsze pytanie brzmi: czy po przełączeniu da się wrócić na Camundę 7.24 bez odtwarzania bazy z kopii? Sprawdziliśmy to dla obu forków. Fork pracował na bazie po swoich skryptach, zaczął zamówienie i zostawił je przy zadaniu użytkownika, a potem na tę samą bazę wróciła stara aplikacja na Camundzie:</p>
""" + code('text', C['ROLLBACK']) + r"""
<p>Camunda wystartowała bez ostrzeżeń, dokończyła zamówienia zaczęte przez fork i te sprzed migracji. Dodatkowe tabele CIB seven, nowe indeksy, wpisy w dzienniku i identyfikator instalacji Operatona jej nie przeszkadzają. Powrót działa, bo w obecnych wersjach skrypty forków nie zmieniają żadnej tabeli Camundy, a jedynie dodają nowe elementy. Także skrypty przygotowane w gałęziach rozwojowych, Operaton 7.25→7.26 i CIB seven 3.0→3.1, to na razie tylko wpisy w dzienniku.</p>
<ol>
<li><strong>Droga powrotu jest otwarta, dopóki skrypty tylko dodają.</strong> Przed każdą aktualizacją forka przeczytaj skrypt i sprawdź, czy nie zmienia kolumn albo danych w istniejących tabelach.</li>
<li><strong>Dane zapisane przez fork muszą być czytelne dla Camundy.</strong> Zmienne serializowane klasą z pakietu forka to osobny problem, opisany w module 9.</li>
<li><strong>Kopia zapasowa przed skryptami.</strong> Nawet przy działającej drodze powrotu to ona jest planem awaryjnym na wypadek błędu, którego nie przewidziałeś.</li>
</ol>
"""),
],
quiz=[
("Czym różnią się kolumny tabel ACT_ utworzonych przez Camundę 7.24, Operatona 2.2.3 i CIB seven 3.0.0?", ["Operaton ma nowe kolumny", "Niczym, kolumny są identyczne", "CIB seven usuwa kolumny historii", "Inne typy danych"], 1, "CIB seven 3.0 dodaje tylko dwa indeksy."),
("Co robi skrypt Operatona 7.24_to_7.25 na PostgreSQL?", ["Zmienia nazwy tabel", "Wstawia jeden wiersz do ACT_GE_SCHEMA_LOG", "Tworzy tabele webapps-neo", "Migruje zmienne"], 1, "Schemat 2.2 nie różni się od 7.24."),
("Dlaczego bazy zaktualizowanej skryptem Operatona nie da się dalej aktualizować skryptami CIB seven?", ["Inne tabele", "Oba pierwsze skrypty wstawiają do dziennika klucz 1400", "CIB seven wykrywa Operatona", "Inny silnik bazy"], 1, "Konflikt klucza głównego w ACT_GE_SCHEMA_LOG."),
("Co się stało, gdy CIB seven 2.2 wystartował z schema-update przed skryptami?", ["Nic", "Utworzył tabele bez wpisu w dzienniku, a skrypt 2.1_to_2.2 padł na chat_messages", "Odmówił startu", "Uruchomił skrypty sam"], 1, "Bez -1 wpis 2.2.0 został w dzienniku mimo błędu."),
("Po co uruchamiać skrypty z psql -1?", ["Szybciej działają", "Cały skrypt z wpisem w dzienniku wykonuje się albo cofa jako jedna transakcja", "Wyłącza indeksy", "Pomija błędy"], 1, "Inaczej dziennik może kłamać o wersji."),
("Co zrobić z changelogiem Liquibase przy przejściu z Camundy na Operatona?", ["Nic", "Jednorazowo changelog-sync-to-tag 7.24.0, potem update", "Usunąć tabelę DATABASECHANGELOG", "Zostać przy changelogu Camundy"], 1, "Ścieżka changelogu się zmieniła, więc Liquibase widzi wszystkie changesety jako nowe."),
("Czy Camunda 7.24 wystartowała na bazie po skryptach CIB seven 3.0 i dokończyła instancję zaczętą przez fork?", ["Nie, błąd schematu", "Tak, bez ostrzeżeń", "Tylko po usunięciu tabel MOD_*", "Tylko w trybie tylko do odczytu"], 1, "Skrypty forków obecnie tylko dodają elementy."),
],
)
