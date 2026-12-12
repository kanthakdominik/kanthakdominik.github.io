import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm17_code.py'))
code = C['code']

M = dict(
n=17, t="Agenci AI", short="Agenci AI", track="Zaawansowane",
intro="Agent AI to pętla: model językowy decyduje, którego narzędzia użyć, program je wywołuje, wynik wraca do modelu, i tak aż do odpowiedzi. Taka pętla potrafi trwać minuty albo dni, gdy po drodze czeka na człowieka, a każdy jej krok może się nie udać. To dokładnie ten rodzaj programu, do którego zbudowano Temporal. W tym module piszemy agenta obsługi klienta w Javie z integracją Temporala ze Spring AI, zaglądamy do jego historii, zabijamy workera w połowie rozmowy i sprawdzamy, czy agent dokończy pracę bez powtarzania wywołań modelu.",
lessons=[
("Dlaczego agent potrzebuje trwałości", r"""
<p>Prosty agent w zwykłym programie trzyma całą rozmowę w pamięci procesu. Jeśli proces padnie w połowie, rozmowa przepada, a wraz z nią zapłacone już wywołania modelu i skutki wywołanych narzędzi. Jeśli model zwróci błąd limitu zapytań, program musi sam ponawiać. Jeśli agent musi zapytać człowieka o zgodę, program musiałby czekać godzinami z otwartym wątkiem. Każdy z tych problemów Temporal rozwiązuje mechanizmem, który znamy z poprzednich modułów:</p>
<table>
<thead><tr><th>Element agenta</th><th>W Temporalu</th><th>Co daje</th></tr></thead>
<tbody>
<tr><td>Pętla agenta</td><td>Workflow</td><td>Rozmowa przetrwa awarię, a po restarcie wznawia się od ostatniego kroku</td></tr>
<tr><td>Wywołanie modelu</td><td>Aktywność</td><td>Limit czasu, ponawianie przy błędach i limitach zapytań, odpowiedź zapisana w historii</td></tr>
<tr><td>Narzędzie z efektem ubocznym</td><td>Aktywność albo operacja Nexus</td><td>Ponawianie, idempotencja, wywołanie innego zespołu</td></tr>
<tr><td>Zgoda człowieka</td><td>Sygnał lub update i <code>Workflow.await</code></td><td>Czekanie dowolnie długo bez zajmowania zasobów</td></tr>
<tr><td>Długa rozmowa</td><td>Continue-as-new</td><td>Historia nie rośnie bez końca</td></tr>
</tbody>
</table>
<p>Temporal oferuje gotowe integracje z bibliotekami do agentów. Dla Pythona integracja z OpenAI Agents SDK jest dostępna produkcyjnie od Replay 2026. Dla Javy jest integracja ze Spring AI w wersji zapoznawczej, w artefakcie <code>io.temporal:spring-ai</code> wydawanym osobno od SDK. Wersja 0.1.1 z października 2026 roku jest zbudowana na Spring Boot 4.0.8 i Spring AI 2.0.1. Starszy artefakt <code>temporal-spring-ai</code> jest z nią niezgodny, a historii utworzonych w starym nie da się odtwarzać w nowym.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Agent w podprocesie ad hoc</b></div><p>Camunda 8 modeluje agenta jako podproces ad hoc, w którym model wybiera, które zadania aktywować, a konektor wywołuje LLM. Pętla jest więc widoczna na diagramie, ale jej logika, czyli prompt i lista narzędzi, leży w konfiguracji konektora. W Temporalu pętla to kilka linii kodu workflow, a narzędzia to zwykłe aktywności. Nie ma diagramu, za to wszystko, co agent zrobił, jest w historii, krok po kroku.</p></aside>
"""),
("Pierwszy agent w Javie", r"""
<p>Projekt to aplikacja Spring Boot z modułu 13, do której dochodzi integracja ze Spring AI. W prawdziwym projekcie dodałbyś też starter konkretnego modelu, na przykład OpenAI albo Anthropic, który utworzy bean <code>ChatModel</code>:</p>
""" + code('xml', C['POM']) + r"""
<p>Narzędzia, które mają skutki w świecie zewnętrznym, są zwykłymi aktywnościami. Adnotacja <code>@Tool</code> ze Spring AI opisuje je modelowi, a <code>@ActivityInterface</code> sprawia, że wywołanie przejdzie przez Temporala:</p>
""" + code('java', C['TOOLS']) + r"""
<p>Workflow buduje klienta czatu z modelem opakowanym w aktywność i podaje mu narzędzia. Jedno wywołanie <code>call()</code> wykonuje całą pętlę agenta: pyta model, wykonuje narzędzia, o które poprosił, i pyta znowu, aż model odpowie tekstem:</p>
""" + code('java', C['WF']) + r"""
<p><code>ActivityChatModel.forDefault()</code> to implementacja interfejsu <code>ChatModel</code> ze Spring AI, która zamiast wywołać model zleca aktywność <code>CallChatModel</code>. Tę aktywność rejestruje na workerach sama integracja, a w niej wywoływany jest prawdziwy bean modelu. Narzędzie <code>askManager</code> jest zwykłą klasą bez interfejsu aktywności, więc działa w wątku workflow i może czekać na sygnał.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Model w tym przykładzie jest atrapą</b></div><p>W środowisku, w którym powstawał kurs, nie było dostępu do API modeli, więc w miejsce prawdziwego modelu podstawiliśmy deterministyczny bean <code>ChatModel</code>, który na podstawie rozmowy wybiera kolejny krok. Integracja nie widzi różnicy: dostaje ten sam interfejs i zapisuje w historii taką samą odpowiedź, jaką zapisałaby dla prawdziwego modelu. Dzięki temu wyniki poniżej są powtarzalne.</p></aside>
""" + code('java', C['MODEL']) + r"""
"""),
("Co agent zapisuje w historii", r"""
<p>Uruchomiliśmy agenta z pytaniem klienta o zwrot pieniędzy za uszkodzone zamówienie 7001. Worker wypisał dwa wywołania modelu i jedno narzędzie, po czym agent zatrzymał się na pytaniu do kierownika:</p>
""" + code('text', C['RUN1']) + code('text', C['HIST']) + r"""
<p>Każde wywołanie modelu to aktywność <code>CallChatModel</code> z domyślnym limitem 120 sekund i trzema próbami. Każde narzędzie z interfejsem aktywności to osobna aktywność o nazwie metody, jak w module 4. Pytanie do kierownika nie jest aktywnością: widać tylko timer z <code>Workflow.await</code>, sygnał i odwołanie timera. Wynik wywołania modelu zapisany w historii zawiera prośbę o narzędzie:</p>
""" + code('text', C['RESULT5']) + r"""
<p>Warto zwrócić uwagę na rozmiar wejścia kolejnych wywołań modelu: 1759, 2092, 2412 i 2733 bajty. Model nie ma pamięci, więc każde wywołanie dostaje całą dotychczasową rozmowę, a historia workflow przechowuje ją przy każdym wywołaniu od nowa. Przy długich rozmowach i dużych wynikach narzędzi historia rośnie szybko, a limity z modułu 9 dotyczą agentów tak samo jak każdego innego workflow.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Historia agenta to jego dziennik audytu</b></div><p>Każda decyzja modelu, każde wywołanie narzędzia z argumentami i każda zgoda człowieka są w historii z czasem i kolejnością. Przy agentach, którym pozwalasz wydawać pieniądze albo zmieniać dane, to bezcenne: na pytanie „dlaczego agent zwrócił klientowi 180 euro” odpowiada historia, zdarzenie po zdarzeniu.</p></aside>
"""),
("Człowiek w pętli i awaria w trakcie", r"""
<p>Agent czekał na decyzję kierownika. W tym momencie zabiliśmy proces workera, uruchomiliśmy go ponownie i dopiero wtedy wysłaliśmy sygnał z decyzją:</p>
""" + code('text', C['CRASH']) + r"""
<p>Nowy proces nie wywołał ponownie ani modelu, ani narzędzia <code>checkOrder</code>. Odtworzył workflow z historii, w której były już odpowiedzi dwóch pierwszych wywołań modelu i wynik sprawdzenia zamówienia, i od razu dostał rozmowę z sześcioma wiadomościami. Licznik w atrapie modelu zaczął się od 1, bo to nowy proces, ale z perspektywy agenta to było trzecie i czwarte wywołanie. Z prawdziwym modelem oznacza to, że awaria workera nie kosztuje ponownie zapłaconych tokenów ani ponownie wykonanych narzędzi.</p>
<ol>
<li>Wywołania modelu wykonane przed awarią są zapisane w historii, więc przy odtwarzaniu ich wyniki są brane z historii, jak każdej aktywności.</li>
<li>Czekanie na człowieka nie zajmowało workera: przez czas oczekiwania w pamięci serwera był tylko timer, a worker mógł w tym czasie nie istnieć.</li>
<li>Jeśli worker padnie w trakcie wywołania modelu, ta jedna aktywność zostanie ponowiona po upływie limitu czasu. Wtedy model zostanie wywołany drugi raz i może odpowiedzieć inaczej, ale do historii trafi tylko odpowiedź z udanej próby.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Odpowiedź modelu jest niedeterministyczna, workflow nie</b></div><p>Workflow pozostaje deterministyczny, bo nie wywołuje modelu sam, tylko przez aktywność, której wynik jest zapisany. Gdybyś wywołał klienta HTTP modelu bezpośrednio w kodzie workflow, każde odtworzenie dostałoby inną odpowiedź i inną listę narzędzi do wywołania, co skończyłoby się błędem niedeterminizmu z modułu 5.</p></aside>
"""),
("Dobre praktyki dla agentów", r"""
<p>Integracja rozróżnia cztery rodzaje narzędzi według tego, jak zostały przekazane do <code>defaultTools</code>:</p>
<table>
<thead><tr><th>Rodzaj narzędzia</th><th>Gdzie się wykonuje</th><th>Kiedy go używać</th></tr></thead>
<tbody>
<tr><td>Stub aktywności z metodami <code>@Tool</code></td><td>Jako aktywność na workerze</td><td>Wywołania zewnętrznych usług, które potrzebują ponawiania i limitów czasu</td></tr>
<tr><td>Stub usługi Nexus z metodami <code>@Tool</code></td><td>Jako operacja Nexus</td><td>Narzędzia należące do innego zespołu lub przestrzeni nazw</td></tr>
<tr><td>Klasa z adnotacją <code>@SideEffectTool</code></td><td>W <code>Workflow.sideEffect()</code></td><td>Tanie, niedeterministyczne operacje: bieżący czas, UUID</td></tr>
<tr><td>Zwykły obiekt z metodami <code>@Tool</code></td><td>W wątku workflow</td><td>Logika deterministyczna i czekanie: sygnały, timery, child workflow</td></tr>
</tbody>
</table>
<ol>
<li><strong>Wyłącz ponawianie w SDK dostawcy modelu.</strong> Aktywność modelu jest już ponawiana przez Temporala, a klient dostawcy często ma własne ponawianie. Bez wyłączenia jednego z nich jeden błąd może zamienić się w kilkanaście wywołań:</li>
</ol>
""" + code('properties', C['RETRIES']) + r"""
<ol start="2">
<li><strong>Narzędzia z efektami muszą być idempotentne.</strong> Model może poprosić o to samo narzędzie dwa razy, a aktywność może zostać ponowiona. Zwrot pieniędzy powinien mieć klucz idempotencji, na przykład z identyfikatora workflow i numeru zamówienia, jak w module 6.</li>
<li><strong>Pilnuj rozmiaru historii.</strong> Długie rozmowy kończ continue-as-new z podsumowaniem rozmowy jako argumentem nowego uruchomienia, a duże dokumenty przekazuj przez adres URL, nie w treści. Integracja domyślnie ogranicza osadzone multimedia do 1 MiB.</li>
<li><strong>Zmiana promptu nie łamie odtwarzania.</strong> Prompt jest argumentem aktywności, a argumentów SDK nie porównuje przy odtwarzaniu, co sprawdziliśmy w module 5. Zmiana kolejności kroków, na przykład dodanie obowiązkowego narzędzia przed pierwszym wywołaniem modelu, wymaga już wersjonowania z modułu 11.</li>
<li><strong>Strumieniowanie odpowiedzi wymaga innego podejścia.</strong> Integracja ze Spring AI w tej wersji nie obsługuje strumieniowania. Aktywność zwraca całą odpowiedź naraz, a do pokazywania tokenów na żywo potrzebny jest osobny kanał, na przykład przez heartbeat albo zewnętrzną kolejkę.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Agent to workflow, nie wyjątek od zasad</b></div><p>Wszystko, czego nauczyłeś się o workflow, obowiązuje agentów: determinizm, limity historii, wersjonowanie, testy z mockami aktywności. Test agenta z modułu 12 wygląda tak samo, tylko mock zastępuje aktywność modelu i zwraca zaplanowaną sekwencję odpowiedzi, co pozwala sprawdzić zachowanie agenta bez płacenia za tokeny.</p></aside>
"""),
],
quiz=[
("Czym w Temporalu jest wywołanie modelu językowego?", ["Kodem workflow", "Aktywnością", "Sygnałem", "Timerem"], 1, "W integracji ze Spring AI to aktywność CallChatModel."),
("Jak nazywa się artefakt integracji Temporala ze Spring AI i jaki ma status?", ["temporal-spring-ai, GA", "io.temporal:spring-ai, wersja zapoznawcza", "spring-ai-temporal, beta", "Nie istnieje"], 1, "Wersja 0.1.1 z października 2026."),
("Gdzie wykonuje się narzędzie będące zwykłym obiektem bez interfejsu aktywności?", ["Na osobnym workerze", "W wątku workflow, więc może czekać na sygnał", "W modelu", "W serwerze"], 1, "Tak działa askManager z Workflow.await."),
("Dlaczego wejście kolejnych wywołań modelu rosło (1759, 2092, 2412, 2733 B)?", ["Błąd integracji", "Każde wywołanie dostaje całą dotychczasową rozmowę", "Szyfrowanie", "Kompresja"], 1, "Model nie ma pamięci."),
("Co się stało po restarcie workera w trakcie czekania na kierownika?", ["Agent zaczął od nowa", "Wcześniejsze wywołania modelu i narzędzia nie zostały powtórzone, wyniki wzięto z historii", "Rozmowa przepadła", "Workflow zakończył się błędem"], 1, "Awaria nie kosztuje ponownie tokenów."),
("Dlaczego nie wywoływać klienta HTTP modelu bezpośrednio w workflow?", ["Bo jest wolny", "Bo przy odtwarzaniu odpowiedź byłaby inna i powstałby błąd niedeterminizmu", "Bo Spring na to nie pozwala", "Bo model wymaga aktywności lokalnej"], 1, "Wynik aktywności jest zapisany i stały."),
("Po co ustawiać spring.ai.openai.chat.max-retries=0?", ["Żeby wyłączyć model", "Żeby nie ponawiać podwójnie: przez Temporala i przez SDK dostawcy", "Żeby przyspieszyć start", "Żeby szyfrować"], 1, "Ponawiać powinna jedna warstwa."),
],
)
