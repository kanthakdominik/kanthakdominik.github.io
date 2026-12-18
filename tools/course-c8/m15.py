M = dict(
n=15, t="Konektory: użycie i sekrety", short="Konektory", track="Ludzie, decyzje i integracje",
intro="Gotowe integracje konfigurowane w modelu: konektory wychodzące i przychodzące, jak działa środowisko konektorów, mapowanie wyniku i błędów, sekrety oraz kiedy wybrać konektor, a kiedy własny worker.",
lessons=[
("Czym jest konektor", r"""
<p><strong>Konektor</strong> to integracja wielokrotnego użytku, którą się konfiguruje w modelu zamiast programować. Osoba modelująca wybiera na zadaniu na przykład „Send REST Request”, wypełnia adres, metodę i treść, a proces wywołuje usługę bez ani jednej linii kodu w Twojej aplikacji.</p>
<table>
<thead><tr><th>Rodzaj</th><th>Gdzie w modelu</th><th>Przykład</th></tr></thead>
<tbody>
<tr><td><strong>Wychodzący</strong> (outbound)</td><td>zadanie</td><td>wywołanie REST, wiadomość na Slacku, zapis do kolejki, e-mail</td></tr>
<tr><td><strong>Przychodzący</strong> (inbound)</td><td>zdarzenie startowe lub przechwytujące</td><td>webhook, wiadomość z Kafki lub kolejki, odpytywane źródło</td></tr>
</tbody>
</table>
<p>Camunda dostarcza kilkadziesiąt konektorów: protokoły (REST, GraphQL, SOAP), kolejki i strumienie (Kafka, RabbitMQ, SQS), chmury, narzędzia współpracy, e-mail, AI i inne. W 8.10 modeler pozwala wyszukiwać konektory po operacji, na przykład „wyślij wiadomość”, a nie tylko po nazwie produktu.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Konektor to szablon elementu</b></div><p>Technicznie konektor wychodzący to szablon elementu (moduł 16) plus kod uruchamiany jako worker. Dlatego w XML konektor wygląda jak zwykłe zadanie serwisowe z typem joba, nagłówkami i mapowaniami.</p></aside>
"""),
("Jak działa konektor wychodzący", r"""
<ol>
<li><strong>Model wskazuje szablon.</strong> Zadanie ma ID szablonu i wartości wpisane przez modelującego, zapisane jako nagłówki i mapowania wejściowe.</li>
<li><strong>Silnik tworzy joba.</strong> Dla Zeebe to zwykły job typu danego konektora.</li>
<li><strong>Środowisko konektorów go pobiera.</strong> Connector runtime to osobna aplikacja Spring Boot z wieloma konektorami; aktywuje joba, rozwiązuje sekrety i wywołuje system docelowy.</li>
<li><strong>Wynik wraca przez mapowania.</strong> Wyrażenie wyniku wybiera części odpowiedzi, a wyrażenie błędu potrafi zamienić odpowiedź w błąd BPMN.</li>
</ol>
<pre><code class="language-text">Result expression:  = { customerId: response.body.id, tier: response.body.tier }
Error expression:   = if error.code = "404" then bpmnError("NOT_FOUND", "Brak klienta") else null
</code></pre>
<p>Wyrażenie błędu to sposób na rozróżnienie wyniku biznesowego od awarii technicznej bez kodu: 404 „brak klienta” idzie ścieżką w modelu, a 503 „usługa niedostępna” jest zwykłym niepowodzeniem z ponowieniami.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Cała odpowiedź w zmiennej</b></div><p>Zmienna wyniku bez wyrażenia wyniku zapisuje całą odpowiedź, z nagłówkami i całym ciałem, w procesie. Przy dużych odpowiedziach to szybka droga do ciężkich instancji. Wybieraj z odpowiedzi tylko to, czego proces potrzebuje.</p></aside>
"""),
("Konektory przychodzące", r"""
<p>Konektor przychodzący czeka na zdarzenie z zewnątrz i uruchamia proces albo koreluje komunikat do czekającej instancji. Webhook udostępnia endpoint HTTP w środowisku konektorów; konektory Kafki czy kolejek subskrybują temat; konektory odpytujące sprawdzają źródło w odstępach czasu.</p>
<table>
<thead><tr><th>Pozycja w modelu</th><th>Efekt</th></tr></thead>
<tbody>
<tr><td>zdarzenie startowe</td><td>każde zdarzenie uruchamia nową instancję</td></tr>
<tr><td>pośrednie zdarzenie przechwytujące lub brzegowe</td><td>zdarzenie jest korelowane do czekającej instancji po kluczu korelacji</td></tr>
</tbody>
</table>
<p>Konektor przychodzący ma warunek aktywacji (wyrażenie FEEL, które odrzuca nieinteresujące zdarzenia), mapowanie zmiennych i, dla webhooków, weryfikację podpisu albo uwierzytelnianie. Konektory przychodzące wymagają secondary storage w klastrze.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Webhook bez weryfikacji</b></div><p>Publiczny webhook bez sprawdzania podpisu pozwalał każdemu, kto zgadł adres, uruchomić proces zwrotu pieniędzy. Każdy webhook dostępny z internetu powinien weryfikować podpis HMAC albo token, a warunek aktywacji powinien odrzucać zdarzenia o nieoczekiwanej treści.</p></aside>
"""),
("Sekrety i poświadczenia", r"""
<p>Hasła, klucze API i tokeny nigdy nie należą do modelu, bo modele są wersjonowane, eksportowane i pokazywane na ekranach. Konektory wskazują sekret po nazwie:</p>
<pre><code class="language-text">Authorization: Bearer {{secrets.CRM_TOKEN}}     // starszy zapis, nadal działa
camunda.secrets.CRM_TOKEN                        // zapis zalecany w 8.10
</code></pre>
<p>Środowisko konektorów rozwiązuje wartość w chwili wykonania joba. Skąd ją bierze:</p>
<ul>
<li>w SaaS: sekrety zarządzane per klaster w konsoli,</li>
<li>w Self-Managed: zmienne środowiskowe środowiska konektorów, a od 8.10 także AWS Secrets Manager i Google Cloud Secret Manager.</li>
</ul>
<p>Wersja 8.10 dodaje też <strong>poświadczenia jako zmienne klastra</strong>: jedna konfiguracja, na przykład klienta OAuth, może być używana przez wiele zadań zamiast powtarzania jej w każdym.</p>
<p><strong>Zasada do zapamiętania:</strong> model zawiera nazwę sekretu, nigdy jego wartość.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Nazwy sekretów per środowisko</b></div><p>Ta sama nazwa sekretu, <code>CRM_TOKEN</code>, może mieć inną wartość na środowisku testowym i produkcyjnym. Model przechodzi między środowiskami bez zmian, a różnią się tylko sekrety.</p></aside>
"""),
("Konektor czy własny worker", r"""
<table>
<thead><tr><th>Sytuacja</th><th>Lepszy wybór</th></tr></thead>
<tbody>
<tr><td>Proste wywołanie standardowego API z tokenem</td><td>konektor REST</td></tr>
<tr><td>Wysłanie wiadomości do kolejki lub komunikatora</td><td>konektor</td></tr>
<tr><td>Logika domenowa, przekształcenia, pętle</td><td>własny worker</td></tr>
<tr><td>Zapis w bazie Twojej usługi w jej transakcji</td><td>własny worker</td></tr>
<tr><td>To samo wywołanie w wielu procesach wielu zespołów</td><td>własny konektor (moduł 16)</td></tr>
<tr><td>Nietypowy protokół</td><td>własny worker albo własny konektor</td></tr>
</tbody>
</table>
<p>Sygnałem ostrzegawczym jest długie wyrażenie FEEL w konektorze: jeśli wyrażenie wyniku ma dwadzieścia linii, logika domenowa trafiła do modelu. Taką logikę lepiej przenieść do kodu, który da się testować jednostkowo.</p>
<p>Środowisko konektorów to zwykła aplikacja z workerami. Skaluje się i zawodzi tak samo: można uruchomić kilka instancji, a jego joby i incydenty widać w Operate. W 8.10 widok zarządzania konektorami pokazuje ich stan w jednym miejscu.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Connect</b></div><p>C7 miała Camunda Connect z prostymi konektorami HTTP i SOAP wywoływanymi w wątku silnika. Konektory C8 są osobnym, rozbudowanym ekosystemem działającym poza silnikiem, z przychodzącymi zdarzeniami, sekretami i szablonami.</p></aside>
"""),
],
quiz=[
("Czym technicznie jest konektor wychodzący dla Zeebe?", ["Wtyczką w silniku", "Zwykłym jobem obsługiwanym przez środowisko konektorów", "Zadaniem użytkownika", "Skryptem FEEL"], 1, "Silnik tworzy joba, a connector runtime go wykonuje."),
("Jak zamienić odpowiedź HTTP 404 w błąd BPMN bez kodu?", ["Wyrażeniem błędu w konektorze", "Mapowaniem wejściowym", "Zmianą liczby ponowień", "Nie da się"], 0, "Error expression może zwrócić bpmnError na podstawie odpowiedzi."),
("Gdzie konektor przychodzący w pozycji pośredniej dostarcza zdarzenie?", ["Uruchamia nową instancję", "Koreluje je do czekającej instancji po kluczu korelacji", "Zapisuje je w Optimize", "Wysyła do wszystkich instancji"], 1, "W pozycji startowej uruchamia instancję, w pośredniej koreluje."),
("Jak wskazać sekret w konektorze w 8.10?", ["Wpisać wartość w model", "camunda.secrets.NAZWA", "Jako zmienną procesu", "W nagłówku zadania jawnym tekstem"], 1, "Model zawiera nazwę sekretu; wartość rozwiązuje środowisko konektorów."),
("Skąd Self-Managed może od 8.10 pobierać sekrety konektorów?", ["Tylko z pliku XML", "Z AWS Secrets Manager i Google Cloud Secret Manager, obok zmiennych środowiskowych", "Z Operate", "Z Optimize"], 1, "Wersja 8.10 dodała te dwa magazyny."),
("Kiedy lepiej napisać własnego workera niż użyć konektora?", ["Przy prostym wywołaniu REST", "Przy logice domenowej i zapisie w bazie usługi", "Przy wysyłce na Slacka", "Nigdy"], 1, "Logika domenowa zasługuje na kod z testami jednostkowymi."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm15_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
