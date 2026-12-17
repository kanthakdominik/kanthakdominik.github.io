M = dict(
n=9, t="CamundaClient i Spring Boot starter", short="CamundaClient i starter", track="Programowanie",
intro="Jak połączyć aplikację Javy z klastrem: biblioteka CamundaClient, starter Spring Boot, konfiguracja, pierwszy worker, uruchamianie instancji i wdrażanie modeli z kodu.",
lessons=[
("Biblioteki Javy w 8.10", r"""
<p>Dla Javy Camunda 8.10 dostarcza dwie powiązane biblioteki:</p>
<ul>
<li><strong>CamundaClient</strong> to klient klastra: polecenia (utwórz instancję, opublikuj komunikat, zakończ joba) i zapytania (wyszukaj instancje, zadania, incydenty).</li>
<li><strong>camunda-spring-boot-starter</strong> buduje na nim integrację ze Springiem: konfigurację z <code>application.yaml</code>, adnotację <code>@JobWorker</code>, automatyczne wdrażanie modeli i gotowy bean klienta.</li>
</ul>
<p>Starter jest publikowany jako <code>io.camunda:camunda-spring-boot-starter</code> i celuje w Spring Boot 4.1. Dla aplikacji, które zostają na Spring Boot 3.5, jest osobny artefakt <code>camunda-spring-boot-3-starter</code>. Oba wymagają Javy 17 lub nowszej, a wersja biblioteki powinna odpowiadać wersji klastra.</p>
<pre><code class="language-xml">&lt;dependency&gt;
  &lt;groupId&gt;io.camunda&lt;/groupId&gt;
  &lt;artifactId&gt;camunda-spring-boot-starter&lt;/artifactId&gt;
  &lt;version&gt;8.10.0&lt;/version&gt;
&lt;/dependency&gt;
</code></pre>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>ZeebeClient i Spring Zeebe zniknęły w 8.10</b></div><p>Stare biblioteki <code>ZeebeClient</code> i Spring Zeebe SDK były przestarzałe od 8.8 i zostały usunięte w 8.10. Kod z artykułów i starszych projektów, który ich używa, trzeba przepisać na <code>CamundaClient</code> i nowy starter. Zmiany są głównie w nazwach pakietów i klas, a model programowania pozostał podobny.</p></aside>
"""),
("Konfiguracja połączenia", r"""
<p>Starter czyta konfigurację z sekcji <code>camunda.client</code>. Dla lokalnego klastra wystarczy kilka linii:</p>
<pre><code class="language-yaml">camunda:
  client:
    mode: self-managed
    rest-address: http://localhost:8080
    grpc-address: http://localhost:26500
</code></pre>
<p>Tryb <code>saas</code> zmienia domyślne adresy i sposób uwierzytelniania na odpowiedni dla klastrów prowadzonych przez Camundę; w Self-Managed z OIDC dochodzą identyfikator klienta, sekret i adres dostawcy tożsamości. Adresy muszą zawierać schemat, czyli <code>http://</code> albo <code>https://</code>.</p>
<p>Od 8.8 klient używa domyślnie <strong>REST API</strong>. gRPC wciąż jest dostępne i ma sens przy bardzo dużej przepustowości workerów, ale dla większości aplikacji REST jest prostszy w sieci, w proxy i w debugowaniu.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Sprawdź połączenie przy starcie</b></div><p>Polecenie <code>newTopologyRequest()</code> zwraca listę brokerów i partycji. Wywołanie go w teście integracyjnym albo w health checku aplikacji szybko pokazuje, czy adres i poświadczenia są poprawne.</p></aside>
"""),
("Pierwszy worker", r"""
<p>Worker w starterze to metoda oznaczona adnotacją <code>@JobWorker</code>. Wróćmy do procesu z modułu 3, który czekał na zadaniu <code>reserve-stock</code>:</p>
<pre><code class="language-java">@Component
public class StockWorker {

    private final StockService stock;

    public StockWorker(StockService stock) {
        this.stock = stock;
    }

    @JobWorker(type = "reserve-stock")
    public Map&lt;String, Object&gt; reserve(@Variable String orderId) {
        String reservationId = stock.reserve(orderId); // idempotentne po orderId
        return Map.of("reservationId", reservationId);
    }
}
</code></pre>
<ul>
<li><code>type</code> wiąże metodę z typem joba z modelu; bez niego domyślnym typem jest nazwa metody.</li>
<li><code>@Variable</code> wstrzykuje zmienną procesu po nazwie; <code>@VariablesAsType</code> mapuje wszystkie potrzebne zmienne na jeden obiekt.</li>
<li>Zwrócona mapa (albo obiekt) staje się zmiennymi procesu.</li>
<li><code>autoComplete</code> jest domyślnie włączone: gdy metoda kończy się bez wyjątku, starter kończy joba.</li>
</ul>
<p>Po uruchomieniu aplikacji instancja, która czekała w Operate, ruszy i dojdzie do końca. To dobry moment, by zobaczyć w Operate nową zmienną <code>reservationId</code>.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>JavaDelegate i external task w jednym</b></div><p>Kod workera przypomina <code>JavaDelegate</code>, ale zachowuje się jak external task z C7: działa poza silnikiem, pobiera pracę przez sieć i ją kończy. Kto pisał external taski, poczuje się tu jak w domu.</p></aside>
"""),
("Uruchamianie instancji i wysyłanie komunikatów z kodu", r"""
<p>Bean <code>CamundaClient</code> jest dostępny do wstrzyknięcia. Typowe operacje z aplikacji biznesowej:</p>
<pre><code class="language-java">@Service
public class OrderService {

    private final CamundaClient camunda;

    public OrderService(CamundaClient camunda) {
        this.camunda = camunda;
    }

    public long placeOrder(Order order) {
        var result = camunda.newCreateInstanceCommand()
            .bpmnProcessId("order")
            .latestVersion()
            .variables(Map.of("orderId", order.id(), "total", order.total()))
            .execute();
        return result.getProcessInstanceKey();
    }

    public void paymentReceived(String orderId, String paymentId) {
        camunda.newPublishMessageCommand()
            .messageName("payment-received")
            .correlationKey(orderId)
            .variables(Map.of("paymentId", paymentId))
            .execute();
    }
}
</code></pre>
<p><code>execute()</code> czeka na odpowiedź klastra. Dla operacji wykonywanych w dużej skali biblioteka pozwala też na wywołania asynchroniczne, które zwracają przyszły wynik, ale w zwykłej aplikacji synchroniczne wywołanie jest czytelniejsze.</p>
<p>Utworzenie instancji wraca od razu po przyjęciu polecenia; proces działa dalej asynchronicznie. Jeśli wywołujący musi poczekać na wynik całego krótkiego procesu, istnieje wariant z oczekiwaniem na wynik, ale stosuj go tylko dla procesów, które trwają sekundy.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Klucz instancji zapisz u siebie</b></div><p>Zapisanie klucza instancji przy zamówieniu w Twojej bazie ułatwia potem diagnostykę: z poziomu sprawy biznesowej przechodzisz od razu do instancji w Operate. Od 8.10 tę samą rolę może pełnić Business ID.</p></aside>
"""),
("Wdrażanie modeli z kodu", r"""
<p>Starter potrafi wdrożyć modele przy starcie aplikacji:</p>
<pre><code class="language-java">@SpringBootApplication
@Deployment(resources = "classpath:order.bpmn")
public class OrderApplication { }
</code></pre>
<p>To bardzo wygodne podczas programowania i w testach: model i workery zawsze są w tej samej wersji. Na produkcji ma jednak wady. Wdrożenie modelu jest powiązane z restartem aplikacji, a przy kilku replikach aplikacji każda próbuje wdrożyć ten sam plik. Zeebe co prawda nie utworzy nowej wersji dla identycznej treści, ale proces wdrażania modeli warto mieć pod kontrolą.</p>
<table>
<thead><tr><th>Sposób</th><th>Kiedy</th></tr></thead>
<tbody>
<tr><td><code>@Deployment</code> przy starcie</td><td>programowanie, testy, małe systemy z jedną aplikacją</td></tr>
<tr><td>Krok w potoku CI/CD przez REST API</td><td>produkcja, gdy model ma własny cykl wydań</td></tr>
<tr><td>Wdrożenie z Hub</td><td>gdy modelują osoby nietechniczne, a wdrożenia przechodzą przez proces akceptacji</td></tr>
</tbody>
</table>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Najpierw worker, potem model</b></div><p>Kolejność wdrożenia ma znaczenie, gdy nowa wersja modelu dodaje nowy typ joba. Jeśli model trafi do klastra przed workerem, nowe instancje dojdą do zadania, którego nikt nie obsługuje, i będą czekać. Jeśli worker będzie pierwszy, po prostu czeka na pracę. Wdrażaj workery przed modelami.</p></aside>
"""),
],
quiz=[
("Która biblioteka zastąpiła ZeebeClient?", ["Camunda Process Test", "CamundaClient", "Camunda REST Template", "Spring Zeebe 2"], 1, "ZeebeClient był przestarzały od 8.8 i został usunięty w 8.10; zastępuje go CamundaClient."),
("Na którą wersję Spring Boot celuje camunda-spring-boot-starter w 8.10?", ["2.7", "3.5", "4.1", "5.0"], 2, "Domyślny starter to Spring Boot 4.1; dla 3.5 jest camunda-spring-boot-3-starter."),
("Jakiego protokołu domyślnie używa klient od wersji 8.8?", ["gRPC", "REST", "AMQP", "WebSocket"], 1, "REST jest domyślny, gRPC nadal dostępny."),
("Co robi starter, gdy metoda @JobWorker kończy się bez wyjątku (domyślne ustawienia)?", ["Nic, trzeba ręcznie zakończyć joba", "Kończy joba i zapisuje zwrócone wartości jako zmienne", "Tworzy incydent", "Ponawia joba"], 1, "autoComplete jest domyślnie włączone."),
("Jaki jest domyślny typ joba, gdy w @JobWorker nie podano type?", ["Nazwa klasy", "Nazwa metody", "Id procesu", "Brak, adnotacja wymaga type"], 1, "Starter używa nazwy metody jako typu joba."),
("Dlaczego warto wdrażać workera przed nową wersją modelu z nowym typem joba?", ["Bo model bez workera nie da się wdrożyć", "Bo inaczej nowe instancje utkną na zadaniu, którego nikt nie obsługuje", "Bo worker wdraża model", "Kolejność nie ma znaczenia"], 1, "Worker może czekać na pracę, ale job nie wykona się bez workera."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm09_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
