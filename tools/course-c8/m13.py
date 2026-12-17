M = dict(
n=13, t="Zadania ludzkie, formularze i Tasklist", short="Zadania ludzkie", track="Ludzie, decyzje i integracje",
intro="Zadania użytkownika Camundy: cykl życia, przydział do grup i osób, terminy i priorytety, Camunda Forms, Tasklist, Slack i Teams, własny interfejs na REST API oraz listenery zadań.",
lessons=[
("Zadanie użytkownika Camundy", r"""
<p>Zadanie użytkownika to miejsce, w którym proces czeka na człowieka. W Camundzie 8.10 powinno to być <strong>zadanie użytkownika Camundy</strong> (Camunda user task), oznaczone w XML rozszerzeniem <code>zeebe:userTask</code> i wybierane w modelerze domyślnie. Zadaniem zarządza sam silnik: tworzy je, pilnuje przydziału i kończy.</p>
<p>Przed wersją 8.5 zadania ludzkie były realizowane jako joby specjalnego typu, które Tasklist aktywował jak worker. Ten sposób jest przestarzały: nie obsługuje listenerów zadań, inaczej wygląda w API, a wyszukiwanie takich zadań usunięto w 8.10. Jeśli spotkasz go w starszym modelu, przestaw zadanie na zadanie użytkownika Camundy i zmigruj działające instancje.</p>
<p>Cykl życia zadania:</p>
<ol>
<li><strong>Utworzenie</strong>: silnik liczy przydział, terminy i priorytet; zadanie pojawia się u uprawnionych osób.</li>
<li><strong>Przejęcie</strong>: ktoś przypisuje je sobie albo przypisuje je kierownik lub listener; przypisanie można zmieniać i zwalniać.</li>
<li><strong>Praca</strong>: osoba czyta dane, wypełnia formularz, może zapisać wersję roboczą.</li>
<li><strong>Zakończenie</strong>: wartości z formularza stają się zmiennymi, mapowania wyjściowe decydują, co trafia do procesu.</li>
<li><strong>Anulowanie</strong>, jeśli przerwie je zdarzenie brzegowe albo anulowanie instancji.</li>
</ol>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>TaskService</b></div><p>W C7 zadania obsługiwało się przez <code>TaskService</code> w tej samej bazie co silnik. W C8 służą do tego endpointy <code>/v2/user-tasks</code> REST API, a wyszukiwanie czyta z secondary storage, więc świeżo utworzone zadanie pojawia się na liście po chwili.</p></aside>
"""),
("Kto widzi zadanie", r"""
<p>Każde zadanie ma kilka atrybutów, które decydują, kto je zobaczy i w jakiej kolejności. Wszystkie mogą być wyrażeniami FEEL.</p>
<table>
<thead><tr><th>Atrybut</th><th>Znaczenie</th><th>Przykład wyrażenia</th></tr></thead>
<tbody>
<tr><td>assignee</td><td>osoba, która teraz pracuje nad zadaniem</td><td><code>= case.owner</code></td></tr>
<tr><td>candidateGroups</td><td>grupy, których członkowie mogą przejąć zadanie</td><td><code>= ["claims-" + region]</code></td></tr>
<tr><td>candidateUsers</td><td>konkretne osoby, które mogą przejąć zadanie</td><td><code>= reviewers</code></td></tr>
<tr><td>dueDate</td><td>termin wykonania</td><td><code>= now() + duration("P3D")</code></td></tr>
<tr><td>followUpDate</td><td>kiedy ktoś powinien wrócić do zadania</td><td><code>= now() + duration("P1D")</code></td></tr>
<tr><td>priority</td><td>kolejność na liście, 0–100, domyślnie 50</td><td><code>= if amount &gt; 10000 then 80 else 50</code></td></tr>
</tbody>
</table>
<p><strong>Zasada do zapamiętania:</strong> kieruj zadania do grup, a wybór osoby zostaw ludziom albo listenerom. Nazwisko wpisane w model sprawia, że urlop jednej osoby wstrzymuje proces. Grupa o czytelnej nazwie, wypełniana przez dostawcę tożsamości, przetrwa zmiany w zespole.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Kandydaci to nie uprawnienia</b></div><p>Grupy kandydatów decydują, komu zadanie jest proponowane w Tasklist. To, kto w ogóle może czytać i kończyć zadania, kontrolują autoryzacje w Admin (moduł 21). Własny interfejs zadań musi szanować oba mechanizmy.</p></aside>
"""),
("Camunda Forms", r"""
<p><strong>Camunda Forms</strong> to formularze w JSON, projektowane w Desktop Modelerze lub w Hub i wyświetlane przez otwartą bibliotekę form-js. Formularz podpina się do zadania użytkownika albo zdarzenia startowego po jego ID i wdraża razem z procesem, więc właściwa wersja formularza idzie w parze z właściwą wersją procesu.</p>
<ul>
<li>Pola są wiązane ze zmiennymi procesu po kluczu, na przykład pole <code>approved</code> zapisuje zmienną <code>approved</code>.</li>
<li>Warunki ukrywania, wartości wyliczane i walidacja używają FEEL, liczonego w przeglądarce przez feelin, bez rozszerzeń Camundy.</li>
<li>Formularze obsługują listy dynamiczne, tabele, wgrywanie dokumentów i układ w kolumnach.</li>
</ul>
<p>W 8.10 formularze osadzone w XML BPMN są przestarzałe dla zdarzeń startowych; zalecanym sposobem wszędzie są formularze podpinane po ID. Gdy formularz nie wystarcza, zadanie może nieść odwołanie do zewnętrznego formularza, a Twoja aplikacja decyduje, jak go wyświetlić.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Pokazuj tylko to, co potrzebne do decyzji</b></div><p>Formularz z trzydziestoma polami tylko do odczytu spowalnia pracę. Lepiej pokazać pięć pól, które naprawdę decydują, i link do systemu źródłowego, w którym jest reszta.</p></aside>
"""),
("Tasklist, komunikatory i własny interfejs", r"""
<p>Ludzie mogą pracować z zadaniami w kilku miejscach:</p>
<table>
<thead><tr><th>Miejsce</th><th>Kiedy pasuje</th></tr></thead>
<tbody>
<tr><td><strong>Tasklist</strong></td><td>praca back-office, w której lista zadań jest głównym narzędziem dnia; nic do budowania</td></tr>
<tr><td><strong>Slack i Microsoft Teams</strong> (8.10)</td><td>proste akcje, takie jak przejęcie i zakończenie zadania bez przełączania aplikacji</td></tr>
<tr><td><strong>Własny interfejs</strong> na REST API</td><td>zadania dla klientów, portale, ekrany bardzo specyficzne dla domeny</td></tr>
</tbody>
</table>
<p>Własny interfejs korzysta z kilku endpointów:</p>
<pre><code class="language-http">POST /v2/user-tasks/search                    # lista zadań z filtrami
POST /v2/user-tasks/{userTaskKey}/assignment   # przypisanie
POST /v2/user-tasks/{userTaskKey}/completion   # zakończenie ze zmiennymi
GET  /v2/user-tasks/{userTaskKey}/form         # powiązany formularz
</code></pre>
<p>W Tasklist od 8.10 można filtrować po Business ID, co bardzo ułatwia pracę zespołom, które myślą numerami spraw, a nie kluczami instancji.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Własny Tasklist, który nikomu nie był potrzebny</b></div><p>Zespół przez trzy miesiące budował własną listę zadań, bo „Tasklist wygląda inaczej niż nasz portal”. Użytkownicy back-office i tak pracowali w jednym oknie cały dzień. Własny interfejs opłaca się dla klientów zewnętrznych i ekranów specjalistycznych; dla pracy wewnętrznej warto najpierw sprawdzić Tasklist z dobrymi formularzami.</p></aside>
"""),
("Listenery zadań", r"""
<p><strong>Listener zadania użytkownika</strong> to job tworzony w określonych momentach życia zadania: przy tworzeniu, przypisaniu, aktualizacji, zakończeniu i anulowaniu. Obsługuje go zwykły worker, a zadanie czeka, aż listener skończy.</p>
<p>Listener może:</p>
<ul>
<li>poprawić atrybuty zadania, na przykład wyliczyć osobę przypisaną według obciążenia zespołu albo termin według kalendarza dni roboczych,</li>
<li>odmówić przypisania, aktualizacji lub zakończenia, na przykład gdy osoba nie może zatwierdzać własnych wniosków,</li>
<li>wysłać powiadomienie albo zapisać zdarzenie audytowe.</li>
</ul>
<p>Listener nie może ustawiać zmiennych procesu. Od 8.9 istnieją też globalne listenery zadań, konfigurowane dla całego klastra, a nie w każdym modelu, co przydaje się do wspólnych reguł, takich jak audyt.</p>
<p>Worker listenera dostaje dane zadania i zmienne procesu, a kończąc joba może przekazać korekty atrybutów zadania albo odmowę. Dla workera to zwykły job, więc obowiązują te same zasady co wszędzie: idempotencja, ponowienia i incydenty, gdy listener zawiedzie.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Zasada czterech oczu bez kodu w UI</b></div><p>Listener na zakończeniu, który odmawia, gdy osoba kończąca zadanie złożyła wniosek, wymusza zasadę czterech oczu w każdym interfejsie: w Tasklist, w Slacku i we własnej aplikacji.</p></aside>
"""),
],
quiz=[
("Jak w 8.10 powinno być zrealizowane zadanie użytkownika?", ["Jako job specjalnego typu obsługiwany przez Tasklist", "Jako zadanie użytkownika Camundy (zeebe:userTask)", "Jako zadanie serwisowe z formularzem", "Jako komunikat"], 1, "Zadania oparte na jobach są przestarzałe; wyszukiwanie ich usunięto w 8.10."),
("Dlaczego lepiej kierować zadania do grup niż do konkretnych osób w modelu?", ["Bo silnik nie obsługuje osób", "Bo zmiany w zespole nie wymagają wtedy zmian modelu ani danych procesu", "Bo grupy są szybsze", "Bo Tasklist nie pokazuje osób"], 1, "Grupy wypełniane przez dostawcę tożsamości przetrwają urlopy i rotację."),
("Jaki jest domyślny priorytet zadania użytkownika?", ["0", "10", "50", "100"], 2, "Priorytet ma zakres 0–100, domyślnie 50."),
("Jak podpina się Camunda Form do zadania w 8.10?", ["Osadzając JSON w XML BPMN (zalecane)", "Po ID formularza wdrażanego razem z procesem", "Przez URL w nagłówku", "Nie da się, formularze są tylko w Tasklist"], 1, "Formularze podpinane po ID są zalecane wszędzie."),
("Czego nie może zrobić listener zadania użytkownika?", ["Zmienić terminu", "Odmówić zakończenia", "Ustawić zmiennych procesu", "Zmienić osoby przypisanej"], 2, "Listener może poprawiać atrybuty zadania i odmawiać operacji, ale nie ustawia zmiennych procesu."),
("Którym endpointem kończy się zadanie z własnego interfejsu?", ["POST /v2/user-tasks/{userTaskKey}/completion", "POST /v2/jobs/{jobKey}/completion", "PUT /v2/process-instances/{key}", "POST /v2/tasks/complete"], 0, "Zadania użytkownika Camundy mają własne endpointy w /v2/user-tasks."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm13_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
