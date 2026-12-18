import re, html


def extra(h):
    if not h:
        return 0
    words = len(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).split())
    return round(words / 90 + h.count('<pre>') * 1.5)


PL = [
f"""
<h3>Liczby z laboratorium, które warto pamiętać</h3>
<p>Wszystkie poniższe wartości zmierzyłem na Camunda 7.24.0 ze Spring Boot 3.5 i PostgreSQL w trakcie budowy kursu. To nie są limity silnika, tylko punkty odniesienia, z którymi można porównać własny system.</p>
<table><thead><tr><th>Co</th><th>Wynik</th><th>Moduł</th></tr></thead><tbody>
<tr><td>start aplikacji z silnikiem i webappami</td><td>5,6–13 s, ok. 480–520 MiB</td><td>1, 19</td></tr>
<tr><td>kontynuacja asynchroniczna od commitu do wykonania</td><td>10–15 ms</td><td>6</td></tr>
<tr><td>timer PT2S przy domyślnym job executorze</td><td>ok. 5,1 s</td><td>7, 17</td></tr>
<tr><td>long polling zadania zewnętrznego</td><td>17–22 ms od startu instancji</td><td>8</td></tr>
<tr><td>wiersze historii krótkiej instancji na poziomie full</td><td>25</td><td>15</td></tr>
<tr><td>sprzątanie historii 300 instancji</td><td>295 ms</td><td>15</td></tr>
<tr><td>migracja batchem 203 instancji</td><td>2,2 s</td><td>14</td></tr>
<tr><td>ukończenie zadania z trzema integracjami po nim</td><td>3032 ms bez async, 18 ms z asyncAfter</td><td>18</td></tr>
<tr><td>trzy równoczesne ukończenia przed złączeniem</td><td>2 z 3 odrzucone bez asynchronicznego złączenia</td><td>18</td></tr>
<tr><td>pierwszy test procesu w JUnit / kolejne</td><td>0,6 s / 0,08–0,2 s</td><td>13</td></tr>
</tbody></table>
<h3>Pięć zachowań, które zaskoczyły najbardziej</h3>
<ol>
<li>Nieobsłużony błąd BPMN kończy instancję jako COMPLETED, bez incydentu, zarówno z delegata, jak i z zadania zewnętrznego (moduły 8 i 10).</li>
<li>Zawieszona instancja odrzuca komunikat zamiast go przechować (moduł 14).</li>
<li>Ustawienie ponowień usuwa incydenty natychmiast, nawet gdy job jeszcze się nie wykonał (moduł 14).</li>
<li>Wyjątek w handlerze kompensacji wycofuje cały przebieg razem z zapisem wykonanych kroków (moduł 17).</li>
<li>Domyślne REST API pozwala anonimowemu klientowi wdrożyć i uruchomić skrypt w JVM (moduł 16).</li>
</ol>
""",
f"""
<h3>Pojęcia, które pojawiły się w rozbudowanych lekcjach</h3>
<table><thead><tr><th>Pojęcie</th><th>Znaczenie</th></tr></thead><tbody>
<tr><td>Removal time</td><td>moment usunięcia historii, zapisywany w każdym wierszu <code>ACT_HI_*</code> przy końcu instancji</td></tr>
<tr><td>Outbox</td><td>tabela komunikatów zapisywana w transakcji silnika i wysyłana osobnym procesem</td></tr>
<tr><td>MDC</td><td>kontekst logowania; silnik wstawia identyfikatory instancji i aktywności, klucz biznesowy po włączeniu</td></tr>
<tr><td>Zawieszenie job definition</td><td>wstrzymanie wykonywania jobów danego kroku we wszystkich instancjach</td></tr>
<tr><td>User operation log</td><td>dziennik operacji wykonanych przez uwierzytelnionego użytkownika (<code>ACT_HI_OP_LOG</code>)</td></tr>
<tr><td>Task worker (TU)</td><td>liczba osób pracujących z zadaniami; metryka licencyjna Enterprise</td></tr>
<tr><td>ACT_GE_SCHEMA_LOG</td><td>tabela z historią wersji schematu; wpis dodaje każdy skrypt aktualizacji</td></tr>
</tbody></table>
""",
]

EN = [
f"""
<h3>Numbers from the lab worth remembering</h3>
<p>I measured all the values below on Camunda 7.24.0 with Spring Boot 3.5 and PostgreSQL while building the course. They are not engine limits but reference points to compare your own system against.</p>
<table><thead><tr><th>What</th><th>Result</th><th>Module</th></tr></thead><tbody>
<tr><td>startup of an application with engine and webapps</td><td>5.6–13 s, about 480–520 MiB</td><td>1, 19</td></tr>
<tr><td>asynchronous continuation from commit to execution</td><td>10–15 ms</td><td>6</td></tr>
<tr><td>PT2S timer with the default job executor</td><td>about 5.1 s</td><td>7, 17</td></tr>
<tr><td>external task long polling</td><td>17–22 ms after instance start</td><td>8</td></tr>
<tr><td>history rows of a short instance at level full</td><td>25</td><td>15</td></tr>
<tr><td>history cleanup of 300 instances</td><td>295 ms</td><td>15</td></tr>
<tr><td>batch migration of 203 instances</td><td>2.2 s</td><td>14</td></tr>
<tr><td>completing a task followed by three integrations</td><td>3032 ms without async, 18 ms with asyncAfter</td><td>18</td></tr>
<tr><td>three simultaneous completions before a join</td><td>2 of 3 rejected without an asynchronous join</td><td>18</td></tr>
<tr><td>first JUnit process test / following ones</td><td>0.6 s / 0.08–0.2 s</td><td>13</td></tr>
</tbody></table>
<h3>Five behaviours that surprised most</h3>
<ol>
<li>An unhandled BPMN error ends the instance as COMPLETED, without an incident, from a delegate as well as from an external task (modules 8 and 10).</li>
<li>A suspended instance rejects a message instead of keeping it (module 14).</li>
<li>Setting retries removes incidents immediately, even before the job has run (module 14).</li>
<li>An exception in a compensation handler rolls back the whole run, including the record of the steps performed (module 17).</li>
<li>The default REST API lets an anonymous client deploy and run a script inside the JVM (module 16).</li>
</ol>
""",
f"""
<h3>Terms from the expanded lessons</h3>
<table><thead><tr><th>Term</th><th>Meaning</th></tr></thead><tbody>
<tr><td>Removal time</td><td>when history is deleted, written into every <code>ACT_HI_*</code> row when the instance ends</td></tr>
<tr><td>Outbox</td><td>a message table written in the engine transaction and sent by a separate process</td></tr>
<tr><td>MDC</td><td>logging context; the engine puts instance and activity ids in it, the business key once enabled</td></tr>
<tr><td>Job definition suspension</td><td>stopping job execution of one step across all instances</td></tr>
<tr><td>User operation log</td><td>log of operations by an authenticated user (<code>ACT_HI_OP_LOG</code>)</td></tr>
<tr><td>Task worker (TU)</td><td>number of people working with tasks; an Enterprise licence metric</td></tr>
<tr><td>ACT_GE_SCHEMA_LOG</td><td>table with the schema version history; every upgrade script adds an entry</td></tr>
</tbody></table>
""",
]
