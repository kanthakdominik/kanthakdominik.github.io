import os
here = os.path.dirname(os.path.abspath(__file__))
import runpy
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm01_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=1, t="Dlaczego fork", short="Dlaczego fork", track="Decyzja",
intro="Camunda 7 Community Edition nie dostanie już żadnej poprawki, a systemy na niej działają dalej i będą działać latami. Ten moduł porządkuje sytuację: co dokładnie się skończyło i kiedy, jakie są cztery drogi wyjścia, co fork zachowuje z Camundy 7 i w których przypadkach jest złym wyborem. Na końcu opisuje aplikację, którą przeprowadzimy przez cały kurs, i plan kolejnych modułów.",
lessons=[
("Co się skończyło i kiedy", r"""
<p>Najprościej sprawdzić stan Camundy 7 tam, skąd pobiera ją każdy projekt Maven, czyli w Maven Central. Lista wersji silnika kończy się na jednej pozycji i od ponad roku nic nowego się na niej nie pojawia:</p>
""" + code('text', C['CENTRAL']) + r"""
<p>Wersja 7.24.0 jest ostatnim wydaniem Community Edition. Plik JAR ma datę 7 października 2025 roku, a metadane zostały zaktualizowane ostatni raz 14 października, w dniu publikacji. Po niej nie ma 7.24.1 ani 7.25.0 i już nie będzie. Poprawki do linii 7.24 nadal powstają, ale trafiają tylko do klientów Enterprise, do prywatnego repozytorium Camundy, z dopiskiem <code>-ee</code> w numerze wersji.</p>
<p>Ta sytuacja nie przyszła nagle. Camunda zapowiedziała ją w marcu 2024 roku i od tego momentu było wiadomo, że 7.24 będzie ostatnią wersją minor, a darmowa edycja skończy się razem z nią. Warto mieć te daty przed oczami, bo od nich zależy, ile czasu ma zespół:</p>
<table>
<thead><tr><th>Data</th><th>Co się stało</th><th>Co to znaczy dla systemu na CE</th></tr></thead>
<tbody>
<tr><td>Marzec 2024</td><td>Zapowiedź końca Community Edition</td><td>Czas na decyzję, ale bez presji</td></tr>
<tr><td>Październik 2025</td><td>Wydanie 7.24.0, archiwizacja publicznego repozytorium</td><td>Ostatnia wersja, ostatnie poprawki bezpieczeństwa w CE</td></tr>
<tr><td>Kwiecień 2030</td><td>Koniec standardowego wsparcia Enterprise</td><td>Dotyczy tylko płacących klientów</td></tr>
<tr><td>Kwiecień 2032</td><td>Koniec rozszerzonego, dodatkowo płatnego wsparcia</td><td>Ostateczny koniec Camundy 7 u producenta</td></tr>
</tbody>
</table>
<ol>
<li><strong>Silnik nie przestaje działać.</strong> Aplikacja na 7.24.0 uruchomi się jutro tak samo jak dziś. Koniec edycji oznacza brak poprawek, a nie wyłączenie czegokolwiek.</li>
<li><strong>Ryzyko rośnie z czasem.</strong> Każda nowa podatność w zależnościach silnika, w Spring Boot, w bibliotece JSON czy w sterowniku bazy, zostaje w systemie, dopóki ktoś jej nie załata. W CE tym kimś może być tylko twój zespół.</li>
<li><strong>Stos technologiczny się starzeje.</strong> Camunda 7.24.0 CE działa na Spring Boot 3.5 i Javie 17/21. Gdy przyjdzie czas na Spring Boot 4 i Jakarta EE 11, oficjalnej wersji CE, która to obsłuży, nie będzie.</li>
</ol>
""" + frame('tip', 'Wskazówka', 'Sprawdź, na czym stoisz', r"""<p>Zanim zaczniesz planować, ustal trzy rzeczy: którą wersję Camundy masz (7.24.0 czy starszą), czy masz umowę Enterprise i czy aplikacja używa funkcji, których nie było w Community Edition. Te odpowiedzi wybierają drogę z następnej lekcji, zanim zaczniesz porównywać forki.</p>""") + r"""
"""),
("Cztery drogi wyjścia", r"""
<p>Zespół z aplikacją na Camundzie 7 CE ma w praktyce cztery drogi. Każda jest sensowna w innej sytuacji, a ten kurs dotyczy trzeciej z nich, więc warto uczciwie zobaczyć wszystkie obok siebie:</p>
<table>
<thead><tr><th>Droga</th><th>Na czym polega</th><th>Wysiłek</th><th>Co zyskujesz</th><th>Na co uważać</th></tr></thead>
<tbody>
<tr><td>Camunda 7 Enterprise</td><td>Umowa z Camundą, poprawki <code>-ee</code> do 2030 albo 2032</td><td>Mały technicznie</td><td>Ten sam produkt, wsparcie producenta</td><td>Koszt licencji, a na końcu i tak migracja</td></tr>
<tr><td>Camunda 8</td><td>Przejście na nową architekturę z silnikiem Zeebe</td><td>Duży: modele, kod, dane</td><td>Rozwijany produkt, skalowanie, SaaS</td><td>To jest przepisanie integracji, a nie podmiana biblioteki</td></tr>
<tr><td>Fork Camundy 7</td><td>Operaton, CIB seven albo inny fork na licencji Apache 2.0</td><td>Mały do średniego</td><td>Poprawki, nowy stos (Spring Boot 4), ten sam model działania</td><td>Zdrowie projektu, różnice narastające z czasem</td></tr>
<tr><td>Inny silnik</td><td>Flowable, jBPM albo silnik w stylu workflow as code</td><td>Duży</td><td>Dopasowanie do nowych potrzeb</td><td>Najwięcej pracy, inne API i inna kultura</td></tr>
</tbody>
</table>
<p>Różnica w wysiłku bierze się z jednej rzeczy. Fork zachowuje model działania Camundy 7: silnik osadzony w aplikacji, delegaty Javy wykonywane w transakcji silnika, te same tabele w bazie i to samo REST API. Camunda 8 zmienia ten model całkowicie: silnik jest osobnym klastrem, kod łączy się z nim przez job workery, a dane trzeba przenieść narzędziem. Migracja na fork to w przeważającej części zmiana nazw pakietów i zależności, którą robi automat, plus kilka ręcznych poprawek, które ten kurs pokazuje jedna po drugiej.</p>
<ol>
<li><strong>Enterprise kupuje czas.</strong> Jeśli firma i tak ma umowę z Camundą, przedłużenie wsparcia daje kilka lat spokoju, ale nie zmienia kierunku: w 2032 roku Camunda 7 skończy się także dla płacących.</li>
<li><strong>Camunda 8 to decyzja architektoniczna.</strong> Opłaca się, gdy potrzebujesz skali, SaaS albo nowych funkcji z linii 8. Kurs Camunda 8 na tej stronie pokazuje, ile pracy kryje się w migracji 7 → 8.</li>
<li><strong>Fork to decyzja o dostawcy.</strong> Technicznie jest najtańszy, ale wybierasz projekt open source i ludzi, którzy go utrzymują. Moduł 2 pokazuje, jak ich ocenić.</li>
</ol>
""" + frame('prod', 'Z życia projektu', 'Najczęstszy scenariusz', r"""<p>W praktyce wiele firm robi dwa kroki. Najpierw przenosi system na fork, bo to szybkie i usuwa ryzyko braku poprawek. Potem, bez presji terminu, ocenia, czy i kiedy przejść na Camundę 8. Ostatnia lekcja tego modułu wraca do tego pomysłu.</p>""") + r"""
"""),
("Co fork zachowuje, a co zmienia", r"""
<p>Fork to kopia kodu Camundy 7, którą ktoś przejął i rozwija dalej pod własną nazwą. Najlepiej widać, co to znaczy, na jednym doświadczeniu z laboratorium kursu. Aplikacja zamówień działała na Camundzie 7.24.0 z bazą PostgreSQL. Zatrzymaliśmy ją, przepisaliśmy zależności na Operaton 1.1.5 (jak to zrobić, pokazuje moduł 5) i uruchomiliśmy z tą samą bazą:</p>
""" + code('text', C['SAME_DB']) + r"""
<p>Operaton wystartował na bazie Camundy bez jednej zmiany w schemacie. Zobaczył definicję procesu wdrożoną przez Camundę, dokończył zadanie asynchroniczne utworzone jeszcze przez Camundę i przeczytał zmienne. Jedynym śladem nowego silnika jest dodatkowy wpis z identyfikatorem instalacji. To jest sedno forka: pod spodem wciąż jest ten sam silnik.</p>
<table>
<thead><tr><th>Zostaje bez zmian</th><th>Zmienia się</th></tr></thead>
<tbody>
<tr><td>Tabele <code>ACT_*</code> i dane w bazie</td><td>Pakiety Javy: <code>org.camunda.bpm</code> → <code>org.operaton.bpm</code> albo <code>org.cibseven.bpm</code></td></tr>
<tr><td>Ścieżki i format REST API <code>/engine-rest</code></td><td>Współrzędne Maven: groupId i artifactId zależności</td></tr>
<tr><td>Atrybuty <code>camunda:</code> w plikach BPMN i DMN</td><td>W Operatonie prefiks właściwości <code>camunda.bpm.*</code> → <code>operaton.bpm.*</code></td></tr>
<tr><td>Java API: <code>RuntimeService</code>, <code>JavaDelegate</code>, zapytania</td><td>Adresy i wygląd aplikacji webowych</td></tr>
<tr><td>Zachowanie silnika: transakcje, job executor, historia</td><td>Wersje Spring Boot, Javy i bibliotek w nowszych liniach forków</td></tr>
</tbody>
</table>
<p>Lewa kolumna to powód, dla którego migracja na fork jest mała. Prawa kolumna to cała praca, którą trzeba wykonać, i każdy jej wiersz ma w kursie swój moduł. Zwróć uwagę na ostatni wiersz: nowsze wersje forków idą dalej niż Camunda 7, na przykład CIB seven 3.0 przeszedł na Jackson 3 w module Spin, co zmienia kod konfiguracji JSON. Fork jest kompatybilny na starcie, a różnice narastają z każdą wersją.</p>
""" + frame('c7', 'Operaton i CIB seven', 'Dwie różne decyzje o nazwach', r"""<p>Oba forki zmieniły pakiety Javy, ale różnią się w szczegółach. Operaton zmienił też prefiks właściwości Spring Boot na <code>operaton.bpm</code> i dodał własną przestrzeń nazw BPMN obok <code>camunda:</code>. CIB seven zostawił prefiks <code>camunda.bpm</code>, nazwy klas w rodzaju <code>CamundaBpmProperties</code> i tylko przestrzeń <code>camunda:</code>. Dla migracji oznacza to, że w CIB seven mniej plików konfiguracyjnych trzeba ruszać.</p>""") + r"""
"""),
("Kiedy fork to zły wybór", r"""
<p>Łatwość migracji kusi, żeby traktować fork jako oczywisty wybór. Są jednak sytuacje, w których prowadzi w ślepy zaułek albo tylko odsuwa problem. Lepiej rozpoznać je przed migracją niż po niej.</p>
<table>
<thead><tr><th>Sytuacja</th><th>Dlaczego fork nie pomoże</th><th>Lepsza droga</th></tr></thead>
<tbody>
<tr><td>Potrzebujesz skalowania poziomego na tysiące instancji na sekundę</td><td>Fork ma tę samą architekturę: jedna relacyjna baza i blokady optymistyczne</td><td>Camunda 8</td></tr>
<tr><td>Chcesz silnika jako usługi w chmurze</td><td>Forki nie oferują własnego SaaS na poziomie Camunda 8</td><td>Camunda 8 SaaS</td></tr>
<tr><td>System opiera się na funkcjach z edycji Enterprise</td><td>Kod tych funkcji nigdy nie był otwarty, fork ma je tylko, jeśli napisał je sam</td><td>Sprawdź, co fork oferuje, albo zostań na Enterprise</td></tr>
<tr><td>Firma wymaga umowy wsparcia z producentem silnika</td><td>Przy Operatonie nie ma producenta, tylko firmy partnerskie</td><td>CIB seven z edycją płatną albo Camunda</td></tr>
<tr><td>Proces i tak przepisujesz od zera</td><td>Główną zaletą forka jest brak zmian, a tu zmieniasz wszystko</td><td>Wybór silnika od nowa</td></tr>
</tbody>
</table>
<p>Najczęściej przeoczany jest trzeci wiersz. Community Edition Camundy 7 nie zawierała części funkcji Cockpitu z edycji Enterprise ani narzędzia Optimize. Fork powstał z kodu CE, więc odziedziczył dokładnie to, co było w CE. Jeśli zespół przyzwyczaił się do funkcji Enterprise, musi sprawdzić, czy wybrany fork ma ich odpowiedniki, bo sam fakt migracji ich nie przyniesie.</p>
<ol>
<li><strong>Zrób listę funkcji, z których korzystasz.</strong> Nie tylko w kodzie, ale też w codziennej pracy operatorów: modyfikacja instancji z interfejsu, migracja wersji, raporty.</li>
<li><strong>Porównaj ją z ofertą forka.</strong> Moduł 10 pokazuje aplikacje webowe obu forków i to, co mają ponad Cockpit z CE.</li>
<li><strong>Policz koszt dwóch migracji.</strong> Jeśli za dwa lata i tak czeka cię Camunda 8, fork jest kosztem pośrednim. Bywa to dobry wydatek, ale powinien być świadomy.</li>
</ol>
""" + frame('warn', 'Uwaga', 'Fork nie naprawia problemów architektury', r"""<p>Jeśli system na Camundzie 7 ma kłopoty z wydajnością, blokadami albo rosnącą historią, po migracji na fork będzie je miał nadal. Fork zmienia nazwy i stos, a nie sposób działania silnika. Problemy warto rozwiązać przed migracją albo przynajmniej nie wiązać z nią nadziei na poprawę.</p>""") + r"""
"""),
("Fork jako most i plan kursu", r"""
<p>Migracja na fork nie musi być ostatnim krokiem. Często jest mostem: szybko zamyka problem braku poprawek, a decyzję o Camundzie 8 albo innym silniku pozwala podjąć spokojnie, z danymi zamiast pod presją. Żeby most był stabilny, trzeba pamiętać o dwóch rzeczach.</p>
<ol>
<li><strong>Im dłużej na forku, tym dalej od Camundy 7.</strong> Forki dodają funkcje, zmieniają biblioteki i własne tabele. Narzędzia migracji 7 → 8 od Camundy powstają z myślą o Camundzie 7. Jeśli planujesz dalszą drogę do Camundy 8, unikaj funkcji specyficznych dla forka tam, gdzie się da.</li>
<li><strong>Kod po migracji ma nowe nazwy pakietów.</strong> Przepisanie pakietów da się zrobić automatem w obie strony, więc to nie blokuje przyszłych decyzji, ale warto trzymać migrację w osobnych, czytelnych commitach.</li>
</ol>
<p>Przez cały kurs przeprowadzamy jedną aplikację. To typowy system zamówień na Spring Boot 3.5 i Camundzie 7.24.0 z bazą PostgreSQL, zbudowany tak, żeby zawierał wszystko, co w prawdziwych projektach sprawia kłopoty przy migracji:</p>
<table>
<thead><tr><th>Element aplikacji</th><th>Dlaczego jest w przykładzie</th><th>Moduł</th></tr></thead>
<tbody>
<tr><td>Delegat Javy jako bean Springa</td><td>Najczęstszy sposób integracji, zmiana pakietów</td><td>5, 6</td></tr>
<tr><td>Zmienna zapisana serializacją Javy</td><td>Nazwa klasy trafia do bazy</td><td>9</td></tr>
<tr><td>Zadanie użytkownika z timerem brzegowym</td><td>Instancje czekające w trakcie przełączenia</td><td>9</td></tr>
<tr><td>Zadanie zewnętrzne z workerem</td><td>Klient REST, który może zostać na starej bibliotece</td><td>10</td></tr>
<tr><td>Plugin silnika i plik w <code>META-INF/services</code></td><td>Miejsca, które automat przepisuje niepoprawnie albo wcale</td><td>5, 6</td></tr>
<tr><td>Testy z <code>camunda-bpm-assert</code></td><td>Testy też trzeba przenieść</td><td>11</td></tr>
</tbody>
</table>
<p>Każdy krok przeszliśmy naprawdę, na Operatonie i na CIB seven, a wyniki w lekcjach pochodzą z tych uruchomień. Kurs zakłada znajomość Camundy 7 na poziomie kursu Camunda 7 z tej strony: wiesz, czym jest delegat, job executor i tabele <code>ACT_RU</code>. Nie musisz znać żadnego z forków.</p>
"""),
],
quiz=[
("Jaka jest ostatnia wersja Camundy 7 Community Edition w Maven Central?", ["7.23.0", "7.24.0", "7.24.11", "7.25.0"], 1, "Lista wersji kończy się na 7.24.0 z października 2025; poprawki -ee są tylko dla Enterprise."),
("Co się dzieje z aplikacją na Camundzie 7.24.0 CE po końcu edycji?", ["Przestaje się uruchamiać", "Działa dalej, ale nie dostaje poprawek", "Przełącza się w tryb tylko do odczytu", "Wymaga licencji"], 1, "Koniec edycji to brak poprawek, nie wyłączenie silnika."),
("Do kiedy Camunda wspiera Camundę 7 Enterprise w ramach rozszerzonego wsparcia?", ["2027", "2030", "2032", "Bezterminowo"], 2, "Standardowe wsparcie do kwietnia 2030, rozszerzone do kwietnia 2032."),
("Dlaczego migracja na fork jest zwykle mniejsza niż na Camundę 8?", ["Bo forki mają lepszy modeler", "Bo fork zachowuje model działania, tabele i API Camundy 7", "Bo forki nie mają bazy danych", "Bo Camunda 8 nie obsługuje BPMN"], 1, "Silnik osadzony, delegaty, tabele ACT_ i REST API zostają."),
("Co zobaczyliśmy po uruchomieniu Operatona na bazie Camundy 7.24.0?", ["Pełną migrację schematu", "Brak zmian w schemacie i dodatkowy identyfikator instalacji", "Utratę definicji procesów", "Błąd zgodności"], 1, "act_ge_schema_log dalej pokazuje 7.24.0, doszedł operaton.installation.id."),
("Który fork zostawił prefiks właściwości camunda.bpm?", ["Operaton", "CIB seven", "Oba", "Żaden"], 1, "Operaton używa operaton.bpm, CIB seven zostawił camunda.bpm."),
("W której sytuacji fork jest złym wyborem?", ["Gdy chcesz szybko dostać poprawki bezpieczeństwa", "Gdy potrzebujesz silnika jako usługi w chmurze i skalowania poziomego", "Gdy masz aplikację na Spring Boot", "Gdy używasz delegatów Javy"], 1, "Fork ma architekturę Camundy 7; skali i SaaS daje Camunda 8."),
],
)
