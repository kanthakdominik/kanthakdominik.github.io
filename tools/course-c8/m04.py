M = dict(
n=4, t="Modelowanie pod Zeebe: co działa, a co nie", short="Modelowanie pod Zeebe", track="Modelowanie",
intro="Które elementy BPMN Zeebe wykonuje, czego nie wykonuje i czym je zastąpić, jak wygląda XML wykonywalnego modelu i jak wersjonowane są procesy.",
lessons=[
("Model wykonywalny a model opisowy", r"""
<p>Ten sam diagram BPMN może służyć do rozmowy o procesie albo do jego wykonania. Model opisowy może używać dowolnych elementów notacji, bo czyta go tylko człowiek. Model wykonywalny musi dodatkowo spełniać wymagania silnika: każdy element musi być obsługiwany, każde zadanie serwisowe musi mieć typ joba, każda bramka rozłączna musi mieć warunki, a proces musi być oznaczony jako wykonywalny.</p>
<p>W praktyce dobrze jest zaczynać od modelu, który zrozumie biznes, i stopniowo go „utwardzać”: dopisywać typy jobów, mapowania i warunki. Desktop Modeler i Hub pomagają w tym linterem, który pokazuje problemy od razu przy rysowaniu, na przykład brak typu zadania albo element nieobsługiwany w wybranej wersji silnika.</p>
<p>Szczegóły wykonania zapisuje się w przestrzeni nazw <code>zeebe:</code>, w elementach <code>extensionElements</code>. Sama notacja BPMN pozostaje standardowa, więc model można otworzyć w innym narzędziu; zniknie tylko konfiguracja wykonania.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Nazwy dla ludzi, id dla maszyn</b></div><p>Nazwy elementów piszemy językiem biznesu („Zarezerwuj towar”), a id zostawiamy stabilne i techniczne (<code>ReserveStock</code>). Id pojawiają się w Operate, w testach i w migracjach instancji, więc ich zmiana ma koszt, a zmiana nazwy nie.</p></aside>
"""),
("Co Zeebe wykonuje", r"""
<p>Zeebe wykonuje prawie wszystko, czego używa się w praktycznych modelach. Poniższa tabela zbiera rodziny elementów.</p>
<table>
<thead><tr><th>Rodzina</th><th>Wykonywane w 8.10</th><th>Brak wsparcia</th></tr></thead>
<tbody>
<tr><td>Zadania</td><td>serwisowe, użytkownika, wysyłające, odbierające, skryptowe, reguł biznesowych, ręczne, nieokreślone</td><td>—</td></tr>
<tr><td>Bramki</td><td>rozłączna, równoległa, inkluzywna, oparta na zdarzeniach</td><td>złożona</td></tr>
<tr><td>Podprocesy</td><td>osadzony, zdarzeniowy, call activity, ad hoc</td><td>transakcyjny</td></tr>
<tr><td>Znaczniki</td><td>multi-instance równoległe i sekwencyjne, kompensacja</td><td>standardowa pętla</td></tr>
<tr><td>Dane</td><td>tylko jako dokumentacja na diagramie</td><td>obiekty i magazyny danych nie działają w czasie wykonania</td></tr>
</tbody>
</table>
<p>Wśród zdarzeń obsługiwane są wyzwalacze: brak, komunikat, timer, sygnał, warunek (od 8.9 także pośrednie i brzegowe), błąd, eskalacja, kompensacja, łącze i zakończenie. Nie są obsługiwane zdarzenia anulowania, które wiążą się z podprocesem transakcyjnym, ani zdarzenia wielokrotne.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Czego brakuje w porównaniu z C7</b></div><p>C7 obsługiwała podproces transakcyjny i zdarzenie anulowania oraz CMMN. W C8 tych elementów nie ma. Za to C8 ma podproces ad hoc, który stał się podstawą agentów AI.</p></aside>
"""),
("Zamienniki dla brakujących elementów", r"""
<p>Braki rzadko przeszkadzają, bo dla każdego istnieje prosty zamiennik.</p>
<table>
<thead><tr><th>Element</th><th>Czym go zastąpić</th></tr></thead>
<tbody>
<tr><td>Podproces transakcyjny i zdarzenie anulowania</td><td>Kompensacja i jawna obsługa błędów: zdarzenie błędu wyzwala ścieżkę, która uruchamia kompensację wykonanych kroków.</td></tr>
<tr><td>Standardowa pętla</td><td>Sekwencyjne multi-instance, gdy znasz listę elementów, albo jawna pętla z bramką, gdy liczba powtórzeń zależy od wyniku.</td></tr>
<tr><td>Bramka złożona</td><td>Bramka inkluzywna albo podział logiki na kilka prostszych bramek.</td></tr>
<tr><td>Zdarzenie wielokrotne</td><td>Bramka oparta na zdarzeniach z kilkoma pojedynczymi zdarzeniami.</td></tr>
<tr><td>Zadanie odbierające jako start procesu</td><td>Komunikatowe zdarzenie startowe.</td></tr>
</tbody>
</table>
<p>Te zamienniki zwykle poprawiają czytelność. Jawna pętla z bramką „Czy są kolejne pozycje?” mówi czytelnikowi więcej niż mały znacznik pętli w rogu zadania, a kompensacja pokazuje dokładnie, co zostanie cofnięte.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Model z nieobsługiwanym elementem nie da się wdrożyć</b></div><p>Silnik odrzuca wdrożenie w całości, z komunikatem wskazującym element. Lepiej dowiedzieć się o tym z lintera podczas modelowania niż z potoku wdrożeniowego.</p></aside>
"""),
("Zadanie serwisowe od środka", r"""
<p>Zadanie serwisowe to najczęstszy element wykonywalnego modelu. Jego konfiguracja w Zeebe ma kilka części:</p>
<pre><code class="language-xml">&lt;bpmn:serviceTask id="ChargeCard" name="Obciąż kartę"&gt;
  &lt;bpmn:extensionElements&gt;
    &lt;zeebe:taskDefinition type="charge-card" retries="5" /&gt;
    &lt;zeebe:taskHeaders&gt;
      &lt;zeebe:header key="provider" value="acme-pay" /&gt;
    &lt;/zeebe:taskHeaders&gt;
    &lt;zeebe:ioMapping&gt;
      &lt;zeebe:input source="=order.total" target="amount" /&gt;
      &lt;zeebe:output source="=paymentId" target="order.paymentId" /&gt;
    &lt;/zeebe:ioMapping&gt;
  &lt;/bpmn:extensionElements&gt;
&lt;/bpmn:serviceTask&gt;
</code></pre>
<ul>
<li><strong>type</strong> wskazuje rodzaj pracy; może być stałą albo wyrażeniem FEEL.</li>
<li><strong>retries</strong> mówi, ile razy job może się nie udać, zanim powstanie incydent; domyślnie 3.</li>
<li><strong>nagłówki</strong> to stałe parametry przekazywane workerowi, wygodne do konfiguracji jednego workera dla kilku zadań.</li>
<li><strong>mapowania</strong> decydują, co worker widzi i co wraca do procesu (moduł 6).</li>
</ul>
<p>To samo dotyczy zadań wysyłających, skryptowych i reguł biznesowych, gdy są obsługiwane przez joba. Zadanie skryptowe może też liczyć wyrażenie FEEL bez żadnego workera, a zadanie reguł biznesowych wywołać decyzję DMN (moduł 14).</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Typy jobów jak nazwy API</b></div><p>Traktuj typ joba jak nazwę endpointu: krótki, stabilny, w jednym stylu, na przykład <code>charge-card</code>, <code>send-email</code>. Zmiana typu w działającym systemie wymaga, by stary worker działał, dopóki żyją instancje ze starą wersją modelu.</p></aside>
"""),
("Wersje procesów", r"""
<p>Każde wdrożenie zmienionego modelu tworzy nową <strong>wersję</strong> definicji procesu. Nowe instancje startują domyślnie na najnowszej wersji, a działające instancje zostają na tej, na której wystartowały, aż do końca. Dzięki temu można bezpiecznie wdrażać zmiany: nic nie dzieje się z instancjami w toku.</p>
<p>Wdrożenie identycznego pliku nie tworzy nowej wersji. Zeebe porównuje treść i jeśli się nie zmieniła, zwraca istniejącą definicję.</p>
<p>Od wersji 8.6 można nadać wersji <strong>tag</strong> (version tag), na przykład <code>2026-12</code> albo <code>v3</code>. Tag pozwala wywołać konkretną wersję procesu potomnego z call activity albo decyzji z zadania reguł biznesowych, zamiast zawsze brać najnowszą. Sposób wyboru wersji nazywa się <em>binding type</em>: <code>latest</code>, <code>deployment</code> (wersja wdrożona razem z wywołującym) albo <code>versionTag</code>.</p>
<p>Instancje można też przenieść na nową wersję przez <strong>migrację instancji</strong> w Operate albo przez API. To przydatne, gdy poprawka modelu powinna objąć także instancje w toku. Szczegóły w module 18.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Stary worker, nowa wersja</b></div><p>Zespół zmienił typ joba z <code>send-mail</code> na <code>send-email</code> i jednocześnie usunął starego workera. Instancje sprzed zmiany, które czekały na timerze, po tygodniu dotarły do starego zadania i utknęły. Zasada: zmiany typu jobów wdrażaj tak, by obie wersje workerów żyły, dopóki żyją stare instancje, albo zmigruj instancje.</p></aside>
"""),
],
quiz=[
("Którego elementu Zeebe 8.10 nie wykonuje?", ["Bramki inkluzywnej", "Podprocesu ad hoc", "Podprocesu transakcyjnego", "Zdarzenia kompensacji"], 2, "Podproces transakcyjny i zdarzenie anulowania nie są obsługiwane; zastępuje je kompensacja z obsługą błędów."),
("Czym zastąpić standardową pętlę na zadaniu?", ["Bramką złożoną", "Sekwencyjnym multi-instance albo jawną pętlą z bramką", "Zdarzeniem wielokrotnym", "Nie da się jej zastąpić"], 1, "Gdy znasz listę elementów, wystarczy multi-instance; gdy liczba powtórzeń zależy od wyniku, jawna pętla z bramką."),
("Ile razy domyślnie job może się nie udać, zanim powstanie incydent?", ["Ani razu", "1", "3", "10"], 2, "Domyślna wartość retries to 3, można ją zmienić na zadaniu."),
("Co dzieje się z działającymi instancjami po wdrożeniu nowej wersji procesu?", ["Automatycznie przechodzą na nową wersję", "Kończą się na wersji, na której wystartowały, chyba że zostaną zmigrowane", "Są anulowane", "Zatrzymują się do decyzji administratora"], 1, "Instancje zostają na swojej wersji; migracja instancji to osobna, świadoma operacja."),
("Do czego służy version tag?", ["Do oznaczenia instancji jako testowej", "Do wskazania konkretnej wersji procesu lub decyzji przy wywołaniu", "Do szyfrowania modelu", "Do wersjonowania workerów"], 1, "Binding type versionTag pozwala call activity i zadaniu reguł biznesowych wybrać otagowaną wersję."),
("Co się stanie przy wdrożeniu modelu z nieobsługiwanym elementem?", ["Element zostanie pominięty", "Wdrożenie zostanie odrzucone w całości", "Proces wykona się do tego elementu", "Element zostanie zamieniony na zadanie nieokreślone"], 1, "Silnik odrzuca wdrożenie, dlatego warto polegać na linterze w modelerze."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm04_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
