M = dict(
n=15, t="Historia, baza danych i wydajność", short="Historia i baza", track="DevOps + Architect",
intro="Poziomy historii, history cleanup i TTL, własne strumienie historii, wspierane bazy i ich wymagania, upgrade schematu oraz typowe problemy wydajnościowe.",
lessons=[
("Poziomy historii", r"""
<p>Silnik produkuje <strong>history events</strong> (start/koniec instancji, aktywności, zadania, zmiany zmiennych, incydenty…) i zapisuje je w tabelach <code>ACT_HI_*</code>. Ile – decyduje <code>historyLevel</code>:</p>
<table>
<thead>
<tr>
<th>Poziom</th>
<th>Co zawiera (w skrócie)</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>none</code></td>
<td>nic</td>
</tr>
<tr>
<td><code>activity</code></td>
<td>instancje procesów, instancje aktywności, zadania, incydenty itp. – „co się wydarzyło i kiedy”</td>
</tr>
<tr>
<td><code>audit</code></td>
<td>+ <strong>ostatnie wartości zmiennych</strong> (<code>ACT_HI_VARINST</code>)</td>
</tr>
<tr>
<td><code>full</code></td>
<td>+ <strong>każda zmiana</strong> zmiennych (<code>ACT_HI_DETAIL</code>), logi jobów/external tasków, log operacji użytkowników, pełne dane decyzji itp.</td>
</tr>
<tr>
<td>custom</td>
<td>własna implementacja <code>HistoryLevel</code> – wybrane zdarzenia</td>
</tr>
</tbody>
</table>
<p>Domyślnie: silnik – <code>audit</code>, <strong>starter Spring Boot – <code>full</code></strong>. Poziom jest zapisywany w bazie (<code>ACT_GE_PROPERTY</code>) – silnik skonfigurowany inaczej niż baza nie wystartuje (chyba że ustawisz <code>auto</code>, który przejmuje poziom z bazy). Zmiana poziomu na istniejącej bazie to więc świadoma operacja, a nie tylko zmiana YAML. Cockpit EE (widok historyczny) i Optimize potrzebują <code>full</code>. Na dużych wolumenach wiele zespołów schodziło do <code>audit</code> albo custom.</p>
<p>Historia to też <strong>audit trail</strong>: kto ukończył zadanie, kto zmodyfikował instancję, kto zmienił zmienną (user operation log). W branżach regulowanych to wymóg.</p>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>Nie ma poziomów historii. Broker eksportuje <strong>wszystkie</strong> rekordy przez exportery do secondary storage (Elasticsearch/OpenSearch, od 8.9 także RDBMS), z którego czytają Operate/Tasklist/API. Retencja to polityki ILM/retention w magazynie, a nie history cleanup w silniku.</p></aside>
"""),
("History cleanup i historyTimeToLive", r"""
<p>Bez sprzątania tabele <code>ACT_HI_*</code> rosną bez końca. Mechanizm:</p>
<ol>
<li>Każda definicja procesu/decyzji/case'a ma <strong><code>historyTimeToLive</code></strong> (TTL w dniach lub <code>P180D</code>), w modelu: <code>camunda:historyTimeToLive="180"</code>.</li>
<li>Strategia <strong>removal-time-based</strong> (domyślna od 7.10): przy zakończeniu instancji silnik wylicza <code>REMOVAL_TIME_</code> = koniec (lub start) <strong>instancji nadrzędnej</strong> + TTL i zapisuje go w każdym wierszu historii tej instancji i jej podprocesów.</li>
<li><strong>History cleanup job</strong> działa w <strong>oknie czasowym</strong> (np. 22:00–05:00) i kasuje porcjami wiersze z przeszłym <code>REMOVAL_TIME_</code>.</li>
</ol>
<pre><code class="language-yaml">camunda.bpm.generic-properties.properties:
  historyCleanupStrategy: removalTimeBased
  historyRemovalTimeStrategy: end          # end | start | none
  historyCleanupBatchWindowStartTime: &quot;22:00&quot;
  historyCleanupBatchWindowEndTime: &quot;05:00&quot;
  historyCleanupBatchSize: 500
  historyCleanupDegreeOfParallelism: 2     # 1..8
  enforceHistoryTimeToLive: true
</code></pre>
<ul>
<li>Od <strong>7.20</strong> <code>enforceHistoryTimeToLive</code> jest domyślnie włączone – deployment bez TTL jest <strong>odrzucany</strong> (Modeler od pewnego czasu wstawia domyślnie 180 dni). Częsty szok przy upgradzie do 7.20.</li>
<li>Instancje zakończone <strong>przed</strong> ustawieniem TTL nie mają <code>REMOVAL_TIME_</code> – trzeba je „dociągnąć” batchem:</li>
</ul>
<pre><code class="language-java">historyService.setRemovalTimeToHistoricProcessInstances()
    .calculatedRemovalTime()
    .byQuery(historyService.createHistoricProcessInstanceQuery().finished())
    .hierarchical()
    .executeAsync();
</code></pre>
<ul>
<li>Ręczne wywołanie: <code>historyService.cleanUpHistoryAsync(true)</code>; status – zapytanie o job history cleanup / Cockpit.</li>
<li>Legacy: strategia <strong>end-time-based</strong> (szuka zakończonych instancji z <code>END_TIME_ + TTL &lt; now</code>) – wolniejsza na dużych tabelach.</li>
</ul>
"""),
("Historia poza bazą", r"""
<p>Wbudowany zapis historii można zastąpić lub uzupełnić <strong><code>HistoryEventHandler</code></strong>:</p>
<pre><code class="language-java">config.setHistoryEventHandler(new CompositeDbHistoryEventHandler(new KafkaHistoryEventHandler(producer)));
</code></pre>
<p>Wzorce: historia do Elasticsearch/ELK (wyszukiwanie, dashboardy), do Kafki (data lake, event-driven reporting), redukcja historii w bazie do minimum (<code>audit</code>) + pełne dane gdzie indziej. Ważne: handler działa <strong>w transakcji silnika</strong> – wysyłka sieciowa wydłuża transakcję i może ją wycofać, dlatego często buforowano zdarzenia i wysyłano po commicie.</p>
<p>Optimize (EE) importuje historię z bazy przez REST/importer – generuje dodatkowe obciążenie odczytu.</p>
"""),
("Bazy danych i ich wymagania", r"""
<p>Wspierane (zależnie od wersji): <strong>PostgreSQL</strong>, <strong>Oracle</strong>, <strong>Microsoft SQL Server</strong>, <strong>MySQL</strong>, <strong>MariaDB</strong>, <strong>IBM DB2</strong>, H2 (tylko testy/dev). CockroachDB był wspierany przez kilka wersji, potem usunięty.</p>
<p>Wymagania, o które ludzie się potykali:</p>
<ul>
<li>Poziom izolacji <strong>READ COMMITTED</strong>.</li>
<li><strong>SQL Server: <code>READ_COMMITTED_SNAPSHOT ON</code></strong> – bez tego blokady odczytu prowadzą do deadlocków przy współbieżnych transakcjach silnika. Klasyk w bankach i ubezpieczeniach na MSSQL.</li>
<li><strong>Oracle</strong>: limity długości stringów przy znakach wielobajtowych; sekwencje/ID nie dotyczą (C7 używa UUID-ów jako ID – generator <code>StrongUuidGenerator</code> domyślnie w Spring Boot, w starszym silniku <code>DbIdGenerator</code>).</li>
<li><strong>MySQL/MariaDB</strong>: precyzja timestampów (milisekundy) i odpowiednie ustawienia (<code>sql_mode</code>, kodowanie utf8mb4), uwaga na deadlocki przy dużej współbieżności.</li>
<li>Pula połączeń dopasowana do wątków Job Executora + HTTP.</li>
</ul>
"""),
("Upgrade schematu i wersji", r"""
<ul>
<li>Wersja schematu jest w <code>ACT_GE_PROPERTY</code> i w <code>ACT_GE_SCHEMA_LOG</code>.</li>
<li>Upgrade minor (np. 7.21 → 7.22): skrypt <code>*_engine_7.21_to_7.22.sql</code> (i identity). Przy przeskoku o kilka wersji – <strong>wszystkie skrypty po kolei</strong> (7.19→7.20→7.21→7.22). Do tego przegląd <em>update guide</em> każdej wersji (zmiany zachowania, np. enforce TTL w 7.20, Spring Boot 3 w 7.20).</li>
<li>Patch level (7.22.0 → 7.22.x): zwykle bez zmian schematu, czasem skrypty patch.</li>
<li>Od 7.16 dostępny changelog <strong>Liquibase</strong> do instalacji/upgrade'u.</li>
<li><strong>Rolling update</strong>: C7 wspiera aktualizację klastra bez zatrzymania – najpierw schemat (nowa wersja jest kompatybilna ze starym silnikiem o jedną wersję minor wstecz), potem po kolei węzły.</li>
<li>Zawsze: backup bazy, test upgrade'u na kopii produkcji (czas skryptów na dużych tabelach historii!).</li>
</ul>
"""),
("Wydajność – co boli w praktyce", r"""
<table>
<thead>
<tr>
<th>Objaw</th>
<th>Typowa przyczyna</th>
<th>Kierunek naprawy</th>
</tr>
</thead>
<tbody>
<tr>
<td>Wolna Tasklist / lista zadań</td>
<td>autoryzacje + filtry ze zmiennymi, brak indeksów</td>
<td>uprościć filtry, indeksy, ograniczyć zmienne na liście, własny tasklist</td>
</tr>
<tr>
<td>Rosnąca baza, wolne zapytania historii</td>
<td>brak TTL/cleanup, <code>full</code>, duże zmienne</td>
<td>TTL + cleanup, <code>audit</code>, referencje zamiast obiektów</td>
</tr>
<tr>
<td>Joby wykonywane z opóźnieniem</td>
<td>za mała pula wątków, długie delegaty, za mało połączeń DB, konkurencja akwizycji</td>
<td>tuning Job Executora, async/external tasks dla długich operacji, backoff, priorytety</td>
</tr>
<tr>
<td><code>OptimisticLockingException</code> w logach</td>
<td>równoległe gałęzie, korelacje</td>
<td>async na joinach, exclusive jobs, retry po stronie klienta</td>
</tr>
<tr>
<td>Długie transakcje / timeouty</td>
<td>wiele kroków bez save pointów, ciężkie MI</td>
<td>async continuations, batch, mniejsze transakcje</td>
</tr>
<tr>
<td>Wolny Cockpit (dashboard)</td>
<td>statystyki liczone na dużych tabelach runtime/historii</td>
<td>sprzątanie, indeksy, mniej instancji „wiszących”</td>
</tr>
<tr>
<td>Deadlocki</td>
<td>MSSQL bez snapshot isolation, współbieżne operacje na tej samej instancji</td>
<td>konfiguracja bazy, modelowanie</td>
</tr>
</tbody>
</table>
<p>Narzędzia diagnostyczne: logi SQL (<code>org.camunda.bpm.engine.impl.persistence.entity</code> na DEBUG), metryki silnika, <code>managementService.getTableCount()</code>, plany zapytań w bazie, liczniki jobów/incydentów.</p>
<p>Przy skalowaniu C7 wąskim gardłem prawie zawsze jest <strong>baza</strong> (zapisy runtime + historia), a nie CPU węzłów. Dokładanie węzłów pomaga tylko do momentu, w którym baza nadąża – stąd nacisk na mniejsze transakcje, mniej historii i mniej zmiennych.</p>
"""),
],
quiz=[
("Jaki jest domyślny poziom historii w Spring Boot starterze C7?", ["none", "activity", "audit", "full"], 3, "Silnik sam z siebie ma domyślnie audit, ale starter Spring Boot ustawia full. Na dużych wolumenach warto to świadomie zmienić."),
("Po upgradzie do 7.20 deployment nowych procesów zaczął się wywalać. Najbardziej prawdopodobna przyczyna?", ["Włączone domyślnie enforceHistoryTimeToLive – procesy bez historyTimeToLive są odrzucane", "Zmiana domyślnej bazy", "Usunięcie JUEL", "Wyłączenie REST API"], 0, "7.20 wymusza TTL historii. Rozwiązanie: dodać TTL do modeli (lub świadomie wyłączyć wymuszenie)."),
("Na czym polega strategia removal-time-based?", ["Cleanup szuka instancji z END_TIME_ + TTL < now", "Przy zakończeniu (lub starcie) instancji nadrzędnej silnik zapisuje REMOVAL_TIME_ w każdym wierszu historii, a cleanup kasuje wiersze z przeszłym removal time", "Historia jest usuwana przy zakończeniu instancji", "TTL jest liczony od wdrożenia definicji"], 1, "Removal time jest liczony raz i dziedziczony w hierarchii, dzięki czemu cleanup to proste kasowanie po indeksie."),
("Jakie ustawienie bazy jest wymagane dla SQL Server, żeby uniknąć deadlocków?", ["SERIALIZABLE", "READ_COMMITTED_SNAPSHOT ON", "AUTOCOMMIT OFF", "Partycjonowanie tabel"], 1, "Bez snapshot isolation odczyty blokują się z zapisami i współbieżne transakcje silnika łatwo tworzą deadlocki."),
("Przechodzisz z 7.18 na 7.22. Jak aktualizujesz schemat?", ["Uruchamiasz tylko skrypt 7.21_to_7.22", "Uruchamiasz kolejno wszystkie skrypty: 7.18→7.19, 7.19→7.20, 7.20→7.21, 7.21→7.22 (i czytasz update guide każdej wersji)", "schema-update=true zawsze wystarczy", "Trzeba postawić nową bazę"], 1, "Skrypty minor są inkrementalne. Update guides opisują zmiany zachowania, które bywają ważniejsze od SQL."),
],
mins=[4, 5, 4, 4, 4, 4],
qmin=3,
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm15_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
M['mins'] = [n + _X['extra'](_X['PL'][i]) for i, n in enumerate(M['mins'])]
