import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


LAG_PY = """
pi = post('/v2/process-instances', {"processDefinitionId": "m18-long", ...})['processInstanceKey']
t = time.time()
while not post('/v2/process-instances/search', {"filter": {"processInstanceKey": pi}})['items']:
    time.sleep(0.02)
lags.append((time.time() - t) * 1000)
"""

LAG_OUT = """
default (flushInterval 500 ms):  n=30 min 367 ms, median 503 ms, p90 517 ms, max 519 ms
FLUSHINTERVAL=PT0.05S:           n=30 min 29 ms,  median 36 ms,  p90 57 ms,  max 146 ms
"""

PAGE_OUT = """
page 1  {"page":{"limit":5},"sort":[{"field":"startDate","order":"DESC"}]}
        -> ...6823 ...6815 ...6808 ...6800 ...6793   totalItems 53, endCursor "WyIyMDI2..."
page 2  {"page":{"limit":5,"after":"<endCursor>"}, same sort}
        -> ...6785 ...6778 ...6769 ...6762 ...6754
from 5  {"page":{"limit":5,"from":5}, same sort}   -> the same five
from + after  -> 400 "Only one of [from, after, before] is allowed."
"""

FILTER_OUT = """
{"state": {"$in": ["ACTIVE", "SUSPENDED"]}}                          -> 200
{"processDefinitionId": {"$like": "m18*"}}                            -> 200
{"startDate": {"$gte": "2026-12-18T02:39:00Z"}}                       -> 200
{"variables": [{"name": "orderId", "value": {"$like": "\\"LAG-1*"}}]}   -> 200, 11 hits
{"variables": [{"name": "amount", "value": {"$gt": "100"}}]}          -> 400 "... value.$gt] cannot be parsed"
{"state": "active"}                                                   -> 200, same as "ACTIVE"
{"colour": "red"}                                                     -> 400 "Request property [filter.colour] cannot be parsed"
"sort": [{"field": "amount"}]  -> 400 "Unexpected value 'amount' for enum field 'field'. Use any of ..."
"""

KEY_OUT = """
p1 2251799813686570 -> 2251799813686570 safe: true      (partition 1)
p4 9007199255426319 -> 9007199255426320 safe: false     (partition 4)
"""

TS_CODE = """
import createCamundaClient from '@camunda8/orchestration-cluster-api';
const camunda = createCamundaClient({ config: {
  CAMUNDA_REST_ADDRESS: 'http://localhost:8080', CAMUNDA_AUTH_STRATEGY: 'NONE' } });

const pi = await camunda.createProcessInstance({ processDefinitionId: 'm18-long', variables: { orderId: 'TS-1' } });
const first = await camunda.searchProcessInstances(
  { filter: { processInstanceKey: pi.processInstanceKey } }, { consistency: { waitUpToMs: 0 } });
const found = await camunda.searchProcessInstances(
  { filter: { processInstanceKey: pi.processInstanceKey } },
  { consistency: { waitUpToMs: 5000, pollIntervalMs: 100,
      onComplete: (i) => console.log(`visible after ${i.attempts} attempts, ${i.elapsedMs} ms`) } });

camunda.createJobWorker({ jobType: 'm18-charge', maxParallelJobs: 4, jobTimeoutMs: 10000,
  jobHandler: async (job) => job.complete({ receipt: { id: 'R-' + job.variables.orderId } }) });
"""

TS_OUT = """
created 2251799813686570 string 32 ms
search right away: 0 items
visible after 6 attempts, 537 ms
state ACTIVE
[camunda-sdk][info][worker:worker-m18-charge-1] worker.start
job 2251799813686566 orderId TS-1
"""

PL = [
# 1
f"""
<h3>Ile naprawdę trwa „ostateczna spójność”</h3>
<p>Opóźnienie między poleceniem a wyszukiwaniem zmierzyłem na lokalnym klastrze 8.10.13 z H2 jako secondary storage. Skrypt startował instancję i odpytywał wyszukiwanie co 20 ms, aż ją zobaczył:</p>
{code("python", LAG_PY)}
{code("text", LAG_OUT)}
<p>Rozkład w pierwszym wierszu jest podejrzanie równy: prawie zawsze około pół sekundy. To nie przypadek. Eksporter do bazy relacyjnej zapisuje rekordy partiami co <code>flushInterval</code>, a domyślnie i w oficjalnym pliku Compose jest to 500 ms. Po zmianie na 50 ms (<code>CAMUNDA_DATA_SECONDARYSTORAGE_RDBMS_FLUSHINTERVAL=PT0.05S</code>) mediana spadła do 36 ms.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Krótszy flush to więcej zapisów</b></div><p>Mniejszy interwał oznacza więcej mniejszych transakcji w bazie. Przy małym ruchu to bez znaczenia, przy dużym może obciążyć bazę bardziej niż zyskasz na świeżości widoku. Zamiast skracać interwał dla jednego ekranu, lepiej zaprojektować interfejs tak, by po poleceniu nie czekał na wyszukiwanie.</p></aside>
""",
# 2
f"""
<h3>Stronicowanie i operatory w praktyce</h3>
<p>Na kilkudziesięciu instancjach sprawdziłem, jak współpracują kursor, przesunięcie i sortowanie:</p>
{code("text", PAGE_OUT)}
<p>Kursor <code>after</code> i przesunięcie <code>from</code> dały tu ten sam wynik, bo w międzyczasie nic się nie zmieniło. Różnica pojawia się, gdy w trakcie przeglądania przybywa instancji: przesunięcie liczy pozycje od nowa i może pokazać ten sam wiersz dwa razy albo jakiś pominąć, a kursor zaczyna dokładnie po ostatnim widzianym rekordzie. Kursor zawiera zakodowane wartości pól sortowania, dlatego używaj go zawsze z tym samym sortowaniem, z którym go dostałeś.</p>
<p>Operatory filtrów i reakcje na błędy:</p>
{code("text", FILTER_OUT)}
<p>Wnioski są praktyczne. Na polach instancji działają <code>$in</code>, <code>$like</code> i porównania dat. Wartość zmiennej da się filtrować wzorcem <code>$like</code>, ale trzeba pamiętać o cudzysłowie na początku, bo wartości są zapisane jako JSON; porównanie liczbowe <code>$gt</code> na zmiennej instancji odrzuca. Nieznane pole i nieznane pole sortowania kończą się 400 z czytelnym komunikatem w formacie problem detail, z listą dozwolonych wartości. Wartości wyliczeniowe, jak <code>state</code>, nie zależą od wielkości liter.</p>
""",
# 3
f"""
<h3>Kiedy klucz psuje się w JavaScripcie</h3>
<p>Klucz w Zeebe zawiera numer partycji w najwyższych bitach: partycja to klucz przesunięty o 51 bitów w prawo (moduł 2). JavaScript dokładnie przechowuje liczby całkowite do 2<sup>53</sup>, więc granica wypada dokładnie przy partycji 4:</p>
{code("text", KEY_OUT)}
<p>Na klastrze z jedną do trzech partycji klucz przeżyje zamianę na <code>number</code>, a na klastrze z czterema i więcej partycjami część kluczy zostanie zaokrąglona. Błąd ujawnia się więc dopiero po zwiększeniu liczby partycji, często na produkcji, a nie na laptopie programisty. API zwraca klucze jako napisy właśnie po to, żeby nigdy do tego nie doszło.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Błąd po skalowaniu</b></div><p>Panel obsługi działał miesiącami na klastrze testowym z trzema partycjami. Po przejściu produkcji na sześć partycji część przycisków „Pokaż instancję” zaczęła zwracać 404. Przyczyną było <code>parseInt</code> na kluczu w jednym komponencie.</p></aside>
""",
# 4
f"""
<h3>SDK TypeScript na tym samym klastrze</h3>
<p>Oficjalne SDK dla TypeScriptu to pakiet <code>@camunda8/orchestration-cluster-api</code>. Jego główny numer wersji odpowiada wersji serwera: 10.x to typy dla Camundy 8.10 (użyłem 10.4.8). Krótki program startuje instancję, szuka jej i obsługuje joby:</p>
{code("javascript", TS_CODE)}
{code("text", TS_OUT)}
<p>Najciekawsza okazała się pierwsza próba bez drugiego argumentu: SDK rzuciło wyjątek „Missing consistencyManagement parameter for eventually consistent endpoint”. Każde wyszukiwanie wymaga jawnej decyzji, ile wolno czekać na spójność. <code>waitUpToMs: 0</code> zwraca to, co jest teraz, czyli w tym przypadku pustą listę. Z limitem 5 sekund SDK samo ponawiało zapytanie i zobaczyło instancję po 6 próbach i 537 ms, co zgadza się z pomiarem z lekcji 1.</p>
<table>
<thead><tr><th>Cecha SDK</th><th>Co daje</th></tr></thead>
<tbody>
<tr><td>klucze jako typy tekstowe z oznaczeniem rodzaju</td><td>nie da się przekazać klucza zadania tam, gdzie oczekiwany jest klucz instancji</td></tr>
<tr><td>ponowienia przy 429, 503 i błędach sieci</td><td>obsługa backpressure z modułu 2 bez własnego kodu</td></tr>
<tr><td><code>createJobWorker</code></td><td>pętla aktywacji, limit równoległości, opcjonalna walidacja zmiennych schematem Zod</td></tr>
</tbody>
</table>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Python i C#</b></div><p>Python ma pakiet <code>camunda-orchestration-sdk</code> (w chwili pisania 10.4.6) o tej samej zasadzie numeracji. Zanim zbudujesz klienta z OpenAPI samodzielnie, sprawdź, czy oficjalne SDK nie załatwia już tokenów, ponowień i spójności.</p></aside>
""",
]

EN = [
# 1
f"""
<h3>How long "eventual consistency" really takes</h3>
<p>I measured the delay between a command and a search on a local 8.10.13 cluster with H2 as secondary storage. The script started an instance and polled the search every 20 ms until it saw it:</p>
{code("python", LAG_PY)}
{code("text", LAG_OUT)}
<p>The distribution in the first row is suspiciously even: almost always about half a second. That is no accident. The relational database exporter writes records in batches every <code>flushInterval</code>, which is 500 ms by default and in the official Compose file. After changing it to 50 ms (<code>CAMUNDA_DATA_SECONDARYSTORAGE_RDBMS_FLUSHINTERVAL=PT0.05S</code>) the median dropped to 36 ms.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A shorter flush means more writes</b></div><p>A smaller interval means more, smaller transactions in the database. With little traffic it does not matter; with heavy traffic it can load the database more than you gain in freshness. Rather than shortening the interval for one screen, design the UI so it does not wait for a search after a command.</p></aside>
""",
# 2
f"""
<h3>Paging and operators in practice</h3>
<p>On a few dozen instances I checked how the cursor, the offset and sorting work together:</p>
{code("text", PAGE_OUT)}
<p>The <code>after</code> cursor and the <code>from</code> offset gave the same result here because nothing changed in between. The difference appears when instances are added while you page: the offset counts positions again and can show a row twice or skip one, while the cursor starts exactly after the last record seen. The cursor encodes the values of the sort fields, so always use it with the same sort it came from.</p>
<p>Filter operators and error responses:</p>
{code("text", FILTER_OUT)}
<p>The conclusions are practical. Instance fields support <code>$in</code>, <code>$like</code> and date comparisons. A variable value can be filtered with a <code>$like</code> pattern, but remember the leading quote, because values are stored as JSON; a numeric <code>$gt</code> on an instance variable is rejected. An unknown field and an unknown sort field end in 400 with a clear problem-detail message listing the allowed values. Enum values such as <code>state</code> are case-insensitive.</p>
""",
# 3
f"""
<h3>When a key breaks in JavaScript</h3>
<p>A Zeebe key holds the partition number in its top bits: the partition is the key shifted right by 51 bits (module 2). JavaScript stores integers exactly up to 2<sup>53</sup>, so the limit falls exactly at partition 4:</p>
{code("text", KEY_OUT)}
<p>On a cluster with one to three partitions a key survives conversion to <code>number</code>; on a cluster with four or more partitions some keys get rounded. The bug therefore appears only after the partition count grows, often in production rather than on a developer's laptop. The API returns keys as strings precisely so this never happens.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>A bug after scaling</b></div><p>A support panel worked for months on a test cluster with three partitions. After production moved to six partitions, some "Show instance" buttons started returning 404. The cause was a <code>parseInt</code> on the key in one component.</p></aside>
""",
# 4
f"""
<h3>The TypeScript SDK on the same cluster</h3>
<p>The official TypeScript SDK is the <code>@camunda8/orchestration-cluster-api</code> package. Its major version matches the server version: 10.x has the types for Camunda 8.10 (I used 10.4.8). A short program starts an instance, searches for it and handles jobs:</p>
{code("javascript", TS_CODE)}
{code("text", TS_OUT)}
<p>The most interesting part was the first attempt without the second argument: the SDK threw "Missing consistencyManagement parameter for eventually consistent endpoint". Every search requires an explicit decision on how long to wait for consistency. <code>waitUpToMs: 0</code> returns what is there now, in this case an empty list. With a 5-second limit the SDK retried by itself and saw the instance after 6 attempts and 537 ms, which matches the measurement from lesson 1.</p>
<table>
<thead><tr><th>SDK feature</th><th>What it gives you</th></tr></thead>
<tbody>
<tr><td>keys as branded string types</td><td>you cannot pass a task key where an instance key is expected</td></tr>
<tr><td>retries on 429, 503 and network errors</td><td>handling of the backpressure from module 2 without your own code</td></tr>
<tr><td><code>createJobWorker</code></td><td>an activation loop, a concurrency limit, optional variable validation with a Zod schema</td></tr>
</tbody>
</table>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Python and C#</b></div><p>Python has the <code>camunda-orchestration-sdk</code> package (10.4.6 at the time of writing) with the same numbering rule. Before generating your own client from OpenAPI, check whether the official SDK already handles tokens, retries and consistency.</p></aside>
""",
]
