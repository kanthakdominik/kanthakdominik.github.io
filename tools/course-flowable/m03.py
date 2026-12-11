import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


COMPOSE = """
services:
  postgres:
    image: postgres:17-alpine
    environment:
      POSTGRES_DB: flowable
      POSTGRES_USER: flowable
      POSTGRES_PASSWORD: flowable
    ports:
      - "5432:5432"
    volumes:
      - ./db:/docker-entrypoint-initdb.d
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U flowable"]
      interval: 5s
      retries: 10

  flowable-rest:
    image: flowable/flowable-rest:8.0.0
    depends_on:
      postgres:
        condition: service_healthy
    environment:
      SPRING_DATASOURCE_URL: jdbc:postgresql://postgres:5432/flowable
      SPRING_DATASOURCE_USERNAME: flowable
      SPRING_DATASOURCE_PASSWORD: flowable
    ports:
      - "8080:8080"
"""

HELLO = """
<?xml version="1.0" encoding="UTF-8"?>
<definitions xmlns="http://www.omg.org/spec/BPMN/20100524/MODEL"
             xmlns:flowable="http://flowable.org/bpmn"
             targetNamespace="http://example.com/course">
  <process id="hello" name="Hello Flowable" isExecutable="true">
    <startEvent id="start"/>
    <sequenceFlow id="f1" sourceRef="start" targetRef="approve"/>
    <userTask id="approve" name="Approve the order"
              flowable:candidateGroups="sales"/>
    <sequenceFlow id="f2" sourceRef="approve" targetRef="end"/>
    <endEvent id="end"/>
  </process>
</definitions>
"""

POM = """
<parent>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-parent</artifactId>
  <version>4.0.10</version>
</parent>

<dependencies>
  <dependency>
    <groupId>org.flowable</groupId>
    <artifactId>flowable-spring-boot-starter-process</artifactId>
    <version>8.0.0</version>
  </dependency>
  <dependency>
    <groupId>org.postgresql</groupId>
    <artifactId>postgresql</artifactId>
    <scope>runtime</scope>
  </dependency>
  <dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-test</artifactId>
    <scope>test</scope>
  </dependency>
  <dependency>
    <groupId>com.h2database</groupId>
    <artifactId>h2</artifactId>
    <scope>test</scope>
  </dependency>
</dependencies>
"""

YAML = """
spring:
  datasource:
    url: jdbc:postgresql://localhost:5432/orders
    username: flowable
    password: flowable
flowable:
  database-schema-update: true
"""

TEST = """
@SpringBootTest
class HelloProcessTest {

    @Autowired RuntimeService runtimeService;
    @Autowired TaskService taskService;
    @Autowired HistoryService historyService;

    @Test
    void approvesTheOrder() {
        var pi = runtimeService.startProcessInstanceByKey(
                "hello", "ORD-1001", Map.of("amount", 120));

        Task task = taskService.createTaskQuery()
                .processInstanceId(pi.getId())
                .taskCandidateGroup("sales")
                .singleResult();
        assertThat(task.getName()).isEqualTo("Approve the order");

        taskService.complete(task.getId());

        var done = historyService.createHistoricProcessInstanceQuery()
                .processInstanceId(pi.getId()).singleResult();
        assertThat(done.getEndTime()).isNotNull();
    }
}
"""

M = dict(
n=3, t="Środowisko lokalne", short="Środowisko lokalne", track="Fundamenty",
intro="Uruchamiamy Flowable na własnym komputerze: serwer REST z bazą PostgreSQL w Dockerze, pierwszy model wdrożony i wykonany przez REST, podgląd danych w bazie, a na koniec własny projekt Spring Boot z silnikiem osadzonym. Wszystkie komendy z tego modułu zostały sprawdzone na Flowable 8.0.0.",
lessons=[
("Co uruchomimy", r"""
<p>W tym module zbudujesz środowisko, na którym oprą się ćwiczenia z całego kursu. Składa się z trzech części, które uruchomisz po kolei:</p>
<ol>
<li><strong>PostgreSQL w kontenerze.</strong> Jedna instancja bazy z dwiema bazami danych: <code>flowable</code> dla serwera REST i <code>orders</code> dla Twojej aplikacji.</li>
<li><strong>Serwer <code>flowable-rest</code> w kontenerze.</strong> Gotowa aplikacja z silnikami BPMN, CMMN, DMN i Event Registry oraz pełnym REST API. Posłuży do pierwszych eksperymentów bez pisania kodu.</li>
<li><strong>Własny projekt Spring Boot.</strong> Aplikacja z silnikiem osadzonym, w której od modułu 4 będziesz pisać delegaty, listenery i testy.</li>
</ol>
<p>Potrzebujesz Dockera z Docker Compose, Javy 21 (Spring Boot 4 wymaga co najmniej 17, ale 21 to rozsądny wybór na dziś), Mavena oraz narzędzia <code>curl</code>. Do przeglądania bazy przyda się <code>psql</code>, który jest już w obrazie PostgreSQL, więc nie trzeba go instalować osobno.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Dlaczego nie sama baza H2</b></div><p>Silnik Flowable świetnie działa na bazie H2 w pamięci i tak uruchamiamy testy. Do nauki warto jednak mieć prawdziwą bazę, bo dopiero wtedy możesz po każdym kroku zajrzeć do tabel i zobaczyć, co silnik zapisał. To najszybszy sposób, żeby zrozumieć, jak działa.</p></aside>
"""),
("flowable-rest i PostgreSQL w Dockerze", r"""
<p>Utwórz pusty katalog, a w nim plik <code>compose.yaml</code>. Opisuje on dwa kontenery: bazę danych i serwer Flowable, który startuje dopiero wtedy, gdy baza odpowiada.</p>
""" + code('yaml', COMPOSE) + r"""
<p>Obok utwórz katalog <code>db</code> z plikiem <code>create-orders.sql</code> o jednej linii: <code>CREATE DATABASE orders OWNER flowable;</code>. PostgreSQL wykonuje skrypty z tego katalogu tylko przy pierwszym starcie, na pustym wolumenie, i dzięki temu od razu dostaniesz drugą bazę dla aplikacji Spring Boot.</p>
<p>Kilka szczegółów tej konfiguracji warto zrozumieć, bo wrócą później:</p>
<ul>
<li>Obraz jest przypięty do wersji <code>8.0.0</code>. Tag <code>latest</code> po wydaniu 8.1 zmieniłby zachowanie środowiska bez Twojej wiedzy.</li>
<li>Połączenie z bazą ustawiają zwykłe właściwości Spring Boot, przekazane jako zmienne środowiskowe. Serwer REST to po prostu aplikacja Spring Boot z silnikiem osadzonym.</li>
<li>Przy pierwszym starcie silnik sam tworzy tabele, bo serwer działa z domyślnym <code>database-schema-update=true</code>.</li>
</ul>
<p>Uruchom wszystko komendą <code>docker compose up -d</code>. Po kilkunastu sekundach serwer jest gotowy, co sprawdzisz najprostszym zapytaniem do REST API. Domyślny użytkownik serwera to <code>rest-admin</code> z hasłem <code>test</code>; serwer zakłada go sam, gdy nie znajdzie go w bazie.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>To środowisko do nauki</b></div><p>Domyślne hasło, otwarty port i baza bez kopii zapasowych są w porządku na własnym komputerze. Obraz <code>flowable-rest</code> jest wygodny do eksperymentów, ale na produkcji zwykle buduje się własną aplikację ze starterem REST i własnym uwierzytelnianiem. Wrócimy do tego w modułach 13 i 18.</p></aside>
"""),
("Pierwszy model przez REST", r"""
<p>Pora na pierwszy proces. Zapisz poniższy model jako <code>hello.bpmn20.xml</code>. To najmniejszy sensowny proces: zdarzenie startowe, jedno zadanie użytkownika dla grupy <code>sales</code> i zdarzenie końcowe. Model nie ma części graficznej (DI), więc silnik go wykona, ale narzędzia graficzne nie będą wiedziały, gdzie narysować elementy.</p>
""" + code('xml', HELLO) + r"""
<p>Zwróć uwagę na dwie rzeczy. Przestrzeń nazw <code>http://flowable.org/bpmn</code> z prefiksem <code>flowable:</code> to miejsce na rozszerzenia Flowable, takie jak <code>candidateGroups</code>. Nazwa pliku kończy się na <code>.bpmn20.xml</code>; Flowable rozpoznaje modele BPMN po końcówce <code>.bpmn20.xml</code> albo <code>.bpmn</code>.</p>
<p>Teraz przejdziesz pełny cykl życia instancji przez REST. Każde wywołanie jest uwierzytelnione użytkownikiem <code>rest-admin</code>, a wszystkie adresy zaczynają się od <code>/flowable-rest/service</code>:</p>
<ol>
<li><strong>Wdrożenie.</strong> Plik wysyłasz jako formularz multipart na <code>/repository/deployments</code>. Silnik tworzy wdrożenie i definicję procesu <code>hello:1</code>.</li>
<li><strong>Start instancji.</strong> Na <code>/runtime/process-instances</code> wysyłasz klucz definicji, klucz biznesowy i zmienne w formacie JSON.</li>
<li><strong>Odczyt zadań.</strong> <code>/runtime/tasks?processInstanceId=...</code> zwraca zadanie „Approve the order”, które czeka na kogoś z grupy <code>sales</code>.</li>
<li><strong>Zakończenie zadania.</strong> Na <code>/runtime/tasks/{id}</code> wysyłasz akcję <code>complete</code>. Token przechodzi do zdarzenia końcowego i instancja się kończy.</li>
<li><strong>Historia.</strong> <code>/history/historic-process-instances/{id}</code> pokazuje czas zakończenia i zdarzenie, na którym proces się zakończył.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Podobne zasoby, inne szczegóły</b></div><p>Kto zna REST API Camundy 7, rozpozna układ: wdrożenia, instancje, zadania i historia. Różnią się ścieżki (Flowable dzieli API na <code>repository</code>, <code>runtime</code>, <code>history</code> i <code>management</code>), format zmiennych (lista obiektów z polami <code>name</code>, <code>value</code> i opcjonalnym <code>type</code>) oraz sposób kończenia zadania: zamiast osobnego endpointu <code>/complete</code> wysyła się akcję w treści żądania.</p></aside>
"""),
("Swagger i zajrzenie do bazy", r"""
<p>Serwer REST ma wbudowaną dokumentację API w Swaggerze pod adresem <code>http://localhost:8080/flowable-rest/docs/</code>. Znajdziesz tam wszystkie zasoby silnika procesów z opisem parametrów i możliwością wywołania ich z przeglądarki. To dobre miejsce, żeby sprawdzić, jakie filtry przyjmuje zapytanie o zadania albo jak wygląda odpowiedź dla historii.</p>
<p>Ciekawsze jest jednak to, co dzieje się w bazie. Połącz się z nią przez kontener: <code>docker compose exec postgres psql -U flowable</code>. Po pierwszym starcie serwera baza <code>flowable</code> ma 62 tabele, czyli komplet dla wszystkich silników, które serwer uruchamia.</p>
<p>Spróbuj powtórzyć poprzednią lekcję krok po kroku i po każdym kroku zajrzeć do tabel:</p>
<table>
<thead><tr><th>Po kroku</th><th>Zapytanie</th><th>Co zobaczysz</th></tr></thead>
<tbody>
<tr><td>Wdrożenie</td><td><code>select key_, version_ from act_re_procdef;</code></td><td>Definicję <code>hello</code> w wersji 1, obok kilku przykładowych procesów, które serwer wdraża sam przy starcie (na przykład <code>vacationRequest</code>); kolejne wdrożenie tego samego pliku przez REST da wersję 2</td></tr>
<tr><td>Start instancji</td><td><code>select id_, act_id_, is_active_ from act_ru_execution;</code></td><td>Dwa wiersze: instancję procesu i wykonanie stojące na <code>approve</code></td></tr>
<tr><td>Start instancji</td><td><code>select name_, assignee_ from act_ru_task;</code></td><td>Zadanie bez przypisanej osoby</td></tr>
<tr><td>Start instancji</td><td><code>select group_id_, type_ from act_ru_identitylink;</code></td><td>Powiązanie grupy <code>sales</code> typu <code>candidate</code></td></tr>
<tr><td>Zakończenie zadania</td><td><code>select count(*) from act_ru_execution;</code></td><td>Zero: dane wykonania znikają razem z końcem instancji</td></tr>
<tr><td>Zakończenie zadania</td><td><code>select act_id_, act_type_ from act_hi_actinst;</code></td><td>Ślad całej drogi: start, zadanie, przepływy i koniec</td></tr>
</tbody>
</table>
<p>To ćwiczenie dobrze pokazuje podział, o którym mówił moduł 2: tabele <code>ACT_RU_</code> trzymają tylko to, co jeszcze trwa, i dlatego są małe, a tabele <code>ACT_HI_</code> rosną z każdą instancją. Gdy w przyszłości zobaczysz bazę Flowable, która zajmuje dziesiątki gigabajtów, prawie na pewno winna będzie historia, a nie dane wykonania.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Czytaj, ale nie poprawiaj</b></div><p>Zaglądanie do tabel jest świetnym narzędziem do nauki i diagnozowania. Zmian dokonuj jednak zawsze przez API, nawet na środowisku lokalnym, żeby nie przyzwyczaić się do skrótów, które na produkcji psują dane.</p></aside>
"""),
("Projekt Spring Boot ze starterem", r"""
<p>Serwer REST jest wygodny do eksperymentów, ale większość pracy z Flowable to silnik osadzony we własnej aplikacji. Utwórz zwykły projekt Maven ze Spring Boot 4.0 i dodaj starter silnika procesów:</p>
""" + code('xml', POM) + r"""
<p>Starter <code>flowable-spring-boot-starter-process</code> dołącza silnik procesów, a razem z nim, jako silniki podrzędne, Event Registry i IDM. W logu startowym zobaczysz ich konfiguratory i komunikat <code>ProcessEngine default created</code>. Konfiguracja w <code>application.yaml</code> wskazuje bazę <code>orders</code> z kontenera:</p>
""" + code('yaml', YAML) + r"""
<p>Skopiuj <code>hello.bpmn20.xml</code> do <code>src/main/resources/processes/</code>. To domyślne miejsce automatycznego wdrażania: przy każdym starcie starter wdraża pliki <code>*.bpmn20.xml</code> i <code>*.bpmn</code> z tego katalogu, a nową wersję definicji tworzy tylko wtedy, gdy plik się zmienił. Po uruchomieniu aplikacji tabela <code>act_re_procdef</code> w bazie <code>orders</code> zawiera definicję <code>hello</code>.</p>
<p>Ostatni krok to test. W katalogu testów ustaw bazę H2 w pamięci (<code>spring.datasource.url: jdbc:h2:mem:orders</code>), żeby testy nie zależały od Dockera, i napisz test, który przechodzi cały proces:</p>
""" + code('java', TEST) + r"""
<p>Ten test robi przez serwisy Javy dokładnie to, co w lekcji 3 robiłeś przez REST. Uruchomiony komendą <code>mvn test</code> trwa kilka sekund, łącznie ze stworzeniem tabel w H2. Na takim szkielecie oprzesz ćwiczenia z kolejnych modułów.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Bez processes.xml i bez webappów</b></div><p>Starter Camundy 7 dodawał zwykle Cockpit i Tasklist, a wdrażanie można było sterować plikiem <code>processes.xml</code>. W Flowable nie ma ani jednego, ani drugiego: modele wdraża się z katalogu <code>processes/</code> albo przez <code>RepositoryService</code>, a ekrany trzeba zbudować samemu.</p></aside>
"""),
("Czym modelować bez Flowable UI", r"""
<p>Skoro open source nie ma już modelera, nasuwa się pytanie, czym rysować procesy. Do wyboru są cztery drogi i każda ma swoje miejsce.</p>
<table>
<thead><tr><th>Narzędzie</th><th>Zalety</th><th>Ograniczenia</th></tr></thead>
<tbody>
<tr><td>Flowable Design w chmurze</td><td>Modeler od Flowable, rozumie wszystkie rozszerzenia <code>flowable:</code>, obsługuje BPMN, CMMN i DMN; konto dla użytkowników open source zakłada się na stronie Flowable</td><td>Działa w chmurze producenta; uruchomienie go u siebie wymaga płatnej licencji</td></tr>
<tr><td>Modeler bpmn.io lub Camunda Modeler</td><td>Darmowe, dobrze znane narzędzia graficzne, poprawny BPMN z częścią graficzną</td><td>Nie znają rozszerzeń <code>flowable:</code>; trzeba je dopisać w XML, a narzędzia mogą dopisać własne atrybuty</td></tr>
<tr><td>Pisanie XML w edytorze</td><td>Pełna kontrola, łatwe przeglądy w Git, brak zależności</td><td>Brak rysunku, dopóki nie dodasz części graficznej</td></tr>
<tr><td>Generowanie modelu z kodu</td><td>Flowable ma model Javy (<code>BpmnModel</code>) i konwerter do XML, przydatne przy powtarzalnych procesach</td><td>Proces staje się kodem, co utrudnia rozmowę z analitykiem</td></tr>
</tbody>
</table>
<p>W tym kursie modele są krótkie i pokazane w całości jako XML, bo chodzi o zrozumienie, co silnik z nimi robi. Gdy chcesz zobaczyć model narysowany, wklej go do przeglądarki BPMN w sekcji Playground tej strony; jeśli model nie ma części graficznej, narysuj go w modelerze bpmn.io, a potem dopisz atrybuty <code>flowable:</code> ręcznie.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Ustal jedno źródło prawdy</b></div><p>Najgorszy scenariusz to model rysowany przez analityka w jednym narzędziu i poprawiany przez programistę w XML, bez jasności, która wersja jest aktualna. Zespoły, którym to działa, trzymają modele w repozytorium razem z kodem, a narzędzie graficzne traktują wyłącznie jako edytor tych plików.</p></aside>
"""),
],
quiz=[
("Dlaczego w compose.yaml obraz flowable-rest jest przypięty do tagu 8.0.0, a nie latest?", ["Bo tag latest nie istnieje", "Żeby nowe wydanie nie zmieniło środowiska bez naszej wiedzy", "Bo wersja 8.0.0 jest szybsza", "Bo tylko ona działa z PostgreSQL"], 1, "Tag latest wskazuje najnowsze wydanie; po wyjściu 8.1 środowisko zmieniłoby się samo."),
("Kiedy PostgreSQL wykonuje skrypty z katalogu /docker-entrypoint-initdb.d?", ["Przy każdym starcie kontenera", "Tylko przy pierwszym starcie, na pustym wolumenie", "Po każdym wdrożeniu procesu", "Nigdy, trzeba je uruchomić ręcznie"], 1, "Skrypty inicjalizujące działają raz, gdy katalog danych jest pusty."),
("Po jakich końcówkach plików Flowable rozpoznaje modele BPMN?", [".xml i .json", ".bpmn20.xml i .bpmn", "Tylko .bpmn", ".flowable"], 1, "Silnik i automatyczne wdrażanie w Spring Boot obsługują .bpmn20.xml i .bpmn."),
("Jak zakończyć zadanie przez REST API Flowable?", ["DELETE /runtime/tasks/{id}", "POST /runtime/tasks/{id} z akcją complete w treści", "POST /runtime/tasks/{id}/complete", "PUT /history/tasks/{id}"], 1, "Flowable przyjmuje akcję w treści żądania: {\"action\": \"complete\"}."),
("Co dzieje się z wierszami w ACT_RU_EXECUTION po zakończeniu instancji?", ["Zostają z flagą ended", "Są usuwane; ślad zostaje w tabelach ACT_HI_", "Przenoszą się do ACT_GE_BYTEARRAY", "Zostają do ręcznego czyszczenia"], 1, "Tabele wykonania trzymają tylko to, co trwa; historia trafia do ACT_HI_."),
("Skąd starter Spring Boot domyślnie wdraża modele?", ["Z katalogu bpmn/ w katalogu domowym", "Z classpath:/processes/", "Z bazy danych", "Z serwera flowable-rest"], 1, "Domyślny prefiks to classpath*:/processes/, a końcówki to **.bpmn20.xml i **.bpmn."),
("Czego potrzeba, żeby uruchomić Flowable Design na własnych serwerach?", ["Niczego, jest open source", "Płatnej licencji", "Konta GitHub", "Wersji Flowable 6"], 1, "Wersja w chmurze jest dostępna dla użytkowników open source, ale uruchomienie u siebie wymaga licencji."),
],
)
