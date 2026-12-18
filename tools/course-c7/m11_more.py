import html, re


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


def extra(h):
    """Reading minutes of an addition (same formula as the Camunda 8 course, no minimum)."""
    if not h:
        return 0
    words = len(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).split())
    return round(words / 90 + h.count('<pre>') * 1.5)


HIT_OUT = """
rules: "VIP", -  -> 15 ;  -, >= 1000 -> 5 ;  -, - -> 0      (inputs customerType string, amount double)
POST /engine-rest/decision-definition/key/<key>/evaluate

FIRST      VIP 2000: [{'discount': 15}]                                   STD 100: [{'discount': 0}]
UNIQUE     VIP 2000: 500 Cannot evaluate decision disc_unique:1:...: Exception while evaluating
                     decision with key 'null'                             STD 100: [{'discount': 0}]
           log: DMN-03001 Hit policy 'UNIQUE' only allows a single rule to match. Actually match rules: ...
COLLECT    VIP 2000: [{'discount': 15}, {'discount': 5}, {'discount': 0}]
RULE ORDER VIP 2000: [{'discount': 15}, {'discount': 5}, {'discount': 0}]
ANY        VIP 2000: 500 ... log: DMN-03002 Hit policy 'ANY' only allows multiple matching rules with equal output.
COLLECT SUM VIP 2000: [{'discount': 20}]
UNIQUE without the default rule, STD 100: []

decision without camunda:historyTimeToLive:
500 ENGINE-22004 Unable to transform DMN resource 'disc_nottl.dmn'.
log: DMN-02016 ... ENGINE-12018 History Time To Live (TTL) cannot be null.
"""

TYPES_OUT = """
FIRST table, amount typeRef="double":
{"customerType": "STD", "amount": 1500}                                -> [{'discount': 5}]
{"customerType": "STD", "amount": "1500"}                              -> [{'discount': 5}]
{"customerType": "STD", "amount": {"value": "1500", "type": "String"}} -> [{'discount': 5}]
{"customerType": "STD"}                       (no amount)              -> [{'discount': 0}]
{"customerType": "STD", "amount": null}                                -> [{'discount': 0}]
{"customerType": "vip", "amount": 10}                                  -> [{'discount': 0}]

orderDate typeRef="date", rule < date("2026-12-01") -> late=true, otherwise false:
orderDate = Date 2026-11-15T10:00:00.000+0000            -> [{'late': False}]      (!)
orderDate = "2026-11-15T10:00:00"                        -> [{'late': False}]      (!)
orderDate = "2026-11-15"   -> 500 ... log: DMN-01005 Invalid value '2026-11-15' for clause with type 'date'.
rule note: contains(?, "urgent"), note="very urgent"     -> [{'late': True}]

same table with the rule < date and time("2026-12-01T00:00:00"):
orderDate = Date 2026-11-15T10:00:00.000+0000            -> [{'late': True}]
orderDate = "2026-11-15T10:00:00"                        -> [{'late': True}]
"""

BRT_XML = """
<bpmn:businessRuleTask id="x" camunda:decisionRef="disc_first"
                       camunda:mapDecisionResult="singleEntry" camunda:resultVariable="res"/>
"""

BRT_OUT = """
decision      mapDecisionResult  result variable "res" (VIP, 2000)
disc_first    singleEntry        Integer 15
disc_first    singleResult       Object  {"discount":15}
disc_first    collectEntries     Object  [15]
disc_first    resultList         Object  [{"discount":15}]
disc_collect  singleEntry        start fails: ENGINE-22001 The decision result mapper
                                 'SingleEntryDecisionResultMapper{}' failed to process '[{discount=Value '15' ...
disc_collect  singleResult       start fails: ENGINE-22001 ... 'SingleResultDecisionResultMapper{}' ...
disc_collect  collectEntries     Object  [15,5,0]
disc_collect  resultList         Object  [{"discount":15},{"discount":5},{"discount":0}]
disc_nomatch  singleEntry        no match -> Null
decisionRef="does_not_exist"     start fails: no decision definition deployed with key 'does_not_exist'
"""

HIST_OUT = """
GET /history/decision-instance?processInstanceId=...&includeInputs=true&includeOutputs=true
disc_first activity x inputs [('customerType', 'VIP'), ('amount', 2000.0)]
           outputs [(None, 'r0', 15)] removalTime None
"""

CMMN_OUT = """
deploy case.cmmn (case "claim": human task "review", human task "expert" with manual activation) -> 200
POST /engine-rest/case-definition/key/claim/create {"businessKey":"CASE-1"}
case executions:  plan casePlanModel active | pi1 humanTask active | pi2 humanTask enabled
tasks: ['Review claim']
CMMN tables: act_hi_caseactinst act_hi_caseinst act_re_case_def act_ru_case_execution act_ru_case_sentry_part
"""

PL = [
# 1 Silnik DMN i tabele decyzyjne
f"""
<h3>Polityki trafień na tej samej tabeli</h3>
<p>Ta sama tabela zniżek z trzema regułami, wdrożona z różnymi politykami trafień i wywołana przez REST:</p>
{code("text", HIT_OUT)}
<p>FIRST, COLLECT i RULE ORDER zachowały się zgodnie z definicją, a COLLECT z agregacją SUM zsumował wszystkie trzy wiersze do 20. Naruszenie UNIQUE i ANY skończyło się błędem 500, ale odpowiedź REST mówi tylko o kluczu „null”. Prawdziwą przyczynę, czyli numery pasujących reguł, widać dopiero w logu serwera jako DMN-03001 albo DMN-03002. Tabela UNIQUE bez reguły domyślnej zwróciła pustą listę, bez błędu.</p>
<p>Decyzja bez <code>camunda:historyTimeToLive</code> też nie wdrożyła się, a komunikat REST był równie ogólny („Unable to transform DMN resource”). Wymóg TTL z modułu 2 obejmuje więc także DMN, a przy błędach wdrożenia DMN warto od razu zajrzeć do logu.</p>
""",
# 2 FEEL, JUEL i typy
f"""
<h3>Konwersja typów i pułapka typu date</h3>
{code("text", TYPES_OUT)}
<p>Wejście z <code>typeRef="double"</code> przyjęło napis „1500” i porównało go jak liczbę, bo C7 konwertuje wartości do typu kolumny przed oceną reguł. Brak zmiennej i wartość null nie dały błędu, tylko brak dopasowania, więc zadziałała reguła domyślna. Porównanie napisów rozróżnia wielkość liter: „vip” nie pasuje do „VIP”.</p>
<p>Najważniejsza obserwacja dotyczy dat. W C7 <code>typeRef="date"</code> oznacza datę z czasem, a nie samą datę FEEL. Reguła <code>&lt; date("2026-12-01")</code> porównuje więc datę z czasem z samą datą, takie porównanie nie daje prawdy, reguła nie pasuje i bez żadnego błędu wygrywa wiersz domyślny. Zamówienie z 15 listopada zostało uznane za nieopóźnione. Po zmianie reguły na <code>date and time("2026-12-01T00:00:00")</code> wynik był poprawny. Napis z samą datą jest przy tym typie odrzucany błędem DMN-01005.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Reguła domyślna ukrywa błędy typów</b></div><p>Wiersz „w pozostałych przypadkach” sprawia, że każde nieudane porównanie wygląda jak poprawny wynik. Testuj tabele z datami na przypadkach po obu stronach granicy, a w C7 porównuj daty przez <code>date and time(...)</code>.</p></aside>
""",
# 3 Business rule task
f"""
<h3>mapDecisionResult na tabeli z jednym i z wieloma wynikami</h3>
{code("xml", BRT_XML)}
{code("text", BRT_OUT)}
<p>Tylko <code>singleEntry</code> zapisał wynik jako wartość prostą (Integer). Pozostałe sposoby mapowania zapisały obiekty JSON, które w bazie lądują w tablicy bajtów i nie nadają się do zapytań po wartości (moduł 5). Jeśli wynik decyzji ma być potem filtrowany w Tasklist albo w raportach, najlepiej używać <code>singleEntry</code> albo przepisać wynik do zmiennych prostych mapowaniem wyjścia.</p>
<p>Przy tabeli COLLECT, która zwróciła trzy wiersze, <code>singleEntry</code> i <code>singleResult</code> wycofały start z błędem ENGINE-22001. To dobra wiadomość, bo zmiana polityki trafień w tabeli nie przejdzie po cichu. Brak dopasowania przy <code>singleEntry</code> dał natomiast zmienną typu Null, a nie błąd, więc proces musi sam obsłużyć brak wyniku. Brak wdrożonej decyzji wychodzi dopiero przy wykonaniu, tak jak przy call activity w module 2.</p>
""",
# 4 Historia decyzji
f"""
<h3>Co zapisuje historia jednej ewaluacji</h3>
{code("text", HIST_OUT)}
<p>Wpis historii zawiera wejścia z wartościami (kwota zapisana już jako Double, po konwersji do typu kolumny), identyfikator pasującej reguły <code>r0</code> i wynik. To wystarcza, żeby po miesiącach odpowiedzieć na pytanie, dlaczego klient dostał taką zniżkę, pod warunkiem że reguły mają czytelne identyfikatory i opisy. Domyślne identyfikatory w rodzaju <code>DecisionRule_1x2y3z</code> z Modelera niewiele powiedzą.</p>
<p><code>removalTime</code> jest pusty, bo instancja procesu jeszcze trwa. Przy domyślnej strategii czas usunięcia liczony jest od końca instancji, więc historia decyzji w trwającym procesie nie zostanie wyczyszczona, nawet jeśli TTL decyzji jest krótki.</p>
""",
# 5 CMMN
f"""
<h3>CMMN nadal działa w 7.24</h3>
{code("text", CMMN_OUT)}
<p>Prosty przypadek z dwoma zadaniami wdrożył się i uruchomił na 7.24.0. Zadanie bez reguły ręcznej aktywacji od razu stało się aktywne i trafiło na listę zadań, a zadanie z <code>manualActivationRule</code> czeka w stanie enabled, aż ktoś je uruchomi przez <code>CaseService</code> albo REST. Silnik ma do tego osobne tabele <code>ACT_RU_CASE_*</code> i <code>ACT_HI_CASE*</code>.</p>
<p>Działający silnik to jednak nie wszystko. Camunda 8 nie obsługuje CMMN, a narzędzia migracji z modułu o przejściu na C8 go nie przenoszą, więc każdy przypadek CMMN to przy migracji przeprojektowanie na BPMN.</p>
""",
]

EN = [
# 1
f"""
<h3>Hit policies on the same table</h3>
<p>The same discount table with three rules, deployed with different hit policies and called through REST:</p>
{code("text", HIT_OUT)}
<p>FIRST, COLLECT and RULE ORDER behaved as defined, and COLLECT with SUM aggregation added all three rows up to 20. Violating UNIQUE and ANY ended with a 500 error, but the REST response only mentions a key "null". The real cause, the numbers of the matching rules, appears only in the server log as DMN-03001 or DMN-03002. A UNIQUE table without a default rule returned an empty list, without error.</p>
<p>A decision without <code>camunda:historyTimeToLive</code> did not deploy either, and the REST message was just as vague ("Unable to transform DMN resource"). The TTL requirement from module 2 therefore covers DMN too, and with DMN deployment errors it pays to look at the log straight away.</p>
""",
# 2
f"""
<h3>Type conversion and the date type trap</h3>
{code("text", TYPES_OUT)}
<p>An input with <code>typeRef="double"</code> accepted the string "1500" and compared it as a number, because C7 converts values to the column type before evaluating rules. A missing variable and a null value gave no error, only no match, so the default rule applied. String comparison is case-sensitive: "vip" does not match "VIP".</p>
<p>The key observation concerns dates. In C7 <code>typeRef="date"</code> means a date with time, not a FEEL date. The rule <code>&lt; date("2026-12-01")</code> therefore compares a date-time with a plain date, such a comparison never yields true, the rule does not match, and the default row wins without any error. An order from 15 November was judged not late. After changing the rule to <code>date and time("2026-12-01T00:00:00")</code>, the result was correct. A string with a date only is rejected for this type with error DMN-01005.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>A default rule hides type errors</b></div><p>An "otherwise" row makes every failed comparison look like a valid result. Test tables with dates on cases on both sides of the boundary, and in C7 compare dates with <code>date and time(...)</code>.</p></aside>
""",
# 3
f"""
<h3>mapDecisionResult on a table with one and with many results</h3>
{code("xml", BRT_XML)}
{code("text", BRT_OUT)}
<p>Only <code>singleEntry</code> stored the result as a primitive value (Integer). The other mappings stored JSON objects, which land in the byte array table and cannot be queried by value (module 5). If the decision result is later filtered in Tasklist or reports, prefer <code>singleEntry</code> or copy the result into primitive variables with an output mapping.</p>
<p>With the COLLECT table, which returned three rows, <code>singleEntry</code> and <code>singleResult</code> rolled back the start with error ENGINE-22001. That is good news, because a change of hit policy in the table will not slip through silently. No match with <code>singleEntry</code>, on the other hand, gave a Null variable rather than an error, so the process must handle a missing result itself. A decision that is not deployed shows up only at run time, as with call activities in module 2.</p>
""",
# 4
f"""
<h3>What history stores for one evaluation</h3>
{code("text", HIST_OUT)}
<p>The history entry contains the inputs with their values (the amount already stored as a Double, after conversion to the column type), the id of the matching rule <code>r0</code> and the result. That is enough to answer, months later, why a customer got a given discount, provided the rules have readable ids and descriptions. Default ids such as <code>DecisionRule_1x2y3z</code> from the Modeler say little.</p>
<p><code>removalTime</code> is empty because the process instance is still running. With the default strategy the removal time is computed from the end of the instance, so decision history in a running process will not be cleaned up, even if the decision's TTL is short.</p>
""",
# 5
f"""
<h3>CMMN still works in 7.24</h3>
{code("text", CMMN_OUT)}
<p>A simple case with two tasks deployed and started on 7.24.0. The task without a manual activation rule became active at once and appeared in the task list, while the task with <code>manualActivationRule</code> waits in the enabled state until someone starts it through <code>CaseService</code> or REST. The engine has separate tables for this, <code>ACT_RU_CASE_*</code> and <code>ACT_HI_CASE*</code>.</p>
<p>A working engine is not the whole story, though. Camunda 8 does not support CMMN, and the migration tools from the module on moving to C8 do not carry it over, so every CMMN case means a redesign in BPMN during migration.</p>
""",
]
