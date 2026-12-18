M = dict(
n=2, t="Modelowanie BPMN w Camunda 7", short="BPMN w C7", track="Foundation",
intro="Co z BPMN 2.0 faktycznie wykonuje C7, jak wyglądają rozszerzenia `camunda:` w XML, jak działają wyrażenia JUEL i jak silnik wersjonuje definicje.",
lessons=[
("Rozszerzenia camunda: w XML", r"""
<p>BPMN 2.0 to standard, ale silnik potrzebuje informacji wykonawczych (jaka klasa, jaka zmienna, kto jest assignee). C7 trzyma je w atrybutach i elementach z przestrzeni nazw <strong><code>xmlns:camunda="http://camunda.org/schema/1.0/bpmn"</code></strong>. W Modelerze wybiera się „Camunda Platform 7” jako platformę docelową – panel właściwości pokazuje wtedy te pola.</p>
<pre><code class="language-xml">&lt;bpmn:process id=&quot;order-process&quot; name=&quot;Obsługa zamówienia&quot; isExecutable=&quot;true&quot;
              camunda:historyTimeToLive=&quot;P180D&quot;
              camunda:versionTag=&quot;2.3.0&quot;
              camunda:candidateStarterGroups=&quot;sales&quot;&gt;

  &lt;bpmn:startEvent id=&quot;StartEvent_1&quot; camunda:initiator=&quot;initiator&quot;/&gt;

  &lt;bpmn:serviceTask id=&quot;ReserveStock&quot; name=&quot;Zarezerwuj towar&quot;
                    camunda:asyncBefore=&quot;true&quot;
                    camunda:delegateExpression=&quot;${reserveStockDelegate}&quot;&gt;
    &lt;bpmn:extensionElements&gt;
      &lt;camunda:failedJobRetryTimeCycle&gt;R3/PT5M&lt;/camunda:failedJobRetryTimeCycle&gt;
      &lt;camunda:inputOutput&gt;
        &lt;camunda:inputParameter name=&quot;sku&quot;&gt;${order.sku}&lt;/camunda:inputParameter&gt;
      &lt;/camunda:inputOutput&gt;
    &lt;/bpmn:extensionElements&gt;
  &lt;/bpmn:serviceTask&gt;

  &lt;bpmn:userTask id=&quot;Approve&quot; name=&quot;Zatwierdź&quot;
                 camunda:assignee=&quot;${initiator}&quot;
                 camunda:candidateGroups=&quot;managers&quot;
                 camunda:dueDate=&quot;${dateTime().plusDays(2).toDate()}&quot;
                 camunda:formKey=&quot;camunda-forms:deployment:approve.form&quot;/&gt;
&lt;/bpmn:process&gt;
</code></pre>
<p>Najważniejsze atrybuty, które warto rozpoznawać „na oko”:</p>
<table>
<thead>
<tr>
<th>Atrybut / element</th>
<th>Gdzie</th>
<th>Znaczenie</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>isExecutable="true"</code></td>
<td>process</td>
<td>bez tego silnik zignoruje proces przy deployu</td>
</tr>
<tr>
<td><code>camunda:historyTimeToLive</code></td>
<td>process</td>
<td>TTL historii – od 7.20 domyślnie <strong>wymagany</strong></td>
</tr>
<tr>
<td><code>camunda:versionTag</code></td>
<td>process</td>
<td>wersja „biznesowa” (np. semver), niezależna od numeru wersji silnika</td>
</tr>
<tr>
<td><code>camunda:class</code> / <code>expression</code> / <code>delegateExpression</code> / <code>type="external"</code> + <code>topic</code></td>
<td>service/send task, listener</td>
<td>implementacja logiki</td>
</tr>
<tr>
<td><code>camunda:asyncBefore</code> / <code>asyncAfter</code> / <code>exclusive</code></td>
<td>prawie każdy element</td>
<td>punkty zapisu, transakcje, joby</td>
</tr>
<tr>
<td><code>camunda:assignee</code>, <code>candidateUsers</code>, <code>candidateGroups</code>, <code>dueDate</code>, <code>followUpDate</code>, <code>priority</code></td>
<td>user task</td>
<td>przydział zadań</td>
</tr>
<tr>
<td><code>camunda:formKey</code>, <code>camunda:formRef</code></td>
<td>user task, start event</td>
<td>formularz</td>
</tr>
<tr>
<td><code>camunda:inputOutput</code></td>
<td>aktywności</td>
<td>mapowanie zmiennych lokalnych</td>
</tr>
<tr>
<td><code>camunda:in</code> / <code>camunda:out</code></td>
<td>call activity</td>
<td>przekazywanie zmiennych do/z podprocesu</td>
</tr>
<tr>
<td><code>camunda:executionListener</code>, <code>camunda:taskListener</code></td>
<td>extensionElements</td>
<td>listenery</td>
</tr>
<tr>
<td><code>camunda:failedJobRetryTimeCycle</code></td>
<td>extensionElements</td>
<td>strategia retry jobów</td>
</tr>
<tr>
<td><code>camunda:properties</code></td>
<td>extensionElements</td>
<td>dowolne pary klucz–wartość (odczyt przez model API)</td>
</tr>
</tbody>
</table>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>Przestrzeń nazw to <code>zeebe:</code> (np. <code>zeebe:taskDefinition type="..."</code>, <code>zeebe:ioMapping</code>, <code>zeebe:assignmentDefinition</code>, <code>zeebe:subscription correlationKey=...</code>). Modele C7 <strong>nie są</strong> wykonywalne w C8 bez konwersji – służy do tego Migration Analyzer &amp; Diagram Converter.</p></aside>
"""),
("Pokrycie BPMN w C7", r"""
<p>C7 obsługuje bardzo szeroki podzbiór BPMN 2.0 – szerszy niż C8 przez większość jego historii. Warto wiedzieć, co jest <strong>specyficzne</strong> dla C7.</p>
<p><strong>Zadania:</strong> service, send, receive, user, manual (no-op), business rule (DMN), script, call activity, subprocess, event subprocess, <strong>transaction subprocess</strong>.</p>
<p><strong>Bramki:</strong> exclusive (XOR), parallel (AND), inclusive (OR), event-based. Brak <em>complex gateway</em>.</p>
<p><strong>Zdarzenia:</strong> none, message, timer, error, escalation, signal, <strong>conditional</strong>, compensation, link, terminate, <strong>cancel</strong> (tylko w transaction subprocess).</p>
<p>Nie są obsługiwane m.in.: complex gateway, ad-hoc subprocess, choreografie, wykonywanie data objects/data stores (to tylko notacja).</p>
<p>Kilka subtelności, które wychodzą w praktyce:</p>
<ul>
<li><strong>Inclusive gateway join</strong> w C7 czeka na wszystkie gałęzie, które „mogą jeszcze dotrzeć” – w złożonych modelach (pętle) bywa to nieintuicyjne.</li>
<li><strong>Parallel gateway join</strong> nie sprawdza, skąd przyszły tokeny – liczy przybyłe. Model z błędnie połączonymi gałęziami może się zakleszczyć lub „przepuścić” za wcześnie.</li>
<li><strong>Manual task</strong> i <strong>none task</strong> są wykonywane natychmiast (bez wait state).</li>
<li><strong>Send task</strong> i <strong>message end/intermediate throw event</strong> zachowują się jak service task – musisz sam dostarczyć implementację (class/delegateExpression/external), silnik niczego nie „wysyła”.</li>
<li><strong>Receive task</strong> = wait state z subskrypcją komunikatu.</li>
</ul>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>Różnice w pokryciu (orientacyjnie)</b></div><p>W C8 część elementów pojawiała się stopniowo: escalation i link (8.2), signal (8.2–8.3), compensation (8.5), inclusive gateway join (8.6), execution listeners (8.6), task listeners (8.8), conditional events (8.9). <strong>Transaction subprocess i cancel event nie są wspierane.</strong> C8 ma za to ad-hoc subprocess (ważny dla agentów AI), którego nie ma C7. Przy porównaniu zawsze sprawdź release notes konkretnej wersji.</p></aside>
"""),
("Wyrażenia JUEL", r"""
<p>C7 używa <strong>JUEL</strong> (Java Unified Expression Language, ten sam co w JSP/JSF) w niemal wszystkich miejscach modelu: warunki przepływów, assignee, delegateExpression, input/output, dueDate.</p>
<pre><code class="language-text">${amount &gt; 1000}                         warunek na sequence flow
${order.customer.vip}                    właściwość obiektu (getter)
${orderService.isValid(execution)}       wywołanie metody beana Springa
${execution.getVariable(&quot;x&quot;)}            dostęp do DelegateExecution
${task.assignee}                         w task listenerze
${authenticatedUserId}                   aktualnie uwierzytelniony użytkownik
${dateTime().plusDays(2).toDate()}       Joda DateTime (wbudowana funkcja)
${currentUser()} / ${currentUserGroups()}  funkcje w kontekście zapytań/filtrów
</code></pre>
<p>Co jest dostępne w kontekście wyrażenia:</p>
<ol>
<li><strong>Zmienne procesu</strong> (z bieżącego scope i w górę hierarchii).</li>
<li><strong>Beany</strong> – w Spring Boot wszystkie beany z kontekstu (o ile <code>ExpressionManager</code> to <code>SpringExpressionManager</code>, co starter robi automatycznie). Można ograniczyć przez <code>beans</code> w konfiguracji.</li>
<li>Obiekty kontekstowe: <code>execution</code>, <code>task</code>, <code>externalTask</code>, <code>authenticatedUserId</code>.</li>
</ol>
<p><code>${...}</code> i <code>#{...}</code> są w C7 traktowane tak samo (oba to <em>immediate evaluation</em>).</p>
<p>Typowy błąd: <strong><code>PropertyNotFoundException: Cannot resolve identifier 'xyz'</code></strong> – zmiennej nie ma w scope (np. warunek na bramce odwołuje się do zmiennej, która w jednej ze ścieżek nie została ustawiona). Rozwiązanie: ustawić wartość domyślną albo użyć <code>${execution.getVariable('xyz') != null &amp;&amp; ...}</code>.</p>
<p>Warunki na przepływach wyjściowych XOR: silnik bierze <strong>pierwszy</strong> spełniony warunek w kolejności z XML; jeśli żaden nie pasuje i nie ma <em>default flow</em> → <code>ProcessEngineException</code> („No outgoing sequence flow…”).</p>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>Wszędzie <strong>FEEL</strong> (Friendly Enough Expression Language z DMN), wyrażenia zaczynają się od <code>=</code> (np. <code>=amount &gt; 1000</code>). Brak dostępu do beanów Springa ani do „execution” – wyrażenie widzi tylko zmienne. To duża zmiana przy migracji: każde <code>${bean.metoda()}</code> trzeba przenieść do workera.</p></aside>
"""),
("Wdrożenia i wersjonowanie definicji", r"""
<p>Każde wdrożenie (<strong>deployment</strong>) to paczka zasobów (BPMN, DMN, CMMN, formularze, skrypty) zapisana w <code>ACT_RE_DEPLOYMENT</code> + <code>ACT_GE_BYTEARRAY</code>. Z każdego pliku BPMN silnik tworzy <strong>definicje procesów</strong> w <code>ACT_RE_PROCDEF</code>.</p>
<pre><code class="language-java">Deployment d = repositoryService.createDeployment()
    .name(&quot;order-app&quot;)
    .addClasspathResource(&quot;bpmn/order.bpmn&quot;)
    .enableDuplicateFiltering(true)   // nie twórz nowej wersji, jeśli nic się nie zmieniło
    .deploy();
</code></pre>
<p>Zasady wersjonowania:</p>
<ul>
<li>Klucz definicji = <code>id</code> procesu w XML (np. <code>order-process</code>). Każde wdrożenie zmienionego pliku z tym kluczem tworzy <strong>nową wersję</strong> (1, 2, 3…), ID definicji to <code>order-process:3:&lt;uuid&gt;</code>.</li>
<li><code>startProcessInstanceByKey("order-process")</code> startuje <strong>najnowszą</strong> wersję.</li>
<li><strong>Działające instancje zostają na swojej wersji</strong> – nowy deployment ich nie zmienia. Żeby je przenieść, trzeba użyć <strong>migracji instancji</strong> (moduł 14).</li>
<li><code>enableDuplicateFiltering(true)</code> (oraz <code>deployChangedOnly</code> w <code>processes.xml</code>) zapobiega tworzeniu nowych wersji przy każdym starcie aplikacji. Spring Boot starter robi to automatycznie przy auto-deploy.</li>
<li><code>versionTag</code> to wersja biznesowa – można po niej wyszukać definicję (<code>createProcessDefinitionQuery().versionTag("2.3.0")</code>), wystartować instancję po ID tej definicji i wiązać call activity (<code>calledElementBinding="versionTag"</code>).</li>
<li>Usunięcie deploymentu z działającymi instancjami wymaga <code>cascade=true</code> (usuwa też instancje i historię!).</li>
</ul>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Timer i message start events a nowe wersje</b></div><p>Przy wdrożeniu nowej wersji silnik <strong>usuwa joby timer start event i subskrypcje message start event poprzedniej wersji</strong> i tworzy je dla nowej. Jeśli nowa wersja nie ma już timer start eventu – cykliczny proces po prostu przestaje się uruchamiać. Klasyczna niespodzianka po deployu.</p></aside>
"""),
("Call activity i multi-instance", r"""
<p><strong>Call activity</strong> wywołuje osobną definicję procesu (podproces jako osobna instancja z własnym <code>PROC_INST_ID_</code>, powiązana przez <code>SUPER_EXECUTION_ID_</code>).</p>
<pre><code class="language-xml">&lt;bpmn:callActivity id=&quot;CallPayment&quot; calledElement=&quot;payment-process&quot;
                   camunda:calledElementBinding=&quot;latest&quot;&gt;
  &lt;bpmn:extensionElements&gt;
    &lt;camunda:in businessKey=&quot;#{execution.processBusinessKey}&quot;/&gt;
    &lt;camunda:in source=&quot;orderId&quot; target=&quot;orderId&quot;/&gt;
    &lt;camunda:in sourceExpression=&quot;${order.total}&quot; target=&quot;amount&quot;/&gt;
    &lt;camunda:out source=&quot;paymentStatus&quot; target=&quot;paymentStatus&quot;/&gt;
    &lt;!-- albo wszystko: &lt;camunda:in variables=&quot;all&quot;/&gt; --&gt;
  &lt;/bpmn:extensionElements&gt;
&lt;/bpmn:callActivity&gt;
</code></pre>
<ul>
<li><code>calledElementBinding</code>: <code>latest</code> (domyślnie), <code>deployment</code> (wersja z tego samego deploymentu), <code>version</code> (konkretny numer), <code>versionTag</code>.</li>
<li><strong>Zmienne nie przechodzą automatycznie</strong> – trzeba je zmapować <code>camunda:in</code>/<code>camunda:out</code> (lub <code>variables="all"</code>, co jest wygodne, ale szybko robi bałagan).</li>
<li>Business key podprocesu też trzeba przekazać jawnie (<code>camunda:in businessKey=...</code>).</li>
<li>Wyjątek/błąd techniczny w podprocesie wycofuje transakcję także w procesie nadrzędnym (o ile nie ma async po drodze). <code>BpmnError</code> propaguje się w górę do boundary event na call activity.</li>
</ul>
<p><strong>Multi-instance</strong> (pętla „dla każdego elementu”):</p>
<pre><code class="language-xml">&lt;bpmn:userTask id=&quot;Review&quot; camunda:assignee=&quot;${reviewer}&quot;&gt;
  &lt;bpmn:multiInstanceLoopCharacteristics isSequential=&quot;false&quot;
       camunda:collection=&quot;${reviewers}&quot; camunda:elementVariable=&quot;reviewer&quot;&gt;
    &lt;bpmn:completionCondition&gt;${nrOfCompletedInstances &gt;= 2}&lt;/bpmn:completionCondition&gt;
  &lt;/bpmn:multiInstanceLoopCharacteristics&gt;
&lt;/bpmn:userTask&gt;
</code></pre>
<ul>
<li>Zmienne wbudowane: <code>nrOfInstances</code>, <code>nrOfActiveInstances</code>, <code>nrOfCompletedInstances</code>, <code>loopCounter</code>.</li>
<li>Parallel MI tworzy wszystkie instancje <strong>w jednej transakcji</strong> – przy 5 000 elementów to jedna gigantyczna transakcja. Rozwiązanie: <code>camunda:asyncBefore</code> na <strong>wewnętrznej</strong> aktywności (każda instancja staje się osobnym jobem) i/lub <code>asyncBefore</code> na <em>multi-instance body</em> (w Modelerze: „Multi-instance → Asynchronous before”).</li>
<li>Wyniki z równoległych instancji zbiera się ostrożnie – zapis do tej samej zmiennej-listy z wielu jobów = konflikty optimistic locking. Lepiej zapisywać lokalnie i agregować po zakończeniu.</li>
</ul>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>Multi-instance ma <code>inputCollection</code>, <code>inputElement</code>, <strong><code>outputCollection</code> i <code>outputElement</code></strong> – zbieranie wyników jest wbudowane. Każda instancja i tak jest osobnym krokiem w logu, więc nie ma problemu „jednej gigantycznej transakcji”. Call activity domyślnie propaguje wszystkie zmienne w obie strony (konfigurowalne).</p></aside>
"""),
],
quiz=[
("Co się stanie z działającymi instancjami wersji 3 po wdrożeniu wersji 4 tego samego procesu?", ["Zostaną automatycznie zmigrowane do wersji 4", "Zostaną na wersji 3 aż do zakończenia, chyba że zmigrujesz je jawnie", "Zostaną anulowane", "Deployment się nie powiedzie, dopóki istnieją instancje wersji 3"], 1, "Wersje są niezmienne, a instancje są związane ze swoją definicją. Przeniesienie wymaga Migration API (MigrationPlan)."),
("Wdrożyłeś nową wersję procesu z cyklicznym timer start event usuniętym z modelu. Co się stanie?", ["Stary timer dalej będzie startował wersję poprzednią", "Timer start job poprzedniej wersji zostanie usunięty – proces przestanie startować cyklicznie", "Deployment zostanie odrzucony", "Timer zacznie startować nową wersję"], 1, "Silnik przy deployu nowej wersji usuwa timer start joby (i message start subskrypcje) poprzedniej wersji. Brak timera w nowej wersji = brak startów."),
("Bramka XOR ma dwa wychodzące przepływy z warunkami i żaden warunek nie jest spełniony, brak default flow. Co zrobi C7?", ["Wybierze pierwszy przepływ", "Zakończy instancję", "Rzuci ProcessEngineException i wycofa transakcję do ostatniego wait state", "Utworzy incydent bez wycofania"], 2, "Brak pasującego przepływu to błąd wykonania. Jeśli przed bramką nie było async/wait state w tej transakcji, wyjątek trafia do wywołującego (np. do REST); jeśli był job – job zawiedzie i po retry powstanie incydent."),
("Jak przekazać business key do procesu wywoływanego przez call activity?", ["Dzieje się to automatycznie", "Przez <camunda:in businessKey=\"#{execution.processBusinessKey}\"/>", "Przez camunda:out", "Nie da się – podproces nie może mieć business key"], 1, "Ani zmienne, ani business key nie są przekazywane domyślnie. Business key mapuje się atrybutem businessKey w camunda:in."),
("Masz parallel multi-instance user task na 3000 osób, start trwa bardzo długo i kończy się timeoutem transakcji. Co pomoże najbardziej?", ["Zmiana na sequential", "asyncBefore na wewnętrznej aktywności (i/lub na multi-instance body), żeby utworzenie instancji rozbić na joby", "Zwiększenie historyLevel", "Dodanie default flow"], 1, "Parallel MI tworzy wszystkie instancje w jednej transakcji. Async rozbija to na osobne joby, wykonywane przez Job Executor."),
("Które elementy BPMN obsługuje C7, a C8 nie obsługuje?", ["Message boundary event", "Call activity", "Transaction subprocess z cancel event", "Timer start event"], 2, "Transaction subprocess i cancel end/boundary event są w C7, w C8 nie są wspierane. Pozostałe elementy działają w obu wersjach."),
],
mins=[7, 4, 5, 4, 6],
qmin=4,
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm02_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
M['mins'] = [n + _X['extra'](_X['PL'][i]) for i, n in enumerate(M['mins'])]
