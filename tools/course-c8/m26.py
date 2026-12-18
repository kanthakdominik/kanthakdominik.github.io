M = dict(
n=26, t="Lekcje z produkcji i dobre praktyki", short="Dobre praktyki", track="Na koniec",
intro="Podsumowanie kursu w formie praktycznej: najczęstsze błędy w projektach Camundy 8 i jak ich uniknąć, zasady modelowania i kodu, które sprawdzają się w zespołach, lista kontrolna przeglądu procesu oraz pytania kontrolne, które pomogą sprawdzić się przed rozmową rekrutacyjną albo pierwszym projektem.",
lessons=[
("Błędy, które powtarzają się w projektach", r"""
<p>Większość problemów produkcyjnych z Camundą 8 nie wynika z błędów silnika, tylko z kilku powtarzalnych decyzji projektowych. Ta tabela zbiera te, które widać najczęściej:</p>
<table>
<thead><tr><th>Błąd</th><th>Co się dzieje</th><th>Jak go uniknąć</th></tr></thead>
<tbody>
<tr><td>Worker bez idempotencji</td><td>po ponowieniu klient dostaje dwa przelewy albo dwa maile</td><td>klucz idempotencji z instancji i joba, sprawdzanie przed skutkiem ubocznym (moduł 12)</td></tr>
<tr><td>Wszystkie zmienne w każdym jobie</td><td>wolne aktywacje, duży ruch, wyciek danych do logów</td><td><code>fetchVariables</code>, mapowania wejścia i wyjścia</td></tr>
<tr><td>Błędy biznesowe jako wyjątki techniczne</td><td>„brak środków” kończy się incydentem zamiast ścieżką w modelu</td><td>błąd BPMN z kodem dla przypadków biznesowych, ponowienia dla technicznych (moduł 11)</td></tr>
<tr><td>Proces jako harmonogram zadań</td><td>tysiące instancji timerów co minutę zamiast jednego zadania cyklicznego</td><td>proces dla pracy z historią i decyzjami, harmonogram dla prostych zadań cyklicznych</td></tr>
<tr><td>Brak Business ID i znaczących nazw</td><td>w Operate nie da się znaleźć instancji klienta, który dzwoni</td><td>Business ID, nazwy elementów pisane językiem biznesu</td></tr>
<tr><td>Brak testów procesu</td><td>literówka w nazwie zmiennej wychodzi na produkcji</td><td>CPT dla każdej ścieżki, raport pokrycia w CI (moduł 20)</td></tr>
<tr><td>Monitoring tylko infrastruktury</td><td>klaster zielony, a proces stoi na incydentach od rana</td><td>alerty na incydenty i czas trwania kroków biznesowych</td></tr>
</tbody>
</table>
"""),
("Zasady modelowania", r"""
<p>Dobry model czyta się jak opis pracy, a nie jak schemat blokowy programu. Kilka zasad, które pomagają utrzymać takie modele:</p>
<ul>
<li><strong>Nazwy z języka biznesu.</strong> Zadania jako czasownik i rzeczownik („Sprawdź zdolność kredytową”), zdarzenia jako stan („Wniosek odrzucony”), bramki jako pytanie („Kwota powyżej limitu?”).</li>
<li><strong>Jeden poziom szczegółowości.</strong> Jeśli jedna gałąź modelu opisuje szczegóły wywołań HTTP, a druga całe działy firmy, model trzeba podzielić na podprocesy albo call activities.</li>
<li><strong>Jawne ścieżki wyjątków.</strong> Timeouty, odrzucenia i anulowania powinny być widoczne w modelu, a nie ukryte w kodzie workera.</li>
<li><strong>Logika decyzji w DMN.</strong> Gdy warunki na bramkach zaczynają mieć po kilka linijek, to znak, że należą do tabeli decyzyjnej.</li>
<li><strong>Dane w procesie minimalne.</strong> Identyfikatory i wartości potrzebne do decyzji, reszta w systemach źródłowych.</li>
<li><strong>Wersjonowanie przemyślane.</strong> Zmiany zgodne wstecz wdrażaj jako nowe wersje, przy niezgodnych rozważ migrację instancji albo nowy identyfikator procesu.</li>
</ul>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Test czytelności</b></div><p>Pokaż model osobie z biznesu bez tłumaczenia. Jeśli po dwóch minutach potrafi opowiedzieć, co się dzieje w procesie i kiedy coś idzie źle, model jest dobry. Jeśli pyta o skróty i nazwy techniczne, trzeba go poprawić.</p></aside>
"""),
("Zasady kodu i operacji", r"""
<p>Po stronie kodu i utrzymania sprawdzają się zasady, które przewijały się przez cały kurs:</p>
<ol>
<li><strong>Jeden typ zadania, jedna odpowiedzialność.</strong> Worker robi jedną rzecz i jego nazwa to mówi; łatwiej go testować, skalować i ponawiać.</li>
<li><strong>Każdy worker jest idempotentny.</strong> Zakładaj, że każdy job może przyjść więcej niż raz, bo w systemie rozproszonym tak się zdarza.</li>
<li><strong>Timeout joba dłuższy niż najdłuższa obsługa.</strong> Inaczej job wraca do kolejki, zanim pierwszy worker skończy, i robi się podwójna praca.</li>
<li><strong>Ponowienia z opóźnieniem.</strong> <code>retryBackoff</code> daje systemowi zewnętrznemu czas na powrót, zamiast trzy próby w ciągu sekundy.</li>
<li><strong>Konfiguracja i sekrety ze środowiska.</strong> Ten sam artefakt na dev, test i prod.</li>
<li><strong>Kod klienta w aktualnej wersji.</strong> CamundaClient i starter Spring Boot, API v2; stare API znikają w kolejnych wydaniach.</li>
<li><strong>Runbook dla incydentów.</strong> Dla każdego typowego incydentu opis, co sprawdzić i jak go rozwiązać w Operate, zanim zadzwoni klient.</li>
</ol>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Właściciel procesu</b></div><p>Projekty, w których każdy proces ma nazwanego właściciela po stronie biznesu i po stronie technicznej, radzą sobie z incydentami w godziny. Tam, gdzie proces jest „wszystkich”, incydenty potrafią czekać tygodniami, bo nikt nie wie, czy wolno je ponowić.</p></aside>
"""),
("Lista kontrolna przeglądu procesu", r"""
<p>Przed wdrożeniem nowego albo zmienionego procesu na produkcję warto przejść przez krótką listę. Nadaje się na szablon pull requesta:</p>
<table>
<thead><tr><th>Obszar</th><th>Pytanie</th></tr></thead>
<tbody>
<tr><td>Model</td><td>Czy każda bramka wyłączna ma przepływ domyślny albo warunki pokrywające wszystkie przypadki?</td></tr>
<tr><td>Model</td><td>Czy każde czekanie (wiadomość, zadanie użytkownika) ma timeout albo świadomą decyzję, że go nie ma?</td></tr>
<tr><td>Dane</td><td>Czy mapowania wyjścia zapisują tylko potrzebne zmienne?</td></tr>
<tr><td>Dane</td><td>Czy Business ID jest ustawiony i znaczący?</td></tr>
<tr><td>Błędy</td><td>Czy kody błędów BPMN w workerach zgadzają się z kodami w modelu?</td></tr>
<tr><td>Kod</td><td>Czy workery są idempotentne i mają sensowny timeout i backoff?</td></tr>
<tr><td>Testy</td><td>Czy testy CPT pokrywają ścieżkę główną i każdą ścieżkę wyjątku?</td></tr>
<tr><td>Wersje</td><td>Co stanie się z instancjami uruchomionymi na poprzedniej wersji?</td></tr>
<tr><td>Operacje</td><td>Czy jest runbook dla nowych incydentów i alert na zatrzymane instancje?</td></tr>
<tr><td>Bezpieczeństwo</td><td>Czy nowe sekrety są w menedżerze sekretów i czy klienci mają tylko potrzebne uprawnienia?</td></tr>
</tbody>
</table>
"""),
("Pytania kontrolne", r"""
<p>Na koniec kilka pytań, które sprawdzają zrozumienie, a nie pamięć. Pojawiają się też na rozmowach rekrutacyjnych na stanowiska związane z Camundą. Spróbuj odpowiedzieć własnymi słowami, zanim wrócisz do modułu podanego w nawiasie.</p>
<ol>
<li>Dlaczego Zeebe nie używa relacyjnej bazy jako głównego magazynu i co z tego wynika dla skalowania? (moduły 2 i 24)</li>
<li>Co się dzieje, gdy worker padnie w połowie obsługi joba, i jak to wpływa na projekt kodu? (moduły 10 i 12)</li>
<li>Kiedy rzucić błąd BPMN, a kiedy zgłosić niepowodzenie joba? (moduł 11)</li>
<li>Jak działa korelacja wiadomości i co się stanie, gdy wiadomość przyjdzie przed instancją? (moduł 7)</li>
<li>Czym różni się magazyn drugorzędny od danych brokera i dlaczego Operate może pokazywać nieaktualny stan? (moduły 2 i 18)</li>
<li>Jak przetestować proces z timerem trzydziestodniowym w kilka sekund? (moduł 20)</li>
<li>Jak zaprojektować uprawnienia dla trzech zespołów pracujących na różnych procesach w jednym klastrze? (moduł 21)</li>
<li>Jakie są największe ryzyka przy migracji delegatów Java z C7 i jak je ograniczyć? (moduł 25)</li>
<li>Kiedy użyć agenta AI w procesie, a kiedy zwykłej reguły w DMN? (moduły 14 i 17)</li>
<li>Jak przygotować aktualizację z 8.9 do 8.10 w organizacji, która używa API v1 Operate? (moduł 23)</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Ostatnia ramka</b></div><p>Jeśli przyszedłeś z Camundy 7, największa zmiana nie dotyczy API, tylko myślenia: silnik jest osobnym, rozproszonym systemem, a kod rozmawia z nim przez sieć. Gdy to się utrwali, reszta różnic staje się konsekwencją, a nie listą do zapamiętania.</p></aside>
"""),
],
quiz=[
("Worker wysłał przelew, ale padł przed zakończeniem joba. Co zabezpiecza przed drugim przelewem?", ["Dłuższy timeout", "Idempotencja workera", "Więcej partycji", "Nic, to niemożliwe"], 1, "Job wróci do kolejki, więc worker musi rozpoznać powtórkę."),
("Gdzie powinna trafić logika warunku, który rozrósł się do kilku linijek?", ["Do kodu workera", "Do tabeli DMN", "Do opisu bramki", "Do Optimize"], 1, "Rozbudowane reguły to sygnał dla DMN."),
("Dlaczego timeout joba powinien być dłuższy niż najdłuższa obsługa?", ["Żeby oszczędzać pamięć", "Żeby job nie wrócił do kolejki w trakcie pracy", "Bo tak wymaga licencja", "Żeby szybciej powstał incydent"], 1, "Za krótki timeout prowadzi do podwójnej pracy."),
("Jaki błąd powoduje, że klaster jest zielony, a procesy stoją?", ["Brak partycji", "Monitoring tylko infrastruktury bez alertów na incydenty", "Za dużo workerów", "Za mało zmiennych"], 1, "Incydenty to sygnał biznesowy, który trzeba alarmować."),
("Co sprawdzić w przeglądzie przy każdym czekaniu na wiadomość?", ["Kolor elementu", "Czy jest timeout albo świadoma decyzja o jego braku", "Czy ma formularz", "Czy jest w DMN"], 1, "Bez timeoutu instancja może czekać w nieskończoność."),
("Jaka jest główna zmiana myślenia przy przejściu z C7 na C8?", ["Nowa notacja BPMN", "Silnik jest osobnym systemem rozproszonym, z którym kod rozmawia przez sieć", "Brak zadań użytkownika", "Brak DMN"], 1, "Z tego wynika większość różnic."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm26_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
