M = dict(
n=21, t="Identity, autoryzacje i multi-tenancy", short="Identity i tenanty", track="Operacje i jakość",
intro="Kto loguje się do Camundy 8 i skąd silnik wie, co mu wolno: dwie warstwy tożsamości, OIDC, autoryzacje na zasobach, klienci maszynowi, tenanty logiczne i fizyczne oraz sekrety konektorów.",
lessons=[
("Dwie warstwy tożsamości", r"""
<p>W Camundzie 8 tożsamość jest podzielona na dwie części, i to jest pierwsza rzecz, która myli osoby przychodzące z C7. Klaster orkiestracji (Zeebe, Operate, Tasklist i API v2 w jednej aplikacji) ma własne zarządzanie tożsamością i autoryzacjami, wbudowane w ten klaster. Komponenty zarządcze, czyli Web Modeler, Console i Optimize, korzystają z osobnej aplikacji Management Identity, która zwykle stoi na Keycloaku albo na zewnętrznym dostawcy OIDC.</p>
<table>
<thead><tr><th>Warstwa</th><th>Czego dotyczy</th><th>Gdzie się nią zarządza</th></tr></thead>
<tbody>
<tr><td>Tożsamość klastra orkiestracji</td><td>użytkownicy, grupy, role, klienci maszynowi i autoryzacje na procesach, zadaniach, decyzjach</td><td>w interfejsie administracyjnym klastra i przez API v2</td></tr>
<tr><td>Management Identity</td><td>dostęp do Web Modelera, Console i Optimize</td><td>w osobnej aplikacji, z Keycloakiem albo zewnętrznym OIDC</td></tr>
</tbody>
</table>
<p>W praktyce oznacza to, że uprawnienia do uruchamiania procesów i wykonywania zadań definiuje się blisko silnika, a nie w zewnętrznej aplikacji. Ma to sens: decyzja „czy ten użytkownik może zakończyć to zadanie” zapada w tym samym miejscu, w którym zadanie żyje, więc nie ma opóźnienia ani rozjazdu między dwoma systemami.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Jedna baza, jedna usługa</b></div><p>W C7 użytkownicy, grupy i autoryzacje leżały w tej samej bazie co procesy, a <code>IdentityService</code> i <code>AuthorizationService</code> były częścią silnika. Integrację z LDAP robiło się pluginem. W C8 rolę LDAP przejmuje zwykle dostawca OIDC, a autoryzacje żyją w klastrze.</p></aside>
"""),
("Uwierzytelnianie: basic i OIDC", r"""
<p>Klaster orkiestracji obsługuje dwa sposoby logowania. Uwierzytelnianie podstawowe (login i hasło trzymane w klastrze) wystarcza lokalnie i na prostych środowiskach testowych. Na środowiskach współdzielonych i produkcyjnych używa się OIDC: klaster ufa tokenom wydanym przez zewnętrznego dostawcę tożsamości, na przykład Keycloak, Microsoft Entra ID czy Okta.</p>
<p>Przy OIDC trzeba zdecydować, jak informacje z tokena zamieniają się na uprawnienia w klastrze. Służą do tego reguły mapowania: reguła mówi na przykład „jeśli w tokenie jest grupa <code>claims-team</code>, przypisz rolę <code>claims-handler</code>”. Dzięki temu nie zakłada się kont ręcznie, a odejście pracownika z firmy (usunięcie go u dostawcy tożsamości) od razu odcina mu dostęp.</p>
<p>Aplikacje, które łączą się z klastrem (workery, serwisy wywołujące API), logują się jako klienci maszynowi przez przepływ client credentials. Starter Spring Boot potrzebuje wtedy adresu wydawcy tokenów, identyfikatora klienta i sekretu:</p>
<pre><code class="language-yaml">camunda:
  client:
    mode: self-managed
    auth:
      method: oidc
      client-id: order-workers
      client-secret: ${ORDER_WORKERS_SECRET}
      token-url: https://login.example.com/realms/camunda/protocol/openid-connect/token
</code></pre>
<p>Nazwy właściwości warto sprawdzić w dokumentacji startera dla swojej wersji, bo zmieniały się między wydaniami. Zasada się nie zmienia: sekret klienta pochodzi ze zmiennej środowiskowej albo menedżera sekretów, nigdy z repozytorium.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Jeden klient na aplikację</b></div><p>Nie dawaj wszystkim aplikacjom jednego klienta z pełnymi uprawnieniami. Osobny klient na każdą aplikację pozwala nadać mu tylko potrzebne uprawnienia i w logach od razu widać, kto co zrobił.</p></aside>
"""),
("Autoryzacje na zasobach", r"""
<p>Gdy autoryzacje są włączone, każda operacja w klastrze jest sprawdzana: czy ten użytkownik albo klient ma uprawnienie do tej czynności na tym zasobie. Autoryzacja składa się z trzech części: komu ją nadajemy (użytkownik, grupa, rola, klient albo reguła mapowania), na jakim zasobie (na przykład definicja procesu o danym identyfikatorze albo wszystkie definicje) i jakie uprawnienia daje (na przykład tworzenie instancji, odczyt instancji, aktualizacja zadań).</p>
<table>
<thead><tr><th>Kto</th><th>Zasób</th><th>Uprawnienie</th><th>Po co</th></tr></thead>
<tbody>
<tr><td>klient <code>shop-backend</code></td><td>definicja procesu <code>order</code></td><td>tworzenie instancji</td><td>sklep może tylko uruchamiać zamówienia</td></tr>
<tr><td>klient <code>order-workers</code></td><td>definicja procesu <code>order</code></td><td>aktualizacja instancji (w tym obsługa zadań)</td><td>workery kończą zadania tego procesu</td></tr>
<tr><td>rola <code>claims-handler</code></td><td>definicja procesu <code>claim</code></td><td>odczyt i aktualizacja zadań użytkownika</td><td>zespół szkód widzi i wykonuje swoje zadania</td></tr>
<tr><td>rola <code>support</code></td><td>wszystkie definicje</td><td>odczyt instancji</td><td>wsparcie widzi stan, ale niczego nie zmienia</td></tr>
</tbody>
</table>
<p>Dokładne nazwy typów zasobów i uprawnień są w dokumentacji autoryzacji dla twojej wersji. Ważniejszy jest sposób myślenia: projektuj role według pracy, którą ludzie wykonują, a nie według narzędzi, i zaczynaj od najmniejszego zestawu uprawnień.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Włączone autoryzacje zmieniają wyniki wyszukiwania</b></div><p>Po włączeniu autoryzacji wyszukiwanie przez API zwraca tylko to, co pytający może zobaczyć. Pusta lista nie zawsze znaczy „brak danych”, może znaczyć „brak uprawnień”. To częsta przyczyna zdziwienia przy pierwszym wdrożeniu na środowisko z OIDC.</p></aside>
"""),
("Multi-tenancy logiczna", r"""
<p>Multi-tenancy pozwala w jednym klastrze trzymać procesy i dane kilku odbiorców (działów, klientów, marek) tak, żeby się nie widzieli. Najczęściej spotykana jest wersja logiczna: każdy zasób ma identyfikator tenanta, a użytkownicy i klienci są przypisani do tenantów, do których mają dostęp.</p>
<p>Tenant pojawia się w trzech miejscach. Przy wdrożeniu modelu wskazujesz, do którego tenanta trafia definicja. Przy starcie instancji, publikacji wiadomości czy ewaluacji decyzji podajesz tenanta. Worker deklaruje, z jakich tenantów chce pobierać zadania:</p>
<pre><code class="language-java">client.newCreateInstanceCommand()
    .bpmnProcessId("order")
    .latestVersion()
    .tenantId("brand-north")
    .variables(Map.of("orderId", "A-17"))
    .send().join();
</code></pre>
<pre><code class="language-yaml">camunda:
  client:
    worker:
      defaults:
        tenant-ids: [brand-north, brand-south]
</code></pre>
<p>Wiadomość opublikowana w jednym tenancie nie skoreluje się z instancją w innym, a worker bez przypisania do tenanta nie zobaczy jego zadań. To bezpieczne domyślne zachowanie, ale też źródło błędów „wiadomość zginęła”, gdy ktoś zapomni podać tenanta.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Tenant jako parametr, nie stała</b></div><p>W projekcie dla grupy kilku spółek tenant był wpisany na sztywno w konfiguracji workerów. Przy dodaniu nowej spółki trzeba było wydać wszystkie aplikacje. Po zmianie lista tenantów pochodziła z konfiguracji środowiska i nowa spółka wymagała tylko zmiany konfiguracji i autoryzacji.</p></aside>
"""),
("Tenanty fizyczne i wybór modelu izolacji", r"""
<p>Tenant logiczny dzieli dane, ale wszyscy dzielą te same brokery, partycje i zasoby. Jeden hałaśliwy tenant może więc spowolnić pozostałych. Gdy wymagania są mocniejsze, na przykład regulacje nakazują pełne oddzielenie danych albo klienci mają różne wymagania co do dostępności, potrzebna jest izolacja fizyczna: osobne silniki dla różnych tenantów. W wersji 8.10 Camunda rozwinęła ten model, a szczegóły warto sprawdzić w dokumentacji tej wersji, bo to obszar, który zmienia się szybko.</p>
<table>
<thead><tr><th>Pytanie</th><th>Raczej logicznie</th><th>Raczej fizycznie</th></tr></thead>
<tbody>
<tr><td>Czy wystarczy, że tenanci nie widzą swoich danych?</td><td>tak</td><td>nie, wymagane jest oddzielenie infrastruktury</td></tr>
<tr><td>Czy obciążenie tenantów jest podobne?</td><td>tak</td><td>nie, jeden może zagłodzić innych</td></tr>
<tr><td>Ilu jest tenantów?</td><td>wielu, często dochodzą nowi</td><td>kilku, rzadko się zmieniają</td></tr>
<tr><td>Czy upgrade'y mogą być wspólne?</td><td>tak</td><td>nie, różne okna serwisowe</td></tr>
</tbody>
</table>
<p>Jest też trzecia, najprostsza opcja: osobny klaster na każdego klienta. Kosztuje najwięcej, ale daje pełną niezależność i jest łatwa do wyjaśnienia audytorowi.</p>
"""),
("Sekrety konektorów", r"""
<p>Konektory potrzebują haseł, kluczy API i tokenów. W modelu nigdy nie wpisuje się ich wprost, tylko odwołuje do sekretu: w polu konektora pojawia się <code>{{secrets.CRM_API_KEY}}</code>, a od 8.10 także zapis <code>camunda.secrets.CRM_API_KEY</code> w wyrażeniach. Wartość podstawia runtime konektorów w momencie wykonania, więc nie trafia do modelu, do zmiennych procesu ani do Operate.</p>
<p>Skąd runtime bierze wartość, zależy od środowiska. W SaaS sekrety dodaje się w konsoli klastra. W Self-Managed domyślnie są to zmienne środowiskowe runtime'u konektorów, a 8.10 dodało integrację z AWS Secrets Manager i GCP Secret Manager. Dla HashiCorp Vault i Azure Key Vault trzeba na razie własnego rozwiązania, na przykład synchronizacji do zmiennych środowiskowych.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Sekret w zmiennej procesu przestaje być sekretem</b></div><p>Jeśli worker albo mapowanie wyjścia zapisze token do zmiennej procesu, token trafi do logu zdarzeń, eksportera i Operate. Wyniki konektorów filtruj mapowaniem wyjścia, a dane uwierzytelniające trzymaj wyłącznie w sekretach.</p></aside>
"""),
],
quiz=[
("Gdzie w C8 definiuje się uprawnienia do uruchamiania procesów i wykonywania zadań?", ["W Web Modelerze", "W klastrze orkiestracji", "W Optimize", "W pliku BPMN"], 1, "Autoryzacje na procesach i zadaniach są częścią klastra orkiestracji."),
("Do czego służy Management Identity?", ["Do autoryzacji jobów", "Do dostępu do Web Modelera, Console i Optimize", "Do szyfrowania zmiennych", "Do korelacji wiadomości"], 1, "To osobna aplikacja dla komponentów zarządczych."),
("Jak workery logują się do klastra z OIDC?", ["Loginem i hasłem użytkownika", "Jako klienci maszynowi przez client credentials", "Bez uwierzytelniania", "Certyfikatem w modelu BPMN"], 1, "Aplikacje używają przepływu client credentials."),
("Wyszukiwanie przez API zwraca pustą listę po włączeniu autoryzacji. Co sprawdzić najpierw?", ["Czy klaster działa", "Czy pytający ma uprawnienie odczytu tych zasobów", "Czy model ma DI", "Wersję Javy"], 1, "Wyniki są filtrowane według uprawnień."),
("Wiadomość opublikowana bez tenanta nie korelowała się z instancją tenanta brand-north. Dlaczego?", ["Błąd silnika", "Korelacja działa w obrębie tenanta", "Wiadomości nie obsługują tenantów", "Za długi TTL"], 1, "Wiadomość musi trafić do tego samego tenanta co instancja."),
("Kiedy rozważyć izolację fizyczną zamiast logicznej?", ["Zawsze", "Gdy wymagane jest oddzielenie infrastruktury albo obciążenia tenantów bardzo się różnią", "Gdy tenantów jest bardzo wielu", "Nigdy"], 1, "Tenant logiczny dzieli zasoby; fizyczny je oddziela."),
("Jak bezpiecznie użyć klucza API w konektorze?", ["Wpisać go w model", "Odwołać się do sekretu", "Przekazać jako zmienną procesu", "Zapisać w opisie zadania"], 1, "Sekret podstawia runtime konektorów, poza modelem i zmiennymi."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm21_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
