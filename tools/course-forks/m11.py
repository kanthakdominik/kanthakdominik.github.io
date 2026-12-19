import os, runpy
here = os.path.dirname(os.path.abspath(__file__))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm11_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=11, t="Testy po migracji", short="Testy", track="Po migracji",
intro="Testy procesów są najlepszą siatką bezpieczeństwa przy zmianie silnika, pod warunkiem że same przejdą migrację. Ten moduł bierze projekt testowy z modułu 13 kursu Camunda 7, z asercjami, pokryciem i atrapami z rozszerzeń społeczności, i przenosi go na oba forki. Po drodze wychodzą trzy ciche pułapki, których nie widać w kodzie produkcyjnym, i jeden test, który na Camundzie przechodził tylko przypadkiem.",
lessons=[
("Punkt wyjścia i biblioteki testowe", r"""
<p>Projekt ma cztery klasy i jedenaście testów: proces zamówienia z atrapami delegatów, celowo błędne testy pokazujące pułapki, proces nadrzędny z atrapą wywoływanego procesu i test w kontekście Spring Boota. Zanim cokolwiek zmienimy, zapisujemy wynik na Camundzie. Każdą klasę uruchamiamy osobno, bo w pełnym przebiegu jedna z nich zależy od kolejności klas, co opisuje kurs C7:</p>
""" + code('text', C['BASELINE']) + r"""
<p>Celem migracji testów nie jest zielony pasek, tylko ten sam wynik co przed migracją: te same testy przechodzą, te same padają, z tymi samymi komunikatami. Trzy błędy w <code>OrderPitfallsTest</code> są zamierzone, więc po migracji też powinny się pojawić. Do tego potrzebne są odpowiedniki czterech bibliotek:</p>
<table>
<thead><tr><th>Biblioteka w Camundzie 7.24</th><th>Operaton 2.2</th><th>CIB seven 2.2 / 3.0</th></tr></thead>
<tbody>
<tr><td><code>camunda-bpm-junit5</code></td><td><code>operaton-bpm-junit5</code></td><td><code>cibseven-bpm-junit5</code></td></tr>
<tr><td><code>camunda-bpm-assert</code></td><td><code>operaton-bpm-assert</code></td><td><code>cibseven-bpm-assert</code></td></tr>
<tr><td>Process test coverage (społeczność)</td><td>Pod grupą <code>org.operaton</code> brak, w wyszukiwaniu nie znaleźliśmy odpowiednika</td><td><code>org.cibseven.community.process_test_coverage</code> 2.2.0</td></tr>
<tr><td><code>camunda-platform-7-mockito</code> (społeczność)</td><td>Jak wyżej, brak</td><td><code>org.cibseven.community.mockito:cibseven-mockito</code> 2.2.0</td></tr>
</tbody>
</table>
<p>Ta tabela w dużej mierze przesądza o pracy. CIB seven przeniósł rozszerzenia społeczności pod własną grupę i wydaje je razem z silnikiem, a Operaton w grudniu 2026 roku takich odpowiedników nie ma.</p>
"""),
("Operaton: bez rozszerzeń społeczności", r"""
<p>Recepta Operatona zamieniła biblioteki silnika i importy, ale rozszerzeń społeczności nie ruszyła, bo nie ma na co ich zamienić. Po podniesieniu wersji do 2.2.3 kompilacja testów pada, bo stare rozszerzenia sięgają po klasy z pakietu <code>org.camunda</code>:</p>
""" + code('text', C['OP_RECIPE']) + r"""
<p>Rozszerzenia trzeba usunąć i zastąpić tym, co daje sam silnik. Pokrycie po prostu znika z raportu, a w testach wystarcza zwykłe <code>ProcessEngineExtension</code>. Atrapa wywoływanego procesu i sztuczne wykonanie dla testu jednostkowego delegata dają się zastąpić w kilkunastu liniach:</p>
""" + code('java', C['STUB']) + r"""
<p>Atrapa procesu podrzędnego to zwykły proces z jednym zdarzeniem końcowym, zbudowany API modelu i wdrożony w teście, a po każdym teście usuwany. Ten ostatni szczegół okazał się ważny. Test <code>childMissing</code> sprawdza, co się dzieje bez procesu podrzędnego, i na Camundzie przechodził. Teraz pada z błędem <code>no processes deployed with key 'payment'</code>, czyli tak, jak powinien od początku. Na Camundzie przechodził tylko dlatego, że atrapa z biblioteki mockito zostawała wdrożona po poprzednim teście tej samej klasy. Migracja ujawniła test, który nic nie sprawdzał.</p>
"""),
("Operaton: dwie ciche pułapki w testach", r"""
<p>Po usunięciu rozszerzeń pierwszy przebieg wyglądał tak:</p>
""" + code('text', C['OP_FIRST']) + r"""
<p>Błąd w <code>ParentMockTest</code> znamy z poprzedniej lekcji. Błąd w <code>OrderSpringTest</code> jest ciekawszy: kontekst Spring nie wstaje, bo silnik wdraża dwa pliki z procesem <code>order</code>. Test ustawia wzorzec wdrożenia w adnotacji <code>@SpringBootTest(properties = ...)</code> z prefiksem <code>camunda.bpm</code>. Recepta zmienia prefiks w plikach <code>application*.yaml</code>, ale nie w napisach w kodzie Javy. Operaton ignoruje taką właściwość i wraca do domyślnego wzorca, który łapie także kopię modelu z zasobów testowych. Tutaj skończyło się głośnym błędem, ale druga właściwość z tej samej adnotacji, wyłączenie job executora, zostałaby zignorowana po cichu.</p>
<p>Druga pułapka jest jeszcze cichsza. Testy <code>OrderProcessTest</code> przeszły, choć plik konfiguracji silnika testowego nadal nazywał się <code>camunda.cfg.xml</code>. Sprawdziliśmy, czy w ogóle jest czytany, psując w nim adres bazy:</p>
""" + code('text', C['CFG']) + r"""
<p>Rozszerzenie JUnit 5 w Operatonie szuka pliku <code>operaton.cfg.xml</code>, a jeśli go nie ma, bez ostrzeżenia uruchamia domyślną konfigurację w pamięci. Testy, które nie zależą od niczego z tego pliku, przechodzą dalej, ale wtyczki silnika, poziom historii czy własne ustawienia z pliku przestają działać. W naszym projekcie atrapy z <code>Mocks</code> działały także bez pliku, więc nic nie zdradziło problemu. Po zmianie nazwy pliku i prefiksu w adnotacji wynik zgadza się z Camundą, z wyjątkiem poprawionego testu <code>childMissing</code>:</p>
""" + code('text', C['OP_FINAL']) + r"""
"""),
("CIB seven: rozszerzenia przechodzą z receptą", r"""
<p>Recepta CIB seven zna rozszerzenia społeczności i zamienia je razem z silnikiem, łącznie z klasą konfiguracji pokrycia w pliku XML:</p>
""" + code('text', C['CIB_RECIPE']) + r"""
<p>Jedna rzecz jest nowa w porównaniu z modułem 6. Ten projekt ma wersję BOM wpisaną wprost, a nie przez właściwość <code>camunda.version</code>. Recepta zmienia tylko właściwość, więc zostawiła <code>cibseven-bom</code> w nieistniejącej wersji 7.24.0. Do tego znany już sufiks <code>-4</code> przy starterze. Po dwóch poprawkach wynik jest identyczny z Camundą, łącznie z pokryciem 90,5% dla klasy <code>OrderProcessTest</code>:</p>
""" + code('text', C['CIB_FINAL']) + r"""
<p>Ten sam projekt przeszedł na CIB seven 3.0.0 ze Spring Bootem 4.1.4 po zmianie dwóch wersji. Rozszerzenia społeczności nie mają jeszcze wydania 3.0, ale wersja 2.2.0 działa z silnikiem 3.0 w tym zakresie, jakiego używa projekt. Przy większej liczbie testów warto to sprawdzić na własnym zestawie, a nie zakładać.</p>
""" + frame('c7', 'CIB seven', 'Plik konfiguracji i prefiks zostają', r"""<p>W CIB seven obie ciche pułapki Operatona nie występują: domyślny plik konfiguracji testowej nadal nazywa się <code>camunda.cfg.xml</code>, a prefiks właściwości Spring Boota to nadal <code>camunda.bpm</code>. Test w kontekście Spring przeszedł bez zmiany adnotacji.</p>""") + r"""
"""),
("Test porównawczy i regresja", r"""
<p>Najcenniejsze w tym module jest podejście, nie same poprawki. Testy po migracji mają dać ten sam wynik co przed nią, więc porównujemy wyniki, a nie tylko liczbę zielonych testów. Pomaga w tym prosty skrypt, który uruchamia każdą klasę osobno i wypisuje liczby oraz pierwsze linie komunikatów błędów. Wynik z Camundy zapisujemy przed migracją, wyniki z forka po niej, i porównujemy je zwykłym <code>diff</code>. Każda różnica ma swoje wyjaśnienie albo jest błędem migracji.</p>
<table>
<thead><tr><th>Różnica</th><th>Co oznaczała w laboratorium</th></tr></thead>
<tbody>
<tr><td>Test przestał się kompilować</td><td>Biblioteka bez odpowiednika w forku (Operaton: pokrycie, mockito)</td></tr>
<tr><td>Kontekst Spring nie wstaje</td><td>Właściwość ze starym prefiksem w kodzie testu</td></tr>
<tr><td>Test przechodzi, a nie powinien</td><td>Plik konfiguracji testowej czytany pod inną nazwą</td></tr>
<tr><td>Test pada, a przechodził</td><td>Ukryta zależność między testami, którą migracja ujawniła</td></tr>
</tbody>
</table>
<p>Testy jednostkowe procesu sprawdzają modele i kod, ale nie bazę z produkcji. Drugą warstwą jest test regresji na kopii bazy (moduły 8 i 9): start forka, odczyt zmiennych trwających instancji, dokończenie kilku z nich i jedno pełne przejście nowego procesu. Lista kontrolna:</p>
<ol>
<li><strong>Wynik bazowy.</strong> Zapisany przebieg testów na Camundzie, klasa po klasie, przed jakąkolwiek zmianą.</li>
<li><strong>Odpowiedniki bibliotek.</strong> Przy Operatonie plan zastąpienia pokrycia i mockito; przy CIB seven sprawdzenie wersji rozszerzeń społeczności.</li>
<li><strong>Plik konfiguracji testowej.</strong> Przy Operatonie <code>operaton.cfg.xml</code> albo jawne <code>configurationResource(...)</code>.</li>
<li><strong>Właściwości w kodzie.</strong> Wyszukanie <code>camunda.bpm</code> we wszystkich plikach Javy i Kotlina, nie tylko w YAML.</li>
<li><strong>Porównanie wyników.</strong> Każda różnica wyjaśniona przed przejściem dalej.</li>
<li><strong>Regresja na kopii bazy.</strong> Trwające instancje z produkcji dokończone na forku.</li>
</ol>
"""),
],
quiz=[
("Jaki jest cel migracji testów?", ["Wszystkie testy zielone", "Ten sam wynik co przed migracją, z tymi samymi komunikatami", "Więcej testów", "Szybsze testy"], 1, "Celowo błędne testy też powinny paść tak samo."),
("Czy Operaton ma odpowiedniki process test coverage i camunda-platform-7-mockito w Maven Central?", ["Tak, pod org.operaton.community", "Nie znaleźliśmy ich (grudzień 2026)", "Są wbudowane w silnik", "Tak, w operaton-bpm-assert"], 1, "CIB seven ma je pod org.cibseven.community."),
("Dlaczego test childMissing przechodził na Camundzie?", ["Był poprawny", "Atrapa z mockito zostawała wdrożona po poprzednim teście", "Camunda ignoruje brak procesu", "Przez cache"], 1, "Migracja ujawniła test, który nic nie sprawdzał."),
("Co Operaton robi z plikiem camunda.cfg.xml w testach JUnit 5?", ["Czyta go jak Camunda", "Ignoruje go i bez ostrzeżenia używa domyślnej konfiguracji", "Zgłasza błąd", "Zmienia mu nazwę"], 1, "Szuka operaton.cfg.xml."),
("Czego recepta Operatona nie zmienia w testach?", ["Importów", "Właściwości camunda.bpm w napisach w kodzie Javy, np. w @SpringBootTest", "Zależności junit5", "Asercji"], 1, "Prefiks zmienia tylko w plikach application*.yaml."),
("Co recepta CIB seven zrobiła z BOM wpisanym z wersją dosłowną 7.24.0?", ["Ustawiła 2.2.0", "Zmieniła artefakt, ale zostawiła nieistniejącą wersję 7.24.0", "Usunęła BOM", "Ustawiła 3.0.0"], 1, "Recepta zmienia tylko właściwość camunda.version."),
("Czy rozszerzenia społeczności CIB seven 2.2.0 działały z silnikiem 3.0.0 w tym projekcie?", ["Nie", "Tak, wynik był ten sam", "Tylko pokrycie", "Tylko mockito"], 1, "Wydania 3.0 tych rozszerzeń jeszcze nie ma."),
],
)
