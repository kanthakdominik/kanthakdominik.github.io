M = dict(
n=1, t="Czym jest Flowable", short="Czym jest Flowable", track="Fundamenty",
intro="Skąd wziął się Flowable, czym różni się wersja open source od platformy komercyjnej, co zmieniły wydania 7 i 8 i gdzie Flowable stoi wobec Camundy 7 i 8. Ten moduł daje mapę, do której odwołują się wszystkie następne.",
lessons=[
("Od Activiti do Flowable", r"""
<p>Historia Flowable zaczyna się kilka lat przed jego powstaniem, w projekcie <strong>Activiti</strong>. W maju 2010 roku firma Alfresco, znana z systemu do zarządzania dokumentami, ogłosiła nowy silnik procesów na licencji Apache. Prowadzili go Tom Baeyens i Joram Barrez, wcześniej twórcy jBPM w JBoss. Activiti był od początku pomyślany jako lekka biblioteka Javy: silnik działał w tej samej aplikacji co kod biznesowy, stan trzymał w relacyjnej bazie danych i wykonywał modele zapisane w BPMN 2.0, który właśnie stawał się standardem.</p>
<p>Z tego jednego projektu wyrosły dwa silniki, które dziś dominują w świecie Javy. W marcu 2013 roku zespół Camundy, który rozwijał Activiti razem z Alfresco, zrobił własny fork i nazwał go Camunda BPM; z niego powstała później Camunda 7. Trzy lata później, w październiku 2016 roku, z Alfresco odeszli dwaj główni programiści Activiti, Joram Barrez i Tijs Rademakers. Napisali wprost, że rozmowy o dalszym kierunku projektu nie przyniosły porozumienia i że jedynym sposobem na rozwijanie ich pomysłów jest fork. Tak powstał <strong>Flowable</strong>.</p>
<table>
<thead><tr><th>Data</th><th>Wydarzenie</th></tr></thead>
<tbody>
<tr><td>maj 2010</td><td>Alfresco ogłasza Activiti</td></tr>
<tr><td>marzec 2013</td><td>Fork Camundy, początek Camunda BPM (późniejsza Camunda 7)</td></tr>
<tr><td>październik 2016</td><td>Fork Flowable; pierwsza wersja 5.22.0 oparta na Activiti 5.21</td></tr>
<tr><td>luty 2017</td><td>Flowable 6.0 z przepisanym rdzeniem wykonywania procesów</td></tr>
<tr><td>październik 2017</td><td>Flowable 6.2.0 z pierwszym silnikiem CMMN</td></tr>
<tr><td>październik 2020</td><td>Flowable 6.6.0: zewnętrzni workerzy i zdarzenia z Event Registry w BPMN</td></tr>
<tr><td>wrzesień 2023</td><td>Flowable 7.0: Java 17, Spring Boot 3, koniec aplikacji UI w open source</td></tr>
<tr><td>luty 2026</td><td>Flowable 8.0: Spring Boot 4, Spring 7, Jackson 3</td></tr>
</tbody>
</table>
<p>Ta wspólna przeszłość ma bardzo praktyczne skutki. Kto zna Camundę 7, w Flowable od razu rozpozna znajome nazwy: <code>RuntimeService</code>, <code>TaskService</code>, <code>RepositoryService</code>, <code>JavaDelegate</code>, tabele z prefiksem <code>ACT_</code> czy wyrażenia w stylu <code>${orderService.check(execution)}</code>. Podobieństwo nie jest jednak pełne. Po forku oba projekty rozwijały się osobno przez ponad dziesięć lat, więc te same nazwy często kryją inne szczegóły, a niektóre obszary, takie jak CMMN czy Event Registry, Flowable rozbudował w kierunku, którego Camunda nie obrała.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Kuzyn, nie bliźniak</b></div><p>Camunda 7 i Flowable mają wspólnego przodka, ale rozeszły się w 2013 roku. Kod napisany pod jedno API zwykle da się przenieść na drugie, ale nie przez samą zmianę importów. Różnią się rozszerzenia w XML (<code>camunda:</code> kontra <code>flowable:</code>), szczegóły zapytań, konfiguracja i część zachowań silnika. Moduł 20 zbiera te różnice w jedną mapę.</p></aside>
<p>Activiti nie zniknął po forku. Alfresco rozwijało go dalej, a w kolejnych latach projekt przeszedł w stronę wersji pod Kubernetesa (Activiti 7). Dziś jest jednak wybierany znacznie rzadziej niż Flowable czy Camunda i w tym kursie pojawia się tylko jako tło historyczne.</p>
"""),
("Open source a platforma komercyjna", r"""
<p>Pod nazwą Flowable kryją się dwie różne rzeczy i warto je od początku rozdzielić, bo dokumentacja, artykuły i oferty pracy często mówią o nich jednym słowem.</p>
<p><strong>Flowable Open Source</strong> to zestaw silników w Javie na licencji Apache 2.0, rozwijany publicznie na GitHubie i publikowany w Maven Central. Dostajesz w nim silniki BPMN, CMMN i DMN, Event Registry, silnik aplikacji, zarządzanie tożsamością (IDM), REST API oraz startery Spring Boot. Możesz go osadzić we własnej aplikacji albo uruchomić jako gotową aplikację REST w Dockerze. Nie dostajesz w nim natomiast żadnych gotowych ekranów: od wersji 7 open source nie ma już modelera, listy zadań ani panelu administracyjnego.</p>
<p><strong>Platforma komercyjna</strong> to produkty firmy Flowable zbudowane na tych samych silnikach. Wersje są numerowane rokiem i kolejnym wydaniem, na przykład 2025.1, 2025.2 czy 2026.1, i mają własny cykl wydawniczy, niezależny od open source. W dokumentacji z listopada 2026 roku platforma składa się z kilku produktów:</p>
<table>
<thead><tr><th>Produkt</th><th>Do czego służy</th></tr></thead>
<tbody>
<tr><td>Flowable Case Platform</td><td>Gotowa aplikacja do pracy z procesami i sprawami: lista zadań, formularze, wyszukiwanie, uprawnienia.</td></tr>
<tr><td>Flowable Agentic Case Platform</td><td>To samo, rozszerzone o agentów AI, którzy działają wewnątrz spraw i procesów.</td></tr>
<tr><td>Flowable Design</td><td>Modelowanie w przeglądarce: procesy, sprawy, decyzje, formularze i modele danych.</td></tr>
<tr><td>Flowable Hub</td><td>Zarządzanie środowiskami i podgląd działających instancji; zastępuje starszy Flowable Control.</td></tr>
<tr><td>Flowable Forms</td><td>Silnik formularzy używany przez aplikacje platformy.</td></tr>
</tbody>
</table>
<p>Nazwy produktów komercyjnych zmieniały się w ostatnich latach kilka razy. W starszych materiałach spotkasz Flowable Work, Flowable Engage, Flowable Orchestrate czy AI Studio. Idea pozostaje ta sama: rdzeniem są silniki open source, a wokół nich firma dokłada aplikacje dla użytkowników, narzędzia do modelowania i zarządzania oraz funkcje, których w open source nie ma, takie jak silnik agentów AI dostępny od wersji 2025.1.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Sprawdzaj, której wersji dotyczy dokumentacja</b></div><p>Oficjalna dokumentacja pod documentation.flowable.com opisuje przede wszystkim platformę komercyjną. Część rozdziałów dotyczy też silników open source, ale wiele funkcji, na przykład formularze, agenci AI czy modele danych, działa tylko w wersji płatnej. Przy każdej znalezionej funkcji upewnij się, czy jest w artefaktach <code>org.flowable</code> z Maven Central, zanim zaplanujesz na niej projekt.</p></aside>
<p>Ten kurs uczy przede wszystkim wersji open source, bo każdy może ją uruchomić na swoim komputerze i to ona jest wspólnym fundamentem. Platforma komercyjna ma swój moduł 19, w którym omawiam, co do open source dokłada i kiedy warto za nią zapłacić.</p>
"""),
("Co zmieniły wersje 7 i 8", r"""
<p>Jeśli trafisz na tutorial o Flowable sprzed kilku lat, bardzo możliwe, że zacznie się od uruchomienia aplikacji Flowable UI i narysowania procesu w przeglądarce. Dziś ten tutorial nie zadziała, bo dwa ostatnie duże wydania mocno zmieniły to, co open source zawiera.</p>
<p><strong>Flowable 7.0</strong> (wrzesień 2023) przeniosło projekt na nowoczesny stos i jednocześnie go odchudziło:</p>
<ul>
<li>Wymagana jest Java 17, a integracja ze Springiem działa na Spring Boot 3 i Jakarta EE zamiast starego <code>javax</code>.</li>
<li>Usunięto aplikacje Flowable UI, czyli Modeler, Task, Admin i IDM. Były zbudowane na AngularJS i edytorze Oryx, które od dawna nie miały wsparcia.</li>
<li>Usunięto silniki Form i Content. Ostatnia wersja tych artefaktów to 6.8.1.</li>
<li>Usunięto historię asynchroniczną: dane historyczne zapisują się w tej samej transakcji co dane wykonania.</li>
</ul>
<p><strong>Flowable 8.0</strong> (luty 2026) to kolejny skok w zależnościach i kilka nowych możliwości:</p>
<ul>
<li>Spring Framework 7 i Spring Boot 4; Spring Boot 3 nie jest już wspierany. Minimalną wersją Javy pozostaje 17.</li>
<li>Domyślną biblioteką JSON jest Jackson 3. Na czas przejścia można wrócić do Jacksona 2 ustawieniem <code>flowable.variable-json-mapper=jackson2</code>.</li>
<li>Wsparcie dla JUnit 3 i 4 zostało usunięte; testy pisze się w JUnit 5.</li>
<li>W wyrażeniach działają lambdy, metoda <code>stream()</code> na kolekcjach i rekordy Javy.</li>
<li>Historia instancji zapamiętuje użytkownika, który ją zakończył (<code>endUserId</code>), a migracja instancji procesów i spraw dostała nowe możliwości.</li>
</ul>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Jak rozpoznać nieaktualny materiał</b></div><p>Jeśli przykład importuje <code>javax.*</code>, używa <code>flowable-ui</code>, formularzy z silnika Form albo <code>@RunWith</code> z JUnit 4, to dotyczy wersji 6. Jeśli działa na Spring Boot 3, to dotyczy wersji 7. Przy wersji 8 zwróć szczególną uwagę na kod, który bezpośrednio dotyka węzłów JSON, bo w Jacksonie 3 zmieniła się część nazw metod.</p></aside>
<p>Następne wydanie open source będzie miało numer 8.1.0 i ma działać na Spring Boot 4.1; zespół Flowable nie planuje poprawek w linii 8.0.x. Kurs opisuje stan z wersji 8.0.0, a różnice z kolejnych wydań będę dopisywał w ramkach.</p>
"""),
("Flowable na tle Camundy 7 i 8", r"""
<p>Najczęstsze pytanie, jakie słyszy osoba znająca Camundę, brzmi: czym właściwie Flowable się różni? Odpowiedź zależy od tego, z którą Camundą porównujemy, bo Camunda 7 i Camunda 8 to dwa zupełnie różne silniki.</p>
<p>Z <strong>Camundą 7</strong> Flowable dzieli architekturę. Oba silniki to biblioteki Javy, które można osadzić w aplikacji, oba trzymają stan w relacyjnej bazie, wykonują kod Javy w wątku silnika i dzielą z nim transakcję. Różnice leżą w zakresie i w tym, co zostało rozwinięte po forku. Z <strong>Camundą 8</strong> Flowable nie dzieli niemal nic poza notacją: Zeebe jest osobnym, rozproszonym systemem, trzyma stan w replikowanym logu, a kod biznesowy wykonują zewnętrzne job workery.</p>
<table>
<thead><tr><th>Cecha</th><th>Flowable OSS 8.0</th><th>Camunda 7</th><th>Camunda 8</th></tr></thead>
<tbody>
<tr><td>Rodzaj silnika</td><td>Biblioteka Javy, stan w relacyjnej bazie</td><td>Biblioteka Javy, stan w relacyjnej bazie</td><td>Rozproszony klaster Zeebe, stan w logu zdarzeń</td></tr>
<tr><td>Standardy</td><td>BPMN, CMMN, DMN</td><td>BPMN, DMN, dawniej CMMN</td><td>BPMN, DMN</td></tr>
<tr><td>Język wyrażeń</td><td>UEL (JUEL) z rozszerzeniami</td><td>JUEL, FEEL w DMN</td><td>FEEL</td></tr>
<tr><td>Kod w procesie</td><td>Delegaty Javy w silniku lub zewnętrzni workerzy</td><td>Delegaty Javy w silniku lub External Tasks</td><td>Tylko zewnętrzne job workery</td></tr>
<tr><td>Integracja przez zdarzenia</td><td>Event Registry (Kafka, JMS, RabbitMQ)</td><td>Brak wbudowanej, własny kod</td><td>Konektory, w tym Kafka</td></tr>
<tr><td>Gotowe aplikacje webowe</td><td>Brak, tylko REST</td><td>Cockpit, Tasklist, Admin</td><td>Operate, Tasklist, Hub</td></tr>
<tr><td>Licencja na produkcji</td><td>Apache 2.0, bez opłat</td><td>CE zakończona na 7.24; EE wsparcie do 2030</td><td>Self-Managed wymaga licencji enterprise</td></tr>
</tbody>
</table>
<p>Z tej tabeli wynikają trzy obserwacje. Po pierwsze, Flowable jest dziś najbardziej dojrzałym, nadal rozwijanym silnikiem open source o architekturze Camundy 7; obok niego są tylko nowe forki Camundy 7, takie jak Operaton czy CIB seven, opisane w bazie wiedzy. Po drugie, Flowable mocno stawia na CMMN, czyli modelowanie spraw, których przebieg nie jest z góry ustalony. Po trzecie, za brak opłat licencyjnych płaci się brakiem gotowych ekranów: w open source wszystko, co widzi człowiek, trzeba zbudować samemu albo kupić platformę komercyjną.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Gdzie szukać różnic</b></div><p>Jeśli przechodzisz z Camundy 7, nie szukaj różnic w podstawowym API, bo tam jest ich najmniej. Szukaj ich w rozszerzeniach XML, w obsłudze zadań asynchronicznych (async executor zamiast job executora), w tym, że Flowable nie ma Cockpitu, oraz w funkcjach, których Camunda nie miała: CMMN rozwijanym na równi z BPMN, Event Registry i silniku aplikacji.</p></aside>
"""),
("Kiedy wybrać Flowable", r"""
<p>Żaden silnik nie jest najlepszy do wszystkiego. Flowable ma kilka mocnych stron, które w określonych projektach przesądzają o wyborze, i kilka ograniczeń, o których trzeba wiedzieć przed podjęciem decyzji.</p>
<p>Flowable jest dobrym wyborem, gdy:</p>
<ul>
<li><strong>Proces jest częścią aplikacji w Javie.</strong> Silnik osadzony w Spring Boot daje wspólną transakcję z kodem biznesowym, proste testy i brak dodatkowej infrastruktury poza bazą danych.</li>
<li><strong>Praca ma charakter spraw.</strong> Obsługa reklamacji, wniosków czy dochodzeń, w których człowiek decyduje, co zrobić dalej, dobrze pasuje do CMMN, a Flowable ma jeden z najdojrzalszych silników CMMN w open source.</li>
<li><strong>Procesy mają reagować na zdarzenia z Kafki albo kolejek.</strong> Event Registry pozwala startować i korelować instancje na podstawie wiadomości bez pisania własnego konsumenta.</li>
<li><strong>Licencja ma znaczenie.</strong> Apache 2.0 pozwala używać silnika na produkcji bez opłat i bez ograniczeń, także w produktach sprzedawanych dalej.</li>
<li><strong>Organizacja odchodzi od Camundy 7 Community Edition</strong> i chce zostać przy podobnej architekturze. Wtedy Flowable jest jedną z opcji obok forków Camundy 7, a jego przewagą jest dłuższa historia samodzielnego rozwoju.</li>
</ul>
<p>Flowable jest słabszym wyborem, gdy:</p>
<ul>
<li>Potrzebujesz gotowej listy zadań i panelu operacyjnego, a nie chcesz ich budować ani kupować platformy komercyjnej.</li>
<li>Procesy mają obsługiwać bardzo duży ruch rozproszony na wiele usług w różnych językach. Wtedy architektura Camundy 8 albo silnika workflow-as-code, takiego jak Temporal, skaluje się naturalniej.</li>
<li>Zespół nie pracuje w Javie. Zewnętrzni workerzy i REST API to umożliwiają, ale większość możliwości Flowable najlepiej wykorzystuje się z poziomu Javy.</li>
</ul>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Decyzja o silniku to decyzja o ekranach</b></div><p>W projektach z silnikiem open source najwięcej czasu często zajmuje nie modelowanie procesów, tylko zbudowanie listy zadań, formularzy i narzędzia dla zespołu wsparcia, który musi naprawiać zawieszone instancje. Zanim wybierzesz Flowable OSS, oszacuj ten koszt i porównaj go z ceną licencji platformy komercyjnej albo innego silnika.</p></aside>
"""),
("Jak korzystać z tego kursu", r"""
<p>Kurs ma 21 modułów ułożonych w sześć ścieżek. Pierwsze trzy moduły dają fundament i warto przejść je po kolei: po nich będziesz mieć działający silnik w Dockerze i projekt Spring Boot, na których opierają się ćwiczenia. Dalej ścieżki można wybierać według potrzeb. Osoba modelująca procesy skorzysta najbardziej z modułów 4, 7 i 9–11, programista z 4–8 i 12–15, a osoba odpowiedzialna za utrzymanie z 16–18.</p>
<p>W lekcjach pojawiają się cztery rodzaje ramek:</p>
<ul>
<li><strong>W Camunda 7</strong> pokazuje, jak to samo działa w Camundzie, najczęściej w wersji 7, od której Flowable dzieli najwięcej. Jeśli jej nie znasz, możesz je pomijać.</li>
<li><strong>Wskazówka</strong> to praktyczna rada, która oszczędza czas.</li>
<li><strong>Uwaga</strong> ostrzega przed pułapką, w którą łatwo wpaść.</li>
<li><strong>Z życia projektu</strong> opisuje sytuację z prawdziwych wdrożeń.</li>
</ul>
<p>Każdy moduł kończy się quizem. Zalicza go co najmniej 70% poprawnych odpowiedzi, a postęp zapisuje się w tej przeglądarce.</p>
<p><strong>Czego potrzebujesz:</strong> Javy 17 lub nowszej (do Spring Boot 4 najlepiej 21), Mavena, Dockera oraz edytora, w którym wygodnie pisze się XML. Flowable Open Source nie ma własnego modelera, dlatego modele w kursie są krótkie i pokazane w całości, a do ich podglądu wystarczy przeglądarka BPMN z sekcji Playground tej strony.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Kurs i baza wiedzy się uzupełniają</b></div><p>Kurs zakłada, że znasz podstawy BPMN. Jeśli jakiś element notacji, na przykład bramka zdarzeniowa albo podproces zdarzeniowy, jest dla Ciebie nowy, sięgnij do rozdziałów BPMN w bazie wiedzy. Tam jest opisany niezależnie od silnika, a kurs skupia się na tym, jak działa w Flowable.</p></aside>
"""),
],
quiz=[
("Z jakiego projektu wywodzi się Flowable?", ["Z jBPM", "Z Activiti", "Z Camundy 7", "Z Bonity"], 1, "Flowable to fork Activiti z października 2016 roku, zrobiony przez jego głównych programistów, Jorama Barreza i Tijsa Rademakersa."),
("Co łączy Flowable z Camundą 7?", ["Ten sam kod źródłowy aż do dziś", "Wspólny przodek, Activiti, i podobna architektura biblioteki Javy z relacyjną bazą", "Wspólny silnik Zeebe", "Nic poza notacją BPMN"], 1, "Oba silniki wyrosły z Activiti: Camunda zrobiła fork w 2013 roku, Flowable w 2016. Od tego czasu rozwijają się osobno."),
("Czego nie ma w Flowable Open Source od wersji 7?", ["Silnika CMMN", "REST API", "Aplikacji UI: modelera, listy zadań i panelu administracyjnego", "Silnika DMN"], 2, "Wersja 7 usunęła aplikacje Flowable UI oraz silniki Form i Content. CMMN, DMN i REST API zostały."),
("Którą wersję Springa wymaga Flowable 8.0?", ["Spring Boot 2", "Spring Boot 3", "Spring Boot 4 i Spring Framework 7", "Dowolną, bo Flowable nie zależy od Springa"], 2, "Flowable 8.0 przeszło na Spring Boot 4 i Spring 7; Spring Boot 3 nie jest już wspierany. Sam silnik można też uruchomić bez Springa."),
("Jaka biblioteka JSON jest domyślna w Flowable 8.0?", ["Gson", "Jackson 2", "Jackson 3", "JSON-B"], 2, "Domyślny jest Jackson 3. Na czas przejścia można wrócić do Jacksona 2 właściwością flowable.variable-json-mapper=jackson2."),
("Na jakiej licencji jest Flowable Open Source?", ["GPL 3", "Apache 2.0", "Licencja enterprise wymagana na produkcji", "AGPL"], 1, "Silniki open source są na licencji Apache 2.0 i można ich używać na produkcji bez opłat. Płatna jest platforma komercyjna."),
("Który standard Flowable rozwija na równi z BPMN, a Camunda 8 go nie obsługuje?", ["DMN", "CMMN", "FEEL", "BPEL"], 1, "Flowable ma rozbudowany silnik CMMN do modelowania spraw. Camunda 8 obsługuje tylko BPMN i DMN."),
],
)
