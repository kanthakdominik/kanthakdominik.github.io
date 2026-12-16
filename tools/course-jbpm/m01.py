import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm01_code.py'))
code = C['code']

M = dict(
n=1, t="Czym jest jBPM dziś", short="Czym jest jBPM dziś", track="Podstawy",
intro="Pod nazwą jBPM kryją się dziś dwa różne produkty: klasyczny jBPM 7 z centralnym serwerem i przeglądarkowym środowiskiem pracy oraz jBPM z projektu Apache KIE, w którym proces kompiluje się razem z usługą Quarkus albo Spring Boot. Ten moduł wyjaśnia, skąd ta zmiana, co wchodzi w skład Apache KIE 10.2.0, co zostało z jBPM 7 i jak czytać resztę kursu. Na początek uruchomiliśmy gotowy przykład z repozytorium projektu, żeby od pierwszej lekcji było widać, jak to wygląda w praktyce.",
lessons=[
("Silnik wewnątrz usługi", r"""
<p>Najszybciej zrozumieć dzisiejszy jBPM, budując jedną usługę. Wzięliśmy przykład zamówień z repozytorium przykładów Kogito (gałąź 10.2.x) i zbudowaliśmy go jako zwykły projekt Maven z dwiema listami zależności, Quarkusa i Kogito:</p>
""" + code('xml', C['POM']) + r"""
<p>W projekcie są trzy pliki BPMN, kilka klas Javy i plik reguł Drools. Nie ma żadnej klasy kontrolera REST, a mimo to po zbudowaniu i uruchomieniu usługa przyjmuje zamówienia przez HTTP:</p>
""" + code('text', C['RUN']) + r"""
<p>Usługa wystartowała w 1,3 sekundy, a lista zainstalowanych funkcji pokazuje, co dostała: procesy, reguły, decyzje i predykcje. Uruchomienie procesu <code>orders</code> to jedno żądanie <code>POST</code>, a odpowiedź zawiera identyfikator instancji i zmienne procesu, w tym kwotę policzoną przez zadanie serwisowe.</p>
<p>Skąd wziął się endpoint <code>/orders</code>? Podczas budowania Maven przeczytał pliki BPMN i wygenerował dla nich kod Javy:</p>
""" + code('text', C['GENERATED']) + r"""
<ol>
<li><strong>Proces staje się klasą.</strong> Z pliku <code>orders.bpmn2</code> powstały klasy procesu, jego instancji i modelu danych. Błąd w modelu zatrzymuje budowanie, zanim cokolwiek trafi na serwer.</li>
<li><strong>Zmienne stają się modelem.</strong> Klasy <code>OrdersModelInput</code> i <code>OrdersModelOutput</code> opisują, co przyjmuje i zwraca REST API, więc zmienne procesu mają typy sprawdzane przy kompilacji.</li>
<li><strong>REST powstaje sam.</strong> <code>OrdersResource</code> ma metody do startu, odczytu, zmiany i przerwania instancji oraz do listy jej zadań użytkownika.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Model wdrażany kontra model kompilowany</b></div><p>W Camundzie 7 i 8 oraz we Flowable plik BPMN wdraża się na działający silnik, a silnik czyta go w trakcie działania. Nowa wersja procesu nie wymaga przebudowy aplikacji. W Apache KIE model jest częścią kodu źródłowego usługi: zmiana procesu to nowy build i nowe wdrożenie, tak jak zmiana dowolnej klasy.</p></aside>
"""),
("Skąd się wziął", r"""
<p>jBPM jest najstarszym wciąż rozwijanym silnikiem procesów open source w świecie Javy. Każde jego pokolenie odpowiadało na inne pytanie, a dzisiejszy kształt łatwiej zrozumieć, znając tę drogę:</p>
<table>
<thead><tr><th>Okres</th><th>Pokolenie</th><th>Co się zmieniło</th></tr></thead>
<tbody>
<tr><td>Lata 2000</td><td>jBPM 3 i 4</td><td>Tom Baeyens buduje silnik z własnym językiem procesów jPDL; projekt trafia do JBossa, który w 2006 roku kupuje Red Hat</td></tr>
<tr><td>2010–2011</td><td>jBPM 5</td><td>Silnik zostaje przebudowany na rdzeniu Droolsa i przechodzi na BPMN 2.0; Baeyens i Joram Barrez odchodzą i zakładają Activiti, z którego później wyrasta Flowable i Camunda</td></tr>
<tr><td>2017</td><td>jBPM 7</td><td>KIE Server wykonuje procesy i reguły, Business Central daje modeler w przeglądarce; Red Hat sprzedaje całość jako Process Automation Manager</td></tr>
<tr><td>2019</td><td>Kogito</td><td>Zapowiedź nowego pokolenia dla usług cloud-native: procesy i reguły kompilowane przy budowaniu do aplikacji Quarkus</td></tr>
<tr><td>Styczeń 2023</td><td>Apache KIE</td><td>Drools, jBPM i Kogito przechodzą do inkubatora Apache Software Foundation</td></tr>
<tr><td>Lipiec 2023</td><td>Koniec jBPM 7</td><td>Ostatnie wydanie klasycznej linii: 7.74.1.Final</td></tr>
<tr><td>Grudzień 2024 – kwiecień 2026</td><td>Apache KIE 10.x</td><td>Wydania 10.0.0, 10.1.0 i 10.2.0; ta ostatnia to Quarkus 3.27, Spring Boot 3.5 i nowy edytor BPMN</td></tr>
</tbody>
</table>
<p>Wsparcie komercyjne przeszło w tym czasie od Red Hata do IBM. Red Hat ogłosił w 2023 roku przekazanie Process Automation Manager i Decision Manager do IBM, które sprzedaje je jako Business Automation Manager Open Editions (BAMOE). Wersja 8 tego produktu kontynuuje linię jBPM 7, a wersja 9 jest zbudowana na Kogito.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Wspólni przodkowie</b></div><p>Camunda 7 i Flowable wywodzą się z Activiti, który powstał, gdy twórcy jBPM odeszli z Red Hata. Dlatego Camunda 7 i jBPM 7 są do siebie podobne duchem: silnik w Javie, relacyjna baza, konsola w przeglądarce. Kogito zerwało z tym modelem, a Camunda poszła inną drogą, budując w wersji 8 osobny klaster Zeebe.</p></aside>
"""),
("Co jest w Apache KIE", r"""
<p>Apache KIE (od „Knowledge Is Everything”) to rodzina projektów, a jBPM jest tylko jednym z nich. Wszystkie wychodzą razem, z jednym numerem wersji, i są na licencji Apache 2.0:</p>
<table>
<thead><tr><th>Projekt</th><th>Co robi</th><th>W tym kursie</th></tr></thead>
<tbody>
<tr><td>jBPM</td><td>Silnik procesów BPMN</td><td>Główny temat</td></tr>
<tr><td>Drools</td><td>Silnik reguł (DRL) i silnik DMN z pełnym FEEL, od 10.2 także DMN 1.6</td><td>Moduły 11 i 12</td></tr>
<tr><td>Kogito</td><td>Warstwa usług: generowanie kodu, REST, dodatki (trwałość, zdarzenia), usługi wspierające</td><td>W każdym module</td></tr>
<tr><td>Data Index, Jobs Service, Management Console</td><td>Osobne usługi do przeglądu instancji, trwałych timerów i administracji</td><td>Moduły 14 i 15</td></tr>
<tr><td>SonataFlow</td><td>Wykonywanie przepływów w specyfikacji CNCF Serverless Workflow, operator dla Kubernetesa</td><td>Poza zakresem</td></tr>
<tr><td>OptaPlanner</td><td>Rozwiązywanie problemów planowania i optymalizacji</td><td>Poza zakresem</td></tr>
<tr><td>Narzędzia</td><td>Edytory BPMN, DMN i scenariuszy testowych dla VS Code i przeglądarki</td><td>Moduł 3</td></tr>
</tbody>
</table>
<p>Artefakty w Maven Central pokazują przy okazji, która linia żyje. Sprawdziliśmy najnowsze wersje kilku kluczowych artefaktów:</p>
""" + code('text', C['ARTIFACTS']) + r"""
<p>Artefakty nowego jBPM mają wersję 10.2.0, ten sam numer co Kogito i Drools. Rdzeń silnika (<code>jbpm-flow</code>, <code>jbpm-bpmn2</code>) nie zniknął, tylko zmienił grupę: pod <code>org.jbpm</code> zatrzymał się na 7.74.1.Final, a dalej rozwija się pod <code>org.kie.kogito</code> w wersji 10.2.0. To ten sam kod wykonujący procesy, przebudowany pod generowanie kodu. Jeśli w projekcie widzisz zależności <code>org.jbpm</code> w wersji 7.x, to jest to klasyczny jBPM, a nie ten, którego uczy ten kurs.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Projekt wciąż w inkubatorze</b></div><p>„Incubating” w nazwie oznacza, że projekt jeszcze nie spełnił wszystkich wymagań Apache Software Foundation dotyczących zarządzania i licencji zależności. Kod jest dojrzały i używany produkcyjnie, ale tempo wydań jest wolniejsze niż w Camundzie czy Flowable: między 10.1.0 a 10.2.0 minęło dziewięć miesięcy.</p></aside>
"""),
("jBPM 7 a dzisiejszy jBPM", r"""
<p>Wiele materiałów w sieci, odpowiedzi na forach i projektów w firmach wciąż dotyczy jBPM 7. Warto umieć od razu rozpoznać, o którym jBPM mowa, bo różnią się prawie wszystkim poza samą notacją:</p>
<table>
<thead><tr><th></th><th>jBPM 7</th><th>jBPM w Apache KIE 10</th></tr></thead>
<tbody>
<tr><td>Gdzie działa silnik</td><td>KIE Server, wspólny dla wielu aplikacji</td><td>W każdej usłudze, jako biblioteka</td></tr>
<tr><td>Jak trafia tam proces</td><td>KJAR wdrażany na działający serwer</td><td>Plik BPMN w źródłach, kompilowany przy budowaniu</td></tr>
<tr><td>API</td><td>Ogólne REST API KIE Servera dla wszystkich procesów</td><td>Osobne REST API wygenerowane dla każdego procesu</td></tr>
<tr><td>Modelowanie</td><td>Business Central w przeglądarce</td><td>Edytor w VS Code lub przeglądarce, modele w Git</td></tr>
<tr><td>Lista zadań i administracja</td><td>Business Central</td><td>REST API zadań, Management Console, własne ekrany</td></tr>
<tr><td>Przegląd wszystkich instancji</td><td>Jedna baza serwera</td><td>Data Index budowany ze zdarzeń</td></tr>
<tr><td>Platforma</td><td>Serwery aplikacyjne (WildFly, EAP), Spring Boot</td><td>Quarkus 3.27 albo Spring Boot 3.5</td></tr>
<tr><td>Rozwój</td><td>Zakończony na 7.74.1.Final (lipiec 2023)</td><td>Aktywny, 10.2.0 (kwiecień 2026)</td></tr>
</tbody>
</table>
<p>Najważniejsza różnica dotyczy cyklu życia procesu. W jBPM 7 analityk mógł zmienić proces w Business Central i wdrożyć go na działający serwer bez udziału programisty. W Apache KIE zmiana procesu przechodzi przez repozytorium, build, testy i wdrożenie usługi, jak każda zmiana kodu. Dla zespołów, które pracują w ten sposób, to zaleta; dla organizacji, które chcą, by biznes sam zmieniał procesy, to istotna strata.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Sprawdź wersję, zanim zaufasz poradzie</b></div><p>Szukając rozwiązania problemu, zwracaj uwagę na nazwy: KIE Server, Business Central, KJAR, <code>KieSession</code> i <code>RuntimeManager</code> oznaczają jBPM 7. Kogito, Quarkus, <code>jbpm-quarkus</code>, Data Index i wygenerowane endpointy oznaczają linię, której dotyczy ten kurs. Porady z jednego świata rzadko działają w drugim.</p></aside>
"""),
("Jak czytać ten kurs", r"""
<p>Kurs ma 21 modułów w sześciu ścieżkach i opisuje stan na Apache KIE 10.2.0. Każdy moduł opiera się na działającym projekcie: wyniki poleceń i wyjścia programów pochodzą z prawdziwych uruchomień, a nie z dokumentacji.</p>
<table>
<thead><tr><th>Ścieżka</th><th>Moduły</th><th>O czym</th></tr></thead>
<tbody>
<tr><td>Podstawy</td><td>1–4</td><td>Czym jest jBPM, architektura usług Kogito, uruchomienie, pierwszy proces</td></tr>
<tr><td>Modelowanie i wykonanie</td><td>5–10</td><td>Zadania serwisowe, bramki i zdarzenia, zadania użytkownika, czas, błędy i kompensacja, Kafka</td></tr>
<tr><td>Reguły i decyzje</td><td>11–12</td><td>DMN w procesie i reguły Drools</td></tr>
<tr><td>Dane i operacje</td><td>13–15</td><td>Trwałość w PostgreSQL, Data Index i Jobs Service, Management Console</td></tr>
<tr><td>Zmiany i testy</td><td>16–17</td><td>Wersjonowanie, migracja instancji, testy</td></tr>
<tr><td>Produkcja i na koniec</td><td>18–21</td><td>Wdrożenie i monitoring, bezpieczeństwo, porównanie z Camundą i Flowable, lekcje z praktyki</td></tr>
</tbody>
</table>
<ol>
<li><strong>Quarkus jako główna platforma.</strong> Większość przykładów projektu i najlepsze wsparcie narzędzi dotyczą Quarkusa, więc na nim budujemy. Spring Boot pokazujemy tam, gdzie zachowuje się inaczej.</li>
<li><strong>Java i Maven.</strong> Przyda się znajomość Javy 17, Mavena i podstaw REST. Wcześniejsza praca z Quarkusem nie jest potrzebna.</li>
<li><strong>Ramki „W Camundzie”.</strong> Jeśli znasz Camundę 7, Camundę 8 albo Flowable, ramki pokazują, jak to samo wygląda tam. Moduł 20 zbiera te porównania w całość.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Kiedy ten kurs jest dla ciebie</b></div><p>Jeśli utrzymujesz jBPM 7 albo Red Hat Process Automation Manager i szukasz drogi naprzód, albo jeśli reguły i decyzje są sercem twoich procesów i Drools z pełnym DMN jest realną przewagą, ten kurs jest dla ciebie. Jeśli potrzebujesz jednego centralnego silnika z modelerem dla analityków, Camunda albo Flowable mogą pasować lepiej.</p></aside>
"""),
],
quiz=[
("Skąd wzięło się REST API /orders w przykładowej usłudze?", ["Z ręcznie napisanego kontrolera", "Zostało wygenerowane z pliku BPMN podczas budowania", "Z KIE Servera", "Z Business Central"], 1, "Maven wygenerował OrdersResource z orders.bpmn2."),
("Co oznacza zmiana procesu w Apache KIE?", ["Wdrożenie nowego pliku na działający serwer", "Nowy build i nowe wdrożenie usługi", "Edycję w Business Central", "Restart bazy"], 1, "Model jest częścią kodu źródłowego usługi."),
("Na jakiej wersji zakończyła się linia jBPM 7?", ["7.24", "7.74.1.Final", "8.0.0", "10.0.0"], 1, "Ostatnie wydanie z lipca 2023 roku."),
("Od kiedy Drools, jBPM i Kogito są w inkubatorze Apache?", ["Od 2019", "Od stycznia 2023", "Od 2010", "Od kwietnia 2026"], 1, "Apache KIE wszedł do inkubatora 13 stycznia 2023."),
("Który projekt Apache KIE wykonuje reguły i decyzje DMN?", ["Kogito", "Drools", "SonataFlow", "OptaPlanner"], 1, "Silnik DMN z Droolsa obsługuje pełny FEEL i DMN 1.6."),
("Która nazwa wskazuje, że porada dotyczy jBPM 7?", ["Data Index", "KIE Server", "jbpm-quarkus", "Quarkus"], 1, "KIE Server, Business Central i KJAR to świat jBPM 7."),
("Kto oferuje dziś wsparcie komercyjne dla jBPM?", ["Red Hat", "IBM, w produkcie BAMOE", "Camunda", "Nikt"], 1, "Red Hat przekazał Process Automation Manager do IBM."),
],
)
