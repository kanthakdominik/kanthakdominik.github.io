M = dict(
n=14, t="DMN w Camundzie 8", short="DMN", track="Ludzie, decyzje i integracje",
intro="Decyzje w tabelach zamiast w bramkach: budowa tabeli decyzyjnej, polityki trafień, diagramy wymagań decyzyjnych, wywołanie decyzji z procesu i testowanie.",
lessons=[
("Kiedy decyzja, a kiedy bramka", r"""
<p>Model procesu to dobre miejsce na kolejność kroków i złe miejsce na reguły. Gdy logika rabatu jest zaszyta w warunkach trzech bramek z rzędu, każda zmiana progu to nowa wersja procesu, a nikt spoza zespołu nie odczyta reguł jednym spojrzeniem. <strong>Tabela decyzyjna DMN</strong> zamienia tę logikę w wiersze, które analityk może przejrzeć, a proces tylko zadaje pytanie i kieruje się odpowiedzią.</p>
<p>Nie każdy warunek jest decyzją. Bramka „Czy płatność się powiodła?” to kierowanie przepływem i tabela dodałaby tylko pośredniość. Przenoś logikę do DMN, gdy:</p>
<ul>
<li>ma więcej niż kilka wejść,</li>
<li>zmienia się w innym rytmie niż proces,</li>
<li>ktoś spoza zespołu musi ją czytać albo być jej właścicielem,</li>
<li>wymaga audytu: „dlaczego ta sprawa została tak rozstrzygnięta?”.</li>
</ul>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Tabela odpowiada na pytanie</b></div><p>Dobra tabela ma w nazwie pytanie: „Jaki rabat?”, „Czy wymagana druga weryfikacja?”. Tabela, której wyjście brzmi „następny krok”, to zwykle ukryty proces i powinna wrócić do BPMN.</p></aside>
"""),
("Budowa tabeli i polityki trafień", r"""
<p>Tabela ma kolumny wejściowe, kolumny wyjściowe i reguły. Komórki wejściowe to <strong>testy jednoargumentowe</strong> FEEL, czyli warunki bez lewej strony, którą uzupełnia wartość wejścia:</p>
<table>
<thead><tr><th>U</th><th>Typ klienta</th><th>Wartość zamówienia</th><th>Rabat</th><th>Adnotacja</th></tr></thead>
<tbody>
<tr><td>1</td><td><code>"business"</code></td><td><code>&gt;= 1000</code></td><td><code>0.10</code></td><td>duże firmowe</td></tr>
<tr><td>2</td><td><code>"business"</code></td><td><code>&lt; 1000</code></td><td><code>0.05</code></td><td>pozostałe firmowe</td></tr>
<tr><td>3</td><td><code>"private"</code></td><td><code>&gt;= 1000</code></td><td><code>0.03</code></td><td>duże prywatne</td></tr>
<tr><td>4</td><td><code>-</code></td><td><code>-</code></td><td><code>0</code></td><td>pozostałe</td></tr>
</tbody>
</table>
<p>Litera w rogu to <strong>polityka trafień</strong>. Camunda obsługuje pięć:</p>
<table>
<thead><tr><th>Polityka</th><th>Ile reguł może pasować</th><th>Wynik</th></tr></thead>
<tbody>
<tr><td>Unique (U)</td><td>najwyżej jedna; nakładanie się to błąd</td><td>wyjścia tej reguły</td></tr>
<tr><td>Any (A)</td><td>kilka, ale z tym samym wyjściem</td><td>to wyjście</td></tr>
<tr><td>First (F)</td><td>kilka, wygrywa pierwsza</td><td>wyjścia pierwszej</td></tr>
<tr><td>Rule order (R)</td><td>kilka</td><td>lista wyjść w kolejności tabeli</td></tr>
<tr><td>Collect (C)</td><td>kilka</td><td>lista albo suma, minimum, maksimum lub liczba</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Tabela z wierszem „pozostałe” i Unique</b></div><p>Wiersz 4 z pustymi komórkami pasuje zawsze, więc przy polityce Unique nakładałby się z wierszami 1–3. W tym przykładzie zadziała tylko polityka First, z wierszem domyślnym na końcu. Przy Unique zamiast pustych komórek trzeba napisać warunek, który wyklucza pozostałe przypadki, na przykład <code>not("business", "private")</code>.</p></aside>
"""),
("Diagram wymagań decyzyjnych", r"""
<p>Decyzje rzadko stoją same. Decyzja kredytowa zależy od klasy ryzyka, która zależy od oceny punktowej. <strong>DRD</strong> (diagram wymagań decyzyjnych) pokazuje takie zależności: prostokąty to decyzje, a strzałka mówi, że jedna decyzja potrzebuje wyniku drugiej. Gdy proces wywołuje decyzję na szczycie, silnik najpierw liczy decyzje wymagane.</p>
<table>
<thead><tr><th>Element DRD</th><th>Czy silnik go wykonuje</th></tr></thead>
<tbody>
<tr><td>decyzja (tabela lub wyrażenie literalne)</td><td>tak</td></tr>
<tr><td>wymaganie między decyzjami</td><td>tak, wymagana liczona jest najpierw</td></tr>
<tr><td>dane wejściowe</td><td>nie, to dokumentacja</td></tr>
<tr><td>źródło wiedzy (np. przepis)</td><td>nie, to dokumentacja</td></tr>
<tr><td>model wiedzy biznesowej</td><td>tak, jako wyrażenie FEEL wywoływane przez decyzję z tego samego modelu</td></tr>
</tbody>
</table>
<p>Wyrażenie literalne to decyzja zapisana jednym wyrażeniem FEEL zamiast tabeli, na przykład wyliczenie raty. Pasuje tam, gdzie logika jest wzorem, a nie zbiorem przypadków.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Dokumentacja, która się opłaca</b></div><p>Źródła wiedzy nic nie liczą, ale DRD, który pokazuje, z którego przepisu wynika reguła, odpowiada audytorowi na pytanie, zanim je zada.</p></aside>
"""),
("Wywołanie decyzji z procesu", r"""
<p>Zadanie reguł biznesowych wywołuje decyzję po jej id i zapisuje wynik w zmiennej:</p>
<pre><code class="language-xml">&lt;bpmn:businessRuleTask id="Discount" name="Wyznacz rabat"&gt;
  &lt;bpmn:extensionElements&gt;
    &lt;zeebe:calledDecision decisionId="discount"
                          resultVariable="discount"
                          bindingType="deployment" /&gt;
  &lt;/bpmn:extensionElements&gt;
&lt;/bpmn:businessRuleTask&gt;
</code></pre>
<p>Kształt wyniku zależy od tabeli: pojedyncza wartość przy jednej regule z jednym wyjściem, kontekst przy kilku wyjściach, lista przy Rule order i Collect bez agregatora. Proces musi być na ten kształt przygotowany, więc ustal go już przy projektowaniu tabeli.</p>
<p><code>bindingType</code> decyduje o wersji decyzji: <code>latest</code> (domyślnie) pozwala biznesowi zmieniać reguły także dla instancji w toku; <code>deployment</code> trzyma instancję przy regułach wdrożonych razem z procesem; <code>versionTag</code> wskazuje otagowaną wersję.</p>
<p>Decyzję można też wywołać bez procesu: <code>POST /v2/decision-definitions/evaluation</code> albo <code>newEvaluateDecisionCommand()</code>. Przydaje się to na przykład do walidacji w interfejsie użytkownika.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>mapDecisionResult</b></div><p>W C7 trzeba było wybrać mapowanie wyniku (<code>singleEntry</code>, <code>singleResult</code>, <code>collectEntries</code>, <code>resultList</code>). W C8 wynik ma po prostu kształt wartości FEEL. Tabele pisane w FEEL zwykle przechodzą bez zmian, a tabele z JUEL trzeba przepisać.</p></aside>
"""),
("Testowanie i utrzymanie decyzji", r"""
<p>Tabela decyzyjna jest kodem, nawet jeśli napisał ją analityk. Najbardziej przydatne testy mają:</p>
<ul>
<li>jeden przypadek na regułę,</li>
<li>przypadki na granicach przedziałów: dokładnie 1000, 999,99,</li>
<li>przypadek, w którym nic nie powinno pasować albo pasuje wiersz domyślny.</li>
</ul>
<p>W Camundzie 8 decyzje testuje się przez proces z Camunda Process Test albo wyliczając wdrożoną decyzję przez API. Wyliczone decyzje, z dopasowanymi regułami i wejściami, widać w Operate, co bardzo pomaga, gdy ktoś pyta, dlaczego sprawa została tak rozstrzygnięta.</p>
<table>
<thead><tr><th>Błąd</th><th>Skutek</th></tr></thead>
<tbody>
<tr><td>Luka w tabeli</td><td>pusty wynik, którego proces się nie spodziewa</td></tr>
<tr><td>Nakładanie się reguł przy Unique</td><td>błąd wyliczenia i incydent <code>DECISION_EVALUATION_ERROR</code></td></tr>
<tr><td>Tabela z dziesiątkami wejść</td><td>nikt nie potrafi jej przejrzeć; podziel ją przez DRD</td></tr>
<tr><td>Brak wdrożonej decyzji</td><td>incydent <code>CALLED_DECISION_ERROR</code></td></tr>
</tbody>
</table>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Właściciel tabeli</b></div><p>Tabele, które przetrwały lata, miały jednego wyznaczonego właściciela biznesowego i proces zmian: propozycja, przegląd, testy, wdrożenie. Tabele „wszystkich” po roku zawierały sprzeczne reguły, których nikt nie umiał wyjaśnić.</p></aside>
"""),
],
quiz=[
("Kiedy warto przenieść logikę z bramek do tabeli DMN?", ["Zawsze, gdy jest bramka", "Gdy logika ma wiele wejść, zmienia się w innym rytmie albo ma biznesowego właściciela", "Tylko gdy jest więcej niż 100 reguł", "Nigdy, DMN jest przestarzały"], 1, "Proste kierowanie przepływem zostaje w bramce."),
("Co oznacza polityka Unique?", ["Pierwsza pasująca reguła wygrywa", "Najwyżej jedna reguła może pasować, nakładanie się to błąd", "Wszystkie pasujące reguły są zwracane", "Wynik jest sumowany"], 1, "Unique zamienia nakładanie się reguł w błąd, który łatwo zauważyć."),
("Jaki wynik daje Collect z agregatorem sum?", ["Listę wartości", "Jedną liczbę: sumę", "Pierwszą wartość", "Kontekst"], 1, "Z agregatorem tabela ma jedno wyjście, a wynik to jedna liczba."),
("Które elementy DRD silnik ignoruje przy wyliczaniu?", ["Decyzje", "Wymagania między decyzjami", "Dane wejściowe i źródła wiedzy", "Wyrażenia literalne"], 2, "To elementy dokumentacyjne."),
("Co robi bindingType=deployment na zadaniu reguł biznesowych?", ["Zawsze bierze najnowszą decyzję", "Używa decyzji wdrożonej razem z procesem", "Wdraża decyzję przy starcie", "Wyłącza wersjonowanie"], 1, "Instancja zostaje przy regułach, z którymi została wdrożona."),
("Jak wywołać decyzję bez procesu przez REST?", ["POST /v2/decision-definitions/evaluation", "POST /v2/process-instances", "GET /v2/decisions/run", "Nie da się"], 0, "Ten endpoint wylicza wdrożoną decyzję."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm14_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
