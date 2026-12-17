import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm18_code.py'))
code = C['code']

M = dict(
n=18, t="Wdrożenie i monitoring", short="Wdrożenie", track="Produkcja i na koniec",
intro="Usługa z procesami Apache KIE to zwykła aplikacja Quarkusa, więc wdraża się ją jak każdą inną: jako JAR albo obraz kontenera, z sondami zdrowia dla orkiestratora i metrykami dla Prometheusa. Różnica polega na tym, że chcesz widzieć nie tylko pamięć i wątki, ale też instancje procesów: ile ruszyło, ile czeka, ile skończyło się błędem. W tym module budujemy obraz procesu płatności z poprzedniego modułu, podłączamy sondy, dodatek z metrykami procesów, Prometheusa i logi w formacie JSON, a przy okazji trafiamy na dwie niespodzianki w konfiguracji.",
lessons=[
("Obraz kontenera", r"""
<p>Po <code>mvn package</code> Quarkus składa aplikację w katalogu <code>target/quarkus-app</code>. To układ „fast-jar”: mały <code>quarkus-run.jar</code>, biblioteki w <code>lib/</code> i wygenerowany kod w <code>quarkus/</code>. Nasza usługa z procesem, REST-em, zarządzaniem procesami i metrykami waży 69 MB i ma 309 bibliotek. Do obrazu kopiujemy te katalogi osobno, żeby warstwa z bibliotekami nie zmieniała się przy każdej zmianie procesu:</p>
""" + code('dockerfile', C['DOCKERFILE']) + r"""
<p>Obraz można zbudować zwykłym <code>docker build</code>, ale wygodniej zrobić to w tym samym kroku co paczkę. Rozszerzenie <code>quarkus-container-image-docker</code> szuka pliku <code>src/main/docker/Dockerfile.jvm</code> i buduje z niego obraz, gdy włączysz właściwość <code>quarkus.container-image.build</code>:</p>
""" + code('xml', C['POM_IMAGE']) + code('text', C['BUILD']) + r"""
<table>
<thead><tr><th>Decyzja w Dockerfile</th><th>Powód</th></tr></thead>
<tbody>
<tr><td>Obraz bazowy z samym JRE 21</td><td>Kompilacja odbywa się w Mavenie, w kontenerze potrzebne jest tylko środowisko uruchomieniowe</td></tr>
<tr><td><code>USER 1001</code></td><td>Proces nie działa jako root, czego wymaga wiele klastrów Kubernetesa i OpenShift</td></tr>
<tr><td><code>-XX:MaxRAMPercentage=75</code></td><td>JVM liczy stertę od limitu kontenera, a nie od pamięci całego hosta</td></tr>
<tr><td><code>exec java</code></td><td>Java staje się procesem numer 1 i dostaje sygnał zatrzymania od Dockera</td></tr>
</tbody>
</table>
<p>Kontener z limitem 512 MB wystartował w 1,7 sekundy i po kilku instancjach zajmował 138 MB. Proces numer 1 to rzeczywiście Java z opcją pamięci, co pokazuje ostatnie polecenie.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Twoja usługa jest silnikiem</b></div><p>W Camundzie 8 wdrażasz klaster Zeebe z Operate, Tasklistem i Elasticsearchem, a procesy trafiają do niego jako pliki BPMN. W Apache KIE nie ma osobnego serwera: obraz zawiera skompilowany proces i silnik w jednym, a skalowanie to kolejne repliki tej samej usługi ze wspólną bazą, o czym był moduł 13. Nowa wersja procesu oznacza nowy obraz.</p></aside>
"""),
("Sondy zdrowia", r"""
<p>Orkiestrator musi wiedzieć, czy usługa żyje i czy może przyjmować ruch. Rozszerzenie SmallRye Health dodaje endpointy <code>/q/health/live</code> i <code>/q/health/ready</code>, a silnik procesów rejestruje w nich własne sprawdzenie:</p>
""" + code('xml', C['POM_HEALTH']) + code('text', C['HEALTH']) + r"""
<p>Sprawdzenie <code>Processes</code> wymienia procesy wczytane przez silnik razem z wersjami. Pojawia się zarówno w sondzie żywotności, jak i gotowości. Gdy dodasz trwałość w PostgreSQL, dochodzi sprawdzenie połączeń z bazą. W module 13 zatrzymana baza dawała odpowiedź 503 ze stanem <code>DOWN</code>, a po jej uruchomieniu usługa sama wracała do <code>UP</code>.</p>
<p>W Kubernetesie podpinasz oba endpointy jako sondy:</p>
""" + code('yaml', C['PROBES']) + r"""
<ol>
<li><strong>Sonda gotowości decyduje o ruchu.</strong> Gdy baza jest niedostępna, replika wypada z serwisu i nie przyjmuje startów procesów, które i tak skończyłyby się błędem 500.</li>
<li><strong>Sonda żywotności decyduje o restarcie.</strong> Restart nie naprawi niedostępnej bazy, dlatego nie warto, żeby jej awaria powodowała zabijanie kolejnych podów.</li>
<li><strong>Limit pamięci łączy się z opcją JVM.</strong> Przy 512 MB i 75 procentach sterta może urosnąć do około 384 MB, a reszta zostaje na metaprzestrzeń i wątki.</li>
</ol>
<div class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Zielona sonda nie znaczy, że procesy idą</b></div><p>Sprawdzenie <code>Processes</code> mówi tylko, że definicje są wczytane. Nie wie o instancjach w błędzie, zawieszonych timerach ani zadaniach, na które nikt nie reaguje. Do tego potrzebne są metryki z następnej lekcji.</p></div>
"""),
("Metryki procesów", r"""
<p>Metryki instancji dodaje dodatek <code>kie-addons-quarkus-monitoring-prometheus</code>. Rejestruje słuchacza zdarzeń procesu i wystawia liczniki przez Micrometer pod <code>/q/metrics</code>. Pierwsza próba dodania go do naszej usługi zakończyła się błędem budowania:</p>
""" + code('text', C['REST_CLASH']) + r"""
<p>Dodatek w wersji 10.2.0 zależy od klasycznego RESTEasy, a usługa używała nowego Quarkus REST. Wykluczenie tej zależności też nie pomaga, bo dodatek korzysta z jej klas i budowanie kończy się brakiem klasy <code>QuarkusRestPathTemplate</code>. Działa tylko przejście całej usługi na klasyczny stos, tak jak w oficjalnym przykładzie <code>process-monitoring-quarkus</code>:</p>
""" + code('xml', C['POM_METRICS']) + r"""
<p>Po kilku startach procesu, jednym zadaniu zakończonym przez użytkownika, jednym przerwaniu i jednym starcie bez kwoty metryki wyglądają tak:</p>
""" + code('text', C['METRICS']) + r"""
<table>
<thead><tr><th>Metryka</th><th>Typ</th><th>Co pokazała</th></tr></thead>
<tbody>
<tr><td><code>kogito_process_instance_started_total</code></td><td>licznik</td><td>4 starty; start zakończony błędem 500 nie został policzony</td></tr>
<tr><td><code>kogito_process_instance_running_total</code></td><td>wskaźnik</td><td>0, choć instancja w błędzie wciąż była na liście <code>GET /payment</code></td></tr>
<tr><td><code>kogito_process_instance_completed_total</code></td><td>licznik</td><td>Osobne serie dla <code>Completed</code> i <code>Aborted</code></td></tr>
<tr><td><code>kogito_process_instance_duration_seconds</code></td><td>podsumowanie</td><td>Czas od startu do końca; 6,66 s to instancja czekająca na decyzję</td></tr>
<tr><td><code>kogito_process_instance_error_total</code></td><td>licznik</td><td>Błędy z treścią wyjątku w etykiecie</td></tr>
<tr><td><code>kogito_work_item_duration_seconds</code></td><td>podsumowanie</td><td>Czas zadań, osobno dla handlera <code>charge</code> i zadania <code>ManualCheck</code></td></tr>
</tbody>
</table>
<div class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Komunikat wyjątku jako etykieta</b></div><p>Metryka błędów ma etykietę <code>error_message</code> z pełną treścią wyjątku. Każdy inny komunikat tworzy w Prometheusie nową serię czasową. Jeśli wyjątki zawierają identyfikatory zamówień albo kwoty, liczba serii rośnie razem z ruchem. Rzucaj wyjątki o stałej treści, a szczegóły zapisuj w logu.</p></div>
<p>Do tego dochodzą zwykłe metryki JVM i HTTP z Micrometera, które mają przedrostki <code>jvm_</code>, <code>http_server_</code> i <code>process_</code>. Te ostatnie dotyczą procesu systemowego Javy, a nie procesów BPMN.</p>
"""),
("Prometheus i dashboardy", r"""
<p>Prometheus pobiera metryki z usługi co kilka sekund. Wystarczy wskazać mu ścieżkę <code>/q/metrics</code> zamiast domyślnej <code>/metrics</code>:</p>
""" + code('yaml', C['PROM_YML']) + code('text', C['PROM_RUN']) + r"""
<p>Zapytanie zrobione po dwóch kolejnych płatnościach w nowym kontenerze zwróciło trzy zakończone instancje. Prometheus w wersji 3.17.0 pobierał dane z kontenera usługi przez wspólną sieć Dockera.</p>
<p>Dodatek przygotowuje też dashboardy Grafany. Podczas budowania generuje jeden dashboard dla każdego procesu i jeden zbiorczy, a usługa udostępnia ich listę:</p>
""" + code('text', C['DASH']) + r"""
<p>README przykładu podaje katalog <code>target/resources/dashboards</code>, ale w wersji 10.2.0 pliki trafiły do zasobów aplikacji, jak wyżej. Dashboard procesu ma pięć paneli z takimi zapytaniami:</p>
""" + code('text', C['PANELS']) + r"""
<ol>
<li><strong>Panel zakończonych sumuje oba stany.</strong> Zapytanie bierze <code>sum</code> bez podziału na <code>process_state</code>, więc przerwane instancje liczą się razem z udanymi. Warto dodać własny panel z <code>sum by (process_state)</code>.</li>
<li><strong>Panel SLA potrzebuje terminów w modelu.</strong> W procesie bez terminu SLA metryka <code>kogito_process_instance_sla_violated_total</code> w ogóle nie pojawiła się pod <code>/q/metrics</code>, więc panel jest pusty.</li>
<li><strong>Brakuje panelu błędów.</strong> Metryka <code>kogito_process_instance_error_total</code> nie ma panelu, a to ona mówi najwięcej o kłopotach. Alert na jej przyrost jest pierwszą rzeczą do dodania.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Metryki silnika zamiast metryk usługi</b></div><p>Zeebe wystawia metryki brokera: partycje, eksport, backpressure, a Operate pokazuje liczby instancji i incydentów bez dodatkowej konfiguracji. W Apache KIE metryki procesów dochodzą jako dodatek do Twojej usługi, a przegląd instancji w błędzie daje Data Index z konsolą z modułów 14 i 15.</p></aside>
"""),
("Logi", r"""
<p>Bez żadnej konfiguracji logi usługi mają nietypowy format z kreskami pionowymi. Ustawia go plik konfiguracyjny ukryty w jednym z modułów Kogito:</p>
""" + code('properties', C['LOG_DEFAULTS']) + r"""
<p>Trzecie pole to identyfikator instancji procesu z MDC. Silnik ustawia go na czas wykonywania instancji, więc błędy węzłów mają go od razu, a logi startowe zostawiają puste miejsce:</p>
""" + code('text', C['LOG_PLAIN']) + r"""
<p>Ten sam plik powoduje ostrzeżenie przy każdym starcie, bo używa przestarzałej nazwy właściwości. Obok niego pojawia się drugie, o nieznanym kluczu <code>kogito.faultToleranceEnabled</code>. To właściwość czasu budowania, którą znamy z modułu 4: w momencie budowania usuwa <code>@Retry</code>, a w czasie działania Quarkus już jej nie rozpoznaje. Oba ostrzeżenia można zignorować:</p>
""" + code('text', C['LOG_WARN']) + r"""
<p>Systemy zbierające logi, takie jak Loki, Elasticsearch czy CloudWatch, wolą JSON. Po dodaniu rozszerzenia <code>quarkus-logging-json</code> konsola dalej pisała tekst, bo moduł Kogito wyłącza JSON. Trzeba go włączyć jawnie, najprościej zmienną środowiskową kontenera:</p>
""" + code('xml', C['POM_JSON']) + code('text', C['JSON_RUN']) + code('json', C['LOG_JSON']) + r"""
<p>Identyfikator instancji trafia do pola <code>mdc.processInstanceId</code>, więc w systemie logów możesz wyszukać wszystko, co dotyczyło jednej instancji. To ten sam identyfikator, który pokazuje konsola i Data Index.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Trzy sygnały, trzy pytania</b></div><p>Sonda zdrowia odpowiada na pytanie, czy usługa może przyjmować ruch. Metryki mówią, czy procesy idą: ile startuje, ile kończy się błędem, jak długo trwają zadania. Logi z identyfikatorem instancji wyjaśniają, co poszło nie tak w konkretnym przypadku. Brak któregokolwiek z tych sygnałów oznacza, że o problemie dowiesz się od użytkownika.</p></aside>
"""),
],
quiz=[
("Co zawiera obraz usługi z procesami Apache KIE?", ["Same pliki BPMN dla zewnętrznego serwera", "Skompilowany proces razem z silnikiem w jednej aplikacji", "Tylko klienta REST", "KIE Server"], 1, "Nowa wersja procesu oznacza nowy obraz."),
("Po co opcja -XX:MaxRAMPercentage=75 w kontenerze?", ["Przyspiesza start", "Sterta jest liczona od limitu pamięci kontenera", "Wyłącza GC", "Włącza metryki"], 1, "Przy limicie 512 MB sterta może urosnąć do około 384 MB."),
("Co sprawdza check Processes w /q/health?", ["Instancje w błędzie", "Wczytane definicje procesów i ich wersje", "Zaległe timery", "Połączenie z Data Index"], 1, "Nie wie nic o stanie instancji."),
("Dlaczego dodanie kie-addons-quarkus-monitoring-prometheus zepsuło budowanie?", ["Brak Micrometera", "Dodatek ciągnie klasyczny RESTEasy, który koliduje z Quarkus REST", "Zła wersja Javy", "Brak Prometheusa"], 1, "Trzeba przejść na quarkus-resteasy-jackson."),
("Czym grozi etykieta error_message w metryce błędów?", ["Niczym", "Nową serią czasową dla każdego innego komunikatu wyjątku", "Utratą logów", "Wyłączeniem sondy"], 1, "Komunikaty z identyfikatorami mnożą serie w Prometheusie."),
("Co pokazuje panel zakończonych instancji w wygenerowanym dashboardzie?", ["Tylko udane", "Sumę stanów Completed i Aborted", "Tylko przerwane", "Instancje w błędzie"], 1, "Zapytanie nie dzieli serii po process_state."),
("Jak włączyć logi JSON w usłudze z Kogito?", ["Wystarczy dodać quarkus-logging-json", "Dodać rozszerzenie i ustawić quarkus.log.console.json.enabled=true", "Zmienić format w Dockerfile", "Nie da się"], 1, "Moduł Kogito domyślnie wyłącza JSON na konsoli."),
],
)
