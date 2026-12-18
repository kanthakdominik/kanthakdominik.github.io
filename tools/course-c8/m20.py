M = dict(
n=20, t="Testowanie z Camunda Process Test", short="Testy z CPT", track="Operacje i jakość",
intro="Jak testować procesy: co na którym poziomie, Camunda Process Test ze Spring Boot, mockowanie workerów, zegar testowy, czekające asercje, pokrycie modelu, przypadki testowe z modelera i testowanie agentów AI.",
lessons=[
("Co testować na którym poziomie", r"""
<p>Proces to model plus kod plus konfiguracja, więc testy też mają kilka poziomów.</p>
<table>
<thead><tr><th>Poziom</th><th>Co sprawdza</th><th>Narzędzie</th></tr></thead>
<tbody>
<tr><td>Test jednostkowy workera</td><td>logikę workera bez silnika</td><td>JUnit, mocki usług</td></tr>
<tr><td>Test procesu</td><td>ścieżki modelu, warunki, zdarzenia, mapowania, kody błędów</td><td>Camunda Process Test</td></tr>
<tr><td>Test integracyjny</td><td>model z prawdziwymi workerami i zależnościami</td><td>CPT z wyłączonymi mockami, Testcontainers</td></tr>
<tr><td>Test end-to-end</td><td>cały system na środowisku testowym</td><td>skrypty, scenariusze biznesowe</td></tr>
</tbody>
</table>
<p>Najwięcej wartości na jednostkę wysiłku dają testy procesu: są szybkie, deterministyczne i wyłapują błędy, których przegląd modelu nie zauważy, jak literówka w nazwie zmiennej, zły kod błędu czy brak przepływu domyślnego.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Silnik w pamięci</b></div><p>W C7 testy uruchamiały silnik w pamięci z bazą H2 i <code>camunda-bpm-assert</code>. W C8 silnik to osobny system, więc CPT uruchamia go w kontenerze albo łączy się z lokalną Camunda 8 Run. Zeebe Process Test, poprzednik CPT, usunięto w 8.10.</p></aside>
"""),
("Pierwszy test procesu", r"""
<p>Ze starterem Spring Boot test procesu to test Spring Boot z jedną adnotacją więcej:</p>
<pre><code class="language-java">@SpringBootTest
@CamundaSpringProcessTest
class OrderProcessTest {

    @Autowired CamundaClient client;
    @Autowired CamundaProcessTestContext process;

    @Test
    void highValueOrderWaitsForApproval() {
        process.mockJobWorker("check-stock").thenComplete(Map.of("inStock", true));

        var instance = client.newCreateInstanceCommand()
            .bpmnProcessId("order")
            .latestVersion()
            .variables(Map.of("order", Map.of("id", "A-17", "total", 25_000)))
            .send().join();

        assertThat(instance).hasActiveElements("ApproveOrder");

        process.completeUserTask("ApproveOrder", Map.of("approved", true));
        assertThat(instance).isCompleted().hasVariable("approved", true);
    }
}
</code></pre>
<ol>
<li>Środowisko startuje raz na klasę testową: Camunda w kontenerze albo zdalna Camunda 8 Run.</li>
<li>Test zastępuje workery mockami po typie joba; można też mockować procesy potomne i decyzje, a konektory są wyłączone, dopóki test ich nie włączy.</li>
<li>Test prowadzi instancję: kończy zadania, publikuje komunikaty, przesuwa zegar.</li>
<li>Asercje czekają, aż silnik osiągnie oczekiwany stan, domyślnie do dziesięciu sekund.</li>
<li>Po każdym teście dane i zegar są czyszczone.</li>
</ol>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Żadnych sleepów</b></div><p>Silnik działa asynchronicznie, więc naiwny test, który sprawdza stan zaraz po starcie instancji, wywraca się losowo. Asercje CPT czekają same; <code>Thread.sleep</code> w teście procesu to sygnał, że coś jest nie tak.</p></aside>
"""),
("Czas, błędy i ścieżki rzadkie", r"""
<p>Najcenniejsze testy to te, które wymuszają ścieżki rzadkie w produkcji, bo te psują się niezauważone.</p>
<table>
<thead><tr><th>Co wymusić</th><th>Jak w CPT</th></tr></thead>
<tbody>
<tr><td>Timer: przypomnienie po 2 dniach</td><td><code>process.increaseTime(Duration.ofDays(2))</code></td></tr>
<tr><td>Błąd BPMN z workera</td><td>mock workera, który rzuca błąd z kodem</td></tr>
<tr><td>Komunikat przychodzący za wcześnie</td><td>publikacja komunikatu przed dotarciem tokenu do zdarzenia</td></tr>
<tr><td>Brak zmiennej w warunku</td><td>start bez zmiennej i sprawdzenie, że idzie przepływ domyślny</td></tr>
<tr><td>Kompensacja</td><td>błąd na późnym kroku i sprawdzenie, że wykonały się aktywności kompensujące</td></tr>
</tbody>
</table>
<p>Dobra reguła: <strong>każde wyjście bramki, każde zdarzenie brzegowe i każdy komunikat ma co najmniej jeden test, który je wymusza</strong>. Raport pokrycia CPT pokazuje, do których elementów nie dotarł żaden test, więc braki widać od razu.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Ścieżka, której nikt nie przeszedł</b></div><p>Timer brzegowy „Zamknij po 30 dniach” miał literówkę w mapowaniu wyjściowym. Przez dwa miesiące nic, bo żadna sprawa nie czekała tyle. Potem w jedną noc 400 incydentów. Test z przesunięciem zegara o 30 dni wykryłby to w minutę.</p></aside>
"""),
("Przypadki testowe z modelera i pokrycie", r"""
<p>Camunda Process Test rozumie <strong>przypadki testowe w JSON</strong>, które można tworzyć w trybie testowym modelera, w Hub albo w Desktop Modelerze. Osoba modelująca przechodzi proces, podając dane i decyzje, a scenariusz zapisuje się jako plik, który potem uruchamia się w CI razem z testami w Javie.</p>
<p>To zmienia podział pracy: analityk może przygotować scenariusze biznesowe („klient premium z wysokim zamówieniem”), a programista dba o to, by uruchamiały się w potoku. Wspólny format oznacza, że scenariusz z modelera i test w kodzie sprawdzają ten sam model.</p>
<p>Raport pokrycia pokazuje na diagramie elementy i przepływy, przez które przeszedł choć jeden test. Pokrycie 100% nie jest celem samym w sobie, ale nietknięte zdarzenie brzegowe albo wyjście bramki to zwykle brakujący test ważnej ścieżki.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Testy w potoku przy każdej zmianie modelu</b></div><p>Model zmienia się częściej niż kod workerów i często robią to inne osoby. Uruchamiaj testy procesu przy każdej zmianie pliku BPMN, a nie tylko przy zmianach w Javie.</p></aside>
"""),
("Testowanie agentów AI", r"""
<p>Agent AI jest niedeterministyczny, więc klasyczna asercja „wynik równa się X” nie działa. Camunda Process Test w 8.10 ma dwa narzędzia do agentów:</p>
<ul>
<li><strong>podstawianie odpowiedzi modelu</strong>: test określa, jakie wywołania narzędzi albo odpowiedź zwróci model, dzięki czemu sprawdza się deterministycznie, czy proces poprawnie wykonuje narzędzia, ponawia i eskaluje,</li>
<li><strong>ocena wyniku</strong>: asercje przez podobieństwo semantyczne albo z modelem w roli sędziego, który ocenia, czy odpowiedź agenta spełnia opisane kryteria.</li>
</ul>
<p>Rozsądny podział: większość testów z podstawionymi odpowiedziami, bo są szybkie i powtarzalne, oraz mniejszy zestaw testów z prawdziwym modelem i sędzią, uruchamianych rzadziej, na przykład nocą, by wykryć regresje po zmianie promptu albo modelu.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Test z prawdziwym modelem kosztuje</b></div><p>Każde uruchomienie testu z prawdziwym modelem zużywa tokeny, a wynik może się różnić między uruchomieniami. Nie wpinaj takich testów w każdy build; daj im osobny etap z budżetem.</p></aside>
"""),
],
quiz=[
("Co zastąpiło Zeebe Process Test usunięty w 8.10?", ["camunda-bpm-assert", "Camunda Process Test", "Testcontainers", "Optimize"], 1, "CPT jest następcą ZPT."),
("Dlaczego w testach CPT nie używa się Thread.sleep?", ["Bo jest zabronione w Javie", "Bo asercje same czekają na oczekiwany stan", "Bo silnik działa synchronicznie", "Bo testy nie mają limitu czasu"], 1, "Czekające asercje ukrywają asynchroniczność silnika."),
("Jak w CPT przetestować przypomnienie po dwóch dniach?", ["Poczekać dwa dni", "process.increaseTime(Duration.ofDays(2))", "Zmienić zegar systemowy", "Nie da się"], 1, "Zegar testowy przesuwa czas silnika."),
("Co pokazuje raport pokrycia?", ["Pokrycie kodu workerów", "Elementy i przepływy modelu, przez które przeszedł test", "Liczbę incydentów", "Zużycie pamięci"], 1, "Nietknięte elementy wskazują brakujące testy."),
("Jak testować agentów AI deterministycznie?", ["Nie da się", "Podstawiając odpowiedzi modelu", "Zwiększając temperaturę", "Wyłączając narzędzia"], 1, "Podstawione odpowiedzi sprawdzają zachowanie procesu wokół agenta."),
("Gdzie najlepiej uruchamiać testy z prawdziwym modelem i sędzią AI?", ["W każdym buildzie", "W osobnym, rzadszym etapie z budżetem", "Tylko na produkcji", "Nigdzie"], 1, "Są kosztowne i niedeterministyczne."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm20_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
