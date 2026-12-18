import html, re


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


def extra(h):
    """Reading minutes of an addition (same formula as the Camunda 8 course, no minimum)."""
    if not h:
        return 0
    words = len(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).split())
    return round(words / 90 + h.count('<pre>') * 1.5)


CENTRAL_OUT = """
$ curl -s https://repo1.maven.org/maven2/org/camunda/bpm/camunda-engine/   (excerpt)
7.22.0/         2024-09-30
7.23.0-alpha1/  2024-11-11   ...   7.23.0-alpha5/  2025-03-25
7.23.0/         2025-04-01
7.24.0-alpha1/  2025-06-06   7.24.0-alpha2/  2025-08-11   7.24.0-alpha3/  2025-09-29
7.24.0/         2025-10-07
"""

THREAD_JAVA = """
@Component("log")
public class LogDelegate implements JavaDelegate {
    public void execute(DelegateExecution ex) {
        System.out.println("DELEGATE " + ex.getCurrentActivityId()
            + " thread=" + Thread.currentThread().getName());
        if (Boolean.TRUE.equals(ex.getVariable("fail")))
            throw new IllegalStateException("payment gateway down");
    }
}
"""

THREAD_OUT = """
POST /engine-rest/process-definition/key/hello2/start {"businessKey":"OK-1"}                 [200]
POST ... {"businessKey":"FAIL-1","variables":{"fail":{"value":true,"type":"Boolean"}}}
{"type":"IllegalStateException","message":"payment gateway down","code":null}               [500]

DELEGATE charge thread=http-nio-8097-exec-2
DELEGATE charge thread=http-nio-8097-exec-5

select business_key_ from act_hi_procinst where proc_def_key_='hello2'
OK-1
"""

RUN_OUT = """
Spring Boot 3.5.8 + camunda-bpm-spring-boot-starter-rest/-webapp 7.24.0, Java 21
  Camunda Platform: (v7.24.0)
  Started App in 5.287 seconds
JAR with the web applications:      59.8 MB
up (REST answers) with PostgreSQL:  5.6-6.8 s     with H2 in memory: 6.0-6.3 s
memory (RSS) after start:           490 MiB with PostgreSQL, 471 MiB with H2
"""

WEB_OUT = """
/camunda/app/cockpit/default/    200  <!DOCTYPE html> ...
/camunda/app/tasklist/default/   200
/camunda/app/admin/default/      200
/engine-rest/version             200  {"version":"7.24.0"}
/engine-rest/engine              200  [{"name":"default"}]
"""

TABLES_OUT = """
select substring(table_name,1,6), count(*) from information_schema.tables ... group by 1
act_ge | 3     act_hi | 18     act_id | 6     act_re | 6     act_ru | 16      (49 tables)

right after the start (one deployed process, user demo):
act_ge_bytearray=1 act_ge_property=9 act_ge_schema_log=1 act_id_group=1 act_id_membership=1
act_id_user=1 act_re_deployment=1 act_re_procdef=1 act_ru_authorization=22
"""

ROWS_OUT = """
table                  before  started  completed
act_ru_execution            0        1          0
act_ru_task                 0        1          0
act_ru_variable             0        1          0
act_ru_task_meter_log       0        1          1
act_hi_procinst             0        1          1
act_hi_actinst              0        2          3
act_hi_taskinst             0        1          1
act_hi_varinst              0        1          1
act_hi_detail               0        1          1
act_hi_identitylink         0        1          1
"""

PL = [
# 1
f"""
<h3>Wydania w Maven Central</h3>
<p>Katalog artefaktu <code>camunda-engine</code> w Maven Central pokazuje rytm wydań wersji Community lepiej niż jakakolwiek tabela:</p>
{code("text", CENTRAL_OUT)}
<p>Widać dwie rzeczy. Wersje minor wychodziły w kwietniu i październiku, poprzedzone kilkoma wydaniami alpha. Wersja 7.24.0 z 7 października 2025 jest ostatnią w Maven Central: nie ma tam ani 7.25, ani żadnych wydań poprawkowych 7.24.x. Poprawki wychodzą już tylko w linii Enterprise, z przyrostkiem <code>-ee</code> i z repozytorium Camundy wymagającego logowania. W module 25 kursu Camunda 8 natrafiliśmy na zależność od <code>7.24.11-ee</code>, co pokazuje, że ta linia żyje dalej, ale poza zasięgiem użytkowników wersji Community.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Sprawdź, skąd bierzesz silnik</b></div><p>Jeśli projekt na wersji Community stoi na 7.24.0, to jest to ostatnia wersja, jaką dostanie z Maven Central. Poprawki bezpieczeństwa po tej dacie wymagają subskrypcji, przejścia na fork (Operaton, CIB seven) albo migracji do Camundy 8.</p></aside>
""",
# 2
f"""
<h3>Biblioteka w tym samym wątku: sprawdzenie</h3>
<p>Przez cały kurs korzystam z małej aplikacji Spring Boot z Camundą 7.24.0 i PostgreSQL. Pierwsze doświadczenie pokazuje, co znaczy „silnik jako biblioteka”. Delegat wypisuje nazwę wątku i rzuca wyjątek, gdy dostanie zmienną <code>fail</code>:</p>
{code("java", THREAD_JAVA)}
{code("text", THREAD_OUT)}
<p>Delegat wykonał się w wątku serwera HTTP, który obsługiwał żądanie startu, a nie w żadnym osobnym procesie silnika. Wyjątek dotarł prosto do klienta jako błąd 500, a w tabeli historii nie został nawet ślad instancji <code>FAIL-1</code>: cała transakcja, z utworzeniem instancji włącznie, została wycofana. To jest jednocześnie największa wygoda Camundy 7 i źródło wielu pułapek z modułu 6.</p>
""",
# 3
f"""
<h3>Ile waży aplikacja z silnikiem</h3>
<p>Ta sama aplikacja laboratoryjna z REST API i aplikacjami webowymi, zmierzona po zbudowaniu:</p>
{code("text", RUN_OUT)}
<p>Start trwa około sześciu sekund niezależnie od bazy, a pamięć po starcie to prawie pół gigabajta, głównie przez aplikacje webowe i Spring. W modelu z silnikiem osadzonym każda instancja aplikacji płaci ten koszt osobno, więc przy kilkunastu mikroserwisach z własnym silnikiem warto policzyć, ile pamięci zajmują same silniki i Cockpity, z których i tak korzysta tylko jeden.</p>
""",
# 4
f"""
<h3>Aplikacje webowe w starterze</h3>
<p>Starter <code>camunda-bpm-spring-boot-starter-webapp</code> dokłada Cockpit, Tasklist i Admin pod ścieżką <code>/camunda</code>, a starter REST wystawia API pod <code>/engine-rest</code>:</p>
{code("text", WEB_OUT)}
<p>Strony aplikacji webowych odpowiadają bez logowania, bo samo logowanie odbywa się już w przeglądarce. REST API w tej konfiguracji nie wymaga uwierzytelnienia wcale, co w module 16 będzie punktem wyjścia do rozmowy o bezpieczeństwie: domyślny starter wystawia pełne API silnika każdemu, kto dotrze do portu.</p>
""",
# 5
f"""
<h3>Tabele i wiersze na żywym silniku</h3>
<p>Po pierwszym starcie z pustą bazą PostgreSQL silnik sam założył schemat:</p>
{code("text", TABLES_OUT)}
<p>Już na starcie w bazie jest 22 wpisy autoryzacji dla użytkownika administratora, jedno wdrożenie i jego plik w <code>ACT_GE_BYTEARRAY</code>. Potem uruchomiłem jedną instancję procesu z zadaniem użytkownika i zakończyłem to zadanie, licząc wiersze po każdym kroku:</p>
{code("text", ROWS_OUT)}
<p>Instancja czekająca na zadanie to trzy wiersze w tabelach runtime i sześć w historii. Po zakończeniu tabele runtime są puste, a historia zostaje i rośnie: dla jednej prostej instancji to już osiem wierszy, a przy prawdziwym procesie z kilkunastoma krokami i zmiennymi kilkadziesiąt. Licznik <code>ACT_RU_TASK_METER_LOG</code> nie znika po zakończeniu, bo służy do liczenia użycia. To dlatego w module 15 tak dużo miejsca zajmuje sprzątanie historii.</p>
""",
]

EN = [
# 1
f"""
<h3>Releases in Maven Central</h3>
<p>The directory of the <code>camunda-engine</code> artifact in Maven Central shows the rhythm of Community releases better than any table:</p>
{code("text", CENTRAL_OUT)}
<p>Two things stand out. Minor versions came out in April and October, preceded by several alpha releases. Version 7.24.0 of 7 October 2025 is the last one in Maven Central: there is no 7.25 and no 7.24.x patch release there. Patches now come out only in the Enterprise line, with an <code>-ee</code> suffix, from Camunda's repository that requires a login. In module 25 of the Camunda 8 course we came across a dependency on <code>7.24.11-ee</code>, which shows that this line lives on, but out of reach for Community users.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Check where your engine comes from</b></div><p>If a Community project runs on 7.24.0, that is the last version it will get from Maven Central. Security fixes after that date require a subscription, a move to a fork (Operaton, CIB seven) or a migration to Camunda 8.</p></aside>
""",
# 2
f"""
<h3>A library in the same thread: a check</h3>
<p>Throughout the course I use a small Spring Boot application with Camunda 7.24.0 and PostgreSQL. The first experiment shows what "the engine as a library" means. A delegate prints the thread name and throws an exception when it gets the <code>fail</code> variable:</p>
{code("java", THREAD_JAVA)}
{code("text", THREAD_OUT)}
<p>The delegate ran in the HTTP server thread that handled the start request, not in any separate engine process. The exception went straight to the client as a 500 error, and the history table holds no trace of instance <code>FAIL-1</code>: the whole transaction, including creating the instance, was rolled back. This is both the greatest convenience of Camunda 7 and the source of many of the pitfalls in module 6.</p>
""",
# 3
f"""
<h3>How much an application with the engine weighs</h3>
<p>The same lab application with the REST API and the web applications, measured after the build:</p>
{code("text", RUN_OUT)}
<p>Startup takes about six seconds regardless of the database, and memory after startup is almost half a gigabyte, mostly because of the web applications and Spring. In the embedded model every application instance pays this cost separately, so with a dozen microservices each with its own engine it is worth counting how much memory the engines and Cockpits take, when only one of them gets used anyway.</p>
""",
# 4
f"""
<h3>The web applications in the starter</h3>
<p>The <code>camunda-bpm-spring-boot-starter-webapp</code> starter adds Cockpit, Tasklist and Admin under <code>/camunda</code>, and the REST starter exposes the API under <code>/engine-rest</code>:</p>
{code("text", WEB_OUT)}
<p>The web application pages answer without a login, because the login itself happens in the browser. The REST API in this configuration requires no authentication at all, which will be the starting point for the security discussion in module 16: the default starter exposes the full engine API to anyone who can reach the port.</p>
""",
# 5
f"""
<h3>Tables and rows on a live engine</h3>
<p>After the first start with an empty PostgreSQL database, the engine created the schema itself:</p>
{code("text", TABLES_OUT)}
<p>Right from the start the database holds 22 authorization entries for the admin user, one deployment and its file in <code>ACT_GE_BYTEARRAY</code>. Then I started one instance of a process with a user task and completed that task, counting rows after each step:</p>
{code("text", ROWS_OUT)}
<p>An instance waiting on a task is three rows in the runtime tables and six in history. After completion the runtime tables are empty, while history stays and grows: for one simple instance that is already eight rows, and for a real process with a dozen steps and variables, several dozen. The <code>ACT_RU_TASK_METER_LOG</code> counter does not disappear on completion, because it is used to count usage. That is why history cleanup takes up so much room in module 15.</p>
""",
]
