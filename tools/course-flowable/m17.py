import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm17_code.py'))
code = C['code']

M = dict(
n=17, t="Migracja instancji i partie", short="Migracja", track="Operacje i jakość",
intro="Co zrobić z instancjami, które działają na starej wersji procesu: migracja pojedynczej instancji, walidacja i mapowanie aktywności, dokument migracji w JSON i REST, migracja wielu instancji partią, migracja spraw CMMN i plan wdrożenia nowej wersji modelu krok po kroku.",
lessons=[
("Stare instancje i nowe wersje", r"""
<p>Wdrożenie nowej wersji procesu nie zmienia instancji, które już działają. Każda instancja jest związana z wersją, z którą wystartowała, i kończy się według niej. Nowe instancje startują na najnowszej wersji. W bazie żyje więc jednocześnie kilka wersji tego samego procesu, czasem przez miesiące, jeśli proces trwa długo.</p>
<table>
<thead><tr><th>Co zrobić ze starymi instancjami</th><th>Kiedy to dobry wybór</th></tr></thead>
<tbody>
<tr><td>Pozwolić im dokończyć na starej wersji</td><td>Zmiana dotyczy tylko nowych spraw albo procesy trwają krótko</td></tr>
<tr><td>Przenieść je na nową wersję</td><td>Poprawka błędu, nowe wymaganie prawne, zmiana, która musi objąć wszystkie trwające sprawy</td></tr>
<tr><td>Anulować i uruchomić od nowa</td><td>Model zmienił się tak bardzo, że mapowanie nie ma sensu, a instancji jest niewiele</td></tr>
</tbody>
</table>
<p>Pierwsza droga jest najbezpieczniejsza i warto ją wybierać, kiedy tylko się da. Wymaga jednak, by kod Javy, którego używa stara wersja, nadal istniał w aplikacji. Delegat usunięty z kodu, bo „nowa wersja już go nie używa”, wysadzi stare instancje przy pierwszym wywołaniu. Ta lekcja i kolejne dotyczą drugiej drogi: migracji.</p>
<p>Przykład w całym module to proces zamówienia w dwóch wersjach. Wersja 2 dodaje zatwierdzenie dużych zamówień, zmienia identyfikator zadania pakowania i dodaje do niego timer:</p>
""" + code('text', C['VERSIONS']) + r"""
"""),
("Migracja jednej instancji", r"""
<p>Migracja przestawia instancję na inną definicję i przenosi jej aktywne elementy na elementy nowego modelu. Elementy o tym samym identyfikatorze silnik dopasowuje sam. Dla pozostałych potrzebne jest mapowanie. Zanim cokolwiek zmienisz, sprawdź, czy migracja się uda:</p>
""" + code('java', C['VALIDATE']) + r"""
<p>Instancja A czeka na zadaniu <code>check</code>, które istnieje w obu wersjach, więc przejdzie bez dodatkowych ustawień. Instancja B czeka na <code>pack</code>, którego w wersji 2 już nie ma. Próba migracji bez mapowania kończy się wyjątkiem i niczego nie zmienia. Z mapowaniem przechodzi:</p>
""" + code('java', C['MIGRATE']) + code('text', C['MIGRATE_LOG']) + r"""
<ol>
<li>Zadanie zachowało identyfikator i osobę, która je przejęła. Anna nadal widzi je na swojej liście, ale już pod nową nazwą z wersji 2.</li>
<li>Timer przypięty w wersji 2 do zadania pakowania powstał podczas migracji i odlicza 24 godziny od chwili migracji, a nie od chwili, w której zadanie powstało.</li>
<li>Instancja A przeszła na wersję 2, a po zakończeniu sprawdzenia trafi do nowego zadania zatwierdzenia, którego w wersji 1 nie było.</li>
</ol>
<p>Poza mapowaniem jeden do jednego API ma formy do rozdzielenia jednej aktywności na kilka równoległych i do połączenia kilku w jedną:</p>
""" + code('java', C['MAPPINGS']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Migracja nie wykonuje pominiętych kroków</b></div><p>Jeśli wersja 2 dodała zadanie przed miejscem, w którym czeka instancja, migracja go nie wykona. Instancja po prostu nie przejdzie przez nowy krok. Gdy nowy krok jest obowiązkowy, na przykład kontrola prawna, przenieś instancję mapowaniem właśnie do niego albo uzupełnij brakujące dane skryptem uruchamianym podczas migracji (<code>preUpgradeScript</code>, <code>postUpgradeJavaDelegate</code>).</p></aside>
"""),
("Dokument migracji", r"""
<p>Wszystko, co zbudujesz w kodzie, da się zapisać jako dokument JSON. Dokument opisuje, dokąd migrować, jak mapować aktywności i jakie zmienne dodać. To dobry format do przeglądu przez drugą osobę i do przechowywania w repozytorium obok modelu, który wprowadził zmianę:</p>
""" + code('json', C['DOC_JSON']) + r"""
<p>Ten sam dokument przyjmuje interfejs REST z modułu 13. Migrację można więc uruchomić z narzędzia operacyjnego albo potoku wdrożeniowego bez pisania kodu Javy. Sprawdziliśmy to na serwerze <code>flowable-rest</code>: instancja przeszła na wersję 2 z zadaniem <code>packParcel</code>.</p>
""" + code('text', C['DOC_REST']) + r"""
<p>W kodzie dokument powstaje z budowniczego i może posłużyć do walidacji wszystkich instancji starej wersji naraz. Wynik zawiera komunikat dla każdej instancji, która by się nie udała:</p>
""" + code('java', C['DOC_CODE']) + r"""
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Dokument migracji to część zmiany</b></div><p>Gdy zmiana modelu zmienia identyfikatory aktywnych elementów, dokument migracji powinien powstać w tym samym przeglądzie kodu co model. Później nikt już nie pamięta, które zadanie zmieniło nazwę na które.</p></aside>
"""),
("Migracja partią", r"""
<p>Migracja wszystkich instancji w jednej transakcji działa dla kilkudziesięciu instancji. Przy tysiącach transakcja trwa za długo, blokuje tabele, a jeden błąd cofa wszystko. Partia (batch) dzieli pracę: każda instancja jest osobną częścią wykonywaną przez job asynchroniczny, a wynik każdej części jest zapisywany osobno.</p>
""" + code('java', C['BATCH']) + r"""
<p>Test z czterema instancjami wersji 1, z których dwie czekały na <code>check</code>, a dwie na <code>pack</code>, bez mapowania dla <code>pack</code>:</p>
""" + code('text', C['BATCH_LOG']) + r"""
<ol>
<li>Partia zakończyła się statusem <code>completed</code>, choć połowa części się nie udała. Status mówi, że praca jest skończona, a nie że wszystko się powiodło. Zawsze sprawdzaj listę nieudanych części.</li>
<li>Instancje, których nie dało się przenieść, zostały na wersji 1 bez zmian. Można poprawić dokument i uruchomić drugą partię tylko dla nich.</li>
<li>Części wykonuje wykonawca jobów, więc tempo migracji zależy od jego ustawień, a obciążenie rozkłada się na węzły klastra.</li>
</ol>
<p>Partia to ogólny mechanizm silnika, nie tylko dla migracji. W module 16 tak samo działało usuwanie historii. Wszystkie partie widać w zapytaniu <code>managementService.createBatchQuery()</code>, razem z typem, statusem i opisem.</p>
"""),
("Migracja spraw CMMN", r"""
<p>Sprawy mają własną usługę migracji, <code>CmmnMigrationService</code>, o podobnej budowie. Różnica wynika z natury CMMN. W procesie liczy się, gdzie stoi token. W sprawie liczy się stan każdego elementu planu, a nowa wersja może dodać elementy, które według nowego modelu powinny już być aktywne.</p>
""" + code('java', C['CASE']) + r"""
<p>Zwykła migracja nie utworzyła nowego zadania, choć w wersji 2 jest ono aktywne od startu sprawy. Silnik nie zgaduje, czy trwająca sprawa powinna je dostać. Trzeba to powiedzieć wprost, na jeden z dwóch sposobów:</p>
<table>
<thead><tr><th>Ustawienie</th><th>Co robi</th></tr></thead>
<tbody>
<tr><td><code>addActivatePlanItemDefinitionMapping</code></td><td>Aktywuje wskazany element w migrowanej sprawie</td></tr>
<tr><td><code>enableAutomaticPlanItemInstanceCreation</code></td><td>Tworzy wszystkie nowe elementy, których stan wynika z nowego modelu</td></tr>
<tr><td><code>addTerminatePlanItemDefinitionMapping</code></td><td>Kończy element, którego w nowej wersji nie powinno być</td></tr>
<tr><td><code>addMoveToAvailablePlanItemDefinitionMapping</code></td><td>Cofa element do stanu „dostępny”, na przykład gdy nowa wersja dodała mu kryterium wejścia</td></tr>
<tr><td><code>addChangePlanItemIdMapping</code></td><td>Przenosi element na nowy identyfikator, odpowiednik mapowania aktywności z BPMN</td></tr>
</tbody>
</table>
<p>Automatyczne tworzenie jest wygodne, ale działa na całej różnicy między wersjami. Gdy nowa wersja dodaje kilka elementów, a tylko część z nich powinna pojawić się w trwających sprawach, użyj jawnych mapowań.</p>
"""),
("Plan wdrożenia nowej wersji", r"""
<p>Migracja jest operacją na danych produkcyjnych i nie da się jej cofnąć jednym poleceniem. Powrót z wersji 2 na wersję 1 to kolejna migracja, z własnym mapowaniem, i nie zawsze jest możliwy. Dlatego warto mieć stały plan:</p>
<ol>
<li><strong>Porównaj modele.</strong> Wypisz elementy, które zniknęły, zmieniły identyfikator albo dostały nowe zdarzenia brzegowe. Porównanie wersji z sekcji Playground na tej stronie pokazuje to na diagramie.</li>
<li><strong>Policz instancje według miejsca.</strong> Zapytanie o aktywne zadania i joby starej wersji pokaże, ile instancji stoi w którym elemencie. Elementy bez instancji nie potrzebują mapowania.</li>
<li><strong>Napisz dokument migracji.</strong> Przejrzyj go razem z modelem i dodaj test, który migruje instancję w każdym ważnym miejscu, jak w module 15.</li>
<li><strong>Wdróż nową wersję i zwaliduj.</strong> Walidacja wszystkich instancji starej wersji na produkcji nic nie zmienia, a pokazuje przypadki, których test nie przewidział.</li>
<li><strong>Migruj partią i sprawdź nieudane części.</strong> Dla pozostałych instancji popraw dokument albo zdecyduj, że dokończą na starej wersji.</li>
<li><strong>Zostaw stary kod do końca.</strong> Delegaty, beany i klasy używane przez starą wersję muszą istnieć, dopóki istnieje choć jedna jej instancja.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Ten sam pomysł, inne API</b></div><p>Camunda 7 ma migrację z planem migracji (<code>createMigrationPlan</code>, <code>mapEqualActivities</code>, <code>mapActivities</code>) i wykonaniem synchronicznym albo partią, również z walidacją przed wykonaniem. Pojęcia przenoszą się wprost. Różnią się szczegóły, na przykład to, które elementy i zdarzenia dają się migrować, więc plan z Camundy trzeba sprawdzić testem na Flowable, a nie przepisywać na ślepo.</p></aside>
"""),
],
quiz=[
("Co dzieje się z trwającymi instancjami po wdrożeniu nowej wersji procesu?", ["Przechodzą na nową wersję", "Kończą się na wersji, z którą wystartowały", "Są anulowane", "Zatrzymują się"], 1, "Na nową wersję przenosi je dopiero migracja."),
("Dlaczego migracja instancji czekającej na pack do wersji 2 bez mapowania się nie udała?", ["Bo zadanie było przejęte", "Bo w wersji 2 nie ma aktywności o identyfikatorze pack", "Bo wersja 2 ma timer", "Bo instancja miała zmienne"], 1, "Elementy o tym samym identyfikatorze silnik dopasowuje sam, pozostałe wymagają mapowania."),
("Co stało się z zadaniem po migracji z mapowaniem pack → packParcel?", ["Powstało nowe zadanie bez przypisania", "Zachowało identyfikator i osobę przypisaną, dostało nową nazwę", "Zostało zakończone", "Zostało na wersji 1"], 1, "Anna nadal widziała je na swojej liście."),
("Jak uruchomić migrację bez pisania kodu Java?", ["Nie da się", "Wysłać dokument migracji JSON do endpointu migrate w REST", "Zmienić wersję w tabeli", "Przez Actuator"], 1, "Ten sam dokument działa w kodzie i w REST."),
("Co znaczy status completed partii migracji?", ["Wszystkie instancje przeniesiono", "Praca jest skończona; trzeba sprawdzić listę nieudanych części", "Partia się nie udała", "Partia czeka na wykonawcę"], 1, "W teście completed oznaczał 2 udane i 2 nieudane części."),
("Dlaczego zwykła migracja sprawy nie utworzyła nowego zadania z wersji 2?", ["To błąd", "Silnik nie zgaduje, czy trwająca sprawa powinna dostać nowy element; trzeba to wskazać mapowaniem", "Bo zadanie miało kryterium wejścia", "Bo sprawy nie da się migrować"], 1, "Pomogło addActivatePlanItemDefinitionMapping albo enableAutomaticPlanItemInstanceCreation."),
("Czego nie wolno usunąć z aplikacji po wdrożeniu nowej wersji?", ["Starego pliku BPMN z repozytorium", "Kodu używanego przez starą wersję, dopóki istnieją jej instancje", "Historii", "Testów"], 1, "Usunięty delegat wysadzi stare instancje przy pierwszym wywołaniu."),
],
)
