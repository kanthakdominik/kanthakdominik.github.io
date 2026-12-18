import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


C7_SETUP = """
Camunda 7.24.0 (Spring Boot 3.5, PostgreSQL), process "invoice":
  start -> prepare (delegateExpression ${prepareInvoice}) -> gateway ${needsApproval}
        -> approve (user task: assignee ${approver}, group accounting, due ${due}, priority 80, embedded form)
        -> waitPayment (receive task, message PaymentReceived, correlated by business key)
        -> cool (timer PT1H) -> review (parallel multi-instance user task over ${reviewers})
        -> archive (Groovy script) -> end

INV-A: ['approve']        INV-B: ['waitPayment']     INV-C: ['review#multiInstanceBody', 'review', 'review']
INV-D: ['cool']           INV-E: ['approve'] + variable customer as a serialized Java object
"""

CONV_CMD = """
$ java -Dfile.encoding=UTF-8 -jar camunda-7-to-8-diagram-converter-cli-8.10.3.jar local \\
      --add-data-migration-execution-listener --csv --md --platform-version=8.10 invoice.bpmn
Created converted-c8-invoice.bpmn
Created analysis-results.csv
Created analysis-results.md
"""

CONV_OUT = """
TASK    msgPaid    Please define a correlation key if the message is used in a message catch event.
TASK    approve    Embedded Task Form 'embedded:app:forms/approve.html' is custom HTML/JavaScript that
                   Camunda 8 cannot render. The reference was copied verbatim and is a placeholder.
TASK    review     Collecting results in a multi instance is now natively possible with Zeebe. Please review.
REVIEW  prepare    Delegate class or expression '${prepareInvoice}' has been transformed to job type 'prepareInvoice'.
REVIEW  fYes       Please review transformed expression: '${needsApproval}' -> '=needsApproval'.
REVIEW  archive    Script tasks are implemented like service tasks with job type 'script'. Please review.
INFO    invoice    Unused attribute 'historyTimeToLive' on 'process' is removed.
INFO    start      Added execution listener 'migrator' to blank start event.
summary: 3 TASK, 9 REVIEW, 3 INFO
"""

CONV_XML = """
<bpmn:userTask id="approve" name="Approve invoice">
  <bpmn:extensionElements>
    <zeebe:userTask/>
    <zeebe:assignmentDefinition assignee="=approver" candidateGroups="accounting"/>
    <zeebe:taskSchedule dueDate="=due"/>
    <zeebe:priorityDefinition priority="80"/>
    <zeebe:formDefinition externalReference="embedded:app:forms/approve.html"/>
  </bpmn:extensionElements>
</bpmn:userTask>
"""

DEPLOY_OUT = """
POST /v2/deployments converted-c8-invoice.bpmn                                          [400]
'converted-c8-invoice.bpmn': - Element: msgPaid
    - ERROR: Must have exactly one zeebe:subscription extension element

after adding <zeebe:subscription correlationKey="=invoiceNo"/>                         [200]
"""

RECIPE_OUT = """
mvn org.openrewrite.maven:rewrite-maven-plugin:6.46.1:run \\
    -Drewrite.recipeArtifactCoordinates=io.camunda:camunda-7-to-8-code-conversion-recipes:8.10.3 \\
    -Drewrite.activeRecipes=io.camunda.migration.code.recipes.AllDelegateRecipes
[ERROR] Failed to collect dependencies at io.camunda:camunda-7-to-8-code-conversion-recipes:jar:8.10.3
        -> org.camunda.bpm:camunda-engine-plugin-spin:jar:7.24.11-ee
"""

MIG_CFG = """
camunda:
  client:
    mode: self-managed
    grpc-address: http://localhost:26500
    rest-address: http://localhost:8080
  migrator:
    auto-ddl: true
    c7:
      data-source:
        jdbc-url: jdbc:postgresql://localhost:5433/c7
        username: postgres
        password: pg
        driver-class-name: org.postgresql.Driver     # driver jar goes into configuration/userlib
"""

MIG_RUN1 = """
$ ./start.sh --runtime
Skipping process instance with C7 ID [3fdf79e1-...]: Error while deserializing JSON into Map type.
Skipping process instance with C7 ID [3fefa698-...]: Error while deserializing JSON into Map type.
Skipping process instance with C7 ID [3ff3502d-...]: Found multi-instance loop characteristics for
         flow node with id [review] in C7 process instance.
Skipping process instance with C7 ID [3ff63672-...]: Error while deserializing JSON into Map type.
Skipping process instance with C7 ID [3ffa0617-...]: Error while deserializing JSON into Map type.

with DEBUG logging:  SpinJsonVariableTransformer failed for variable with name 'reviewers'
"""

MIG_RUN2 = """
reviewers ["anna","olek"]  (type Json)            -> still "Error while deserializing JSON into Map type"
reviewers {"names":["anna","olek"]}, model: inputCollection="=reviewers.names"

$ ./start.sh --runtime --retry-skipped
Skipping ... [3ff3502d-...]: Found multi-instance loop characteristics for flow node with id [review]
Skipping ... [3ffa0617-...]: Objects serialized as 'application/x-java-serialized-object' are unsupported in C8.

$ ./start.sh --runtime --list-migrated
Camunda7-Id                            Camunda8-Key
3fdf79e1-fa94-11f1-b4f2-ea89b4ac6422   2251799813785167
3fefa698-fa94-11f1-b4f2-ea89b4ac6422   2251799813785177
3ff63672-fa94-11f1-b4f2-ea89b4ac6422   2251799813785187
"""

AFTER_OUT = """
2251799813785167 ACTIVE  businessId INV-A   [('start', 'TERMINATED'), ('approve', 'ACTIVE')]
   incident approve EXTRACT_VALUE_ERROR Invalid date-time format '2026-12-19T03:36:45.784+0000'
   for expression 'due'.
2251799813785177 ACTIVE  businessId INV-B   [('start', 'TERMINATED'), ('waitPayment', 'ACTIVE')]
   incident waitPayment EXTRACT_VALUE_ERROR Failed to extract the correlation key for 'invoiceNo':
   The value must be either a string or a number, but was 'NULL'.
2251799813785187 ACTIVE  businessId INV-D   [('start', 'TERMINATED'), ('cool', 'ACTIVE')]
   timer due 04:40:16 in C8   (in C7 the same timer was due at 04:36:46)

variables of INV-A: amount 5000, approver "demo", due "2026-12-19T03:36:45.784+0000",
                    needsApproval true, reviewers {"names":[...]}, legacyId "3fdf79e1-..."
"""

FIX_OUT = """
PUT /v2/element-instances/{A}/variables {"due":"2026-12-19T03:36:45.784+00:00"}, resolve   204
   task approve  assignee demo, ['accounting'], due 2026-12-19T03:36:45.784Z, priority 80
PUT /v2/element-instances/{B}/variables {"invoiceNo":"INV-B"}, resolve                   204
POST /v2/messages/correlation {"name":"PaymentReceived","correlationKey":"INV-B"}       200
   [('waitPayment', 'COMPLETED'), ('cool', 'ACTIVE')]
"""

LEFT_OUT = """
C7 database after the migration:
  select count(*) from act_ru_execution where parent_id_ is null   -> 5   (all still active)
  select process_instance_id_, duedate_ from act_ru_job            -> the timer of INV-D is still there
  new table in the C7 database: migration_mapping

new instance in C8 while the model still has the migrator listener:
  [('start', 'ACTIVE')]   job migrator EXECUTION_LISTENER CREATED END
"""

PL = [
# 1
f"""
<h3>Laboratorium: prawdziwa aplikacja C7 do przeniesienia</h3>
<p>Żeby sprawdzić narzędzia na żywo, zbudowałem małą aplikację na Camundzie 7.24.0 z Spring Boot i PostgreSQL, w stylu, jaki spotyka się w projektach: delegat Spring, zadanie użytkownika z formularzem osadzonym, korelacja wiadomości po kluczu biznesowym, timer, multi-instance i skrypt Groovy. Pięć instancji zatrzymało się w różnych miejscach:</p>
{code("text", C7_SETUP)}
<p>Na tym zestawie w kolejnych lekcjach widać, co narzędzia robią same, co zgłaszają do przejrzenia, a co wychodzi dopiero w czasie wykonania. Ocena z lekcji okazała się trafna w praktyce: kłopotów nie sprawił delegat, tylko dane w zmiennych, formularz i założenia ukryte w modelu, takie jak korelacja po kluczu biznesowym.</p>
""",
# 2
f"""
<h3>Diagram Converter na prawdziwym modelu</h3>
<p>Konwerter jest dostępny jako plik JAR w Maven Central i działa lokalnie, bez wysyłania modeli gdziekolwiek:</p>
{code("bash", CONV_CMD)}
{code("text", CONV_OUT)}
<p>Wyrażenia i atrybuty zadania użytkownika przeszły dobrze, włącznie z grupą, terminem i priorytetem:</p>
{code("xml", CONV_XML)}
<p>Zgłoszenie TASK przy wiadomości nie jest formalnością. Bez klucza korelacji model nie daje się wdrożyć:</p>
{code("text", DEPLOY_OUT)}
<p>Klucz musiałem wymyślić sam, bo C7 korelował po kluczu biznesowym, który w modelu nie występuje. To decyzja projektowa, której konwerter nie podejmie, i jak pokaże lekcja czwarta, ma skutki dla przenoszonych instancji.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Receptury kodu wymagają repozytorium Enterprise</b></div><p>Receptury OpenRewrite są w Maven Central, ale zależą od artefaktów Camundy 7 w wersji Enterprise:</p>{code("text", RECIPE_OUT)}<p>Bez dostępu do repozytorium Enterprise przepisywanie kodu zostaje ręczne, z tabelami odpowiedników i katalogiem wzorców jako ściągą.</p></aside>
""",
# 3
"",
# 4
f"""
<h3>Data Migrator: pierwsze uruchomienie</h3>
<p>Migrator to osobna aplikacja, pobierana jako archiwum z wydań na GitHubie. Konfiguracja wskazuje bazę C7 i klaster C8:</p>
{code("yaml", MIG_CFG)}
<p>Model C8 był wdrożony, C7 zatrzymany. Pierwsze uruchomienie nie przeniosło niczego:</p>
{code("text", MIG_RUN1)}
<p>Multi-instance zostało pominięte zgodnie z dokumentacją. Pozostałe cztery instancje zatrzymała zmienna <code>reviewers</code>, lista zapisana przez Spin jako JSON. Migrator w wersji 8.10.3 przenosi zmienne JSON tylko wtedy, gdy są obiektami, a lista na najwyższym poziomie kończy się błędem. Zmiana typu na <code>Json</code> nic nie dała. Pomogło dopiero opakowanie listy w obiekt i dopasowanie modelu C8:</p>
{code("text", MIG_RUN2)}
<p>Porządki zrobiłem przez REST API Camundy 7, przy chwilowo uruchomionej aplikacji, a migrację powtórzyłem opcją <code>--retry-skipped</code>, która bierze tylko instancje pominięte wcześniej. Obiekt Javy w zmiennej został odrzucony z jasnym komunikatem.</p>
<h3>Co zastałem w C8</h3>
{code("text", AFTER_OUT)}
<table>
<thead><tr><th>Znalezisko</th><th>Skutek</th><th>Co z tym zrobić</th></tr></thead>
<tbody>
<tr><td>data z C7 przeszła jako tekst bez dwukropka w strefie</td><td>incydent przy terminie zadania</td><td>zamienić daty na ISO 8601 z <code>+00:00</code> przed migracją albo poprawić wyrażenie w modelu</td></tr>
<tr><td>nowy klucz korelacji nie istnieje w danych</td><td>incydent przy oczekiwaniu na wiadomość</td><td>dopisać zmienną z kluczem przed migracją</td></tr>
<tr><td>timer startuje od nowa</td><td>godzinny timer odpali o godzinę od migracji, trzydziestodniowy o trzydzieści dni</td><td>dla długich timerów liczyć termin ze zmiennej, nie z czasu trwania</td></tr>
<tr><td>klucz biznesowy</td><td>trafił do pola <code>businessId</code>, a identyfikator C7 do zmiennej <code>legacyId</code></td><td>wykorzystać do powiązania z innymi systemami</td></tr>
</tbody>
</table>
<p>Oba incydenty dało się naprawić bez powtarzania migracji:</p>
{code("text", FIX_OUT)}
""",
# 5
f"""
<h3>Co zostaje po migracji</h3>
<p>Dwie rzeczy z listy kroków sprawdziłem bezpośrednio:</p>
{code("text", LEFT_OUT)}
<p>Migrator nie kończy instancji w C7. Wszystkie pięć, także te już przeniesione, dalej jest w bazie C7 jako aktywne, razem z timerem. Gdyby ktoś uruchomił starą aplikację z działającym wykonawcą jobów, timer odpaliłby w obu systemach. Stąd pierwszy krok listy: zatrzymać C7 i nie uruchamiać go ponownie z wykonawcą jobów, nawet do obsługi pominiętych przypadków.</p>
<p>Krok piąty też ma uzasadnienie widoczne gołym okiem. Dopóki model ma listener <code>migrator</code>, każda nowa instancja zatrzymuje się na zdarzeniu startowym, bo czeka na job, którego nikt poza migratorem nie obsługuje. Dlatego zaraz po migracji trzeba wdrożyć model bez listenera.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Próba generalna na kopii danych</b></div><p>W moim laboratorium z pięciu instancji za pierwszym razem nie przeszła żadna, a po porządkach trzy. Na prawdziwych danych proporcje bywają podobne. Pierwsze uruchomienie migratora na kopii produkcji jest więc przede wszystkim inwentaryzacją danych do sprzątnięcia, a nie migracją.</p></aside>
""",
]

EN = [
# 1
f"""
<h3>A lab: a real C7 application to move</h3>
<p>To check the tools live, I built a small Camunda 7.24.0 application with Spring Boot and PostgreSQL, in the style you meet in projects: a Spring delegate, a user task with an embedded form, message correlation by business key, a timer, a multi-instance and a Groovy script. Five instances stopped in different places:</p>
{code("text", C7_SETUP)}
<p>On this set the following lessons show what the tools do by themselves, what they flag for review, and what only surfaces at runtime. The lesson's assessment held up in practice: the trouble came not from the delegate but from the data in variables, the form, and assumptions hidden in the model, such as correlation by business key.</p>
""",
# 2
f"""
<h3>Diagram Converter on a real model</h3>
<p>The converter is available as a JAR in Maven Central and runs locally, without sending models anywhere:</p>
{code("bash", CONV_CMD)}
{code("text", CONV_OUT)}
<p>Expressions and user-task attributes came through well, including the group, due date and priority:</p>
{code("xml", CONV_XML)}
<p>The TASK finding on the message is not a formality. Without a correlation key the model cannot be deployed:</p>
{code("text", DEPLOY_OUT)}
<p>I had to invent the key myself, because C7 correlated by business key, which does not appear in the model. That is a design decision the converter will not make, and as lesson four shows, it has consequences for migrated instances.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Watch out</span><b>The code recipes need the Enterprise repository</b></div><p>The OpenRewrite recipes are in Maven Central, but they depend on Enterprise Camunda 7 artifacts:</p>{code("text", RECIPE_OUT)}<p>Without access to the Enterprise repository, rewriting code stays manual, with the mapping tables and the pattern catalogue as a cheat sheet.</p></aside>
""",
# 3
"",
# 4
f"""
<h3>Data Migrator: the first run</h3>
<p>The migrator is a separate application, downloaded as an archive from the GitHub releases. The configuration points to the C7 database and the C8 cluster:</p>
{code("yaml", MIG_CFG)}
<p>The C8 model was deployed and C7 stopped. The first run moved nothing:</p>
{code("text", MIG_RUN1)}
<p>The multi-instance was skipped, as documented. The other four instances were stopped by the <code>reviewers</code> variable, a list stored by Spin as JSON. Migrator 8.10.3 moves JSON variables only when they are objects; a top-level list ends in an error. Changing the type to <code>Json</code> did nothing. Only wrapping the list in an object and adjusting the C8 model helped:</p>
{code("text", MIG_RUN2)}
<p>I did the clean-up through the Camunda 7 REST API with the application briefly running, and repeated the migration with <code>--retry-skipped</code>, which takes only previously skipped instances. The Java object in a variable was rejected with a clear message.</p>
<h3>What I found in C8</h3>
{code("text", AFTER_OUT)}
<table>
<thead><tr><th>Finding</th><th>Effect</th><th>What to do about it</th></tr></thead>
<tbody>
<tr><td>the C7 date came over as text without a colon in the offset</td><td>an incident on the task due date</td><td>convert dates to ISO 8601 with <code>+00:00</code> before migrating, or fix the expression in the model</td></tr>
<tr><td>the new correlation key does not exist in the data</td><td>an incident while waiting for the message</td><td>add a variable with the key before migrating</td></tr>
<tr><td>the timer starts again</td><td>a one-hour timer fires one hour after the migration, a thirty-day one after thirty days</td><td>for long timers compute the deadline from a variable, not from a duration</td></tr>
<tr><td>business key</td><td>went into the <code>businessId</code> field, and the C7 ID into the <code>legacyId</code> variable</td><td>use them to link to other systems</td></tr>
</tbody>
</table>
<p>Both incidents could be fixed without repeating the migration:</p>
{code("text", FIX_OUT)}
""",
# 5
f"""
<h3>What is left after the migration</h3>
<p>I checked two items of the step list directly:</p>
{code("text", LEFT_OUT)}
<p>The migrator does not end instances in C7. All five, including the ones already moved, are still active in the C7 database, together with the timer. If someone started the old application with a running job executor, the timer would fire in both systems. Hence the first step on the list: stop C7 and do not start it again with a job executor, not even to deal with skipped cases.</p>
<p>Step five also has a reason you can see with the naked eye. As long as the model carries the <code>migrator</code> listener, every new instance stops at the start event, because it waits for a job that nobody but the migrator handles. So deploy the model without the listener right after the migration.</p>
<aside class="call prod"><div class="call-h"><span class="tag">From a real project</span><b>A dress rehearsal on a copy of the data</b></div><p>In my lab none of the five instances went through on the first attempt, and three did after the clean-up. On real data the proportions are often similar. The first migrator run on a copy of production is therefore above all an inventory of data to clean up, not a migration.</p></aside>
""",
]
