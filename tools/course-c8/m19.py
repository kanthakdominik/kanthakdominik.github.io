M = dict(
n=19, t="REST API v2 i wyszukiwanie", short="REST API v2", track="Programowanie",
intro="Orchestration Cluster REST API w praktyce: polecenia i wyszukiwania, filtrowanie, sortowanie i stronicowanie, spójność ostateczna, uwierzytelnianie i SDK dla innych języków.",
lessons=[
("Jedno API dla klastra", r"""
<p>Od 8.8 <strong>Orchestration Cluster REST API</strong> w wersji 2 to główny sposób rozmowy z klastrem. Zastąpiło osobne API Operate, Tasklist i Zeebe; stare API v1 Operate i Tasklist usunięto w 8.10. Wszystkie ścieżki zaczynają się od <code>/v2</code>.</p>
<p>Endpointy dzielą się na dwie grupy, które zachowują się inaczej:</p>
<table>
<thead><tr><th></th><th>Polecenia</th><th>Wyszukiwania i odczyty</th></tr></thead>
<tbody>
<tr><td>Przykłady</td><td>utwórz instancję, opublikuj komunikat, zakończ zadanie, rozwiąż incydent</td><td>szukaj instancji, zadań, zmiennych, incydentów</td></tr>
<tr><td>Trafiają do</td><td>silnika (Zeebe)</td><td>secondary storage</td></tr>
<tr><td>Spójność</td><td>natychmiastowa: odpowiedź oznacza przyjęcie polecenia</td><td>ostateczna: dane pojawiają się z opóźnieniem</td></tr>
</tbody>
</table>
<p>Ta różnica tłumaczy większość niespodzianek. Zakończenie zadania i od razu wyszukanie listy zadań może jeszcze pokazać zakończone zadanie. Dobrze zaprojektowany interfejs po wysłaniu polecenia aktualizuje widok lokalnie, zamiast od razu odpytywać.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Jedna baza, natychmiastowe zapytania</b></div><p>REST API C7 czytało z tej samej bazy, do której pisał silnik, więc zapytanie po poleceniu zawsze widziało zmianę. W C8 trzeba zaakceptować krótką chwilę opóźnienia albo korzystać z wyniku polecenia.</p></aside>
"""),
("Wyszukiwanie: filtr, sortowanie, strony", r"""
<p>Wyszukiwania są żądaniami <code>POST</code> z filtrem w treści, bo filtry bywają złożone. Wspólny kształt:</p>
<pre><code class="language-http">POST /v2/process-instances/search
Content-Type: application/json

{
  "filter": {
    "processDefinitionId": "order",
    "state": "ACTIVE",
    "hasIncident": true
  },
  "sort": [ { "field": "startDate", "order": "DESC" } ],
  "page": { "limit": 50 }
}
</code></pre>
<p>Odpowiedź zawiera listę wyników i informacje o stronicowaniu, w tym kursor do pobrania następnej strony. Przy dużych zbiorach używaj kursora zamiast przesunięcia, bo jest stabilny, gdy dane się zmieniają.</p>
<p>Filtry pól często przyjmują nie tylko równość, ale też operatory, na przykład zbiór wartości albo zakres dat. Najczęściej używane wyszukiwania:</p>
<ul>
<li><code>/v2/process-instances/search</code>, <code>/v2/user-tasks/search</code>,</li>
<li><code>/v2/incidents/search</code>, <code>/v2/variables/search</code>,</li>
<li><code>/v2/jobs/search</code> i statystyki jobów do monitorowania workerów.</li>
</ul>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Pobieraj tylko to, co pokażesz</b></div><p>Wyszukiwania zwracają dane z secondary storage, które też trzeba utrzymać. Interfejs, który co sekundę pobiera tysiąc instancji, żeby pokazać dziesięć, obciąża magazyn bez potrzeby. Używaj limitów i odświeżaj rozsądnie.</p></aside>
"""),
("Polecenia, których używa się najczęściej", r"""
<table>
<thead><tr><th>Cel</th><th>Endpoint</th></tr></thead>
<tbody>
<tr><td>Wdrożenie</td><td><code>POST /v2/deployments</code></td></tr>
<tr><td>Start instancji</td><td><code>POST /v2/process-instances</code></td></tr>
<tr><td>Anulowanie</td><td><code>POST /v2/process-instances/{key}/cancellation</code></td></tr>
<tr><td>Komunikat</td><td><code>POST /v2/messages/publication</code> albo <code>/correlation</code></td></tr>
<tr><td>Sygnał</td><td><code>POST /v2/signals/broadcast</code></td></tr>
<tr><td>Zmienne</td><td><code>PUT /v2/element-instances/{key}/variables</code></td></tr>
<tr><td>Incydent</td><td><code>POST /v2/incidents/{key}/resolution</code></td></tr>
<tr><td>Zadanie użytkownika</td><td><code>POST /v2/user-tasks/{key}/assignment</code>, <code>/completion</code></td></tr>
<tr><td>Decyzja</td><td><code>POST /v2/decision-definitions/evaluation</code></td></tr>
<tr><td>Joby (bez biblioteki)</td><td><code>POST /v2/jobs/activation</code>, <code>/v2/jobs/{key}/completion</code>, <code>/failure</code>, <code>/error</code></td></tr>
</tbody>
</table>
<p>Klucze w ścieżkach (<code>{key}</code>) to długie liczby. W JSON-ie API zwraca je jako napisy, żeby nie straciły precyzji w JavaScripcie, który nie przechowuje dokładnie liczb tej wielkości.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Klucz jako liczba w JavaScripcie</b></div><p>Zamiana klucza na typ <code>number</code> w przeglądarce potrafi go zaokrąglić, a zaokrąglony klucz wskazuje nieistniejącą instancję. Traktuj klucze jak identyfikatory tekstowe.</p></aside>
"""),
("Uwierzytelnianie i SDK", r"""
<p>Sposób uwierzytelniania zależy od instalacji:</p>
<table>
<thead><tr><th>Instalacja</th><th>Uwierzytelnianie</th></tr></thead>
<tbody>
<tr><td>Camunda 8 Run lokalnie</td><td>brak albo basic, zależnie od konfiguracji</td></tr>
<tr><td>Self-Managed produkcyjnie</td><td>OIDC: token od dostawcy tożsamości (np. Keycloak, Entra ID) dla klienta aplikacji</td></tr>
<tr><td>SaaS</td><td>poświadczenia klienta API utworzone dla klastra, wymieniane na token</td></tr>
</tbody>
</table>
<p>Aplikacja dostaje token OAuth i przekazuje go w nagłówku <code>Authorization: Bearer</code>. Biblioteki Camundy pobierają i odświeżają token same, gdy dostaną identyfikator klienta, sekret i adres dostawcy.</p>
<p>Poza Javą Camunda 8.10 ma oficjalne SDK dla <strong>TypeScriptu, Pythona i C#</strong>, a Go i Rust są w technical preview. Dla innych języków REST API wystarcza w zupełności: jest opisane specyfikacją OpenAPI, z której można wygenerować klienta.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Worker w dowolnym języku</b></div><p>Job worker to w gruncie rzeczy pętla: aktywuj joby, wykonaj pracę, zakończ albo zgłoś niepowodzenie. Przez REST API da się go napisać w każdym języku, choć biblioteka oszczędza obsługi ponowień, tokenów i równoległości.</p></aside>
"""),
],
quiz=[
("Dokąd trafiają wyszukiwania REST API v2?", ["Do Zeebe", "Do secondary storage", "Do Optimize", "Do Hub"], 1, "Wyszukiwania czytają z secondary storage, więc są ostatecznie spójne."),
("Dlaczego wyszukiwania są żądaniami POST?", ["Bo zmieniają dane", "Bo filtr w treści może być złożony", "Bo GET jest wyłączony", "Bo wymaga tego OAuth"], 1, "Filtr, sortowanie i stronicowanie są w treści żądania."),
("Jak bezpiecznie przechowywać klucze instancji w JavaScripcie?", ["Jako number", "Jako napis", "Jako float", "Nie przechowywać"], 1, "Duże liczby tracą precyzję w typie number."),
("Co stało się z API v1 Operate i Tasklist w 8.10?", ["Nadal jest domyślne", "Zostało usunięte", "Jest tylko w SaaS", "Zostało przemianowane na v3"], 1, "W 8.10 usunięto stare API v1."),
("Które SDK są oficjalnie wspierane w 8.10 poza Javą?", ["Go i Rust", "TypeScript, Python i C#", "Tylko TypeScript", "PHP i Ruby"], 1, "Go i Rust są w technical preview."),
("Co zrobić w UI po zakończeniu zadania, by nie pokazać go jeszcze na liście?", ["Od razu odpytać wyszukiwanie", "Zaktualizować widok lokalnie na podstawie wyniku polecenia", "Odświeżyć stronę", "Wyłączyć secondary storage"], 1, "Wynik polecenia jest natychmiastowy, wyszukiwanie dogania po chwili."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm19_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
