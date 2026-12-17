import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm13_code.py'))
code = C['code']

M = dict(
n=13, t="Trwałość w PostgreSQL", short="Trwałość w PostgreSQL", track="Dane i operacje",
intro="Do tej pory większość usług trzymała instancje w pamięci, więc restart czyścił wszystko. W tym module podłączamy PostgreSQL przez dodatek JDBC i patrzymy, co dokładnie ląduje w bazie: jedna tabela z binarnym stanem instancji i kilka tabel pomocniczych. Sprawdzamy, co przeżywa restart, co znika po zakończeniu instancji i co dzieje się, gdy dwa węzły usługi zmieniają tę samą instancję w tej samej chwili. Ten ostatni eksperyment pokazuje ustawienie, które warto włączyć w każdej usłudze z więcej niż jedną repliką.",
lessons=[
("Dodatek JDBC i migracje", r"""
<p>Trwałość to jeden dodatek z rodziny KIE, sterownik bazy i pula połączeń z Quarkusa:</p>
""" + code('xml', C['POM']) + r"""
<p>Konfiguracja wskazuje typ trwałości, włącza migracje schematu i podaje zwykłe źródło danych Quarkusa. Baza <code>pers</code> była pusta:</p>
""" + code('properties', C['PROPS']) + r"""
""" + code('text', C['FLYWAY']) + r"""
<p>Dodatek ma własne migracje Flyway i własną tabelę historii, więc nie miesza się z migracjami aplikacji. Po starcie w bazie są cztery tabele robocze:</p>
""" + code('text', C['TABLES']) + r"""
<table>
<thead><tr><th>Tabela</th><th>Co przechowuje</th></tr></thead>
<tbody>
<tr><td><code>process_instances</code></td><td>Stan każdej aktywnej instancji jako jeden binarny blok</td></tr>
<tr><td><code>event_types</code></td><td>Na jakie zdarzenia czeka instancja, na przykład sygnał <code>paid</code></td></tr>
<tr><td><code>business_key_mapping</code></td><td>Klucz biznesowy podany przy starcie i id instancji</td></tr>
<tr><td><code>correlation_instances</code></td><td>Korelacje wiadomości z modułu 10</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Pięć tabel zamiast kilkudziesięciu</b></div><p>Schemat Camundy 7 ma kilkadziesiąt tabel <code>ACT_RU_*</code> i <code>ACT_HI_*</code> z osobnymi wierszami dla wykonań, zmiennych i zadań. Apache KIE zapisuje całą instancję w jednym wierszu, a historii w tej bazie nie ma wcale. Za historię i wyszukiwanie odpowiada osobny Data Index z modułu 14.</p></aside>
"""),
("Co jest w wierszu instancji", r"""
<p>Proces <code>shop</code> rejestruje zamówienie, czeka na sygnał <code>paid</code>, a potem tworzy zadanie <em>Ship</em> dla użytkownika <code>clerk</code>. Po utworzeniu dwóch instancji tabela wygląda tak:</p>
""" + code('text', C['ROWS']) + r"""
<p>Kolumny poza <code>payload</code> służą tylko do odnalezienia wiersza. Cały stan, czyli zmienne, aktywne węzły i ich dane, jest w kolumnie <code>payload</code> zapisany w formacie Protocol Buffers:</p>
""" + code('text', C['DDL']) + r"""
""" + code('text', C['PAYLOAD']) + r"""
<p>W bloku widać nazwę procesu, klucz biznesowy, wartości zmiennych opakowane w <code>StringValue</code> i węzeł <code>wait</code>, na którym stoi token. Da się to odczytać, ale nie da się po tym sensownie wyszukiwać zwykłym SQL-em. Kolejne kroki instancji pokazują, jak zmienia się wiersz:</p>
""" + code('text', C['LIFE']) + r"""
<ol>
<li><strong>Restart nic nie zmienia.</strong> Lista instancji po restarcie jest taka sama jak przed nim.</li>
<li><strong>Stan rośnie z instancją.</strong> Po sygnale blok urósł z 528 do 1029 bajtów, bo doszło aktywne zadanie użytkownika z parametrami, a z tabeli <code>event_types</code> zniknął wpis o oczekiwaniu na sygnał.</li>
<li><strong>Zakończona instancja znika.</strong> Wiersz został usunięty, a <code>GET</code> zwraca 404. Ta baza przechowuje tylko to, co jeszcze trwa.</li>
<li><strong>Kolumna <code>version</code> stoi na 0.</strong> Przy domyślnych ustawieniach nikt jej nie podbija. Do czego jest potrzebna, pokazuje lekcja 4.</li>
</ol>
<div class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Klucz biznesowy jest zapisywany, ale nie służy do odczytu</b></div><p>Parametr <code>businessKey</code> trafia do tabeli <code>business_key_mapping</code> z ograniczeniem unikalności. Wygenerowany endpoint przyjmuje jednak tylko UUID, więc odczyt po kluczu kończy się błędem 400, a drugi start z tym samym kluczem błędem 500 i wycofaniem transakcji.</p></div>
""" + code('text', C['BKEY']) + r"""
<p>Unikalność klucza bywa więc przydatna jako zabezpieczenie przed podwójnym startem, ale klient dostaje wtedy 500 zamiast 409 i musi sam rozpoznać przyczynę. Do wyszukiwania po kluczu służy Data Index.</p>
"""),
("Zadania i timery mają osobny magazyn", r"""
<p>Dodatek JDBC zapisuje stan procesu, ale nie wszystko, co do instancji należy. W modułach 7 i 8 sprawdziliśmy, co dzieje się z zadaniami użytkownika i timerami, gdy jest tylko on:</p>
<table>
<thead><tr><th>Co</th><th>Tylko dodatek JDBC</th><th>Z dodatkowym magazynem</th></tr></thead>
<tbody>
<tr><td>Instancja procesu i zmienne</td><td>Przeżywa restart</td><td>Przeżywa restart</td></tr>
<tr><td>Zadanie użytkownika w <code>/usertasks</code></td><td>Lista po restarcie pusta, stare API procesu nadal widzi work item</td><td><code>usertask-storage-jpa</code>: zadanie, właściciel, wyniki i komentarze wracają po restarcie</td></tr>
<tr><td>Timer</td><td>Ginie przy restarcie, instancja czeka bez końca</td><td><code>embedded-jobs-jpa</code>: tabela <code>job_details</code>, zaległy timer odpala zaraz po starcie</td></tr>
</tbody>
</table>
""" + code('xml', C['ADDONS']) + r"""
<p>Dodatek zadań dokłada 16 tabel <code>jbpm_user_tasks*</code>, a dodatek zadań czasowych tabele <code>job_details</code> i <code>job_service_management</code>. Wszystkie korzystają z tego samego źródła danych i własnych migracji, więc w praktyce dodaje się je razem z trwałością procesu.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Trwałość to trzy dodatki, nie jeden</b></div><p>Jeśli proces ma zadania użytkownika albo timery, sam dodatek JDBC daje fałszywe poczucie bezpieczeństwa: instancja przetrwa restart, ale utknie, bo jej zadanie albo timer zniknęły. Dodaj magazyny od razu, zanim pierwsza instancja trafi na produkcję, bo stare instancje bez zapisanych timerów nie odzyskają ich później.</p></aside>
"""),
("Dwa węzły, jedna instancja", r"""
<p>Usługa z trwałością w bazie może działać w kilku replikach, bo każda czyta stan instancji z bazy przy każdym żądaniu. Uruchomiłem dwie kopie tego samego programu na portach 8080 i 8081 i wysłałem do nich jednocześnie dwie zmiany różnych pól tej samej instancji:</p>
""" + code('text', C['RACE']) + r"""
<p>Każdy węzeł wczytał cały blok stanu, zmienił w nim jedno pole i zapisał całość z powrotem. Gdy oba zrobiły to w tym samym czasie, wygrał zapis drugiego, a zmiana pierwszego zniknęła, chociaż oba dostały kod 200. Część konfliktów wyszła na jaw tylko przypadkiem, bo oba węzły próbowały jednocześnie wstawić ten sam wiersz do <code>event_types</code>.</p>
<p>Na takie sytuacje jest blokada optymistyczna. Włącza się ją właściwością uruchomieniową, bez przebudowy:</p>
""" + code('text', C['LOCK']) + r"""
<ol>
<li><strong>Żadna zmiana nie zginęła po cichu.</strong> Każde żądanie zakończyło się albo zapisem, albo błędem.</li>
<li><strong>Kolumna <code>version</code> zaczęła rosnąć.</strong> Zapis sprawdza, czy wersja w bazie jest tą, którą węzeł wczytał, a jeśli nie, rzuca <code>ProcessInstanceOptimisticLockingException</code>.</li>
<li><strong>Konflikt to dla klienta kod 500.</strong> Ponowienie należy do klienta. Generowane metody mają adnotację <code>@Retry</code>, jeśli nie wyłączysz odporności na błędy, ale w moim teście nie pomogła: ponowienie trafiało na przerwaną transakcję i log pokazywał <code>current transaction is aborted</code>.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Więcej niż jedna replika, to blokada włączona</b></div><p>Ustaw <code>kogito.persistence.optimistic.lock=true</code> w każdej usłudze, która ma więcej niż jedną replikę albo przyjmuje równoległe żądania do tej samej instancji, na przykład sygnał i zakończenie zadania. Klienci, w tym własne konsumenty wiadomości, muszą wtedy umieć ponowić żądanie po błędzie.</p></aside>
"""),
("Gdy baza znika", r"""
<p>Ostatni eksperyment: zatrzymałem kontener PostgreSQL przy działającej usłudze, a potem uruchomiłem go ponownie.</p>
""" + code('text', C['DOWN']) + r"""
<ol>
<li><strong>Błąd jest szybki.</strong> Żądanie startu skończyło się kodem 500 po 0,13 sekundy, bez długiego czekania na połączenie.</li>
<li><strong>Health check to widzi.</strong> Gotowość przeszła na <code>DOWN</code> z kodem 503, a powodem było sprawdzenie połączeń z bazą. W Kubernetesie taki pod wypada z ruchu sam.</li>
<li><strong>Powrót nie wymaga restartu usługi.</strong> Kilka sekund po starcie bazy nowe instancje znów się tworzyły, a gotowość wróciła na <code>UP</code>.</li>
</ol>
<p>Każde wygenerowane żądanie działa w jednej transakcji, więc nieudany zapis nie zostawia połowy stanu. Ten sam mechanizm widzieliśmy w module 9: wyjątek w skrypcie przy starcie wycofał transakcję i instancja w ogóle nie powstała.</p>
<table>
<thead><tr><th>Ustawienie</th><th>Po co</th></tr></thead>
<tbody>
<tr><td><code>kogito.persistence.type=jdbc</code> i <code>kie.flyway.enabled=true</code></td><td>Trwałość i automatyczne migracje schematu</td></tr>
<tr><td><code>usertask-storage-jpa</code> i <code>embedded-jobs-jpa</code></td><td>Zadania i timery, które przeżywają restart</td></tr>
<tr><td><code>kogito.persistence.optimistic.lock=true</code></td><td>Konflikt zamiast cicho zgubionej zmiany</td></tr>
<tr><td>Sonda gotowości na <code>/q/health/ready</code></td><td>Węzeł bez bazy znika z ruchu</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Blokada jest tam zawsze</b></div><p>Camunda 7 zawsze używa blokady optymistycznej na swoich tabelach i zgłasza <code>OptimisticLockingException</code>, a Camunda 8 nie ma tego problemu, bo każdą instancję obsługuje jeden lider partycji. W Apache KIE blokadę trzeba włączyć samemu, a bez niej równoległe zapisy po cichu się nadpisują.</p></aside>
"""),
],
quiz=[
("Gdzie dodatek JDBC trzyma zmienne instancji?", ["W osobnej tabeli variables", "W binarnym bloku payload w process_instances", "W event_types", "W Data Index"], 1, "Format Protocol Buffers, jeden wiersz na instancję."),
("Co stało się z wierszem instancji po jej zakończeniu?", ["Dostał status COMPLETED", "Został usunięty", "Przeniesiono go do tabeli historii", "Nic"], 1, "GET zwrócił 404, a historii w tej bazie nie ma."),
("Co zwrócił GET /shop/S-2, gdy S-2 był kluczem biznesowym?", ["Instancję", "400 Invalid UUID string", "404", "Listę instancji"], 1, "Klucz jest zapisany, ale endpoint przyjmuje tylko UUID."),
("Co daje sam dodatek JDBC procesowi z timerem po restarcie?", ["Timer odpala od razu", "Instancja wraca, ale timer zginął", "Instancja znika", "Timer jest nadrabiany co cykl"], 1, "Potrzebny jest embedded-jobs-jpa."),
("Co się działo przy równoległych PATCH z dwóch węzłów bez blokady optymistycznej?", ["Zawsze błąd", "Część zmian ginęła mimo kodu 200", "Węzły kolejkowały zmiany", "Druga zmiana czekała na pierwszą"], 1, "W 10 z 14 par 200/200 jedna zmiana zniknęła."),
("Jak włączyć blokadę optymistyczną?", ["Przebudować z innym dodatkiem", "kogito.persistence.optimistic.lock=true, także przy starcie", "Dodać kolumnę version", "Nie da się"], 1, "Kolumna version zaczęła rosnąć, a konflikt dawał wyjątek."),
("Co pokazał health check, gdy baza była zatrzymana?", ["UP", "503 DOWN z powodu połączeń z bazą", "Brak odpowiedzi", "Restart usługi"], 1, "Po starcie bazy usługa wróciła sama."),
],
)
