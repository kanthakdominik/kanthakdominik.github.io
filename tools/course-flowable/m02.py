M = dict(
n=2, t="Architektura silników", short="Architektura silników", track="Fundamenty",
intro="Z jakich silników składa się Flowable, jak się ze sobą łączą, które usługi dzielą, gdzie trzymają dane i czym różni się silnik osadzony w aplikacji od serwera REST. Po tym module będziesz wiedzieć, gdzie szukać każdej rzeczy, o której mówią kolejne lekcje.",
lessons=[
("Rodzina silników", r"""
<p>Gdy mówi się „silnik Flowable”, zwykle chodzi o silnik procesów BPMN. W rzeczywistości Flowable to <strong>rodzina silników</strong>, z których każdy obsługuje jeden rodzaj modeli albo jedną odpowiedzialność. Można używać jednego z nich, kilku albo wszystkich naraz, a każdy jest osobnym artefaktem w Mavenie.</p>
<table>
<thead><tr><th>Silnik</th><th>Co wykonuje</th><th>Główny obiekt</th></tr></thead>
<tbody>
<tr><td>Procesów (BPMN)</td><td>Procesy BPMN 2.0: przepływy, zadania, zdarzenia, bramki</td><td><code>ProcessEngine</code></td></tr>
<tr><td>Spraw (CMMN)</td><td>Sprawy CMMN 1.1: plany, etapy, sentry, kamienie milowe</td><td><code>CmmnEngine</code></td></tr>
<tr><td>Decyzji (DMN)</td><td>Tabele decyzyjne i serwisy decyzyjne DMN</td><td><code>DmnEngine</code></td></tr>
<tr><td>Event Registry</td><td>Definicje zdarzeń i kanałów, odbiór i wysyłka przez Kafkę, JMS czy RabbitMQ</td><td><code>EventRegistryEngine</code></td></tr>
<tr><td>Tożsamości (IDM)</td><td>Użytkownicy, grupy, uprawnienia i tokeny</td><td><code>IdmEngine</code></td></tr>
<tr><td>Aplikacji</td><td>Definicje aplikacji, czyli paczki łączące modele różnych typów</td><td><code>AppEngine</code></td></tr>
</tbody>
</table>
<p>Te silniki nie są niezależnymi programami, które rozmawiają przez sieć. Wszystkie działają w jednej aplikacji Javy, korzystają z tej samej bazy danych i tego samego menedżera transakcji, a jeden z nich pełni rolę <strong>silnika nadrzędnego</strong>. Pozostałe podłącza się do niego przez tak zwane <em>konfiguratory</em>, które przy starcie budują silnik podrzędny z tym samym źródłem danych. Dzięki temu proces BPMN może w jednej transakcji uruchomić sprawę CMMN, wywołać decyzję DMN i wysłać zdarzenie, a błąd w dowolnym kroku wycofa wszystko razem.</p>
<p>W aplikacji Spring Boot nie musisz tego składać ręcznie. Starter <code>flowable-spring-boot-starter</code> dołącza wszystkie silniki, a autokonfiguracja wybiera nadrzędny sama: jeśli na classpath jest silnik aplikacji, to on staje się nadrzędny, a silniki procesów, spraw, decyzji i zdarzeń podpinają się do niego. Węższe startery, takie jak <code>flowable-spring-boot-starter-process</code>, dołączają tylko wybrany silnik, a każdy z silników można też wyłączyć właściwością, na przykład <code>flowable.cmmn.enabled=false</code>.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Jeden silnik kontra rodzina</b></div><p>W Camundzie 7 jeden <code>ProcessEngine</code> obsługiwał BPMN, DMN i (dawniej) CMMN, a serwisy wszystkich trzech standardów były dostępne z tego samego obiektu. W Flowable każdy standard ma własny silnik z własnym zestawem serwisów i własnymi tabelami. Na początku wydaje się to bardziej skomplikowane, ale pozwala używać na przykład samego silnika DMN bez BPMN.</p></aside>
"""),
("ProcessEngine i jego serwisy", r"""
<p>Każdy silnik udostępnia swoje możliwości przez zestaw <strong>serwisów</strong>, czyli interfejsów Javy pogrupowanych według odpowiedzialności. Kod aplikacji prawie nigdy nie sięga do wnętrza silnika; wszystko, co robi, robi przez te serwisy. Najważniejsze są serwisy silnika procesów:</p>
<table>
<thead><tr><th>Serwis</th><th>Odpowiada za</th></tr></thead>
<tbody>
<tr><td><code>RepositoryService</code></td><td>Wdrożenia i definicje procesów: wdrażanie plików BPMN, wyszukiwanie definicji, zawieszanie definicji</td></tr>
<tr><td><code>RuntimeService</code></td><td>Działające instancje: start, zmienne, wiadomości, sygnały, wyszukiwanie wykonań</td></tr>
<tr><td><code>TaskService</code></td><td>Zadania użytkownika: wyszukiwanie, przypisanie, zakończenie, komentarze</td></tr>
<tr><td><code>HistoryService</code></td><td>Dane historyczne zakończonych i trwających instancji</td></tr>
<tr><td><code>ManagementService</code></td><td>Joby, timery, metadane bazy, wykonywanie poleceń silnika</td></tr>
<tr><td><code>IdentityService</code></td><td>Użytkownicy i grupy, przekierowane do silnika IDM</td></tr>
<tr><td><code>FormService</code></td><td>Proste właściwości formularzy zapisane w modelu BPMN</td></tr>
<tr><td><code>DynamicBpmnService</code></td><td>Zmiana wybranych właściwości definicji bez ponownego wdrożenia</td></tr>
<tr><td><code>ProcessMigrationService</code></td><td>Przenoszenie działających instancji na nową wersję definicji</td></tr>
</tbody>
</table>
<p>Pozostałe silniki mają analogiczne zestawy z prefiksem: <code>CmmnRuntimeService</code>, <code>CmmnTaskService</code>, <code>CmmnHistoryService</code>, <code>DmnDecisionService</code>, <code>DmnRepositoryService</code>, <code>EventRepositoryService</code>, <code>IdmIdentityService</code> i tak dalej. Kto zrozumie układ serwisów BPMN, odnajdzie się w pozostałych bez większego trudu.</p>
<p>Najprostszy sposób, żeby zobaczyć silnik w działaniu, to zbudować go w zwykłej metodzie <code>main</code>, z bazą H2 w pamięci:</p>
<pre><code class="language-java">ProcessEngine engine = ProcessEngineConfiguration
        .createStandaloneInMemProcessEngineConfiguration()
        .buildProcessEngine();

engine.getRepositoryService().createDeployment()
        .addClasspathResource("processes/order.bpmn20.xml")
        .deploy();

ProcessInstance pi = engine.getRuntimeService()
        .startProcessInstanceByKey("order", Map.of("amount", 120));

long open = engine.getTaskService().createTaskQuery()
        .processInstanceId(pi.getId()).count();</code></pre>
<p>Ten fragment pokazuje typowy rytm pracy z silnikiem: <code>RepositoryService</code> wdraża model, <code>RuntimeService</code> uruchamia instancję, a <code>TaskService</code> pozwala zobaczyć, na czym proces się zatrzymał. W Spring Boot serwisy są zwykłymi beanami, więc zamiast pobierać je z obiektu silnika, po prostu się je wstrzykuje.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Zapytania mają wspólny styl</b></div><p>Prawie każdy serwis udostępnia zapytania budowane łańcuchem metod: <code>createTaskQuery()</code>, <code>createProcessInstanceQuery()</code>, <code>createHistoricProcessInstanceQuery()</code>. Kończy się je metodą <code>list()</code>, <code>singleResult()</code>, <code>count()</code> albo <code>listPage(od, ile)</code>. Ten jeden wzorzec obsługuje większość codziennych potrzeb.</p></aside>
"""),
("Wspólne usługi", r"""
<p>Silniki procesów i spraw mają wiele wspólnych potrzeb: oba tworzą zadania dla ludzi, oba przechowują zmienne, oba planują timery i zadania asynchroniczne. Zamiast pisać to dwa razy, Flowable wydzielił te mechanizmy do <strong>wspólnych usług</strong>, z których korzysta każdy silnik.</p>
<table>
<thead><tr><th>Usługa</th><th>Co robi</th><th>Tabele</th></tr></thead>
<tbody>
<tr><td>Zadania</td><td>Zadania użytkownika z BPMN i zadania ludzkie z CMMN</td><td><code>ACT_RU_TASK</code>, <code>ACT_HI_TASKINST</code></td></tr>
<tr><td>Zmienne</td><td>Zmienne instancji, wykonań i zadań</td><td><code>ACT_RU_VARIABLE</code>, <code>ACT_HI_VARINST</code></td></tr>
<tr><td>Joby</td><td>Zadania asynchroniczne, timery, zawieszone i martwe joby, zewnętrzni workerzy</td><td><code>ACT_RU_JOB</code>, <code>ACT_RU_TIMER_JOB</code>, <code>ACT_RU_DEADLETTER_JOB</code>, <code>ACT_RU_EXTERNAL_JOB</code></td></tr>
<tr><td>Powiązania z tożsamością</td><td>Kto jest kandydatem, właścicielem albo uczestnikiem</td><td><code>ACT_RU_IDENTITYLINK</code></td></tr>
<tr><td>Powiązania encji</td><td>Relacje między instancjami, na przykład proces wywołany ze sprawy</td><td><code>ACT_RU_ENTITYLINK</code></td></tr>
<tr><td>Subskrypcje zdarzeń</td><td>Instancje czekające na wiadomość, sygnał albo zdarzenie</td><td><code>ACT_RU_EVENT_SUBSCR</code></td></tr>
<tr><td>Batch</td><td>Operacje na wielu instancjach naraz, na przykład migracja</td><td><code>FLW_RU_BATCH</code>, <code>FLW_RU_BATCH_PART</code></td></tr>
</tbody>
</table>
<p>Najciekawsze jest to, jak te tabele odróżniają właściciela wiersza. Zadanie z procesu BPMN ma wypełnione kolumny <code>PROC_INST_ID_</code> i <code>EXECUTION_ID_</code>, a zadanie ze sprawy CMMN ma je puste i zamiast nich wypełnia <code>SCOPE_ID_</code>, <code>SUB_SCOPE_ID_</code> i <code>SCOPE_TYPE_</code> z wartością <code>cmmn</code>. Dzięki temu jedna tabela zadań obsługuje oba silniki, a lista zadań w aplikacji może pokazać zadania z procesów i spraw jednym zapytaniem.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Kolumny scope to nowość</b></div><p>Tabele <code>ACT_RU_TASK</code> czy <code>ACT_RU_VARIABLE</code> wyglądają znajomo, ale kolumny <code>SCOPE_*</code> nie mają odpowiednika w Camundzie 7. Jeśli piszesz własne raporty SQL, pamiętaj, że zadanie bez <code>PROC_INST_ID_</code> nie jest błędem: to po prostu zadanie ze sprawy CMMN.</p></aside>
"""),
("Baza danych i tabele", r"""
<p>Cały stan Flowable leży w relacyjnej bazie. Artefakty silników zawierają skrypty tworzące tabele dla PostgreSQL, MySQL, Oracle, Microsoft SQL Server, DB2, CockroachDB oraz baz w pamięci H2 i HSQL, więc wybór bazy rzadko jest ograniczeniem. Nazwy tabel mówią, do kogo należą i jaki rodzaj danych przechowują.</p>
<table>
<thead><tr><th>Prefiks</th><th>Właściciel</th><th>Przykłady</th></tr></thead>
<tbody>
<tr><td><code>ACT_RE_</code></td><td>Repozytorium BPMN: wdrożenia i definicje</td><td><code>ACT_RE_DEPLOYMENT</code>, <code>ACT_RE_PROCDEF</code></td></tr>
<tr><td><code>ACT_RU_</code></td><td>Dane wykonania; wiersz znika, gdy instancja się kończy</td><td><code>ACT_RU_EXECUTION</code>, <code>ACT_RU_TASK</code>, <code>ACT_RU_JOB</code></td></tr>
<tr><td><code>ACT_HI_</code></td><td>Historia; zostaje po zakończeniu instancji</td><td><code>ACT_HI_PROCINST</code>, <code>ACT_HI_ACTINST</code></td></tr>
<tr><td><code>ACT_GE_</code></td><td>Dane ogólne: właściwości silnika, pliki binarne</td><td><code>ACT_GE_PROPERTY</code>, <code>ACT_GE_BYTEARRAY</code></td></tr>
<tr><td><code>ACT_ID_</code></td><td>Silnik IDM</td><td><code>ACT_ID_USER</code>, <code>ACT_ID_GROUP</code></td></tr>
<tr><td><code>ACT_CMMN_</code></td><td>Silnik spraw</td><td><code>ACT_CMMN_RU_CASE_INST</code>, <code>ACT_CMMN_RU_PLAN_ITEM_INST</code></td></tr>
<tr><td><code>ACT_DMN_</code></td><td>Silnik decyzji</td><td><code>ACT_DMN_DECISION</code>, <code>ACT_DMN_HI_DECISION_EXECUTION</code></td></tr>
<tr><td><code>FLW_EVENT_</code>, <code>FLW_CHANNEL_</code></td><td>Event Registry</td><td><code>FLW_EVENT_DEFINITION</code>, <code>FLW_CHANNEL_DEFINITION</code></td></tr>
<tr><td><code>ACT_APP_</code></td><td>Silnik aplikacji</td><td><code>ACT_APP_DEPLOYMENT</code>, <code>ACT_APP_APPDEF</code></td></tr>
</tbody>
</table>
<p>Przy starcie silnik sprawdza wersję schematu zapisaną w bazie i postępuje zgodnie z ustawieniem <code>flowable.database-schema-update</code>. Wartość domyślna w Spring Boot, <code>true</code>, tworzy brakujące tabele i aktualizuje istniejące do wersji silnika. Wartość <code>false</code> tylko sprawdza zgodność i przerywa start, jeśli schemat jest inny. Wartości <code>create-drop</code> i <code>drop-create</code> przydają się w testach.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Automatyczna aktualizacja schematu na produkcji</b></div><p>Ustawienie <code>true</code> jest wygodne lokalnie, ale na produkcji oznacza, że pierwsza instancja aplikacji z nową wersją Flowable zmieni schemat bazy w trakcie startu. Wiele zespołów woli ustawić tam <code>false</code> i uruchamiać skrypty aktualizacji z artefaktów Flowable świadomie, w ramach wdrożenia, na przykład przez Flyway albo Liquibase. Wrócimy do tego w module 18.</p></aside>
<p>Warto też pamiętać o prostej zasadzie: do tabel silnika się nie pisze. Czytanie ich przy diagnozowaniu problemów jest w porządku, ale każda zmiana powinna iść przez serwisy, bo silnik trzyma w tabelach liczniki wersji do blokowania optymistycznego i powiązania, których ręczna zmiana łatwo nie uwzględni.</p>
"""),
("Silnik osadzony czy serwer REST", r"""
<p>Flowable można uruchomić na dwa podstawowe sposoby i od tego wyboru zależy, jak wygląda reszta architektury.</p>
<p><strong>Silnik osadzony</strong> działa wewnątrz Twojej aplikacji, najczęściej Spring Boot. Kod biznesowy wywołuje serwisy bezpośrednio, delegaty Javy wykonują się w tym samym procesie, a silnik i aplikacja dzielą transakcję bazy danych. To najczęstszy i najbardziej naturalny sposób używania Flowable.</p>
<p><strong>Serwer REST</strong> to gotowa aplikacja <code>flowable-rest</code>, dostępna także jako obraz Dockera <code>flowable/flowable-rest</code>. Silnik działa w niej sam, a Twoje usługi rozmawiają z nim przez HTTP: wdrażają modele, uruchamiają instancje, kończą zadania. Kod nie może wtedy działać w silniku jako delegat, więc pracę w procesach wykonują zewnętrzni workerzy, którzy pobierają zadania przez REST, podobnie jak job workery w Camundzie 8.</p>
<table>
<thead><tr><th>Pytanie</th><th>Silnik osadzony</th><th>Serwer REST</th></tr></thead>
<tbody>
<tr><td>Gdzie działa kod procesu?</td><td>W silniku, jako delegaty i listenery</td><td>W zewnętrznych workerach</td></tr>
<tr><td>Transakcja z kodem biznesowym</td><td>Wspólna</td><td>Osobna, trzeba dbać o idempotencję</td></tr>
<tr><td>Języki usług</td><td>Java lub inny język JVM</td><td>Dowolny, przez HTTP</td></tr>
<tr><td>Wdrożenie nowej wersji kodu</td><td>Razem z aplikacją</td><td>Silnik i usługi wdrażane osobno</td></tr>
</tbody>
</table>
<p>W obu wariantach można uruchomić kilka węzłów na jednej bazie. Węzły nie rozmawiają ze sobą bezpośrednio; koordynują się przez bazę danych, w której blokują joby do wykonania, a blokowanie optymistyczne chroni przed jednoczesną zmianą tej samej instancji. To prosty model klastra, który dobrze działa przy umiarkowanym ruchu, ale ma ten sam sufit co Camunda 7: przepustowość ostatecznie ogranicza jedna baza.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Mieszany model jest normalny</b></div><p>W praktyce wiele systemów łączy oba podejścia: główna aplikacja osadza silnik i wykonuje proste kroki jako delegaty, a długie albo wymagające innego języka operacje oddaje zewnętrznym workerom. Kurs pokaże oba warianty: w module 3 uruchomisz serwer REST w Dockerze, a od modułu 4 będziesz pracować głównie z silnikiem osadzonym w Spring Boot.</p></aside>
"""),
],
quiz=[
("Który obiekt jest punktem wejścia do silnika spraw CMMN?", ["ProcessEngine", "CmmnEngine", "CaseService", "AppEngine"], 1, "Każdy silnik ma własny obiekt główny i własne serwisy; dla CMMN to CmmnEngine z serwisami takimi jak CmmnRuntimeService."),
("Co łączy silniki Flowable działające w jednej aplikacji?", ["Komunikacja przez REST", "To samo źródło danych i menedżer transakcji, podpięte przez konfiguratory do silnika nadrzędnego", "Wspólna kolejka Kafka", "Nic, każdy silnik ma osobną bazę"], 1, "Silniki podrzędne są budowane przez konfiguratory z tym samym źródłem danych, więc mogą działać w jednej transakcji."),
("Który serwis służy do wdrożenia pliku BPMN?", ["RuntimeService", "ManagementService", "RepositoryService", "DynamicBpmnService"], 2, "RepositoryService zarządza wdrożeniami i definicjami procesów."),
("Jak w tabeli ACT_RU_TASK rozpoznać zadanie ze sprawy CMMN?", ["Ma wypełnione PROC_INST_ID_", "Ma SCOPE_TYPE_ = cmmn i wypełnione SCOPE_ID_, a puste PROC_INST_ID_", "Jest w osobnej tabeli ACT_CMMN_TASK", "Ma prefiks CMMN_ w identyfikatorze"], 1, "Wspólna tabela zadań obsługuje oba silniki; zadania CMMN opisują kolumny SCOPE_*."),
("Co robi ustawienie flowable.database-schema-update=false?", ["Usuwa schemat przy zatrzymaniu", "Tworzy i aktualizuje tabele przy starcie", "Tylko sprawdza zgodność schematu i przerywa start, jeśli się nie zgadza", "Wyłącza zapisywanie historii"], 2, "Wartość false nie zmienia bazy; jeśli wersja schematu nie pasuje do silnika, start się nie udaje."),
("Jak koordynują się węzły Flowable działające na jednej bazie?", ["Przez protokół Raft", "Przez bazę danych: blokady jobów i blokowanie optymistyczne", "Przez Hazelcast", "Nie da się uruchomić kilku węzłów"], 1, "Węzły nie rozmawiają ze sobą bezpośrednio; blokują joby w bazie, a wersje wierszy chronią przed równoczesnymi zmianami."),
("Gdzie wykonuje się kod procesu, gdy silnik działa jako serwer flowable-rest?", ["W delegatach Javy wdrożonych razem z modelem", "W zewnętrznych workerach, które pobierają pracę przez REST", "W przeglądarce użytkownika", "W bazie danych jako procedury składowane"], 1, "Serwer REST nie zna Twojego kodu, więc pracę wykonują zewnętrzni workerzy."),
],
)
