import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm20_code.py'))
code = C['code']

M = dict(
n=20, t="jBPM a Camunda i Flowable", short="Porównanie", track="Produkcja i na koniec",
intro="Po dziewiętnastu modułach znasz Apache KIE od środka, więc można go uczciwie porównać z silnikami, które znasz z innych kursów. W tym module zestawiamy pojęcia jBPM z Camundą 7, Camundą 8 i Flowable, a potem sprawdzamy dwie migracje na działającym silniku: proces z jBPM 7 pobrany z oficjalnego repozytorium przykładów i proces narysowany w stylu Camunda Modelera. Obie wymagały poprawek, a niektóre błędy wyszły dopiero w czasie działania. Na koniec zbieramy, kiedy który silnik ma sens.",
lessons=[
("Mapa pojęć", r"""
<p>Wszystkie cztery silniki wykonują BPMN, ale te same rzeczy nazywają i rozwiązują inaczej. Tabela zestawia pojęcia, które w tym kursie sprawdziliśmy w Apache KIE, z ich odpowiednikami:</p>
<table>
<thead><tr><th>Pojęcie</th><th>Apache KIE 10.2</th><th>Camunda 7</th><th>Camunda 8</th><th>Flowable 8</th></tr></thead>
<tbody>
<tr><td>Wdrożenie modelu</td><td>Kompilacja razem z usługą</td><td>Deployment do silnika</td><td>Deployment do klastra Zeebe</td><td>Deployment do silnika</td></tr>
<tr><td>Wersje procesu</td><td>Jedna definicja na identyfikator w usłudze (moduł 16)</td><td>Wiele wersji obok siebie</td><td>Wiele wersji obok siebie</td><td>Wiele wersji obok siebie</td></tr>
<tr><td>Zmienne</td><td>Deklarowane, typowany model danych (moduł 4)</td><td>Dynamiczne</td><td>Dynamiczny dokument JSON</td><td>Dynamiczne</td></tr>
<tr><td>Wyrażenia</td><td>Java, MVEL</td><td>JUEL</td><td>FEEL</td><td>JUEL</td></tr>
<tr><td>Zadanie serwisowe</td><td>Bean CDI lub handler work itemu</td><td>JavaDelegate, external task</td><td>Job worker</td><td>JavaDelegate, external worker</td></tr>
<tr><td>REST API</td><td>Generowane z modelu dla każdego procesu</td><td>Stałe, ogólne</td><td>Stałe, ogólne</td><td>Stałe, ogólne</td></tr>
<tr><td>Historia</td><td>Data Index, osobno od stanu (moduł 14)</td><td>Tabele historii w tej samej bazie</td><td>Osobny magazyn danych do odczytu, zasilany eksporterem</td><td>Tabele historii w tej samej bazie</td></tr>
<tr><td>Konsola</td><td>Management Console (moduł 15)</td><td>Cockpit</td><td>Operate</td><td>Produkty komercyjne</td></tr>
<tr><td>Licencja</td><td>Apache 2.0</td><td>Community zakończona na 7.24, forki Apache 2.0</td><td>Licencja enterprise do produkcji</td><td>Apache 2.0, platforma komercyjna</td></tr>
</tbody>
</table>
<p>Dwie różnice z tabeli mają największy wpływ na codzienną pracę. Pierwsza to wersje: w Camundzie i Flowable nowa wersja procesu wchodzi obok starej, a stare instancje kończą się na starej definicji. W Apache KIE usługa ma jedną definicję o danym identyfikatorze, więc każda zmiana modelu dotyka też czekających instancji. Druga to zmienne: tam, gdzie inne silniki przyjmą dowolną nazwę zmiennej w czasie działania, Apache KIE wymaga jej deklaracji, bo z niej generuje klasę modelu i schemat REST.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Najbliżej jest Camunda 7 z silnikiem w aplikacji</b></div><p>Camunda 7 osadzona w Spring Boot też uruchamia silnik w procesie aplikacji i trzyma stan w relacyjnej bazie. Różnica polega na tym, że silnik Camundy wczytuje BPMN w czasie działania i interpretuje go, a Apache KIE tłumaczy BPMN na kod Javy podczas budowania. Stąd błędy kompilacji zamiast błędów wdrożenia i REST API, które zmienia się razem z modelem.</p></aside>
"""),
("Cztery kształty wdrożenia", r"""
<p>Porównanie architektur warto zacząć od pytania, gdzie fizycznie działa silnik i co trzeba utrzymywać obok niego:</p>
<table>
<thead><tr><th>Silnik</th><th>Gdzie działa silnik</th><th>Co utrzymujesz obok</th></tr></thead>
<tbody>
<tr><td>jBPM 7</td><td>KIE Server, do którego wdraża się paczki kjar jako kontenery</td><td>Business Central do modelowania i zarządzania, bazę danych</td></tr>
<tr><td>Apache KIE 10</td><td>W każdej usłudze z procesami</td><td>Bazę, opcjonalnie Data Index, Jobs Service i konsolę albo architekturę compact</td></tr>
<tr><td>Camunda 7, Flowable</td><td>W aplikacji jako biblioteka albo jako osobny serwer</td><td>Bazę danych, w której są też tabele historii</td></tr>
<tr><td>Camunda 8</td><td>W klastrze Zeebe z partycjami i replikacją</td><td>Operate, Tasklist, magazyn danych do odczytu, Identity</td></tr>
</tbody>
</table>
<p>Apache KIE jest więc bliżej Camundy 7 osadzonej w aplikacji niż swojego poprzednika. jBPM 7 przypominał raczej serwer procesów z centralną konsolą, a dzisiejszy jBPM rozkłada procesy po usługach, z których każda ma własną bazę albo wspólną z innymi. Wspólny widok na wszystkie usługi daje dopiero Data Index.</p>
<ol>
<li><strong>Skalowanie.</strong> W Apache KIE skalujesz usługę razem z silnikiem. W Camundzie 8 skalujesz klaster niezależnie od workerów.</li>
<li><strong>Izolacja.</strong> Błąd albo restart jednej usługi z procesami nie dotyka procesów w innych usługach. W serwerze procesów wszystko dzieli jeden silnik.</li>
<li><strong>Zmiany.</strong> Nowa wersja procesu w Apache KIE to nowy obraz usługi i jej wdrożenie, czyli zwykły cykl wydania aplikacji.</li>
</ol>
"""),
("Z jBPM 7 do Apache KIE", r"""
<p>Format BPMN jest wspólny, bo Apache KIE używa tych samych rozszerzeń <code>drools:</code> co jBPM 7. Żeby sprawdzić, ile to daje w praktyce, wzięliśmy proces <code>evaluation.bpmn2</code> z oficjalnego repozytorium <code>kiegroup/jbpm-playground</code>: samoocena pracownika, potem równoległe oceny kierownika projektu i działu kadr. Plik trafił bez zmian do projektu z modułu 17. Pierwsze budowanie się nie udało:</p>
""" + code('text', C['J7_COLLISION']) + r"""
<p>Wszystkie trzy zadania mają w modelu tę samą nazwę <code>PerformanceEvaluation</code>. W jBPM 7 nikomu to nie przeszkadzało, bo zadania obsługiwał ogólny REST KIE Servera. W Apache KIE nazwa zadania staje się częścią wygenerowanej ścieżki REST, więc trzy zadania dały trzy identyczne endpointy. Po zmianie nazw na <code>SelfEvaluation</code>, <code>PMEvaluation</code> i <code>HREvaluation</code> projekt się zbudował:</p>
""" + code('text', C['J7_RUN']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Zmienne, które wypełniał KIE Server</b></div><p>Pierwszy start skończył się błędem 500 „Unable to execute Assignment”. Model używa zmiennej <code>initiator</code> w treści powiadomień, a w jBPM 7 wypełniał ją KIE Server nazwą użytkownika, który uruchomił proces. W Apache KIE nikt jej nie ustawia, więc trzeba ją podać przy starcie albo ustawić w skrypcie. Takich niejawnych założeń nie wykryje kompilacja.</p></div>
<p>Przydziały z modelu zadziałały bez zmian: samoocena trafiła do pracownika z <code>#{employee}</code>, a oceny do grup <code>PM</code> i <code>HR</code>. Model ma też powiadomienia o niepodjętych zadaniach. HR czekało w stanie Ready ponad minutę i w logu nie pojawił się żaden ślad powiadomienia, więc tę część trzeba sprawdzić osobno przed migracją.</p>
<p>Największa zmiana dotyczy nie modelu, ale wszystkiego wokół niego. Klienci, którzy rozmawiali z KIE Serverem, muszą przejść na nowe adresy:</p>
""" + code('text', C['KIE_SERVER']) + r"""
<table>
<thead><tr><th>jBPM 7</th><th>Apache KIE 10</th></tr></thead>
<tbody>
<tr><td>Paczka kjar wdrażana do KIE Servera</td><td>Projekt Quarkus albo Spring Boot z BPMN w zasobach</td></tr>
<tr><td>Rejestracja handlerów w deskryptorze wdrożenia</td><td>Beany CDI albo konfiguracja handlerów w kodzie (moduł 5)</td></tr>
<tr><td>Business Central: modelowanie, formularze, zadania</td><td>Edytor BPMN, Management Console, własny frontend zadań</td></tr>
<tr><td>Zapytania i raporty z tabel jBPM</td><td>GraphQL Data Index (moduł 14)</td></tr>
<tr><td>Działające instancje w bazie jBPM 7</td><td>Bez narzędzia do przeniesienia: stare instancje dokańcza się na starym systemie</td></tr>
</tbody>
</table>
"""),
("Z Camundy 7 do Apache KIE", r"""
<p>Drugi eksperyment zaczyna się od procesu w takiej postaci, w jakiej zapisuje go Camunda Modeler: delegat Javy w <code>camunda:class</code>, przypisanie w <code>camunda:assignee</code>, formularz w <code>camunda:formKey</code> i warunek w JUEL. Pomijamy diagram, zostaje sama logika:</p>
""" + code('xml', C['C7_BPMN']) + r"""
<p>Kolejne budowania zatrzymywały się na kolejnych błędach. Każdy poprawialiśmy i budowaliśmy od nowa:</p>
""" + code('text', C['C7_ERRORS']) + r"""
<ol>
<li><strong>Kierunek bramki jest wymagany.</strong> Camunda Modeler nie zapisuje <code>gatewayDirection</code>, a parser Apache KIE go potrzebuje.</li>
<li><strong>Zdarzenie końcowe przyjmuje jedno przejście.</strong> Camunda pozwala zbiec dwa przepływy w zdarzeniu końcowym. Tu potrzebna jest bramka łącząca.</li>
<li><strong>Delegat Javy nie istnieje.</strong> Atrybuty <code>camunda:</code> są dla silnika obcym rozszerzeniem. Zadanie serwisowe trzeba opisać przez interfejs i operację jak w module 5.</li>
<li><strong>Zmienne trzeba zadeklarować.</strong> Bez <code>&lt;property&gt;</code> dla <code>amount</code> budowanie kończy się mało czytelnym <code>ClassNotFoundException: Double</code>.</li>
</ol>
<p>Piąte budowanie przeszło. Warunek w JUEL nie zatrzymał kompilacji, za to każdy start kończył się błędem:</p>
""" + code('text', C['C7_JUEL']) + r"""
<p>Po poprawkach model wygląda tak, a proces działa dla obu kwot:</p>
""" + code('xml', C['C7_FIXES']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Przypisanie z Camundy znika po cichu</b></div><p>Atrybut <code>camunda:assignee</code> nie dał ani błędu, ani ostrzeżenia. Zadanie powstało bez przydziału, nowe API zadań nie pokazało go nikomu, a stare API pokazało je każdemu, nawet użytkownikowi bob:</p></div>
""" + code('text', C['C7_ASSIGNEE']) + r"""
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Migracja to przepisanie integracji</b></div><p>Sam diagram da się przenieść w godzinę. Prawdziwa praca to delegaty, które trzeba zamienić na beany, wyrażenia JUEL przepisane na Javę, przydziały i formularze zapisane inaczej oraz klienci przepięci z REST Camundy na REST wygenerowany z modelu. Do przejścia z Camundy 7 na 8 Camunda dała Data Migrator dla działających instancji. Apache KIE nie ma narzędzia, które przeniosłoby instancje z innego silnika, więc stare instancje dokańcza się na starym systemie.</p></aside>
"""),
("Kiedy który silnik", r"""
<p>Żaden z tych silników nie jest najlepszy we wszystkim. Na podstawie tego, co sprawdziliśmy w tym kursie i w kursach Camundy, Flowable i Temporala, można ułożyć kilka reguł:</p>
<table>
<thead><tr><th>Sytuacja</th><th>Dobry wybór</th><th>Dlaczego</th></tr></thead>
<tbody>
<tr><td>Usługi Quarkus, procesy blisko kodu, decyzje DMN i reguły w tej samej aplikacji</td><td>Apache KIE</td><td>Proces, DMN i Drools w jednej usłudze, REST generowany z modelu, licencja Apache 2.0</td></tr>
<tr><td>Istniejący system na jBPM 7</td><td>Apache KIE albo IBM BAMOE</td><td>Ten sam format BPMN i te same rozszerzenia, choć wszystko wokół modelu trzeba przebudować</td></tr>
<tr><td>Duża skala, wiele zespołów, gotowe narzędzia operacyjne</td><td>Camunda 8</td><td>Klaster, Operate i Tasklist od razu, kosztem licencji enterprise w produkcji</td></tr>
<tr><td>Spring Boot, wiele wersji procesów obok siebie, CMMN</td><td>Flowable</td><td>Klasyczny silnik z tabelami historii i pełnym CMMN na Apache 2.0</td></tr>
<tr><td>Istniejący system na Camundzie 7 bez budżetu na Camundę 8</td><td>Forki Camundy 7</td><td>Ten sam silnik i API, migracja bez przepisywania</td></tr>
<tr><td>Długie przepływy pisane w kodzie, bez BPMN</td><td>Temporal</td><td>Model w kodzie, deterministyczne odtwarzanie, SDK w wielu językach</td></tr>
</tbody>
</table>
<p>Apache KIE ma też słabsze strony, które ten kurs pokazał wprost. Projekt jest w inkubatorze Apache, dokumentacja nie nadąża za kodem, część dodatków ma pułapki takie jak kolizja RESTEasy w module 18, a wiele zachowań trzeba sprawdzać eksperymentem. Ekosystem gotowych konektorów jest mniejszy niż w Camundzie, a edytor BPMN i konsola są mniej dopracowane niż Modeler i Operate.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Wybieraj po pilotażu, nie po tabeli</b></div><p>Weź jeden prawdziwy proces z zadaniem użytkownika, wywołaniem usługi, timerem i obsługą błędu. Zbuduj go w dwóch silnikach, które zostały po odrzuceniu reszty, uruchom z trwałością i przećwicz zmianę modelu przy czekających instancjach. Po tygodniu takiej pracy różnice z tej tabeli będą konkretne, a nie teoretyczne.</p></aside>
"""),
],
quiz=[
("Czym najbardziej różni się wersjonowanie procesów w Apache KIE od Camundy i Flowable?", ["Niczym", "Usługa ma jedną definicję na identyfikator, więc zmiana modelu dotyka czekających instancji", "Apache KIE nie ma wersji", "Wersje są w Data Index"], 1, "W Camundzie i Flowable wersje działają obok siebie."),
("Dlaczego proces z jBPM 7 z trzema zadaniami PerformanceEvaluation się nie zbudował?", ["Brak rozszerzeń drools", "Nazwa zadania jest częścią wygenerowanej ścieżki REST, więc powstały trzy identyczne endpointy", "Zły namespace", "Brak Business Central"], 1, "Po zmianie nazw zadań projekt się zbudował."),
("Skąd wziął się błąd Unable to execute Assignment przy starcie procesu z jBPM 7?", ["Zła grupa", "Zmiennej initiator nikt nie ustawił, a w jBPM 7 wypełniał ją KIE Server", "Brak bazy", "Błąd w DMN"], 1, "Trzeba ją podać przy starcie albo ustawić w skrypcie."),
("Co się stało z atrybutem camunda:class w zadaniu serwisowym?", ["Działał", "Budowanie przerwało się błędem No interfaces found", "Był ignorowany po cichu", "Zamienił się na handler"], 1, "Trzeba opisać zadanie przez interfejs i operację."),
("Kiedy wyszedł błąd w warunku JUEL ${amount > 1000}?", ["Przy budowaniu", "Dopiero przy starcie instancji, jako 500 na bramce", "Nigdy", "W edytorze"], 1, "Kompilacja nie sprawdziła wyrażenia."),
("Jak zachował się atrybut camunda:assignee?", ["Zadanie trafiło do anny", "Został po cichu zignorowany i zadanie nie miało przydziału", "Błąd budowania", "Zadanie trafiło do admina"], 1, "Stare API pokazało zadanie każdemu."),
("Co z działającymi instancjami przy migracji z jBPM 7 albo Camundy 7?", ["Migrują się same", "Trzeba je dokończyć na starym systemie", "Przenosi je Data Index", "Przenosi je addon migracji"], 1, "Addon migracji działa tylko w obrębie Apache KIE."),
],
)
