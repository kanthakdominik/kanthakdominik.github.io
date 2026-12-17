import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm19_code.py'))
code = C['code']

M = dict(
n=19, t="Bezpieczeństwo", short="Bezpieczeństwo", track="Produkcja i na koniec",
intro="Wygenerowane endpointy procesów i zadań nie mają żadnej ochrony, dopóki jej nie dodasz, a w zadaniach użytkownika tożsamość pochodzi z parametrów adresu. W tym module zamykamy usługę płatności za Keycloakiem przez OIDC i sprawdzamy, co to naprawdę zmienia. Okaże się, że samo logowanie nie wystarcza: silnik dalej wierzy parametrom user i group, dopóki nie włączysz osobnej właściwości Kogito. Potem dodajemy role dla operacji administracyjnych, podszywanie się dla administratora i omijamy pułapkę w uprawnieniach Quarkusa.",
lessons=[
("Domyślnie wszystko jest otwarte", r"""
<p>Zacznijmy od usługi z modułu 17, w której zadanie <code>ManualCheck</code> jest teraz przypisane do grupy <code>ops</code> przez <code>GroupId</code>. Nie ma w niej żadnego rozszerzenia bezpieczeństwa. Oto co może zrobić ktokolwiek, kto dosięgnie portu 8080:</p>
""" + code('text', C['OPEN']) + r"""
<p>Anonimowe wywołanie uruchomiło proces, a potem, podając w adresie <code>user=olek&amp;group=ops</code>, przejęło i zakończyło zadanie, które miało trafić do zespołu operacyjnego. Silnik zapisał olka jako właściciela, choć olek nic nie zrobił. W module 7 widzieliśmy, że parametry <code>user</code> i <code>group</code> służą do sprawdzania uprawnień do zadań. Bez uwierzytelniania to tylko deklaracja, którą każdy może wpisać.</p>
<table>
<thead><tr><th>Endpoint</th><th>Co pozwala zrobić bez ochrony</th></tr></thead>
<tbody>
<tr><td><code>POST /payment</code>, <code>PUT/PATCH /payment/{id}</code></td><td>Uruchamiać instancje i zmieniać ich zmienne</td></tr>
<tr><td><code>DELETE /payment/{id}</code></td><td>Przerywać dowolne instancje</td></tr>
<tr><td><code>/usertasks/instance</code></td><td>Czytać, przejmować i kończyć zadania jako dowolny użytkownik</td></tr>
<tr><td><code>/management/processes/...</code></td><td>Ponawiać i pomijać węzły, przerywać instancje</td></tr>
<tr><td><code>/graphql</code> w architekturze compact</td><td>Czytać historię wszystkich instancji i ich zmiennych</td></tr>
</tbody>
</table>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Uwierzytelnianie jest częścią platformy</b></div><p>Camunda 8 wymaga tokenu od Identity albo zewnętrznego dostawcy OIDC dla API Orchestration Cluster i ma autoryzacje na poziomie zasobów. W Camundzie 7 REST API też startuje bez ochrony, ale silnik ma własny serwis autoryzacji z uprawnieniami do definicji, instancji i zadań. W Apache KIE ochronę dokładasz sam, z narzędzi Quarkusa.</p></aside>
"""),
("Logowanie przez OIDC", r"""
<p>Najprostszy sposób na prawdziwe tokeny to Keycloak w trybie deweloperskim z realmem wczytanym z pliku. Realm kursu ma trzy role i trzech użytkowników: anna jest urzędniczką, olek należy do zespołu ops, admin administruje:</p>
""" + code('json', C['REALM']) + code('text', C['KC_RUN']) + r"""
<p>Po stronie usługi wystarczy rozszerzenie <code>quarkus-oidc</code> i kilka właściwości. Typ aplikacji <code>service</code> oznacza, że usługa tylko sprawdza tokeny w nagłówku <code>Authorization</code> i nie przekierowuje do strony logowania:</p>
""" + code('xml', C['POM_OIDC']) + code('properties', C['PROPS_OIDC']) + r"""
<ol>
<li><strong>Uprawnienie <code>all</code> wymaga zalogowania na każdej ścieżce.</strong> Dotyczy to procesów, zadań, zarządzania i dokumentacji OpenAPI.</li>
<li><strong>Sondy zdrowia zostają otwarte.</strong> Kubernetes nie ma tokenu, więc <code>/q/health/*</code> dostaje politykę <code>permit</code>. Bardziej szczegółowa ścieżka wygrywa z <code>/*</code>.</li>
<li><strong>Sekret klienta nie powinien leżeć w pliku.</strong> W kontenerze podajesz go zmienną <code>QUARKUS_OIDC_CREDENTIALS_SECRET</code>.</li>
</ol>
<p>Tokeny do testów pobieramy krótkim skryptem, który używa przepływu hasłowego. W prawdziwej aplikacji token przychodzi z frontendu po zalogowaniu użytkownika:</p>
""" + code('sh', C['TOK']) + code('text', C['TOKEN_CLAIMS']) + r"""
<p>Token anny zawiera jej nazwę w <code>preferred_username</code> i role realmu w <code>realm_access.roles</code>. Quarkus odczytuje stamtąd role bez dodatkowej konfiguracji. Wynik po restarcie usługi:</p>
""" + code('text', C['OIDC_RUN']) + r"""
<p>Bez tokenu i ze zmyślonym tokenem usługa odpowiada 401, sonda zdrowia działa bez logowania, a anna z ważnym tokenem uruchamia proces.</p>
"""),
("Tożsamość w zadaniach", r"""
<p>Usługa wymaga teraz tokenu, więc wydaje się, że problem z pierwszej lekcji zniknął. Sprawdźmy, co może zrobić zalogowana anna, która nie należy do grupy <code>ops</code>:</p>
""" + code('text', C['IMPOSTOR']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Zalogowany użytkownik dalej podaje dowolną tożsamość</b></div><p>Bez parametrów lista zadań anny jest pusta, bo silnik użył jej tożsamości z tokenu. Wystarczy jednak dopisać <code>user=olek&amp;group=ops</code>, żeby zobaczyć, przejąć i zakończyć zadanie olka. Logowanie potwierdza tylko, że ktoś jest użytkownikiem systemu. Silnik nadal wierzy parametrom adresu bardziej niż tokenowi.</p></div>
<p>Za to, komu silnik wierzy, odpowiada właściwość Kogito, która domyślnie jest wyłączona. Można ją ustawić w czasie działania, bez przebudowy:</p>
""" + code('properties', C['PROPS_AUTH']) + code('text', C['AUTH_ON']) + r"""
<table>
<thead><tr><th>Próba</th><th><code>auth.enabled=false</code></th><th><code>auth.enabled=true</code></th></tr></thead>
<tbody>
<tr><td>anna listuje zadania z <code>user=olek&amp;group=ops</code></td><td>1 zadanie</td><td>Pusta lista, parametry pominięte</td></tr>
<tr><td>olek listuje zadania bez parametrów</td><td>Według tokenu</td><td>1 zadanie, rola <code>ops</code> działa jak grupa</td></tr>
<tr><td>anna przejmuje zadanie jako olek</td><td>200, właściciel olek</td><td>403 z komunikatem o braku uprawnień</td></tr>
<tr><td>anna czyta jedno zadanie po identyfikatorze</td><td>200</td><td>200</td></tr>
</tbody>
</table>
<p>Role z tokenu stają się grupami silnika, więc <code>GroupId</code> zadania musi odpowiadać nazwie roli w Keycloaku. Stare API zadań z adresów procesu stosuje te same zasady:</p>
""" + code('text', C['OLD_API']) + r"""
<p>Jedna rzecz zostaje otwarta: pojedyncze zadanie odczytane po identyfikatorze zwraca 200 każdemu zalogowanemu użytkownikowi, tak jak w module 7. Zadanie nie wyświetla się annie na liście, ale jeśli zna jego identyfikator, zobaczy dane wejściowe, w tym kwotę.</p>
"""),
("Role i podszywanie się", r"""
<p>Nawet z włączoną tożsamością w zadaniach anna może zrobić sporo rzeczy, które nie powinny należeć do urzędniczki:</p>
""" + code('text', C['STILL_OPEN']) + r"""
<p>Przerwanie instancji, operacje zarządzania i lista wszystkich instancji z ich zmiennymi wymagają tylko zalogowania. Silnik nie ma uprawnień do instancji procesów, więc zamykamy te ścieżki politykami ról Quarkusa. Przy okazji pozwalamy administratorowi podszywać się pod innych w zadaniach, żeby mógł pomóc, gdy ktoś jest na urlopie:</p>
""" + code('properties', C['PROPS_ROLES']) + r"""
<p>Po restarcie anna nie mogła już nawet uruchomić procesu:</p>
""" + code('text', C['METHOD_TRAP']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Uprawnienie z metodami blokuje pozostałe metody</b></div><p>Uprawnienie <code>abort</code> dotyczy ścieżki <code>/payment/*</code>, która obejmuje też samo <code>/payment</code>, i wymienia tylko metodę <code>DELETE</code>. Gdy na najbardziej szczegółowej ścieżce są tylko uprawnienia z metodami, Quarkus odrzuca każdą inną metodę, zamiast spaść do ogólnego <code>/*</code>. POST i GET dostały 403 dla wszystkich.</p></div>
<p>Poprawka polega na dodaniu drugiego uprawnienia dla tej samej ścieżki, z pozostałymi metodami:</p>
""" + code('properties', C['PROPS_FIX']) + code('text', C['ROLES_RUN']) + r"""
<ol>
<li><strong>Przerywanie i zarządzanie należą do admina.</strong> anna dostaje 403 na <code>DELETE</code> i <code>/management</code>, admin 200.</li>
<li><strong>Admin bez parametrów widzi swoje zadania.</strong> Nie należy do grupy <code>ops</code>, więc jego lista jest pusta.</li>
<li><strong>Z parametrami admin działa jako olek.</strong> Rola <code>admin</code> jest na liście ról, które mogą się podszywać, więc silnik używa tożsamości z adresu.</li>
<li><strong>anna z parametrami dostaje pustą listę.</strong> Silnik po cichu ignoruje próbę, zamiast zwrócić 403.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Autoryzacje zamiast ścieżek</b></div><p>W Camundzie uprawnienia nadaje się do zasobów: definicji procesu, instancji, zadania, z rodzajami dostępu takimi jak odczyt czy aktualizacja. W Apache KIE uprawnienia do zadań sprawdza silnik według przydziału, a wszystko inne zabezpieczasz na poziomie ścieżek HTTP. Nie da się w ten sposób powiedzieć, że anna widzi tylko swoje instancje procesu. To trzeba napisać we własnym endpoincie.</p></aside>
"""),
("Lista kontrolna przed produkcją", r"""
<p>Zebrane razem wnioski z tego modułu i poprzednich, ułożone w kolejności, w jakiej warto je sprawdzić przed wystawieniem usługi:</p>
<table>
<thead><tr><th>Sprawdź</th><th>Dlaczego</th></tr></thead>
<tbody>
<tr><td>Rozszerzenie OIDC i uprawnienie <code>authenticated</code> dla <code>/*</code></td><td>Bez tego każdy, kto dosięgnie portu, steruje procesami</td></tr>
<tr><td><code>kogito.security.auth.enabled=true</code></td><td>Inaczej zalogowany użytkownik podaje dowolną tożsamość w parametrach</td></tr>
<tr><td>Nazwy ról w Keycloaku równe <code>GroupId</code> w modelach</td><td>Role z tokenu są grupami silnika</td></tr>
<tr><td>Polityki ról dla <code>DELETE</code>, <code>/management</code> i <code>/graphql</code></td><td>Silnik nie ma uprawnień do instancji</td></tr>
<tr><td>Każda ścieżka z uprawnieniem metodowym ma też uprawnienie dla pozostałych metod</td><td>Inaczej Quarkus odrzuca resztę metod</td></tr>
<tr><td>Podszywanie tylko dla wąskiej roli</td><td>Rola na liście działa jak każdy użytkownik</td></tr>
<tr><td>Sondy zdrowia otwarte, reszta <code>/q</code> zamknięta</td><td>Dokumentacja OpenAPI i metryki zdradzają strukturę usługi</td></tr>
<tr><td>Sekret klienta w zmiennej środowiskowej</td><td>Plik <code>application.properties</code> trafia do obrazu i repozytorium</td></tr>
<tr><td>Konsola zarządzania z własnym klientem OIDC</td><td>Bez klienta OIDC pokazuje „Unknown user” (moduł 15), a zabezpieczona usługa przyjmuje tylko wywołania z tokenem</td></tr>
</tbody>
</table>
<p>Najważniejszy wniosek dotyczy podziału odpowiedzialności. Quarkus odpowiada na pytanie, kto wywołuje usługę i czy ma rolę do danej ścieżki. Silnik odpowiada tylko na pytanie, czy dany użytkownik może wykonać przejście w konkretnym zadaniu. Wszystko pomiędzy, na przykład to, kto widzi które instancje, jest Twoim kodem.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Sprawdzaj z tokenem innego użytkownika</b></div><p>Każdy z problemów w tym module wyszedł dopiero wtedy, gdy ktoś spróbował zrobić coś cudzym kontem albo cudzym identyfikatorem. Testy bezpieczeństwa procesów pisz tak samo: pobierz tokeny dla dwóch ról i sprawdzaj, że druga rola dostaje 403 albo pustą listę tam, gdzie powinna.</p></aside>
"""),
],
quiz=[
("Skąd silnik bierze użytkownika zadania w usłudze bez zabezpieczeń?", ["Z tokenu", "Z parametrów user i group w adresie", "Z nagłówka Host", "Z sesji HTTP"], 1, "Każdy może wpisać dowolną wartość."),
("Co oznacza quarkus.oidc.application-type=service?", ["Logowanie przez przekierowanie do Keycloaka", "Usługa tylko sprawdza tokeny w nagłówku Authorization", "Wyłączenie OIDC", "Tryb klienta"], 1, "Brak przekierowań do strony logowania."),
("Co zmienia kogito.security.auth.enabled=true?", ["Włącza OIDC", "Silnik bierze tożsamość z tokenu i ignoruje parametry user i group", "Szyfruje zmienne", "Wyłącza stare API zadań"], 1, "Domyślnie jest false."),
("Jak silnik traktuje role z tokenu?", ["Ignoruje je", "Jako grupy, porównywane z GroupId zadania", "Jako ActorId", "Tylko dla admina"], 1, "Rola ops dała dostęp do zadania grupy ops."),
("Co się stało po dodaniu uprawnienia z methods=DELETE dla /payment/*?", ["Nic", "Inne metody na /payment zaczęły dostawać 403", "DELETE przestał działać", "Usługa nie wystartowała"], 1, "Potrzebne jest drugie uprawnienie z pozostałymi metodami."),
("Co dostaje anna, gdy próbuje się podszyć bez roli z listy?", ["403", "Pustą listę zadań", "500", "Zadania olka"], 1, "Silnik po cichu ignoruje parametry."),
("Co zostało otwarte dla każdego zalogowanego nawet z włączoną tożsamością?", ["Nic", "Odczyt pojedynczego zadania po identyfikatorze", "Kończenie cudzych zadań", "Endpoint /management"], 1, "GET zadania zwracał 200 także annie."),
],
)
