import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


POM = """
<parent>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-parent</artifactId>
  <version>4.1.3</version>
</parent>
<properties>
  <java.version>21</java.version>
</properties>
<dependencies>
  <dependency>
    <groupId>io.camunda</groupId>
    <artifactId>camunda-spring-boot-starter</artifactId>
    <version>8.10.13</version>
  </dependency>
  <dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-web</artifactId>
  </dependency>
</dependencies>
"""

BUILD = """
$ mvn -q package -DskipTests                 # 27 s with an empty local repository
$ ls -la target/*.jar
62327401  target/order-app-1.0.0.jar         # 98 libraries inside
$ java -jar target/order-app-1.0.0.jar
WARN  CamundaClientPropertiesPostProcessor : No 'camunda.client.auth.method' detected,
      will be set to 'none'
INFO  DeploymentAnnotationProcessor        : Deployed Processes: <order:1>
INFO  JobWorkerManager                     : Starting job worker: stockWorker#reserve
      with type reserve-stock on client 'default'
INFO  OrderApplication                     : Started OrderApplication in 3.677 seconds
"""

TOPO = """
@PostMapping("/topology")
public String topology() {
    var t = camunda.newTopologyRequest().execute();
    return "brokers=" + t.getBrokers().size() + " partitions=" + t.getPartitionsCount()
            + " gateway=" + t.getGatewayVersion();
}

$ curl -s -X POST localhost:8090/topology
brokers=1 partitions=1 gateway=8.10.13
"""

WORKER = """
@Component
public class StockWorker {
    private static final Logger log = LoggerFactory.getLogger(StockWorker.class);

    public record OrderData(String orderId, Double total, String customer) {}

    @JobWorker(type = "reserve-stock")
    public Map<String, Object> reserve(@Variable(optional = false) String orderId) {
        log.info("reserving stock for {}", orderId);
        if (orderId.startsWith("FAIL")) {
            throw new IllegalStateException("warehouse API returned 503 for " + orderId);
        }
        return Map.of("reservationId", "R-" + orderId);
    }

    @JobWorker(type = "summarise")
    public Map<String, Object> summarise(@VariablesAsType OrderData order) {
        log.info("summary for {}", order);
        return Map.of("summary", order.customer() + " / " + order.total());
    }
}
"""

WORKER_RUN = """
# first version: @Variable String orderId (optional by default)
start {"orderId":"A-2001"}  -> reserving stock for A-2001   -> variables {reservationId: "R-A-2001"}
start {}                    -> reserving stock for null      -> COMPLETED with "R-null"

# @Variable(optional = false), start {}
WARN Worker stockWorker#reserve failed to handle job ... sending fail command to broker   17:51:15.861
WARN Worker stockWorker#reserve failed to handle job ... sending fail command to broker   17:51:15.972
WARN Worker stockWorker#reserve failed to handle job ... sending fail command to broker   17:51:16.087
incident JOB_NO_RETRIES java.lang.IllegalStateException: Variable orderId is mandatory,
         but no value was found
    at io.camunda.client.jobhandling.parameter.VariableParameterResolver.resolve(...)

# start {"orderId":"FAIL-1"}
incident JOB_NO_RETRIES java.lang.IllegalStateException: warehouse API returned 503 for FAIL-1
    at com.example.order.StockWorker.reserve(StockWorker.java:21)
"""

TYPE_RUN = """
{"orderId":"A-1","total":129.9,"customer":"Ola","note":"extra"}
    summary for OrderData[orderId=A-1, total=129.9, customer=Ola]      summary "Ola / 129.9"
{"orderId":"A-2","customer":"Jan"}
    summary for OrderData[orderId=A-2, total=null, customer=Jan]       summary "Jan / null"
{"orderId":"A-3","total":"dużo","customer":"Ewa"}
    incident JOB_NO_RETRIES InternalClientException: Failed to deserialize json
    '{"total":"dużo","orderId":"A-3","customer":"Ewa"}' to class '...StockWorker$OrderData'
"""

BENCH = """
@PostMapping("/bench")
public String bench(@RequestParam int n, @RequestParam boolean async) {
    long t0 = System.nanoTime();
    if (async) {
        List<CompletableFuture<?>> all = new ArrayList<>();
        for (int i = 0; i < n; i++) {
            all.add(camunda.newCreateInstanceCommand().bpmnProcessId("ship").latestVersion()
                    .variables(Map.of("i", i)).send().toCompletableFuture());
        }
        long failed = all.stream().filter(f -> {
            try { f.join(); return false; } catch (Exception e) { return true; }
        }).count();
        return "send()    " + n + " commands in " + ms(t0) + " ms, rejected: " + failed;
    }
    for (int i = 0; i < n; i++) {
        camunda.newCreateInstanceCommand().bpmnProcessId("ship").latestVersion()
                .variables(Map.of("i", i)).execute();
    }
    return "execute() " + n + " instances in " + ms(t0) + " ms";
}
"""

BENCH_OUT = """
execute() 500 instances in 3596 ms
send()    500 commands in 2250 ms, rejected: 8
execute() 500 instances in 2930 ms
send()    500 commands in 1523 ms, rejected: 0
execute() 500 instances in 2487 ms
send()    500 commands in 2128 ms, rejected: 13
send()    2000 commands in 5258 ms, rejected: 69

# a rejected command, as the first version of the endpoint reported it
ProblemException: Failed with code 503: 'Service Unavailable'
"""

REPLICAS = """
# three copies of the application, all with @Deployment(resources = "classpath:order.bpmn")
replica 1 (8090)  Deployed Processes: <order:1>
replica 2 (8091)  Deployed Processes: <order:1>       # same content, same version
replica 3 (8092)  Deployed Processes: <order:2>       # new jar, task renamed
# replica 1 restarts with the old jar, as in a rollback; we imitate it over REST
POST /v2/deployments  order.bpmn (content of version 1)  ->  processDefinitionVersion 3
POST /v2/process-instances {"processDefinitionId":"order"}  ->  processDefinitionVersion 3
"""

PL = [
# 1 ─ Biblioteki Javy w 8.10
r"""
<h3>Najmniejsza aplikacja ze starterem</h3>
<p>Wszystkie przykłady z tego modułu uruchomiliśmy w jednej aplikacji Spring Boot 4.1 z Javą 21, połączonej z lokalnym klastrem z modułu 3. Wersja startera jest taka sama jak wersja klastra:</p>
""" + code('xml', POM) + code('text', BUILD) + r"""
<ol>
<li><strong>Pierwsze pobranie zależności trwa chwilę.</strong> Z pustym lokalnym repozytorium Maven budowa zajęła 27 sekund, a gotowy plik JAR ma 62 MB i 98 bibliotek, z czego większość to Spring i klient HTTP.</li>
<li><strong>Brak metody uwierzytelniania to tylko ostrzeżenie.</strong> Starter sam przyjmuje „none”, co pasuje do lokalnego klastra z otwartym API. Przy klastrze z logowaniem to ostrzeżenie jest pierwszą wskazówką, że brakuje konfiguracji.</li>
<li><strong>Wdrożenie i workery startują razem z aplikacją.</strong> Log pokazuje wdrożony proces z wersją oraz każdego workera z typem joba i nazwą metody.</li>
</ol>
<p>Cała aplikacja wystartowała w niecałe cztery sekundy, łącznie z połączeniem z klastrem i wdrożeniem modelu.</p>
""",
# 2 ─ Konfiguracja połączenia
r"""
<h3>Sprawdzenie połączenia w praktyce</h3>
<p>Wskazówkę o topologii łatwo zamienić w endpoint diagnostyczny aplikacji. Wywołanie zwraca liczbę brokerów, partycji i wersję gatewaya, z którym aplikacja faktycznie rozmawia:</p>
""" + code('java', TOPO) + r"""
<p>Wersja gatewaya w odpowiedzi to prosty sposób, żeby po aktualizacji klastra sprawdzić, czy aplikacje widzą nową wersję. W naszym środowisku klaster miał już poprawkę 8.10.13, ta sama wersja co starter.</p>
<table>
<thead><tr><th>Objaw przy starcie</th><th>Najczęstsza przyczyna</th></tr></thead>
<tbody>
<tr><td>ostrzeżenie „No 'camunda.client.auth.method' detected”</td><td>brak sekcji <code>auth</code>; dobre lokalnie, błąd przy klastrze z logowaniem</td></tr>
<tr><td>401 przy pierwszym poleceniu</td><td>klaster wymaga logowania, a klient go nie wysyła</td></tr>
<tr><td>błąd połączenia z adresem bez schematu</td><td>adres bez <code>http://</code> albo <code>https://</code></td></tr>
<tr><td>topologia działa, workery nic nie dostają</td><td>inny typ joba w modelu i w kodzie albo model wdrożony na inny klaster</td></tr>
</tbody>
</table>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Endpoint diagnostyczny nie powinien być publiczny</b></div><p>Topologia zdradza wewnętrzne adresy brokerów. Wystaw ją przez Actuator na porcie zarządzania albo za uwierzytelnianiem, a nie obok publicznych endpointów aplikacji.</p></aside>
""",
# 3 ─ Pierwszy worker
r"""
<h3>Worker, który zawodzi</h3>
<p>Worker z tej lekcji rozbudowaliśmy o dwa przypadki, które w projektach zdarzają się najczęściej: brak zmiennej i wyjątek z systemu zewnętrznego. Doszedł też drugi worker, który przyjmuje zmienne jako rekord:</p>
""" + code('java', WORKER) + code('text', WORKER_RUN) + r"""
<ol>
<li><strong>Brak zmiennej domyślnie nie jest błędem.</strong> Pierwsza wersja workera dostała null, zarezerwowała towar dla „null” i zakończyła joba. Proces poszedł dalej z bezsensowną rezerwacją.</li>
<li><strong><code>optional = false</code> zamienia brak w incydent.</strong> Komunikat mówi wprost, której zmiennej zabrakło.</li>
<li><strong>Wyjątek oznacza ponowienie bez odstępu.</strong> Trzy próby zmieściły się w ćwierć sekundy, a potem powstał incydent. Przy chwilowej awarii magazynu takie ponowienia nic nie dają.</li>
<li><strong>Komunikat incydentu to stos wywołań.</strong> W Operate widać klasę wyjątku, jego treść i miejsce w kodzie.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Domyślne ponowienia są natychmiastowe</b></div><p>Gdy worker rzuca wyjątek, starter zgłasza niepowodzenie bez odstępu, więc trzy próby wyczerpują się w ułamku sekundy. Dla wywołań systemów zewnętrznych ustaw odstęp ponowienia; moduł 10 pokazuje, jak zgłaszać błąd z własną liczbą prób i odstępem.</p></aside>
<h3>Zmienne jako rekord</h3>
""" + code('text', TYPE_RUN) + r"""
<p>Starter pobiera tylko te zmienne, które odpowiadają polom rekordu; pole <code>note</code> nie trafiło nawet do workera. Brakujące pole daje null, a zły typ kończy się incydentem z treścią JSON-a, którego nie udało się zamienić na rekord.</p>
""",
# 4 ─ Uruchamianie instancji i wysyłanie komunikatów z kodu
r"""
<h3><code>execute()</code> i <code>send()</code> pod obciążeniem</h3>
<p>Endpoint testowy w aplikacji tworzy zadaną liczbę instancji na dwa sposoby: po kolei, czekając na każdą odpowiedź, albo wysyłając wszystkie polecenia naraz i czekając na komplet:</p>
""" + code('java', BENCH) + code('text', BENCH_OUT) + r"""
<table>
<thead><tr><th>Sposób</th><th>500 poleceń</th><th>Odrzucone</th></tr></thead>
<tbody>
<tr><td><code>execute()</code> po kolei</td><td>2,5–3,6 s</td><td>0</td></tr>
<tr><td><code>send()</code> wszystkie naraz</td><td>1,5–2,3 s</td><td>0–13</td></tr>
<tr><td><code>send()</code>, 2000 naraz</td><td>5,3 s</td><td>69</td></tr>
</tbody>
</table>
<p>Wysyłanie asynchroniczne jest szybsze, ale zalewa partycję tak samo jak dwieście wątków z modułu 2. Część poleceń wraca z błędem 503 i nie zostaje wykonana. W pierwszej wersji endpointu jeden taki błąd przerwał całe żądanie, bo kod czekał na wszystkie wyniki naraz i nie obsługiwał pojedynczych niepowodzeń.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Każdy <code>send()</code> potrzebuje obsługi błędu</b></div><p>Polecenie wysłane przez <code>send()</code> może się nie udać, a wyjątek pojawi się dopiero przy odczycie wyniku. Jeśli wyniku nikt nie czyta, instancja po cichu nie powstanie. Ogranicz liczbę poleceń w locie, na przykład semaforem, i ponawiaj odrzucone z odstępem.</p></aside>
""",
# 5 ─ Wdrażanie modeli z kodu
r"""
<h3>Kilka replik i wycofanie wersji</h3>
<p>Wady wdrażania przy starcie sprawdziliśmy, uruchamiając trzy kopie aplikacji, jakby były replikami w klastrze Kubernetesa, a potem udając wycofanie jednej z nich do starszej wersji:</p>
""" + code('text', REPLICAS) + r"""
<ol>
<li><strong>Identyczne repliki są nieszkodliwe.</strong> Druga kopia z tym samym plikiem dostała istniejącą wersję 1.</li>
<li><strong>Nowa wersja zmienia proces dla wszystkich.</strong> Trzecia kopia z poprawionym modelem utworzyła wersję 2, z której od razu korzystają też instancje startowane przez stare repliki.</li>
<li><strong>Powrót do starej treści tworzy nową wersję.</strong> Silnik porównuje plik tylko z najnowszą wersją. Treść wersji 1 wdrożona po wersji 2 stała się wersją 3, a nowe instancje startują już ze starego modelu.</li>
</ol>
<p>Przy wdrażaniu stopniowym albo wycofaniu wdrożenia oznacza to, że najnowszą wersją procesu jest ta, którą wdrożyła replika uruchomiona jako ostatnia, a nie ta, którą zespół uważa za aktualną.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Wycofanie aplikacji wycofuje też model</b></div><p>Przy <code>@Deployment</code> restart starej wersji aplikacji po cichu przywraca stary model jako nową, najwyższą wersję. Jeśli aplikacja ma kilka replik albo zespół wycofuje wdrożenia, wdrażaj modele osobnym krokiem potoku albo uruchamiaj procesy z konkretną wersją lub tagiem wersji, jak w module 4.</p></aside>
""",
]

EN = [
# 1
r"""
<h3>The smallest application with the starter</h3>
<p>We ran every example in this module in one Spring Boot 4.1 application with Java 21, connected to the local cluster from module 3. The starter version matches the cluster version:</p>
""" + code('xml', POM) + code('text', BUILD) + r"""
<ol>
<li><strong>The first dependency download takes a while.</strong> With an empty local Maven repository the build took 27 seconds, and the resulting JAR is 62 MB with 98 libraries, most of them Spring and the HTTP client.</li>
<li><strong>A missing authentication method is only a warning.</strong> The starter assumes “none”, which suits a local cluster with an open API. On a cluster with login, this warning is the first hint that configuration is missing.</li>
<li><strong>Deployment and workers start with the application.</strong> The log shows the deployed process with its version and every worker with its job type and method name.</li>
</ol>
<p>The whole application started in under four seconds, including connecting to the cluster and deploying the model.</p>
""",
# 2
r"""
<h3>Checking the connection in practice</h3>
<p>The topology tip is easy to turn into a diagnostic endpoint of the application. The call returns the number of brokers and partitions and the version of the gateway the application actually talks to:</p>
""" + code('java', TOPO) + r"""
<p>The gateway version in the response is a simple way to check, after a cluster upgrade, that applications see the new version. In our environment the cluster was already on patch 8.10.13, the same version as the starter.</p>
<table>
<thead><tr><th>Symptom at startup</th><th>Most common cause</th></tr></thead>
<tbody>
<tr><td>warning “No 'camunda.client.auth.method' detected”</td><td>no <code>auth</code> section; fine locally, a bug against a cluster with login</td></tr>
<tr><td>401 on the first command</td><td>the cluster requires login and the client does not send it</td></tr>
<tr><td>connection error with an address without a scheme</td><td>address without <code>http://</code> or <code>https://</code></td></tr>
<tr><td>topology works, workers receive nothing</td><td>different job type in the model and in code, or the model deployed to another cluster</td></tr>
</tbody>
</table>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A diagnostic endpoint should not be public</b></div><p>The topology reveals internal broker addresses. Expose it through Actuator on the management port or behind authentication, not next to the application's public endpoints.</p></aside>
""",
# 3
r"""
<h3>A worker that fails</h3>
<p>We extended this lesson's worker with the two cases projects meet most often: a missing variable and an exception from an external system. We also added a second worker that takes variables as a record:</p>
""" + code('java', WORKER) + code('text', WORKER_RUN) + r"""
<ol>
<li><strong>A missing variable is not an error by default.</strong> The first version of the worker got null, reserved stock for “null” and completed the job. The process moved on with a meaningless reservation.</li>
<li><strong><code>optional = false</code> turns the gap into an incident.</strong> The message says plainly which variable was missing.</li>
<li><strong>An exception means a retry with no delay.</strong> Three attempts fit into a quarter of a second, then an incident was raised. During a brief warehouse outage such retries achieve nothing.</li>
<li><strong>The incident message is a stack trace.</strong> Operate shows the exception class, its message and the place in the code.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Default retries are immediate</b></div><p>When a worker throws an exception, the starter reports the failure without a back-off, so three attempts are used up in a fraction of a second. For calls to external systems, set a retry back-off; module 10 shows how to report a failure with your own retry count and delay.</p></aside>
<h3>Variables as a record</h3>
""" + code('text', TYPE_RUN) + r"""
<p>The starter fetches only the variables that match the record's fields; the <code>note</code> field did not even reach the worker. A missing field gives null, and a wrong type ends in an incident containing the JSON that could not be turned into the record.</p>
""",
# 4
r"""
<h3><code>execute()</code> and <code>send()</code> under load</h3>
<p>A test endpoint in the application creates a given number of instances in two ways: one after another, waiting for each response, or sending all commands at once and waiting for the whole set:</p>
""" + code('java', BENCH) + code('text', BENCH_OUT) + r"""
<table>
<thead><tr><th>Approach</th><th>500 commands</th><th>Rejected</th></tr></thead>
<tbody>
<tr><td><code>execute()</code> one by one</td><td>2.5–3.6 s</td><td>0</td></tr>
<tr><td><code>send()</code> all at once</td><td>1.5–2.3 s</td><td>0–13</td></tr>
<tr><td><code>send()</code>, 2000 at once</td><td>5.3 s</td><td>69</td></tr>
</tbody>
</table>
<p>Asynchronous sending is faster, but it floods the partition just like the two hundred threads from module 2. Some commands come back with a 503 and are not executed. In the first version of the endpoint, one such error aborted the whole request, because the code waited for all results at once and did not handle individual failures.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Every <code>send()</code> needs error handling</b></div><p>A command sent with <code>send()</code> can fail, and the exception only appears when the result is read. If nobody reads the result, the instance silently never exists. Limit the number of commands in flight, for example with a semaphore, and retry rejected ones with a delay.</p></aside>
""",
# 5
r"""
<h3>Several replicas and a rollback</h3>
<p>We tested the drawbacks of deploying at startup by running three copies of the application, as if they were replicas in a Kubernetes cluster, and then imitating a rollback of one of them to an older version:</p>
""" + code('text', REPLICAS) + r"""
<ol>
<li><strong>Identical replicas are harmless.</strong> The second copy with the same file got the existing version 1.</li>
<li><strong>A new version changes the process for everyone.</strong> The third copy with the corrected model created version 2, which instances started by the old replicas immediately use as well.</li>
<li><strong>Returning to old content creates a new version.</strong> The engine compares the file only with the latest version. The content of version 1, deployed after version 2, became version 3, and new instances now start from the old model.</li>
</ol>
<p>During a gradual rollout or a rollback, this means the latest process version is the one deployed by the replica that started last, not the one the team considers current.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Rolling back the application rolls back the model</b></div><p>With <code>@Deployment</code>, restarting an old version of the application silently brings the old model back as a new, highest version. If the application has several replicas or the team rolls back deployments, deploy models as a separate pipeline step, or start processes with a specific version or version tag, as in module 4.</p></aside>
""",
]
