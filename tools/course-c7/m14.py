M = dict(
n=14, t="Operacje na instancjach: modyfikacja, migracja, wersje", short="Operacje na instancjach", track="Operations",
intro="Narzędzia „chirurgiczne”, po które sięga się na produkcji: modyfikacja instancji, migracja do nowej wersji, restart, zawieszanie, usuwanie, i strategia wersjonowania długich procesów.",
lessons=[
("Process instance modification", r"""
<p>Pozwala <strong>przestawić tokeny</strong> w działającej instancji wbrew modelowi: anulować aktywność, uruchomić inną, powtórzyć krok.</p>
<pre><code class="language-java">runtimeService.createProcessInstanceModification(processInstanceId)
    .cancelAllForActivity(&quot;CallErp&quot;)                 // usuń token z kroku, który się zawiesił
    .startBeforeActivity(&quot;ManualErpBooking&quot;)          // i postaw go przed krokiem ręcznym
    .setVariable(&quot;erpSkipped&quot;, true)                  // zmienna w nowym tokenie
    .execute(/* skipCustomListeners */ false, /* skipIoMappings */ false);
</code></pre>
<p>Instrukcje: <code>startBeforeActivity</code>, <code>startAfterActivity</code>, <code>startTransition</code> (start na przepływie), <code>cancelActivityInstance(activityInstanceId)</code> (konkretna instancja z drzewa – moduł 03), <code>cancelAllForActivity</code>, <code>cancelTransitionInstance</code>. Wersja wsadowa: <code>createModification(processDefinitionId)...executeAsync()</code>.</p>
<p>Typowe przypadki:</p>
<ul>
<li>instancja stoi na incydencie w kroku, którego nie da się naprawić (system wycofany) → przestaw za ten krok,</li>
<li>trzeba <strong>powtórzyć</strong> krok, który „przeszedł”, ale z błędnym wynikiem,</li>
<li>„ratowanie” instancji po błędzie w modelu (np. zła bramka),</li>
<li>obejście z zachowaniem historii (modyfikacja jest widoczna w historii i w logu operacji użytkownika).</li>
</ul>
<p>Pułapki: <code>skipCustomListeners</code>/<code>skipIoMappings</code> – czy uruchomić listenery i mapowania; startowanie w środku podprocesu tworzy brakujące scope'y (z ich zmiennymi i subskrypcjami zdarzeń); anulowanie ostatniego tokena kończy instancję. W Cockpicie EE modyfikacja jest wyklikiwana, w CE – przez API/REST (<code>POST /process-instance/{id}/modification</code>).</p>
"""),
("Process instance migration", r"""
<p>Przeniesienie działających instancji <strong>ze starej wersji definicji na nową</strong> (lub na zupełnie inną definicję).</p>
<pre><code class="language-java">MigrationPlan plan = runtimeService
    .createMigrationPlan(&quot;order-process:7:abc&quot;, &quot;order-process:8:def&quot;)
    .mapEqualActivities()                              // aktywności o tych samych ID
    .mapActivities(&quot;ApproveOld&quot;, &quot;Approve&quot;)            // zmienione ID
    .updateEventTriggers()                             // przelicz timery/komunikaty wg nowej wersji
    .build();

runtimeService.newMigration(plan)
    .processInstanceQuery(runtimeService.createProcessInstanceQuery()
        .processDefinitionId(&quot;order-process:7:abc&quot;))
    .skipCustomListeners()
    .executeAsync();                                   // batch
</code></pre>
<p>Zasady i ograniczenia:</p>
<ul>
<li>Mapuje się <strong>aktywności, w których są tokeny</strong> (wait states, aktywne scope'y). Jeśli w starej wersji jest token w aktywności, która nie ma mapowania → plan jest niepoprawny (walidacja przy <code>build()</code>).</li>
<li>Nie każdą zmianę da się zmigrować (np. zmiana typu na niekompatybilny). Walidator zwraca raport. Dodanie nowego podprocesu wokół aktywności przeszło w laboratorium bez problemu (wynik niżej).</li>
<li>Zmienne zostają; nowe zmienne wymagane przez nową wersję trzeba ustawić (od nowszych wersji plan może ustawić zmienne: <code>setVariables</code>).</li>
<li>Cockpit EE ma kreator migracji z podglądem mapowania.</li>
</ul>
"""),
("Restart, zawieszanie, usuwanie", r"""
<p><strong>Restart</strong> zakończonych/anulowanych instancji (na podstawie historii):</p>
<pre><code class="language-java">runtimeService.restartProcessInstances(processDefinitionId)
    .startBeforeActivity(&quot;ReserveStock&quot;)
    .processInstanceIds(ids)
    .initialSetOfVariables()      // zmienne ze startu, a nie z końca
    .executeAsync();
</code></pre>
<p>Przydatne, gdy instancje zostały anulowane omyłkowo. Wymaga historii (<code>historyLevel</code> co najmniej activity + zmienne). Tworzy <strong>nowe</strong> instancje (nowe ID).</p>
<p><strong>Zawieszanie</strong> (suspension):</p>
<pre><code class="language-java">runtimeService.suspendProcessInstanceById(id);                       // instancja nie idzie dalej
repositoryService.suspendProcessDefinitionByKey(&quot;order-process&quot;, true, null); // + jej instancje
managementService.suspendJobDefinitionByProcessDefinitionKey(&quot;order-process&quot;, true);
</code></pre>
<p>Zawieszona instancja: joby nie są wykonywane, tasków nie da się ukończyć, komunikaty się nie korelują (<code>SuspendedEntityInteractionException</code>). Zastosowanie: awaria systemu zewnętrznego, wstrzymanie procesu na czas migracji, „zamrożenie” podejrzanych instancji.</p>
<p><strong>Usuwanie:</strong></p>
<pre><code class="language-java">runtimeService.deleteProcessInstance(id, &quot;Duplikat zamówienia&quot;, skipCustomListeners, externallyTerminated);
runtimeService.deleteProcessInstancesAsync(ids, query, reason, skipCustomListeners, skipSubprocesses);
</code></pre>
<p>Usunięcie wykonuje listenery <code>end</code> i task listenery <code>delete</code> (chyba że <code>skipCustomListeners</code>) – zwykle tego <strong>nie</strong> chcesz przy sprzątaniu (powiadomienia, kompensacje w listenerach).</p>
"""),
("Strategia wersjonowania długich procesów", r"""
<p>Instancje zostają na swojej wersji, a procesy w C7 często żyją tygodniami (kredyty, leasing, reklamacje). Strategie:</p>
<ol>
<li><strong>Side-by-side</strong> (najczęstsza): stare instancje kończą się na starej wersji, nowe startują na nowej. Wymaga, żeby kod (delegaty, beany, klasy zmiennych) był <strong>zgodny wstecz</strong> – stara wersja modelu nadal odwołuje się do <code>${oldBean}</code>. Delegatów nie usuwa się, dopóki działają instancje starych wersji.</li>
<li><strong>Migracja</strong> wszystkich instancji przy każdym wdrożeniu – czysto, ale pracochłonnie (plan migracji per wydanie, testy migracji).</li>
<li><strong>Hybryda</strong>: migracja tylko przy zmianach istotnych (np. poprawka błędu w modelu), side-by-side przy kosmetyce.</li>
</ol>
<p>Pomocne praktyki:</p>
<ul>
<li><code>versionTag</code> = wersja aplikacji/wydania → łatwo powiązać wersję modelu z kodem.</li>
<li>Call activity z <code>calledElementBinding="deployment"</code> – proces nadrzędny wywołuje podproces z tego samego deploymentu (spójne wersje).</li>
<li>Monitorowanie „ile instancji jest na starych wersjach” (Cockpit pokazuje wersje; zapytanie po <code>processDefinitionVersion</code>).</li>
<li>Testy zgodności: deploy starej wersji modelu w teście z bieżącym kodem.</li>
</ul>
"""),
("Playbook incydentów", r"""
<p>Typowa procedura obsługi incydentów w C7:</p>
<ol>
<li><strong>Cockpit → Incidents</strong> (lub zapytanie): typ, aktywność, komunikat, liczba.</li>
<li>Stacktrace (Cockpit: link przy incydencie; API: <code>managementService.getJobExceptionStacktrace(jobId)</code> / <code>externalTaskService.getExternalTaskErrorDetails</code>).</li>
<li>Klasyfikacja: system zewnętrzny leży → poczekaj i <strong>retry wsadowo</strong> (<code>setJobRetriesAsync</code>); błąd danych → popraw zmienną (Cockpit → Variables) i retry; błąd kodu → hotfix, wdrożenie, retry; krok do pominięcia → <strong>modyfikacja</strong> instancji.</li>
<li>Przy masowych incydentach rozważ <strong>zawieszenie job definition</strong> danego kroku, żeby nie generować kolejnych incydentów.</li>
<li>Adnotacja przy incydencie (od 7.15) – kto się tym zajmuje.</li>
</ol>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>Operate oferuje: retry incydentów, edycję zmiennych, modyfikację instancji (dodawanie/anulowanie/przenoszenie tokenów), migrację instancji (od ok. 8.4, w API i Operate), operacje wsadowe. Od wersji 8.10 można wstrzymać i wznowić instancję (stan SUSPENDED, także wsadowo), ale nie ma zawieszania job definitions w sensie C7 ani restartu z historii. Wersjonowanie działa tak samo: instancje zostają na swojej wersji.</p></aside>
"""),
],
quiz=[
("Instancja stoi na incydencie w kroku CallLegacyErp, a system ERP został wyłączony na stałe. Co zrobić, by instancja poszła dalej?", ["Ustawić retries na 100", "Zmodyfikować instancję: anulować token w CallLegacyErp i wystartować przed kolejnym krokiem (lub krokiem ręcznym)", "Usunąć instancję i wystartować nową", "Zmigrować do tej samej wersji"], 1, "Process instance modification służy do przestawiania tokenów, gdy model nie przewiduje danej sytuacji."),
("Plan migracji nie przechodzi walidacji. Najczęstszy powód?", ["Istnieje aktywność z tokenem w starej wersji, która nie ma mapowania na aktywność w nowej", "Nowa wersja ma więcej user tasków", "Instancje mają zmienne", "Plan musi być wykonany synchronicznie"], 0, "Migracja wymaga mapowania każdej aktywności, w której mogą być tokeny (wait states, scope'y)."),
("Co oznacza strategia side-by-side?", ["Dwa silniki działające równolegle", "Stare instancje kończą się na starej wersji modelu, nowe startują na nowej – kod musi być zgodny wstecz", "Migracja wszystkich instancji przy deployu", "Wdrażanie BPMN i DMN razem"], 1, "To domyślne zachowanie C7. Pułapka: usunięcie beana używanego przez starą wersję modelu."),
("Dlaczego przy masowym usuwaniu instancji często ustawia się skipCustomListeners=true?", ["Bo przyspiesza zapytania SQL", "Bo inaczej wykonają się listenery end/delete, np. wysyłające powiadomienia lub wywołujące systemy zewnętrzne", "Bo listenery blokują usuwanie", "Bo tego wymaga EE"], 1, "Usunięcie instancji wykonuje listenery zakończenia. Przy sprzątaniu rzadko jest to pożądane."),
("Czym różni się restart instancji od modyfikacji?", ["Niczym", "Restart tworzy nowe instancje na podstawie historii zakończonych/anulowanych; modyfikacja zmienia działającą instancję", "Restart działa tylko w EE", "Modyfikacja tworzy nowe ID instancji"], 1, "Restart operuje na danych historycznych i daje nowe ID; modyfikacja działa w miejscu."),
],
mins=[4, 4, 4, 4, 4],
qmin=3,
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm14_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
M['mins'] = [n + _X['extra'](_X['PL'][i]) for i, n in enumerate(M['mins'])]
