import os, runpy
_C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm16_code.py'))
globals().update({k: v for k, v in _C.items() if not k.startswith('__')})

PL = [
# 1 Run and Docker
f"""
<h3>Gotowej dystrybucji już nie pobierzesz</h3>
<p>Przy budowie tego kursu chciałem uruchomić Camunda Run 7.24.0 w kontenerze, tak jak w kursie C8 uruchamiałem oficjalny obraz. Żadna z trzech dróg nie zadziałała:</p>
{code("text", RUN_OUT)}
<p>Repozytorium obrazu społecznościowego zniknęło z Docker Hub w 2026 roku, co zgłaszało wiele projektów, których testy CI nagle przestały startować; część z nich buduje teraz własny obraz Run i publikuje go w GHCR. Dystrybucji Run nie ma też w Maven Central, a sam silnik i startery Spring Boot nadal tam są. Dla nowego projektu na C7 praktyczna droga to więc aplikacja Spring Boot i własny obraz, a nie Run.</p>
<h3>Własny obraz aplikacji z laboratorium</h3>
{code("dockerfile", DOCKERFILE)}
{code("text", DOCKER_OUT)}
<ol>
<li>Obraz waży 594 MB, z czego 462 MB to bazowy JRE. Sam silnik z aplikacją to 72,6 MB, więc odchudzanie zaczyna się od obrazu bazowego, a nie od zależności.</li>
<li>Aplikacja działa jako użytkownik bez uprawnień (uid 1001). Obraz bazowy domyślnie uruchamia proces jako root.</li>
<li><code>-XX:MaxRAMPercentage=75</code> ustawił stertę na 576 MiB przy limicie kontenera 768 MiB. Zostaje miejsce na metaspace, wątki i bufory; sam proces zajmował po starcie 322 MiB.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Przypnij obraz, który kontrolujesz</b></div><p>Jeśli Twój pipeline albo docker-compose ciągnie <code>camunda/camunda-bpm-platform</code>, pewnego dnia przestanie działać. Zbuduj obraz u siebie, trzymaj go we własnym rejestrze i odwołuj się do niego po wersji.</p></aside>
""",
# 2 shared engine
f"""
<h3>Co przenosi się z serwera aplikacji do jara</h3>
<p>Wszystko, co w Tomcacie albo WildFly konfigurowało się w serwerze, w aplikacji Spring Boot z laboratorium jest w jednym jarze i jednym pliku YAML. To porównanie pomaga zaplanować przeniesienie starej instalacji:</p>
<table><thead><tr><th>Shared engine</th><th>Spring Boot (laboratorium)</th></tr></thead><tbody>
<tr><td><code>bpm-platform.xml</code> / subsystem WildFly</td><td><code>camunda.bpm.*</code> w <code>application.yaml</code></td></tr>
<tr><td>datasource JNDI <code>java:jdbc/ProcessEngine</code></td><td><code>spring.datasource.*</code>, pula Hikari</td></tr>
<tr><td>silnik w bibliotekach serwera, aplikacja z <code>provided</code></td><td>118 jarów w <code>BOOT-INF/lib</code>, w tym 28 Camundy (moduł 12)</td></tr>
<tr><td><code>processes.xml</code> i <code>@ProcessApplication</code></td><td>auto-wdrożenie z <code>classpath*:**/*.bpmn</code></td></tr>
<tr><td>upgrade silnika = upgrade serwera</td><td>zmiana wersji BOM-u i nowy obraz</td></tr>
</tbody></table>
<p>Największą różnicę widać przy klasach zmiennych. W shared engine silnik i każda aplikacja procesowa miały osobne classloadery, więc job albo Cockpit mógł nie znaleźć klasy obiektu zapisanego w zmiennej. W jednym jarze ten problem znika, bo silnik i delegaty widzą te same klasy. Zostaje inny: po zmianie klasy stare wartości w bazie mogą się nie dać odczytać (moduł 5).</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Kilka aplikacji na jednym silniku</b></div><p>Shared engine pozwalał kilku zespołom wdrażać procesy na jeden silnik. Przy przejściu na Spring Boot każdy zespół zwykle dostaje własną aplikację z własną bazą, bo wspólna baza oznaczałaby, że job executor jednej aplikacji bierze joby procesów drugiej. Jeśli baza musi być wspólna, potrzebny jest <code>jobExecutorDeploymentAware</code> albo osobne schematy.</p></aside>
""",
# 3 Kubernetes
f"""
<h3>Wskaźniki zdrowia ze startera</h3>
<p>Po dodaniu <code>spring-boot-starter-actuator</code> starter Camundy dokłada do zdrowia aplikacji dwa własne wskaźniki: silnik i job executor. Szczegóły pokazują konfigurację executora, co przydaje się przy diagnozie bez dostępu do plików:</p>
{code("json", HEALTH_OUT)}
<p>Wskaźnik <code>db</code> pochodzi ze Springa i sprawdza połączenie. Gdy baza nie działa, cała aplikacja jest DOWN, co dla węzła C7 jest prawdą: bez bazy nie zrobi nic. Do sond Kubernetesa lepiej użyć grup readiness i liveness, które Spring Boot włącza automatycznie tylko w klastrze:</p>
{code("yaml", PROBE_YAML)}
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Liveness nie powinien zależeć od bazy</b></div><p>Jeśli sonda liveness sprawdza bazę, krótka awaria bazy spowoduje restart wszystkich podów naraz, a każdy start to 10–14 sekund i wyścig o blokadę <code>startup.lock</code>. Domyślna grupa liveness Spring Boota nie zawiera wskaźnika bazy i tak powinno zostać.</p></aside>
""",
# 4 security
f"""
<h3>Co może anonimowy klient domyślnego REST API</h3>
<p>Starter domyślnie wystawia <code>/engine-rest</code> bez uwierzytelniania. Żeby pokazać, co to znaczy, wdrożyłem przez REST, bez żadnych danych logowania, proces z zadaniem skryptowym w Groovy:</p>
{code("xml", OPEN_BPMN)}
{code("text", OPEN_OUT)}
<p>Każdy, kto dotrze do portu aplikacji, może wdrożyć skrypt i wykonać go wewnątrz JVM z uprawnieniami procesu. To nie jest błąd silnika, tylko konfiguracja domyślna przeznaczona do pracy lokalnej. Na produkcji REST musi mieć uwierzytelnianie, a wdrażanie powinno być dostępne tylko dla pipeline'u.</p>
<h3>Uwierzytelnianie Basic w kilku linijkach</h3>
{code("java", AUTH_JAVA)}
{code("text", AUTH_OUT)}
<p>Filtr sprawdza użytkownika i hasło w bazie tożsamości silnika i ustawia uwierzytelnionego użytkownika, dzięki czemu przy włączonych autoryzacjach (moduł 9) REST zaczyna je respektować. Webappy już domyślnie mają ochronę CSRF i nagłówki bezpieczeństwa; brakuje tylko HSTS i flagi Secure na ciasteczkach, które pojawiają się przy konfiguracji HTTPS.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Ogranicz języki skryptowe</b></div><p>Jeśli procesy nie używają skryptów, nie dodawaj silnika Groovy do zależności. Bez niego w Java 21 nie działa też JavaScript (moduł 4), więc zadanie skryptowe nie wykona żadnego kodu, nawet gdy ktoś je wdroży.</p></aside>
""",
# 5 logging and metrics
f"""
<h3>Kontekst instancji w każdym logu</h3>
{code("java", MDC_JAVA)}
{code("text", MDC_OUT)}
<p>Silnik sam wstawia do MDC identyfikatory definicji, instancji i aktywności na czas wykonania delegata, więc logi kodu aplikacji można filtrować po instancji bez żadnej pracy. Klucza biznesowego domyślnie nie ma; trzeba go włączyć właściwością <code>loggingContextBusinessKey</code>. Wtedy także błąd silnika ENGINE-16004 jest oznaczony numerem zamówienia, a to po nim wyszukuje się problem zgłoszony przez klienta.</p>
<h3>Metryki z bazy</h3>
{code("text", METRICS_OUT)}
<p>Jeden nieudany job dał trzy wpisy <code>job-failed</code>, po jednym na próbę, a job udany jeden <code>job-successful</code>. Liczby są zapisywane do <code>ACT_RU_METER_LOG</code> co kilka minut, dlatego w teście trzeba wywołać <code>reportDbMetricsNow()</code>. <code>getUniqueTaskWorkerCount</code> liczy osoby, które pracowały z zadaniami, i to od tej liczby zależy licencja Enterprise.</p>
<table><thead><tr><th>Metryka</th><th>Na co patrzeć</th></tr></thead><tbody>
<tr><td><code>job-failed</code> rośnie szybciej niż <code>job-successful</code></td><td>system zewnętrzny albo błąd kodu, zaraz pojawią się incydenty</td></tr>
<tr><td><code>job-acquisition-attempt</code> dużo większe niż <code>job-acquired-success</code></td><td>executor pyta bazę na pusto; normalne przy małym ruchu</td></tr>
<tr><td><code>root-process-instance-start</code></td><td>wolumen biznesowy, podstawa planowania bazy (moduł 15)</td></tr>
</tbody></table>
""",
]

EN = [
# 1
f"""
<h3>You can no longer download the ready-made distribution</h3>
<p>While building this course I wanted to run Camunda Run 7.24.0 in a container, the way the C8 course used the official image. None of the three routes worked:</p>
{code("text", RUN_OUT)}
<p>The community image repository disappeared from Docker Hub in 2026, as many projects reported when their CI tests suddenly stopped starting; some of them now build their own Run image and publish it to GHCR. The Run distribution is not on Maven Central either, while the engine and the Spring Boot starters still are. For a new C7 project the practical route is a Spring Boot application with your own image, not Run.</p>
<h3>An image of the lab application</h3>
{code("dockerfile", DOCKERFILE)}
{code("text", DOCKER_OUT)}
<ol>
<li>The image is 594 MB, 462 MB of which is the base JRE. The engine plus application is 72.6 MB, so slimming starts with the base image, not with dependencies.</li>
<li>The application runs as an unprivileged user (uid 1001). The base image runs processes as root by default.</li>
<li><code>-XX:MaxRAMPercentage=75</code> set the heap to 576 MiB with a 768 MiB container limit. That leaves room for metaspace, threads and buffers; the process used 322 MiB after startup.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Pin an image you control</b></div><p>If your pipeline or docker-compose pulls <code>camunda/camunda-bpm-platform</code>, it will stop working one day. Build the image yourself, keep it in your own registry and reference it by version.</p></aside>
""",
# 2
f"""
<h3>What moves from the application server into the jar</h3>
<p>Everything that Tomcat or WildFly configured in the server lives in one jar and one YAML file in the lab's Spring Boot application. This comparison helps plan the move of an old installation:</p>
<table><thead><tr><th>Shared engine</th><th>Spring Boot (lab)</th></tr></thead><tbody>
<tr><td><code>bpm-platform.xml</code> / WildFly subsystem</td><td><code>camunda.bpm.*</code> in <code>application.yaml</code></td></tr>
<tr><td>JNDI datasource <code>java:jdbc/ProcessEngine</code></td><td><code>spring.datasource.*</code>, Hikari pool</td></tr>
<tr><td>engine in server libraries, application with <code>provided</code></td><td>118 jars in <code>BOOT-INF/lib</code>, 28 of them Camunda (module 12)</td></tr>
<tr><td><code>processes.xml</code> and <code>@ProcessApplication</code></td><td>auto-deployment from <code>classpath*:**/*.bpmn</code></td></tr>
<tr><td>engine upgrade = server upgrade</td><td>a new BOM version and a new image</td></tr>
</tbody></table>
<p>The biggest difference shows with variable classes. In a shared engine the engine and every process application had separate classloaders, so a job or Cockpit might not find the class of an object stored in a variable. In one jar this problem disappears because the engine and the delegates see the same classes. Another one remains: after a class changes, old values in the database may no longer deserialize (module 5).</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>Several applications on one engine</b></div><p>A shared engine let several teams deploy processes to one engine. When moving to Spring Boot, each team usually gets its own application with its own database, because a shared database means one application's job executor picks up the other's jobs. If the database must be shared, you need <code>jobExecutorDeploymentAware</code> or separate schemas.</p></aside>
""",
# 3
f"""
<h3>Health indicators from the starter</h3>
<p>Once <code>spring-boot-starter-actuator</code> is added, the Camunda starter contributes two indicators of its own: the engine and the job executor. The details show the executor configuration, handy for diagnosis without file access:</p>
{code("json", HEALTH_OUT)}
<p>The <code>db</code> indicator comes from Spring and checks the connection. When the database is down the whole application is DOWN, which is true for a C7 node: without the database it can do nothing. For Kubernetes probes use the readiness and liveness groups, which Spring Boot enables automatically only inside a cluster:</p>
{code("yaml", PROBE_YAML)}
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Liveness should not depend on the database</b></div><p>If the liveness probe checks the database, a short database outage restarts all pods at once, and every start means 10–14 seconds plus a race for the <code>startup.lock</code>. Spring Boot's default liveness group does not include the database indicator, and it should stay that way.</p></aside>
""",
# 4
f"""
<h3>What an anonymous client can do with the default REST API</h3>
<p>By default the starter exposes <code>/engine-rest</code> without authentication. To show what that means, I deployed over REST, with no credentials at all, a process with a Groovy script task:</p>
{code("xml", OPEN_BPMN)}
{code("text", OPEN_OUT)}
<p>Anyone who reaches the application port can deploy a script and run it inside the JVM with the process's permissions. This is not an engine bug but a default meant for local work. In production REST needs authentication, and deployment should be open only to the pipeline.</p>
<h3>Basic authentication in a few lines</h3>
{code("java", AUTH_JAVA)}
{code("text", AUTH_OUT)}
<p>The filter checks user and password against the engine's identity store and sets the authenticated user, so with authorizations enabled (module 9) REST starts enforcing them. The webapps already have CSRF protection and security headers by default; only HSTS and the Secure cookie flag are missing, and they come with an HTTPS setup.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Limit scripting languages</b></div><p>If your processes do not use scripts, do not add the Groovy engine to the dependencies. Without it JavaScript does not work on Java 21 either (module 4), so a script task runs no code even if someone deploys one.</p></aside>
""",
# 5
f"""
<h3>Instance context in every log line</h3>
{code("java", MDC_JAVA)}
{code("text", MDC_OUT)}
<p>The engine itself puts the definition, instance and activity ids into the MDC while a delegate runs, so application logs can be filtered by instance with no effort. The business key is not there by default; enable it with <code>loggingContextBusinessKey</code>. Then even the engine's ENGINE-16004 error carries the order number, which is what you search by when a customer reports a problem.</p>
<h3>Metrics from the database</h3>
{code("text", METRICS_OUT)}
<p>One failing job produced three <code>job-failed</code> entries, one per attempt, and the successful job one <code>job-successful</code>. The numbers are written to <code>ACT_RU_METER_LOG</code> every few minutes, which is why a test has to call <code>reportDbMetricsNow()</code>. <code>getUniqueTaskWorkerCount</code> counts people who worked with tasks, and the Enterprise licence depends on that number.</p>
<table><thead><tr><th>Metric</th><th>What to watch</th></tr></thead><tbody>
<tr><td><code>job-failed</code> grows faster than <code>job-successful</code></td><td>an external system or a code bug; incidents are coming</td></tr>
<tr><td><code>job-acquisition-attempt</code> much larger than <code>job-acquired-success</code></td><td>the executor polls an empty database; normal at low traffic</td></tr>
<tr><td><code>root-process-instance-start</code></td><td>business volume, the basis for database planning (module 15)</td></tr>
</tbody></table>
""",
]
