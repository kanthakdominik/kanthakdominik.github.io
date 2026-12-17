M = dict(
n=12, t="Idempotencja i wzorce niezawodności", short="Idempotencja", track="Programowanie",
intro="Jak pisać workery, które znoszą powtórzenia, jak połączyć zapis w bazie z zakończeniem joba, wzorce outbox i saga, oraz jak klaster sam dba o niezawodność.",
lessons=[
("Dlaczego job wykona się dwa razy", r"""
<p>Moduł 10 pokazał, że joby mają gwarancję <strong>co najmniej raz</strong>. Warto zobaczyć konkretne scenariusze, w których to „co najmniej” zamienia się w „dwa razy”:</p>
<ul>
<li>worker wykonał pracę, ale padł przed zgłoszeniem zakończenia,</li>
<li>zgłoszenie zakończenia zgubiło się w sieci,</li>
<li>praca trwała dłużej niż timeout i job dostał drugi worker,</li>
<li>klaster zmienił lidera partycji w trakcie i polecenie zakończenia zostało odrzucone,</li>
<li>człowiek w Operate ponowił incydent, choć praca była częściowo wykonana.</li>
</ul>
<p>Żadnego z tych przypadków nie da się wyeliminować. Silnik, który nigdy nie gubi pracy, musi czasem wydać ją ponownie, bo nie ma pewności, czy została wykonana. Odpowiedzialność za skutki spada na workera: musi być <strong>idempotentny</strong>, czyli dawać ten sam efekt bez względu na to, ile razy go wykonano.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Iluzja jednej transakcji</b></div><p>W C7 delegat dzielił transakcję z silnikiem, więc dla operacji na tej samej bazie powtórzeń nie było. Ale wywołania usług zewnętrznych w delegacie miały ten sam problem co w C8: rollback bazy nie cofa wysłanego e-maila ani obciążenia karty. C8 po prostu nie pozwala o tym zapomnieć.</p></aside>
"""),
("Techniki idempotencji", r"""
<p>Są trzy podstawowe techniki, często łączone.</p>
<table>
<thead><tr><th>Technika</th><th>Jak działa</th><th>Przykład</th></tr></thead>
<tbody>
<tr><td>Klucz idempotencji</td><td>Worker przekazuje do systemu docelowego stały identyfikator operacji; system odrzuca lub zwraca wynik powtórzonej</td><td>Płatność z kluczem <code>orderId</code> albo kluczem joba</td></tr>
<tr><td>Sprawdzenie przed działaniem</td><td>Worker najpierw sprawdza, czy efekt już istnieje</td><td>„Czy rezerwacja dla tego zamówienia już jest?”</td></tr>
<tr><td>Operacja z natury idempotentna</td><td>Ustawienie stanu zamiast zmiany przyrostowej</td><td><code>status = PAID</code> zamiast <code>paidCount++</code></td></tr>
</tbody>
</table>
<p>Jako klucz idempotencji dobrze sprawdza się identyfikator biznesowy z procesu, na przykład numer zamówienia z sufiksem kroku (<code>A-1001-charge</code>). Klucz joba też jest stabilny między ponowieniami tego samego joba, ale zmienia się, gdy instancja zostanie zmodyfikowana i zadanie utworzone na nowo, więc identyfikator biznesowy jest bezpieczniejszy.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>E-mail też jest efektem ubocznym</b></div><p>Najczęściej zapominane nieidempotentne operacje to wysyłka e-maili, SMS-ów i powiadomień. Klient, który dostał trzy identyczne maile „Twoje zamówienie zostało przyjęte”, zauważy problem szybciej niż monitoring.</p></aside>
"""),
("Zapis w bazie a zakończenie joba", r"""
<p>Typowy worker zapisuje coś we własnej bazie i kończy joba. To dwie operacje w dwóch systemach, więc jedna może się udać, a druga nie.</p>
<table>
<thead><tr><th>Kolejność</th><th>Co się może stać</th><th>Skutek</th></tr></thead>
<tbody>
<tr><td>Najpierw zapis, potem zakończenie joba</td><td>zakończenie się nie uda</td><td>job wróci i zapis zostanie powtórzony: potrzebna idempotencja</td></tr>
<tr><td>Najpierw zakończenie joba, potem zapis</td><td>zapis się nie uda</td><td>proces poszedł dalej, a danych nie ma: utrata, której nikt nie ponowi</td></tr>
</tbody>
</table>
<p>Pierwsza kolejność jest zawsze lepsza: błąd prowadzi do powtórzenia, które idempotencja neutralizuje, a nie do cichej utraty. Starter z automatycznym kończeniem działa właśnie tak: najpierw wykonuje metodę, potem kończy joba.</p>
<p>Gdy nawet powtórzenie jest niedopuszczalne, a operacja w bazie i reakcja procesu muszą być spójne, stosuje się <strong>transactional outbox</strong>: w jednej lokalnej transakcji zapisuje się zmianę biznesową i rekord „do wysłania”, a osobny mechanizm wysyła go do Camundy, na przykład jako komunikat, i ponawia aż do skutku.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Transakcja Springa wokół metody workera</b></div><p>Oznaczenie metody workera <code>@Transactional</code> zatwierdza transakcję bazy przed zakończeniem joba przez starter. To dobra kolejność, o ile kod jest idempotentny.</p></aside>
"""),
("Saga i kompensacja w praktyce", r"""
<p>Proces, który zmienia stan w kilku systemach, to rozproszona transakcja bez koordynatora transakcji. Wzorzec <strong>saga</strong> mówi: każdy krok jest lokalną, zatwierdzoną operacją, a dla każdego istnieje krok kompensujący, który go cofa. Camunda jest naturalnym koordynatorem sagi, bo trzyma stan, wie, które kroki się wykonały, i potrafi uruchomić kompensację (moduł 8).</p>
<ol>
<li><strong>Zarezerwuj towar</strong> — kompensacja: zwolnij rezerwację.</li>
<li><strong>Obciąż kartę</strong> — kompensacja: zwróć płatność.</li>
<li><strong>Zamów kuriera</strong> — gdy się nie uda, rzuć błąd BPMN.</li>
<li>Obsługa błędu rzuca kompensację: Zeebe uruchamia zwrot płatności i zwolnienie rezerwacji jednocześnie (moduł 8), a proces idzie dalej, gdy oba się zakończą.</li>
</ol>
<p>Kompensacja nie zawsze jest prostym „cofnij”. Zwrot płatności to nowa operacja z własnym kosztem i czasem; odwołanie wysłanego e-maila jest niemożliwe, można tylko wysłać kolejny. Dlatego projektując sagę, ustawiaj kroki tak, by te najtrudniejsze do cofnięcia były na końcu.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Kolejność kroków jako decyzja biznesowa</b></div><p>W procesie sprzedaży ubezpieczeń przeniesiono „Wyślij polisę do klienta” z drugiego kroku na ostatni. Wcześniej każda późniejsza porażka wymagała wysłania klientowi anulowania. Po zmianie kompensacja sprowadziła się do operacji wewnętrznych, niewidocznych dla klienta.</p></aside>
"""),
("Jak klaster dba o niezawodność", r"""
<p>Po stronie platformy niezawodność zapewnia kilka mechanizmów, które poznałeś w module 2:</p>
<ul>
<li><strong>replikacja partycji</strong>: każda zmiana jest zatwierdzana dopiero po zapisie przez większość kopii, więc awaria jednego brokera nie gubi danych,</li>
<li><strong>wybór nowego lidera</strong>: po awarii przetwarzanie wznawia się po kilku sekundach,</li>
<li><strong>backpressure</strong>: przeciążony klaster odrzuca nowe żądania zamiast się dławić,</li>
<li><strong>kopie zapasowe</strong> stanu i secondary storage, wykonywane spójnie (moduł 23),</li>
<li><strong>wiele regionów</strong>: od 8.10 z synchroniczną replikacją, więc utrata regionu nie gubi zatwierdzonych danych.</li>
</ul>
<p>Platforma nie wie jednak nic o Twoich workerach. Jeśli worker nie jest idempotentny, platforma zrobi dokładnie to, co obiecała, czyli wyda joba ponownie, a skutki poniesie biznes.</p>
<p><strong>Zasada do zapamiętania:</strong> niezawodność procesu to suma niezawodności klastra i workerów. Klaster daje gwarancję, że praca nie zginie; workery muszą dać gwarancję, że powtórzona praca nie zaszkodzi.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Test chaosu w małej skali</b></div><p>Prosty test: w środowisku testowym zabij proces workera w trakcie pracy i sprawdź, co się stanie po timeoucie. Jeśli skutek jest podwójny, znalazłeś brak idempotencji, zanim znalazł go klient.</p></aside>
"""),
],
quiz=[
("Który scenariusz NIE prowadzi do ponownego wykonania joba?", ["Worker padł przed zgłoszeniem zakończenia", "Praca trwała dłużej niż timeout", "Worker zakończył joba i odpowiedź dotarła do silnika", "Zgłoszenie zakończenia zgubiło się w sieci"], 2, "Gdy silnik dostał zakończenie, job nie wraca."),
("Co jest najbezpieczniejszym kluczem idempotencji dla obciążenia karty?", ["Losowy UUID generowany w workerze przy każdym wykonaniu", "Identyfikator biznesowy z sufiksem kroku, np. orderId-charge", "Bieżący czas", "Nazwa workera"], 1, "Klucz musi być stały między powtórzeniami; losowy UUID zmienia się przy każdym wykonaniu."),
("Jaka kolejność jest lepsza: zapis w bazie i zakończenie joba?", ["Najpierw zakończenie joba, potem zapis", "Najpierw zapis, potem zakończenie joba", "Obie są równie dobre", "Trzeba użyć transakcji rozproszonej XA"], 1, "Błąd prowadzi wtedy do powtórzenia, które neutralizuje idempotencja, a nie do cichej utraty danych."),
("Do czego służy transactional outbox?", ["Do szyfrowania zmiennych", "Do spójnego połączenia zmiany w bazie z wysłaniem zdarzenia do procesu", "Do przyspieszenia workerów", "Do archiwizacji historii"], 1, "Zmiana i rekord do wysłania są w jednej lokalnej transakcji, a wysyłka jest ponawiana do skutku."),
("Które kroki sagi warto umieszczać na końcu?", ["Najtańsze", "Najtrudniejsze do cofnięcia", "Najszybsze", "Kroki z zadaniami użytkownika"], 1, "Im później trudny krok, tym rzadziej trzeba go kompensować."),
("Co daje platforma, a czego musi dostarczyć worker?", ["Platforma: idempotencję; worker: replikację", "Platforma: że praca nie zginie; worker: że powtórzenie nie zaszkodzi", "Platforma: kompensację; worker: backpressure", "Nic, platforma zapewnia wszystko"], 1, "To dwie połowy niezawodności procesu."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm12_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
