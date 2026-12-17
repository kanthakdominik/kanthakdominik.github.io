import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


SCOPES_XML = """
<bpmn:subProcess id="sub">
  <bpmn:extensionElements>
    <zeebe:ioMapping>
      <zeebe:input source="=&quot;new&quot;" target="status" />   <!-- local status = "new" -->
    </zeebe:ioMapping>
  </bpmn:extensionElements>
  <bpmn:startEvent id="ss"/> ... <bpmn:serviceTask id="work"> type "scope-work", no mappings
</bpmn:subProcess>
<!-- after the sub-process: a task that waits, so the instance stays visible -->
"""

SCOPES_RUN = """
start {"processDefinitionId":"scopes","variables":{"status":"root-value"}}
job "scope-work" sees: {"status": "new"}

variables while the worker is busy
    status "root-value"   (process)
    status "new"          (scope 2251799813685385 = sub)

completion {"variables":{"status":"done","extra":1}}

variables after the sub-process
    status "root-value"   (process)
    status "done"         (scope 2251799813685385 = sub)
    extra  1              (process)
"""

OUT_MISS = """
<zeebe:output source="=paymentId" target="order.paymentId" />
<zeebe:output source="=receipt.number" target="receiptNo" />

start {"order":{"id":"A-8"}}, worker completes with {"status":"ok"}
    order      {"id":"A-8","paymentId":null}   (process)
    receiptNo  null                            (process)
    status     "ok"                            (task scope)
    no incident

<zeebe:input source="=order.customer.email" target="email" />
start {"order":{"id":"A-9"}}
    job sees: {"orderId": "A-9", "email": null, "order": {"id": "A-9"}}
    no incident
"""

MI_A = """
<zeebe:loopCharacteristics inputCollection="=items" inputElement="item" />   <!-- parallel, no output -->
items ["SKU-1","SKU-2","SKU-3"]; three jobs activated at once
completed in order SKU-3, SKU-1, SKU-2, each with {"reservationId":"R-<sku>","offer":"O-<sku>"}

process variables afterwards
    reservationId "R-SKU-2"
    offer         "O-SKU-2"
"""

MI_B = """
<zeebe:loopCharacteristics inputCollection="=items" inputElement="item"
    outputCollection="reservations" outputElement="=reservationId" />
same jobs, same completion order

    reservations  ["R-SKU-1","R-SKU-2","R-SKU-3"]   (process)
    reservationId "R-SKU-1"                         (scope of body instance 1)
    reservationId "R-SKU-2"                         (scope of body instance 2)
    reservationId "R-SKU-3"                         (scope of body instance 3)
    offer         "O-SKU-2"                         (process)
"""

MI_C = """
<bpmn:completionCondition>=numberOfCompletedInstances &gt;= 2</bpmn:completionCondition>
outputCollection="offers" outputElement="=offer"

completed SKU-3, then SKU-1  ->  the body completes
third job (SKU-2): completion 404
element instances:  r MULTI_INSTANCE_BODY COMPLETED
                    r SERVICE_TASK COMPLETED, TERMINATED, COMPLETED
    offers ["O-SKU-1",null,"O-SKU-3"]   (process)
"""

BID_ENV = """
# uniqueness is off by default; turned on for this experiment
CAMUNDA_PROCESSINSTANCECREATION_BUSINESSIDUNIQUENESSENABLED=true
"""

BID_RUN = """
POST /v2/process-instances {"processDefinitionId":"order6","businessId":"ORD-2026-0042"}
  200  2251799813685329
POST /v2/process-instances {"processDefinitionId":"order6","businessId":"ORD-2026-0042"}
  409  ALREADY_EXISTS: Expected to create instance of process with business id 'ORD-2026-0042',
       but an instance with this business id already exists for process definition 'order6'
POST /v2/process-instances {"processDefinitionId":"ship","businessId":"ORD-2026-0042"}
  200  (another process, so allowed)
businessId of 257 characters
  400  The provided businessId exceeds the limit of 256 characters.

POST /v2/process-instances/search {"filter":{"businessId":"ORD-2026-0042"}}
  order6  2251799813685329   parent -
  ship    2251799813685334   parent 2251799813685329   (called by order6, inherited the ID)
  ship    2251799813685339   parent -

after order6 2251799813685329 completed: a new order6 with ORD-2026-0042 -> 200
"""

BID_ASSIGN = """
# uniqueness ON
POST /v2/process-instances/{key}/business-id-assignment {"businessId":"ORD-2026-0043"}
  409  INVALID_STATE: ... business id assignment is not allowed while business id uniqueness is enabled

# uniqueness OFF (default)
first assignment                     204
second assignment                    409  ... but it already has a business id assigned
assignment to a called child         409  ... a business id can only be assigned to root process instances
child started before the assignment  businessId null
"""

SIZE_PY = """
def run(kb, n=300, threads=8):
    body = json.dumps({"processDefinitionId": "ship",
                       "variables": {"orderId": "A-1", "doc": "x" * (kb * 1024)}}).encode()
    ...  # 300 creates from 8 threads, measure time and latency of each
"""

SIZE_OUT = """
   1 KB per instance: 300 instances in   1.7 s =   177/s, median   42 ms, p95    76 ms
 100 KB per instance: 300 instances in   2.3 s =   132/s, median   58 ms, p95    98 ms
 500 KB per instance: 300 instances in   4.4 s =    68/s, median  112 ms, p95   181 ms
1000 KB per instance: 300 instances in   7.0 s =    43/s, median  184 ms, p95   271 ms
$ docker exec c8 du -sh /usr/local/camunda/data
1.5G	/usr/local/camunda/data
"""

PL = [
# 1 ─ Zmienne i zakresy
r"""
<h3>Zakresy na działającej instancji</h3>
<p>Reguły widoczności łatwo sprawdzić na procesie z podprocesem osadzonym. Podproces ma mapowanie wejściowe, które tworzy w nim lokalną zmienną <code>status</code>, a w środku jest zadanie serwisowe bez żadnych mapowań. Instancję uruchamiamy z własną zmienną <code>status</code> w zakresie głównym:</p>
""" + code('xml', SCOPES_XML) + code('text', SCOPES_RUN) + r"""
<ol>
<li><strong>Zmienna lokalna przesłania nadrzędną.</strong> Worker w podprocesie widzi <code>status</code> równe „new”, a nie „root-value”. Obie zmienne istnieją jednocześnie, każda w swoim zakresie.</li>
<li><strong>Wynik workera zatrzymuje się w najbliższym zakresie, który ma taką zmienną.</strong> Worker zwrócił <code>status</code> „done”, a ta wartość trafiła do podprocesu. Zmienna w zakresie głównym została nietknięta.</li>
<li><strong>Nowa zmienna wędruje do góry.</strong> <code>extra</code> nie istniała nigdzie, więc powstała w zakresie głównym.</li>
<li><strong>Po zakończeniu podprocesu jego zmienne przestają działać.</strong> Wyszukiwanie wciąż pokazuje „done” z kluczem zakresu podprocesu, ale dalsza część procesu widzi tylko „root-value”.</li>
</ol>
<p>W praktyce oznacza to, że mapowanie wejściowe na podprocesie jest prostym sposobem na odgrodzenie jego danych od reszty procesu. Wszystko, co dzieje się w środku pod tymi nazwami, zostaje w środku.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Wyszukiwanie pokazuje zmienne zakończonych zakresów</b></div><p>Wyszukiwanie zmiennych i Operate pokazują także zmienne z zakresów, które już się zakończyły. Gdy szukasz bieżącej wartości dla procesu, filtruj po kluczu zakresu równym kluczowi instancji. Inaczej dostaniesz kilka zmiennych o tej samej nazwie i łatwo wybrać nie tę.</p></aside>
""",
# 2 ─ Mapowania wejściowe i wyjściowe
r"""
<h3>Mapowanie, które nie znajduje źródła</h3>
<p>Mapowania liczą wyrażenia FEEL, a FEEL przy braku wartości zwraca null. Sprawdziliśmy, co to oznacza, gdy worker nie zwraca pola, które mapowanie wyjściowe zakłada, i gdy dane wejściowe nie mają oczekiwanej ścieżki:</p>
""" + code('text', OUT_MISS) + r"""
<table>
<thead><tr><th>Sytuacja</th><th>Wynik</th><th>Ryzyko</th></tr></thead>
<tbody>
<tr><td>wyjście ze ścieżką do istniejącego obiektu, brak źródła</td><td>pole dopisane z wartością null</td><td>obiekt wygląda na kompletny, a kolejne zadanie dostaje null</td></tr>
<tr><td>wyjście do nowej zmiennej, brak źródła</td><td>zmienna procesu z wartością null</td><td><code>is defined</code> zwraca false, ale zmienna widnieje w Operate</td></tr>
<tr><td>wejście ze ścieżki, której brak</td><td>worker dostaje null</td><td>błąd ujawnia się dopiero w kodzie workera albo w systemie zewnętrznym</td></tr>
<tr><td>wynik workera bez mapowania</td><td>zostaje w zakresie zadania</td><td>przy mapowaniach wyjściowych zmienne spoza listy znikają</td></tr>
</tbody>
</table>
<p>W żadnym z tych przypadków nie powstał incydent. Mapowania są wygodne, bo nie przerywają procesu z powodu brakującego pola, ale z tego samego powodu nie ostrzegają przed literówką w nazwie zmiennej zwracanej przez workera.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Pole wymagane sprawdzaj jawnie</b></div><p>Gdy pole jest wymagane do dalszego działania procesu, użyj w mapowaniu wyjściowym <code>assert</code> z modułu 5, na przykład <code>=assert(paymentId, paymentId != null, "brak paymentId")</code>. Sprawdziliśmy to: po zakończeniu joba bez <code>paymentId</code> zadanie dostało incydent <code>IO_MAPPING_ERROR</code> z komunikatem „paymentId missing”. Incydent pojawia się na zadaniu płatności, które zawiodło, a nie trzy kroki dalej. Komunikat zdradza też, jak silnik realizuje cel ze ścieżką: wszystkie mapowania wyjściowe składa w jedno wyrażenie, a <code>order.paymentId</code> zamienia na <code>context merge(order, {paymentId: ...})</code>.</p></aside>
""",
# 3 ─ Multi-instance i zmienne
r"""
<h3>Równoległe multi-instance w trzech wariantach</h3>
<p>Historię z ramki „Z życia projektu” odtworzyliśmy na trzech wariantach tego samego procesu. Worker rezerwuje trzy pozycje i zwraca <code>reservationId</code> oraz <code>offer</code>. Joby kończymy celowo w innej kolejności niż pozycje: SKU-3, SKU-1, SKU-2.</p>
""" + code('text', MI_A) + r"""
<p>Bez kolekcji wyjściowej każda instancja ciała zapisała swój wynik do tej samej zmiennej procesu, więc przetrwał tylko ostatni zakończony, SKU-2. Dwie rezerwacje zginęły bez żadnego błędu.</p>
""" + code('text', MI_B) + r"""
<p>Z kolekcją wyjściową wszystkie trzy wyniki są na liście, w kolejności pozycji, a nie zakończenia. Ciekawszy jest szczegół: Zeebe tworzy zmienną wskazaną w <code>outputElement</code> jako lokalną w każdej instancji ciała, więc <code>reservationId</code> zostało w środku. Zmienna <code>offer</code>, o której pętla nic nie wie, nadal wędrowała do procesu i nadal przetrwała tylko z ostatniego joba.</p>
""" + code('text', MI_C) + r"""
<ol>
<li><strong>Warunek zakończenia kończy ciało, gdy jest spełniony.</strong> Po dwóch zakończonych instancjach trzecia została przerwana, a jej job przestał istnieć.</li>
<li><strong>Spóźniony worker dostaje 404.</strong> Tak samo jak przy podwójnym zakończeniu z modułu 3; worker musi to przyjąć spokojnie.</li>
<li><strong>Lista wyników ma dziurę.</strong> Przerwana instancja zostawiła null na swojej pozycji, więc kod czytający <code>offers</code> musi to uwzględnić, na przykład filtrem <code>offers[item != null]</code>.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Lokalne jest tylko to, co wskazuje <code>outputElement</code></b></div><p>Kolekcja wyjściowa nie zamyka wszystkich wyników w instancjach ciała. Każda inna zmienna zwrócona przez workera dalej trafia do procesu i jest nadpisywana przez kolejne instancje. Jeśli worker zwraca kilka pól, zwracaj je jako jeden obiekt i wskaż go w <code>outputElement</code>, albo dodaj mapowania wyjściowe na zadaniu.</p></aside>
""",
# 4 ─ Business ID
r"""
<h3>Business ID na klastrze 8.10</h3>
<p>Unikalność jest domyślnie wyłączona. Włącza się ją jednym ustawieniem całego klastra:</p>
""" + code('text', BID_ENV) + r"""
<p>Z tak skonfigurowanym klastrem i dwoma procesami, <code>order6</code>, który wywołuje <code>ship</code> przez call activity, sprawdziliśmy wszystkie cechy z tej lekcji:</p>
""" + code('text', BID_RUN) + r"""
<ol>
<li><strong>Unikalność dotyczy jednego procesu.</strong> Drugi start <code>order6</code> z tym samym ID dostał 409, ale <code>ship</code> z tym samym ID wystartował bez przeszkód.</li>
<li><strong>Liczą się tylko aktywne instancje.</strong> Po zakończeniu pierwszej instancji <code>order6</code> ten sam numer zamówienia znów mógł rozpocząć proces.</li>
<li><strong>Dziecko dziedziczy ID i nie blokuje innych.</strong> Instancja <code>ship</code> wywołana z <code>order6</code> ma ten sam Business ID, a mimo to samodzielny start <code>ship</code> z tym ID przeszedł, bo unikalność dotyczy tylko instancji głównych.</li>
<li><strong>Limit 256 znaków jest sprawdzany przy starcie.</strong> Dłuższy identyfikator to błąd 400, więc instancja w ogóle nie powstaje.</li>
</ol>
<p>Przypisanie ID do działającej instancji ma swoje zasady, które łatwo przeoczyć:</p>
""" + code('text', BID_ASSIGN) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Unikalność wyklucza późniejsze przypisanie</b></div><p>Przy włączonej unikalności Business ID da się nadać tylko przy starcie instancji. Jeśli Twój projekt zakłada, że numer sprawy pojawia się później, na przykład po rejestracji w systemie zewnętrznym, musisz wybrać: albo unikalność, albo późniejsze przypisanie. Do tego dziecko uruchomione przed przypisaniem zostaje bez ID, bo przypisanie nie schodzi w dół.</p></aside>
""",
# 5 ─ Dobre praktyki dla danych procesu
r"""
<h3>Ile kosztuje duża zmienna</h3>
<p>Zasadę „trzymaj zmienne małe” warto raz zobaczyć w liczbach. Skrypt tworzy po 300 instancji krótkiego procesu z ośmiu wątków, za każdym razem z jedną zmienną tekstową innej wielkości:</p>
""" + code('python', SIZE_PY) + code('text', SIZE_OUT) + r"""
<table>
<thead><tr><th>Rozmiar zmiennej</th><th>Instancje na sekundę</th><th>Względem 1 KB</th></tr></thead>
<tbody>
<tr><td>1 KB</td><td>177</td><td>100%</td></tr>
<tr><td>100 KB</td><td>132</td><td>75%</td></tr>
<tr><td>500 KB</td><td>68</td><td>38%</td></tr>
<tr><td>1000 KB</td><td>43</td><td>24%</td></tr>
</tbody>
</table>
<p>Przy megabajcie na instancję ten sam klaster tworzy cztery razy mniej instancji na sekundę, a każde żądanie trwa ponad cztery razy dłużej. Katalog danych brokera po tych przebiegach zajmował 1,5 GB, choć łączna treść zmiennych to około 480 MB: dane trafiają do logu, do migawek stanu i dalej do magazynu odczytu. Na klastrze z replikacją każda kopia partycji przechowuje je jeszcze raz.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Proces niesie odwołanie, nie treść</b></div><p>Jeśli worker pobiera dokument z systemu zewnętrznego, niech zapisze go w magazynie plików i zwróci do procesu tylko identyfikator albo adres. Kolejne zadania pobiorą treść, gdy będzie im potrzebna. Proces pozostaje szybki, a dokument ma jedno źródło prawdy zamiast kopii w logu, migawkach i magazynie odczytu.</p></aside>
""",
]

EN = [
# 1
r"""
<h3>Scopes on a running instance</h3>
<p>The visibility rules are easy to check on a process with an embedded sub-process. The sub-process has an input mapping that creates a local variable <code>status</code> inside it, and inside there is a service task with no mappings. We start the instance with its own <code>status</code> variable in the root scope:</p>
""" + code('xml', SCOPES_XML) + code('text', SCOPES_RUN) + r"""
<ol>
<li><strong>A local variable shadows the outer one.</strong> The worker in the sub-process sees <code>status</code> as “new”, not “root-value”. Both variables exist at the same time, each in its own scope.</li>
<li><strong>The worker's result stops at the nearest scope that has that variable.</strong> The worker returned <code>status</code> “done”, and that value went into the sub-process. The root variable was left untouched.</li>
<li><strong>A new variable travels up.</strong> <code>extra</code> existed nowhere, so it was created in the root scope.</li>
<li><strong>Once the sub-process ends, its variables stop mattering.</strong> Search still shows “done” with the sub-process scope key, but the rest of the process sees only “root-value”.</li>
</ol>
<p>In practice, an input mapping on a sub-process is a simple way to fence its data off from the rest of the process. Whatever happens inside under those names stays inside.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Search shows variables of finished scopes</b></div><p>Variable search and Operate also show variables from scopes that have already finished. When you want the current value for the process, filter by a scope key equal to the instance key. Otherwise you get several variables with the same name and it is easy to pick the wrong one.</p></aside>
""",
# 2
r"""
<h3>A mapping that does not find its source</h3>
<p>Mappings evaluate FEEL expressions, and FEEL returns null when a value is missing. We checked what that means when a worker does not return a field the output mapping expects, and when input data lacks the expected path:</p>
""" + code('text', OUT_MISS) + r"""
<table>
<thead><tr><th>Situation</th><th>Result</th><th>Risk</th></tr></thead>
<tbody>
<tr><td>output with a path into an existing object, source missing</td><td>field added with value null</td><td>the object looks complete, and the next task gets null</td></tr>
<tr><td>output to a new variable, source missing</td><td>a process variable with value null</td><td><code>is defined</code> returns false, yet the variable shows in Operate</td></tr>
<tr><td>input from a path that does not exist</td><td>the worker gets null</td><td>the error surfaces only in worker code or an external system</td></tr>
<tr><td>a worker result without a mapping</td><td>stays in the task scope</td><td>with output mappings, variables not on the list disappear</td></tr>
</tbody>
</table>
<p>None of these cases raised an incident. Mappings are convenient because they do not stop the process over a missing field, but for the same reason they do not warn you about a typo in the name of a variable the worker returns.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Check required fields explicitly</b></div><p>When a field is required for the process to continue, use <code>assert</code> from module 5 in the output mapping, for example <code>=assert(paymentId, paymentId != null, "paymentId missing")</code>. We checked it: after a job completed without <code>paymentId</code>, the task got an <code>IO_MAPPING_ERROR</code> incident with the message “paymentId missing”. The incident appears on the payment task that failed, not three steps later. The message also reveals how the engine handles a target with a path: it combines all output mappings into one expression and turns <code>order.paymentId</code> into <code>context merge(order, {paymentId: ...})</code>.</p></aside>
""",
# 3
r"""
<h3>Parallel multi-instance in three variants</h3>
<p>We reproduced the story from the “From a real project” box with three variants of the same process. The worker reserves three items and returns <code>reservationId</code> and <code>offer</code>. We deliberately complete the jobs in a different order from the items: SKU-3, SKU-1, SKU-2.</p>
""" + code('text', MI_A) + r"""
<p>Without an output collection, each body instance wrote its result to the same process variable, so only the last one completed, SKU-2, survived. Two reservations were lost without any error.</p>
""" + code('text', MI_B) + r"""
<p>With an output collection all three results are in the list, in item order rather than completion order. The more interesting detail: Zeebe creates the variable named in <code>outputElement</code> as a local in each body instance, so <code>reservationId</code> stayed inside. The variable <code>offer</code>, which the loop knows nothing about, still travelled to the process and still survived only from the last job.</p>
""" + code('text', MI_C) + r"""
<ol>
<li><strong>The completion condition ends the body when it holds.</strong> After two completed instances the third was terminated, and its job ceased to exist.</li>
<li><strong>A late worker gets 404.</strong> The same as the double completion in module 3; the worker must take it calmly.</li>
<li><strong>The result list has a gap.</strong> The terminated instance left null in its position, so code reading <code>offers</code> must allow for it, for example with the filter <code>offers[item != null]</code>.</li>
</ol>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Only what <code>outputElement</code> names is local</b></div><p>An output collection does not keep all results inside the body instances. Any other variable the worker returns still goes to the process and is overwritten by the next instance. If the worker returns several fields, return them as one object and name it in <code>outputElement</code>, or add output mappings on the task.</p></aside>
""",
# 4
r"""
<h3>Business ID on an 8.10 cluster</h3>
<p>Uniqueness is off by default. One cluster-wide setting turns it on:</p>
""" + code('text', BID_ENV) + r"""
<p>With the cluster configured that way and two processes, <code>order6</code>, which calls <code>ship</code> through a call activity, we checked every property from this lesson:</p>
""" + code('text', BID_RUN) + r"""
<ol>
<li><strong>Uniqueness applies to one process.</strong> A second start of <code>order6</code> with the same ID got 409, but <code>ship</code> with the same ID started without trouble.</li>
<li><strong>Only active instances count.</strong> Once the first <code>order6</code> instance completed, the same order number could start the process again.</li>
<li><strong>A child inherits the ID and does not block others.</strong> The <code>ship</code> instance called from <code>order6</code> has the same Business ID, yet a standalone <code>ship</code> start with that ID went through, because uniqueness applies to root instances only.</li>
<li><strong>The 256-character limit is checked at start.</strong> A longer identifier is a 400 error, so the instance is never created.</li>
</ol>
<p>Assigning an ID to a running instance has its own rules, which are easy to miss:</p>
""" + code('text', BID_ASSIGN) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Uniqueness rules out later assignment</b></div><p>With uniqueness on, a Business ID can only be set when the instance starts. If your project expects the case number to appear later, for example after registration in an external system, you have to choose: uniqueness or later assignment. In addition, a child started before the assignment stays without an ID, because assignment does not flow down.</p></aside>
""",
# 5
r"""
<h3>What a large variable costs</h3>
<p>The rule “keep variables small” is worth seeing in numbers once. The script creates 300 instances of a short process from eight threads, each time with one text variable of a different size:</p>
""" + code('python', SIZE_PY) + code('text', SIZE_OUT) + r"""
<table>
<thead><tr><th>Variable size</th><th>Instances per second</th><th>Relative to 1 KB</th></tr></thead>
<tbody>
<tr><td>1 KB</td><td>177</td><td>100%</td></tr>
<tr><td>100 KB</td><td>132</td><td>75%</td></tr>
<tr><td>500 KB</td><td>68</td><td>38%</td></tr>
<tr><td>1000 KB</td><td>43</td><td>24%</td></tr>
</tbody>
</table>
<p>At one megabyte per instance the same cluster creates four times fewer instances per second, and each request takes more than four times longer. After these runs the broker data folder took 1.5 GB, although the variables totalled about 480 MB: the data goes into the log, into state snapshots and on into the read store. On a replicated cluster every partition copy stores it again.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The process carries a reference, not the content</b></div><p>If a worker fetches a document from an external system, have it store the document in a file store and return only an identifier or URL to the process. Later tasks fetch the content when they need it. The process stays fast, and the document has one source of truth instead of copies in the log, snapshots and read store.</p></aside>
""",
]
