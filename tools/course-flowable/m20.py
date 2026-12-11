import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm20_code.py'))
code = C['code']

M = dict(
n=20, t="Flowable a Camunda", short="Flowable a Camunda", track="Na koniec",
intro="Zebrane porównanie z ramek „W Camunda 7” z całego kursu: wspólne korzenie i różnice API, mapa pojęć z Camundy 7 na Flowable, co się dzieje z modelem Camundy 7 wdrożonym we Flowable, plan migracji, różnice wobec Camundy 8 i tabela wyboru silnika.",
lessons=[
("Wspólne korzenie", r"""
<p>Camunda 7 i Flowable wyrosły z Activiti. Camunda odłączyła się w 2013 roku, a zespół, który później założył Flowable, w październiku 2016. Dlatego tyle rzeczy w kursie wyglądało znajomo dla kogoś po Camundzie 7: te same usługi silnika, te same nazwy metod, tabele z przedrostkiem <code>ACT_</code>, delegaty Java i wyrażenia w modelu. Przez kolejne lata oba projekty rozwijały się jednak osobno i różnice narosły.</p>
<table>
<thead><tr><th>Obszar</th><th>Camunda 7</th><th>Flowable 8</th></tr></thead>
<tbody>
<tr><td>Usługi silnika</td><td><code>RuntimeService</code>, <code>TaskService</code>, <code>RepositoryService</code>, <code>HistoryService</code>, <code>ManagementService</code></td><td>Te same nazwy w pakiecie <code>org.flowable.engine</code></td></tr>
<tr><td>Silniki</td><td>BPMN, DMN, CMMN na marginesie</td><td>Osobne silniki BPMN, CMMN, DMN, Event Registry i aplikacji</td></tr>
<tr><td>Rozszerzenia XML</td><td><code>camunda:</code></td><td><code>flowable:</code> (i, jak pokaże lekcja 3, w dużej części także <code>camunda:</code>)</td></tr>
<tr><td>Wyrażenia w DMN</td><td>FEEL</td><td>JUEL, czyli te same wyrażenia co w modelu BPMN</td></tr>
<tr><td>Interfejs użytkownika w wersji bezpłatnej</td><td>Cockpit, Tasklist, Admin w podstawowej formie</td><td>Brak od wersji 7</td></tr>
<tr><td>Stan projektu</td><td>Wersja społecznościowa zakończona na 7.24 w październiku 2025, wersja Enterprise wspierana do kwietnia 2030</td><td>Rozwijany, najnowsza wersja open source 8.0.0</td></tr>
</tbody>
</table>
<p>Ta ostatnia linia jest powodem, dla którego wiele zespołów patrzy dziś na Flowable. Kto ma system na Camundzie 7 w wersji społecznościowej, musi wybrać: płatna wersja Enterprise, przejście na Camundę 8, jeden z forków Camundy 7 albo inny silnik. Flowable jest kandydatem naturalnym, bo ma ten sam model programowania.</p>
"""),
("Mapa pojęć", r"""
<p>Tabela zbiera odpowiedniki z ramek porównawczych wszystkich modułów. Kolumna „Moduł” wskazuje, gdzie szczegóły zostały pokazane na działającym przykładzie.</p>
<table>
<thead><tr><th>Camunda 7</th><th>Flowable 8</th><th>Moduł</th></tr></thead>
<tbody>
<tr><td><code>camunda:asyncBefore</code>, <code>asyncAfter</code></td><td><code>flowable:async</code>, a <code>camunda:</code> też działa</td><td>8</td></tr>
<tr><td>Job executor</td><td>Async executor, osobny dla procesów i spraw</td><td>8, 18</td></tr>
<tr><td>Zadania zewnętrzne (<code>camunda:type="external"</code>)</td><td>Workery zewnętrzne (<code>flowable:type="external-worker"</code>)</td><td>13</td></tr>
<tr><td><code>createMessageCorrelation</code></td><td><code>messageEventReceived</code> po znalezieniu wykonania albo korelacja w Event Registry</td><td>8, 12</td></tr>
<tr><td>Konektory HTTP i SOAP</td><td>Zadanie HTTP (<code>flowable-http</code>)</td><td>4</td></tr>
<tr><td><code>camunda:inputOutput</code></td><td>Brak; mapowanie w wyrażeniach, delegatach albo <code>flowable:in/out</code> przy wywołaniach</td><td>5</td></tr>
<tr><td>CMMN w Camundzie 7</td><td>Pełny silnik CMMN z sentry, etapami i reaktywacją</td><td>9, 10</td></tr>
<tr><td>DMN z FEEL</td><td>DMN z JUEL; zakresy, listy i <code>not()</code> trzeba przepisać</td><td>11</td></tr>
<tr><td>Formularze osadzone i Camunda Forms</td><td>Brak w open source; własny interfejs na REST</td><td>13</td></tr>
<tr><td>Cockpit</td><td>Brak w open source; REST zarządzania, miary, Hub w wersji komercyjnej</td><td>18, 19</td></tr>
<tr><td>Czyszczenie historii przez <code>historyTimeToLive</code></td><td>Czyszczenie partiami według wieku zakończonych instancji</td><td>16</td></tr>
<tr><td>Migracja instancji</td><td>Migracja instancji, także spraw, dokumentem JSON i partią</td><td>17</td></tr>
<tr><td><code>camunda-bpm-assert</code></td><td><code>@FlowableTest</code>, <code>@Deployment</code>, pomocnicy jobów</td><td>15</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Pojęcia te same, szczegóły inne</b></div><p>Znajomość Camundy 7 skraca naukę Flowable o połowę, ale nie zastępuje testów. Najwięcej błędów przy przenoszeniu robią rzeczy, które wyglądają tak samo i działają trochę inaczej: domyślne wersjonowanie wdrożeń z modułu 14, rzucanie wyjątku przy braku zmiennej z modułu 5, wyrażenia w DMN z modułu 11.</p></aside>
"""),
("Model z Camundy 7 we Flowable", r"""
<p>Sprawdziliśmy, co się stanie, gdy do Flowable 8 trafi model zapisany w Camunda Modeler z rozszerzeniami <code>camunda:</code>. Wynik był zaskakujący: parser Flowable zna przestrzeń nazw Camundy (stała w <code>BpmnXMLConstants</code>) i czyta wiele jej atrybutów tak samo jak swoich. Model w tej postaci wdrożył się bez zmian:</p>
""" + code('xml', C['C7_MODEL']) + r"""
<p>Wyniki poszczególnych przypadków z testu:</p>
""" + code('text', C['C7_RESULTS']) + r"""
<ol>
<li>Atrybuty, które w obu silnikach znaczą to samo, działają: klasa i wyrażenie zadania serwisowego, granice asynchroniczne, przypisanie, grupy kandydatów, klucz formularza, termin i nasłuchiwacze.</li>
<li><code>camunda:inputOutput</code> jest po cichu pomijane. Model się wdraża, ale zmienna lokalna nie powstaje i błąd wychodzi dopiero przy wykonaniu. To najgroźniejszy przypadek, bo nie widać go przy wdrożeniu.</li>
<li>Konektor Camundy nie ma odpowiednika, więc zadanie serwisowe zostaje bez implementacji i walidacja odrzuca cały model. To dobry przypadek: błąd wychodzi od razu.</li>
<li>Atrybuty w dowolnej innej przestrzeni nazw są ignorowane. To nie jest więc ogólna tolerancja, tylko świadoma zgodność z Camundą.</li>
</ol>
<p>Kod Javy nie przejdzie tak łatwo. Delegaty implementują interfejsy z innych pakietów, a wersja Flowable nie deklaruje <code>throws Exception</code>, więc wyjątki sprawdzane trzeba opakować:</p>
""" + code('java', C['DELEGATE']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Wdrożył się nie znaczy działa</b></div><p>Zgodność z przestrzenią nazw Camundy nie jest opisana jako obsługiwana funkcja i nie ma gwarancji, że obejmie każdy atrybut. Przy przenoszeniu modeli zamień przedrostki na <code>flowable:</code> i przejdź każdy model testem z modułu 15, który dochodzi do końca procesu. Sama udana walidacja niczego nie dowodzi.</p></aside>
"""),
("Migracja z Camundy 7", r"""
<p>Migracja z Camundy 7 do Flowable to przeniesienie czterech rzeczy, z których każda ma inny koszt. Modele i kod przechodzą dość łatwo. Dane i interfejs są drogie.</p>
<table>
<thead><tr><th>Co</th><th>Jak przenieść</th><th>Koszt</th></tr></thead>
<tbody>
<tr><td>Modele BPMN</td><td>Zamiana <code>camunda:</code> na <code>flowable:</code>, przepisanie <code>inputOutput</code> i konektorów, test każdej ścieżki</td><td>Niski</td></tr>
<tr><td>Tabele DMN</td><td>Przepisanie komórek FEEL, które nie są prostymi porównaniami</td><td>Niski do średniego</td></tr>
<tr><td>Kod Javy</td><td>Zmiana importów i interfejsów, zapytania, konfiguracja Spring Boot, testy</td><td>Średni</td></tr>
<tr><td>Trwające instancje i historia</td><td>Schematy tabel różnią się mimo wspólnych przedrostków; nie da się podłączyć Flowable do bazy Camundy</td><td>Wysoki</td></tr>
<tr><td>Interfejs użytkowników</td><td>Tasklist i formularze Camundy trzeba zastąpić własnym interfejsem albo Flowable Work</td><td>Wysoki</td></tr>
</tbody>
</table>
<p>Trwających instancji zwykle się nie przenosi. Najczęstszy plan to praca równoległa: nowe instancje startują we Flowable, stare kończą się w Camundzie 7, a po ostatniej starej instancji Camunda jest wyłączana, a jej historia archiwizowana. Przy procesach trwających miesiącami ten okres jest długi, więc warto go zaplanować od początku.</p>
<ol>
<li>Zinwentaryzuj modele: liczba procesów, użyte rozszerzenia, konektory, skrypty, tabele DMN z FEEL.</li>
<li>Przenieś najprostszy proces razem z testami i interfejsem, żeby zmierzyć prawdziwy koszt na jednym przykładzie.</li>
<li>Uruchom oba silniki równolegle i kieruj nowe instancje do Flowable proces po procesie.</li>
<li>Wyłącz Camundę 7 dopiero, gdy nie ma w niej żadnej aktywnej instancji, i zachowaj kopię jej historii na potrzeby audytu.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">Porównanie</span><b>Forki Camundy 7</b></div><p>Jeśli jedynym powodem migracji jest koniec wersji społecznościowej Camundy 7, tańszą drogą bywa fork taki jak Operaton albo CIB seven. Używają tych samych tabel i mają narzędzia OpenRewrite do zmiany importów. Flowable ma sens, gdy zespół chce czegoś więcej niż kontynuacji: CMMN, Event Registry albo platformy komercyjnej z agentami.</p></aside>
"""),
("Flowable a Camunda 8", r"""
<p>Camunda 8 nie jest kolejną wersją Camundy 7, tylko innym produktem. Porównanie z Flowable jest więc porównaniem dwóch architektur, a nie dwóch API.</p>
<table>
<thead><tr><th>Obszar</th><th>Flowable 8</th><th>Camunda 8</th></tr></thead>
<tbody>
<tr><td>Stan instancji</td><td>Relacyjna baza w transakcji razem z danymi aplikacji</td><td>Dziennik zdarzeń Zeebe na partycjach z replikacją; baza do zapytań osobno</td></tr>
<tr><td>Kod zadań</td><td>Delegaty w tej samej aplikacji albo workery zewnętrzne</td><td>Wyłącznie job workery łączące się przez sieć</td></tr>
<tr><td>Wbudowanie w aplikację</td><td>Tak, silnik to biblioteka</td><td>Nie, silnik to osobny klaster</td></tr>
<tr><td>CMMN</td><td>Pełny silnik</td><td>Brak; zastępuje go podproces ad hoc</td></tr>
<tr><td>DMN</td><td>JUEL</td><td>FEEL</td></tr>
<tr><td>Skalowanie</td><td>Więcej węzłów na tej samej bazie; granicą jest baza</td><td>Więcej partycji i brokerów</td></tr>
<tr><td>Licencja produkcyjna</td><td>Apache 2.0, bez opłat</td><td>Produkcyjne wdrożenie Self-Managed wymaga licencji</td></tr>
</tbody>
</table>
<p>W module 8 obiecaliśmy wrócić do nieobsłużonego błędu BPMN. Flowable i Camunda 7 traktują go jak wyjątek: jeśli żadne zdarzenie go nie łapie, wyjątek wraca do wywołującego, a transakcja jest cofana. Test z błędem rzuconym zaraz po starcie:</p>
""" + code('text', C['UNHANDLED']) + r"""
<p>Camunda 8 nie ma transakcji, którą mogłaby cofnąć, bo każdy krok jest już zapisany w dzienniku. Dlatego nieobsłużony błąd tworzy incydent: instancja zatrzymuje się w miejscu błędu, a operator widzi ją w Operate i może ją poprawić. Ta sama sytuacja w modelu daje więc dwa różne skutki, które trzeba znać przy przenoszeniu modeli w obie strony.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Wybór architektury, nie składni</b></div><p>Między Flowable a Camundą 7 przenosi się modele i kod. Między którymkolwiek z nich a Camundą 8 przenosi się tylko modele, a kod i sposób myślenia o transakcjach trzeba zaprojektować od nowa.</p></aside>
"""),
("Wybór silnika", r"""
<p>Nie ma silnika najlepszego w ogóle. Jest silnik, który pasuje do zespołu, procesów i budżetu. Tabela zbiera sytuacje, w których każda z opcji z tego kursu ma przewagę.</p>
<table>
<thead><tr><th>Sytuacja</th><th>Dobry wybór</th><th>Dlaczego</th></tr></thead>
<tbody>
<tr><td>Aplikacja Java z procesami jako częścią logiki, transakcje razem z danymi</td><td>Flowable open source</td><td>Silnik osadzony, wspólna transakcja, licencja Apache</td></tr>
<tr><td>Sprawy z dużą swobodą: reklamacje, dochodzenia, obsługa klienta</td><td>Flowable</td><td>Pełny CMMN obok BPMN</td></tr>
<tr><td>Integracja przez zdarzenia z Kafką i kolejkami</td><td>Flowable</td><td>Event Registry z korelacją w modelu</td></tr>
<tr><td>Gotowa platforma dla użytkowników biznesowych i agentów AI w regulowanych procesach</td><td>Flowable komercyjny albo Camunda 8</td><td>Gotowy interfejs, narzędzia, wsparcie</td></tr>
<tr><td>Bardzo duży wolumen, wiele zespołów, architektura mikroserwisów</td><td>Camunda 8</td><td>Skalowanie partycjami, workery w dowolnym języku</td></tr>
<tr><td>Istniejący system na Camundzie 7, który ma po prostu działać dalej</td><td>Camunda 7 Enterprise albo fork</td><td>Najmniej zmian</td></tr>
</tbody>
</table>
<ol>
<li>Zacznij od pytania, czy silnik ma być biblioteką w aplikacji, czy osobną usługą. Ta jedna odpowiedź zwykle zawęża wybór do dwóch opcji.</li>
<li>Policz zadania ludzkie. Im ich więcej, tym większy koszt interfejsu w open source i tym silniejszy argument za platformą komercyjną.</li>
<li>Zbuduj ten sam mały proces w dwóch kandydatach i zmierz czas zespołu, a nie liczbę funkcji na stronie producenta.</li>
</ol>
"""),
],
quiz=[
("Z jakiego projektu wywodzą się Camunda 7 i Flowable?", ["jBPM", "Activiti", "Zeebe", "Bonita"], 1, "Camunda odłączyła się w 2013 roku, Flowable w 2016."),
("Co się stało z modelem z atrybutami camunda: wdrożonym we Flowable 8?", ["Odrzucony w całości", "Wdrożył się; wiele atrybutów camunda: działa, bo parser zna tę przestrzeń nazw", "Wdrożył się, ale wszystkie atrybuty pominięto", "Flowable przepisał go na flowable:"], 1, "Wyjątkami były inputOutput (pominięte) i konektor (odrzucony)."),
("Dlaczego pominięcie camunda:inputOutput jest groźniejsze niż odrzucenie konektora?", ["Bo jest częstsze", "Bo model się wdraża, a błąd wychodzi dopiero przy wykonaniu", "Bo nie da się go przepisać", "Bo psuje historię"], 1, "Odrzucenie przy wdrożeniu widać od razu."),
("Czym różni się JavaDelegate we Flowable od tego w Camundzie 7, poza pakietem?", ["Ma inną nazwę metody", "Metoda execute nie deklaruje throws Exception", "Przyjmuje DelegateTask", "Musi być beanem Springa"], 1, "Wyjątki sprawdzane trzeba opakować."),
("Jak zwykle traktuje się trwające instancje przy migracji z Camundy 7 do Flowable?", ["Kopiuje się tabele ACT_", "Kończą się w Camundzie 7, a nowe startują we Flowable", "Migruje się je API migracji Flowable", "Usuwa się je"], 1, "Schematy tabel się różnią, więc praca równoległa jest najprostsza."),
("Co robi Camunda 8 z nieobsłużonym błędem BPMN?", ["Rzuca wyjątek do klienta i cofa transakcję", "Tworzy incydent i zatrzymuje instancję w miejscu błędu", "Ignoruje błąd", "Kończy instancję"], 1, "Flowable i Camunda 7 rzucają wyjątek i cofają transakcję."),
("Które pytanie najszybciej zawęża wybór silnika?", ["Jaki jest kolor interfejsu", "Czy silnik ma być biblioteką w aplikacji, czy osobną usługą", "Ile gwiazdek ma repozytorium", "Jaka jest najnowsza wersja"], 1, "Biblioteka to Flowable lub Camunda 7, usługa to Camunda 8 lub serwer REST."),
],
)
