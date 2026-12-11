import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm14_code.py'))
code = C['code']

M = dict(
n=14, t="Spring Boot i silnik aplikacji", short="Spring Boot", track="Integracje",
intro="Flowable osadzony w aplikacji Spring Boot: startery i ustawienia, kilka silników w jednej aplikacji i wspólna transakcja, automatyczne wdrażanie i to, jak zmiana jednego pliku podbija wersje wszystkich procesów, silnik aplikacji, własne źródło użytkowników i grup zamiast tabel IDM oraz Actuator.",
lessons=[
("Startery i ustawienia", r"""
<p>Flowable dostarcza startery Spring Boot w dwóch rozmiarach. Pełny starter uruchamia wszystkie silniki, a startery cząstkowe tylko jeden z nich razem z tym, czego ten silnik potrzebuje. W poprzednich modułach używaliśmy pełnego, bo kurs dotyka wszystkich silników. W aplikacji, która ma tylko procesy, mniejszy starter oznacza mniej tabel, mniej wątków i szybszy start.</p>
<table>
<thead><tr><th>Starter</th><th>Co uruchamia</th></tr></thead>
<tbody>
<tr><td><code>flowable-spring-boot-starter</code></td><td>Wszystkie silniki: procesy, sprawy, decyzje, zdarzenia, aplikacje, IDM</td></tr>
<tr><td><code>flowable-spring-boot-starter-process</code></td><td>Silnik procesów (z IDM i rejestrem zdarzeń, których używa)</td></tr>
<tr><td><code>flowable-spring-boot-starter-cmmn</code></td><td>Silnik spraw</td></tr>
<tr><td><code>flowable-spring-boot-starter-dmn</code></td><td>Silnik decyzji</td></tr>
<tr><td><code>flowable-spring-boot-starter-app</code></td><td>Silnik aplikacji z silnikami, którymi zarządza</td></tr>
<tr><td><code>flowable-spring-boot-starter-rest</code></td><td>Wszystko powyżej plus interfejsy REST z modułu 13</td></tr>
</tbody>
</table>
<p>Ustawienia mają przedrostek <code>flowable.</code>, a ustawienia konkretnego silnika dodatkowo jego nazwę, na przykład <code>flowable.cmmn.</code>. Najważniejsze z nich w jednym pliku:</p>
""" + code('yaml', C['YAML']) + r"""
<table>
<thead><tr><th>Ustawienie</th><th>Domyślnie</th><th>Znaczenie</th></tr></thead>
<tbody>
<tr><td><code>database-schema-update</code></td><td><code>true</code></td><td>Silnik tworzy i aktualizuje tabele przy starcie. Moduł 18 wraca do tego przy produkcji.</td></tr>
<tr><td><code>history-level</code></td><td><code>audit</code></td><td>Ile historii zapisywać. Moduł 16 pokazuje różnice.</td></tr>
<tr><td><code>process-definition-location-prefix</code></td><td><code>classpath*:/processes/</code></td><td>Skąd brać procesy do automatycznego wdrożenia. Odpowiedniki dla innych silników to <code>cases/</code>, <code>dmn/</code>, <code>eventregistry/</code>, <code>apps/</code>.</td></tr>
<tr><td><code>check-process-definitions</code></td><td><code>true</code></td><td>Czy w ogóle wdrażać procesy przy starcie.</td></tr>
<tr><td><code>flowable.&lt;silnik&gt;.enabled</code></td><td><code>true</code></td><td>Wyłącza cały silnik, jego tabele i wątki.</td></tr>
<tr><td><code>async-executor-activate</code></td><td><code>true</code></td><td>Czy ten węzeł wykonuje joby asynchroniczne i timery.</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Ten sam pomysł, inne domyślne</b></div><p>Starter Camundy 7 ma podobne ustawienia pod przedrostkiem <code>camunda.bpm.</code>, ale domyślny poziom historii to tam <code>full</code>. Przenosząc aplikację, sprawdź, czy raporty i zapytania o historię nie zakładają danych, których Flowable przy <code>audit</code> nie zapisuje.</p></aside>
"""),
("Kilka silników w jednej aplikacji", r"""
<p>Pełny starter tworzy sześć silników. Każdy jest osobnym beanem Springa z własnymi serwisami, ale wszystkie korzystają z jednego źródła danych i jednego menedżera transakcji. Silniki procesów i spraw mają też osobne wykonawcy jobów, więc w logach i w zrzucie wątków zobaczysz dwie pule. Po wyłączeniu silników, których aplikacja nie używa, w bazie zostaje mniej niż połowa tabel:</p>
""" + code('text', C['ENGINES']) + r"""
<h4>Wspólna transakcja</h4>
<p>Wywołania serwisów Flowable dołączają się do transakcji Springa, jeśli taka jest otwarta. Start procesu w metodzie z <code>@Transactional</code> zostanie wycofany razem z resztą, gdy metoda rzuci wyjątek. W teście wyjątek rzucony po starcie zostawił zero instancji w bazie. To jedna z największych zalet osadzenia silnika: zapis zamówienia i start jego procesu dzieją się atomowo, bez dodatkowych mechanizmów.</p>
""" + code('java', C['TX']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Transakcja kończy się na granicy asynchronicznej</b></div><p>Atomowość obejmuje tylko część procesu do pierwszego elementu asynchronicznego, zadania użytkownika albo zdarzenia przechwytującego. To, co dzieje się później, wykonuje wykonawca jobów w osobnych transakcjach, tak jak w module 8. Wyjątek w Twojej metodzie wycofa start procesu, ale nie cofnie pracy, którą job wykonał kilka sekund później.</p></aside>
<h4>Dostrajanie konfiguracji</h4>
<p>Nie wszystko da się ustawić w pliku YAML. Do pozostałych opcji służy bean typu <code>EngineConfigurationConfigurer</code> z typem konfiguracji konkretnego silnika. Starter wywołuje go przed zbudowaniem silnika, więc możesz zmienić dowolne pole konfiguracji. Przykład z następnej lekcji:</p>
""" + code('java', C['CONFIGURER']) + r"""
"""),
("Automatyczne wdrażanie i wersje", r"""
<p>Przy każdym starcie starter zbiera pliki z katalogów zasobów i wdraża je jako jedno wdrożenie o nazwie <code>SpringBootAutoDeployment</code>. Silnik porównuje nowe wdrożenie z ostatnim o tej samej nazwie i tworzy nowe tylko wtedy, gdy coś się zmieniło. Test z dwoma procesami i kolejnymi restartami aplikacji pokazał, co to oznacza w praktyce:</p>
""" + code('text', C['DEPLOY_LOG']) + r"""
<ol>
<li>Restart bez zmian nie tworzy nowych wersji. Tak powinno być i tak jest.</li>
<li>Zmiana jednego pliku tworzy nowe wdrożenie ze wszystkimi plikami, więc nową wersję dostaje każdy proces, także ten, którego nikt nie dotykał. W historii wersji <code>refund</code> pojawia się wersja 2 identyczna z wersją 1.</li>
<li>Tryb <code>single-resource</code> wdraża każdy plik osobno. Nową wersję dostaje tylko zmieniony proces. Przełączenie trybu raz podbija wszystkie wersje, bo zmieniają się nazwy wdrożeń.</li>
</ol>
<p>Domyślne zachowanie przeszkadza, gdy wersje procesów coś znaczą: migracje instancji z modułu 17, raporty po wersjach, porównania. Tryb ustawia się przez <code>EngineConfigurationConfigurer</code> z poprzedniej lekcji, bo w pliku ustawień go nie ma.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Wersja to wdrożenie, nie zmiana w pliku</b></div><p>Numer wersji procesu mówi, ile razy definicję wdrożono, a nie ile razy ją zmieniono. Jeśli potrzebujesz w procesie własnej wersji biznesowej, dodaj ją jako atrybut albo w nazwie i nie wnioskuj o zmianach z samego numeru.</p></aside>
<h4>Kilka węzłów naraz</h4>
<p>Gdy kilka instancji aplikacji startuje jednocześnie na tej samej bazie, każda próbuje wdrożyć zasoby. Do tego służą ustawienia <code>flowable.auto-deployment.use-lock</code> (domyślnie wyłączone) i <code>lock-wait-time</code>: węzeł bierze blokadę w bazie, wdraża i zwalnia ją, a pozostałe czekają. W produkcji z kilkoma węzłami warto je włączyć albo wdrażać modele osobnym krokiem w potoku, a nie przy starcie aplikacji.</p>
"""),
("Silnik aplikacji", r"""
<p>Silnik aplikacji (app engine) grupuje modele w jedną całość. Definicja aplikacji to mały plik JSON z kluczem i nazwą, spakowany razem z procesami, sprawami i decyzjami w archiwum <code>.zip</code> albo <code>.bar</code>. Starter wdraża archiwa z katalogu <code>apps/</code>.</p>
""" + code('json', C['APP_JSON']) + code('text', C['APP_ZIP']) + r"""
<p>Po wdrożeniu powstaje wdrożenie aplikacji i wdrożenia podrzędne w silnikach procesów i spraw. Każde z nich wskazuje wdrożenie aplikacji jako rodzica:</p>
""" + code('text', C['APP_LOG']) + r"""
<p>Dzięki temu modele jednej aplikacji można odnaleźć razem, niezależnie od silnika, w którym leżą:</p>
""" + code('java', C['APP_QUERY']) + r"""
<table>
<thead><tr><th>Kiedy pomaga</th><th>Kiedy jest zbędny</th></tr></thead>
<tbody>
<tr><td>Kilka zespołów lub domen w jednym silniku, każda z własnym zestawem modeli</td><td>Jedna aplikacja Spring Boot z kilkoma procesami w <code>processes/</code></td></tr>
<tr><td>Modele, które muszą być wdrażane razem, na przykład sprawa i procesy, które wywołuje</td><td>Modele wdrażane niezależnie, każdy w swoim tempie</td></tr>
<tr><td>Narzędzia, które pokazują użytkownikom listę aplikacji (tak działają produkty komercyjne Flowable)</td><td>Brak interfejsu, który z tej grupy korzysta</td></tr>
</tbody>
</table>
<p>Silnik aplikacji nie zmienia wykonania. Proces z archiwum działa tak samo jak proces wdrożony osobno, a wersjonowanie zachowuje się jak w poprzedniej lekcji: zmiana jednego modelu w archiwum daje nowe wdrożenie całej aplikacji.</p>
"""),
("Własne źródło użytkowników i grup", r"""
<p>W module 7 zapytanie o zadania kandydata szukało grup użytkownika w tabelach silnika IDM. W prawdziwej firmie użytkownicy i grupy żyją w LDAP, Keycloaku albo systemie kadrowym, a kopiowanie ich do tabel Flowable szybko się rozjeżdża. Są trzy drogi, a wybór zależy od tego, ile kodu korzysta z grup.</p>
<h4>Wyłączenie IDM</h4>
<p>Najprostsze jest wyłączenie silnika IDM. Zadania, procesy i przypisania działają dalej, bo kandydaci to tylko teksty w tabeli powiązań. Przestaje działać to, co szuka grup użytkownika:</p>
""" + code('text', C['IDM_OFF']) + r"""
<p>Zapytanie nie zgłasza błędu, tylko zwraca zero, więc łatwo przeoczyć tę zmianę. Aplikacja musi wtedy sama podać grupy w zapytaniu. Grupy zwykle są już w kontekście Spring Security:</p>
""" + code('java', C['GROUPS_IN']) + r"""
<p>W teście z wyłączonym IDM to zapytanie znalazło zadanie z <code>candidateGroups="sales"</code> dla Anny, a dla Piotra nie. To dobra droga, gdy z zadań korzysta jedna aplikacja, która i tak zna zalogowanego użytkownika.</p>
<h4>Własna implementacja usługi tożsamości</h4>
<p>Jeśli grupy mają działać wszędzie, także w zapytaniach z REST i w kodzie, którego nie kontrolujesz, podmień usługę tożsamości silnika IDM. Zapytanie o zadania kandydata pyta ją o grupy użytkownika metodą <code>createGroupQuery().groupMember(...)</code>, więc wystarczy, że to jedno zapytanie zwróci grupy z katalogu firmy:</p>
""" + code('java', C['DIRECTORY']) + code('java', C['DIRECTORY_CFG']) + code('text', C['DIRECTORY_LOG']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Katalog jest pytany przy każdym zapytaniu</b></div><p>W teście jedno wyszukanie zadań wywołało zapytanie o grupy dwa razy. Silnik nie przechowuje wyniku, więc katalog dostaje ruch proporcjonalny do liczby odświeżeń listy zadań. Przy LDAP albo zdalnym API dodaj pamięć podręczną z krótkim czasem życia. Flowable ma też gotową integrację z LDAP (ustawienia <code>flowable.idm.ldap.*</code>), która działa w ten sam sposób.</p></aside>
<h4>Spring Security a użytkownik silnika</h4>
<p>Gdy w aplikacji jest Spring Security, starter podłącza jego kontekst do silnika. Identyfikator zalogowanego użytkownika trafia tam, gdzie silnik zapisuje autora, na przykład do <code>startUserId</code> instancji:</p>
""" + code('java', C['SEC']) + r"""
"""),
("Actuator", r"""
<p>Starter dodaje do Spring Boot Actuator dwie rzeczy: wersję Flowable w endpointcie <code>info</code> i własny endpoint <code>flowable</code> ze statystykami silnika procesów. Trzeba go wystawić jawnie, jak każdy endpoint poza <code>health</code>:</p>
""" + code('yaml', C['ACT_YAML']) + code('text', C['ACT_OUT']) + r"""
<p>Endpoint liczy dane zapytaniami do bazy przy każdym wywołaniu i zwraca listy z wpisem dla każdej wersji każdej definicji. Przy kilkuset wersjach odpowiedź robi się długa, a zapytania kosztowne, więc nie odpytuj go co kilka sekund z systemu monitoringu.</p>
<table>
<thead><tr><th>Do czego</th><th>Czego użyć</th></tr></thead>
<tbody>
<tr><td>Czy aplikacja żyje i ma bazę</td><td><code>/actuator/health</code></td></tr>
<tr><td>Która wersja Flowable i schematu bazy</td><td><code>/actuator/info</code></td></tr>
<tr><td>Szybki rzut oka na wdrożone definicje i liczby instancji</td><td><code>/actuator/flowable</code></td></tr>
<tr><td>Metryki w czasie, alerty na martwe joby</td><td>Własne mierniki Micrometer, pokazane w module 18</td></tr>
</tbody>
</table>
<p>Pamiętaj o lekcji o bezpieczeństwie z modułu 13. Endpointy <code>env</code>, <code>beans</code> czy <code>threaddump</code> pokazują sekrety i budowę aplikacji. Wystawiaj tylko to, czego używa monitoring, i chroń Actuator tak samo jak resztę API.</p>
"""),
],
quiz=[
("Który starter wybrać dla aplikacji, która ma tylko procesy BPMN?", ["flowable-spring-boot-starter", "flowable-spring-boot-starter-process", "flowable-spring-boot-starter-rest", "flowable-spring-boot-starter-app"], 1, "Mniej silników to mniej tabel i wątków."),
("Co się stało z instancją procesu, gdy metoda transakcyjna rzuciła wyjątek po jej starcie?", ["Została w bazie", "Została wycofana razem z transakcją", "Trafiła do martwych jobów", "Została zawieszona"], 1, "Silnik dołącza się do transakcji Springa."),
("Co dzieje się domyślnie po zmianie jednego z dwóch plików BPMN i restarcie?", ["Nowa wersja tylko zmienionego procesu", "Nowa wersja obu procesów", "Brak nowych wersji", "Błąd wdrożenia"], 1, "Wszystkie pliki trafiają do jednego nowego wdrożenia."),
("Jak sprawić, by nową wersję dostał tylko zmieniony proces?", ["flowable.deployment-name", "Tryb single-resource ustawiony przez EngineConfigurationConfigurer", "check-process-definitions=false", "Nie da się"], 1, "Każdy plik jest wtedy osobnym wdrożeniem."),
("Jak powiązane są modele z archiwum aplikacji?", ["Nijak", "Ich wdrożenia mają wdrożenie aplikacji jako rodzica", "Mają ten sam klucz", "Są w jednej tabeli"], 1, "Zapytanie parentDeploymentId znajduje je razem."),
("Co zwraca taskCandidateUser po wyłączeniu IDM, gdy zadanie ma tylko grupę kandydatów?", ["Wyjątek", "Zero zadań, bez błędu", "Wszystkie zadania", "Zadanie, bo grupa jest w tabeli"], 1, "Silnik nie zna grup użytkownika, więc nic nie pasuje."),
("Gdzie podpiąć grupy z katalogu firmy, żeby działały we wszystkich zapytaniach?", ["W CandidateManager silnika procesów", "W usłudze tożsamości IDM, przez createGroupQuery", "W definicji procesu", "W Actuatorze"], 1, "Zapytanie o zadania pyta usługę IDM o grupy użytkownika; w teście podmiana CandidateManager nic nie zmieniła."),
],
)
