import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm07_code.py'))
code = C['code']

M = dict(
n=7, t="Zadania użytkownika", short="Zadania użytkownika", track="BPMN w Flowable",
intro="Cykl życia zadania i TaskService, przypisanie i kandydaci z grupami IDM, delegowanie i podzadania, formularze bez silnika Form oraz zapytania o zadania. Wszystkie odpowiedzi silnika pokazane w lekcjach pochodzą z testów na Flowable 8.0.0 i z obrazu flowable-rest.",
lessons=[
("Cykl życia zadania", r"""
<p>Zadanie użytkownika to miejsce, w którym proces czeka na człowieka. Silnik tworzy wtedy wiersz w tabeli <code>ACT_RU_TASK</code>, zapisuje stan instancji w bazie i kończy transakcję. Nic się nie dzieje, dopóki aplikacja nie wywoła jednej z metod <code>TaskService</code>. Dlatego zadanie użytkownika jest zawsze punktem zapisu: wszystko, co działo się w procesie przed nim, jest już trwale w bazie.</p>
<p>Za chwilę użyjemy prostego procesu zamówienia. Pierwsze zadanie zatwierdza ktoś z grupy kierowników albo Ewa, a drugie, wysyłkę, dostaje automatycznie osoba, która uruchomiła proces:</p>
""" + code('xml', C['APPROVE_XML']) + r"""
<p>Zadanie przechodzi przez kilka stanów. Nie ma w bazie jednej kolumny „status”, a stan wynika z tego, co jest wpisane w polach <code>ASSIGNEE_</code>, <code>OWNER_</code> i <code>DELEGATION_</code> oraz w tabeli powiązań <code>ACT_RU_IDENTITYLINK</code>:</p>
<table>
<thead><tr><th>Stan</th><th>Jak go rozpoznać</th><th>Co go zmienia</th></tr></thead>
<tbody>
<tr><td>Czeka na kandydatów</td><td>Brak <code>assignee</code>, są powiązania typu <code>candidate</code></td><td><code>claim</code> albo <code>setAssignee</code></td></tr>
<tr><td>Przypisane</td><td><code>assignee</code> ustawiony</td><td><code>unclaim</code>, <code>delegateTask</code>, <code>complete</code></td></tr>
<tr><td>Delegowane</td><td><code>delegationState = PENDING</code>, <code>owner</code> to osoba delegująca</td><td><code>resolveTask</code></td></tr>
<tr><td>Rozwiązane</td><td><code>delegationState = RESOLVED</code>, zadanie wróciło do właściciela</td><td><code>complete</code></td></tr>
<tr><td>Zakończone</td><td>Wiersz znika z <code>ACT_RU_TASK</code>, zostaje w <code>ACT_HI_TASKINST</code></td><td>Koniec cyklu</td></tr>
</tbody>
</table>
<p>Najczęstsza ścieżka w aplikacji wygląda tak:</p>
""" + code('java', C['LIFECYCLE']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Prawie to samo API</b></div><p>Metody <code>claim</code>, <code>unclaim</code>, <code>delegateTask</code>, <code>resolveTask</code> i <code>complete</code> mają w Camunda 7 te same nazwy i znaczenie, bo obie biblioteki wyrosły z Activiti. Różnią się pakiety (<code>org.flowable.task.api.Task</code>) i kilka metod zapytań, o których mowa w lekcji 5.</p></aside>
"""),
("Przypisanie, kandydaci i grupy", r"""
<p>Model może od razu wskazać osobę, która ma wykonać zadanie, albo opisać, kto może je wziąć. Flowable ma na to trzy atrybuty i wszystkie przyjmują wyrażenia:</p>
<ol>
<li><strong><code>flowable:assignee</code></strong> wskazuje jedną osobę. W naszym procesie wysyłka trafia do <code>${initiator}</code>, czyli do osoby, która uruchomiła proces.</li>
<li><strong><code>flowable:candidateUsers</code></strong> to lista osób, z których każda może wziąć zadanie.</li>
<li><strong><code>flowable:candidateGroups</code></strong> to lista grup. Zadanie widzi każdy członek grupy.</li>
</ol>
<p>Zmienna <code>initiator</code> nie pojawia się sama. Zdarzenie startowe musi mieć atrybut <code>flowable:initiator="initiator"</code>, a kod startujący proces musi ustawić zalogowanego użytkownika. W aplikacji ze Spring Security robi się to zwykle w filtrze albo aspekcie, a w teście wystarczy:</p>
""" + code('java', C['INITIATOR']) + r"""
<p>W teście zadanie wysyłki dostało <code>assignee=tom</code>, a zmienna <code>initiator</code> miała wartość <code>tom</code>.</p>
<h4>Skąd silnik wie, kto jest w grupie</h4>
<p>Starter Spring Boot uruchamia razem z silnikiem procesów silnik IDM, który trzyma użytkowników, grupy i członkostwa w tabelach <code>ACT_ID_*</code>. Dostęp do niego daje <code>IdentityService</code>:</p>
""" + code('java', C['IDM']) + r"""
<p>To zapytanie zwróciło w teście zadanie zatwierdzenia, chociaż Anna nie jest wymieniona w <code>candidateUsers</code>. Silnik sam sprawdził w IDM, że należy do grupy <code>managers</code>. Jeśli użytkownicy i grupy żyją gdzie indziej, na przykład w LDAP albo Keycloaku, nie trzeba ich kopiować do IDM. Wystarczy przekazać grupy wprost przez <code>taskCandidateGroupIn(List.of(...))</code> albo podmienić IDM na własną implementację, co pokazuje moduł 14.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Silnik nie sprawdza uprawnień</b></div><p>Kandydaci służą do wyszukiwania zadań, a nie do kontroli dostępu. W teście <code>claim</code> na użytkownika <code>zed</code>, który nie był kandydatem i nie istniał w IDM, zakończył się sukcesem. Tak samo <code>complete</code> zadziałało dla zadania przypisanego do kogoś innego. Sprawdzenie, czy zalogowana osoba może wziąć albo zakończyć zadanie, musi zrobić aplikacja przed wywołaniem <code>TaskService</code>.</p></aside>
<h4>Gdy dwie osoby klikną naraz</h4>
<p><code>claim</code> odrzuca zadanie, które ma już przypisaną osobę. Metoda <code>setAssignee</code> nie ma tej ochrony i po prostu nadpisuje wartość, więc nadaje się do przekazania zadania przez kierownika, ale nie do przycisku „Biorę”:</p>
""" + code('java', C['ALREADY']) + r"""
<p>Serwer REST zamienia ten wyjątek na odpowiedź <code>409</code> z treścią <code>Task was already claimed</code>, co sprawdziłem na obrazie <code>flowable-rest:8.0.0</code>. Interfejs użytkownika powinien wtedy odświeżyć listę i pokazać, że zadanie zabrał już ktoś inny.</p>
"""),
("Delegowanie, przekazanie i podzadania", r"""
<p>Flowable rozróżnia dwa sposoby oddania zadania innej osobie i warto je dobrze rozumieć, bo prowadzą do innego zakończenia:</p>
<table>
<thead><tr><th></th><th>Przekazanie (<code>setAssignee</code>)</th><th>Delegowanie (<code>delegateTask</code>)</th></tr></thead>
<tbody>
<tr><td>Kto ma zadanie po zmianie</td><td>Nowa osoba</td><td>Nowa osoba, ale właścicielem zostaje pierwsza</td></tr>
<tr><td>Kto je kończy</td><td>Nowa osoba, przez <code>complete</code></td><td>Pomocnik oddaje je przez <code>resolveTask</code>, a kończy właściciel</td></tr>
<tr><td>Typowe użycie</td><td>Zmiana odpowiedzialności, zastępstwo na urlopie</td><td>Prośba o sprawdzenie albo uzupełnienie danych</td></tr>
</tbody>
</table>
<p>Tak wyglądało delegowanie w teście, z wartościami odczytanymi po każdym kroku:</p>
""" + code('java', C['DELEGATE']) + r"""
<p>Wywołanie <code>complete</code> na delegowanym zadaniu kończy się wyjątkiem, więc nie da się przypadkiem pominąć właściciela. Zmienne przekazane w <code>resolveTask</code> trafiają do procesu tak samo jak przy zakończeniu: zmienna <code>comment</code> z przykładu była po wszystkim widoczna wśród zmiennych instancji.</p>
<h4>Podzadania</h4>
<p>Czasem jedna osoba chce rozbić swoje zadanie na kilka kroków albo poprosić kogoś o drobną rzecz, której nie ma w modelu. Służą do tego podzadania, czyli zwykłe zadania utworzone w kodzie z ustawionym zadaniem nadrzędnym:</p>
""" + code('java', C['SUBTASK']) + r"""
<p>Podzadanie nie należy do instancji procesu: ma puste <code>processInstanceId</code>, więc nie pojawia się w zapytaniu o zadania instancji. Silnik nie czeka też na podzadania. W teście zadanie nadrzędne zakończyło się mimo otwartego podzadania, a podzadanie zostało zakończone razem z nim, bez żadnego powodu w historii. Jeśli podzadania mają blokować zakończenie, aplikacja musi sama sprawdzić <code>getSubTasks</code> przed wywołaniem <code>complete</code>.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Komentarze i załączniki</b></div><p><code>TaskService</code> ma też <code>addComment</code> i <code>createAttachment</code>. Komentarze trafiają do <code>ACT_HI_COMMENT</code> i zostają po zakończeniu procesu, więc są dobrym miejscem na uzasadnienie decyzji, które audytor będzie chciał zobaczyć po latach.</p></aside>
"""),
("Formularze bez silnika Form", r"""
<p>Flowable 7.0 usunął z wersji open source silnik formularzy i aplikację Task, w której te formularze się wyświetlały. Formularze w Flowable 8.0 open source rysuje więc zawsze Twoja aplikacja. Model może jej tylko powiedzieć, który formularz pokazać i jakich pól się spodziewać. Są na to dwa mechanizmy.</p>
<h4>Klucz formularza</h4>
<p>Atrybut <code>flowable:formKey</code> to zwykły napis, który silnik przepisuje do zadania. Aplikacja odczytuje go z <code>task.getFormKey()</code> albo z pola <code>formKey</code> w odpowiedzi REST i na jego podstawie wybiera ekran. Klucz może też mieć zdarzenie startowe, a odczytuje się go przez <code>formService.getStartFormKey(definitionId)</code>. To najprostsze i najczęściej stosowane rozwiązanie: model nie wie nic o polach, a cała walidacja żyje w aplikacji.</p>
<h4>Właściwości formularza</h4>
<p>Starszy mechanizm z czasów Activiti wciąż działa. Pola opisuje się w modelu, a silnik potrafi je zwrócić i sprawdzić przy wysłaniu:</p>
""" + code('xml', C['FORMPROP']) + code('java', C['FORMAPI']) + r"""
<p>Wbudowane typy to <code>string</code>, <code>long</code>, <code>double</code>, <code>boolean</code>, <code>date</code> i <code>enum</code>. Silnik sprawdza tylko, czy wymagane pole jest wypełnione i czy wartość pasuje do typu. Reguły typu „kwota większa niż zero” albo „data w przyszłości” i tak trzeba napisać w aplikacji.</p>
<table>
<thead><tr><th></th><th><code>formKey</code></th><th><code>formProperty</code></th></tr></thead>
<tbody>
<tr><td>Gdzie są pola</td><td>W aplikacji</td><td>W modelu BPMN</td></tr>
<tr><td>Walidacja</td><td>Cała w aplikacji</td><td>Wymagalność i typ w silniku, reszta w aplikacji</td></tr>
<tr><td>Zmiana formularza</td><td>Wdrożenie aplikacji</td><td>Nowa wersja procesu</td></tr>
<tr><td>Kiedy wybrać</td><td>Prawie zawsze</td><td>Proste formularze generowane automatycznie z modelu</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Ten sam podział</b></div><p>Camunda 7 ma zarówno <code>camunda:formKey</code>, jak i pola formularza w modelu. Formularze w Tasklist i Camunda Forms nie mają odpowiednika w Flowable open source. Gotowy edytor i silnik formularzy daje dopiero komercyjne Flowable Forms (moduł 19).</p></aside>
"""),
("Zapytania o zadania", r"""
<p>Lista zadań to najczęściej odwiedzany ekran każdej aplikacji procesowej i zwykle też pierwsze miejsce, które zwalnia przy rosnącej bazie. <code>TaskQuery</code> buduje zapytanie SQL z kolejnych warunków, a jego wynik pobiera się przez <code>list</code>, <code>listPage</code>, <code>singleResult</code> albo <code>count</code>.</p>
""" + code('java', C['QUERY']) + r"""
<p>Kilka warunków przydaje się szczególnie często:</p>
<table>
<thead><tr><th>Metoda</th><th>Co znajduje</th></tr></thead>
<tbody>
<tr><td><code>taskAssignee</code></td><td>Zadania przypisane do osoby</td></tr>
<tr><td><code>taskCandidateUser</code></td><td>Zadania, które osoba może wziąć, także przez swoje grupy w IDM; pomija zadania już przypisane</td></tr>
<tr><td><code>taskCandidateGroupIn</code></td><td>Zadania dla podanych grup, gdy grupy pochodzą spoza IDM</td></tr>
<tr><td><code>taskCandidateOrAssigned</code></td><td>Skrzynka „moje i do wzięcia” w jednym zapytaniu</td></tr>
<tr><td><code>taskInvolvedUser</code></td><td>Zadania, z którymi osoba ma jakiekolwiek powiązanie w <code>ACT_RU_IDENTITYLINK</code></td></tr>
<tr><td><code>processVariableValueEquals</code></td><td>Zadania z instancji, w których zmienna ma podaną wartość</td></tr>
<tr><td><code>includeProcessVariables</code></td><td>Dołącza zmienne procesu do wyniku, bez osobnego zapytania na każde zadanie</td></tr>
</tbody>
</table>
<p>Warunki łączy się domyślnie przez „i”. Gdy potrzebne jest „lub”, grupę warunków otacza się wywołaniami <code>or()</code> i <code>endOr()</code>:</p>
""" + code('java', C['ORQUERY']) + r"""
<p>Zadania zakończone szuka się w historii, w <code>HistoricTaskInstanceQuery</code>. Historia pamięta, kto miał zadanie, kto był właścicielem i kiedy nastąpiło przejęcie:</p>
""" + code('java', C['HISTQUERY']) + r"""
<p>Te same zapytania są dostępne przez REST, jako parametry adresu <code>/runtime/tasks</code>. Akcje na zadaniu wysyła się metodą POST z nazwą akcji w treści:</p>
""" + code('bash', C['RESTQUERY']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>includeProcessVariables na dużej liście</b></div><p>Dołączanie zmiennych zmienia zapytanie w złączenie z tabelą zmiennych, a stronicowanie działa wtedy na wierszach złączenia. Dla list z dziesiątkami zadań to nie problem, ale skrzynki z tysiącami zadań lepiej pokazywać bez zmiennych i doczytywać szczegóły dopiero po otwarciu zadania. Do sortowania i filtrowania dobrze służą też pola samego zadania: kategoria, priorytet i termin.</p></aside>
"""),
("Termin, priorytet i zmienne zadania", r"""
<p>Zadanie ma kilka pól, które nie zmieniają przebiegu procesu, ale bardzo pomagają ludziom, którzy z nim pracują. Wszystkie można ustawić w modelu, także wyrażeniem, i zmienić później w kodzie przez <code>saveTask</code>:</p>
<table>
<thead><tr><th>Atrybut</th><th>Przykład</th><th>Wynik w teście</th></tr></thead>
<tbody>
<tr><td><code>name</code></td><td><code>Approve order ${orderId}</code></td><td>Approve order ORD-7</td></tr>
<tr><td><code>flowable:dueDate</code></td><td><code>P2D</code> albo data ISO 8601, albo zmienna typu data</td><td>Termin dwa dni po utworzeniu</td></tr>
<tr><td><code>flowable:priority</code></td><td><code>70</code></td><td>70 (domyślnie 50)</td></tr>
<tr><td><code>flowable:category</code></td><td><code>orders</code></td><td>orders</td></tr>
</tbody>
</table>
<p>Nazwa z wyrażeniem jest liczona raz, przy utworzeniu zadania. Jeśli zmienna <code>orderId</code> zmieni się później, nazwa zadania zostanie stara.</p>
<h4>Zmienne zadania i zmienne procesu</h4>
<p>Zmienne przekazane do <code>complete</code> trafiają domyślnie do instancji procesu i są widoczne dla wszystkich kolejnych kroków. Czasem jednak formularz zbiera dane robocze, które nie powinny zostać w procesie. Wtedy pomaga zakres lokalny zadania:</p>
""" + code('java', C['LOCALVARS']) + r"""
<p>Zmienna zapisana przez <code>setVariableLocal</code> na zadaniu i zmienne przekazane do <code>complete</code> z trzecim argumentem <code>true</code> nie trafiły do procesu. Żyły tylko do końca zadania, a potem zostały w historii przypisane do tego zadania.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Termin to nie przypomnienie</b></div><p>Pole <code>dueDate</code> jest tylko informacją do sortowania i wyświetlenia. Silnik nie zrobi nic, gdy termin minie. Jeśli po dwóch dniach ma pójść przypomnienie albo zadanie ma przejść do kierownika, potrzebne jest zdarzenie graniczne z timerem, które pokazuje moduł 8. Dobrą praktyką jest ustawianie terminu i timera z tej samej zmiennej, żeby nie rozjechały się przy zmianach.</p></aside>
"""),
],
quiz=[
("Gdzie trafia zadanie użytkownika, gdy silnik do niego dojdzie?", ["Do kolejki w pamięci", "Do tabeli ACT_RU_TASK, a transakcja się kończy", "Do pliku dziennika", "Do Event Registry"], 1, "Zadanie użytkownika jest punktem zapisu: silnik zapisuje stan i kończy transakcję."),
("Co zwróciło w teście taskCandidateUser(\"anna\"), gdy Anna była tylko w grupie managers?", ["Nic, bo Anna nie była w candidateUsers", "Zadanie zatwierdzenia, bo silnik sprawdził jej grupy w IDM", "Wyjątek", "Wszystkie zadania w bazie"], 1, "Zapytanie dołącza grupy użytkownika z IDM."),
("Co się stanie, gdy wywołasz claim na zadaniu, które ma już przypisaną inną osobę?", ["Zadanie przejdzie na nową osobę", "FlowableTaskAlreadyClaimedException, a przez REST odpowiedź 409", "Nic, wywołanie zostanie zignorowane", "Zadanie zostanie zduplikowane"], 1, "claim chroni przed jednoczesnym wzięciem zadania; setAssignee tej ochrony nie ma."),
("Czy silnik sprawdza, czy osoba wywołująca claim jest kandydatem?", ["Tak, zawsze", "Tylko dla grup", "Nie, uprawnienia musi sprawdzić aplikacja", "Tylko w REST"], 2, "W teście claim na nieznanego użytkownika zed się udał."),
("Jak zakończyć zadanie delegowane przez delegateTask?", ["Pomocnik woła complete", "Pomocnik woła resolveTask, a potem właściciel complete", "Właściciel woła unclaim", "Zadanie kończy się samo"], 1, "complete na zadaniu w stanie PENDING kończy się wyjątkiem."),
("Co stało się z otwartym podzadaniem, gdy zakończono zadanie nadrzędne?", ["Zablokowało zakończenie", "Zostało zakończone razem z nim", "Przeszło do następnego zadania procesu", "Stało się osobną instancją procesu"], 1, "Silnik nie czeka na podzadania; jeśli mają blokować, sprawdza to aplikacja."),
("Co robi silnik, gdy minie termin ustawiony w flowable:dueDate?", ["Wysyła e-mail", "Przekazuje zadanie kierownikowi", "Nic, termin służy do sortowania i wyświetlenia", "Kończy zadanie"], 2, "Reakcję na upływ czasu modeluje się zdarzeniem granicznym z timerem."),
],
)
