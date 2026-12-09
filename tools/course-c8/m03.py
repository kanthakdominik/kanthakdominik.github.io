M = dict(
n=3, t="Środowisko lokalne i pierwszy proces", short="Środowisko lokalne", track="Fundamenty",
intro="Jak uruchomić Camundę 8 na własnym komputerze, czym różnią się Camunda 8 Run i Docker Compose, jak zainstalować Desktop Modeler i jak wdrożyć oraz uruchomić pierwszy proces.",
lessons=[
("Camunda 8 Run", r"""
<p><strong>Camunda 8 Run</strong> to najprostszy sposób na lokalny klaster. Jest to paczka do pobrania, która uruchamia Orchestration Cluster i środowisko konektorów jednym poleceniem, bez Kubernetesa i bez Dockera. Od wersji 8.10 zawiera własne środowisko Javy, więc nie trzeba nawet mieć zainstalowanej Javy w odpowiedniej wersji.</p>
<p>Po rozpakowaniu i uruchomieniu skryptu startowego klaster nasłuchuje na dwóch portach:</p>
<table>
<thead><tr><th>Port</th><th>Do czego</th></tr></thead>
<tbody>
<tr><td><code>8080</code></td><td>REST API oraz aplikacje webowe: Operate, Tasklist i Admin</td></tr>
<tr><td><code>26500</code></td><td>gRPC, używane przez klientów, które z niego korzystają</td></tr>
</tbody>
</table>
<figure class="vis term"><div class="vis-h"><i></i><i></i><i></i><b>terminal · c8run</b></div>
<pre class="t"><span class="pr">$</span> cd c8run
<span class="pr">$</span> ./start.sh                         <span class="cm"># albo: ./c8run start</span>
<span class="cm">… uruchamianie Orchestration Cluster i konektorów …</span>
<span class="ok">Operate otwiera się w przeglądarce:</span> <span class="hl">http://localhost:8080/operate</span>

<span class="pr">$</span> curl -s localhost:8080/v2/topology
<span class="cm">{ "brokers": [ … ], "clusterSize": 1, "partitionsCount": 1,
  "replicationFactor": 1, "gatewayVersion": "8.10.x" }</span>

<span class="pr">$</span> ./shutdown.sh                      <span class="cm"># zatrzymanie w porządku</span></pre>
<figcaption>Start, sprawdzenie i zatrzymanie lokalnego klastra na Linuksie i macOS. Odpowiedź topologii jest skrócona; jeden broker i jedna partycja to typowy układ Camunda 8 Run.</figcaption></figure>
<p>Camunda 8 Run jest przeznaczona do programowania i nauki. Nie ma replikacji ani zabezpieczeń produkcyjnych i nie zawiera wszystkich komponentów, na przykład Optimize. Do tego kursu w zupełności wystarczy.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Zatrzymuj klaster skryptem, a nie zamykając okno</b></div><p>Paczka ma skrypt zatrzymujący, który kończy wszystkie procesy w porządku. Zabicie okna terminala potrafi zostawić proces w tle, który potem blokuje port 8080 przy następnym starcie.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Odpowiednik Camunda Run</b></div><p>W C7 podobną rolę pełniła dystrybucja Camunda 7 Run. Różnica polega na tym, że tam aplikacja zwykle osadzała silnik w sobie, a Run był jedną z opcji. W C8 silnik zawsze działa osobno, więc lokalny klaster jest potrzebny w każdym projekcie.</p></aside>
"""),
("Docker Compose dla pełniejszego zestawu", r"""
<p>Gdy potrzebujesz komponentów, których nie ma w Camunda 8 Run, na przykład Optimize, Elasticsearcha jako secondary storage albo Keycloaka do ćwiczenia logowania przez OIDC, sięgnij po oficjalne pliki <strong>Docker Compose</strong> publikowane przez Camundę dla każdej wersji. Zawierają gotowe zestawy usług i ich konfigurację.</p>
<table>
<thead><tr><th>Potrzeba</th><th>Lepszy wybór</th></tr></thead>
<tbody>
<tr><td>Programowanie workerów i modeli</td><td>Camunda 8 Run</td></tr>
<tr><td>Testy automatyczne</td><td>Camunda Process Test z Testcontainers (moduł 20)</td></tr>
<tr><td>Ćwiczenie Optimize, Identity i OIDC</td><td>Docker Compose</td></tr>
<tr><td>Odtworzenie topologii produkcyjnej</td><td>Kubernetes z chartem Helm, choćby lokalnie</td></tr>
</tbody>
</table>
<p>Pamiętaj, że od 8.10 nie ma już osobnych obrazów <code>camunda/zeebe</code>, <code>camunda/operate</code> ani <code>camunda/tasklist</code>. Rdzeń to jeden obraz <code>camunda/camunda</code>. Jeśli znajdziesz w sieci plik Compose z osobnymi obrazami, dotyczy starszej wersji.</p>
<figure class="vis dock"><div class="vis-h"><i></i><i></i><i></i><b>Kontenery · camunda (docker compose)</b></div>
<table><thead><tr><th>Kontener</th><th>Obraz</th><th>Porty</th><th>Stan</th></tr></thead><tbody>
<tr><td>orchestration</td><td><code>camunda/camunda:8.10</code></td><td>8080, 26500</td><td><span class="st">działa</span></td></tr>
<tr><td>connectors</td><td><code>camunda/connectors-bundle</code></td><td>8085</td><td><span class="st">działa</span></td></tr>
<tr><td>elasticsearch</td><td><code>elasticsearch</code></td><td>9200</td><td><span class="st">działa</span></td></tr>
<tr><td>optimize</td><td><code>camunda/optimize</code></td><td>8083</td><td><span class="st">działa</span></td></tr>
<tr><td>keycloak</td><td><code>keycloak</code></td><td>18080</td><td><span class="st off">uruchamia się</span></td></tr>
</tbody></table>
<figcaption>Tak wygląda pełniejszy zestaw w Docker Desktop albo po <code>docker compose ps</code>. Widok jest uproszczony: dokładne nazwy, porty i skład usług zależą od pliku Compose dla danej wersji. Rdzeń to jeden kontener z obrazem <code>camunda/camunda</code>.</figcaption></figure>
<figure class="vis term"><div class="vis-h"><i></i><i></i><i></i><b>terminal · docker</b></div>
<pre class="t"><span class="pr">$</span> docker compose -f docker-compose-full.yaml up -d
<span class="pr">$</span> docker compose ps                  <span class="cm"># stan usług</span>
<span class="pr">$</span> docker compose logs -f orchestration   <span class="cm"># logi rdzenia</span>
<span class="pr">$</span> docker stats --no-stream          <span class="cm"># zużycie pamięci przez kontenery</span>
<span class="pr">$</span> docker compose down               <span class="cm"># zatrzymanie, dane w wolumenach zostają</span></pre></figure>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Pamięć</b></div><p>Zestaw z Elasticsearchem, Optimize i Keycloakiem potrzebuje kilku gigabajtów pamięci. Jeśli kontenery restartują się bez wyraźnego powodu, najpierw sprawdź limit pamięci Dockera.</p></aside>
"""),
("Desktop Modeler i Camunda Hub", r"""
<p>Modele tworzy się w jednym z dwóch narzędzi. <strong>Desktop Modeler</strong> to darmowa, otwarta aplikacja na Windows, macOS i Linux. Edytuje pliki BPMN, DMN i formularze, które leżą w repozytorium razem z kodem, sprawdza je regułami lintera i potrafi wdrożyć model bezpośrednio do klastra. <strong>Camunda Hub</strong> to środowisko w przeglądarce: modelowanie, komentarze, wersje, tryb testowy i wdrażanie, wygodne zwłaszcza dla zespołów, w których modelują też osoby nietechniczne.</p>
<p>Przy nowym diagramie w Desktop Modelerze wybierasz platformę docelową, Camunda 8, i wersję. To ważne: modeler pokazuje wtedy tylko te właściwości, które dana wersja silnika obsługuje, a linter zgłasza elementy, których silnik nie wykona.</p>
<figure class="vis diag"><svg viewBox="0 0 720 210" role="img" aria-label="Dwie drogi modelu do klastra">
<defs><marker id="m3a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="currentColor" style="color:var(--mute)"/></marker></defs>
<rect class="bx" x="10" y="20" width="170" height="56" rx="8"/><text x="95" y="45" text-anchor="middle" font-weight="600">Desktop Modeler</text><text class="mu" x="95" y="63" text-anchor="middle">pliki .bpmn .dmn .form</text>
<rect class="bx" x="255" y="20" width="200" height="56" rx="8"/><text x="355" y="45" text-anchor="middle" font-weight="600">Repozytorium git</text><text class="mu" x="355" y="63" text-anchor="middle">model + worker w jednym PR</text>
<rect class="bx" x="10" y="134" width="170" height="56" rx="8"/><text x="95" y="159" text-anchor="middle" font-weight="600">Camunda Hub</text><text class="mu" x="95" y="177" text-anchor="middle">przeglądarka, zespół</text>
<rect class="bx2" x="530" y="77" width="180" height="56" rx="8"/><text x="620" y="102" text-anchor="middle" font-weight="600">Klaster</text><text class="mu" x="620" y="120" text-anchor="middle">localhost:8080</text>
<path class="ln" d="M180 48H253" marker-end="url(#m3a)"/><text class="mu" x="217" y="40" text-anchor="middle">commit</text>
<path class="ln" d="M455 48H490V92H528" marker-end="url(#m3a)"/><text class="mu" x="490" y="40" text-anchor="middle">CI/CD</text>
<path class="ln" d="M95 76V100H485" stroke-dasharray="5 4"/><text class="mu" x="300" y="94" text-anchor="middle">Deploy prosto z modelera (lokalnie)</text>
<path class="ln" d="M180 162H485V118H528" marker-end="url(#m3a)"/><text class="mu" x="330" y="156" text-anchor="middle">Deploy z Hub</text>
</svg><figcaption>Lokalnie wygodnie jest wdrażać prosto z modelera. W projekcie model powinien trafiać do klastra tą samą drogą co kod: przez repozytorium i pipeline.</figcaption></figure>
<p>Do wdrożenia z Desktop Modelera na lokalny klaster wystarczy wskazać adres REST API, na przykład <code>http://localhost:8080</code>, i wybrać brak uwierzytelniania albo uwierzytelnianie podstawowe, zależnie od konfiguracji Camunda 8 Run.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Model w repozytorium, nie tylko w narzędziu</b></div><p>Niezależnie od narzędzia trzymaj pliki BPMN w tym samym repozytorium co workery, które je obsługują. Zmiana typu joba w modelu i w kodzie powinna trafiać do przeglądu w jednym pull requeście.</p></aside>
"""),
("Pierwszy proces: model", r"""
<p>Zbudujmy najprostszy wykonywalny proces: przyjęcie zamówienia. Składa się ze zdarzenia startowego, jednego zadania serwisowego i zdarzenia końcowego.</p>
<ol>
<li>Utwórz nowy diagram BPMN dla Camundy 8 i nadaj procesowi id <code>order</code> oraz nazwę „Przyjęcie zamówienia”.</li>
<li>Dodaj zadanie serwisowe „Zarezerwuj towar” i w jego właściwościach ustaw <strong>typ zadania</strong> (job type) na <code>reserve-stock</code>.</li>
<li>Połącz zdarzenie startowe, zadanie i zdarzenie końcowe przepływami sekwencji.</li>
<li>Zapisz plik jako <code>order.bpmn</code>.</li>
</ol>
<figure class="vis"><div class="vis-h"><i></i><i></i><i></i><b>order.bpmn · Desktop Modeler</b></div>
<div class="app" style="grid-template-columns:1fr 250px"><div class="app-main diag"><svg viewBox="0 0 460 150" role="img" aria-label="Proces: start, Zarezerwuj towar, koniec">
<defs><marker id="m4a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="currentColor" style="color:var(--ink)"/></marker></defs>
<circle cx="70" cy="75" r="18" class="bx"/><text class="mu" x="70" y="118" text-anchor="middle">Zamówienie przyjęte</text>
<path d="M88 75H158" class="ln" style="stroke:var(--ink)" marker-end="url(#m4a)"/>
<rect x="160" y="40" width="140" height="70" rx="10" class="bx2" style="stroke-width:2.5"/>
<g transform="translate(172 50)" fill="none" stroke="var(--accink)" stroke-width="1.4"><circle cx="8" cy="8" r="3"/><path d="M8 1v3M8 12v3M1 8h3M12 8h3M3 3l2 2M11 11l2 2M3 13l2-2M11 5l2-2"/></g>
<text x="230" y="82" text-anchor="middle" font-weight="600">Zarezerwuj towar</text>
<path d="M300 75H388" class="ln" style="stroke:var(--ink)" marker-end="url(#m4a)"/>
<circle cx="408" cy="75" r="18" class="bx" style="stroke-width:3.5"/><text class="mu" x="408" y="118" text-anchor="middle">Koniec</text>
<circle cx="292" cy="44" r="11" class="tok"/><text x="292" y="48.5" text-anchor="middle" font-size="12" font-weight="700" style="fill:#fff">1</text>
</svg></div>
<div class="app-side" style="border-left:1px solid var(--line);border-right:0"><b>Właściwości</b>
<div><span class="mark">1</span>Task definition</div>
<div class="kv" style="padding:4px 8px"><span>Type</span><code>reserve-stock</code><span>Retries</span><code>3</code></div>
<div><span class="mark">2</span>General</div>
<div class="kv" style="padding:4px 8px"><span>ID</span><code>ReserveStock</code></div></div></div>
<figcaption><span class="mark">1</span>Typ zadania łączy model z workerem, a liczba ponowień mówi, ile razy silnik ponowi job po błędzie technicznym. <span class="mark">2</span>Id elementu przyda się w testach i w Operate.</figcaption></figure>
<p>W XML najważniejszy fragment wygląda tak:</p>
<pre><code class="language-xml">&lt;bpmn:process id="order" name="Przyjęcie zamówienia" isExecutable="true"&gt;
  &lt;bpmn:serviceTask id="ReserveStock" name="Zarezerwuj towar"&gt;
    &lt;bpmn:extensionElements&gt;
      &lt;zeebe:taskDefinition type="reserve-stock" retries="3" /&gt;
    &lt;/bpmn:extensionElements&gt;
  &lt;/bpmn:serviceTask&gt;
&lt;/bpmn:process&gt;
</code></pre>
<p>Typ zadania to umowa między modelem a kodem. Silnik nie wie nic o klasach Javy; wie tylko, że gdy token dotrze do tego zadania, trzeba utworzyć joba typu <code>reserve-stock</code> i poczekać, aż ktoś go wykona.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Zamiast delegateExpression</b></div><p>W C7 to samo zadanie miałoby atrybut <code>camunda:delegateExpression="${reserveStock}"</code> wskazujący bean Springa. W C8 model wskazuje tylko nazwę rodzaju pracy, a to, kto ją wykona, rozstrzyga się w kodzie workera.</p></aside>
"""),
("Pierwszy proces: wdrożenie i uruchomienie", r"""
<p>Model trzeba wdrożyć, a potem uruchomić instancję. Najprościej zrobić to przyciskami w Desktop Modelerze: <em>Deploy</em> wysyła plik do klastra, a <em>Start instance</em> tworzy instancję z opcjonalnymi zmiennymi w JSON, na przykład <code>{"orderId": "A-1001"}</code>.</p>
<p>To samo przez REST API, na przykład z terminala:</p>
<figure class="vis term"><div class="vis-h"><i></i><i></i><i></i><b>terminal · REST API v2</b></div>
<pre class="t"><span class="pr">$</span> curl -s -X POST localhost:8080/v2/deployments -F resources=@order.bpmn
<span class="cm">{ "deployments": [ { "processDefinition": { "processDefinitionId": "order",
    "processDefinitionVersion": 1, "processDefinitionKey": "2251799813685249" } } ] }</span>

<span class="pr">$</span> curl -s -X POST localhost:8080/v2/process-instances \
    -H 'Content-Type: application/json' \
    -d '{"processDefinitionId":"order","variables":{"orderId":"A-1001"}}'
<span class="cm">{ "processDefinitionId": "order", "processInstanceKey": "2251799813685251", … }</span></pre>
<figcaption>Odpowiedzi są skrócone, a klucze będą u Ciebie inne. Zwróć uwagę na parę <code>processDefinitionId</code> i <code>processDefinitionKey</code>, wrócimy do niej za chwilę.</figcaption></figure>
<p>Otwórz teraz Operate pod adresem <code>http://localhost:8080/operate</code>. Instancja jest widoczna i stoi na zadaniu „Zarezerwuj towar”. Nic się nie dzieje, bo nikt nie obsługuje jobów typu <code>reserve-stock</code>. To jest najważniejsza obserwacja tego modułu: <strong>silnik nie wykonuje kodu</strong>. Job czeka, aż zgłosi się worker, i może czekać dowolnie długo.</p>
<figure class="vis"><div class="vis-h"><i></i><i></i><i></i><span class="url">localhost:8080/operate</span></div>
<div class="app"><div class="app-side"><b>Instancje</b><div class="on">order · A-1001 · aktywna</div><div>order · A-1002 · aktywna</div><div>order · A-0999 · anulowana</div></div>
<div class="app-main diag"><svg viewBox="0 0 460 140" role="img" aria-label="Instancja czeka na zadaniu Zarezerwuj towar">
<defs><marker id="m5a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="currentColor" style="color:var(--ink)"/></marker></defs>
<circle cx="50" cy="70" r="18" class="bx" style="stroke:var(--ok)"/>
<path d="M68 70H158" class="ln" style="stroke:var(--ok);stroke-width:2.5" marker-end="url(#m5a)"/>
<rect x="160" y="35" width="140" height="70" rx="10" class="bx2" style="stroke-width:2.5"/><text x="230" y="76" text-anchor="middle" font-weight="600">Zarezerwuj towar</text>
<path d="M300 70H388" class="ln" style="stroke-dasharray:5 4" marker-end="url(#m5a)"/>
<circle cx="408" cy="70" r="18" class="bx" style="stroke-width:3.5"/>
<rect x="212" y="18" width="36" height="22" rx="11" class="tok"/><text x="230" y="33.5" text-anchor="middle" font-size="12.5" font-weight="700" style="fill:#fff">1</text>
<text class="mu" x="230" y="128" text-anchor="middle">job reserve-stock czeka na workera</text>
</svg>
<div class="kv" style="padding:6px 0 0"><span>Zmienne</span><code>orderId = "A-1001"</code><span>Incydenty</span><code>brak</code></div></div></div>
<figcaption>Schematyczny widok Operate: lista instancji po lewej, po prawej diagram z liczbą tokenów na zadaniu. Przebyta ścieżka jest zaznaczona, a dalsza droga jeszcze nie.</figcaption></figure>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>processDefinitionId to id z BPMN</b></div><p>W API Camundy 8 <code>processDefinitionId</code> oznacza id procesu z pliku BPMN, tutaj <code>order</code>, a <code>processDefinitionKey</code> to liczbowy klucz konkretnej wdrożonej wersji. W Camundzie 7 było odwrotnie, co jest częstym źródłem pomyłek.</p></aside>
<p>W module 9 napiszesz workera w Spring Boot, który ten job obsłuży. Na razie warto pobawić się Operate: uruchom kilka instancji z różnymi zmiennymi, zobacz, jak wyglądają na liście i w widoku szczegółów, i anuluj jedną z nich.</p>
"""),
],
quiz=[
("Na którym porcie lokalny klaster Camunda 8 Run udostępnia REST API i aplikacje webowe?", ["26500", "8080", "9600", "5432"], 1, "REST API i aplikacje webowe są na 8080, gRPC na 26500."),
("Co nowego ma Camunda 8 Run w wersji 8.10?", ["Wbudowany Optimize", "Własne środowisko Javy", "Replikację na trzy węzły", "Wbudowany Keycloak"], 1, "Od 8.10 paczka zawiera własną Javę, więc nie trzeba jej instalować osobno."),
("Kiedy lepiej sięgnąć po Docker Compose niż po Camunda 8 Run?", ["Do pisania workerów", "Do ćwiczenia Optimize i logowania przez OIDC", "Do testów jednostkowych", "Nigdy, Compose nie jest wspierany"], 1, "Compose daje pełniejszy zestaw komponentów, takich jak Optimize, Elasticsearch i Keycloak."),
("Czym jest typ zadania (job type) na zadaniu serwisowym?", ["Nazwą klasy Javy do wywołania", "Nazwą rodzaju pracy, która łączy model z workerem", "Identyfikatorem instancji", "Nazwą konektora REST"], 1, "Silnik tworzy joba danego typu, a worker subskrybujący ten typ go wykonuje."),
("Instancja stoi na zadaniu serwisowym i nic się nie dzieje. Najbardziej prawdopodobna przyczyna?", ["Silnik jest przeciążony", "Nie działa worker obsługujący ten typ joba", "Brakuje licencji", "Proces nie został zapisany"], 1, "Silnik nie wykonuje kodu sam; job czeka, aż zgłosi się worker."),
("Co oznacza processDefinitionId w API Camundy 8?", ["Liczbowy klucz wdrożonej wersji", "Id procesu z pliku BPMN", "Identyfikator instancji", "Nazwę pliku"], 1, "W C8 processDefinitionId to id z BPMN, a processDefinitionKey to klucz wdrożonej wersji, odwrotnie niż w C7."),
],
)
