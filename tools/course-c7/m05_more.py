import html, re


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


def extra(h):
    """Reading minutes of an addition (same formula as the Camunda 8 course, no minimum)."""
    if not h:
        return 0
    words = len(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).split())
    return round(words / 90 + h.count('<pre>') * 1.5)


SHADOW_JAVA = """
Bpmn.createExecutableProcess("m05shadow").camundaHistoryTimeToLive(1).startEvent()
  .subProcess("sp").camundaInputParameter("status", "IN-SUB")     // local copy in the subprocess
    .embeddedSubProcess().startEvent()
    .serviceTask("read1").camundaExpression("${execution.setVariable('seenInSub', status)}")
    .serviceTask("write1").camundaExpression("${execution.setVariable('status', 'CHANGED-IN-SUB')}")
    .endEvent().subProcessDone()
  .userTask("wait").endEvent().done();

rs.startProcessInstanceByKey("m05shadow", Variables.putValue("status", "NEW"));
"""

SHADOW_OUT = """
M05 A after subprocess: {seenInSub=IN-SUB, status=NEW}
"""

TYPES_OUT = """
select type_, text_, long_, double_, bytearray_id_ is not null as bytes from act_ru_variable ...
M05 B i         -> type_=integer,                 text_=42,   long_=42
M05 B l         -> type_=long,                    text_=42,   long_=42
M05 B d         -> type_=double,                  double_=4.2
M05 B b         -> type_=boolean,                 long_=1
M05 B s         -> type_=string,                  text_=hello
M05 B dt        -> type_=date,                    long_=0
M05 B n         -> type_=null
M05 B typedNull -> type_=string,                  text_=null
M05 B bytes     -> type_=bytes,                   bytes=true
M05 B bd        -> type_=spin://application/json, bytes=true     (BigDecimal 19.99)
M05 B map       -> type_=spin://application/json, bytes=true     (HashMap)
"""

STR_OUT = """
M05 C string 3999 -> type_=string, text_=xxx...
M05 C string 4000 -> type_=string, text_=xxx...
M05 C string 4001 -> BadUserRequestException: Variable value is too long
M05 C string 5000 -> BadUserRequestException: Variable value is too long
M05 C 5000 chars as Object JSON -> type_=spin://application/json, bytes=true
"""

TRANSIENT_JAVA = """
rs.startProcessInstanceByKey("m05wait", Variables.createVariables()
    .putValueTyped("secret", Variables.stringValue("s3cr3t", true))   // true = transient
    .putValue("visible", "ok"));
"""

TRANSIENT_OUT = """
M05 D after start with transient 'secret': { visible => Value 'ok' ... } hi_varinst=[visible]
"""

SER_OUT = """
M05 A historyLevel=full javaSerializationFormatEnabled=false deserializationTypeValidationEnabled=false
M05 E POJO -> format=application/json type=lab.M05Runner$Order value={"id":"ORD-1","total":1500,"items":[]}
M05 E java serialization OK                        <- Java API, format JAVA set explicitly
     act_ru_variable: type_=serializable text2_=lab.M05Runner$Order
M05 E read class that no longer exists -> ProcessEngineException: Cannot deserialize object in variable
      'renamed': SPIN/JACKSON-JSON-01007 Cannot construct java type from string 'com.acme.OldOrder'
M05 E getVariables (all) -> ProcessEngineException
M05 E getVariables(id, deserialize=false) size=18

REST:
PUT .../variables/j  {"type":"Object","valueInfo":{"serializationDataFormat":"application/x-java-serialized-object",...}}
-> 500 ENGINE-17007 Cannot set variable with name j. Java serialization format is prohibited
PUT .../variables/pb {"type":"Object","value":"{}","valueInfo":{"objectTypeName":"java.lang.ProcessBuilder",...}}
-> 204
"""

HIST_OUT = """
M05 F after 10 updates: hi_varinst=1 hi_detail=11 ru_variable=1
M05 F big object items=20000 bytes=468922 start 37 ms, 5x read+write 198 ms,
      bytearray rows for instance (ru+hi)=7
"""

PL = [
# 1 Scope i propagacja
f"""
<h3>Przesłonięcie zmiennej: sprawdzenie</h3>
<p>Reguły zakresów najlepiej widać na zmiennej o tej samej nazwie na dwóch poziomach. Podproces dostaje mapowaniem wejścia własną zmienną <code>status</code>, a w środku jedno zadanie ją czyta, drugie zmienia przez <code>setVariable</code>:</p>
{code("java", SHADOW_JAVA)}
{code("text", SHADOW_OUT)}
<p>Wewnątrz podprocesu odczyt <code>status</code> zwrócił lokalne „IN-SUB”, a nie „NEW” z instancji procesu. Zapis przez <code>setVariable</code> również trafił do kopii lokalnej, bo silnik zapisuje tam, gdzie znajdzie zmienną pierwszą, idąc od bieżącego zakresu w górę. Po zakończeniu podprocesu kopia zniknęła, a w instancji procesu nadal jest „NEW”. Zmiana nie wydostała się na zewnątrz i nie było przy tym żadnego błędu ani ostrzeżenia.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Ta sama nazwa na dwóch poziomach</b></div><p>Przesłanianie przydaje się w multi-instance, gdzie każda instancja ma mieć własny element kolekcji. Poza tym lepiej unikać nazw powtarzających się między zakresami, bo zmiana „ginie” bez śladu. Jeśli wynik ma wrócić do procesu, nazwij go inaczej albo dodaj mapowanie wyjścia.</p></aside>
""",
# 2 Typy i Typed Value API
f"""
<h3>Jak typy lądują w ACT_RU_VARIABLE</h3>
<p>Na jednej instancji zapisałem przez Java API wartości różnych typów i odczytałem prosto z bazy kolumny, w których silnik je trzyma:</p>
{code("text", TYPES_OUT)}
<p>Liczby całkowite trafiają do <code>LONG_</code>, a dodatkowo do <code>TEXT_</code> jako tekst, wartości logiczne do <code>LONG_</code> jako 1 lub 0, data jako liczba milisekund. Zwykłe <code>null</code> dostaje osobny typ <code>null</code>, a <code>Variables.stringValue(null)</code> to wartość null, która zachowuje typ string; ma to znaczenie, gdy później chcesz ustawić tę zmienną z REST albo zapytać o nią po typie. <code>BigDecimal</code> i <code>HashMap</code> nie mają typu prostego, więc stały się obiektami JSON w tablicy bajtów.</p>

<h3>Limit 4000 znaków i zmienne ulotne</h3>
{code("text", STR_OUT)}
<p>Napis do 4000 znaków mieści się w kolumnie <code>TEXT_</code>, dłuższy kończy się wyjątkiem <code>Variable value is too long</code>. Dłuższy tekst trzeba zapisać jako obiekt JSON, plik albo tablicę bajtów; wtedy ląduje w <code>ACT_GE_BYTEARRAY</code>, ale traci możliwość wyszukiwania po wartości.</p>
{code("java", TRANSIENT_JAVA)}
{code("text", TRANSIENT_OUT)}
<p>Zmienna oznaczona jako ulotna (transient) jest dostępna dla kodu w tej samej transakcji, ale nie zapisuje się ani w runtime, ani w historii. Nadaje się na hasła, tokeny i duże odpowiedzi, które proces przetwarza od razu i nie musi przechowywać.</p>
""",
# 3 Serializacja obiektów
f"""
<h3>Co silnik robi z obiektami</h3>
{code("text", SER_OUT)}
<p>Z tego zapisu wynika kilka rzeczy, które warto znać przed pierwszym wdrożeniem.</p>
<ol>
<li>Przy ustawieniu <code>default-serialization-format: application/json</code> POJO zapisuje się jako JSON z nazwą klasy. Ta nazwa jest częścią danych: po zmianie pakietu albo nazwy klasy stare instancje nie dają się odczytać, co symuluje zmienna z typem <code>com.acme.OldOrder</code>.</li>
<li>Jedna nieczytelna zmienna psuje <code>getVariables()</code> dla całej instancji. Odczyt bez deserializacji (<code>getVariablesTyped(id, false)</code>) działa i pozwala obejrzeć surowy JSON.</li>
<li>Flaga <code>javaSerializationFormatEnabled=false</code> blokuje ustawienie zserializowanego obiektu Javy z zewnątrz (REST zwrócił ENGINE-17007), ale Java API z jawnie wybranym formatem JAVA nadal zapisało zmienną typu <code>serializable</code>. Blokada chroni przed danymi od klienta, a nie przed własnym kodem.</li>
<li>Domyślnie <code>deserializationTypeValidationEnabled</code> jest wyłączone, więc REST przyjął obiekt z typem <code>java.lang.ProcessBuilder</code>. Dokumentacja Camundy zaleca włączenie walidacji typów i listę dozwolonych pakietów, gdy REST jest dostępny dla innych systemów.</li>
</ol>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Typ Json zamiast obiektów klas</b></div><p>Zmienna typu Json (Spin) nie zawiera nazwy klasy, więc przetrwa refaktoryzację kodu. Dobrym kompromisem jest trzymanie w procesie tylko kluczy i małych wartości prostych, a pełnych obiektów w bazie aplikacji.</p></aside>
""",
# 4 Przechowywanie, historia i wydajność
f"""
<h3>Historia zmian i duże obiekty w liczbach</h3>
{code("text", HIST_OUT)}
<p>Starter Spring Boot ustawia domyślnie poziom historii <code>full</code>. Dziesięć zmian jednej zmiennej to wciąż jeden wiersz w <code>ACT_RU_VARIABLE</code> i jeden w <code>ACT_HI_VARINST</code>, ale jedenaście w <code>ACT_HI_DETAIL</code>: wartość początkowa i każda zmiana. Przy zmiennych aktualizowanych w pętli albo przy dużych obiektach to tabela, która rośnie najszybciej.</p>
<p>Obiekt z 20 000 pozycji zajął 469 KB JSON. Start z taką zmienną trwał 37 ms, a pięć cykli odczytu i zapisu 198 ms, czyli około 40 ms na cykl na lokalnej bazie. Po tych pięciu zapisach instancja ma już siedem wierszy w <code>ACT_GE_BYTEARRAY</code>, bo historia przy poziomie <code>full</code> zachowuje osobną kopię każdej wersji. Kilkaset kilobajtów razy liczba zmian razy liczba instancji szybko daje gigabajty.</p>
<table><thead><tr><th>Zjawisko</th><th>Skutek</th><th>Co zrobić</th></tr></thead><tbody>
<tr><td>Duży obiekt zmieniany w wielu krokach</td><td>kopia w historii przy każdej zmianie</td><td>trzymać w procesie identyfikator, dane w bazie aplikacji</td></tr>
<tr><td>Poziom historii <code>full</code></td><td>wiersz w <code>ACT_HI_DETAIL</code> na każdą zmianę</td><td>rozważyć <code>audit</code>, jeśli nikt nie analizuje zmian</td></tr>
<tr><td>Napis ponad 4000 znaków</td><td>wyjątek przy zapisie</td><td>Json, plik albo bajty</td></tr>
</tbody></table>
""",
]

EN = [
# 1
f"""
<h3>Shadowing a variable: a check</h3>
<p>Scope rules are easiest to see with a variable of the same name on two levels. The subprocess gets its own <code>status</code> variable through an input mapping, and inside it one task reads it while another changes it with <code>setVariable</code>:</p>
{code("java", SHADOW_JAVA)}
{code("text", SHADOW_OUT)}
<p>Inside the subprocess, reading <code>status</code> returned the local "IN-SUB", not "NEW" from the process instance. The write with <code>setVariable</code> also went to the local copy, because the engine writes where it first finds the variable, going up from the current scope. When the subprocess ended, the copy disappeared, and the process instance still holds "NEW". The change never got out, and there was no error or warning.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The same name on two levels</b></div><p>Shadowing is useful in multi-instance, where each instance must have its own element of the collection. Otherwise avoid names repeated across scopes, because a change "vanishes" without a trace. If a result should return to the process, give it a different name or add an output mapping.</p></aside>
""",
# 2
f"""
<h3>How types land in ACT_RU_VARIABLE</h3>
<p>On one instance I wrote values of different types through the Java API and read straight from the database the columns where the engine keeps them:</p>
{code("text", TYPES_OUT)}
<p>Integers go to <code>LONG_</code> and also to <code>TEXT_</code> as text, booleans to <code>LONG_</code> as 1 or 0, a date as a number of milliseconds. A plain <code>null</code> gets its own type <code>null</code>, while <code>Variables.stringValue(null)</code> is a null value that keeps the string type; this matters when you later set the variable from REST or query it by type. <code>BigDecimal</code> and <code>HashMap</code> have no primitive type, so they became JSON objects in the byte array table.</p>

<h3>The 4000-character limit and transient variables</h3>
{code("text", STR_OUT)}
<p>A string up to 4000 characters fits in the <code>TEXT_</code> column; a longer one ends with the exception <code>Variable value is too long</code>. Longer text must be stored as a JSON object, a file or a byte array; it then lands in <code>ACT_GE_BYTEARRAY</code>, but can no longer be searched by value.</p>
{code("java", TRANSIENT_JAVA)}
{code("text", TRANSIENT_OUT)}
<p>A variable marked as transient is available to code in the same transaction, but is stored neither in runtime nor in history. It suits passwords, tokens and large responses that the process handles right away and need not keep.</p>
""",
# 3
f"""
<h3>What the engine does with objects</h3>
{code("text", SER_OUT)}
<p>Several things follow from this log that are worth knowing before the first deployment.</p>
<ol>
<li>With <code>default-serialization-format: application/json</code> a POJO is stored as JSON with its class name. That name is part of the data: after a package or class rename old instances cannot be read, which the variable typed <code>com.acme.OldOrder</code> simulates.</li>
<li>One unreadable variable breaks <code>getVariables()</code> for the whole instance. Reading without deserialization (<code>getVariablesTyped(id, false)</code>) works and lets you see the raw JSON.</li>
<li>The flag <code>javaSerializationFormatEnabled=false</code> blocks setting a serialized Java object from outside (REST returned ENGINE-17007), but the Java API with the JAVA format chosen explicitly still stored a <code>serializable</code> variable. The block protects against client data, not against your own code.</li>
<li>By default <code>deserializationTypeValidationEnabled</code> is off, so REST accepted an object typed <code>java.lang.ProcessBuilder</code>. Camunda's documentation recommends enabling type validation with a list of allowed packages when REST is reachable by other systems.</li>
</ol>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>The Json type instead of class objects</b></div><p>A Json (Spin) variable carries no class name, so it survives code refactoring. A good compromise is to keep only keys and small primitive values in the process, and full objects in the application database.</p></aside>
""",
# 4
f"""
<h3>Change history and large objects in numbers</h3>
{code("text", HIST_OUT)}
<p>The Spring Boot starter sets the history level to <code>full</code> by default. Ten changes of one variable are still one row in <code>ACT_RU_VARIABLE</code> and one in <code>ACT_HI_VARINST</code>, but eleven in <code>ACT_HI_DETAIL</code>: the initial value and every change. With variables updated in a loop or with large objects, this is the table that grows fastest.</p>
<p>An object with 20,000 items took 469 KB of JSON. Starting with this variable took 37 ms, and five read-and-write cycles 198 ms, about 40 ms per cycle on a local database. After those five writes the instance already has seven rows in <code>ACT_GE_BYTEARRAY</code>, because history at level <code>full</code> keeps a separate copy of every version. A few hundred kilobytes times the number of changes times the number of instances quickly adds up to gigabytes.</p>
<table><thead><tr><th>Effect</th><th>Consequence</th><th>What to do</th></tr></thead><tbody>
<tr><td>A large object changed in many steps</td><td>a copy in history on every change</td><td>keep an id in the process, the data in the application database</td></tr>
<tr><td>History level <code>full</code></td><td>a row in <code>ACT_HI_DETAIL</code> per change</td><td>consider <code>audit</code> if nobody analyses changes</td></tr>
<tr><td>A string over 4000 characters</td><td>an exception on write</td><td>Json, a file or bytes</td></tr>
</tbody></table>
""",
]
