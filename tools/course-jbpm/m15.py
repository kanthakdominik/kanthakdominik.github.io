import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm15_code.py'))
code = C['code']

M = dict(
n=15, t="Management Console", short="Management Console", track="Dane i operacje",
intro="Operator nie będzie pisał zapytań GraphQL. Apache KIE ma do tego Management Console: aplikację w przeglądarce, która łączy się z usługą procesu, pokazuje instancje, zadania i timery z Data Indexu i pozwala na nich działać. W tym module uruchamiamy konsolę 10.2.0 z obrazu kontenera obok usługi z modułu 14 i przechodzimy przez jej ekrany. Przy okazji sprawdzamy, które zapytania wysyła pod spodem, bo od tego zależy, czy dana operacja jest bezpieczna.",
lessons=[
("Uruchomienie i połączenie", r"""
<p>Konsola to statyczna aplikacja serwowana przez Apache httpd z obrazu kontenera. Jej konfiguracja ma tylko trzy zmienne: nazwę aplikacji i dwa ustawienia klienta OIDC. Adresu usługi procesu nie podaje się przy starcie:</p>
""" + code('text', C['RUN']) + r"""
<p>Po otwarciu <code>http://localhost:8280</code> konsola wita przyciskiem <em>Connect to a runtime</em>. W oknie podaje się alias i adres usługi procesu. Konsola działa w przeglądarce i wysyła zapytania prosto do usługi, więc usługa musi zezwolić na żądania z innego pochodzenia:</p>
""" + code('text', C['CORS']) + r"""
<p>Po połączeniu narzędzia przeglądarki pokazały trzy pierwsze żądania:</p>
""" + code('text', C['CONNECT']) + r"""
<ol>
<li><strong>Konsola najpierw szuka OIDC w usłudze.</strong> Pyta o konfigurację OpenID Connect pod <code>/q/oidc</code>. Usługa z wyłączonym OIDC odpowiada 404, więc konsola uznaje ją za niezabezpieczoną i pokazuje użytkownika <em>Unknown user</em>.</li>
<li><strong>Wszystkie dane idą przez GraphQL usługi.</strong> W architekturze kompaktowej to ten sam adres co procesy. Konsola nie ma własnej bazy ani backendu.</li>
<li><strong>Połączeń może być kilka.</strong> Każda usługa procesu to osobne połączenie z własnym aliasem, a adres usługi trafia do ścieżki w przeglądarce, na przykład <code>/http%3A%2F%2Flocalhost%3A8080/processes</code>.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Cockpit i Operate</b></div><p>Cockpit w Camundzie 7 i Operate w Camundzie 8 są częścią platformy i znają swój silnik od startu. Management Console jest osobną aplikacją, która łączy się z dowolną liczbą usług procesu, bo w Apache KIE każda usługa to osobny silnik z własnymi procesami.</p></aside>
"""),
("Lista i szczegóły instancji", r"""
<p>Ekran <em>Process Instances</em> pokazuje domyślnie instancje aktywne, z filtrem po stanie i kluczu biznesowym oraz przyciskami operacji na zaznaczonych wierszach: <em>Abort selected</em>, <em>Skip selected</em> i <em>Retry selected</em>. Każdy wiersz ma nazwę procesu z kluczem biznesowym i odnośnik do endpointu usługi.</p>
<p>Po kliknięciu instancji widać jej szczegóły. Ekran składa się z kilku kart:</p>
<table>
<thead><tr><th>Karta</th><th>Co pokazuje</th></tr></thead>
<tbody>
<tr><td><em>Details</em></td><td>Nazwa, klucz biznesowy, stan, id, endpoint, czasy startu i ostatniej zmiany</td></tr>
<tr><td><em>Variables</em></td><td>Zmienne jako drzewo JSON z typami, z możliwością edycji i przyciskiem <em>Save</em></td></tr>
<tr><td><em>Timeline</em></td><td>Odwiedzone węzły z czasem i aktywny węzeł, tu <em>Ship</em></td></tr>
<tr><td><em>Jobs</em></td><td>Timery instancji ze stanem i terminem, tu przypomnienie za godzinę</td></tr>
<tr><td><em>Node Trigger</em></td><td>Ręczne uruchomienie wybranego węzła</td></tr>
</tbody>
</table>
<p>Edycja zmiennych w konsoli korzysta z mutacji, która w module 14 skasowała pozostałe zmienne. Poprawiłem nazwisko klienta w instancji S-4 i sprawdziłem, co konsola wysłała:</p>
""" + code('text', C['VARS']) + r"""
<p>Konsola wysyła komplet zmiennych, a nie tylko zmienioną, więc nic nie zginęło. Kwota trafiła jako <code>250</code> zamiast <code>250.0</code>, bo konsola pokazuje ją jako liczbę całkowitą, ale silnik zamienił ją z powrotem na typ zmiennej. Przy zmiennych z ułamkiem warto jednak sprawdzić wynik w usłudze.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Zmiana w konsoli to zmiana na produkcji</b></div><p>Konsola nie ma trybu podglądu ani historii zmian zmiennych. Każdy <em>Save</em> od razu zmienia stan instancji w usłudze. Dostęp do konsoli na produkcji daj tylko osobom, które mogłyby równie dobrze wysłać takie zapytanie ręcznie.</p></aside>
"""),
("Diagram procesu", r"""
<p>Na ekranie szczegółów nie było diagramu. Konsola pokazuje go tylko wtedy, gdy usługa udostępnia obrazy procesów, a to robi osobny dodatek:</p>
""" + code('xml', r"""<dependency>
  <groupId>org.kie</groupId>
  <artifactId>kie-addons-quarkus-process-svg</artifactId>
</dependency>""") + r"""
<p>Dodatek nie rysuje diagramu sam. Czyta pliki SVG z zasobów aplikacji, po jednym na proces, a dla instancji koloruje w nich odwiedzone węzły:</p>
""" + code('text', C['SVG_DIR']) + r"""
<p>Moje modele powstały w generatorze, więc nie miały plików SVG. Wyeksportowałem je z bpmn-js, tej samej biblioteki, która rysuje diagramy na tej stronie, i sprawdziłem endpointy dodatku:</p>
""" + code('text', C['SVG_RUN']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Diagram instancji wymaga SVG z edytora KIE</b></div><p>Obraz samej definicji zadziałał po usunięciu nagłówka DOCTYPE, ale kolorowanie instancji skończyło się błędem 500. Dodatek oczekuje pliku w takim układzie, jaki eksportuje edytor BPMN z Apache KIE, a eksport z bpmn-js ma inną strukturę elementów.</p></div>
<p>W praktyce plik SVG eksportuje się z edytora BPMN z Apache KIE i kładzie w tym katalogu pod nazwą równą id procesu. Jeśli modele powstają w innym narzędziu, konsola będzie działać, tylko bez diagramu, a o położeniu instancji powie karta <em>Timeline</em>.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camundzie</span><b>Diagram z samego BPMN</b></div><p>Cockpit i Operate rysują diagram z XML modelu przy użyciu bpmn-js i nakładają na niego tokeny. Nie potrzebują osobnych plików graficznych, więc model z dowolnego edytora wygląda tak samo.</p></aside>
"""),
("Zadania i formularze", r"""
<p>Ekran <em>Tasks</em> pokazuje zadania w stanach <code>Ready</code> i <code>Reserved</code>. Ponieważ usługa nie ma uwierzytelniania, konsola pozwala wybrać, w czyim imieniu działasz: sekcja <em>Impersonate</em> przyjmuje nazwę użytkownika i grupy. Wpisałem <code>piotr</code> z grupą <code>warehouse</code>.</p>
<p>Formularz zadania konsola buduje sama ze schematu JSON zadania, ale tylko wtedy, gdy zadanie ma dane do wypełnienia. Dla tego testu dodałem proces <code>parcel</code> z zadaniem, które ma wejście i dwa wyjścia:</p>
""" + code('xml', C['PARCEL']) + r"""
<p>Formularz pokazał pola <em>Fragile</em>, <em>Tracking</em> i <em>Order id</em> z wartością S-4. Pod spodem konsola rozmawiała z nowym API zadań z modułu 7:</p>
""" + code('text', C['TASK_REQ']) + r"""
<ol>
<li><strong>Przyciski to dozwolone przejścia.</strong> Konsola pyta usługę, co wolno zrobić z zadaniem, i pokazuje tylko te operacje. Dla zadania w stanie <code>Ready</code> był to <em>Claim</em>, dla przejętego <em>Complete</em>, <em>Release</em> i <em>Skip</em>.</li>
<li><strong>Ekran nie odświeża się po przejęciu.</strong> Po <em>Claim</em> pola zostały zablokowane, a przycisk nie zmienił się, dopóki nie otworzyłem zadania ponownie.</li>
<li><strong><em>Skip</em> jest zawsze pod ręką.</strong> Jak w module 7, silnik nie sprawdza, czy zadanie da się pominąć, więc przycisk pojawia się przy każdym przejętym zadaniu.</li>
</ol>
<p>Zadanie <em>Ship</em> z procesu <code>shop</code> nie ma wyjść i konsola nie potrafi go obsłużyć:</p>
""" + code('text', C['NOFORM']) + r"""
<div class="call warn"><div class="call-h"><span class="tag">Pułapka</span><b>Zadanie bez wyjść nie ma przycisków</b></div><p>Przy zadaniu bez danych konsola pokazuje tylko komunikat o braku formularza, bez <em>Claim</em> i <em>Complete</em>. Takie zadanie trzeba zakończyć przez API zadań albo dodać mu choćby jedno wyjście, na przykład pole komentarza.</p></div>
"""),
("Operacje i ich skutki", r"""
<p>Konsola pozwala też działać na instancjach i timerach. Sprawdziłem dwie operacje, które w praktyce są najczęstsze: ręczne uruchomienie węzła i przerwanie instancji.</p>
""" + code('text', C['OPS']) + r"""
<table>
<thead><tr><th>Operacja w konsoli</th><th>Mutacja GraphQL</th><th>Co zauważyłem</th></tr></thead>
<tbody>
<tr><td><em>Node Trigger</em></td><td><code>NodeInstanceTrigger</code></td><td>Skrypt przypomnienia wykonał się od razu, a zadanie <em>Ship</em> nadal czeka</td></tr>
<tr><td><em>Abort selected</em></td><td><code>ProcessInstanceAbort</code></td><td>Instancja przerwana bez pytania o potwierdzenie, okno pojawia się po fakcie</td></tr>
<tr><td><em>Save</em> zmiennych</td><td><code>ProcessInstanceUpdateVariables</code></td><td>Wysyła komplet zmiennych, więc nie kasuje pozostałych</td></tr>
<tr><td>Formularz zadania</td><td>REST <code>/usertasks/.../transition</code></td><td>Przyciski zależą od dozwolonych przejść</td></tr>
</tbody>
</table>
<div class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Przerwanie zaznaczonych nie pyta</b></div><p>Przycisk <em>Abort selected</em> od razu wysyła mutację dla wszystkich zaznaczonych instancji. Okno z listą przerwanych procesów pojawia się dopiero po wykonaniu, z jednym przyciskiem <em>OK</em>. Na liście z filtrem, który zaznacza więcej niż myślisz, to łatwa droga do pomyłki, której nie da się cofnąć.</p></div>
<p>Najważniejsza uwaga dotyczy jednak tożsamości. Bez OIDC sekcja <em>Impersonate</em> pozwala każdemu wpisać dowolnego użytkownika i dowolne grupy, a usługa przyjmuje je z parametrów zapytania. W module 19 włączymy uwierzytelnianie i zobaczymy, jak zmienia to zachowanie konsoli i usługi.</p>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Konsola bez OIDC tylko lokalnie</b></div><p>Konsolę połączoną z usługą bez uwierzytelniania traktuj jak narzędzie programisty na własnym komputerze. Na środowiskach współdzielonych usługa i konsola muszą mieć OIDC, a operacje masowe warto wykonywać skryptem, który najpierw pokazuje listę instancji do zmiany.</p></aside>
"""),
],
quiz=[
("Gdzie podaje się adres usługi procesu dla konsoli 10.2.0?", ["W zmiennej środowiskowej przy starcie kontenera", "W oknie Connect to a runtime w przeglądarce", "W application.properties konsoli", "Konsola znajduje usługi sama"], 1, "Obraz ma tylko zmienne nazwy aplikacji i klienta OIDC."),
("Czego wymaga usługa procesu, żeby konsola mogła się z nią połączyć?", ["Kafki", "CORS dla adresu konsoli", "Osobnej bazy konsoli", "Keycloaka"], 1, "Konsola działa w przeglądarce i woła usługę bezpośrednio."),
("Co wysyła przycisk Save przy zmiennych instancji?", ["Tylko zmienioną zmienną", "Komplet zmiennych przez ProcessInstanceUpdateVariables", "PATCH na endpoint procesu", "Nic, to podgląd"], 1, "Dzięki temu pozostałe zmienne nie znikają."),
("Dlaczego konsola nie pokazała diagramu instancji?", ["Diagramy są płatne", "Brak dodatku process-svg i pliku SVG z edytora KIE", "Data Index nie zna węzłów", "Przeglądarka blokuje SVG"], 1, "SVG z bpmn.io dał 500 przy kolorowaniu instancji."),
("Skąd konsola bierze przyciski przy zadaniu?", ["Z ustawień konsoli", "Z dozwolonych przejść zwracanych przez /usertasks/.../transition", "Z modelu BPMN", "Zawsze pokazuje wszystkie"], 1, "Dla Ready był Claim, dla Reserved Complete, Release i Skip."),
("Co konsola pokazała przy zadaniu Ship bez wyjść?", ["Pusty formularz z Complete", "Komunikat Cannot show task form, bez przycisków", "Błąd 500", "Zadanie zniknęło"], 1, "Trzeba dodać wyjście albo kończyć zadanie przez API."),
("Co się dzieje po kliknięciu Abort selected?", ["Okno potwierdzenia", "Instancje są od razu przerwane, okno pojawia się po fakcie", "Instancje trafiają do kosza", "Nic bez uprawnień"], 1, "Tej operacji nie da się cofnąć."),
],
)
