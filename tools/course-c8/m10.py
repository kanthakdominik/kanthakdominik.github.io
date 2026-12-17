M = dict(
n=10, t="Job workery w głąb", short="Job workery w głąb", track="Programowanie",
intro="Cykl życia joba, aktywacja i timeout, streaming i odpytywanie, równoległość i backpressure po stronie workera, priorytety jobów z 8.10 oraz kiedy ręcznie kończyć joba.",
lessons=[
("Cykl życia joba", r"""
<p>Job przechodzi przez kilka stanów i warto znać je na pamięć, bo tłumaczą większość zachowań, które w pierwszym kontakcie wydają się dziwne.</p>
<ol>
<li><strong>Utworzony.</strong> Token doszedł do zadania serwisowego; silnik tworzy joba z typem, ponowieniami, nagłówkami i zmiennymi.</li>
<li><strong>Aktywowany.</strong> Worker poprosił o joby danego typu i dostał tego joba na wyłączność na czas <em>timeoutu</em>.</li>
<li><strong>Zakończony</strong>, gdy worker zgłosi sukces; token idzie dalej.</li>
<li><strong>Nieudany</strong>, gdy worker zgłosi niepowodzenie z liczbą pozostałych ponowień; jeśli są, job wraca do puli, jeśli nie, powstaje incydent.</li>
<li><strong>Błąd BPMN</strong>, gdy worker rzuci błąd biznesowy; silnik szuka przechwytującego zdarzenia.</li>
<li><strong>Timeout</strong>: jeśli worker nie zgłosi niczego w czasie timeoutu, job wraca do puli i może go dostać inny worker.</li>
</ol>
<p>Z punktu 6 wynika najważniejsza cecha: <strong>dostarczenie co najmniej raz</strong>. Jeśli worker wykonał pracę, ale nie zdążył jej zgłosić, na przykład dlatego, że padł albo stracił sieć, job zostanie wykonany ponownie. Silnik nie wie, co zrobił worker; wie tylko, że nie dostał odpowiedzi.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Timeout krótszy niż praca</b></div><p>Jeśli wywołanie zewnętrznego systemu trwa czasem 6 minut, a timeout joba to domyślne 5 minut, ten sam job wykona się dwa razy: raz u pierwszego workera, drugi raz u innego po upływie timeoutu. Timeout ustawiaj wyraźnie powyżej najwolniejszego udanego wykonania.</p></aside>
"""),
("Odpytywanie i streaming", r"""
<p>Worker może dostawać joby na dwa sposoby:</p>
<table>
<thead><tr><th></th><th>Odpytywanie (polling)</th><th>Streaming</th></tr></thead>
<tbody>
<tr><td>Jak działa</td><td>worker pyta „masz dla mnie joby?” i czeka na odpowiedź</td><td>worker otwiera strumień, a silnik wypycha joby od razu po utworzeniu</td></tr>
<tr><td>Opóźnienie</td><td>zależy od interwału i długości oczekiwania</td><td>minimalne</td></tr>
<tr><td>Domyślnie w starterze</td><td>tak</td><td>wyłączony, włącza się ustawieniem</td></tr>
<tr><td>Priorytety jobów (8.10)</td><td>uwzględniane</td><td>ignorowane</td></tr>
</tbody>
</table>
<p>Przy odpytywaniu worker używa tzw. długiego zapytania: prośba czeka na serwerze, aż pojawią się joby albo minie limit, więc nie generuje ruchu „na pusto”. Streaming przydaje się przy procesach, gdzie liczą się milisekundy, na przykład w automatyzacji transakcji w czasie rzeczywistym. Starter przy streamingu nadal okresowo odpytuje, by podjąć joby, które mogły się zgubić.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Domyślne ustawienia są rozsądne</b></div><p>Dla większości procesów biznesowych domyślne odpytywanie wystarcza. Streaming warto włączyć dopiero wtedy, gdy pomiar pokaże, że opóźnienie między zadaniami ma znaczenie dla biznesu.</p></aside>
"""),
("Równoległość i obciążenie", r"""
<p>Jeden worker w starterze może trzymać wiele jobów naraz, ale wykonuje je tyle wątków, ile ustawia <code>camunda.client.execution-threads</code>, a domyślnie jest to jeden wątek na całą aplikację. Najważniejsze ustawienia, w sekcji <code>camunda.client.worker.defaults</code> albo na adnotacji konkretnego workera:</p>
<table>
<thead><tr><th>Ustawienie</th><th>Domyślnie</th><th>Znaczenie</th></tr></thead>
<tbody>
<tr><td><code>max-jobs-active</code></td><td>32</td><td>ile jobów worker trzyma jednocześnie</td></tr>
<tr><td><code>timeout</code></td><td>5 minut</td><td>jak długo job jest zarezerwowany dla workera</td></tr>
<tr><td><code>stream-enabled</code></td><td>wyłączony</td><td>czy używać streamingu</td></tr>
<tr><td><code>fetchVariables</code> (na adnotacji)</td><td>wszystkie</td><td>które zmienne pobierać</td></tr>
</tbody>
</table>
<p>Zwiększanie <code>max-jobs-active</code> razem z liczbą wątków ma sens, gdy worker głównie czeka na sieć. Gdy worker obciąża procesor albo bazę, lepiej uruchomić więcej replik aplikacji. Workery skaluje się niezależnie od klastra: dziesięć instancji aplikacji z tym samym workerem po prostu dzieli się pracą.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Worker szybszy niż system, który woła</b></div><p>Po zwiększeniu liczby replik workera usługa płatności, którą wołał, zaczęła odrzucać żądania z powodu limitu. Jobów nie ubyło szybciej, tylko przybyło incydentów. Tempo workera musi pasować do możliwości systemu docelowego; czasem lepszy jest mniejszy <code>max-jobs-active</code> niż więcej replik.</p></aside>
"""),
("Priorytety jobów", r"""
<p>Od wersji 8.10 można nadać jobom <strong>priorytet</strong> elementem <code>zeebe:jobPriorityDefinition</code> na zadaniu. Priorytet może być stałą albo wyrażeniem FEEL, na przykład zależnym od segmentu klienta.</p>
<pre><code class="language-xml">&lt;bpmn:serviceTask id="VerifyIdentity" name="Zweryfikuj tożsamość"&gt;
  &lt;bpmn:extensionElements&gt;
    &lt;zeebe:taskDefinition type="verify-identity" /&gt;
    &lt;zeebe:jobPriorityDefinition priority="= if customer.vip then 100 else 10" /&gt;
  &lt;/bpmn:extensionElements&gt;
&lt;/bpmn:serviceTask&gt;
</code></pre>
<p>Gdy worker odpytuje o joby, silnik wydaje najpierw te o wyższym priorytecie. Ma to znaczenie, gdy pracy jest więcej, niż workery nadążają przerobić: sprawy pilne nie czekają w kolejce za mniej ważnymi.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Streaming ignoruje priorytety</b></div><p>Przy streamingu joby są wypychane od razu po utworzeniu, więc nie ma kolejki do uporządkowania. Jeśli priorytety są ważne, worker tego typu powinien odpytywać.</p></aside>
<p>Priorytet nie przyspiesza pojedynczego joba, gdy workery są wolne. Jest narzędziem na przeciążenie i na sytuacje, gdy jeden typ joba obsługuje sprawy o różnej wadze.</p>
"""),
("Ręczne kończenie jobów", r"""
<p>Domyślne automatyczne kończenie wystarcza w większości przypadków. Czasem jednak worker nie może zakończyć pracy w tej samej metodzie, na przykład gdy wysyła żądanie do systemu, który odpowiada asynchronicznie, albo gdy chce sam decydować o liczbie ponowień i odstępie.</p>
<pre><code class="language-java">@JobWorker(type = "charge-card", autoComplete = false)
public void charge(ActivatedJob job, JobClient client, @Variable String orderId) {
    try {
        String paymentId = payments.charge(orderId);
        client.newCompleteCommand(job.getKey())
              .variables(Map.of("paymentId", paymentId))
              .send().join();
    } catch (ProviderUnavailableException e) {
        client.newFailCommand(job.getKey())
              .retries(job.getRetries() - 1)
              .retryBackoff(Duration.ofMinutes(1))
              .errorMessage(e.getMessage())
              .send().join();
    }
}
</code></pre>
<p>Przy automatycznym kończeniu ten sam efekt dają wyjątki: zwykły wyjątek kończy się niepowodzeniem joba, <code>CamundaError.bpmnError(...)</code> rzuca błąd BPMN, a <code>CamundaError.jobError(...)</code> pozwala podać komunikat, liczbę ponowień i odstęp. Ręczne kończenie wybieraj tylko wtedy, gdy wyjątki nie wystarczają.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Praca asynchroniczna: komunikat zamiast trzymania joba</b></div><p>Gdy system zewnętrzny odpowiada po godzinach, nie trzymaj joba z długim timeoutem. Zakończ joba po wysłaniu żądania, a odpowiedź zamodeluj jako komunikat, na który proces czeka w następnym kroku. Model lepiej oddaje wtedy rzeczywistość, a Operate pokazuje, na co sprawa czeka.</p></aside>
"""),
],
quiz=[
("Co się dzieje z jobem, gdy worker nie zgłosi wyniku w czasie timeoutu?", ["Powstaje incydent", "Job wraca do puli i może go dostać inny worker", "Job jest anulowany", "Proces się kończy"], 1, "Po timeoucie silnik uznaje, że workera nie ma, i wydaje joba ponownie."),
("Jaką gwarancję dostarczenia mają joby?", ["Dokładnie raz", "Co najwyżej raz", "Co najmniej raz", "Brak gwarancji"], 2, "Job może zostać wykonany ponownie, dlatego workery muszą być idempotentne."),
("Jaki jest domyślny max-jobs-active w starterze?", ["1", "8", "32", "256"], 2, "Domyślnie worker trzyma do 32 jobów naraz."),
("Kiedy priorytety jobów z 8.10 są ignorowane?", ["Przy odpytywaniu", "Przy streamingu", "W SaaS", "Dla zadań użytkownika"], 1, "Streaming wypycha joby od razu, więc nie ma kolejki do uporządkowania."),
("Jak zamodelować wywołanie systemu, który odpowiada po kilku godzinach?", ["Długi timeout joba", "Zakończyć joba po wysłaniu żądania i czekać na odpowiedź jako komunikat", "Pętla odpytywania w workerze", "Zadanie użytkownika"], 1, "Proces czeka na komunikat, a Operate pokazuje, na co czeka sprawa."),
("Co robi CamundaError.jobError(...) w workerze z autoComplete?", ["Rzuca błąd BPMN", "Kończy joba niepowodzeniem z komunikatem, ponowieniami i odstępem", "Anuluje instancję", "Tworzy nową instancję"], 1, "To sposób na kontrolę ponowień bez ręcznego kończenia joba."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm10_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
