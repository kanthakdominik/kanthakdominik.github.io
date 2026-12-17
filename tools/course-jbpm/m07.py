import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm07_code.py'))
code = C['code']

M = dict(
n=7, t="Zadania użytkownika", short="Zadania użytkownika", track="Modelowanie i wykonanie",
intro="Zadania użytkownika w Apache KIE 10 mają własny podsystem: osobne API pod /usertasks, cykl życia z przejściami, komentarze, załączniki i osobny magazyn danych. W tym module budujemy proces wniosku urlopowego z zadaniem dla grupy kierowników i zadaniem dla dwóch osób z kadr. Sprawdzamy, kto widzi zadanie, a kto może je wykonać, jak działają przejścia, co się dzieje przy pominięciu zadania i co zostaje z zadań po restarcie usługi.",
lessons=[
("Dwa API do jednego zadania", r"""
<p>Proces <code>leave</code> ma dwa zadania użytkownika. Kierownik zatwierdza wniosek, a potem jedna z dwóch osób z kadr wpisuje go do systemu. Uprawnienia i opis zadania ustawia się jako wejścia zadania o zarezerwowanych nazwach:</p>
""" + code('xml', C['TASK_XML']) + r"""
<p>Po zbudowaniu usługa ma dwa zestawy ścieżek do pracy z zadaniami. Jeden generuje się dla każdego procesu osobno, drugi jest wspólny dla wszystkich procesów w usłudze:</p>
""" + code('text', C['APIS']) + r"""
<table>
<thead><tr><th></th><th>API procesu <code>/leave/{id}/...</code></th><th>API zadań <code>/usertasks/instance</code></th></tr></thead>
<tbody>
<tr><td>Zakres</td><td>Zadania jednej instancji jednego procesu</td><td>Wszystkie zadania w usłudze, filtrowane po użytkowniku i grupie</td></tr>
<tr><td>Identyfikator</td><td>Id work itemu w silniku procesów</td><td>Id zadania w podsystemie zadań</td></tr>
<tr><td>Typ danych</td><td>Wygenerowane klasy wejść i wyjść, schemat JSON per zadanie</td><td>Mapy <code>inputs</code> i <code>outputs</code></td></tr>
<tr><td>Do czego</td><td>Kod, który zna proces i jego model</td><td>Lista zadań, skrzynka odbiorcza, konsola</td></tr>
</tbody>
</table>
<p>Najważniejsza różnica to identyfikatory. To samo zadanie ma w obu API inne id, a łączy je pole <code>externalReferenceId</code>:</p>
""" + code('text', C['TWO_IDS']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Id z jednego API nie działa w drugim</b></div><p>Id z <code>/leave/{id}/tasks</code> wysłane do <code>/usertasks/instance</code> daje 404, a nie błąd o złym typie identyfikatora. Jeśli aplikacja łączy oba API, niech przechowuje id zadania i id work itemu osobno albo przechodzi między nimi przez <code>externalReferenceId</code>.</p></aside>
<p>W tym module pracujemy głównie z API zadań, bo to na nim opiera się lista zadań dla ludzi. API procesu wróci w ostatniej lekcji, gdzie okaże się ratunkiem.</p>
"""),
("Kto widzi zadanie, a kto może je wykonać", r"""
<p>Zadanie kierownika jest przypisane do grupy <code>managers</code>, z wyłączeniem osoby, która złożyła wniosek. Lista zadań przyjmuje użytkownika i grupy w parametrach zapytania:</p>
""" + code('text', C['LIST']) + r"""
<p>Mark z grupą <code>managers</code> widzi zadanie w stanie <code>Ready</code>, a bez grupy nie widzi nic. Ciekawiej robi się na granicach uprawnień:</p>
""" + code('text', C['WHO']) + r"""
<table>
<thead><tr><th>Wejście zadania</th><th>Pole w API</th><th>Co sprawdziliśmy</th></tr></thead>
<tbody>
<tr><td><code>GroupId</code></td><td><code>potentialGroups</code></td><td>Każdy członek grupy widzi zadanie i może je przejąć</td></tr>
<tr><td><code>ActorId</code> z jedną osobą</td><td><code>potentialUsers</code>, <code>actualOwner</code></td><td>Zadanie od razu ma stan <code>Reserved</code> i właściciela (moduł 4)</td></tr>
<tr><td><code>ActorId</code> „hr1,hr2”</td><td><code>potentialUsers</code></td><td>Stan <code>Ready</code>, każda z dwóch osób może przejąć</td></tr>
<tr><td><code>ExcludedOwnerId</code></td><td><code>excludedUsers</code></td><td>Anna widzi zadanie na liście, ale każde przejście kończy się 403</td></tr>
<tr><td><code>BusinessAdministratorId</code></td><td><code>adminUsers</code></td><td>Administrator działa tylko w zadaniach, w których jest wpisany</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Użytkownik w parametrze to nie uwierzytelnienie</b></div><p>Bez zabezpieczeń usługa wierzy temu, co przyjdzie w <code>?user=</code> i <code>?group=</code>. Każdy może wpisać tam dowolne imię i grupę, a pojedyncze zadanie da się odczytać nawet jako osoba spoza grupy. To wygodne przy nauce, ale na produkcji tożsamość musi pochodzić z tokenu. Jak to ustawić, pokazujemy w module 19.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Kandydaci, ale bez wykluczeń</b></div><p><code>GroupId</code> i <code>ActorId</code> odpowiadają grupom i użytkownikom kandydującym w Camundzie i Flowable, a pojedynczy <code>ActorId</code> to przypisanie (assignee). Wykluczeń w Camundzie nie ma w modelu: zasadę „wnioskodawca nie zatwierdza własnego wniosku” trzeba tam zakodować w liście zadań albo w logice procesu.</p></aside>
"""),
("Cykl życia i przejścia", r"""
<p>Zadanie w Apache KIE przechodzi między stanami przez nazwane przejścia. Domyślny cykl życia, oznaczony w metadanych jako <code>"Lifecycle":"kogito"</code>, ma stany <code>Ready</code>, <code>Reserved</code>, <code>Completed</code>, <code>Obsolete</code> i <code>Error</code>. Zapytanie <code>GET .../transition</code> zwraca przejścia dozwolone teraz dla danego użytkownika:</p>
""" + code('text', C['TRANSITIONS']) + r"""
<ol>
<li><strong>Najpierw <code>claim</code>, potem <code>complete</code>.</strong> Zadania w stanie <code>Ready</code> nie da się zakończyć. Silnik zgłasza wtedy nieprawidłowe przejście, a usługa odpowiada kodem 500, nie 400 ani 409.</li>
<li><strong>Przejęte zadanie należy do jednej osoby.</strong> Lucy z tej samej grupy dalej widzi je na liście, ale nie może go zakończyć ani przejąć.</li>
<li><strong><code>release</code> oddaje zadanie grupie.</strong> Stan wraca do <code>Ready</code>, a właściciel znika.</li>
<li><strong><code>reassign</code> uruchamia przydział od nowa.</strong> Zadanie wraca do <code>Ready</code> i silnik ponownie stosuje strategię przydziału z modelu. Nie zmienia ono listy osób; tę ustawia model i reguły czasowe, o których mówimy w module 8.</li>
</ol>
<p>Przejścia <code>skip</code> i <code>fail</code> kończą zadanie bez wyniku. Sprawdziliśmy, jak reaguje na nie proces:</p>
""" + code('text', C['SKIP']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b><code>Skippable</code> nie blokuje pominięcia, a proces idzie dalej</b></div><p>Zadanie kierownika nie miało wejścia <code>Skippable</code>, a mimo to <code>skip</code> był na liście dozwolonych przejść i zadziałał. Po <code>skip</code> i po <code>fail</code> proces nie zatrzymał się w błędzie, tylko poszedł dalej z pustym wynikiem i przepływem domyślnym doszedł do odrzucenia. Jeśli pominięcie zadania ma mieć znaczenie biznesowe, bramka za zadaniem musi jawnie obsłużyć brak wyniku.</p></aside>
<p>Cykl życia można zastąpić własnym. Przykład <code>process-usertasks-custom-lifecycle-quarkus</code> z repozytorium przykładów Apache KIE dodaje stan <code>Started</code> przez klasę implementującą <code>UserTaskLifeCycle</code>, oznaczoną <code>@Singleton</code>. Warto to rozważyć dopiero wtedy, gdy proces biznesowy naprawdę potrzebuje innych stanów, bo własny cykl trzeba utrzymywać przy każdej aktualizacji.</p>
"""),
("Dane zadania: wyniki, komentarze, załączniki", r"""
<p>Zadanie ma własne dane, oddzielone od zmiennych procesu. Wejścia zostają zapisane w chwili aktywacji, a wyniki można zapisywać na bieżąco, zanim zadanie się zakończy:</p>
""" + code('text', C['DATA']) + r"""
<ol>
<li><strong><code>PUT .../outputs</code> to szkic.</strong> Wyniki zostały zapisane w zadaniu, ale zmienne procesu jeszcze się nie zmieniły. To dobre miejsce na formularz z przyciskiem „Zapisz”, który nie kończy pracy.</li>
<li><strong>Zakończenie zabiera zapisane wyniki.</strong> <code>complete</code> z pustym <code>data</code> przeniósł do procesu to, co było w szkicu. Dane w <code>data</code> zostałyby do niego dołożone.</li>
<li><strong>Komentarz zapamiętuje autora i czas.</strong> Pole <code>updatedBy</code> pochodzi z parametru <code>user</code>, więc bez uwierzytelnienia nie jest dowodem, kto pisał.</li>
</ol>
<p>Załącznik nie jest przesyłanym plikiem. Zadanie przechowuje adres i nazwę, a sam plik musi leżeć gdzie indziej:</p>
""" + code('text', C['ATTACH']) + r"""
<p>Opis zadania na liście warto zbudować z danych wniosku. Pierwsza próba z tekstem i dwoma wyrażeniami dała zaskakujący wynik:</p>
""" + code('text', C['DESC']) + r"""
<p>Generator potraktował całą wartość jak odwołanie do pierwszej zmiennej i tekst zniknął. Gdy zmienna w <code>#{...}</code> była pusta, opisem zadania stała się sama nazwa zmiennej. Działa natomiast przygotowanie tekstu wcześniej, w zadaniu skryptowym:</p>
""" + code('xml', C['DESC_FIX']) + r"""
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Wejścia zadania z wyrażeniem: jedna zmienna, bez tekstu dookoła</b></div><p>W wejściach zadania użytkownika <code>#{zmienna}</code> działa jako odwołanie do całej zmiennej, nie jako szablon tekstu. Wszystko, co wymaga sklejenia lub obliczenia, przygotuj w zmiennej przed zadaniem.</p></aside>
"""),
("Zadania po restarcie usługi", r"""
<p>Bez żadnego dodatku trwałości wszystko żyje w pamięci, więc restart czyści zarówno instancje, jak i zadania. Ciekawszy jest stan pośredni, w którym dodano tylko trwałość procesów <code>kie-addons-quarkus-persistence-jdbc</code>:</p>
""" + code('text', C['RESTART_NO']) + r"""
<p>Instancje wróciły z bazy, ale lista zadań jest pusta. Podsystem zadań ma osobny magazyn, domyślnie w pamięci. Ratunkiem okazało się API procesu z pierwszej lekcji: work item wciąż istnieje w zapisanym stanie instancji, więc da się go zobaczyć i zakończyć. Dla ludzi korzystających z listy zadań takie zadanie jednak zniknęło.</p>
<p>Brakującym elementem jest dodatek przechowujący zadania w bazie przez JPA:</p>
""" + code('xml', C['STORAGE_POM']) + r"""
""" + code('properties', C['STORAGE_PROPS']) + r"""
""" + code('text', C['STORAGE_RUN']) + r"""
<table>
<thead><tr><th>Konfiguracja</th><th>Instancje po restarcie</th><th>Zadania w <code>/usertasks</code></th><th>Start</th></tr></thead>
<tbody>
<tr><td>Bez trwałości</td><td>Znikają</td><td>Znikają</td><td>1,1 s</td></tr>
<tr><td>Tylko <code>persistence-jdbc</code></td><td>Wracają</td><td>Znikają, zostaje API procesu</td><td>1,7 s</td></tr>
<tr><td><code>persistence-jdbc</code> + <code>usertask-storage-jpa</code></td><td>Wracają</td><td>Wracają z właścicielem, wynikami i komentarzami</td><td>3,1 s</td></tr>
</tbody>
</table>
<p>Dodatek wciąga Hibernate ORM i dokłada sześć migracji Flyway z szesnastoma tabelami <code>jbpm_user_tasks*</code>. Zakończone zadanie jest z nich usuwane, więc magazyn zadań trzyma tylko pracę do zrobienia. Historię zadań, czyli kto i kiedy co zrobił, zbiera Data Index, który omawiamy w module 14.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Gotowej skrzynki zadań w 10.2 nie ma</b></div><p>Obraz konsoli zadań <code>apache/incubator-kie-kogito-task-console</code> ma tag 10.0.0, ale nie 10.2.0, a Management Console z modułu 15 służy administratorom, nie osobom wykonującym zadania. W praktyce lista zadań dla ludzi to własny interfejs zbudowany na <code>/usertasks/instance</code>, z tożsamością z tokenu.</p></aside>
"""),
],
quiz=[
("Czym różni się id zadania z /leave/{id}/tasks od id z /usertasks/instance?", ["Niczym", "Pierwsze to id work itemu, drugie id zadania; łączy je externalReferenceId", "Pierwsze jest krótsze", "Drugie zmienia się po każdym przejściu"], 1, "Id work itemu wysłane do API zadań dało 404."),
("Co zobaczyła Anna, wykluczona z zadania przez ExcludedOwnerId?", ["Nic", "Zadanie na liście, ale 403 przy próbie przejęcia", "Mogła je zakończyć", "Błąd 500 przy liście"], 1, "Wykluczenie blokuje działania, nie widoczność na liście."),
("Co się stało przy complete na zadaniu w stanie Ready?", ["Zadanie się zakończyło", "500 z komunikatem o nieprawidłowym przejściu", "Zadanie zostało przejęte i zakończone", "409 Conflict"], 1, "Najpierw trzeba wykonać claim."),
("Jak zachował się proces po skip na zadaniu bez wejścia Skippable?", ["Skip został odrzucony", "Proces poszedł dalej z pustym wynikiem", "Instancja przeszła w stan błędu", "Zadanie wróciło do Ready"], 1, "Przepływ domyślny doprowadził do odrzucenia."),
("Co robi PUT /usertasks/instance/{id}/outputs?", ["Kończy zadanie", "Zapisuje wyniki w zadaniu bez zmiany zmiennych procesu", "Zmienia wejścia", "Przypisuje zadanie"], 1, "Wyniki trafiają do procesu dopiero przy complete."),
("Co dał opis zadania \"Leave for #{employee}: #{days} days\"?", ["Pełne zdanie z wartościami", "Samą wartość zmiennej employee", "Błąd builda", "Pusty opis"], 1, "Tekst trzeba przygotować w zmiennej przed zadaniem."),
("Co jest potrzebne, żeby zadania w /usertasks przetrwały restart?", ["Tylko persistence-jdbc", "jbpm-addons-quarkus-usertask-storage-jpa obok trwałości procesów", "Data Index", "Nic, zadania są zawsze w bazie"], 1, "Sama trwałość procesów zostawia zadania w pamięci."),
],
)
