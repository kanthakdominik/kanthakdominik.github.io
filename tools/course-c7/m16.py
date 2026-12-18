M = dict(
n=16, t="Wdrożenie, bezpieczeństwo i monitoring", short="Wdrożenie i DevOps", track="DevOps",
intro="Camunda Run i obrazy Docker, shared engine na Tomcat/WildFly, Kubernetes, zabezpieczenie REST i webappów, logowanie, metryki i health checks.",
lessons=[
("Camunda Run i Docker", r"""
<p><strong>Camunda Run</strong> – oficjalna, gotowa dystrybucja (Spring Boot pod spodem) do uruchomienia silnika bez pisania aplikacji:</p>
<pre><code class="language-text">camunda-bpm-run-7.22.0/
  start.sh / start.bat           ./start.sh --webapps --rest --production
  configuration/
    default.yml                  konfiguracja dev (H2, przykłady)
    production.yml               konfiguracja produkcyjna (używana z --production)
    userlib/                     sterowniki JDBC, pluginy silnika (JAR)
    resources/                   BPMN/DMN/formularze wdrażane przy starcie
    keystore/                    certyfikaty HTTPS
</code></pre>
<pre><code class="language-yaml"># production.yml (fragment)
camunda.bpm:
  run:
    auth: { enabled: true, authentication: basic }    # zabezpieczenie REST
    cors: { enabled: true, allowed-origins: &quot;https://app.acme.com&quot; }
  admin-user: { id: admin, password: ${ADMIN_PASSWORD} }
  authorization: { enabled: true }
spring.datasource:
  url: jdbc:postgresql://db:5432/camunda
  username: camunda
  password: ${DB_PASSWORD}
</code></pre>
<p>Obraz Docker (historycznie; w 2026 roku repozytorium zniknęło z Docker Hub, szczegóły niżej): <strong><code>camunda/camunda-bpm-platform</code></strong> z tagami <code>run-7.x.y</code>, <code>tomcat-7.x.y</code>, <code>wildfly-7.x.y</code> (oraz <code>run-latest</code>). Konfiguracja przez zmienne <code>DB_DRIVER</code>, <code>DB_URL</code>, <code>DB_USERNAME</code>, <code>DB_PASSWORD</code>, <code>WAIT_FOR</code>, lub zamontowany <code>production.yml</code>. Obrazy EE – z prywatnego registry Camundy.</p>
<p>Run nie przyjmuje własnych delegatów Java w zwykły sposób – logika ma być w <strong>external task workerach</strong>, a rozszerzenia silnika jako JAR w <code>userlib</code>.</p>
"""),
("Shared engine: Tomcat i WildFly", r"""
<p>Starsze środowiska: <strong>pre-packaged distribution</strong> (Tomcat lub WildFly z zainstalowanym silnikiem, webappami i REST).</p>
<ul>
<li>Konfiguracja silnika: <code>bpm-platform.xml</code> (Tomcat) lub subsystem w <code>standalone.xml</code> (WildFly) – definicje silników, Job Executora, pluginów.</li>
<li>Datasource przez JNDI (<code>java:jdbc/ProcessEngine</code>).</li>
<li>Aplikacje procesowe jako WAR/EAR z <code>@ProcessApplication</code> (<code>ServletProcessApplication</code>, <code>EjbProcessApplication</code>) i <code>META-INF/processes.xml</code>.</li>
<li>Silnik w bibliotekach współdzielonych serwera → aplikacja <strong>nie</strong> pakuje <code>camunda-engine</code> (scope <code>provided</code>).</li>
</ul>
<p>Typowe bolączki: classloadery (silnik nie widzi klas aplikacji poza kontekstem PA – problem przy deserializacji zmiennych w Cockpicie i w jobach), upgrade silnika = upgrade całego serwera, długie restarty. To jeden z powodów migracji na Spring Boot w latach 2018–2022.</p>
"""),
("Kubernetes i klaster", r"""
<p>C7 dobrze się konteneryzuje, bo węzły są bezstanowe:</p>
<figure data-rep="1" class="vis diag"><svg viewBox="0 0 780 300" role="img"><defs><marker id="fm15" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--mute)"/></marker></defs><path class="ln" d="M300 60V80H155V108" marker-end="url(#fm15)"/><path class="ln" d="M390 60V108" marker-end="url(#fm15)"/><path class="ln" d="M480 60V80H625V108" marker-end="url(#fm15)"/><path class="ln" d="M155 174V256H268" marker-end="url(#fm15)"/><path class="ln" d="M390 174V228" marker-end="url(#fm15)"/><path class="ln" d="M625 174V256H512" marker-end="url(#fm15)"/><rect class="bx" x="220" y="10" width="340" height="50" rx="8"/><text x="390.0" y="29.0" text-anchor="middle" font-weight="600">Ingress</text><text class="mu" x="390.0" y="48.0" text-anchor="middle">sticky sessions dla /camunda</text><rect class="bx3" x="60" y="110" width="190" height="64" rx="8"/><text x="155.0" y="136.0" text-anchor="middle" font-weight="600">Pod A</text><text class="mu" x="155.0" y="155.0" text-anchor="middle">silnik + Job Executor</text><rect class="bx3" x="295" y="110" width="190" height="64" rx="8"/><text x="390.0" y="136.0" text-anchor="middle" font-weight="600">Pod B</text><text class="mu" x="390.0" y="155.0" text-anchor="middle">silnik + Job Executor</text><rect class="bx3" x="530" y="110" width="190" height="64" rx="8"/><text x="625.0" y="136.0" text-anchor="middle" font-weight="600">Pod C</text><text class="mu" x="625.0" y="155.0" text-anchor="middle">silnik + Job Executor</text><rect class="bx2" x="270" y="230" width="240" height="56" rx="8"/><text x="390.0" y="252.0" text-anchor="middle" font-weight="600">PostgreSQL</text><text class="mu" x="390.0" y="271.0" text-anchor="middle">jedyny stan klastra</text></svg><figcaption>Węzły C7 nie wiedzą o sobie nawzajem. Łączy je tylko wspólna baza, więc pod można dodać albo usunąć w każdej chwili; sufitem skalowania jest baza, a nie liczba podów.</figcaption></figure>
<p>Praktyka:</p>
<ul>
<li>Helm: społecznościowy chart <code>camunda-bpm-platform</code> (Camunda Community Hub) lub własny chart aplikacji Spring Boot.</li>
<li><strong>Probes</strong>: starter dostarcza wskaźniki zdrowia Actuatora dla silnika i Job Executora (<code>/actuator/health</code>); dla Run – np. <code>GET /engine-rest/engine</code> jako readiness.</li>
<li><strong>Sticky sessions</strong> dla webappów (sesja HTTP).</li>
<li><strong>Rolling deploy a BPMN</strong>: w trakcie rolling update dwie wersje aplikacji (stara i nowa) pracują na tej samej bazie. Nowa wdraża nową wersję modelu – stare pody mogą dostać joby instancji nowej wersji, do których nie mają beanów (<code>PropertyNotFoundException</code> → retry → incydent). Rozwiązania: zgodność wsteczna kodu, deployment-aware Job Executor, krótkie okno rollout, wdrożenie modelu dopiero po wymianie wszystkich podów.</li>
<li>Skalowanie poziome Job Executora ma granice (baza) – moduł 07.</li>
<li>Oddzielenie ról: pody „web/API” z wyłączonym Job Executorem i pody „worker” z włączonym.</li>
</ul>
"""),
("Bezpieczeństwo", r"""
<p>Lista kontrolna C7 w produkcji:</p>
<table>
<thead>
<tr>
<th>Obszar</th>
<th>Co zrobić</th>
</tr>
</thead>
<tbody>
<tr>
<td>REST API</td>
<td><strong>włączyć uwierzytelnianie</strong> (domyślnie brak!) – Basic (<code>HttpBasicAuthenticationFilter</code>), OAuth2/JWT przez Spring Security lub gateway</td>
</tr>
<tr>
<td>Autoryzacje</td>
<td><code>authorization.enabled: true</code>, minimalne uprawnienia dla grup</td>
</tr>
<tr>
<td>Webappy</td>
<td>CSRF prevention filter (domyślnie włączony), nagłówki bezpieczeństwa (<code>camunda.bpm.webapp.header-security</code>: CSP, HSTS, X-Content-Type-Options), atrybuty cookie sesji (Secure, SameSite)</td>
</tr>
<tr>
<td>Logowanie</td>
<td>limity nieudanych logowań (<code>loginMaxAttempts</code>, opóźnienia), polityka haseł (<code>enablePasswordPolicy</code>)</td>
</tr>
<tr>
<td>Deserializacja</td>
<td><code>javaSerializationFormatEnabled: false</code> (domyślnie)</td>
</tr>
<tr>
<td>Skrypty</td>
<td>ograniczenie języków skryptowych, brak możliwości deployu przez niezaufanych użytkowników</td>
</tr>
<tr>
<td>XML</td>
<td>ochrona przed XXE (<code>enableXxeProcessing=false</code> – domyślnie)</td>
</tr>
<tr>
<td>Admin</td>
<td>silne hasło <code>admin-user</code>, ograniczenie grupy <code>camunda-admin</code></td>
</tr>
<tr>
<td>Sieć</td>
<td>Cockpit/Admin tylko z sieci wewnętrznej / VPN</td>
</tr>
<tr>
<td>Wersje</td>
<td>aktualne patche – po EOL CE brak poprawek bezpieczeństwa dla CE</td>
</tr>
</tbody>
</table>
"""),
("Logowanie i metryki", r"""
<p><strong>Logowanie</strong> – SLF4J; kategorie silnika pozwalają włączać DEBUG punktowo:</p>
<table>
<thead>
<tr>
<th>Logger</th>
<th>Co pokazuje</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>org.camunda.bpm.engine.context</code></td>
<td>wyjątki w komendach (tu lądują błędy delegatów)</td>
</tr>
<tr>
<td><code>org.camunda.bpm.engine.jobexecutor</code></td>
<td>akwizycja i wykonanie jobów</td>
</tr>
<tr>
<td><code>org.camunda.bpm.engine.persistence</code></td>
<td>flush, optimistic locking</td>
</tr>
<tr>
<td><code>org.camunda.bpm.engine.impl.persistence.entity</code></td>
<td><strong>SQL</strong> (na DEBUG)</td>
</tr>
<tr>
<td><code>org.camunda.bpm.engine.bpmn.behavior</code></td>
<td>zachowanie elementów BPMN</td>
</tr>
<tr>
<td><code>org.camunda.bpm.engine.cmd</code></td>
<td>komendy</td>
</tr>
<tr>
<td><code>org.camunda.bpm.engine.rest.exception</code></td>
<td>wyjątki REST</td>
</tr>
</tbody>
</table>
<p>Komunikaty mają kody <code>ENGINE-xxxxx</code> (np. grupy dla job executora, persistence, BPMN behavior) – łatwo je wyszukiwać w ELK.</p>
<p><strong>Kontekst MDC</strong>: silnik może wstawiać do MDC <code>processInstanceId</code>, <code>processDefinitionKey</code>, <code>activityId</code>, <code>businessKey</code>, <code>tenantId</code> itp. (konfiguracja <code>loggingContext*</code>) – dzięki temu logi delegatów da się filtrować po instancji.</p>
<p><strong>Metryki silnika</strong> (<code>ACT_RU_METER_LOG</code>, <code>managementService.createMetricsQuery()</code>): m.in. <code>activity-instance-start</code>, <code>job-successful</code>, <code>job-failed</code>, <code>job-acquisition-attempt</code>, <code>job-acquired-success</code>, <code>executed-decision-elements</code>, <code>root-process-instance-start</code>. Część z nich służy też do rozliczeń licencji EE.</p>
<p><strong>Monitoring w praktyce</strong>: Prometheus/Grafana przez Actuator + własne gauge'e (liczba incydentów, jobów z retries=0, jobów zaległych <code>DUEDATE_ &lt; now</code>, wiek najstarszego joba, instancje per wersja) lub społecznościowe eksportery. Alarmy: rosnąca liczba incydentów, rosnąca kolejka jobów, brak akwizycji (Job Executor stoi), czas history cleanup.</p>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>Instalacja to Helm chart Camundy (Zeebe brokers + gateway, Operate, Tasklist, Optimize, Identity, Connectors, Elasticsearch/OpenSearch lub RDBMS; od 8.8 część komponentów połączona w Orchestration Cluster) albo SaaS. Monitoring: wbudowane metryki Prometheus brokerów (backpressure, latency, partycje), Grafana dashboards od Camundy. Dużo więcej infrastruktury niż w C7 – co jest częstym argumentem zespołów zostających przy C7.</p></aside>
"""),
],
quiz=[
("Gdzie w Camunda Run dodasz sterownik JDBC dla Oracle?", ["Do resources/", "Do configuration/userlib/", "Do start.sh", "Do bazy danych"], 1, "userlib to katalog na dodatkowe JAR-y: sterowniki, pluginy silnika."),
("Podczas rolling update na Kubernetesie stare pody zaczynają tworzyć incydenty „Unknown property used in expression”. Co się dzieje?", ["Nowa wersja modelu (wdrożona przez nowy pod) odwołuje się do beanów, których nie ma w starych podach – a stare pody pobierają jej joby", "Baza nie zaktualizowała schematu", "Webappy nie mają sticky sessions", "Wyczerpała się pula połączeń"], 0, "Węzły współdzielą joby. Mieszane wersje kodu w klastrze wymagają zgodności wstecz lub ograniczenia, kto wykonuje joby nowej wersji."),
("Który logger włączyć na DEBUG, żeby zobaczyć SQL silnika?", ["org.camunda.bpm.engine.cmd", "org.camunda.bpm.engine.impl.persistence.entity", "org.camunda.bpm.webapp", "org.springframework.jdbc"], 1, "Mappery MyBatis encji silnika logują SQL w tej kategorii."),
("Która metryka/wskaźnik najszybciej pokaże, że Job Executor przestał pracować?", ["Liczba wdrożeń", "Rosnąca liczba jobów z DUEDATE_ w przeszłości (zaległych) i brak akwizycji", "Liczba użytkowników", "Rozmiar ACT_RE_PROCDEF"], 1, "Zaległe joby i spadek job-acquired-success to typowy alarm „Job Executor stoi”."),
("Dlaczego Cockpit/Admin często wystawiano tylko w sieci wewnętrznej?", ["Bo nie działa przez HTTPS", "Bo to narzędzia administracyjne z dużymi uprawnieniami (modyfikacja instancji, zmienne, użytkownicy) – mniejsza powierzchnia ataku", "Bo wymaga licencji", "Bo jest wolny"], 1, "Webappy C7 pozwalają na operacje o dużym wpływie. Ograniczenie dostępu sieciowego to standardowa warstwa obrony."),
],
mins=[5, 4, 4, 4, 4],
qmin=3,
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm16_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
M['mins'] = [n + _X['extra'](_X['PL'][i]) for i, n in enumerate(M['mins'])]
