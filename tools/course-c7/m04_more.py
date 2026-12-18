import html, re


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


def extra(h):
    """Reading minutes of an addition (same formula as the Camunda 8 course, no minimum)."""
    if not h:
        return 0
    words = len(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).split())
    return round(words / 90 + h.count('<pre>') * 1.5)


IMPL_JAVA = """
Bpmn.createExecutableProcess("m04impl").camundaHistoryTimeToLive(1).startEvent()
    .serviceTask("byClass").camundaClass("lab.M04Beans$CountingDelegate")
    .serviceTask("byBean").camundaDelegateExpression("${statefulBean}")
    .serviceTask("byExpr").camundaExpression("${statefulBean.price(amount)}")
                          .camundaResultVariable("price")
    .userTask("wait").endEvent().done();

// both delegates keep a field "calls" and print it
"""

IMPL_OUT = """
M04 class delegate instance=501956f9 calls=1
M04 bean delegate instance=76d220eb calls=1
M04 class delegate instance=213c812a calls=1
M04 bean delegate instance=76d220eb calls=2
M04 class delegate instance=436103b1 calls=1
M04 bean delegate instance=76d220eb calls=3
M04 A class instances created=3 variables={amount=102, price=204}
"""

SCOPE_JAVA = """
@Component("setter")
public class Setter implements JavaDelegate {
  public void execute(DelegateExecution ex) {
    ex.setVariable("viaSetVariable", "set in " + ex.getCurrentActivityId());
    ex.setVariableLocal("viaSetVariableLocal", "local in " + ex.getCurrentActivityId());
    System.out.println("M04 setter activity=" + ex.getCurrentActivityId()
        + " businessKey=" + ex.getProcessBusinessKey()
        + " element=" + ex.getBpmnModelElementInstance().getElementType().getTypeName()
        + " sees inp=" + ex.getVariable("inp") + " local names=" + ex.getVariableNamesLocal());
  }
}

// process: subProcess(inSub: setter) -> withIo (input inp=${amount+1}: setter)
//          -> withIoOut (input inp=${amount+2}, output result=${inp*10}: setter) -> wait
"""

SCOPE_OUT = """
M04 setter activity=inSub     businessKey=R43965-B element=serviceTask sees inp=null local names=[viaSetVariableLocal]
M04 setter activity=withIo    businessKey=R43965-B element=serviceTask sees inp=6 local names=[inp, viaSetVariableLocal]
M04 setter activity=withIoOut businessKey=R43965-B element=serviceTask sees inp=7 local names=[inp, viaSetVariableLocal]
M04 B process variables after={amount=5, result=70, viaSetVariable=set in withIoOut}
"""

EL_XML = """
<bpmn:process id="m04el" ...>
  <!-- process: start, end -->
  <bpmn:startEvent id="s">            <!-- end -->
  <bpmn:serviceTask id="t1" camunda:expression="${true}">   <!-- start, end -->
  <bpmn:sequenceFlow id="f2" sourceRef="t1" targetRef="e">  <!-- take -->
  <bpmn:endEvent id="e">              <!-- start -->
<!-- every listener is delegateExpression="${tracer}"; the end listener of t1 throws when boom=true -->
"""

EL_OUT = """
M04 C --- normal run
M04 exec start s       <- process start (current activity is already the start event)
M04 exec end s
M04 exec start t1
M04 exec end t1
M04 exec take t1       <- take on f2 (the execution still points at t1)
M04 exec start e
M04 exec end e         <- process end
M04 C --- run with boom=true
M04 exec start s
M04 exec end s
M04 exec start t1
M04 exec end t1
M04 C start failed: IllegalStateException: end listener failed
M04 C history instances C2=0
"""

TL_OUT = """
M04 D --- start
M04 task create approve assignee=demo
M04 task assignment approve assignee=demo
M04 D --- setAssignee(anna)
M04 task update approve assignee=anna
M04 task assignment approve assignee=anna
M04 D --- setPriority(80) on the Task object read before setAssignee
M04 task update approve assignee=demo
M04 D saveTask failed: OptimisticLockingException: ENGINE-03005 Execution of 'UPDATE TaskEntity[...]' failed.
      Entity was updated by another transaction concurrently.
M04 D --- setPriority(80) on a freshly read Task
M04 task update approve assignee=anna
M04 D --- setVariableLocal on the task
M04 task update approve assignee=anna
M04 D --- complete with veto=true
M04 task complete approve assignee=anna
M04 D complete failed: ENGINE-03051 There was an exception while invoking the TaskListener.
      Message: 'Exception while invoking TaskListener: veto in complete listener'
M04 D task still there=true veto variable stored=false
M04 D --- complete
M04 task complete approve assignee=anna
M04 D --- delete via process cancel
M04 task create approve assignee=demo
M04 task assignment approve assignee=demo
M04 task delete approve assignee=demo
"""

IO_OUT = """
activity    input            visible inside            after the activity, in the process
inSub       -                inp=null                  viaSetVariable (overwritten later)
withIo      inp=${amount+1}  inp=6, local: inp, ...    inp gone, viaSetVariableLocal gone
withIoOut   inp=${amount+2}  inp=7                     result=70 (output ${inp*10})

process variables at the end: {amount=5, result=70, viaSetVariable=set in withIoOut}
"""

SCRIPT_JAVA = """
.scriptTask("js").scriptFormat("javascript").scriptText("execution.setVariable('x', 1)")

.scriptTask("calc").scriptFormat("groovy")
    .scriptText("def net = amount * 0.77\\nexecution.setVariable('net', net)\\nreturn net")
    .camundaResultVariable("ret")
.scriptTask("bad").scriptFormat("groovy")
    .scriptText("if (amount > 1000) throw new RuntimeException('too much: ' + amount)")
"""

SCRIPT_OUT = """
M04 E javascript: NullValueException: Can't find scripting engine for 'javascript': scriptEngine is null
   (after adding org.apache.groovy:groovy-jsr223 4.0.29)
M04 E groovy variables={amount=100, net=77, ret=77} types net=object
M04 E groovy throw: ScriptEvaluationException: Unable to evaluate script while executing activity 'bad'
      in the process definition with id 'm04groovy:1:...': java.lang.RuntimeException: too much: 5000
M04 E 200 groovy instances in 1622 ms

GET /variable-instance?variableName=net&deserializeValues=false
{"type":"Object","value":"77","valueInfo":{"objectTypeName":"java.math.BigDecimal",
 "serializationDataFormat":"application/json"}, ...}
"""

CONN_POM = """
<dependency>
  <groupId>org.camunda.bpm</groupId>
  <artifactId>camunda-engine-plugin-connect</artifactId>
</dependency>
<dependency>
  <groupId>org.camunda.connect</groupId>
  <artifactId>camunda-connect-http-client</artifactId>
  <version>7.24.0</version>
</dependency>
"""

CONN_XML = """
<camunda:connector>
  <camunda:connectorId>http-connector</camunda:connectorId>
  <camunda:inputOutput>
    <camunda:inputParameter name="url">http://localhost:9077/customers/${customerId}</camunda:inputParameter>
    <camunda:inputParameter name="method">GET</camunda:inputParameter>
    <camunda:outputParameter name="status">${statusCode}</camunda:outputParameter>
    <camunda:outputParameter name="body">${response}</camunda:outputParameter>
  </camunda:inputOutput>
</camunda:connector>
"""

CONN_OUT = """
M04 F customer 7   -> status=200 body={"id":7,"name":"ACME","vip":true}
M04 F customer 404 -> status=404 body={"error":"x"}
M04 F customer 500 -> status=500 body={"error":"x"}

stub log:
STUB /customers/7 200
STUB /customers/404 404
STUB /customers/500 500
"""

PL = [
# 1 Service task – cztery sposoby
f"""
<h3>Klasa czy bean: ile powstaje obiektów</h3>
<p>Różnica między <code>camunda:class</code> a <code>delegateExpression</code> to nie tylko styl zapisu. W laboratorium oba delegaty mają pole <code>calls</code>, zwiększane przy każdym wywołaniu, i wypisują swój identyfikator obiektu. Proces uruchomiłem trzy razy:</p>
{code("java", IMPL_JAVA)}
{code("text", IMPL_OUT)}
<p>Przy <code>camunda:class</code> silnik utworzył nowy obiekt przy każdym wykonaniu zadania, więc pole <code>calls</code> zawsze wynosi 1. Bean Springa jest jeden na całą aplikację, a jego licznik rośnie z każdą instancją procesu. W tym doświadczeniu to tylko licznik, ale tak samo zachowa się pole z numerem zamówienia albo lista wyników. Przy wielu wątkach job executora dwie instancje procesu nadpisują sobie nawzajem stan.</p>
<table><thead><tr><th>Sposób</th><th>Kto tworzy obiekt</th><th>Ile obiektów</th><th>Wstrzykiwanie zależności</th></tr></thead><tbody>
<tr><td><code>camunda:class</code></td><td>silnik, przez refleksję</td><td>nowy przy każdym wykonaniu</td><td>brak</td></tr>
<tr><td><code>delegateExpression</code></td><td>Spring</td><td>jeden (singleton)</td><td>pełne</td></tr>
<tr><td><code>expression</code></td><td>Spring</td><td>jeden, wywoływana dowolna metoda</td><td>pełne</td></tr>
</tbody></table>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Delegaty bez stanu</b></div><p>Bean używany jako delegat nie powinien mieć pól zmienianych w <code>execute</code>. Wszystko, co dotyczy jednej instancji, trzymaj w zmiennych lokalnych metody albo w zmiennych procesu.</p></aside>
""",
# 2 DelegateExecution
f"""
<h3>setVariable i setVariableLocal w praktyce</h3>
<p>Ten sam delegat <code>setter</code> wywołałem w trzech miejscach: wewnątrz podprocesu, w zadaniu z mapowaniem wejścia oraz w zadaniu z mapowaniem wejścia i wyjścia. Delegat zapisuje jedną zmienną przez <code>setVariable</code>, drugą przez <code>setVariableLocal</code> i wypisuje, co widzi:</p>
{code("java", SCOPE_JAVA)}
{code("text", SCOPE_OUT)}
<p>Z <code>DelegateExecution</code> mamy pod ręką identyfikator i nazwę bieżącej aktywności, business key oraz element modelu BPMN, z którego można odczytać dowolne atrybuty, także własne rozszerzenia. Ważniejsze jest jednak to, gdzie trafiły zmienne. <code>setVariable</code> szukał zmiennej w górę drzewa zakresów, nie znalazł jej i utworzył ją w instancji procesu; każde kolejne wywołanie nadpisało tę samą zmienną. <code>setVariableLocal</code> zapisał ją w najbliższym zakresie: w podprocesie albo w zakresie zadania z mapowaniem. Po zakończeniu tych zakresów zmienne lokalne zniknęły i w instancji procesu nie ma po nich śladu.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Zmienna lokalna jako notatka robocza</b></div><p><code>setVariableLocal</code> dobrze nadaje się do wartości potrzebnych tylko w jednym kroku. Wynik, który ma przetrwać krok, zapisuj przez <code>setVariable</code> albo przekaż jawnie mapowaniem wyjścia.</p></aside>
""",
# 3 Execution listeners
f"""
<h3>Kolejność zdarzeń i błąd w listenerze</h3>
<p>Proces z listenerami na każdym poziomie wypisuje nazwę zdarzenia i bieżącą aktywność:</p>
{code("xml", EL_XML)}
{code("text", EL_OUT)}
<p>Kolejność jest przewidywalna: start i end każdego elementu, a pomiędzy nimi <code>take</code> na przepływie. Dwie rzeczy mogą jednak zaskoczyć. Listener startu procesu widzi już jako bieżącą aktywność zdarzenie startowe <code>s</code>, a listener końca procesu zdarzenie końcowe <code>e</code>, więc logowanie po identyfikatorze aktywności myli zdarzenia procesu ze zdarzeniami elementów. Podobnie przy <code>take</code> wykonanie wciąż wskazuje zadanie <code>t1</code>; identyfikator przepływu trzeba czytać z <code>getCurrentTransitionId()</code>.</p>
<p>Drugi przebieg pokazuje, że listener jest częścią tej samej transakcji co aktywność. Wyjątek w listenerze końca <code>t1</code> wycofał cały start: instancji nie ma ani w runtime, ani w historii. Listener, który wywołuje zewnętrzny system, przenosi więc jego błędy do procesu tak samo jak delegat, ale jest niewidoczny na diagramie.</p>
""",
# 4 Task listeners
f"""
<h3>Zdarzenia zadania krok po kroku</h3>
<p>Zadanie <code>approve</code> z assignee <code>demo</code> ma listener na każde zdarzenie. Kolejne operacje wykonałem przez <code>TaskService</code>:</p>
{code("text", TL_OUT)}
<p>Kilka obserwacji z tego zapisu:</p>
<ol>
<li>Przy tworzeniu zadania z assignee w modelu zdarzenie <code>create</code> przychodzi przed <code>assignment</code>.</li>
<li>Zmiana assignee daje dwa zdarzenia, <code>update</code> i <code>assignment</code>, a zmiana priorytetu i zapis zmiennej lokalnej zadania tylko <code>update</code>.</li>
<li>Zapis obiektu <code>Task</code> odczytanego przed zmianą assignee skończył się <code>OptimisticLockingException</code>. Listener <code>update</code> zdążył zobaczyć starego assignee <code>demo</code>, ale zapis nie przeszedł. To typowy błąd w aplikacjach, które trzymają obiekt zadania dłużej niż jedno żądanie.</li>
<li>Wyjątek w listenerze <code>complete</code> zatrzymał ukończenie: zadanie zostało, a zmienna <code>veto</code> przekazana do <code>complete</code> nie zapisała się. To prosty sposób na walidację przed zakończeniem.</li>
<li>Anulowanie instancji daje <code>delete</code>, a nie <code>complete</code>.</li>
</ol>
""",
# 5 Input/Output mapping
f"""
<h3>Co przeżywa zadanie z mapowaniem</h3>
<p>Wyniki z lekcji o <code>DelegateExecution</code> zebrane w tabeli pokazują, jak mapowanie wejścia tworzy zakres:</p>
{code("text", IO_OUT)}
<p>Zmienna wejściowa <code>inp</code> istnieje tylko w zakresie zadania. Zmienna zapisana w delegacie przez <code>setVariable</code> mimo to trafiła do instancji procesu, bo nie istniała w zakresie zadania, więc mapowanie wejścia nie izoluje zadania od reszty procesu. Mapowanie wyjścia <code>result = ${{inp * 10}}</code> zostało policzone na końcu zadania, kiedy <code>inp</code> jeszcze istniało, i dało 70. Gdy chcesz, żeby zadanie zapisało w procesie tylko to, co wynika z mapowania wyjścia, delegat musi używać <code>setVariableLocal</code>.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Porównanie z Camundą 8</b></div><p>W Camundzie 8 zmienne zwrócone przez job workera przy zadaniu z mapowaniem wyjścia zostają w zakresie zadania. W C7 zapis przez <code>setVariable</code> idzie w górę. Przy migracji to jedna z różnic, które zmieniają wynik bez żadnego błędu.</p></aside>
""",
# 6 Skrypty
f"""
<h3>JavaScript nie działa bez silnika, Groovy zwraca BigDecimal</h3>
{code("java", SCRIPT_JAVA)}
{code("text", SCRIPT_OUT)}
<p>Na Javie 21 skrypt JavaScript nie ruszył: JDK nie ma już Nashorna, a starter nie dodaje GraalJS. Komunikat mówi wprost o braku silnika skryptów. Groovy zadziałał po dodaniu <code>groovy-jsr223</code>, ale z niespodzianką. Wyrażenie <code>amount * 0.77</code> daje w Groovy <code>BigDecimal</code>, a silnik nie ma dla niego typu prostego, więc zapisał go jako zmienną typu Object w formacie JSON. Taka zmienna nie nadaje się do zapytań <code>variableValueGreaterThan</code> i wymaga deserializacji przy odczycie. Wynik zwrócony z ostatniej linii skryptu trafił do <code>ret</code> dzięki <code>camunda:resultVariable</code>.</p>
<p>Wyjątek rzucony w skrypcie dociera do wywołującego jako <code>ScriptEvaluationException</code> z nazwą aktywności, więc zachowuje się jak wyjątek w delegacie. 200 instancji z dwoma zadaniami skryptowymi zajęło 1,6 s, czyli wyraźnie więcej niż proste starty z modułu 3, ale wciąż kilka milisekund na instancję.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Typy w skryptach</b></div><p>Jeśli wynik skryptu ma być liczbą, rzutuj go jawnie, na przykład <code>(amount * 0.77) as double</code>. Inaczej w bazie pojawiają się obiekty, których nikt się nie spodziewał.</p></aside>
""",
# 7 Connectory
f"""
<h3>Konektor HTTP nie traktuje 404 i 500 jako błędu</h3>
<p>Konektor wymaga dwóch zależności; starter Spring Boot rejestruje wtyczkę sam, gdy znajdzie ją na ścieżce klas:</p>
{code("xml", CONN_POM)}
{code("xml", CONN_XML)}
<p>Po drugiej stronie stał prosty serwer w Pythonie, który dla klienta 7 zwraca 200, a dla identyfikatorów 404 i 500 odpowiednie kody błędów:</p>
{code("text", CONN_OUT)}
<p>Wszystkie trzy instancje przeszły dalej do zadania użytkownika. Konektor HTTP nie zamienia kodów błędu na wyjątek ani incydent; po prostu zapisuje <code>statusCode</code> i treść. Jeśli błąd serwera ma zatrzymać proces, trzeba to zrobić samemu, na przykład bramką po zadaniu albo skryptem w mapowaniu wyjścia, który rzuca <code>BpmnError</code> albo wyjątek. W połączeniu z <code>asyncBefore</code> wyjątek da ponowienia i incydent.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Cichy błąd integracji</b></div><p>Proces z konektorem, który przez tygodnie „działał”, w rzeczywistości dostawał 500 od systemu płatności i szedł dalej z pustą odpowiedzią. Sprawdzanie <code>statusCode</code> zaraz po wywołaniu powinno być częścią każdego konektora.</p></aside>
""",
]

EN = [
# 1
f"""
<h3>Class or bean: how many objects are created</h3>
<p>The difference between <code>camunda:class</code> and <code>delegateExpression</code> is not just notation. In the lab both delegates have a field <code>calls</code>, incremented on every call, and print their object identity. I started the process three times:</p>
{code("java", IMPL_JAVA)}
{code("text", IMPL_OUT)}
<p>With <code>camunda:class</code> the engine created a new object for every task execution, so <code>calls</code> is always 1. The Spring bean is one for the whole application, and its counter grows with every process instance. Here it is only a counter, but a field holding an order number or a list of results behaves the same way. With several job executor threads, two process instances overwrite each other's state.</p>
<table><thead><tr><th>Way</th><th>Who creates the object</th><th>How many objects</th><th>Dependency injection</th></tr></thead><tbody>
<tr><td><code>camunda:class</code></td><td>the engine, by reflection</td><td>a new one per execution</td><td>none</td></tr>
<tr><td><code>delegateExpression</code></td><td>Spring</td><td>one (singleton)</td><td>full</td></tr>
<tr><td><code>expression</code></td><td>Spring</td><td>one, any method called</td><td>full</td></tr>
</tbody></table>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Stateless delegates</b></div><p>A bean used as a delegate should have no fields that change in <code>execute</code>. Keep everything that concerns one instance in local variables of the method or in process variables.</p></aside>
""",
# 2
f"""
<h3>setVariable and setVariableLocal in practice</h3>
<p>I called the same <code>setter</code> delegate in three places: inside a subprocess, in a task with an input mapping, and in a task with input and output mappings. The delegate writes one variable with <code>setVariable</code>, another with <code>setVariableLocal</code>, and prints what it sees:</p>
{code("java", SCOPE_JAVA)}
{code("text", SCOPE_OUT)}
<p>From <code>DelegateExecution</code> we have the id and name of the current activity, the business key, and the BPMN model element, from which any attribute can be read, including your own extensions. More important is where the variables went. <code>setVariable</code> searched up the scope tree, did not find the variable and created it in the process instance; each later call overwrote the same variable. <code>setVariableLocal</code> wrote it in the nearest scope: the subprocess or the scope of the task with the mapping. When those scopes ended, the local variables disappeared and left no trace in the process instance.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>A local variable as a scratch note</b></div><p><code>setVariableLocal</code> suits values needed in one step only. A result that must outlive the step goes through <code>setVariable</code> or explicitly through an output mapping.</p></aside>
""",
# 3
f"""
<h3>Order of events and an error in a listener</h3>
<p>A process with listeners at every level prints the event name and the current activity:</p>
{code("xml", EL_XML)}
{code("text", EL_OUT)}
<p>The order is predictable: start and end of each element, with <code>take</code> on the flow in between. Two things may surprise you, though. The process start listener already sees the start event <code>s</code> as the current activity, and the process end listener sees the end event <code>e</code>, so logging by activity id mixes up process events with element events. Likewise, during <code>take</code> the execution still points at task <code>t1</code>; the flow id must be read from <code>getCurrentTransitionId()</code>.</p>
<p>The second run shows that a listener is part of the same transaction as the activity. The exception in the end listener of <code>t1</code> rolled back the whole start: the instance exists neither in runtime nor in history. A listener that calls an external system brings its errors into the process just like a delegate does, but it is invisible on the diagram.</p>
""",
# 4
f"""
<h3>Task events step by step</h3>
<p>Task <code>approve</code> with assignee <code>demo</code> has a listener on every event. I performed the operations through <code>TaskService</code>:</p>
{code("text", TL_OUT)}
<p>A few observations from this log:</p>
<ol>
<li>When a task is created with an assignee in the model, the <code>create</code> event arrives before <code>assignment</code>.</li>
<li>Changing the assignee gives two events, <code>update</code> and <code>assignment</code>, while changing the priority or writing a task-local variable gives only <code>update</code>.</li>
<li>Saving a <code>Task</code> object read before the assignee change ended with <code>OptimisticLockingException</code>. The <code>update</code> listener managed to see the old assignee <code>demo</code>, but the write failed. This is a common bug in applications that keep a task object longer than one request.</li>
<li>An exception in the <code>complete</code> listener stopped the completion: the task remained, and the <code>veto</code> variable passed to <code>complete</code> was not stored. This is a simple way to validate before completion.</li>
<li>Cancelling the instance gives <code>delete</code>, not <code>complete</code>.</li>
</ol>
""",
# 5
f"""
<h3>What survives a task with mappings</h3>
<p>The results from the <code>DelegateExecution</code> lesson, collected in a table, show how an input mapping creates a scope:</p>
{code("text", IO_OUT)}
<p>The input variable <code>inp</code> exists only in the task scope. A variable written in the delegate with <code>setVariable</code> still reached the process instance, because it did not exist in the task scope, so an input mapping does not isolate the task from the rest of the process. The output mapping <code>result = ${{inp * 10}}</code> was evaluated at the end of the task, while <code>inp</code> still existed, and gave 70. If you want a task to write to the process only what its output mapping produces, the delegate must use <code>setVariableLocal</code>.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Tip</span><b>Compared with Camunda 8</b></div><p>In Camunda 8, variables returned by a job worker for a task with an output mapping stay in the task scope. In C7 a write with <code>setVariable</code> goes up. During migration this is one of the differences that change the result without any error.</p></aside>
""",
# 6
f"""
<h3>JavaScript does not run without an engine; Groovy returns BigDecimal</h3>
{code("java", SCRIPT_JAVA)}
{code("text", SCRIPT_OUT)}
<p>On Java 21 the JavaScript script did not start: the JDK no longer has Nashorn and the starter does not add GraalJS. The message says plainly that the script engine is missing. Groovy worked after adding <code>groovy-jsr223</code>, but with a surprise. The expression <code>amount * 0.77</code> gives a <code>BigDecimal</code> in Groovy, and the engine has no primitive type for it, so it stored it as an Object variable in JSON format. Such a variable is useless for <code>variableValueGreaterThan</code> queries and needs deserialization when read. The value returned from the last line of the script went to <code>ret</code> thanks to <code>camunda:resultVariable</code>.</p>
<p>An exception thrown in a script reaches the caller as <code>ScriptEvaluationException</code> with the activity name, so it behaves like an exception in a delegate. 200 instances with two script tasks took 1.6 s, clearly more than the plain starts in module 3, but still a few milliseconds per instance.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>Types in scripts</b></div><p>If a script result should be a number, cast it explicitly, for example <code>(amount * 0.77) as double</code>. Otherwise objects nobody expected appear in the database.</p></aside>
""",
# 7
f"""
<h3>The HTTP connector does not treat 404 and 500 as errors</h3>
<p>The connector needs two dependencies; the Spring Boot starter registers the plugin itself when it finds it on the classpath:</p>
{code("xml", CONN_POM)}
{code("xml", CONN_XML)}
<p>On the other side was a small Python server returning 200 for customer 7 and the matching error codes for ids 404 and 500:</p>
{code("text", CONN_OUT)}
<p>All three instances moved on to the user task. The HTTP connector does not turn error codes into an exception or an incident; it just stores <code>statusCode</code> and the body. If a server error should stop the process, you must do it yourself, for example with a gateway after the task or a script in the output mapping that throws a <code>BpmnError</code> or an exception. Combined with <code>asyncBefore</code>, an exception gives retries and an incident.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>A silent integration error</b></div><p>A process with a connector that had "worked" for weeks was in fact getting 500 from the payment system and moving on with an empty response. Checking <code>statusCode</code> right after the call should be part of every connector.</p></aside>
""",
]
