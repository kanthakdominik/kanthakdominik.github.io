M = dict(
n=11, t="Błędy, ponowienia i incydenty", short="Błędy i incydenty", track="Programowanie",
intro="Trzy rodzaje kłopotów i trzy reakcje: niepowodzenie joba z ponowieniami, błąd BPMN obsłużony w modelu i incydent, który czeka na człowieka. Jak dobrać ponowienia, odstępy i jak rozwiązywać incydenty.",
lessons=[
("Trzy rodzaje kłopotów", r"""
<p>Gdy worker nie może wykonać pracy, pierwsze pytanie brzmi: <strong>co to za problem?</strong> Od odpowiedzi zależy, kto i jak powinien zareagować.</p>
<table>
<thead><tr><th>Rodzaj</th><th>Przykład</th><th>Reakcja</th><th>Kto reaguje</th></tr></thead>
<tbody>
<tr><td>Chwilowa awaria techniczna</td><td>usługa płatności nie odpowiada, timeout sieci</td><td>niepowodzenie joba, ponowienie z odstępem</td><td>silnik, automatycznie</td></tr>
<tr><td>Przewidziany wynik biznesowy</td><td>karta odrzucona, towaru brak, klient niepełnoletni</td><td>błąd BPMN, obsłużony ścieżką w modelu</td><td>proces</td></tr>
<tr><td>Problem, którego nie umiemy obsłużyć</td><td>błąd w kodzie, brak konfiguracji, dane niezgodne z oczekiwaniami</td><td>incydent po wyczerpaniu ponowień</td><td>człowiek, w Operate</td></tr>
</tbody>
</table>
<p>Najczęstszy błąd projektowy to mieszanie pierwszej i drugiej kategorii. Odrzucona karta ponawiana trzy razy z odstępem daje trzy odrzucenia i incydent zamiast ścieżki „poproś klienta o inną kartę”. Odwrotnie, timeout sieci zgłoszony jako błąd BPMN wysyła klienta na ścieżkę biznesową z powodu chwilowej usterki.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Pytanie kontrolne</b></div><p>Czy analityk biznesowy chciałby zobaczyć ten przypadek na diagramie? Jeśli tak, to błąd BPMN. Jeśli to sprawa wyłącznie techniczna, to niepowodzenie joba.</p></aside>
"""),
("Ponowienia i odstępy", r"""
<p>Liczbę ponowień ustawia się na zadaniu w modelu, domyślnie 3. Za każdym niepowodzeniem worker zgłasza, ile ponowień zostało, i może podać <strong>odstęp</strong> (retry backoff): czas, przez który job nie zostanie wydany żadnemu workerowi.</p>
<p>Bez odstępu job wraca natychmiast. Trzy ponowienia wobec niedziałającej usługi zużywają się wtedy w ciągu sekundy i instancja trafia do incydentu z powodu awarii, która za minutę by minęła.</p>
<pre><code class="language-java">@JobWorker(type = "charge-card")
public Map&lt;String, Object&gt; charge(ActivatedJob job, @Variable String orderId) {
    try {
        return Map.of("paymentId", payments.charge(orderId));
    } catch (ProviderUnavailableException e) {
        int left = job.getRetries() - 1;
        Duration backoff = switch (left) {
            case 2 -&gt; Duration.ofSeconds(10);
            case 1 -&gt; Duration.ofMinutes(1);
            default -&gt; Duration.ofMinutes(10);
        };
        throw CamundaError.jobError(e.getMessage(), Map.of(), left, backoff, e);
    }
}
</code></pre>
<p>Zasada do zapamiętania: <strong>każde ponowienie powinno mieć odstęp dłuższy niż typowa awaria systemu, który wywołuje worker</strong>. Polityka ponowień żyje w kodzie workera, więc może się różnić między typami jobów.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>failedJobRetryTimeCycle</b></div><p>W C7 cykl ponowień konfigurowało się w modelu, na przykład <code>R3/PT5M</code>. W C8 liczba ponowień jest w modelu, a odstęp podaje worker przy każdym niepowodzeniu.</p></aside>
"""),
("Błędy BPMN", r"""
<p>Błąd BPMN to wynik biznesowy, który model przewidział. Worker rzuca go z kodem, opcjonalnym komunikatem i zmiennymi:</p>
<pre><code class="language-java">if (!card.isValid()) {
    throw CamundaError.bpmnError("CARD_DECLINED", "Karta odrzucona przez wydawcę");
}
</code></pre>
<p>Zeebe szuka zdarzenia przechwytującego błąd z pasującym kodem, kolejno:</p>
<ol>
<li>zdarzenia brzegowego na samym zadaniu,</li>
<li>zdarzeń brzegowych na otaczających podprocesach, od najbliższego,</li>
<li>podprocesów zdarzeniowych w kolejnych zakresach,</li>
<li>procesów nadrzędnych, które wywołały bieżący przez call activity.</li>
</ol>
<p>Zdarzenie przechwytujące bez kodu łapie każdy błąd. Jeśli nic nie przechwyci błędu, powstaje <strong>incydent</strong> typu „nieobsłużony błąd”, bo nieprzechwycony błąd biznesowy oznacza, że w modelu brakuje ścieżki.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Kody błędów to kontrakt</b></div><p>Kod błędu łączy kod workera z modelem tak samo jak typ joba. Literówka (<code>CARD_DECLINE</code> zamiast <code>CARD_DECLINED</code>) kończy się incydentem w produkcji. Trzymaj kody w stałych i sprawdzaj je testami procesu.</p></aside>
"""),
("Incydenty i ich rozwiązywanie", r"""
<p>Incydent oznacza, że silnik nie może bez pomocy kontynuować instancji w danym elemencie. Instancja nie ginie: czeka. Inne gałęzie tej samej instancji i wszystkie pozostałe instancje działają dalej.</p>
<table>
<thead><tr><th>Typ incydentu</th><th>Najczęstsza przyczyna</th></tr></thead>
<tbody>
<tr><td><code>JOB_NO_RETRIES</code></td><td>worker wyczerpał ponowienia</td></tr>
<tr><td><code>CONDITION_ERROR</code></td><td>żaden warunek bramki nie jest prawdziwy, a bramka nie ma przepływu domyślnego (null w warunku daje <code>EXTRACT_VALUE_ERROR</code>)</td></tr>
<tr><td><code>EXTRACT_VALUE_ERROR</code></td><td>wyrażenie FEEL nie dało wymaganej wartości, na przykład klucza korelacji</td></tr>
<tr><td><code>IO_MAPPING_ERROR</code></td><td>mapowanie wejścia lub wyjścia się nie powiodło</td></tr>
<tr><td><code>UNHANDLED_ERROR_EVENT</code></td><td>nikt nie przechwycił błędu BPMN</td></tr>
<tr><td><code>CALLED_ELEMENT_ERROR</code></td><td>wywoływany proces nie jest wdrożony</td></tr>
</tbody>
</table>
<p>Postępowanie jest zawsze takie samo:</p>
<ol>
<li><strong>Znajdź przyczynę</strong> w komunikacie incydentu i zmiennych instancji.</li>
<li><strong>Napraw przyczynę poza instancją</strong>: wdroż poprawionego workera, przywróć konfigurację, poczekaj na system zależny.</li>
<li><strong>Popraw instancję, jeśli trzeba</strong>: zmień zmienne albo zmodyfikuj instancję.</li>
<li><strong>Ponów</strong>: przy incydencie joba nadaj nowe ponowienia, przy innych rozwiąż incydent. Silnik kontynuuje od miejsca zatrzymania.</li>
</ol>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Poranek po awarii</b></div><p>Po nocy, w której system CRM był niedostępny, w Operate czekało 800 incydentów tego samego typu. Zamiast klikać każdy, zespół przefiltrował instancje po typie incydentu i elemencie, a potem rozwiązał je jedną operacją zbiorczą. Warunek: najpierw upewnić się, że CRM działa, bo inaczej rano byłoby 800 nowych incydentów.</p></aside>
"""),
("Monitorowanie błędów", r"""
<p>Incydenty są widoczne w Operate, ale nikt nie patrzy w Operate przez cały dzień. Kilka praktyk, które pozwalają dowiedzieć się o problemach, zanim zgłosi je biznes:</p>
<ul>
<li><strong>Metryki workerów</strong>: liczba zakończonych i nieudanych jobów na typ. Nagły wzrost niepowodzeń to sygnał wcześniejszy niż incydent.</li>
<li><strong>Alarm na incydenty</strong>: zapytanie przez REST API (<code>POST /v2/incidents/search</code>) albo metryki klastra jako podstawa alertu w systemie monitoringu.</li>
<li><strong>Logi z kluczem joba i instancji</strong>: każdy wpis workera powinien zawierać klucz instancji i Business ID, żeby z logu przejść prosto do Operate.</li>
<li><strong>Czytelne komunikaty niepowodzeń</strong>: komunikat przekazany przy niepowodzeniu joba jest tym, co zobaczy osoba w Operate. „Connection refused: payments:8443” mówi więcej niż „Error”.</li>
</ul>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Statystyki jobów w API</b></div><p>Orchestration Cluster REST API w 8.10 ma zapytania o statystyki jobów, na przykład według typu, workera i błędów. To dobry materiał na dashboard zespołu, który odpowiada za workery.</p></aside>
"""),
],
quiz=[
("Usługa płatności chwilowo nie odpowiada. Jak powinien zareagować worker?", ["Rzucić błąd BPMN", "Zgłosić niepowodzenie joba z odstępem przed ponowieniem", "Zakończyć joba bez wyniku", "Anulować instancję"], 1, "Chwilowa awaria techniczna to sprawa dla ponowień z odstępem."),
("Karta klienta została odrzucona. Jak zareagować?", ["Ponawiać do skutku", "Rzucić błąd BPMN obsłużony ścieżką w modelu", "Zostawić incydent", "Zmienić timeout"], 1, "To przewidziany wynik biznesowy, który powinien być widoczny w modelu."),
("Dlaczego ponowienia bez odstępu są groźne?", ["Bo zużywają się w sekundę i kończą incydentem przy chwilowej awarii", "Bo blokują klaster", "Bo silnik ich nie obsługuje", "Bo usuwają zmienne"], 0, "Bez odstępu wszystkie ponowienia przypadają na czas trwania awarii."),
("Co się stanie, gdy żadne zdarzenie nie przechwyci błędu BPMN?", ["Błąd zostanie zignorowany", "Powstanie incydent typu nieobsłużony błąd", "Instancja się zakończy", "Job zostanie ponowiony"], 1, "Nieprzechwycony błąd oznacza brak ścieżki w modelu, więc czeka na człowieka."),
("Co trzeba zrobić przed ponowieniem incydentu JOB_NO_RETRIES?", ["Nic, wystarczy ponowić", "Usunąć przyczynę, na przykład poprawić workera lub przywrócić system", "Usunąć instancję", "Zrestartować klaster"], 1, "Ponowienie przed usunięciem przyczyny daje ten sam incydent."),
("Czy incydent w jednej gałęzi zatrzymuje inne gałęzie tej samej instancji?", ["Tak, cała instancja staje", "Nie, inne gałęzie i instancje działają dalej", "Tak, cały proces staje", "Tylko w SaaS"], 1, "Incydent zatrzymuje tylko element, w którym wystąpił."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm11_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
