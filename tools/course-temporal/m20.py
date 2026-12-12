import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm20_code.py'))
code = C['code']

M = dict(
n=20, t="Operacje i Temporal Cloud", short="Operacje i Cloud", track="Produkcja",
intro="Moduł 18 pokazał, jak postawić serwer, a moduł 19, jak stroić workery. Ten moduł dotyczy codziennej pracy z działającym systemem: przestrzeni nazw i retencji, limitów chroniących serwer, operacji wsadowych, zabezpieczeń i wreszcie Temporal Cloud jako alternatywy dla własnej instalacji. Operacje na serwerze sprawdziliśmy na serwerze 1.32.3 i w kodzie źródłowym tej wersji. Konta Temporal Cloud w tym środowisku nie mamy, więc część o chmurze opiera się na dokumentacji i cenniku z grudnia 2026 roku, a jedyne, co liczyliśmy sami, to akcje z historii naszych własnych workflow.",
lessons=[
("Przestrzenie nazw i retencja", r"""
<p>Przestrzeń nazw to jednostka izolacji w Temporalu. Identyfikatory workflow muszą być unikalne tylko w jej obrębie, limity tempa, retencja, archiwizacja i uprawnienia ustawia się dla każdej osobno, a w Temporal Cloud przestrzeń nazw jest też jednostką rozliczenia. Typowy podział to jedna przestrzeń na aplikację lub zespół i środowisko, na przykład <code>orders-prod</code> i <code>orders-staging</code>. Założyliśmy przestrzeń, zmieniliśmy jej retencję i spróbowaliśmy ustawić zbyt krótką:</p>
""" + code('text', C['NS']) + r"""
<p>Retencja mówi, jak długo historia zakończonego workflow zostaje w bazie. Po tym czasie serwer ją usuwa, a workflow znika z listy i nie można go już odpytać ani odtworzyć. Dolną granicę wyznaczają dwa ustawienia konfiguracji dynamicznej:</p>
""" + code('go', C['MIN_RET']) + r"""
<table>
<thead><tr><th>Decyzja</th><th>Co wziąć pod uwagę</th></tr></thead>
<tbody>
<tr><td>Długość retencji</td><td>Ile czasu zespół potrzebuje na analizę błędu i reset z modułu 10; zbyt długa retencja to po prostu więcej danych w bazie</td></tr>
<tr><td>Archiwizacja</td><td>Gdy historie trzeba trzymać dłużej, na przykład z powodów audytowych, serwer może je przenosić do magazynu obiektowego zamiast trzymać w bazie</td></tr>
<tr><td>Przestrzeń globalna</td><td>Flaga <code>--global</code> włącza replikację między klastrami; wymaga co najmniej 24 godzin retencji</td></tr>
<tr><td>Usuwanie</td><td><code>temporal operator namespace delete</code> usuwa przestrzeń razem z wykonaniami; w produkcji raczej się tego nie robi</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Retencja zamiast czyszczenia historii</b></div><p>W Camundzie 7 historię czyściło się zadaniem <code>historyCleanup</code> według <code>historyTimeToLive</code> definicji procesu, a w Camundzie 8 dane w Operate i Tasklist wygasają według polityki indeksów. Temporal ustawia retencję dla całej przestrzeni nazw, bez rozróżnienia typów workflow. Jeśli różne procesy wymagają bardzo różnej retencji, to sygnał, że powinny żyć w osobnych przestrzeniach.</p></aside>
"""),
("Limity i operacje wsadowe", r"""
<p>Frontend chroni resztę klastra limitami tempa dla każdej przestrzeni nazw. Domyślny limit <code>frontend.namespaceRPS</code> to 2400 wywołań na sekundę na instancję frontendu, a <code>frontend.globalNamespaceRPS</code> pozwala ustawić jeden limit dla całego klastra. Żeby zobaczyć ich działanie, uruchomiliśmy drugi serwer deweloperski z limitem 5 wywołań na sekundę i startowaliśmy 40 workflow najszybciej, jak się da:</p>
""" + code('text', C['RATE']) + r"""
<ol>
<li><strong>Serwer odrzuca nadmiar.</strong> Gołe wywołania gRPC dostały <code>RESOURCE_EXHAUSTED</code> w 35 przypadkach na 40. Przeszło tylko tyle, ile mieściło się w limicie.</li>
<li><strong>SDK ponawia za ciebie.</strong> Te same starty przez <code>WorkflowClient</code> zakończyły się bez błędu, ale trwały 9,3 sekundy, czyli nieco ponad 4 starty na sekundę. Klient ponawiał odrzucone wywołania z narastającym odstępem.</li>
<li><strong>Limit widać jako opóźnienie, nie błąd.</strong> W aplikacji przekroczony limit objawia się wolniejszymi startami, sygnałami i pollingiem. Dlatego błędy <code>RESOURCE_EXHAUSTED</code> w metrykach <code>request_failure</code> SDK i serwera warto mieć na wykresie.</li>
</ol>
<p>Drugim codziennym narzędziem są operacje wsadowe. Każde polecenie, które przyjmuje <code>--query</code>, uruchamia zadanie wsadowe na serwerze, wykonywane przez usługę worker z modułu 18. Po teście limitu na głównym serwerze zostało 40 workflow bez workera, więc zakończyliśmy je jednym poleceniem:</p>
""" + code('text', C['BATCH']) + r"""
<p>Tym samym mechanizmem działają <code>workflow cancel</code>, <code>signal</code>, <code>reset</code> z modułu 10 i <code>delete</code>.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Zapytanie najpierw policz</b></div><p>Operacja wsadowa działa na wszystkim, co pasuje do zapytania w chwili startu, i nie da się jej cofnąć. Przed <code>terminate</code> albo <code>reset</code> uruchom <code>temporal workflow count</code> z tym samym zapytaniem i sprawdź, czy liczba zgadza się z oczekiwaniem.</p></aside>
"""),
("Bezpieczeństwo", r"""
<p>Serwer deweloperski i świeżo zainstalowany klaster przyjmują każde wywołanie od każdego, kto dotrze do portu 7233. Domyślny <code>noopAuthorizer</code> zezwala na wszystko, a TLS jest wyłączony. Dokumentacja wprost nazywa taki stan niebezpiecznym w produkcji. Zabezpieczenie ma trzy warstwy, konfigurowane w pliku serwera:</p>
""" + code('yaml', C['TLS']) + r"""
<table>
<thead><tr><th>Warstwa</th><th>Co chroni</th><th>Klucze konfiguracji</th></tr></thead>
<tbody>
<tr><td>mTLS między usługami</td><td>Ruch między frontendem, history, matching i worker</td><td><code>global.tls.internode</code></td></tr>
<tr><td>mTLS frontendu</td><td>Połączenia klientów i workerów; <code>requireClientAuth</code> wymaga certyfikatu klienta</td><td><code>global.tls.frontend</code></td></tr>
<tr><td>Autoryzacja</td><td>Kto może co robić w której przestrzeni nazw</td><td><code>global.authorization</code>: <code>authorizer</code>, <code>claimMapper</code>, <code>jwtKeyProvider</code></td></tr>
</tbody>
</table>
<p>Autoryzacja składa się z dwóch elementów. <strong>ClaimMapper</strong> zamienia tożsamość wywołującego, czyli token JWT albo certyfikat, na role. <strong>Authorizer</strong> przy każdym wywołaniu decyduje na podstawie tych ról, czy je wpuścić. Wartość <code>default</code> włącza wbudowane implementacje: mapper sprawdza podpis tokenu kluczami z adresu JWKS i czyta uprawnienia w postaci <code>przestrzeń:rola</code>, gdzie rola to <code>read</code>, <code>write</code>, <code>worker</code> albo <code>admin</code>. Pusta wartość oznacza implementacje „noop”, które niczego nie sprawdzają. Specjalna przestrzeń <code>temporal-system</code> nadaje role w całym klastrze, więc <code>temporal-system:read</code> pozwala czytać wszystkie przestrzenie nazw.</p>
<p>Po stronie narzędzi wygodnie jest trzymać ustawienia połączeń w profilach CLI, zamiast przekazywać adresy i klucze w każdym poleceniu. Profile zapisuje się w pliku TOML:</p>
""" + code('text', C['PROFILES']) + r"""
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Kodek i autoryzacja to różne rzeczy</b></div><p>mTLS i autoryzacja decydują, kto rozmawia z serwerem. Kodek z modułu 16 decyduje, czy serwer w ogóle widzi treść danych. Pełna ochrona danych wrażliwych potrzebuje obu: nawet administrator klastra z rolą <code>temporal-system:admin</code> nie odczyta zaszyfrowanych argumentów bez klucza kodeka.</p></aside>
"""),
("Temporal Cloud: połączenie i rozliczanie", r"""
<p>Temporal Cloud to ten sam serwer i ten sam model programowania, utrzymywany przez Temporal Technologies. Workery nadal działają u ciebie: chmura przejmuje bazę, shardy, aktualizacje z modułu 18 i dyżury, ale nie wykonuje twojego kodu. Zmiana w aplikacji ogranicza się do połączenia. Każda przestrzeń nazw ma własny adres w postaci <code>przestrzeń.konto.tmprl.cloud:7233</code>, a uwierzytelnienie odbywa się kluczem API albo certyfikatem mTLS; obie metody działają z każdym rodzajem adresu:</p>
""" + code('java', C['CLOUD_JAVA']) + r"""
<p>Rozliczenie opiera się na <strong>akcjach</strong>, czyli operacjach, które serwer zapisuje trwale, oraz na przechowywanych danych. Według cennika z 10 grudnia 2026 roku plany wyglądają tak:</p>
<table>
<thead><tr><th>Plan</th><th>Opłata stała</th><th>W cenie</th><th>Akcje</th></tr></thead>
<tbody>
<tr><td>Developer</td><td>Brak; 10% wartości zużycia</td><td>Nic</td><td>50 USD za milion przy każdej skali</td></tr>
<tr><td>Business</td><td>Większa z kwot: 500 USD miesięcznie albo 10% zużycia</td><td>2,5 mln akcji, 2,5 GB aktywnego i 100 GB zatrzymanego magazynu</td><td>Od 50 USD za milion, malejąco do 25 USD powyżej 100 mln</td></tr>
<tr><td>Enterprise, Mission Critical</td><td>Umowa roczna</td><td>10 mln akcji, 10 GB i 400 GB magazynu</td><td>Jak Business</td></tr>
</tbody>
</table>
<p>Akcją jest między innymi start workflow, każda próba aktywności, każdy timer, sygnał, zapytanie, przyjęta lub odrzucona aktualizacja i heartbeat, który dotarł do serwera. Uruchomienie workflow dziecka to dwie akcje, a każde wykonanie harmonogramu trzy. Nie liczą się odtworzenia historii, zduplikowane starty z tym samym identyfikatorem ani heartbeaty zdławione przez SDK. Ponieważ większość akcji zostawia ślad w historii, napisaliśmy skrypt, który szacuje je dla workflow z wcześniejszych modułów:</p>
""" + code('python', C['ACTIONS_PY']) + code('text', C['ACTIONS_OUT']) + r"""
<p>Workflow z dwudziestoma aktywnościami to 21 akcji, czyli przy 50 dolarach za milion około jednej dziesiątej centa. Ciekawszy jest drugi wynik: trzy aktywności przerwane przez <code>shutdownNow()</code> kosztowały podwójnie, bo każda ponowiona próba to nowa akcja, choć w historii nie ma osobnego zdarzenia. Skrypt jest przybliżeniem: pomija zapytania i aktywności lokalne, a dokładne liczby pokazuje panel użycia w chmurze.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Wzorce, które mnożą akcje</b></div><p>Aktywność ponawiana co sekundę przez godzinę, heartbeat co kilka milisekund z wyłączonym dławieniem, odpytywanie stanu workflow zapytaniem w pętli z interfejsu albo timer budzący workflow co sekundę, żeby sprawdzić warunek, który mógłby przyjść sygnałem. Każdy z nich działa poprawnie na własnym serwerze, a w chmurze widać go na fakturze. Polityki ponowień z rozsądnym <code>maximumInterval</code> i sygnały zamiast odpytywania są tańsze w obu miejscach.</p></aside>
"""),
("Wysoka dostępność i wybór", r"""
<p>Zwykła przestrzeń nazw w Temporal Cloud jest replikowana między trzema strefami dostępności jednego regionu i przetrwa utratę jednej z nich. Gdy to nie wystarcza, można dodać replikę w innym regionie, u innego dostawcy chmury albo, w publicznej wersji próbnej, w tym samym regionie. Replika otrzymuje stan asynchronicznie, a przy awarii adres przestrzeni nazw zaczyna przez DNS wskazywać aktywny region:</p>
<table>
<thead><tr><th></th><th>Zwykła przestrzeń</th><th>Przestrzeń z repliką</th></tr></thead>
<tbody>
<tr><td>Zobowiązanie SLA</td><td>99,9% miesięcznie</td><td>99,99% miesięcznie</td></tr>
<tr><td>Utrata danych przy awarii (RPO)</td><td>Nie dotyczy</td><td>Poniżej minuty</td></tr>
<tr><td>Czas przełączenia (RTO)</td><td>Nie dotyczy</td><td>20 minut, przełączenie automatyczne</td></tr>
<tr><td>Koszt</td><td>Zgodnie z cennikiem</td><td>Akcje i magazyn razy dwa</td></tr>
</tbody>
</table>
<p>Przełączenie dotyczy tylko serwera. Workery, bazy danych i usługi, z których korzystają aktywności, muszą przetrwać awarię regionu same, dlatego dokumentacja opisuje dwa wzorce: workery aktywne w obu regionach albo gorącą rezerwę w drugim. Własny klaster daje podobną możliwość przez przestrzenie globalne z flagą <code>--global</code> i replikację między klastrami, ale jej konfiguracja, testy przełączenia i utrzymanie są wtedy po twojej stronie.</p>
<table>
<thead><tr><th>Pytanie</th><th>Raczej własny serwer</th><th>Raczej Temporal Cloud</th></tr></thead>
<tbody>
<tr><td>Czy dane mogą opuścić twoją infrastrukturę?</td><td>Nie, nawet zaszyfrowane</td><td>Tak, zwłaszcza z kodekiem z modułu 16</td></tr>
<tr><td>Czy zespół utrzymuje bazy pod obciążeniem?</td><td>Tak, ma doświadczenie i dyżury</td><td>Nie albo nie chce tego robić</td></tr>
<tr><td>Jak duży jest ruch?</td><td>Bardzo duży i stały, gdzie koszt akcji przewyższa koszt ludzi</td><td>Mały lub średni, zmienny</td></tr>
<tr><td>Jak ważna jest dostępność?</td><td>Wystarczy jeden region</td><td>Potrzebna replikacja między regionami bez własnej pracy</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">W BPMN</span><b>Ten sam wybór co przy Camundzie 8</b></div><p>Camunda 8 oferuje SaaS i Self-Managed. Różnica polega na podziale pracy: w Camunda SaaS w chmurze działają też Operate, Tasklist i konektory, a w Temporal Cloud tylko serwer, bo całą logikę wykonują twoje workery. Dzięki temu migracja między własnym serwerem a chmurą w Temporalu sprowadza się do zmiany adresu i uwierzytelnienia w kliencie.</p></aside>
"""),
],
quiz=[
("Jaka jest minimalna retencja lokalnej przestrzeni nazw w serwerze 1.32.3?", ["1 minuta", "1 godzina", "24 godziny", "7 dni"], 1, "Retencja 30 minut została odrzucona; dla przestrzeni globalnych minimum to 24 godziny."),
("Co się stało z 40 startami przez WorkflowClient przy limicie 5 wywołań na sekundę?", ["35 zakończyło się błędem", "Wszystkie się udały, ale trwały 9,3 s, bo SDK ponawiało odrzucone wywołania", "Serwer się wyłączył", "Wszystkie zostały odrzucone"], 1, "Gołe wywołania gRPC dostały RESOURCE_EXHAUSTED w 35 przypadkach."),
("Co robi temporal workflow terminate --query?", ["Kończy jeden workflow", "Uruchamia zadanie wsadowe na serwerze dla wszystkich pasujących workflow", "Usuwa przestrzeń nazw", "Zmienia retencję"], 1, "temporal batch describe pokazało 40/40."),
("Jaki authorizer ma świeżo zainstalowany serwer?", ["default z JWT", "noopAuthorizer, który zezwala na wszystko", "mTLS", "Żaden, serwer odrzuca wszystko"], 1, "Autoryzację trzeba włączyć w global.authorization."),
("Co wykonuje Temporal Cloud?", ["Serwer i workery", "Tylko serwer; workery z kodem działają u ciebie", "Tylko workery", "Tylko Web UI"], 1, "Zmiana w aplikacji ogranicza się do połączenia."),
("Ile akcji kosztował workflow z trzema aktywnościami przerwanymi przez shutdownNow i ponowionymi?", ["4", "7", "3", "17"], 1, "Każda próba aktywności to akcja, choć ponowienia nie mają osobnych zdarzeń."),
("Jakie SLA ma przestrzeń nazw z repliką w Temporal Cloud?", ["99,9%", "99,99%", "99,999%", "100%"], 1, "Zwykła przestrzeń ma 99,9%; replika podwaja koszt akcji i magazynu."),
],
)
