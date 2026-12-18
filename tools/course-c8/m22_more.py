import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


RENDER_OUT = """
$ git clone https://github.com/camunda/camunda-platform-helm && cd charts/camunda-platform-8.10
$ grep version Chart.yaml        ->  version: 15.4.8   appVersion: 8.10.x
$ helm dependency build .
$ helm template c8 . -n camunda
Error: execution error at (camunda-platform/templates/common/constraints.tpl:374:6): Please configure an
expected secondary storage type under `orchestration.data.secondaryStorage.type`, available values are
[elasticsearch, opensearch, rdbms].

$ helm template c8 . -n camunda -f values-quick-install.yaml
ServiceAccount 2, ConfigMap 4, Service 4, Deployment 1, StatefulSet 1
images: camunda/camunda:8.10.13, camunda/connectors-bundle:8.10.12
"""

MODES_OUT = """
--set global.topology.mode=orchestration
  [camunda][error] global.topology.mode=orchestration requires global.identity.auth.enabled=true.
--set global.topology.mode=hub
  [camunda][error] global.topology.mode=hub requires identity.enabled=true.
--set global.topology.mode=optimize
  [camunda][error] global.topology.mode=optimize requires optimize.enabled=true.
"""

STS_OUT = """
StatefulSet c8-zeebe (camunda/camunda:8.10.13)
  requests  cpu 1000m, memory 1500Mi      limits  cpu 2000m, memory 3000Mi
  volumeClaimTemplate data: 32Gi
  ports 8080, 26500, 26501, 26502, 9600     readinessProbe /actuator/health/readiness
Deployment c8-connectors  requests 1000m / 1Gi, limits 2000m / 2Gi
Services  c8-zeebe-gateway [9600, 8080, 26500], c8-zeebe (headless, + 26501, 26502), c8-connectors
"""

APP_YAML = """
camunda:
  system:
    cpu-thread-count: 3
    io-thread-count: 3
    clock-controlled: false
  cluster:
    node-id: "${VALUES_ORCHESTRATION_NODE_ID:}"   # computed in startup.sh from the pod name (c8-zeebe-0 -> 0)
    size: "1"
    replication-factor: "1"
    partition-count: "1"
  data:
    snapshot-period: "5m"
    primary-storage:
      disk:
        free-space:
          processing: "2GB"
          replication: "1GB"
"""

VALUES_OUT = """
--set orchestration.clustersize=3          (typo: lowercase s)
  [camunda][warning] UNKNOWN VALUES KEY: orchestration.clustersize. Helm ignores this key.
  Remove or correct it. Starting with chart v17 (Camunda 8.12), unknown keys fail the render by default.
--set orchestration.clusterSize=3          (a number)
  Error: values don't meet the specifications of the schema(s) ...
  - at '/orchestration/clusterSize': got number, want string
--set-string orchestration.clusterSize=3   (with values-quick-install.yaml, i.e. H2 in a file)
  renders without any warning
"""

PL = [
# 1
"",
# 2
"",
# 3
f"""
<h3>Co naprawdę renderuje chart dla 8.10</h3>
<p>Chart sprawdziłem bez klastra Kubernetes, renderując go poleceniem <code>helm template</code> z kodu źródłowego na GitHubie. To szybki i bezpieczny sposób, żeby zobaczyć, co trafi do klastra, zanim cokolwiek się zainstaluje:</p>
{code("text", RENDER_OUT)}
<p>Chart bez wartości nie wyrenderuje się wcale: wymaga świadomego wyboru magazynu drugorzędnego. Plik <code>values-quick-install.yaml</code> z repozytorium chartu wybiera H2 w pliku na dysku brokera i daje minimalną instalację: jeden StatefulSet z klastrem orkiestracji i jeden Deployment z konektorami. Tryby topologii z lekcji mają twarde warunki wstępne:</p>
{code("text", MODES_OUT)}
<p>Dobrze, że chart odmawia od razu, a nie instaluje niepełnej konfiguracji. Warto też wiedzieć, że wersja chartu (15.4.8) i wersja obrazu (8.10.13) to dwie różne numeracje. W pliku values przypnij wersję chartu, bo ona wyznacza domyślne obrazy.</p>
""",
# 4
f"""
<h3>Zasoby i konfiguracja z wyrenderowanych manifestów</h3>
<p>Domyślne zasoby z szybkiej instalacji dobrze pokazują, od czego zaczyna się planowanie:</p>
{code("text", STS_OUT)}
<p>Konfiguracja klastra orkiestracji nie trafia do zmiennych środowiskowych, tylko do pliku <code>application.yaml</code> w ConfigMapie. Fragment, który chart wygenerował:</p>
{code("yaml", APP_YAML)}
<table>
<thead><tr><th>Ustawienie</th><th>Znaczenie w praktyce</th></tr></thead>
<tbody>
<tr><td><code>node-id</code> z nazwy poda</td><td>dlatego klaster to StatefulSet: pod <code>c8-zeebe-2</code> zawsze jest węzłem 2 i dostaje ten sam dysk</td></tr>
<tr><td><code>free-space.processing: 2GB</code></td><td>przy mniej niż 2 GB wolnego miejsca broker przestaje przyjmować nowe polecenia; dysk 32 Gi to rezerwa na log i migawki</td></tr>
<tr><td><code>snapshot-period: 5m</code></td><td>co ile minut broker robi migawkę stanu, po której może skrócić log</td></tr>
<tr><td><code>cpu-thread-count: 3</code></td><td>wątki przetwarzania partycji; przy większej liczbie partycji na brokerze warto je zwiększyć razem z limitem CPU</td></tr>
</tbody>
</table>
<p>Te same pliki zawierają też skrypt startowy, który przy zmiennej <code>ZEEBE_RESTORE=true</code> zamiast silnika uruchamia odtwarzanie z kopii zapasowej. Wrócimy do tego w module 23.</p>
""",
# 5
f"""
<h3>Pułapki w pliku values</h3>
<p>Plik values to konfiguracja produkcji, więc warto wiedzieć, które błędy chart wyłapie, a które przepuści:</p>
{code("text", VALUES_OUT)}
<p>Literówka w nazwie klucza kończy się tylko ostrzeżeniem, a ustawienie jest po cichu ignorowane. W potoku CI warto traktować to ostrzeżenie jak błąd, zanim zrobi to chart w wersji 17. Liczba zamiast tekstu jest odrzucana przez schemat. Najgroźniejszy jest trzeci przypadek: trzy brokery z H2 w pliku renderują się bez słowa, choć komentarz na początku pliku szybkiej instalacji mówi wprost, że H2 jest lokalne dla każdego brokera i wymaga jednego brokera i jednej partycji. Każdy broker miałby własną, niepełną bazę do wyszukiwania.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>helm template w potoku</b></div><p>Renderowanie chartu z produkcyjnym plikiem values przy każdej zmianie, z wyszukaniem ostrzeżeń <code>[camunda][warning]</code> i porównaniem wyniku z poprzednią wersją, zajmuje sekundy i wyłapuje większość pomyłek, zanim trafią do klastra.</p></aside>
""",
]

EN = [
# 1
"",
# 2
"",
# 3
f"""
<h3>What the 8.10 chart actually renders</h3>
<p>I checked the chart without a Kubernetes cluster, rendering it with <code>helm template</code> from the source on GitHub. It is a quick and safe way to see what will reach the cluster before anything is installed:</p>
{code("text", RENDER_OUT)}
<p>The chart does not render at all without values: it requires a conscious choice of secondary storage. The <code>values-quick-install.yaml</code> file from the chart repository picks H2 in a file on the broker disk and gives a minimal installation: one StatefulSet with the orchestration cluster and one Deployment with connectors. The topology modes from the lesson have hard preconditions:</p>
{code("text", MODES_OUT)}
<p>It is good that the chart refuses at once instead of installing an incomplete configuration. It is also worth knowing that the chart version (15.4.8) and the image version (8.10.13) are two different numbering schemes. Pin the chart version in your values workflow, because it determines the default images.</p>
""",
# 4
f"""
<h3>Resources and configuration from the rendered manifests</h3>
<p>The default resources of the quick installation show well where planning starts:</p>
{code("text", STS_OUT)}
<p>The orchestration cluster's configuration does not go into environment variables but into an <code>application.yaml</code> file in a ConfigMap. A fragment the chart generated:</p>
{code("yaml", APP_YAML)}
<table>
<thead><tr><th>Setting</th><th>What it means in practice</th></tr></thead>
<tbody>
<tr><td><code>node-id</code> from the pod name</td><td>this is why the cluster is a StatefulSet: pod <code>c8-zeebe-2</code> is always node 2 and gets the same disk</td></tr>
<tr><td><code>free-space.processing: 2GB</code></td><td>with less than 2 GB free, the broker stops accepting new commands; the 32 Gi disk is headroom for the log and snapshots</td></tr>
<tr><td><code>snapshot-period: 5m</code></td><td>how often the broker takes a state snapshot, after which it can compact the log</td></tr>
<tr><td><code>cpu-thread-count: 3</code></td><td>partition processing threads; with more partitions per broker, raise them together with the CPU limit</td></tr>
</tbody>
</table>
<p>The same files also contain a start script that, with the variable <code>ZEEBE_RESTORE=true</code>, runs a restore from backup instead of the engine. Module 23 returns to this.</p>
""",
# 5
f"""
<h3>Traps in the values file</h3>
<p>The values file is production configuration, so it pays to know which mistakes the chart catches and which it lets through:</p>
{code("text", VALUES_OUT)}
<p>A typo in a key name ends only in a warning, and the setting is silently ignored. In CI, treat this warning as an error before chart version 17 does it for you. A number instead of a string is rejected by the schema. The third case is the most dangerous: three brokers with H2 in a file render without a word, although the comment at the top of the quick-install file says plainly that H2 is local to each broker and needs one broker and one partition. Each broker would have its own incomplete search database.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>helm template in the pipeline</b></div><p>Rendering the chart with the production values file on every change, grepping for <code>[camunda][warning]</code> and diffing the result against the previous version takes seconds and catches most mistakes before they reach the cluster.</p></aside>
""",
]
