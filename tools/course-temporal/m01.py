import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm01_code.py'))
code = C['code']

M = dict(
n=1, t="Czym jest Temporal", short="Czym jest Temporal", track="Podstawy",
intro="Jaki problem rozwiązuje Temporal, czym jest trwałe wykonanie, skąd się wziął, co jest open source, a co jest usługą w chmurze, i czym jego podejście różni się od silników BPMN, takich jak Camunda i Flowable. Ten moduł daje mapę, do której odwołują się wszystkie następne.",
lessons=[
("Proces dłuższy niż program", r"""
<p>Weźmy zwykłe zamówienie w sklepie. Trzeba pobrać płatność, przekazać paczkę do magazynu, a po trzech dniach od wysyłki poprosić klienta o opinię. Każdy krok to wywołanie innego systemu, a całość trwa dłużej, niż żyje jakikolwiek proces aplikacji. W tym czasie serwer zostanie zrestartowany, aplikacja wdrożona w nowej wersji, a usługa płatności raz czy dwa nie odpowie.</p>
<p>Zwykły kod nie przetrwa takiej drogi. Zmienna w pamięci znika przy restarcie, a pętla czekająca trzy dni nie ma sensu. Dlatego w praktyce taki proces rozkłada się na tabelę stanów, kolejki, zadania cykliczne i osobną obsługę ponowień:</p>
""" + code('text', C['DIY']) + r"""
<p>To działa, ale logika biznesowa, która mieści się w pięciu zdaniach, jest rozrzucona po pięciu miejscach. Nikt nie widzi całego procesu naraz, każda zmiana wymaga poprawek w kilku komponentach, a przypadki brzegowe, takie jak awaria między zapisem stanu a wysłaniem wiadomości, wychodzą dopiero na produkcji.</p>
<table>
<thead><tr><th>Co trzeba zbudować samodzielnie</th><th>Co daje Temporal</th></tr></thead>
<tbody>
<tr><td>Tabela stanów i pilnowanie, by stan zgadzał się z rzeczywistością</td><td>Stan zapisany automatycznie jako historia zdarzeń</td></tr>
<tr><td>Zadania cykliczne budzące procesy</td><td>Trwałe timery, które przeżywają restarty</td></tr>
<tr><td>Ponowienia z licznikiem i odstępami</td><td>Polityka ponowień ustawiana przy wywołaniu</td></tr>
<tr><td>Kolejki między krokami</td><td>Kolejki zadań zarządzane przez serwer</td></tr>
<tr><td>Ręczne szukanie, gdzie utknęło zamówienie</td><td>Podgląd każdego wykonania w Web UI i CLI</td></tr>
</tbody>
</table>
"""),
("Trwałe wykonanie", r"""
<p>Temporal proponuje coś, co na pierwszy rzut oka wygląda na sztuczkę: piszesz proces jako zwykły kod, krok po kroku, a platforma dba o to, żeby ten kod wykonał się do końca, nawet jeśli po drodze padnie maszyna, na której działał. Temporal nazywa to <strong>trwałym wykonaniem</strong> (durable execution). Tak wygląda opisane wyżej zamówienie w Java SDK:</p>
""" + code('java', C['WORKFLOW']) + r"""
<p>Kod wygląda na naiwny, ale nie jest. <code>Workflow.sleep</code> na trzy dni nie blokuje wątku przez trzy dni, a wywołania <code>activities</code> nie są zwykłymi wywołaniami metod. Każdy krok zostaje zapisany na serwerze Temporal jako zdarzenie w historii wykonania. Tak wyglądała historia tego zamówienia na serwerze deweloperskim zaraz po starcie:</p>
""" + code('text', C['HISTORY']) + r"""
<p>Po trzech dniach serwer przypomni sobie o timerze i przekaże pracę dowolnemu działającemu workerowi. Worker nie pamięta niczego z wcześniejszego wykonania, więc najpierw odtworzy stan: uruchomi kod od początku, a zamiast ponownie wywoływać płatność i wysyłkę, weźmie ich wyniki z historii. Gdy dojdzie do miejsca, w którym historia się kończy, wykona dalej to, czego jeszcze nie było, czyli prośbę o opinię.</p>
<ol>
<li><b>Workflow</b> to kod opisujący kolejność kroków. Musi być deterministyczny, bo jest odtwarzany z historii. Moduł 5 pokazuje, co to oznacza w praktyce.</li>
<li><b>Aktywność</b> (activity) to krok, który dotyka świata zewnętrznego: płatność, e-mail, zapis w bazie. Może się nie udać i jest ponawiana.</li>
<li><b>Worker</b> to proces w Twojej aplikacji, który wykonuje kod workflow i aktywności. Serwer Temporal sam nie uruchamia żadnego Twojego kodu.</li>
</ol>
"""),
("Skąd się wziął Temporal", r"""
<p>Temporal nie powstał od zera. Jego twórcy, Maxim Fateev i Samar Abbas, przez lata budowali podobne systemy w dużych firmach. Fateev prowadził w Amazonie prace nad Simple Workflow Service (SWF), Abbas stworzył w Microsofcie Durable Task Framework, na którym oparto później Azure Durable Functions. W 2015 roku spotkali się w Uberze i stworzyli tam <strong>Cadence</strong>, silnik open source, który Uber używał do setek wewnętrznych procesów.</p>
<table>
<thead><tr><th>Data</th><th>Wydarzenie</th></tr></thead>
<tbody>
<tr><td>początek lat 2010</td><td>Amazon SWF i Microsoft Durable Task Framework: pierwsze wersje idei</td></tr>
<tr><td>2015</td><td>Cadence w Uberze, od początku jako open source</td></tr>
<tr><td>2019</td><td>Fateev i Abbas zakładają firmę Temporal Technologies i fork Cadence</td></tr>
<tr><td>wrzesień 2020</td><td>Serwer Temporal 1.0</td></tr>
<tr><td>luty 2026</td><td>Runda finansowania Series D</td></tr>
<tr><td>wrzesień 2026</td><td>Runda Series E: 550 mln dolarów, wycena 12,55 mld dolarów według firmy</td></tr>
<tr><td>wrzesień 2026</td><td>Serwer 1.32; w grudniu wydanie poprawkowe 1.32.3</td></tr>
<tr><td>grudzień 2026</td><td>Java SDK 1.42.0, na którym oparty jest ten kurs</td></tr>
</tbody>
</table>
<p>Repozytorium serwera na GitHubie zaczyna się od kodu Cadence z października 2016 roku, więc wiele decyzji projektowych Temporala ma za sobą prawie dekadę produkcji. Według firmy z Temporala korzystają między innymi Netflix, Snap, OpenAI, NVIDIA, Salesforce i Booking.com, a płacących klientów jest ponad 4300.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Inna linia rodowa</b></div><p>Camunda i Flowable wyrosły z Activiti i od początku wykonują modele BPMN 2.0. Temporal wyrósł z rozproszonych systemów w chmurach publicznych i nigdy nie miał modelu graficznego. Te różne korzenie tłumaczą większość różnic, które zobaczysz w kursie.</p></aside>
"""),
("Open source i Temporal Cloud", r"""
<p>Serwer Temporal jest dostępny na licencji MIT i można go w całości uruchomić u siebie: w Dockerze, na Kubernetesie albo jako pojedynczy plik wykonywalny w trybie deweloperskim. SDK dla Javy ma licencję Apache 2.0. Firma Temporal Technologies zarabia na <strong>Temporal Cloud</strong>, czyli tym samym serwerze utrzymywanym jako usługa, rozliczanym według zużycia.</p>
<table>
<thead><tr><th>Element</th><th>Własny serwer</th><th>Temporal Cloud</th></tr></thead>
<tbody>
<tr><td>Serwer i baza</td><td>Utrzymujesz sam: PostgreSQL, MySQL albo Cassandra, opcjonalnie Elasticsearch</td><td>Utrzymuje Temporal</td></tr>
<tr><td>Workery</td><td>Twoja aplikacja</td><td>Też Twoja aplikacja, łączy się z chmurą</td></tr>
<tr><td>Kod workflow i aktywności</td><td>Ten sam</td><td>Ten sam</td></tr>
<tr><td>Koszt</td><td>Infrastruktura i ludzie</td><td>Opłata za akcje i przechowywanie</td></tr>
</tbody>
</table>
<p>Ważna cecha tej architektury: workery zawsze działają u Ciebie, także przy Temporal Cloud. Twój kod i dane wejściowe aktywności nie wykonują się w chmurze dostawcy. Do serwera trafia historia zdarzeń z argumentami i wynikami, które można szyfrować po stronie klienta, o czym mówi moduł 16.</p>
<p>SDK istnieją dla Javy, Go, Pythona, TypeScriptu, .NET, Ruby i PHP, a SDK dla Rusta jest w publicznej wersji testowej. Workflow napisany w jednym języku może wywoływać aktywności napisane w innym, bo łączy je tylko serwer i nazwa kolejki zadań. Ten kurs używa Javy, a gdzie to pasuje, Spring Boot.</p>
"""),
("Temporal a silniki BPMN", r"""
<p>Kto zna Camundę albo Flowable, zada od razu pytanie: czym to się różni od silnika procesów? Oba podejścia rozwiązują ten sam problem długotrwałych procesów, ale zaczynają z przeciwnych końców.</p>
<table>
<thead><tr><th>Obszar</th><th>Silnik BPMN (Camunda, Flowable)</th><th>Temporal</th></tr></thead>
<tbody>
<tr><td>Źródło prawdy o procesie</td><td>Model graficzny BPMN</td><td>Kod w języku programowania</td></tr>
<tr><td>Kto czyta proces</td><td>Analityk i programista</td><td>Głównie programista</td></tr>
<tr><td>Rozgałęzienia, pętle</td><td>Bramki i przepływy w modelu</td><td><code>if</code>, <code>for</code>, wyjątki</td></tr>
<tr><td>Zadania ludzkie</td><td>Wbudowany user task, listy zadań</td><td>Brak; sygnał albo update od Twojej aplikacji</td></tr>
<tr><td>Wersjonowanie</td><td>Każda instancja zostaje na swojej wersji modelu</td><td>Ten sam kod odtwarza stare i nowe wykonania; zmiany wymagają ostrożności</td></tr>
<tr><td>Testy</td><td>Testy modelu z silnikiem</td><td>Zwykłe testy jednostkowe z przeskakiwaniem czasu</td></tr>
</tbody>
</table>
<p>Temporal jest mocny tam, gdzie proces jest techniczny i złożony: orkiestracja mikroserwisów, przetwarzanie danych, wdrożenia infrastruktury, pętle agentów AI. Silnik BPMN jest mocny tam, gdzie proces musi być zrozumiały dla biznesu, ma dużo pracy ludzkiej i podlega audytowi na poziomie modelu. Moduł 21 wraca do tego wyboru, gdy będziesz już znać oba światy.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Kod zamiast diagramu nie znaczy bez struktury</b></div><p>W Camundzie 8 też piszesz kod, ale tylko dla zadań; kolejność kroków jest w modelu. W Temporal kolejność kroków jest w kodzie workflow, a zadania to aktywności. To odpowiednik procesu BPMN, w którym wszystko jest zadaniem serwisowym, a bramki zapisano jako <code>if</code>.</p></aside>
"""),
("Jak zbudowany jest kurs", r"""
<p>Kurs prowadzi od pierwszego workflow do produkcji w sześciu ścieżkach. Każdy przykład został uruchomiony na serwerze Temporal 1.32 z Java SDK 1.42, a wyjścia programów w lekcjach pochodzą z tych uruchomień.</p>
<table>
<thead><tr><th>Ścieżka</th><th>Moduły</th><th>Czego się nauczysz</th></tr></thead>
<tbody>
<tr><td>Podstawy</td><td>1–4</td><td>Architektura serwera, środowisko lokalne, pierwszy workflow i jego historia</td></tr>
<tr><td>Model programowania</td><td>5–10</td><td>Determinizm, aktywności i ponowienia, sygnały i update, czas, długie procesy, błędy i saga</td></tr>
<tr><td>Zmiany i testy</td><td>11–13</td><td>Wersjonowanie działającego kodu, testy z przeskakiwaniem czasu, Spring Boot</td></tr>
<tr><td>Zaawansowane</td><td>14–17</td><td>Nexus, priorytety kolejek, szyfrowanie danych, wyszukiwanie, agenci AI</td></tr>
<tr><td>Produkcja</td><td>18–20</td><td>Własny serwer, strojenie workerów, operacje i Temporal Cloud</td></tr>
<tr><td>Na koniec</td><td>21–22</td><td>Porównanie z BPMN, lekcje z praktyki, lista kontrolna</td></tr>
</tbody>
</table>
<p>Do wygodnej pracy z kursem przyda się znajomość Javy na poziomie interfejsów i lambd oraz Docker. Wiedza o BPMN nie jest potrzebna, ale ramki „W BPMN” pomogą tym, którzy przychodzą z Camundy albo Flowable.</p>
"""),
],
quiz=[
("Co oznacza trwałe wykonanie w Temporal?", ["Kod działa na jednym serwerze bez przerwy", "Stan wykonania jest zapisywany jako historia i odtwarzany po awarii, więc kod dochodzi do końca", "Dane są zapisywane w pamięci podręcznej", "Workflow nie może trwać dłużej niż minutę"], 1, "Stan to historia zdarzeń na serwerze, a worker odtwarza go po restarcie."),
("Co robi Workflow.sleep(Duration.ofDays(3))?", ["Blokuje wątek na trzy dni", "Zapisuje trwały timer na serwerze; workflow wznowi się po trzech dniach na dowolnym workerze", "Rzuca wyjątek, bo czas jest za długi", "Usypia cały worker"], 1, "W historii pojawiło się zdarzenie TimerStarted."),
("Gdzie wykonuje się kod workflow i aktywności?", ["Na serwerze Temporal", "W workerach działających w Twojej aplikacji", "W bazie danych", "W przeglądarce"], 1, "Serwer przechowuje historię i kolejki, ale nie uruchamia Twojego kodu."),
("Z jakiego projektu wywodzi się Temporal?", ["Activiti", "Cadence z Ubera", "Apache Airflow", "Zeebe"], 1, "Fateev i Abbas stworzyli Cadence w Uberze w 2015 roku, a Temporal w 2019."),
("Na jakiej licencji jest serwer Temporal?", ["Komercyjnej", "MIT", "AGPL", "Apache 2.0 tylko do celów niekomercyjnych"], 1, "SDK dla Javy ma licencję Apache 2.0, a Temporal Cloud to płatna usługa."),
("Co z poniższych jest prawdą przy korzystaniu z Temporal Cloud?", ["Kod aktywności wykonuje się w chmurze dostawcy", "Workery nadal działają u Ciebie", "Nie trzeba pisać workerów", "Historia nie jest przechowywana"], 1, "Do chmury trafia historia, którą można szyfrować po stronie klienta."),
("Jak w Temporal realizuje się zadanie dla człowieka?", ["Wbudowanym user taskiem", "Sygnałem albo update wysłanym do workflow przez Twoją aplikację", "Nie da się", "Przez formularz w Web UI"], 1, "Temporal nie ma list zadań; moduł 7 pokazuje, jak to zbudować."),
],
)
