import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm17_code.py'))
code = C['code']

M = dict(
n=17, t="Testy procesów", short="Testy", track="Zmiany i testy",
intro="Proces w Apache KIE jest częścią kodu usługi, więc testuje się go jak każdy kod Quarkusa: JUnit, wstrzykiwanie zależności i zamockowane beany. Nie ma osobnej biblioteki asercji dla procesów, za to są dwie drogi dojścia do silnika: przez wygenerowane endpointy REST i bezpośrednio przez API procesu. W tym module piszemy testy obu rodzajów dla procesu płatności z zadaniem serwisowym i zadaniem użytkownika, mockujemy bramkę płatniczą i sprawdzamy, co testy dzielą między sobą, bo to wpływa na ich niezawodność.",
lessons=[
("Proces i zależności testowe", r"""
<p>Testowany proces jest krótki, ale ma trzy rzeczy, które zwykle sprawiają kłopot w testach: wywołanie zewnętrznej usługi, bramkę i zadanie użytkownika:</p>
""" + code('text', C['PROCESS']) + r"""
<p>Zadanie serwisowe woła zwykły bean CDI, tak jak w module 5. W prawdziwej aplikacji łączyłby się z bramką płatniczą, tutaj przepuszcza kwoty poniżej 1000:</p>
""" + code('java', C['SERVICE']) + r"""
<p>Do testów potrzebne są trzy zależności z BOM-u Quarkusa i wtyczka Surefire w wersji 3, która ustawia menedżera logowania używanego przez Quarkusa:</p>
""" + code('xml', C['POM']) + r"""
<table>
<thead><tr><th>Zależność</th><th>Do czego</th></tr></thead>
<tbody>
<tr><td><code>quarkus-junit5</code></td><td>Adnotacja <code>@QuarkusTest</code>: uruchamia aplikację raz i wstrzykuje beany do testów</td></tr>
<tr><td><code>quarkus-junit5-mockito</code></td><td>Adnotacja <code>@InjectMock</code>: podmienia bean CDI na mock na czas testu</td></tr>
<tr><td><code>rest-assured</code></td><td>Wywołania HTTP i asercje na odpowiedziach JSON</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Bez osobnej biblioteki procesowej</b></div><p>Camunda 7 ma <code>camunda-bpm-assert</code>, a Camunda 8 Camunda Process Test z asercjami typu „instancja przeszła przez element”. Apache KIE nie ma odpowiednika. Stan procesu sprawdzasz przez odpowiedzi REST, zmienne instancji i listę work itemów, a przebieg widać w logu silnika.</p></aside>
"""),
("Test przez REST", r"""
<p>Pierwszy test sprawdza proces tak, jak zobaczy go klient: przez wygenerowane endpointy. Dla dużej kwoty przechodzi całą ścieżkę z zadaniem użytkownika:</p>
""" + code('java', C['REST']) + r"""
<ol>
<li><strong>Start zwraca od razu stan po pierwszym kroku oczekiwania.</strong> Dla 120 instancja jest już zakończona, a odpowiedź ma <code>status</code> równy <code>paid</code>. Dla 5000 zatrzymała się na zadaniu, więc <code>status</code> jest pusty.</li>
<li><strong>Zadanie znajdujesz przez endpoint <code>tasks</code> instancji.</strong> Parametr <code>user</code> musi pasować do <code>ActorId</code>, inaczej lista będzie pusta.</li>
<li><strong>Zakończona instancja daje 404.</strong> To najprostszy sposób, żeby sprawdzić w teście, że proces doszedł do końca.</li>
</ol>
<p>W profilu testowym silnik loguje każdy krok, więc przy nieudanym teście widać, którędy poszła instancja. Fragment logu z jednego z testów:</p>
""" + code('text', C['LOG']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Test REST testuje też kontrakt</b></div><p>Test przez REST sprawdza nazwy pól w JSON, kody odpowiedzi i ścieżki endpointów. To zaleta, bo zmiana nazwy zadania albo zmiennej w modelu od razu psuje test, zanim zepsuje klienta. Wadą jest to, że każdy krok wymaga kilku wywołań HTTP i wydobywania identyfikatorów z odpowiedzi.</p></div>
"""),
("Test procesu bez HTTP", r"""
<p>Drugi sposób sięga do silnika bezpośrednio. Wygenerowany proces jest beanem CDI nazwanym identyfikatorem procesu, więc można go wstrzyknąć do testu i sterować instancją z kodu:</p>
""" + code('java', C['PROC']) + r"""
<ol>
<li><strong>Model buduje się z mapy.</strong> Kod testu nie widzi wygenerowanej klasy <code>PaymentModel</code> w czasie kompilacji, tak samo jak kod aplikacji w module 5, więc używa ogólnego typu <code>Model</code> i metody <code>fromMap</code>. Stąd surowe rzutowanie przy <code>createInstance</code>.</li>
<li><strong>Work itemy zastępują listę zadań.</strong> Metoda <code>workItems()</code> zwraca aktywne zadania z parametrami, a <code>completeWorkItem</code> kończy zadanie z wynikami, bez użytkownika i bez cyklu życia z modułu 7.</li>
<li><strong>Stan i zmienne czyta się z instancji.</strong> Po zakończeniu zadania instancja ma stan <code>STATE_COMPLETED</code>, a zmienne nadal są dostępne w obiekcie.</li>
</ol>
<p>Ten test trwał 0,05 sekundy, a dwa testy REST razem 0,3 sekundy. Różnica nie jest duża, bo oba rodzaje działają w tej samej, raz uruchomionej aplikacji. Ważniejsze jest to, że test bez HTTP sprawdza logikę procesu, a nie kontrakt REST.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Logika w testach procesu, kontrakt w testach REST</b></div><p>Ścieżki przez bramki i reakcje na wyniki usług testuj przez API procesu, bo takie testy są krótkie i nie zależą od formatu JSON. Kilka testów REST zostaw na kontrakt: start, zakończenie zadania i odczyt instancji, czyli to, na czym polegają klienci.</p></aside>
"""),
("Mockowanie usług", r"""
<p>Zadanie serwisowe woła bean CDI, więc w teście można go podmienić. Adnotacja <code>@InjectMock</code> zastępuje bean mockiem Mockito na czas jednego testu:</p>
""" + code('java', C['MOCK']) + r"""
<p>Wynik całego przebiegu, z trzema klasami testów:</p>
""" + code('text', C['RUN']) + r"""
<ol>
<li><strong>Odrzucona karta prowadzi do zadania.</strong> Mock zwrócił <code>false</code> dla kwoty 50, której prawdziwa usługa nigdy by nie odrzuciła, więc test sprawdza gałąź niedostępną z prawdziwym beanem. <code>verify</code> potwierdza, że silnik przekazał kwotę bez zmian.</li>
<li><strong>Wyjątek usługi to odpowiedź 500 z węzłem.</strong> Treść zawiera nazwę zadania, jego id i komunikat wyjątku, tak samo jak w module 9.</li>
<li><strong>Mock nie restartuje aplikacji.</strong> W logu jest jeden start, 6,1 sekundy, wspólny dla wszystkich trzech klas. Cały <code>mvn test</code> trwał niecałe 15 sekund.</li>
</ol>
"""),
("Co testy dzielą między sobą", r"""
<p>Ostatni test z klasy z mockami wypisał liczbę aktywnych instancji procesu i zobaczył jedną: instancję z testu odrzuconej karty, która czeka na zadanie. Aplikacja startuje raz na cały przebieg, a bez dodatku trwałości instancje żyją w jej pamięci, więc testy widzą nawzajem swoje dane.</p>
<table>
<thead><tr><th>Co jest wspólne</th><th>Skutek</th><th>Jak się bronić</th></tr></thead>
<tbody>
<tr><td>Instancje procesów w pamięci</td><td>Asercje typu „lista ma jeden element” zależą od kolejności testów</td><td>Sprawdzaj instancję po id, nie całą listę</td></tr>
<tr><td>Aplikacja i jej beany</td><td>Stan zapisany w beanie przez jeden test widzi następny</td><td>Beany bez stanu albo czyszczenie w <code>@BeforeEach</code></td></tr>
<tr><td>Instancje w stanie błędu</td><td>Test błędu zostawia instancję, która nie znika</td><td>Nie licz instancji, filtruj po danych z testu</td></tr>
</tbody>
</table>
<p>Z trwałością w bazie problem rośnie, bo instancje przeżywają też kolejne uruchomienia testów. Testy z PostgreSQL wymagają osobnej, czystej bazy na przebieg, na przykład kontenera uruchamianego przed testami. Tego wariantu w tym module nie uruchamiałem, a w praktyce warto go mieć dla kilku testów, które sprawdzają restart i migrację z modułów 13 i 16.</p>
<ol>
<li><strong>Testy usług bez Quarkusa.</strong> Bean płatności to zwykła klasa, więc jego logikę testuje się zwykłym JUnitem w milisekundach.</li>
<li><strong>Testy procesu przez API.</strong> Każda gałąź bramki i każdy wynik usługi, z mockami w miejsce systemów zewnętrznych.</li>
<li><strong>Kilka testów REST.</strong> Kontrakt dla klientów: start, zadanie, odczyt, kody błędów.</li>
<li><strong>Pojedyncze testy z bazą.</strong> Restart, blokada optymistyczna i migracja, czyli rzeczy, których w pamięci nie widać.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Silnik w teście też jest wspólny</b></div><p>W testach Camundy 7 silnik w pamięci zwykle żyje przez całą klasę albo cały przebieg, a Camunda Process Test w Camundzie 8 może współdzielić silnik między testami. Problem jest ten sam: testy, które liczą wszystkie instancje, zależą od kolejności. Rozwiązanie też: każdy test patrzy tylko na swoją instancję.</p></aside>
"""),
],
quiz=[
("Co uruchamia adnotacja @QuarkusTest?", ["Osobną aplikację dla każdego testu", "Aplikację raz na przebieg, z beanami do wstrzyknięcia", "Tylko silnik procesów bez HTTP", "Kontener Dockera"], 1, "W logu był jeden start, wspólny dla trzech klas."),
("Jak w teście REST sprawdzić, że instancja się zakończyła?", ["Pole state w odpowiedzi", "GET instancji zwraca 404", "Lista zadań jest pusta", "Nie da się"], 1, "Zakończone instancje znikają z endpointu procesu."),
("Jak dostać się do procesu w teście bez HTTP?", ["new PaymentProcess()", "@Inject @Named(\"payment\") Process<? extends Model>", "Przez Data Index", "Przez JMX"], 1, "Wygenerowany proces jest beanem CDI nazwanym id procesu."),
("Co zastępuje listę zadań w teście przez API procesu?", ["UserTaskInstances", "Metoda workItems() instancji", "Endpoint /usertasks", "Log silnika"], 1, "completeWorkItem kończy zadanie z wynikami."),
("Co daje @InjectMock na beanie PaymentService?", ["Restart aplikacji", "Podmianę beana na mock Mockito na czas testu", "Wyłączenie zadania serwisowego", "Nagranie wywołań HTTP"], 1, "Pozwoliło sprawdzić gałąź niedostępną z prawdziwym beanem."),
("Jaką odpowiedź dał start procesu, gdy mock rzucił wyjątek?", ["201 z błędem w zmiennej", "500 z failedNodeId charge", "400", "Instancja czekała"], 1, "Treść zawierała komunikat gateway down."),
("Dlaczego test zobaczył aktywną instancję, której sam nie utworzył?", ["Błąd silnika", "Instancje w pamięci są wspólne dla całego przebiegu testów", "Data Index", "Mock"], 1, "Sprawdzaj instancje po id, nie całą listę."),
],
)
