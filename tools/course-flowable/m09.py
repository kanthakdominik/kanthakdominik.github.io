import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm09_code.py'))
code = C['code']

M = dict(
n=9, t="CMMN od podstaw", short="CMMN od podstaw", track="CMMN i DMN",
intro="Po co sprawy obok procesów, plan sprawy z etapami i elementami planu, sentry z kryteriami wejścia i wyjścia, kamienie milowe i zakończenie sprawy oraz zadania ludzkie w sprawie. Cały moduł prowadzi jeden przykład, reklamację klienta, uruchomiony na silniku CMMN z Flowable 8.0.0.",
lessons=[
("Po co sprawy obok procesów", r"""
<p>BPMN dobrze opisuje pracę, której kolejność znamy z góry: najpierw sprawdź zamówienie, potem pobierz płatność, potem wyślij towar. Wiele pracy w firmach tak nie wygląda. Rozpatrzenie reklamacji, likwidacja szkody czy obsługa wniosku kredytowego zależą od tego, co wyjdzie po drodze. Czasem trzeba poprosić o zdjęcia, czasem zawołać rzeczoznawcę, czasem klient sam wycofa sprawę. Próba narysowania wszystkich tych dróg w BPMN kończy się diagramem pełnym bramek, który nikt nie rozumie.</p>
<p>CMMN (Case Management Model and Notation) odwraca sposób myślenia. Zamiast rysować ścieżkę, opisujesz, co może się w sprawie wydarzyć i pod jakimi warunkami. Silnik pilnuje warunków, a ludzie decydują o reszcie.</p>
<table>
<thead><tr><th></th><th>Proces BPMN</th><th>Sprawa CMMN</th></tr></thead>
<tbody>
<tr><td>Punkt wyjścia</td><td>Ścieżka od startu do końca</td><td>Zbiór możliwych działań</td></tr>
<tr><td>Kto decyduje o kolejności</td><td>Model</td><td>Warunki w modelu i ludzie</td></tr>
<tr><td>Praca nieprzewidziana w modelu</td><td>Trudna, wymaga dorysowania</td><td>Elementy opcjonalne, uruchamiane ręcznie</td></tr>
<tr><td>Typowy użytkownik</td><td>Wykonawca kroków</td><td>Specjalista, który prowadzi sprawę</td></tr>
<tr><td>Koniec</td><td>Token dochodzi do zdarzenia końcowego</td><td>Spełnione warunki zakończenia albo decyzja człowieka</td></tr>
</tbody>
</table>
<h4>CMMN w Flowable</h4>
<p>Flowable ma osobny silnik CMMN od wersji 6.2 i rozwija go na równi z BPMN. To jedna z najważniejszych różnic wobec Camundy: Camunda 7 obsługiwała CMMN w ograniczonym zakresie i przestała go rozwijać, a Camunda 8 nie obsługuje go wcale. Silnik CMMN ma własne serwisy (<code>CmmnRuntimeService</code>, <code>CmmnTaskService</code>, <code>CmmnHistoryService</code>, <code>CmmnRepositoryService</code>) i tabele z przedrostkiem <code>ACT_CMMN_</code>, ale zadania, zmienne i joby trzyma we wspólnych tabelach z silnikiem procesów.</p>
<p>W Spring Boot silnik CMMN przychodzi ze starterem <code>flowable-spring-boot-starter-cmmn</code> albo z pełnym <code>flowable-spring-boot-starter</code>. Modele z katalogu <code>cases/</code> wdrażają się same przy starcie, tak jak procesy z <code>processes/</code>:</p>
""" + code('yaml', C['PROPS']) + r"""
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Sprawa i proces razem</b></div><p>Wybór nie musi być albo-albo. Najczęściej sprawa CMMN prowadzi całość, a powtarzalne fragmenty, takie jak wysyłka korespondencji czy wypłata odszkodowania, są procesami BPMN wywoływanymi ze sprawy. Ten układ pokazuje moduł 10.</p></aside>
"""),
("Plan sprawy, etapy i elementy planu", r"""
<p>Model CMMN ma trzy warstwy. Plan sprawy (<code>casePlanModel</code>) to jej najwyższy poziom. Wewnątrz są elementy planu (<code>planItem</code>), które mówią, co zostanie użyte i według jakich reguł. Każdy element planu wskazuje definicję (<code>definitionRef</code>), która mówi, czym jest: zadaniem ludzkim, etapem, kamieniem milowym albo czymś innym.</p>
""" + code('xml', C['SKELETON']) + r"""
<p>Rozdzielenie elementu planu od definicji wygląda na zbędną komplikację, ale ma sens: ta sama definicja zadania może być użyta w dwóch miejscach z różnymi regułami. Plan reklamacji w naszym przykładzie wygląda tak:</p>
""" + code('xml', C['PLAN']) + r"""
<p>Najważniejsze rodzaje definicji to:</p>
<table>
<thead><tr><th>Element</th><th>Co robi</th></tr></thead>
<tbody>
<tr><td><code>humanTask</code></td><td>Zadanie dla człowieka, z tymi samymi atrybutami przypisania co w BPMN</td></tr>
<tr><td><code>stage</code></td><td>Etap, czyli grupa elementów z własnym planem i własnymi warunkami</td></tr>
<tr><td><code>milestone</code></td><td>Kamień milowy, który zaznacza osiągnięty stan sprawy i nie wykonuje pracy</td></tr>
<tr><td><code>processTask</code>, <code>caseTask</code></td><td>Uruchomienie procesu BPMN albo innej sprawy (moduł 10)</td></tr>
<tr><td><code>decisionTask</code></td><td>Wywołanie decyzji DMN (moduł 11)</td></tr>
<tr><td><code>serviceTask</code></td><td>Kod Java, tak jak w BPMN (<code>flowable:class</code>, <code>flowable:delegateExpression</code>)</td></tr>
<tr><td><code>userEventListener</code>, <code>timerEventListener</code></td><td>Zdarzenie wywołane przez człowieka albo przez upływ czasu</td></tr>
</tbody>
</table>
<h4>Stany elementów planu</h4>
<p>W procesie BPMN element albo ma token, albo nie. W sprawie każdy element planu ma stan, a stany zmieniają się w odpowiedzi na sentry, decyzje ludzi i zakończenie innych elementów. Tak wyglądał plan reklamacji tuż po starcie:</p>
""" + code('java', C['START']) + code('text', C['AFTER_START']) + r"""
<table>
<thead><tr><th>Stan</th><th>Znaczenie</th><th>W przykładzie</th></tr></thead>
<tbody>
<tr><td><code>available</code></td><td>Element czeka, aż spełni się jego kryterium wejścia</td><td>Etap dochodzenia, zanim skończy się przegląd</td></tr>
<tr><td><code>enabled</code></td><td>Element może zostać uruchomiony, ale czeka na decyzję człowieka</td><td>Telefon do klienta</td></tr>
<tr><td><code>active</code></td><td>Element pracuje: zadanie istnieje, etap ma aktywne elementy</td><td>Przegląd reklamacji</td></tr>
<tr><td><code>completed</code>, <code>terminated</code></td><td>Koniec pracy albo przerwanie</td><td>Historia na końcu sprawy</td></tr>
<tr><td><code>disabled</code></td><td>Człowiek zdecydował, że element nie będzie potrzebny</td><td>Prośba o zdjęcia, gdy są już w zgłoszeniu</td></tr>
</tbody>
</table>
"""),
("Sentry: kryteria wejścia i wyjścia", r"""
<p>Sentry to strażnik, który pilnuje warunku. Element planu z kryterium wejścia (<code>entryCriterion</code>) czeka w stanie <code>available</code>, aż sentry się spełni. Kryterium wyjścia (<code>exitCriterion</code>) działa odwrotnie: gdy sentry się spełni, element zostaje przerwany. Sentry ma dwie części i może mieć jedną albo obie:</p>
<ol>
<li><strong>Część „on” (<code>planItemOnPart</code>)</strong> reaguje na zdarzenie innego elementu, na przykład <code>complete</code> zadania, <code>occur</code> kamienia milowego albo zdarzenia użytkownika, <code>exit</code> etapu.</li>
<li><strong>Część „if” (<code>ifPart</code>)</strong> to warunek na zmiennych sprawy, zapisany jako wyrażenie.</li>
</ol>
<p>Gdy sentry ma obie części, musi się spełnić zdarzenie i jednocześnie warunek. W naszym planie są trzy sentry oparte na zdarzeniach:</p>
""" + code('xml', C['SENTRIES']) + r"""
<p>Etap dochodzenia ma też sentry z samym warunkiem. Opinia rzeczoznawcy jest potrzebna tylko przy reklamacjach powyżej 1000 zł:</p>
""" + code('xml', C['STAGE']) + r"""
<p>Najciekawsze jest to, kiedy silnik sprawdza warunek. Reklamacja startowała z kwotą 500, więc po przeglądzie opinia rzeczoznawcy czekała w stanie <code>available</code>. Potem kwota zmieniła się na 2000:</p>
""" + code('java', C['IFPART']) + r"""
<p>Sama zmiana zmiennej przez <code>setVariable</code> wystarczyła, żeby silnik przeliczył sentry i utworzył zadanie „Expert opinion”. Nie trzeba niczego wywoływać ręcznie: każda operacja na sprawie przez API uruchamia cykl oceny wszystkich sentry w tej sprawie.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Zmiana w bazie z pominięciem API nic nie uruchomi</b></div><p>Cykl oceny działa tylko wtedy, gdy coś dzieje się przez serwisy Flowable. Jeśli warunek zależy od danych w Twojej bazie, a te zmieniają się poza silnikiem, sentry nie zauważy zmiany. Trzeba wtedy przepisać istotną wartość do zmiennej sprawy albo wywołać <code>cmmnRuntimeService.evaluateCriteria(caseId)</code>.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Ten sam standard, inny zakres</b></div><p>Camunda 7 rozumie te same elementy CMMN 1.1, ale bez modelera w nowszych wersjach i bez rozwoju od lat. Flowable dodał do CMMN własne rozszerzenia, na przykład zdarzenia Event Registry, reaktywację sprawy i nasłuchiwacze zmiennych, o których mowa w module 10.</p></aside>
"""),
("Kamienie milowe i zakończenie sprawy", r"""
<p>Kamień milowy zaznacza, że sprawa osiągnęła jakiś stan. Nie wykonuje pracy i nie tworzy zadania. Jego wartość polega na tym, że inne elementy mogą na niego reagować, a historia zapisuje chwilę, w której został osiągnięty. W naszym planie „Decision made” ma kryterium wejścia z zakończenia etapu dochodzenia:</p>
""" + code('java', C['MILESTONE']) + r"""
<h4>Kiedy etap się kończy</h4>
<p>Etap kończy się, gdy skończy się praca w nim. Pytanie brzmi: co to znaczy, gdy w etapie są elementy opcjonalne? Tu decyduje atrybut <code>autoComplete</code> i reguła <code>requiredRule</code>. Sprawdziłem to na dwóch wariantach tego samego modelu z kwotą 100, czyli bez rzeczoznawcy, gdy prośba o zdjęcia nie została uruchomiona:</p>
<table>
<thead><tr><th></th><th><code>autoComplete="true"</code></th><th>Bez <code>autoComplete</code></th></tr></thead>
<tbody>
<tr><td>Po zakończeniu oględzin</td><td>Etap zakończony, kamień milowy osiągnięty</td><td>Etap nadal aktywny</td></tr>
<tr><td>Co blokuje zakończenie</td><td>Tylko elementy aktywne i wymagane</td><td>Każdy element, który nie jest zakończony ani wyłączony, także czekający na sentry</td></tr>
<tr><td>Jak zakończyć ręcznie</td><td>Niepotrzebne</td><td><code>completeStagePlanItemInstance</code></td></tr>
</tbody>
</table>
<p>W wariancie bez <code>autoComplete</code> nawet wyłączenie prośby o zdjęcia nie wystarczyło, bo opinia rzeczoznawcy wciąż czekała na swój sentry. Etap zakończyło dopiero jawne wywołanie:</p>
""" + code('java', C['COMPLETE_STAGE']) + r"""
<p>Reguła <code>requiredRule</code> odwraca sytuację w etapie z <code>autoComplete</code>: oznaczony nią element musi się zakończyć, zanim etap się skończy, nawet jeśli nikt go jeszcze nie uruchomił.</p>
<h4>Kiedy kończy się sprawa</h4>
<p>Plan sprawy zachowuje się jak etap. Po kamieniu milowym reklamacja nadal była aktywna, bo telefon do klienta czekał w stanie <code>enabled</code>, a zdarzenie „Customer withdrew” w stanie <code>available</code>. Sprawę zakończyło kryterium wyjścia na planie, gdy ktoś wywołał zdarzenie wycofania. W historii sprawa ma wtedy stan <code>terminated</code>, a nie <code>completed</code>, co pozwala w raportach odróżnić sprawy zamknięte normalnie od przerwanych.</p>
""" + code('text', C['HISTORY']) + r"""
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Zaplanuj koniec sprawy</b></div><p>Najczęstszy błąd w pierwszych modelach CMMN to sprawy, które nigdy się nie kończą, bo zawsze został w nich jakiś element dostępny albo możliwy do uruchomienia. Każdy plan powinien mieć jasny warunek końca: <code>autoComplete</code> z wymaganymi elementami, kryterium wyjścia na kamieniu milowym albo zdarzenie użytkownika „Zamknij sprawę”.</p></aside>
"""),
("Zadania ludzkie i decyzje człowieka", r"""
<p>Zadania ludzkie w sprawie trafiają do tej samej tabeli <code>ACT_RU_TASK</code> co zadania z procesów. Różnią je kolumny zakresu: zadanie ze sprawy ma typ zakresu <code>cmmn</code> i identyfikator sprawy, a pole instancji procesu jest puste.</p>
""" + code('java', C['TASKS']) + r"""
<p>Dzięki wspólnej tabeli jedna skrzynka zadań może pokazywać zadania z procesów i ze spraw razem. Wszystko, co moduł 7 mówił o przypisaniu, kandydatach, delegowaniu i zapytaniach, działa tak samo, tylko przez <code>CmmnTaskService</code>.</p>
<h4>Ręczne uruchomienie</h4>
<p>Reguła <code>manualActivationRule</code> sprawia, że element nie startuje sam. Gdy jego warunki są spełnione, przechodzi do stanu <code>enabled</code> i czeka na decyzję. Interfejs sprawy pokazuje takie elementy jako listę możliwych działań, a kliknięcie uruchamia je przez API:</p>
""" + code('java', C['MANUAL']) + r"""
<p>Zadanie prośby o zdjęcia powstało dopiero po <code>startPlanItemInstance</code>. Wyłączenie elementu przez <code>disablePlanItemInstance</code> to też decyzja, którą historia zapamięta.</p>
<h4>Powtarzanie</h4>
<p>Telefon do klienta ma <code>repetitionRule</code> razem z ręcznym uruchomieniem. W teście po zakończeniu pierwszego telefonu w planie od razu pojawiła się kolejna instancja tego elementu w stanie <code>enabled</code>, gotowa na następny telefon. Bez reguły powtarzania element po zakończeniu znika z planu na dobre.</p>
<h4>Zdarzenie użytkownika</h4>
<p><code>userEventListener</code> to przycisk w modelu. Nie tworzy zadania, tylko czeka, aż ktoś go wywoła, a jego zdarzenie <code>occur</code> może uruchomić albo przerwać inne elementy:</p>
""" + code('java', C['USER_EVENT']) + r"""
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Interfejs sprawy jest Twój</b></div><p>W Flowable open source nie ma gotowego ekranu sprawy. Aplikacja buduje go z trzech zapytań: aktywne zadania (<code>createTaskQuery().caseInstanceId</code>), elementy w stanie <code>enabled</code> jako lista możliwych działań i zdarzenia użytkownika w stanie <code>available</code> jako przyciski. Gotowe ekrany spraw daje dopiero platforma komercyjna (moduł 19).</p></aside>
"""),
],
quiz=[
("Kiedy CMMN pasuje lepiej niż BPMN?", ["Gdy kolejność kroków jest stała", "Gdy przebieg pracy zależy od tego, co wyjdzie po drodze, i decyduje specjalista", "Gdy proces ma tylko zadania serwisowe", "Gdy potrzebna jest wysoka wydajność"], 1, "CMMN opisuje możliwe działania i warunki zamiast ścieżki."),
("W jakim stanie jest element z manualActivationRule, gdy jego warunki są spełnione?", ["active", "available", "enabled", "completed"], 2, "enabled oznacza, że czeka na decyzję człowieka."),
("Co stało się po zmianie zmiennej amount z 500 na 2000 przez setVariable?", ["Nic, trzeba było wywołać evaluateCriteria", "Silnik przeliczył sentry i utworzył zadanie Expert opinion", "Sprawa się zakończyła", "Rzucony został wyjątek"], 1, "Każda operacja na sprawie przez API uruchamia ocenę sentry."),
("Co blokuje zakończenie etapu z autoComplete=\"true\"?", ["Każdy element w stanie available", "Elementy aktywne i wymagane", "Elementy w stanie enabled", "Nic, etap kończy się od razu"], 1, "Elementy opcjonalne, które nie zostały uruchomione, nie blokują."),
("Jaki stan miała w historii sprawa zakończona kryterium wyjścia po zdarzeniu Customer withdrew?", ["completed", "terminated", "suspended", "closed"], 1, "Kryterium wyjścia przerywa sprawę, a nie kończy jej normalnie."),
("Jak rozpoznać zadanie ze sprawy w tabeli ACT_RU_TASK?", ["Po osobnej tabeli ACT_CMMN_TASK", "Po typie zakresu cmmn i identyfikatorze sprawy w kolumnach SCOPE_", "Po prefiksie nazwy", "Nie da się"], 1, "Zadania z procesów i spraw dzielą tabelę."),
("Co zrobiła repetitionRule na telefonie do klienta po jego zakończeniu?", ["Usunęła element z planu", "Utworzyła kolejną instancję elementu w stanie enabled", "Uruchomiła telefon automatycznie jeszcze raz", "Zakończyła sprawę"], 1, "Bez reguły powtarzania element po zakończeniu znika z planu."),
],
)
