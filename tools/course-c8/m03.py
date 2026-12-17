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
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Pamięć</b></div><p>Zestaw z Elasticsearchem, Optimize i Keycloakiem potrzebuje kilku gigabajtów pamięci. Jeśli kontenery restartują się bez wyraźnego powodu, najpierw sprawdź limit pamięci Dockera.</p></aside>
"""),
("Desktop Modeler i Camunda Hub", r"""
<p>Modele tworzy się w jednym z dwóch narzędzi. <strong>Desktop Modeler</strong> to darmowa, otwarta aplikacja na Windows, macOS i Linux. Edytuje pliki BPMN, DMN i formularze, które leżą w repozytorium razem z kodem, sprawdza je regułami lintera i potrafi wdrożyć model bezpośrednio do klastra. <strong>Camunda Hub</strong> to środowisko w przeglądarce: modelowanie, komentarze, wersje, tryb testowy i wdrażanie, wygodne zwłaszcza dla zespołów, w których modelują też osoby nietechniczne.</p>
<p>Przy nowym diagramie w Desktop Modelerze wybierasz platformę docelową, Camunda 8, i wersję. To ważne: modeler pokazuje wtedy tylko te właściwości, które dana wersja silnika obsługuje, a linter zgłasza elementy, których silnik nie wykona.</p>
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
<p>To samo przez REST API:</p>
<pre><code class="language-http">POST http://localhost:8080/v2/deployments
Content-Type: multipart/form-data
resources=@order.bpmn

POST http://localhost:8080/v2/process-instances
Content-Type: application/json

{ "processDefinitionId": "order", "variables": { "orderId": "A-1001" } }
</code></pre>
<p>Otwórz teraz Operate pod adresem klastra. Instancja jest widoczna i stoi na zadaniu „Zarezerwuj towar”. Nic się nie dzieje, bo nikt nie obsługuje jobów typu <code>reserve-stock</code>. To jest najważniejsza obserwacja tego modułu: <strong>silnik nie wykonuje kodu</strong>. Job czeka, aż zgłosi się worker, i może czekać dowolnie długo.</p>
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

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm03_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
