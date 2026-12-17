import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm03_code.py'))
code = C['code']

M = dict(
n=3, t="Uruchomienie", short="Uruchomienie", track="Podstawy",
intro="W tym module budujemy usługę z procesem od pustego katalogu, bez gotowego przykładu: najpierw na Quarkusie, potem na Spring Boot. Pokazujemy minimalny pom.xml, najprostszy model BPMN napisany ręcznie, wygenerowane REST API z OpenAPI, tryb deweloperski z przeładowaniem modelu w półtorej sekundy oraz narzędzia do rysowania procesów. Po drodze trafiliśmy na dwie pułapki, które zatrzymują start projektu, i obie opisujemy razem z rozwiązaniem.",
lessons=[
("Projekt Quarkus od zera", r"""
<p>Najmniejsza usługa z procesem potrzebuje trzech plików: <code>pom.xml</code>, modelu BPMN i (na razie pustego) <code>application.properties</code>. Model kładziemy w zasobach, w katalogu odpowiadającym pakietowi Javy:</p>
""" + code('text', C['LAYOUT']) + r"""
<p>W <code>pom.xml</code> importujemy dwie listy wersji, Quarkusa i Kogito, a zależności są tylko trzy:</p>
""" + code('xml', C['POM']) + r"""
<table>
<thead><tr><th>Zależność</th><th>Po co</th></tr></thead>
<tbody>
<tr><td><code>jbpm-quarkus</code></td><td>Silnik procesów i generator kodu dla BPMN. Wariant <code>jbpm-with-drools-quarkus</code> z modułu 1 dodaje do tego reguły, DMN i PMML; bierzemy go dopiero, gdy proces korzysta z reguł albo decyzji</td></tr>
<tr><td><code>quarkus-rest-jackson</code></td><td>Serwer REST i serializacja JSON, na których stoi wygenerowane API</td></tr>
<tr><td><code>quarkus-smallrye-openapi</code></td><td>Opis API pod <code>/q/openapi</code> i Swagger UI w trybie deweloperskim</td></tr>
</tbody>
</table>
<p>Wtyczka <code>quarkus-maven-plugin</code> z <code>extensions</code> ustawionym na <code>true</code> uruchamia przy budowaniu generator Kogito, więc nie trzeba dodawać żadnej osobnej wtyczki. Gotowa aplikacja w <code>target/quarkus-app</code> zajęła 59 MB razem z 245 bibliotekami.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Podobnie jak starter Spring Boot, ale bez bazy</b></div><p>Projekt z Camundą 7 w Spring Boot też zaczyna się od jednej zależności startera, ale od razu potrzebuje źródła danych, choćby H2 w pamięci. Tutaj usługa wystartuje bez żadnej bazy, bo stan trzyma w pamięci, co widzieliśmy w module 2.</p></aside>
"""),
("Pierwszy model napisany ręcznie", r"""
<p>Zwykle proces rysuje się w edytorze, ale raz warto napisać go ręcznie, żeby zobaczyć, czego jBPM naprawdę potrzebuje. Oto cała część wykonywalna pliku <code>hello.bpmn</code>, bez sekcji z układem diagramu:</p>
""" + code('xml', C['BPMN']) + r"""
<ol>
<li><strong>Zmienne procesu to elementy <code>property</code>.</strong> Każda wskazuje <code>itemDefinition</code> z typem, tu <code>String</code>. Z nich powstaje model danych i to one są polami JSON w REST API.</li>
<li><strong>Skrypt jest w Javie.</strong> <code>scriptFormat</code> wskazuje Javę, a w skrypcie zmienne procesu są dostępne pod swoimi nazwami do odczytu, zapisuje się je przez <code>kcontext.setVariable</code>.</li>
<li><strong>Atrybuty <code>drools:</code> są opcjonalne.</strong> <code>drools:packageName</code> wybiera pakiet wygenerowanych klas. Usunęliśmy go na próbę: usługa nadal się zbudowała, ale klasy trafiły do pakietu <code>org.drools.bpmn2</code>, a wersja procesu przyjęła domyślne „1.0”.</li>
</ol>
<p>Po zbudowaniu i uruchomieniu proces odpowiada od razu:</p>
""" + code('text', C['RUN']) + r"""
<p>Generator utworzył 16 plików: siedem dla samego procesu w pakiecie <code>com.example</code> i dziewięć wspólnych klas aplikacji w <code>org.kie.kogito.app</code>:</p>
""" + code('text', C['GENERATED']) + r"""
<p>Rozszerzenie OpenAPI pokazuje, jakie API dostał proces bez jednej linijki kodu REST:</p>
""" + code('text', C['OPENAPI']) + r"""
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Identyfikator procesu to adres API</b></div><p>Atrybut <code>id</code> procesu staje się ścieżką REST (<code>/hello</code>) i nazwą klas. Zmiana identyfikatora to zmiana publicznego API usługi, więc warto wybrać go starannie od początku i trzymać się prostych nazw bez kropek i spacji.</p></aside>
"""),
("Tryb deweloperski", r"""
<p>Quarkus ma tryb deweloperski (<code>mvn quarkus:dev</code>), w którym zmiana pliku jest widoczna przy następnym żądaniu, bez ręcznego budowania. Przy pierwszej próbie usługa w ogóle nie wystartowała:</p>
""" + code('text', C['DEV_FAIL']) + r"""
<p>W trybie deweloperskim Kogito uruchamia w kontenerze Data Index (Dev Service), żeby można było od razu przeglądać instancje. W wersji 10.2.0 domyślny obraz ma tag <code>10.2</code>, którego w Docker Hub nie ma, opublikowano tylko <code>10.2.0</code>. Wystarczy wskazać obraz jawnie albo wyłączyć Dev Service:</p>
""" + code('properties', C['DEV_FIX']) + r"""
""" + code('text', C['DEV_OK']) + r"""
<p>Pierwszy start trwał 24 sekundy, bo pobierał obraz. Potem zmieniliśmy w modelu powitanie i wysłaliśmy żądanie:</p>
""" + code('text', C['RELOAD']) + r"""
<ol>
<li><strong>Przeładowanie trwało 1,6 sekundy.</strong> Quarkus zauważył zmianę pliku BPMN, ponownie wygenerował kod i podmienił aplikację przy pierwszym żądaniu.</li>
<li><strong>Dziennik przebiegu.</strong> W trybie deweloperskim <code>DevModeWorkflowLogger</code> wypisuje każdy węzeł i każdą zmianę zmiennej. To najszybszy sposób, żeby zobaczyć, którędy poszedł proces.</li>
<li><strong>Data Index działa obok.</strong> Pod portem 8180 można od razu zadać zapytanie GraphQL i zobaczyć zakończoną instancję. Dev UI pod <code>/q/dev-ui</code> i Swagger UI pod <code>/q/swagger-ui</code> są dostępne tylko w tym trybie.</li>
</ol>
<p>Na koniec celowo zrobiliśmy literówkę w skrypcie. Zamiast błędu w trakcie działania dostaliśmy stronę błędu i dokładny komunikat walidacji:</p>
""" + code('text', C['TYPO']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Tryb deweloperski wymaga Dockera</b></div><p>Dev Service startuje przez Testcontainers, więc bez działającego Dockera albo Podmana tryb deweloperski nie wystartuje nawet z poprawnym tagiem obrazu. Na komputerze bez kontenerów ustaw <code>quarkus.kogito.devservices.enabled=false</code>; proces działa wtedy tak samo, tylko bez Data Index.</p></aside>
"""),
("Ta sama usługa na Spring Boot", r"""
<p>Apache KIE wspiera też Spring Boot 3.5. Ten sam plik <code>hello.bpmn</code> przenieśliśmy do nowego projektu. Zamiast rozszerzenia Quarkusa generator uruchamia osobna wtyczka Mavena:</p>
""" + code('xml', C['SB_POM']) + r"""
<p>Klasa startowa musi skanować pakiet <code>org.kie.kogito</code>, w którym leżą wspólne wygenerowane klasy:</p>
""" + code('java', C['SB_APP']) + r"""
<p>Pierwsza wersja <code>pom.xml</code> miała wtyczkę Kogito bez sekcji <code>executions</code>. Build przeszedł, ale aplikacja nie wstała:</p>
""" + code('text', C['SB_FAIL']) + r"""
<p>Bez jawnego celu <code>generateModel</code> wtyczka nic nie wygenerowała: w <code>target/classes</code> była tylko klasa startowa. Po dodaniu celu wszystko zadziałało, a wygenerowany zasób jest zwykłym kontrolerem Spring MVC:</p>
""" + code('text', C['SB_RUN']) + r"""
<table>
<thead><tr><th></th><th>Quarkus 3.27</th><th>Spring Boot 3.5</th></tr></thead>
<tbody>
<tr><td>Generator</td><td>Rozszerzenie Quarkusa, bez osobnej wtyczki</td><td><code>kogito-maven-plugin</code> z celem <code>generateModel</code></td></tr>
<tr><td>Wygenerowany REST</td><td>JAX-RS (<code>@Path</code>)</td><td>Spring MVC (<code>@RestController</code>)</td></tr>
<tr><td>Start naszej usługi</td><td>0,9 s</td><td>5,0 s</td></tr>
<tr><td>Przeładowanie modelu</td><td>Tryb deweloperski, 1,6 s</td><td>Przebudowanie i restart</td></tr>
<tr><td>Dev Services z Data Index</td><td>Tak</td><td>Nie</td></tr>
<tr><td>Przykłady w repozytorium projektu</td><td>Najwięcej</td><td>Mniej, część funkcji tylko dla Quarkusa</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Dla zespołów ze Spring Boot</b></div><p>Jeśli twoja organizacja zna Spring Boot z Camundy 7 albo Flowable, wariant Spring Boot jest naturalnym wyborem, a pojęcia procesu, modelu i zasobu są identyczne. W dalszej części kursu pracujemy na Quarkusie i zaznaczamy miejsca, w których Spring Boot zachowuje się inaczej.</p></aside>
"""),
("Narzędzia do modelowania", r"""
<p>Pliki BPMN dla jBPM można rysować w kilku miejscach. Wszystkie korzystają z tego samego edytora projektu Apache KIE, który w wersji 10.2 został wymieniony na nowy:</p>
<table>
<thead><tr><th>Narzędzie</th><th>Gdzie działa</th><th>Do czego</th></tr></thead>
<tbody>
<tr><td>Apache KIE BPMN Editor</td><td>Rozszerzenie VS Code (osobno lub w pakiecie Business Automation Bundle)</td><td>Codzienna praca programisty: plik <code>.bpmn</code> otwiera się jako diagram obok kodu</td></tr>
<tr><td>KIE Sandbox</td><td>Aplikacja w przeglądarce, także jako obraz <code>apache/incubator-kie-sandbox-webapp:10.2.0</code></td><td>Modelowanie bez instalacji, praca z repozytoriami Git, uruchamianie decyzji DMN</td></tr>
<tr><td>Rozszerzenie Chrome dla GitHuba</td><td>Przeglądarka</td><td>Podgląd i edycja BPMN, DMN i scenariuszy testowych prosto w GitHubie</td></tr>
<tr><td>Dowolny edytor XML</td><td>Wszędzie</td><td>Drobne poprawki, przeglądanie zmian w Git, takie modele jak <code>hello.bpmn</code> z tej lekcji</td></tr>
</tbody>
</table>
<p>Ogłoszenie wydania 10.2.0 nazywa nowy edytor BPMN najważniejszą zmianą wydania. Zastąpił on starsze edytory oparte na GWT, które usunięto razem z klasycznym edytorem DMN. Jeśli w dokumentacji albo na zrzutach ekranu widzisz edytor o innym wyglądzie, to najczęściej stary edytor z wcześniejszych wersji.</p>
<ol>
<li><strong>Model jest kodem źródłowym.</strong> Plik BPMN leży w repozytorium usługi, przechodzi przegląd kodu i jest budowany razem z nią. Edytor jest tylko wygodnym widokiem tego pliku.</li>
<li><strong>Modele z innych narzędzi.</strong> Standardowe elementy BPMN narysowane w innym modelerze jBPM wykona, ale rozszerzenia innych silników, takie jak <code>camunda:</code> czy <code>zeebe:</code>, nic dla niego nie znaczą. Typy zmiennych, skrypty i ustawienia zadań trzeba wtedy uzupełnić w notacji jBPM.</li>
<li><strong>Układ diagramu jest częścią pliku.</strong> Bez sekcji <code>bpmndi</code> silnik wykona proces, ale edytory nie pokażą diagramu. Model pisany ręcznie warto raz otworzyć w edytorze i zapisać, żeby dostał układ.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Nie ma odpowiednika Web Modelera z wdrażaniem</b></div><p>W Camundzie 8 analityk może narysować proces w Web Modelerze i wdrożyć go jednym przyciskiem. W Apache KIE edytor zapisuje plik, ale droga na produkcję zawsze prowadzi przez build usługi. KIE Sandbox potrafi pracować z repozytorium Git, więc analityk może zaproponować zmianę jako commit, który dalej przechodzi zwykły proces wdrożenia.</p></aside>
"""),
],
quiz=[
("Która zależność daje sam silnik procesów i generator BPMN na Quarkusie?", ["quarkus-rest-jackson", "jbpm-quarkus", "kogito-maven-plugin", "drools-core"], 1, "jbpm-with-drools-quarkus dodaje do niej reguły i decyzje."),
("Co stało się po usunięciu atrybutu drools:packageName z modelu?", ["Build się nie udał", "Klasy trafiły do pakietu org.drools.bpmn2", "Proces stracił REST API", "Zmienne zniknęły"], 1, "Atrybut jest opcjonalny i wybiera tylko pakiet klas."),
("Dlaczego mvn quarkus:dev nie wystartował przy pierwszej próbie?", ["Brakowało bazy", "Dev Service Data Index próbował pobrać nieistniejący obraz z tagiem 10.2", "Błąd w pliku BPMN", "Zły port"], 1, "Pomogło ustawienie obrazu 10.2.0 albo wyłączenie Dev Services."),
("Co zrobił tryb deweloperski po literówce w skrypcie?", ["Proces wykonał się z błędem", "Zatrzymał przeładowanie z komunikatem o nieznanej zmiennej", "Zignorował skrypt", "Usunął zadanie"], 1, "Walidator wskazał węzeł Greet i zmienną nam."),
("Czego wymaga generowanie kodu na Spring Boot?", ["Rozszerzenia Quarkusa", "kogito-maven-plugin z celem generateModel", "Niczego, działa samo", "Business Central"], 1, "Bez celu wtyczka nic nie generuje i aplikacja nie startuje."),
("Jaka ścieżka REST powstała dla procesu o id hello?", ["/process/hello", "/hello", "/rest/hello/start", "/kie-server/hello"], 1, "Id procesu staje się ścieżką zasobu."),
("Co ogłoszenie 10.2.0 nazywa najważniejszą zmianą wydania?", ["Nowy silnik reguł", "Nowy edytor BPMN", "Wsparcie dla Javy 25", "Business Central"], 1, "Zastąpił starsze edytory oparte na GWT."),
],
)
