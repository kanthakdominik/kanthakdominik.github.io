M = dict(
n=21, t="Lekcje z praktyki", short="Lekcje z praktyki", track="Na koniec",
intro="Podsumowanie kursu z perspektywy projektu: najczęstsze błędy z ich skutkami, wzorce, które sprawdzają się w systemach na Flowable, lista kontrolna przed pierwszym wdrożeniem produkcyjnym i pytania kontrolne z całego kursu z odesłaniem do modułów.",
lessons=[
("Typowe błędy", r"""
<p>Większość problemów w projektach na Flowable nie wynika z błędów silnika, tylko z decyzji podjętych na początku, kiedy wszystko działało na laptopie. Tabela zbiera błędy, których skutki widzieliśmy w kursie na działających przykładach.</p>
<table>
<thead><tr><th>Błąd</th><th>Co się dzieje</th><th>Jak go uniknąć</th></tr></thead>
<tbody>
<tr><td>Wywołanie usługi zewnętrznej bez granicy asynchronicznej</td><td>Błąd usługi cofa całą transakcję aż do użytkownika, który kliknął „zakończ zadanie”</td><td>Granica asynchroniczna przed wywołaniem albo worker zewnętrzny (moduły 8 i 13)</td></tr>
<tr><td>Całe dokumenty i listy obiektów w zmiennych</td><td>Listy i mapy zapisują się jako zserializowane bloby, których nie da się przeszukiwać, a każda zmiana klasy grozi błędem odczytu</td><td>W zmiennych identyfikatory i proste wartości, dokumenty w bazie aplikacji (moduł 5)</td></tr>
<tr><td>Usunięcie delegata, którego „nowa wersja już nie używa”</td><td>Stare instancje padają przy pierwszym wywołaniu</td><td>Kod zostaje do końca starych instancji albo migracja (moduł 17)</td></tr>
<tr><td>Brak klucza biznesowego</td><td>Nie da się znaleźć instancji po numerze zamówienia bez zapytań po zmiennych</td><td>Klucz biznesowy przy każdym starcie (moduł 3)</td></tr>
<tr><td>Historia na poziomie <code>full</code> bez czyszczenia</td><td>Tabele historii rosną szybciej niż dane aplikacji</td><td>Świadomy poziom i czyszczenie od pierwszego dnia (moduł 16)</td></tr>
<tr><td>Serwer REST z domyślnymi ustawieniami obrazu</td><td>Znane hasło administratora, otwarte endpointy Actuatora, przyjmowanie zserializowanych obiektów</td><td>Zmiana wszystkich trzech przed wystawieniem na sieć (moduł 13)</td></tr>
<tr><td>Bramka XOR bez przepływu domyślnego</td><td>Gdy żaden warunek nie pasuje, silnik rzuca wyjątek <code>No outgoing sequence flow of the exclusive gateway ... could be selected</code></td><td>Przepływ domyślny albo jawna ścieżka dla wartości nieoczekiwanych</td></tr>
<tr><td>Proces BPMN pełen pętli i obejść dla spraw bez stałej kolejności</td><td>Model, którego nikt nie rozumie, i ciągłe zmiany</td><td>Sprawa CMMN, a BPMN tylko dla stałych fragmentów (moduły 9 i 10)</td></tr>
<tr><td>Tabela DMN skopiowana z Camundy z FEEL</td><td>Zakresy, listy i <code>not()</code> nie działają</td><td>Przepisanie komórek na wyrażenia JUEL i testy tabeli (moduł 11)</td></tr>
</tbody>
</table>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Błąd architektury wychodzi po miesiącach</b></div><p>Prawie każdy błąd z tabeli jest niewidoczny w pierwszym tygodniu i kosztowny po roku, gdy w bazie są tysiące instancji. Dlatego warto poświęcić dzień na przegląd modelu danych i granic transakcji, zanim powstanie dziesiąty proces.</p></aside>
"""),
("Wzorce, które działają", r"""
<p>Po drugiej stronie są decyzje, które w kursie raz za razem upraszczały pracę. Żadna z nich nie jest specyficzna dla Flowable, ale Flowable ma do każdej gotowy mechanizm.</p>
<ol>
<li><b>Delegaty i workery idempotentne.</b> Job może wykonać się ponownie po błędzie albo po utracie blokady przez węzeł. Wywołanie, które przy drugim razie nie robi szkody, na przykład dzięki kluczowi idempotencji przy płatności, usuwa całą klasę problemów.</li>
<li><b>Małe procesy połączone wywołaniami.</b> Proces główny opisuje etapy, a szczegóły są w procesach wywoływanych. Każdy z nich ma własne wersje, testy i migrację, a zmiana jednego nie rusza reszty.</li>
<li><b>Proces i sprawa razem.</b> Sprawa CMMN trzyma kontekst i swobodne kroki, a powtarzalne fragmenty to procesy BPMN uruchamiane z jej planu. To podział, który przenosi się też na agentów z modułu 19.</li>
<li><b>Integracja przez zdarzenia opisane w modelu.</b> Event Registry przenosi korelację z kodu do definicji kanału i zdarzenia. Zmiana tematu Kafki albo pola klucza to zmiana modelu, a nie kodu.</li>
<li><b>Test na każdą ścieżkę.</b> Test, który dochodzi do końca procesu, z wyłączonym wykonawcą i ręcznym uruchamianiem jobów, wyłapuje błędy wyrażeń, brakujące zmienne i zmiany identyfikatorów przed wdrożeniem.</li>
<li><b>Dokument migracji obok modelu.</b> Każda zmiana identyfikatorów aktywnych elementów przychodzi z dokumentem migracji w tym samym przeglądzie kodu.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">Porównanie</span><b>To samo w każdym silniku</b></div><p>Te wzorce działają tak samo w Camundzie 7 i 8. Różni się tylko mechanizm: w Camundzie 8 idempotencja workerów jest jeszcze ważniejsza, bo każde zadanie serwisowe jest workerem łączącym się przez sieć.</p></aside>
"""),
("Lista kontrolna przed produkcją", r"""
<p>Lista zbiera ustawienia i decyzje z modułów 13 do 18. Przejdź ją przed pierwszym wdrożeniem i po każdej większej zmianie architektury. Każdy punkt to jedno pytanie, na które powinna istnieć konkretna odpowiedź, a nie „domyślnie”.</p>
<table>
<thead><tr><th>Obszar</th><th>Co sprawdzić</th><th>Moduł</th></tr></thead>
<tbody>
<tr><td>Baza danych</td><td>Schemat tworzony skryptami przez administratora, <code>database-schema-update=false</code>, pula połączeń dopasowana do wątków wykonawców</td><td>18</td></tr>
<tr><td>Wykonawca jobów</td><td>Własna pula wątków, czasy oczekiwania i blokady, podział na węzły API i robocze</td><td>18</td></tr>
<tr><td>Wdrażanie</td><td>Tryb wdrożenia ustalony świadomie, wersje procesów zmieniają się tylko przy zmianie modelu</td><td>14</td></tr>
<tr><td>Bezpieczeństwo REST</td><td>Hasło administratora zmienione, uprawnienie <code>access-rest-api</code> tylko dla kont technicznych, Actuator ograniczony, zserializowane obiekty wyłączone</td><td>13</td></tr>
<tr><td>Tożsamość</td><td>Grupy kandydatów pochodzą z właściwego źródła, zapytania o zadania zwracają to, czego oczekują użytkownicy</td><td>14</td></tr>
<tr><td>Historia</td><td>Poziom historii wybrany dla każdego procesu, czyszczenie włączone, czas przechowywania uzgodniony z działem prawnym</td><td>16</td></tr>
<tr><td>Monitorowanie</td><td>Alarmy na martwe joby i zaległe timery, procedura postępowania z martwym jobem</td><td>18</td></tr>
<tr><td>Testy</td><td>Każda ścieżka każdego procesu w teście, testy tabel DMN, testy procesów czekających na zdarzenia</td><td>15</td></tr>
<tr><td>Zmiany modeli</td><td>Plan dla starych instancji przy każdej wersji, dokumenty migracji w repozytorium</td><td>17</td></tr>
<tr><td>Aktualizacje</td><td>Procedura aktualizacji Flowable: skrypty na kopii bazy, pomiar czasu, kolejność kroków</td><td>18</td></tr>
</tbody>
</table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Lista nie zastępuje próby</b></div><p>Najcenniejszy test przed produkcją to próba na kopii środowiska: wyłączenie jednego węzła w trakcie pracy, zatrzymanie bazy na minutę, wdrożenie nowej wersji procesu przy trwających instancjach. Każda z tych prób pokazuje coś, czego nie ma na żadnej liście.</p></aside>
"""),
("Pytania kontrolne", r"""
<p>Pytania obejmują cały kurs. Spróbuj odpowiedzieć własnymi słowami, zanim spojrzysz na krótką odpowiedź. Jeśli odpowiedź nie jest oczywista, wróć do wskazanego modułu.</p>
<table>
<thead><tr><th>Pytanie</th><th>Krótka odpowiedź</th><th>Moduł</th></tr></thead>
<tbody>
<tr><td>Kiedy silnik zapisuje stan instancji do bazy?</td><td>Przy stanie oczekiwania i granicy asynchronicznej, na końcu transakcji</td><td>3, 8</td></tr>
<tr><td>Co się stanie, gdy wyrażenie odwoła się do nieistniejącej zmiennej?</td><td>Wyjątek, a nie wartość pusta</td><td>5</td></tr>
<tr><td>Czym różni się kryterium wejścia od kryterium wyjścia w CMMN?</td><td>Wejście aktywuje element planu, wyjście go kończy</td><td>9</td></tr>
<tr><td>Jak działa reguła wyboru First w tabeli DMN?</td><td>Zwraca wynik pierwszej pasującej reguły w kolejności tabeli</td><td>11</td></tr>
<tr><td>Jak Event Registry znajduje instancję, do której należy zdarzenie?</td><td>Przez parametry korelacji zdefiniowane w modelu zdarzenia</td><td>12</td></tr>
<tr><td>Co robi worker zewnętrzny, gdy nie może dokończyć pracy?</td><td>Zgłasza błąd BPMN albo niepowodzenie, które zmniejsza liczbę ponowień</td><td>13</td></tr>
<tr><td>Dlaczego zmiana jednego pliku podbiła wersje wszystkich procesów?</td><td>Domyślny tryb wdraża wszystkie zasoby jednym wdrożeniem</td><td>14</td></tr>
<tr><td>Jak przetestować timer bez czekania dwóch dni?</td><td>Przesunąć job timera do wykonania albo zmienić zegar silnika</td><td>15</td></tr>
<tr><td>Czym różnią się poziomy historii <code>audit</code> i <code>full</code>?</td><td><code>full</code> zapisuje dodatkowo szczegóły każdej zmiany zmiennych</td><td>16</td></tr>
<tr><td>Co oznacza status <code>completed</code> partii migracji?</td><td>Koniec pracy, nie sukces; trzeba sprawdzić nieudane części</td><td>17</td></tr>
<tr><td>Po co węzeł z wyłączonym wykonawcą jobów?</td><td>Obsługuje użytkowników bez spowolnień od timerów i jobów</td><td>18</td></tr>
<tr><td>Co z modelu Camundy 7 nie zadziała we Flowable bez zmian?</td><td><code>camunda:inputOutput</code>, konektory i FEEL w DMN</td><td>20</td></tr>
</tbody>
</table>
<p>To koniec kursu. Najlepszym następnym krokiem jest mały, ale prawdziwy proces z własnej pracy, zbudowany od modelu przez testy po wdrożenie na kopii produkcji, z listą kontrolną z poprzedniej lekcji. Dokumentacja Flowable open source, forum społeczności i kod źródłowy na GitHubie odpowiedzą na resztę pytań, a porównanie z innymi silnikami jest w pozostałych kursach na tej stronie.</p>
"""),
],
quiz=[
("Dlaczego wywołanie usługi zewnętrznej warto oddzielić granicą asynchroniczną?", ["Bo jest szybsze", "Bo bez niej błąd usługi cofa całą transakcję aż do użytkownika", "Bo inaczej nie działa", "Bo wymaga tego REST"], 1, "Granica dzieli transakcję i daje ponowienia."),
("Dlaczego delegaty i workery powinny być idempotentne?", ["Bo tak wymaga Spring", "Bo job może wykonać się ponownie po błędzie albo utracie blokady", "Bo przyspiesza to silnik", "Bo inaczej nie da się ich testować"], 1, "Drugie wykonanie nie może zrobić szkody."),
("Co trzymać w zmiennych procesu?", ["Całe dokumenty", "Identyfikatory i proste wartości", "Listy obiektów", "Pliki"], 1, "Listy i mapy zapisują się jako bloby, których nie da się przeszukiwać."),
("Które ustawienie obrazu flowable-rest trzeba zmienić przed wystawieniem na sieć?", ["Port", "Hasło administratora rest-admin", "Strefę czasową", "Nazwę bazy"], 1, "Oraz ekspozycję Actuatora i przyjmowanie zserializowanych obiektów."),
("Do czego najlepiej nadaje się sprawa CMMN?", ["Do stałej sekwencji kroków", "Do pracy bez stałej kolejności, z krokami dodawanymi w trakcie", "Do tabel decyzyjnych", "Do integracji z Kafką"], 1, "Stałe fragmenty zostają procesami BPMN."),
("Co jest najcenniejszym testem przed produkcją według tej lekcji?", ["Przejście listy kontrolnej", "Próba na kopii środowiska z awarią węzła, bazy i wdrożeniem przy trwających instancjach", "Liczba testów jednostkowych", "Przegląd kodu"], 1, "Taka próba pokazuje to, czego nie ma na liście."),
("Co z modelu Camundy 7 nie zadziała we Flowable bez zmian?", ["Przypisanie zadania", "camunda:inputOutput, konektory i FEEL w DMN", "Granice asynchroniczne", "Nasłuchiwacze"], 1, "Moduł 20 pokazał to testem."),
],
)
