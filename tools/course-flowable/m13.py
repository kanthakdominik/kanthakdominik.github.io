import os, runpy
C = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'm13_code.py'))
code = C['code']

M = dict(
n=13, t="REST API i zewnętrzni workerzy", short="REST i workerzy", track="Integracje",
intro="Serwer REST Flowable i jego interfejsy, uruchamianie procesów i zapytania przez REST, zadania dla zewnętrznych workerów, worker w Javie ze starterem Spring Boot i worker w Pythonie na samym HTTP, a na koniec bezpieczeństwo: uprawnienia, domyślne ustawienia obrazu Dockera i to, czego nie wystawiać na świat.",
lessons=[
("Serwer REST i jego interfejsy", r"""
<p>Obraz <code>flowable/flowable-rest</code>, uruchomiony w module 3, to gotowa aplikacja Spring Boot ze wszystkimi silnikami i ich interfejsami REST. Każdy silnik ma własną ścieżkę pod wspólnym kontekstem <code>/flowable-rest</code>. Tę samą strukturę dostajesz we własnej aplikacji, gdy dodasz starter <code>flowable-spring-boot-starter-rest</code>, tylko bez gotowego użytkownika i przykładowych procesów.</p>
""" + code('text', C['APIS']) + r"""
<p>Najwygodniejszy punkt startu to <code>/flowable-rest/docs/</code>. Strona Swagger UI pokazuje każdy endpoint z parametrami i pozwala go wywołać z przeglądarki. Przy nauce szybciej jest tam sprawdzić nazwę parametru, niż szukać jej w dokumentacji.</p>
<h4>Wspólne zasady</h4>
<p>Wszystkie listy mają tę samą kopertę: dane w <code>data</code>, a obok liczba wszystkich wyników i parametry stronicowania. Domyślny rozmiar strony to 10. Kto o tym zapomni, dostaje cicho pierwsze dziesięć wyników i myśli, że to wszystko, co jest w systemie.</p>
""" + code('text', C['PAGE']) + r"""
<p>Błędy wracają z kodem HTTP i krótkim JSON-em, w którym pole <code>exception</code> zawiera komunikat z silnika. To ten sam tekst, który widziałbyś w wyjątku Javy, więc łatwo go wyszukać w logach serwera:</p>
""" + code('text', C['ERR']) + r"""
<table>
<thead><tr><th>Kod</th><th>Kiedy</th></tr></thead>
<tbody>
<tr><td>400</td><td>Zła treść żądania albo brak definicji, zmiennej, elementu</td></tr>
<tr><td>401</td><td>Brak logowania albo złe hasło</td></tr>
<tr><td>403</td><td>Użytkownik nie ma uprawnienia albo worker nie trzyma blokady joba</td></tr>
<tr><td>404</td><td>Nie ma zasobu o tym identyfikatorze</td></tr>
<tr><td>409</td><td>Konflikt stanu, na przykład zadanie już przejęte przez kogoś innego</td></tr>
</tbody>
</table>
"""),
("Procesy i zadania przez REST", r"""
<p>Start instancji to jedno żądanie. Zmienne podajesz jako listę obiektów z nazwą, wartością i opcjonalnym typem. Bez typu serwer zgaduje go z JSON-a: tekst daje <code>string</code>, liczba całkowita <code>integer</code>, wartość logiczna <code>boolean</code>. Daty trzeba oznaczyć typem <code>date</code>, bo inaczej zostaną zwykłym tekstem. Parametr <code>returnVariables</code> każe dołączyć zmienne do odpowiedzi.</p>
""" + code('json', C['START']) + r"""
<p>Proste filtry przechodzą w adresie żądania GET, ale do warunków na zmiennych służą endpointy <code>query/...</code>, wywoływane metodą POST. Każdy warunek ma nazwę zmiennej, wartość, operację (<code>equals</code>, <code>notEquals</code>, <code>greaterThan</code>, <code>lessThan</code>, <code>like</code> i inne) oraz typ. Zapytanie o zadania może od razu dołączyć zmienne procesu, co oszczędza drugie wywołanie dla każdego zadania na liście:</p>
""" + code('text', C['QUERY']) + r"""
<p>Zadanie kończy się żądaniem z akcją <code>complete</code> i opcjonalnymi zmiennymi. Te same endpointy obsługują akcje <code>claim</code>, <code>delegate</code> i <code>resolve</code> z modułu 7.</p>
""" + code('text', C['COMPLETE']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>REST nie pilnuje, kto kończy zadanie</b></div><p>Interfejs REST sprawdza tylko, czy użytkownik ma dostęp do API. Nie sprawdza, czy zadanie jest do niego przypisane albo czy należy do grupy kandydatów. W teście użytkownik <code>bob</code> zakończył zadanie, którego nigdy nie widział na swojej liście. Tak samo zachowuje się Java API z modułu 7. Kontrola dostępu do zadań należy więc do aplikacji, która stoi przed silnikiem, i wraca w ostatniej lekcji tego modułu.</p></aside>
"""),
("Zadanie dla zewnętrznego workera", r"""
<p>Zadanie serwisowe z modułu 6 wykonuje kod Javy w tym samym procesie co silnik. Zadanie typu <code>external-worker</code> działa odwrotnie: silnik tylko zapisuje job z tematem, a pracę wykonuje osobny program, który ten job pobiera przez REST. Worker może być napisany w dowolnym języku, wdrażany osobno i skalowany niezależnie od silnika. Silnik nie musi znać jego adresu, bo to worker łączy się z silnikiem.</p>
""" + code('xml', C['BPMN']) + r"""
<p>Cykl jednego joba wygląda tak:</p>
<ol>
<li>Instancja dociera do zadania, a silnik zapisuje job z tematem <code>stock</code> i zatrzymuje się w tym miejscu.</li>
<li>Worker prosi o joby z tematu, podając swój identyfikator i czas blokady. Silnik zwraca joby razem ze wszystkimi zmiennymi instancji i blokuje je na podany czas.</li>
<li>Worker wykonuje pracę i odsyła jeden z trzech wyników: sukces ze zmiennymi, błąd BPMN z kodem albo porażkę techniczną.</li>
<li>Silnik przyjmuje wynik i tworzy zwykły job asynchroniczny, który przesuwa instancję dalej. W teście zadanie użytkownika po zadaniu workera pojawiło się dopiero po chwili, a nie w odpowiedzi na wywołanie <code>complete</code>.</li>
</ol>
""" + code('text', C['ACQUIRE']) + code('text', C['RESULTS']) + r"""
<p>Blokada należy do konkretnego workera. Drugi worker nie dostanie zablokowanego joba, a próba zakończenia go cudzym identyfikatorem kończy się kodem 403:</p>
""" + code('text', C['WRONG']) + r"""
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Wygasła blokada nie wraca od razu</b></div><p>Gdy worker padnie w trakcie pracy, job wróci do puli po wygaśnięciu blokady. Nie dzieje się to jednak w chwili wygaśnięcia, tylko przy okresowym przeglądzie wygasłych jobów. W testach job z blokadą na 5 sekund był znowu dostępny dopiero po kilkudziesięciu sekundach, a parametr <code>retryTimeout</code> przy porażce zachowywał się tak samo. Traktuj obie wartości jako minimalny czas, a nie dokładny termin.</p></aside>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Zadania zewnętrzne</b></div><p>Camunda 7 ma ten sam pomysł pod nazwą external task, z operacją <code>fetchAndLock</code>, która potrafi czekać na nowe zadania (long polling). Pobranie jobów we Flowable odpowiada od razu, także pustą listą, więc worker sam odpytuje silnik co jakiś czas. W Camundzie 7 worker wybiera, które zmienne pobrać. Flowable 8.0 wysłał w testach wszystkie zmienne instancji.</p></aside>
"""),
("Worker w Javie ze Spring Boot", r"""
<p>Flowable udostępnia klienta workera w osobnych artefaktach z grupy <code>org.flowable.client</code>. Wersja 2.0.0 ukazała się razem z Flowable 8.0 i jest zbudowana na Spring Boot 4 i Jacksonie 3. Aplikacja workera nie zawiera silnika ani bazy: łączy się tylko z interfejsem <code>external-job-api</code> serwera.</p>
""" + code('xml', C['POM']) + code('yaml', C['YAML']) + r"""
<p>Bez adresu i danych logowania aplikacja nie wstanie. Domyślny adres w kliencie wskazuje na próbną chmurę Flowable, a nie na <code>localhost</code>, więc lepiej ustawić go zawsze jawnie. Sam worker to metoda z adnotacją <code>@FlowableWorker</code>. Klient odpytuje silnik w tle, blokuje joby i wywołuje metodę dla każdego z nich, a wynik zbudowany przez <code>WorkerResultBuilder</code> odsyła do silnika:</p>
""" + code('java', C['JAVA']) + r"""
<p>Przebieg testu z czterema instancjami, w tym dwiema celowo zepsutymi:</p>
""" + code('text', C['JAVA_LOG']) + r"""
<ol>
<li>Sukces i błąd BPMN działają tak samo jak przez REST. Zmienna dodana do błędu BPMN trafiła do instancji, więc ścieżka obsługi błędu wie, którego towaru brakuje.</li>
<li>Wyjątek wyrzucony z metody nie zatrzymuje workera. Klient zgłasza go jako porażkę, silnik zmniejsza licznik prób, a po trzeciej próbie job trafia do martwych jobów z komunikatem opisującym metodę, która rzuciła wyjątek.</li>
<li>Porażka z <code>retries(2)</code> ustawia licznik na 2 przy każdym zgłoszeniu. Worker, który zawsze zwraca tę samą stałą, ponawia job bez końca. W kodzie powyżej liczby prób nie ma, więc silnik zmniejsza licznik sam i job po kilku porażkach czeka w martwych jobach na człowieka.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Błąd biznesowy to bpmnError, awaria to failure</b></div><p>Brak towaru to normalna sytuacja, którą model obsługuje osobną ścieżką. Niedziałający magazyn to awaria, którą warto ponowić, a po kilku próbach pokazać człowiekowi. Pomylenie tych dwóch przypadków daje albo proces, który kręci się w ponowieniach z powodu braku towaru, albo ścieżkę „brak towaru” wybraną przez chwilową awarię sieci.</p></aside>
"""),
("Worker w innym języku", r"""
<p>Interfejs workera to kilka żądań HTTP z JSON-em, więc worker może powstać w każdym języku, który ma klienta HTTP. Poniższy przykład w Pythonie używa tylko biblioteki standardowej i był uruchamiany na tym samym serwerze co worker w Javie. Dwie instancje procesu przeszły odpowiednio do zatwierdzenia i do ścieżki braku towaru.</p>
""" + code('python', C['PY']) + r"""
<p>Kilka szczegółów, o które trzeba zadbać samemu, bo w Javie robi je klient:</p>
<table>
<thead><tr><th>Sprawa</th><th>Co zrobić</th></tr></thead>
<tbody>
<tr><td>Pusta lista jobów</td><td>Odczekać przed kolejnym zapytaniem, inaczej worker zasypie serwer żądaniami.</td></tr>
<tr><td>Wyjątek w obsłudze joba</td><td>Zgłosić <code>fail</code> z komunikatem. Bez tego job wróci dopiero po wygaśnięciu blokady i bez informacji, co się stało.</td></tr>
<tr><td>Liczba prób</td><td>Nie wysyłać pola <code>retries</code>, chyba że świadomie chcesz ustawić licznik. Bez niego silnik zmniejsza licznik o jeden.</td></tr>
<tr><td>Czas blokady</td><td>Dłuższy niż najdłuższa praca. Gdy blokada wygaśnie w trakcie, job może dostać drugi worker.</td></tr>
<tr><td>Typy zmiennych</td><td>Podawać typ przy datach i liczbach, które mają być konkretnym typem.</td></tr>
</tbody>
</table>
<p>Gdy licznik prób spadnie do zera, job staje się martwym jobem i nie wróci do workerów sam. Zobaczysz go w interfejsie zarządzania, razem z komunikatem z ostatniej porażki, i przeniesiesz z powrotem jednym żądaniem:</p>
""" + code('text', C['DEAD']) + r"""
<p>Ta sama operacja jest dostępna w Java API jako <code>moveDeadLetterJobToExecutableJob</code>, znana z modułu 8. W produkcji warto mieć alert na liczbę martwych jobów, bo nic innego nie powie, że któryś worker od godziny zgłasza same porażki.</p>
"""),
("Bezpieczeństwo interfejsu REST", r"""
<p>Serwer REST loguje użytkowników podstawowym uwierzytelnianiem HTTP na podstawie użytkowników z silnika IDM. Samo konto nie wystarcza. Dostęp daje uprawnienie <code>access-rest-api</code>, a do Actuatora potrzebne jest <code>access-admin</code>. Test na świeżym użytkowniku pokazał, jak szeroko działa pierwsze z nich:</p>
""" + code('text', C['PRIV']) + r"""
<p>Jedno uprawnienie otwiera więc całe API: wdrażanie modeli, zarządzanie jobami, użytkowników i uprawnienia, kończenie dowolnych zadań. Nie ma ról w rodzaju „tylko odczyt” albo „tylko worker”. Odpowiedź na utworzenie użytkownika zawierała przy tym hasło przesłane w żądaniu, więc nie zapisuj takich odpowiedzi w logach.</p>
<h4>Domyślne ustawienia obrazu</h4>
<p>Obraz Dockera jest przygotowany do nauki. W środku ma plik z ustawieniami, z których kilka trzeba zmienić przed jakimkolwiek wspólnym użyciem:</p>
""" + code('properties', C['DEFAULTS']) + r"""
<table>
<thead><tr><th>Ustawienie</th><th>Ryzyko</th></tr></thead>
<tbody>
<tr><td>Administrator <code>rest-admin</code> z hasłem <code>test</code></td><td>Znane każdemu, kto czytał dokumentację.</td></tr>
<tr><td>Przykładowe definicje</td><td>Procesy demonstracyjne w produkcyjnej bazie.</td></tr>
<tr><td><code>rest.variables.allow.serializable=true</code></td><td>Przyjmowanie zserializowanych obiektów Javy przez REST, czyli klasyczna droga do ataków przez deserializację.</td></tr>
<tr><td>Wszystkie endpointy Actuatora</td><td>Zmienne środowiska, beany, zrzut wątków dla każdego z <code>access-admin</code>.</td></tr>
</tbody>
</table>
<p>Wszystkie te wartości nadpisuje się zmiennymi środowiska, według zwykłych reguł Spring Boot:</p>
""" + code('yaml', C['COMPOSE_SEC']) + r"""
<ol>
<li>Nie wystawiaj <code>flowable-rest</code> bezpośrednio do internetu ani do przeglądarek użytkowników. Postaw przed nim własną aplikację albo bramkę API, która wie, kto może zobaczyć i zakończyć które zadanie.</li>
<li>Daj każdemu rodzajowi workera osobne konto. Nie ograniczy to jego uprawnień, ale w logach i historii widać, kto co zrobił, a wyciek hasła jednego workera nie wymaga zmiany wszystkich.</li>
<li>Wyłącz serializację obiektów Javy przez REST i zostaw w Actuatorze tylko to, czego używa monitoring.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>REST Flowable to API administracyjne</b></div><p>Interfejs REST daje pełną władzę nad silnikiem każdemu, kto ma dostęp. Traktuj go jak bazę danych: dostępny dla zaufanych usług w sieci wewnętrznej, a nie jak publiczne API aplikacji.</p></aside>
"""),
],
quiz=[
("Ile wyników zwraca lista z REST, gdy nie podasz parametru size?", ["Wszystkie", "10", "50", "100"], 1, "Pole total mówi, ile jest naprawdę; bez stronicowania łatwo przeoczyć resztę."),
("Jak dodać warunek na wartość zmiennej przy wyszukiwaniu instancji?", ["Parametrem GET variable=sku:B-2", "Żądaniem POST na query/process-instances z listą variables i operacją", "Nie da się przez REST", "Przez idm-api"], 1, "Endpointy query przyjmują warunki z nazwą, wartością, operacją i typem."),
("Co się dzieje po wywołaniu complete dla joba zewnętrznego workera?", ["Instancja przechodzi dalej w tym samym żądaniu", "Silnik tworzy job asynchroniczny, który przesuwa instancję dalej", "Job wraca do puli", "Nic, potrzebny jest drugi krok"], 1, "W teście zadanie użytkownika pojawiło się dopiero po chwili."),
("Co zwróci serwer, gdy job próbuje zakończyć worker, który nie trzyma jego blokady?", ["200", "404", "403", "409"], 2, "Komunikat: worker does not hold a lock on the requested job."),
("Co robi failure().retries(2) zwracane przy każdej porażce?", ["Dwie próby, potem martwy job", "Ustawia licznik na 2 za każdym razem, więc job ponawia się bez końca", "Podwaja czas blokady", "Kończy instancję"], 1, "Bez retries silnik sam zmniejsza licznik o jeden."),
("Czym w workerze różni się bpmnError od failure?", ["Niczym", "bpmnError to sytuacja biznesowa obsłużona w modelu, failure to awaria do ponowienia", "failure kończy instancję", "bpmnError działa tylko w Javie"], 1, "Brak towaru to bpmnError, niedziałający magazyn to failure."),
("Co dało użytkownikowi uprawnienie access-rest-api?", ["Tylko odczyt", "Tylko zadania przypisane do niego", "Całe API: wdrożenia, zarządzanie, IDM, kończenie dowolnych zadań", "Dostęp do Actuatora"], 2, "Do Actuatora potrzebne jest access-admin; poza tym nie ma ról cząstkowych."),
],
)
