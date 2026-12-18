M = dict(
n=11, t="DMN, decyzje i CMMN", short="DMN i CMMN", track="Foundation + Java Developer",
intro="Silnik DMN w C7: tabele decyzyjne, hit policies, FEEL vs JUEL, business rule task i mapowanie wyników, DRD, historia decyzji. Na koniec krótko o CMMN.",
lessons=[
("Silnik DMN i tabele decyzyjne", r"""
<p>C7 zawiera <strong>silnik DMN 1.3</strong> (<code>camunda-engine-dmn</code>), który działa zarówno zintegrowany z silnikiem procesów, jak i samodzielnie (biblioteka bez bazy).</p>
<pre><code class="language-text">Decision: &quot;Zniżka&quot;  (hit policy: FIRST)
┌─────────────────┬──────────────┬──────────────┐
│ Typ klienta     │ Kwota        │ Zniżka (%)   │
│ (customerType)  │ (amount)     │ (discount)   │
├─────────────────┼──────────────┼──────────────┤
│ &quot;VIP&quot;           │ -            │ 15           │
│ &quot;STANDARD&quot;      │ &gt;= 1000      │ 5            │
│ -               │ -            │ 0            │
└─────────────────┴──────────────┴──────────────┘
</code></pre>
<p>Elementy tabeli: <strong>inputs</strong> (input expression, np. <code>customerType</code> lub <code>order.amount</code>), <strong>outputs</strong> (nazwa wyniku), <strong>reguły</strong> (unary tests w komórkach wejścia, wyrażenia w komórkach wyjścia), opcjonalnie annotations.</p>
<p><strong>Hit policies:</strong></p>
<table>
<thead>
<tr>
<th>Policy</th>
<th>Zachowanie</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>UNIQUE</code> (domyślna)</td>
<td>dokładnie jedna reguła może pasować; więcej → błąd</td>
</tr>
<tr>
<td><code>FIRST</code></td>
<td>pierwsza pasująca w kolejności</td>
</tr>
<tr>
<td><code>ANY</code></td>
<td>wiele może pasować, ale muszą mieć ten sam wynik</td>
</tr>
<tr>
<td><code>PRIORITY</code></td>
<td>wybór wg priorytetu wartości wyjścia (lista dozwolonych wartości)</td>
</tr>
<tr>
<td><code>COLLECT</code></td>
<td>wszystkie pasujące; opcjonalnie agregacja <code>SUM</code>, <code>MIN</code>, <code>MAX</code>, <code>COUNT</code></td>
</tr>
<tr>
<td><code>RULE ORDER</code></td>
<td>wszystkie pasujące, w kolejności reguł</td>
</tr>
<tr>
<td><code>OUTPUT ORDER</code></td>
<td>wszystkie pasujące, posortowane wg priorytetu wyjścia</td>
</tr>
</tbody>
</table>
<p><strong>DRD</strong> (Decision Requirements Diagram) – kilka decyzji zależnych od siebie (<code>requiredDecision</code>): wynik decyzji A jest wejściem decyzji B. Silnik ewaluuje zależności automatycznie. Poza tabelami są też <strong>literal expressions</strong> (pojedyncze wyrażenie FEEL).</p>
"""),
("FEEL, JUEL i typy", r"""
<p>Wyrażenia w DMN w C7:</p>
<ul>
<li>Od <strong>7.13</strong> domyślnym językiem jest <strong>FEEL</strong> w implementacji <strong>feel-scala</strong> (ta sama, co w C8) – dla input expressions, unary tests i outputs.</li>
<li>Wcześniej: wejścia/wyjścia w JUEL, a unary tests w uproszczonym FEEL („legacy FEEL” – tylko proste porównania). Stare tabele mogą mieć jawnie <code>expressionLanguage="juel"</code>.</li>
<li>Można też używać JavaScript/Groovy w wyrażeniach (rzadkie).</li>
</ul>
<p>Przykłady unary tests (FEEL): <code>"VIP"</code>, <code>"A","B"</code>, <code>not("X")</code>, <code>&gt;= 1000</code>, <code>[100..500]</code>, <code>-</code> (dowolna wartość), <code>date("2026-01-01")</code>.</p>
<p>Typy (typeRef): <code>string</code>, <code>boolean</code>, <code>integer</code>, <code>long</code>, <code>double</code>, <code>date</code>. Silnik DMN przeprowadza konwersje, a złe typy (np. string „1000” vs liczba) to częsty powód, że „reguła nie pasuje”.</p>
"""),
("Business rule task i mapowanie wyniku", r"""
<pre><code class="language-xml">&lt;bpmn:businessRuleTask id=&quot;DetermineDiscount&quot;
     camunda:decisionRef=&quot;discount&quot;
     camunda:decisionRefBinding=&quot;latest&quot;
     camunda:mapDecisionResult=&quot;singleEntry&quot;
     camunda:resultVariable=&quot;discount&quot;/&gt;
</code></pre>
<p>Wynik decyzji to lista dopasowanych reguł (<code>DmnDecisionResult</code>), każda z mapą wyjść. <strong><code>mapDecisionResult</code></strong> określa, jak zapisać go w zmiennej:</p>
<table>
<thead>
<tr>
<th>Wartość</th>
<th>Wynik w <code>resultVariable</code></th>
<th>Kiedy</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>singleEntry</code></td>
<td>jedna wartość (np. <code>15</code>)</td>
<td>jedna reguła, jedno wyjście</td>
</tr>
<tr>
<td><code>singleResult</code> (domyślne)</td>
<td>mapa <code>{discount: 15, reason: "VIP"}</code></td>
<td>jedna reguła, wiele wyjść</td>
</tr>
<tr>
<td><code>collectEntries</code></td>
<td>lista wartości <code>[15, 5]</code></td>
<td>wiele reguł, jedno wyjście</td>
</tr>
<tr>
<td><code>resultList</code></td>
<td>lista map</td>
<td>wiele reguł, wiele wyjść</td>
</tr>
</tbody>
</table>
<p>Niezgodność (np. <code>singleEntry</code>, a pasują 2 reguły) → wyjątek przy wykonaniu.</p>
<p>Ewaluacja z kodu:</p>
<pre><code class="language-java">DmnDecisionTableResult result = decisionService
    .evaluateDecisionTableByKey(&quot;discount&quot;)
    .variables(Variables.createVariables().putValue(&quot;customerType&quot;, &quot;VIP&quot;).putValue(&quot;amount&quot;, 300))
    .evaluate();
Integer discount = result.getSingleEntry();
</code></pre>
<p>REST: <code>POST /engine-rest/decision-definition/key/discount/evaluate</code>.</p>
<p>Decyzje są wersjonowane jak procesy (<code>decisionRefBinding</code>: latest, deployment, version, versionTag).</p>
"""),
("Historia decyzji", r"""
<p>Każda ewaluacja (przy odpowiednim poziomie historii) zapisuje <strong>historic decision instance</strong> (<code>ACT_HI_DECINST</code>, <code>ACT_HI_DEC_IN</code>, <code>ACT_HI_DEC_OUT</code>): wejścia, dopasowane reguły, wyjścia. Cockpit pokazuje to na tabeli („która reguła zadziałała”) – nieocenione przy reklamacjach typu „dlaczego klient dostał odmowę”. Decyzje mają własny <code>historyTimeToLive</code>.</p>
<p>Poza silnikiem procesów silnik DMN używano też standalone (np. w serwisie bez procesów) – <code>DmnEngineConfiguration.createDefaultDmnEngineConfiguration().buildEngine()</code>.</p>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>DMN jest bardzo podobny (ta sama biblioteka FEEL, DRD, hit policies). Różnice: business rule task z <code>zeebe:calledDecision decisionId resultVariable</code> – wynik jest zawsze jedną zmienną (struktura zależy od hit policy i liczby wyjść), bez <code>mapDecisionResult</code>. Tabele DMN zwykle przenoszą się do C8 bez większych zmian, poza wyrażeniami JUEL.</p></aside>
"""),
("CMMN w skrócie", r"""
<p>C7 wspiera <strong>CMMN 1.1</strong> (Case Management Model and Notation) – modelowanie pracy nieustrukturyzowanej: <em>case</em> z zadaniami, które mogą (ale nie muszą) być wykonane, <strong>sentries</strong> (warunki aktywacji), <strong>milestones</strong>, stage'y. API: <code>CaseService</code>, tabele <code>ACT_RU_CASE_*</code>.</p>
<p>W praktyce: niszowe, mało projektów produkcyjnych, słabe wsparcie narzędzi (Modeler przestał je wspierać w nowszych wersjach). Camunda od lat zalecała zamiast tego BPMN z event subprocessami/nieprzerywającymi zdarzeniami. <strong>C8 nie ma CMMN</strong> – jego rolę częściowo przejął <strong>ad-hoc subprocess</strong>.</p>
"""),
],
quiz=[
("Tabela ma hit policy UNIQUE i dla danych wejściowych pasują dwie reguły. Co się stanie?", ["Zostanie użyta pierwsza", "Wyniki zostaną zsumowane", "Ewaluacja zakończy się błędem", "Zostanie użyta reguła z najwyższym priorytetem"], 2, "UNIQUE wymaga dokładnie jednej pasującej reguły (lub zera). Overlapping rules to błąd modelu."),
("Business rule task ma mapDecisionResult=\"singleEntry\". Kiedy to zadziała poprawnie?", ["Gdy pasuje co najwyżej jedna reguła i tabela ma jedno wyjście", "Gdy pasuje wiele reguł z jednym wyjściem", "Gdy tabela ma wiele wyjść", "Zawsze"], 0, "singleEntry zwraca pojedynczą wartość. Dla wielu wyjść – singleResult, dla wielu reguł – collectEntries lub resultList."),
("Od której wersji domyślnym językiem wyrażeń DMN w C7 jest FEEL (feel-scala)?", ["7.0", "7.9", "7.13", "7.20"], 2, "7.13 wprowadziła feel-scala jako domyślną implementację FEEL – tę samą, co w C8."),
("Jak CMMN z C7 ma się do C8?", ["C8 wspiera CMMN 1.1", "C8 nie wspiera CMMN; częściowo zastępuje go ad-hoc subprocess w BPMN", "CMMN jest automatycznie konwertowany do BPMN", "C8 wspiera CMMN w Optimize"], 1, "CMMN nie istnieje w C8. Przy migracji modele CMMN trzeba przeprojektować."),
("Gdzie sprawdzisz, która reguła DMN zadziałała dla konkretnej instancji?", ["W logach aplikacji", "W historii decyzji (ACT_HI_DECINST i powiązane) – w Cockpicie na widoku decyzji", "W ACT_RU_VARIABLE", "Nie da się"], 1, "Historic decision instances przechowują wejścia, dopasowane reguły i wyjścia każdej ewaluacji."),
],
mins=[4, 4, 4, 4, 4],
qmin=3,
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm11_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
M['mins'] = [n + _X['extra'](_X['PL'][i]) for i, n in enumerate(M['mins'])]
