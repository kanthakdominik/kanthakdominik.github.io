import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm11_code.py'))
code = C['code']

M = dict(
n=11, t="Wersjonowanie", short="Wersjonowanie", track="Zmiany i testy",
intro="Jak zmieniać kod workflow, gdy trwają wykonania zaczęte starą wersją. Dwie drogi: łatki w kodzie przez Workflow.getVersion, które pozwalają jednemu kodowi obsłużyć stare i nowe wykonania, oraz Worker Versioning, w którym serwer kieruje każde wykonanie do workerów tej wersji, na której się zaczęło. Obie sprawdziliśmy na serwerze z dwiema wersjami kodu jednocześnie.",
lessons=[
("Problem i trzy rozwiązania", r"""
<p>Moduł 5 pokazał, co się dzieje, gdy wdrożysz kod, który przy odtwarzaniu generuje inne polecenia niż te w historii: <code>NonDeterministicException</code> i workflow zatrzymany na nieudanym zadaniu. W systemie, w którym workflow trwają dni lub miesiące, prawie każde wdrożenie trafia na trwające wykonania, więc trzeba wiedzieć, jak zmieniać kod bezpiecznie.</p>
<table>
<thead><tr><th>Rozwiązanie</th><th>Jak działa</th><th>Kiedy</th></tr></thead>
<tbody>
<tr><td>Łatka <code>Workflow.getVersion</code></td><td>Jeden kod z dwiema ścieżkami; znacznik w historii mówi, którą iść</td><td>Długo żyjące workflow, pojedyncze zmiany, brak infrastruktury do wielu wersji</td></tr>
<tr><td>Worker Versioning</td><td>Kilka wersji workerów naraz; serwer kieruje każde wykonanie do jego wersji</td><td>Częste wdrożenia, krótkie i średnie workflow, zmiany bez łatek</td></tr>
<tr><td>Nowy typ workflow</td><td>Nowa klasa pod nową nazwą, stare wykonania kończą się na starej</td><td>Zmiana tak duża, że to właściwie inny proces</td></tr>
</tbody>
</table>
<p>Jest też czwarta, najprostsza możliwość: poczekać, aż wszystkie stare wykonania się zakończą, a dopiero potem wdrożyć zmianę. Przy workflow trwających sekundy bywa wystarczająca, ale przy ciągłych wdrożeniach i procesach trwających tygodnie praktycznie się nie da.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Wersja definicji zamiast wersji kodu</b></div><p>W Camundzie każde wdrożenie modelu tworzy nową wersję definicji, a trwające instancje zostają na swojej wersji, dopóki ich nie zmigrujesz. To odpowiada Worker Versioning z przypinaniem. Łatki <code>getVersion</code> nie mają w BPMN odpowiednika, bo silnik nie odtwarza kodu, tylko czyta pozycję tokenu.</p></aside>
"""),
("Łatka przez Workflow.getVersion", r"""
<p>Zmiana: po pobraniu płatności dochodzi sprawdzenie oszustw. Wersja pierwsza jest już wdrożona i ma trwające wykonania:</p>
""" + code('java', C['V1']) + code('java', C['V2']) + r"""
<p><code>Workflow.getVersion(changeId, minSupported, maxSupported)</code> działa inaczej przy pierwszym wykonaniu, a inaczej przy odtwarzaniu.</p>
<ol>
<li>Gdy kod dochodzi do tego miejsca po raz pierwszy, metoda zapisuje w historii znacznik z identyfikatorem zmiany i wersją <code>maxSupported</code>, tutaj 1, i zwraca 1.</li>
<li>Przy odtwarzaniu wykonania, które ma ten znacznik, zwraca zapisaną wartość.</li>
<li>Przy odtwarzaniu wykonania, które przeszło przez to miejsce przed wdrożeniem łatki i znacznika nie ma, zwraca <code>DEFAULT_VERSION</code>, czyli -1, a kod idzie starą ścieżką.</li>
</ol>
""" + code('text', C['PATCH_RUN']) + r"""
<p>Wykonanie <code>o-old</code> pobrało płatność na wersji pierwszej, a obudziło się po timerze na wersji drugiej. Przy odtwarzaniu <code>getVersion</code> nie znalazł znacznika, zwrócił -1, więc kod nie zaplanował sprawdzenia oszustw i polecenia zgodziły się z historią. Wykonanie <code>o-new</code> zaczęło się na wersji drugiej, dostało znacznik z wersją 1 i wykonało sprawdzenie. Jeden kod obsłużył oba przypadki bez żadnego <code>NonDeterministicException</code>.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Każda zmiana poleceń workflow to łatka</b></div><p>Dodanie, usunięcie, przestawienie aktywności, timera albo workflow podrzędnego zawsze owijaj w <code>getVersion</code> z nowym, opisowym identyfikatorem zmiany, chyba że używasz Worker Versioning z przypinaniem. Kolejne zmiany w tym samym miejscu mogą używać tego samego identyfikatora z rosnącą wersją: <code>getVersion("fraud", DEFAULT_VERSION, 2)</code> i trzy gałęzie.</p></aside>
"""),
("Cykl życia łatki", r"""
<p>Łatki zostawione na zawsze zamieniają kod workflow w gąszcz warunków. Każdą łatkę usuwa się więc w trzech fazach, a przejście do kolejnej zależy od tego, czy zostały jeszcze wykonania wymagające starej ścieżki.</p>
""" + code('java', C['PHASES']) + r"""
<table>
<thead><tr><th>Faza</th><th>Kod</th><th>Warunek przejścia dalej</th></tr></thead>
<tbody>
<tr><td>1. Obie ścieżki</td><td><code>getVersion(id, DEFAULT_VERSION, 1)</code> z warunkiem</td><td>Nie ma trwających wykonań, które przeszły przez to miejsce bez znacznika</td></tr>
<tr><td>2. Tylko nowa ścieżka</td><td><code>getVersion(id, 1, 1)</code> bez warunku</td><td>Nie ma trwających wykonań sprzed fazy 1 w ogóle; wywołanie zostaje, żeby stare wykonanie bez znacznika dało czytelny błąd zamiast cichej rozbieżności</td></tr>
<tr><td>3. Bez łatki</td><td>Sam kod nowej ścieżki</td><td>Koniec</td></tr>
</tbody>
</table>
<p>Do sprawdzenia, czy zostały wykonania z daną wersją, służy atrybut wyszukiwania <code>TemporalChangeVersion</code>. W Java SDK 1.42 nie jest on ustawiany domyślnie, trzeba go włączyć przy rejestracji workflow:</p>
""" + code('text', C['SA']) + r"""
<p>Po włączeniu każdy znacznik wersji pociąga za sobą zdarzenie <code>UpsertWorkflowSearchAttributes</code>, a wykonania da się znaleźć zapytaniem. Wykonania bez znacznika, czyli sprzed łatki, znajdziesz zapytaniem po typie workflow, stanie <em>Running</em> i czasie startu wcześniejszym niż wdrożenie.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Replay testy zamiast nadziei</b></div><p>Najpewniejszym sposobem, żeby wiedzieć, że łatka działa, jest odtworzenie w teście prawdziwych historii zapisanych ze starej wersji przeciwko nowemu kodowi. Moduł 12 pokazuje, jak to zrobić za pomocą <code>WorkflowReplayer</code>.</p></aside>
"""),
("Worker Versioning: wdrożenia i wersje", r"""
<p>Worker Versioning, ogólnie dostępne od 2026 roku, rozwiązuje ten sam problem od strony infrastruktury. Zamiast pisać kod obsługujący stare i nowe wykonania, uruchamiasz obok siebie workery starej i nowej wersji, a serwer pilnuje, żeby każde wykonanie trafiało do właściwych.</p>
<table>
<thead><tr><th>Pojęcie</th><th>Znaczenie</th></tr></thead>
<tbody>
<tr><td>Wdrożenie (Worker Deployment)</td><td>Logiczna nazwa usługi, na przykład <code>shop</code>, grupująca kolejne wersje workerów</td></tr>
<tr><td>Wersja (Deployment Version)</td><td>Wdrożenie plus identyfikator buildu, na przykład <code>shop:1.0</code>; jedna wersja to jeden konkretny kod</td></tr>
<tr><td>Wersja bieżąca (current)</td><td>Ta, na której startują nowe wykonania</td></tr>
<tr><td>Wersja rampowana (ramping)</td><td>Dostaje ustalony procent nowych wykonań, do stopniowego wdrażania</td></tr>
<tr><td><code>PINNED</code></td><td>Wykonanie zostaje na wersji, na której się zaczęło, do końca</td></tr>
<tr><td><code>AUTO_UPGRADE</code></td><td>Wykonanie przechodzi na nową wersję bieżącą przy najbliższym zadaniu; zmiany kodu muszą być wtedy zgodne lub załatane</td></tr>
</tbody>
</table>
<p>Worker deklaruje swoją wersję w opcjach. Nazwa kolejki zadań się nie zmienia, więc klienci nic nie muszą wiedzieć o wersjach:</p>
""" + code('java', C['DEP_WORKER']) + r"""
<p>Wdrożenie powstaje na serwerze samo, gdy pierwszy worker z daną wersją zacznie odpytywać kolejkę. Żeby wersja zaczęła dostawać nowe wykonania, trzeba ją jeszcze ustawić jako bieżącą, co zwykle robi skrypt wdrożeniowy albo kontroler na Kubernetesie.</p>
"""),
("Przypinanie w praktyce", r"""
<p>Eksperyment: wersja 1.0 z kodem pierwszym, potem wersja 2.0, w której sprawdzenie oszustw dodano przed timerem bez żadnej łatki. Bez Worker Versioning taka zmiana dałaby <code>NonDeterministicException</code> dla każdego czekającego wykonania.</p>
""" + code('text', C['DEP_RUN']) + r"""
<ol>
<li>Wykonanie <code>o-pin-1</code> wystartowało, gdy bieżąca była wersja 1.0, i zostało do niej przypięte.</li>
<li>Po ustawieniu wersji 2.0 jako bieżącej wersja 1.0 przeszła w stan <code>draining</code>: nie dostaje nowych wykonań, ale obsługuje przypięte.</li>
<li><code>o-pin-1</code> po timerze dokończyło się na workerze 1.0, bez sprawdzenia oszustw, a <code>o-pin-2</code> od początku działało na 2.0.</li>
<li>Informacja o przypięciu jest w opisie wykonania i w atrybutach wyszukiwania, więc łatwo znaleźć wszystko, co jeszcze trzyma starą wersję.</li>
</ol>
<p>Gdy ostatnie przypięte wykonanie się zakończy, serwer po pewnym czasie zmienia stan wersji na <code>drained</code>. Wtedy jej workery można bezpiecznie wyłączyć. Dla workflow trwających minuty lub godziny oznacza to, że każde wdrożenie przez chwilę utrzymuje dwie wersje, a łatki w kodzie nie są potrzebne wcale.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Przypięcie na miesiące to miesiące starych workerów</b></div><p>Workflow trwający pół roku i przypięty do wersji wymaga, żeby workery tej wersji działały pół roku. Dla długo żyjących workflow lepiej sprawdza się <code>AUTO_UPGRADE</code> połączony z łatkami <code>getVersion</code> i regularnym continue-as-new, po którym nowy przebieg startuje już na bieżącej wersji.</p></aside>
"""),
("Rampowanie i wybór strategii", r"""
<p>Nową wersję nie trzeba od razu ustawiać jako bieżącej. Można ją najpierw rampować: dostaje wtedy ustalony procent nowych wykonań, a reszta trafia do wersji bieżącej. Gdy wszystko działa, zwiększa się procent albo ustawia wersję jako bieżącą. Pojedyncze wykonanie można też ręcznie przenieść na inną wersję:</p>
""" + code('text', C['RAMP']) + r"""
<table>
<thead><tr><th></th><th><code>getVersion</code></th><th>Worker Versioning z <code>PINNED</code></th></tr></thead>
<tbody>
<tr><td>Zmiany w kodzie workflow</td><td>Każda zmiana poleceń owinięta łatką</td><td>Dowolne, bez łatek</td></tr>
<tr><td>Infrastruktura</td><td>Jedna wersja workerów</td><td>Kilka wersji naraz, sterowanie wersją bieżącą</td></tr>
<tr><td>Długo żyjące workflow</td><td>Dobrze, z cyklem życia łatek</td><td>Słabo, stare workery żyją długo</td></tr>
<tr><td>Wycofanie wdrożenia</td><td>Nowe wdrożenie starego kodu</td><td>Przywrócenie poprzedniej wersji jako bieżącej</td></tr>
<tr><td>Stopniowe wdrażanie</td><td>Brak</td><td>Rampowanie procentowe</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Krótkie przypinaj, długie łataj</b></div><p>Workflow trwające do kilku dni najprościej przypinać przez Worker Versioning i zapomnieć o łatkach. Workflow encji i inne długo żyjące procesy ustaw na <code>AUTO_UPGRADE</code>, zmiany owijaj w <code>getVersion</code> i regularnie rób continue-as-new. W obu przypadkach replay testy z modułu 12 są siatką bezpieczeństwa.</p></aside>
"""),
],
quiz=[
("Co zwraca Workflow.getVersion przy odtwarzaniu wykonania, które przeszło to miejsce przed wdrożeniem łatki?", ["maxSupported", "DEFAULT_VERSION, czyli -1", "0", "Rzuca wyjątek"], 1, "Dlatego o-old poszło starą ścieżką."),
("Co getVersion zapisuje w historii przy pierwszym wykonaniu?", ["Nic", "Znacznik MarkerRecorded z identyfikatorem zmiany i wersją", "Nowe zdarzenie startu", "Sygnał"], 1, "Przy odtwarzaniu czyta wersję z tego znacznika."),
("Kiedy można przejść z getVersion(id, DEFAULT_VERSION, 1) na getVersion(id, 1, 1)?", ["Od razu", "Gdy nie ma trwających wykonań, które przeszły to miejsce bez znacznika", "Po restarcie serwera", "Nigdy"], 1, "Faza 2 usuwa starą ścieżkę."),
("Jak w Java SDK 1.42 włączyć atrybut TemporalChangeVersion?", ["Jest zawsze włączony", "setEnableUpsertVersionSearchAttributes(true) w WorkflowImplementationOptions", "W konfiguracji serwera", "Nie da się"], 1, "Domyślnie jest wyłączony."),
("Co robi zachowanie PINNED w Worker Versioning?", ["Przenosi wykonanie na nową wersję", "Trzyma wykonanie na wersji, na której się zaczęło, do końca", "Blokuje sygnały", "Wyłącza ponowienia"], 1, "o-pin-1 dokończyło się na 1.0."),
("W jakim stanie jest stara wersja po ustawieniu nowej jako bieżącej, gdy ma przypięte wykonania?", ["drained", "draining", "deleted", "current"], 1, "Po zakończeniu przypiętych wykonań przejdzie w drained."),
("Co robi rampowanie wersji?", ["Usuwa starą wersję", "Kieruje ustalony procent nowych wykonań do nowej wersji", "Przyspiesza workery", "Przenosi trwające wykonania"], 1, "Służy do stopniowego wdrażania."),
],
)
