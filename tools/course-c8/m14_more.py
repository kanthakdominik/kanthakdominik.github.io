import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


EVAL_SH = """
curl -H 'Content-Type: application/json' localhost:8080/v2/decision-definitions/evaluation \\
  -d '{"decisionDefinitionId":"discount",
       "variables":{"customerType":"business","orderValue":1000}}'
"""

FIRST_OUT = """
discount {"customerType": "business", "orderValue": 1000}    -> 0.1   matched rule [1]
discount {"customerType": "business", "orderValue": 999.99}  -> 0.05  matched rule [2]
discount {"customerType": "private",  "orderValue": 50}      -> 0     matched rule [4]
discount {"customerType": "gov",      "orderValue": 5000}    -> 0     matched rule [4]
discount {"customerType": "business"}                        -> 0     matched rule [4]
discount {"customerType": "business", "orderValue": "1000"}  -> 0     matched rule [4]
"""

UNIQUE_OUT = """
discountU  {"customerType":"business","orderValue":1000} -> null, failureMessage:
  Expected to evaluate decision 'discountU', but multiple values aren't allowed for
  UNIQUE hit policy. found: 'List(Map(discount -> 0.10), Map(discount -> 0))'   rules [1, 4]

discountU2 (row 4 = not("business", "private"), row 5 = "private" and < 1000)
  {"customerType":"business","orderValue":1000}   -> 0.1   rule [1]
  {"customerType":"gov","orderValue":10}           -> 0     rule [4]
  {"customerType":"business","orderValue":"1000"}  -> null  no rule matched
"""

SHAPES_OUT = """
multiOut    (UNIQUE, 2 outputs)  score 640   -> {"riskClass":"B","limit":5000}
collectList (COLLECT)            amount 7000 -> ["manager","director","clerk"]
collectSum  (COLLECT SUM)        amount 7000 -> 40
ruleOrder   (RULE ORDER)         amount 7000 -> ["clerk","manager"]
collectList                      amount 300  -> ["clerk"]
collectList / collectSum / ruleOrder, amount -5 (nothing matches) -> null
"""

DRD_OUT = """
POST /v2/decision-definitions/evaluation {"decisionDefinitionId":"credit",
  "variables":{"income":90000,"debts":5000,"amount":15000}}
output true
  score  LITERAL_EXPRESSION  output 800   inputs []
  risk   DECISION_TABLE      output "A"   inputs [('Score', '800')]                      rules [3]
  credit DECISION_TABLE      output true  inputs [('Risk class', '"A"'), ('Amount', '15000')]  rules [1]

the same without "debts":
  credit -> output null, no failure; score, risk and credit matched no rules
"""

DRD_XML = """
<decision id="score" name="Score">
  <literalExpression><text>min([max([income / 100 - debts / 50, 0]), 900])</text></literalExpression>
</decision>
<decision id="risk" name="Risk class">
  <informationRequirement><requiredDecision href="#score" /></informationRequirement>
  <decisionTable hitPolicy="UNIQUE">
    <input label="Score"><inputExpression typeRef="number"><text>score</text></inputExpression></input>
    ...
</decision>
<decision id="credit" name="Credit decision">
  <informationRequirement><requiredDecision href="#risk" /></informationRequirement>
  <decisionTable hitPolicy="UNIQUE">
    <input label="Risk class"><inputExpression typeRef="string"><text>risk</text></inputExpression></input>
    ...
</decision>
"""

BIND_OUT = """
process m14-dep with bindingType="deployment", deployed without fee.dmn
  -> 400 Expected to find decision with id 'fee' in current deployment ...
process m14-dep deployed together with fee.dmn v1 (fee = 5)

                              m14-dep (deployment)   m14-latest (latest)
before fee v2 is deployed     fee = 5                fee = 5
after fee v2 (fee = 7)        fee = 5                fee = 7
"""

INC_OUT = """
discountU from a process (overlapping rules):
  incident r DECISION_EVALUATION_ERROR Expected to evaluate decision 'discountU', but multiple
  values aren't allowed for UNIQUE hit policy. found: 'List(Map(discount -> 0.10), Map(discount -> 0))'
decisionId="noSuchDecision":
  incident r CALLED_DECISION_ERROR Expected to evaluate decision 'noSuchDecision', but no
  decision found for id 'noSuchDecision'
"""

AUDIT_OUT = """
POST /v2/decision-instances/search {"filter":{"decisionDefinitionId":"discountU"}}
totalItems 2
{"decisionDefinitionType": "DECISION_TABLE", "decisionDefinitionVersion": 1,
 "processInstanceKey": "-1", "result": "null", "state": "FAILED"}
"""

PL = [
# 1
f"""
<h3>Sprawdzone: ta sama reguła w bramkach i w tabeli</h3>
<p>Żeby porównanie nie było teoretyczne, warto zobaczyć, jak tabela rabatu z następnej lekcji odpowiada na pytania bez żadnego procesu. Camunda 8.10 pozwala wyliczyć wdrożoną decyzję jednym wywołaniem REST, więc analityk może sprawdzić tabelę, zanim ktokolwiek zmieni model procesu.</p>
{code('bash', EVAL_SH)}
<p>Odpowiedź zawiera nie tylko wynik, ale też listę wyliczonych decyzji, wartości wejść i numery dopasowanych reguł. To jest właśnie przewaga tabeli nad trzema bramkami z rzędu: na pytanie „dlaczego ta sprawa dostała 5%?” odpowiada sam silnik, wskazując wiersz tabeli. Przy bramkach trzeba by odtwarzać ścieżkę tokenu w Operate i porównywać warunki z wartościami zmiennych.</p>
<table><thead><tr><th>Pytanie audytora</th><th>Bramki w procesie</th><th>Tabela DMN</th></tr></thead><tbody>
<tr><td>Która reguła zadecydowała?</td><td>trzeba odtworzyć ścieżkę i warunki</td><td>numer dopasowanej reguły w wyniku</td></tr>
<tr><td>Jakie były dane wejściowe?</td><td>zmienne instancji w chwili przejścia</td><td>wartości wejść zapisane przy wyliczeniu</td></tr>
<tr><td>Jak zmienić próg?</td><td>nowa wersja procesu</td><td>nowa wersja tabeli, proces bez zmian</td></tr>
<tr><td>Jak sprawdzić zmianę przed wdrożeniem?</td><td>test procesu</td><td>wyliczenie decyzji przez API na przykładach</td></tr>
</tbody></table>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Endpoint wyliczania jako narzędzie analityka</b></div><p>Kilka przykładów zapisanych jako pliki JSON i skrypt, który wysyła je do <code>/v2/decision-definitions/evaluation</code>, wystarczą, żeby właściciel tabeli sam sprawdzał swoje zmiany na środowisku testowym. To często pierwszy krok do tego, by tabela naprawdę należała do biznesu.</p></aside>
""",
# 2
f"""
<h3>Sprawdzone: polityka First i przypadki brzegowe</h3>
<p>Wdrożyłem tabelę rabatu z tej lekcji w dwóch wersjach: z polityką First i z polityką Unique. Najpierw First, z wierszem domyślnym na końcu:</p>
{code('text', FIRST_OUT)}
<p>Granice zachowują się zgodnie z testami w komórkach: dokładnie 1000 trafia do reguły 1, 999,99 do reguły 2. Dwa ostatnie wiersze pokazują jednak pułapkę, której nie widać w samej tabeli. Gdy brakuje wartości zamówienia albo przychodzi ona jako tekst <code>"1000"</code> zamiast liczby, żadna reguła z warunkiem na kwotę nie pasuje i wygrywa wiersz domyślny. Silnik nie zgłasza błędu typu, mimo że kolumna ma <code>typeRef="number"</code>. Klient firmowy z dużym zamówieniem dostaje po cichu 0% rabatu.</p>
<h3>Polityka Unique: nakładanie i poprawiona tabela</h3>
{code('text', UNIQUE_OUT)}
<p>Tabela Unique z pustym wierszem domyślnym rzeczywiście się nie wylicza: silnik podaje, które dwie reguły pasowały (1 i 4). Poprawiona wersja, w której wiersz domyślny ma warunek <code>not("business", "private")</code>, a osobny wiersz obsługuje małe zamówienia prywatne, działa. Ciekawe jest zachowanie przy kwocie jako tekście: tu nie ma wiersza „pasuje zawsze”, więc wynik to <code>null</code>, a nie 0. Polityka Unique z pełnym pokryciem przypadków ujawnia złe dane, a polityka First z wierszem domyślnym je ukrywa.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Wiersz domyślny połyka złe dane</b></div><p>Wiersz z samymi myślnikami odpowiada nie tylko na „pozostałe przypadki biznesowe”, ale też na brakujące i źle sformatowane wejścia. Jeśli to niebezpieczne, sprawdzaj dane przed decyzją albo dodaj w tabeli wiersz, który dla <code>null</code> zwraca wyraźną wartość, na przykład <code>"INVALID"</code>, i obsłuż ją w procesie.</p></aside>
""",
# 3
f"""
<h3>Sprawdzone: łańcuch decyzji kredytowej</h3>
<p>Przykład z tej lekcji zbudowałem jako trzy decyzje: wyrażenie literalne liczące ocenę punktową z dochodu i zadłużenia, tabelę klasy ryzyka zależną od oceny i tabelę decyzji kredytowej zależną od klasy ryzyka i kwoty.</p>
{code('xml', DRD_XML)}
<p>Wynik wymaganej decyzji jest dostępny w decyzji nadrzędnej pod identyfikatorem decyzji wymaganej, dlatego tabela kredytowa ma wejście <code>risk</code>, a tabela ryzyka wejście <code>score</code>. Wyliczyłem decyzję na szczycie przez API:</p>
{code('text', DRD_OUT)}
<p>Odpowiedź zawiera wszystkie trzy decyzje w kolejności wyliczenia, każdą z wynikiem, wejściami i dopasowanymi regułami. Dla audytu to bardzo wygodne: widać, że kredyt został przyznany, bo klasa ryzyka to A, a A wynikało z oceny 800.</p>
<p>Drugie wywołanie pokazuje słaby punkt łańcucha. Bez zmiennej <code>debts</code> wyrażenie literalne dało <code>null</code>, tabela ryzyka nie dopasowała żadnej reguły, a tabela kredytowa też nie, więc cała decyzja zwróciła <code>null</code> bez komunikatu o błędzie. Proces, który sprawdza <code>approved = true</code>, potraktuje to jak odmowę, a proces z warunkiem <code>approved = false</code> dostanie incydent przy bramce. Brakujące wejście trzeba więc obsłużyć jawnie: w wyrażeniu (<code>if debts = null then ... </code>) albo w procesie przed wywołaniem decyzji.</p>
""",
# 4
f"""
<h3>Sprawdzone: kształt wyniku</h3>
<p>Tekst wyżej mówi, że kształt wyniku zależy od tabeli. Wdrożyłem cztery małe tabele i wyliczyłem je z tymi samymi danymi:</p>
{code('text', SHAPES_OUT)}
<p>Kontekst przy dwóch wyjściach, lista przy Collect i Rule order, liczba przy Collect z sumą: zgodnie z opisem. Zaskakuje ostatni wiersz: gdy nic nie pasuje, także Collect i Rule order zwracają <code>null</code>, a nie pustą listę. Wyrażenie w procesie w rodzaju <code>count(result) &gt; 0</code> trzeba więc pisać ostrożnie, na przykład <code>count(if result = null then [] else result) &gt; 0</code>.</p>
<h3>Sprawdzone: bindingType i incydenty</h3>
<p>Porównałem dwa procesy wywołujące tę samą decyzję opłaty: jeden z <code>bindingType="deployment"</code>, wdrożony razem z wersją 1 tabeli, drugi z domyślnym <code>latest</code>. Potem wdrożyłem wersję 2 tabeli z inną opłatą.</p>
{code('text', BIND_OUT)}
<p>Wynik odpowiada opisowi: proces z wiązaniem do wdrożenia został przy regułach, z którymi go wdrożono, a proces z <code>latest</code> od razu użył nowej wersji. Wiązanie do wdrożenia daje też kontrolę przy wdrażaniu, bo proces bez decyzji w tym samym wdrożeniu zostaje odrzucony. Dwa incydenty z tabeli w następnej lekcji wyglądają w praktyce tak:</p>
{code('text', INC_OUT)}
""",
# 5
f"""
<h3>Testy decyzji wprost na API</h3>
<p>Przypadki testowe z tej lekcji da się sprawdzić bez procesu i bez Javy, tym samym endpointem wyliczania. Wystarczy lista przypadków z oczekiwanym wynikiem i numerem reguły, a skrypt porównuje je z odpowiedzią. Wyniki z poprzednich lekcji tego modułu układają się w taki właśnie zestaw:</p>
<table><thead><tr><th>Przypadek</th><th>Wejście</th><th>Oczekiwany wynik</th><th>Co wykrywa</th></tr></thead><tbody>
<tr><td>dokładnie na progu</td><td>business, 1000</td><td>0.10, reguła 1</td><td>pomyłkę <code>&gt;</code> zamiast <code>&gt;=</code></td></tr>
<tr><td>tuż pod progiem</td><td>business, 999.99</td><td>0.05, reguła 2</td><td>przesunięty próg</td></tr>
<tr><td>nieznany typ klienta</td><td>gov, 5000</td><td>0, reguła domyślna</td><td>lukę w tabeli</td></tr>
<tr><td>brak wejścia</td><td>business, brak kwoty</td><td>świadomie ustalona wartość</td><td>ciche połykanie danych</td></tr>
<tr><td>zły typ wejścia</td><td>business, "1000"</td><td>świadomie ustalona wartość</td><td>dane z formularza jako tekst</td></tr>
</tbody></table>
<p>Dwa ostatnie wiersze są najważniejsze, bo właśnie tam tabela z modułu zachowała się inaczej, niż sugerowały jej kolumny. Test, który je pokrywa, zmusza zespół do decyzji, co ma się dziać ze złymi danymi, zamiast zostawiać to wierszowi domyślnemu.</p>
<h3>Ślad w wyszukiwaniu decyzji</h3>
<p>Każde wyliczenie zostawia rekord w secondary storage, także to wywołane przez API poza procesem. Dla wywołania tabeli Unique z nakładającymi się regułami rekord wygląda tak:</p>
{code('text', AUDIT_OUT)}
<p>Wyliczenie spoza procesu ma <code>processInstanceKey</code> równe -1, a nieudane ma stan <code>FAILED</code>. Wyszukiwanie po <code>state: FAILED</code> dla danej decyzji to prosty alarm: tabela, która zaczęła się nie wyliczać po zmianie, wyjdzie tu szybciej niż w incydentach procesów, które ją wywołują rzadko.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Historia decyzji</b></div><p>W C7 wyliczenia trafiały do tabel historii <code>ACT_HI_DECINST</code>, <code>ACT_HI_DEC_IN</code> i <code>ACT_HI_DEC_OUT</code>, zależnie od poziomu historii. W C8 zapisuje je eksporter do secondary storage, a czyta się je przez <code>/v2/decision-instances/search</code> albo w Operate.</p></aside>
""",
]

EN = [
# 1
f"""
<h3>Checked: the same rule in gateways and in a table</h3>
<p>To keep the comparison from being theoretical, it helps to see how the discount table from the next lesson answers questions without any process. Camunda 8.10 can evaluate a deployed decision with a single REST call, so an analyst can check the table before anyone changes the process model.</p>
{code('bash', EVAL_SH)}
<p>The response contains not only the result but also the list of evaluated decisions, the input values and the numbers of the matched rules. That is the advantage of a table over three gateways in a row: the question "why did this case get 5%?" is answered by the engine itself, pointing at a row of the table. With gateways you would have to reconstruct the token's path in Operate and compare conditions with variable values.</p>
<table><thead><tr><th>Auditor's question</th><th>Gateways in the process</th><th>DMN table</th></tr></thead><tbody>
<tr><td>Which rule decided?</td><td>reconstruct the path and conditions</td><td>the matched rule number in the result</td></tr>
<tr><td>What were the inputs?</td><td>instance variables at the moment of passing</td><td>input values recorded with the evaluation</td></tr>
<tr><td>How do I change a threshold?</td><td>a new process version</td><td>a new table version, the process unchanged</td></tr>
<tr><td>How do I check a change before deployment?</td><td>a process test</td><td>evaluate the decision over the API on examples</td></tr>
</tbody></table>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The evaluation endpoint as an analyst's tool</b></div><p>A few examples saved as JSON files and a script that sends them to <code>/v2/decision-definitions/evaluation</code> are enough for the table owner to check their own changes on a test environment. It is often the first step towards the table really belonging to the business.</p></aside>
""",
# 2
f"""
<h3>Checked: the First policy and edge cases</h3>
<p>I deployed the discount table from this lesson in two versions: with the First policy and with the Unique policy. First, with the default row at the end:</p>
{code('text', FIRST_OUT)}
<p>The boundaries behave according to the tests in the cells: exactly 1000 goes to rule 1, 999.99 to rule 2. The last two rows, however, show a trap that is not visible in the table itself. When the order value is missing or arrives as the text <code>"1000"</code> instead of a number, no rule with a condition on the amount matches and the default row wins. The engine reports no type error, even though the column has <code>typeRef="number"</code>. A business customer with a large order silently gets a 0% discount.</p>
<h3>The Unique policy: overlap and a fixed table</h3>
{code('text', UNIQUE_OUT)}
<p>A Unique table with an empty default row indeed fails to evaluate: the engine reports which two rules matched (1 and 4). The fixed version, where the default row has the condition <code>not("business", "private")</code> and a separate row handles small private orders, works. The behaviour with the amount as text is interesting: there is no "always matches" row here, so the result is <code>null</code>, not 0. A Unique policy with full coverage of cases reveals bad data, while a First policy with a default row hides it.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The default row swallows bad data</b></div><p>A row of dashes answers not only "all other business cases" but also missing and badly formatted inputs. If that is dangerous, check the data before the decision, or add a row that returns a clear value for <code>null</code>, for example <code>"INVALID"</code>, and handle it in the process.</p></aside>
""",
# 3
f"""
<h3>Checked: a credit decision chain</h3>
<p>I built the example from this lesson as three decisions: a literal expression computing a score from income and debts, a risk class table depending on the score, and a credit decision table depending on the risk class and the amount.</p>
{code('xml', DRD_XML)}
<p>The result of a required decision is available in the dependent decision under the required decision's id, which is why the credit table has an input <code>risk</code> and the risk table an input <code>score</code>. I evaluated the top decision over the API:</p>
{code('text', DRD_OUT)}
<p>The response contains all three decisions in evaluation order, each with its result, inputs and matched rules. For an audit this is very convenient: you can see the credit was granted because the risk class was A, and A came from a score of 800.</p>
<p>The second call shows the weak point of the chain. Without the <code>debts</code> variable the literal expression gave <code>null</code>, the risk table matched no rule, neither did the credit table, so the whole decision returned <code>null</code> without an error message. A process that checks <code>approved = true</code> will treat it as a rejection, and a process with the condition <code>approved = false</code> will get an incident at the gateway. A missing input must therefore be handled explicitly: in the expression (<code>if debts = null then ...</code>) or in the process before the decision is called.</p>
""",
# 4
f"""
<h3>Checked: the shape of the result</h3>
<p>The text above says the shape of the result depends on the table. I deployed four small tables and evaluated them with the same data:</p>
{code('text', SHAPES_OUT)}
<p>A context with two outputs, a list with Collect and Rule order, a number with Collect and a sum: as described. The last row is the surprise: when nothing matches, Collect and Rule order also return <code>null</code>, not an empty list. An expression in the process such as <code>count(result) &gt; 0</code> therefore needs care, for example <code>count(if result = null then [] else result) &gt; 0</code>.</p>
<h3>Checked: bindingType and incidents</h3>
<p>I compared two processes calling the same fee decision: one with <code>bindingType="deployment"</code>, deployed together with version 1 of the table, the other with the default <code>latest</code>. Then I deployed version 2 of the table with a different fee.</p>
{code('text', BIND_OUT)}
<p>The result matches the description: the process bound to its deployment stayed with the rules it was deployed with, while the process with <code>latest</code> used the new version straight away. Deployment binding also gives a check at deployment time, because a process without the decision in the same deployment is rejected. The two incidents from the table in the next lesson look like this in practice:</p>
{code('text', INC_OUT)}
""",
# 5
f"""
<h3>Testing decisions directly on the API</h3>
<p>The test cases from this lesson can be checked without a process and without Java, using the same evaluation endpoint. All you need is a list of cases with the expected result and rule number, and a script compares them with the response. The results from the previous lessons of this module form exactly such a set:</p>
<table><thead><tr><th>Case</th><th>Input</th><th>Expected result</th><th>What it catches</th></tr></thead><tbody>
<tr><td>exactly on the threshold</td><td>business, 1000</td><td>0.10, rule 1</td><td><code>&gt;</code> written instead of <code>&gt;=</code></td></tr>
<tr><td>just below the threshold</td><td>business, 999.99</td><td>0.05, rule 2</td><td>a shifted threshold</td></tr>
<tr><td>unknown customer type</td><td>gov, 5000</td><td>0, default rule</td><td>a gap in the table</td></tr>
<tr><td>missing input</td><td>business, no amount</td><td>a deliberately chosen value</td><td>silently swallowed data</td></tr>
<tr><td>wrong input type</td><td>business, "1000"</td><td>a deliberately chosen value</td><td>form data arriving as text</td></tr>
</tbody></table>
<p>The last two rows matter most, because that is exactly where the module's table behaved differently from what its columns suggested. A test that covers them forces the team to decide what should happen with bad data, instead of leaving it to the default row.</p>
<h3>A trace in decision search</h3>
<p>Every evaluation leaves a record in secondary storage, including one called over the API outside a process. For a call to the Unique table with overlapping rules the record looks like this:</p>
{code('text', AUDIT_OUT)}
<p>An evaluation outside a process has a <code>processInstanceKey</code> of -1, and a failed one has the state <code>FAILED</code>. Searching for <code>state: FAILED</code> for a given decision is a simple alarm: a table that started failing after a change shows up here sooner than in incidents of processes that call it rarely.</p>
<aside class="call c7"><div class="call-h"><span class="tag">In Camunda 7</span><b>Decision history</b></div><p>In C7 evaluations went into the history tables <code>ACT_HI_DECINST</code>, <code>ACT_HI_DEC_IN</code> and <code>ACT_HI_DEC_OUT</code>, depending on the history level. In C8 the exporter writes them to secondary storage, and you read them through <code>/v2/decision-instances/search</code> or in Operate.</p></aside>
""",
]
