M = dict(
n=5, t="Zmienne procesowe", short="Zmienne", track="Java Developer",
intro="Scope i propagacja, typy i Typed Value API, serializacja obiektów (Java/JSON/Spin), przechowywanie w bazie i pułapki wydajnościowe.",
lessons=[
("Scope i propagacja", r"""
<p>Zmienne żyją w <strong>scope'ach</strong> odpowiadających drzewu executions/aktywności: instancja procesu → podproces → aktywność z własnym scope (input/output, multi-instance, boundary events) → task (zmienne lokalne taska).</p>
<p>Reguły:</p>
<ul>
<li><strong>Odczyt</strong> <code>getVariable("x")</code> – szuka w bieżącym scope, potem w nadrzędnych aż do instancji procesu. Pierwszy trafiony wygrywa (lokalna zmienna przesłania globalną).</li>
<li><strong>Zapis</strong> <code>setVariable("x", v)</code> – jeśli <code>x</code> istnieje w którymś scope w górę hierarchii, nadpisuje go <strong>tam</strong>. Jeśli nie istnieje nigdzie – tworzy w najwyższym scope (zwykle instancja procesu). Wyjątek: aktywność z input/output mappingiem jest izolowana – nowe zmienne zostają lokalnie.</li>
<li><strong><code>setVariableLocal</code></strong> – zawsze w bieżącym scope.</li>
<li>Zmienne taska: <code>taskService.setVariableLocal(taskId, ...)</code> – tylko na tasku; <code>taskService.setVariable(taskId, ...)</code> – propaguje do execution taska i w górę jak wyżej. <code>taskService.complete(taskId, vars)</code> ustawia zmienne tak jak <code>setVariable</code> – zwykle na <strong>instancji procesu</strong>, a nie lokalnie na tasku. Jeśli coś ma zostać tylko na tasku, ustaw to wcześniej przez <code>setVariableLocal</code>.</li>
</ul>
<p>Przykład równoległości:</p>
<pre><code class="language-text">Process instance (orderId, amount)
 ├─ gałąź A (concurrent execution) ── setVariable(&quot;result&quot;, &quot;A&quot;)
 └─ gałąź B (concurrent execution) ── setVariable(&quot;result&quot;, &quot;B&quot;)
</code></pre>
<p>Obie gałęzie zapisują <code>result</code> do instancji procesu – „ostatni wygrywa”, a jeśli gałęzie są jobami w różnych transakcjach na tym samym wierszu zmiennej → <code>OptimisticLockingException</code>. Rozwiązanie: różne nazwy (<code>resultA</code>, <code>resultB</code>) albo <code>setVariableLocal</code> + agregacja po złączeniu.</p>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>Model scope'ów jest bardzo podobny (zmienne lokalne elementu, propagacja w górę). Różnica: dane zwrócone przez workera domyślnie lądują w scope procesu; obiekty to zawsze <strong>JSON</strong> (dokumenty), nie obiekty Java.</p></aside>
"""),
("Typy i Typed Value API", r"""
<p>Zmienne mają <strong>typ</strong> zapisany w bazie (<code>TYPE_</code> w <code>ACT_RU_VARIABLE</code>):</p>
<table>
<thead>
<tr>
<th>Typ</th>
<th>Java</th>
<th>Przechowywanie</th>
</tr>
</thead>
<tbody>
<tr>
<td><code>boolean</code>, <code>short</code>, <code>integer</code>, <code>long</code>, <code>double</code></td>
<td>prymitywy/wrappery</td>
<td><code>LONG_</code> / <code>DOUBLE_</code></td>
</tr>
<tr>
<td><code>string</code></td>
<td><code>String</code></td>
<td><code>TEXT_</code> (varchar ~4000)</td>
</tr>
<tr>
<td><code>date</code></td>
<td><code>java.util.Date</code></td>
<td><code>LONG_</code> (ms)</td>
</tr>
<tr>
<td><code>bytes</code></td>
<td><code>byte[]</code></td>
<td><code>ACT_GE_BYTEARRAY</code></td>
</tr>
<tr>
<td><code>null</code></td>
<td>null</td>
<td>–</td>
</tr>
<tr>
<td><code>file</code></td>
<td><code>FileValue</code> (nazwa, mime, encoding, bajty)</td>
<td><code>ACT_GE_BYTEARRAY</code></td>
</tr>
<tr>
<td><code>object</code></td>
<td>dowolny obiekt, serializowany (Java / JSON / XML)</td>
<td><code>ACT_GE_BYTEARRAY</code> + nazwa klasy w <code>TEXT2_</code></td>
</tr>
<tr>
<td><code>json</code>, <code>xml</code></td>
<td>Spin <code>JsonValue</code>/<code>XmlValue</code></td>
<td><code>ACT_GE_BYTEARRAY</code> lub <code>TEXT_</code></td>
</tr>
</tbody>
</table>
<p>Uwaga: <code>java.time.*</code> (LocalDate itp.) nie ma natywnego typu – zostanie potraktowane jako <code>object</code> i zserializowane. W praktyce przekazywało się daty jako <code>Date</code>, string ISO albo w obiekcie JSON.</p>
<p><strong>Typed Value API</strong> pozwala jawnie określić typ i format:</p>
<pre><code class="language-java">import static org.camunda.bpm.engine.variable.Variables.*;

VariableMap vars = createVariables()
    .putValue(&quot;amount&quot;, 1500L)                                  // typ wywnioskowany
    .putValueTyped(&quot;note&quot;, stringValue(&quot;pilne&quot;))
    .putValueTyped(&quot;order&quot;, objectValue(order)
         .serializationDataFormat(SerializationDataFormats.JSON).create())
    .putValueTyped(&quot;invoice&quot;, fileValue(&quot;faktura.pdf&quot;)
         .file(bytes).mimeType(&quot;application/pdf&quot;).create())
    .putValueTyped(&quot;tmp&quot;, stringValue(&quot;x&quot;, true));              // transient!

// odczyt typowany
ObjectValue ov = runtimeService.getVariableTyped(piId, &quot;order&quot;, false); // false = nie deserializuj
String json = ov.getValueSerialized();
String clazz = ov.getObjectTypeName();
</code></pre>
<p><strong>Zmienne transient</strong> (<code>isTransient=true</code>) istnieją tylko w bieżącej transakcji (do najbliższego wait state) i <strong>nie są zapisywane</strong> w bazie ani historii. Idealne na duże, tymczasowe dane przekazywane między krokami tej samej transakcji (np. odpowiedź API potrzebna tylko w bramce zaraz za taskiem).</p>
"""),
("Serializacja obiektów: Java, JSON, Spin", r"""
<p>Gdy zapisujesz zwykły obiekt (<code>setVariable("order", orderPojo)</code>), silnik musi go zserializować. Format określa <code>defaultSerializationFormat</code>:</p>
<ul>
<li><strong><code>application/x-java-serialized-object</code></strong> – serializacja Java. Ze względów bezpieczeństwa (deserializacja dowolnych klas = RCE) <strong>od 7.9 domyślnie wyłączona</strong> (<code>javaSerializationFormatEnabled=false</code>). Wciąż spotykana w starych systemach.</li>
<li><strong><code>application/json</code></strong> – przez <strong>Camunda Spin</strong> (<code>camunda-spin-dataformat-json-jackson</code> + <code>camunda-engine-plugin-spin</code>). W Spring Boot starter z pluginem Spin ustawia się <code>camunda.bpm.default-serialization-format: application/json</code>.</li>
<li><strong><code>application/xml</code></strong> – Spin XML (JAXB/DOM).</li>
</ul>
<p>Spin to też API do pracy z JSON/XML w wyrażeniach i skryptach:</p>
<pre><code class="language-text">${S(customerJson).prop(&quot;address&quot;).prop(&quot;city&quot;).stringValue()}
${XML(invoiceXml).xPath(&quot;/invoice/total&quot;).element().textContent()}
</code></pre>
<p><strong>Pułapki serializacji obiektów</strong> – częste źródło problemów produkcyjnych:</p>
<ol>
<li><strong>Zmiana klasy</strong> (rename pakietu, usunięte pole, zmiana typu) → stare instancje nie deserializują się: <code>ClassNotFoundException</code> / Jackson <code>UnrecognizedPropertyException</code> przy <code>getVariable</code>. Instancje „wiszą” miesiącami, więc klasy muszą być kompatybilne wstecz.</li>
<li><strong>Classloader w shared engine</strong> – silnik nie widzi klas aplikacji poza kontekstem process application (deserializacja w Cockpicie pokazuje tylko JSON).</li>
<li><strong>Rozmiar</strong> – duży obiekt jest serializowany przy każdym zapisie, a przy <code>historyLevel=full</code> każda zmiana trafia dodatkowo do <code>ACT_HI_DETAIL</code>.</li>
<li><strong>Niejawne aktualizacje</strong> – jeśli zmodyfikujesz obiekt pobrany przez <code>getVariable</code> (bez <code>setVariable</code>), silnik na końcu komendy porównuje serializację i sam zapisze zmianę. Wygodne, ale kosztowne i zaskakujące.</li>
<li><strong>Jackson i typy</strong> – kolekcje generyczne (<code>List&lt;Item&gt;</code>) przy odczycie bez informacji o typie dają <code>List&lt;LinkedHashMap&gt;</code>; Spin zapisuje typ w <code>objectTypeName</code> (np. <code>java.util.ArrayList&lt;com.acme.Item&gt;</code>).</li>
</ol>
<p>Dobra praktyka, którą powtarza się w każdym poważnym projekcie: <strong>w procesie trzymaj tylko to, czego proces potrzebuje do sterowania</strong> (ID, statusy, flagi, kwoty do bramek). Dane biznesowe – w bazie domenowej, w procesie referencja (<code>orderId</code>).</p>
<aside class="call c8"><div class="call-h"><span class="tag">W Camunda 8</span><b>W Camunda 8</b></div><p>Wszystkie zmienne to JSON (MessagePack w środku). Brak serializacji Java, brak problemu classloaderów, ale też brak typów Java po stronie silnika – mapowanie na POJO robi worker (Jackson). Limit rozmiaru wiadomości/rekordu (domyślnie ok. 4 MB na całą komendę) wymusza trzymanie dużych danych poza procesem – dla plików są <strong>dokumenty</strong> (Document handling).</p></aside>
"""),
("Przechowywanie, historia i wydajność", r"""
<p>Gdzie lądują zmienne:</p>
<ul>
<li><strong>Runtime:</strong> <code>ACT_RU_VARIABLE</code> (wiersz na zmienną na scope), wartości binarne/obiekty w <code>ACT_GE_BYTEARRAY</code> (<code>BYTEARRAY_ID_</code>). Usuwane, gdy scope się kończy.</li>
<li><strong>Historia:</strong> <code>ACT_HI_VARINST</code> – ostatnia wartość każdej zmiennej (od <code>historyLevel=audit</code>), <code>ACT_HI_DETAIL</code> – <strong>każda zmiana</strong> (tylko przy <code>full</code>).</li>
</ul>
<p>Ograniczenia i zjawiska:</p>
<ul>
<li><code>string</code> ma limit długości kolumny (ok. <strong>4000 znaków</strong>, zależnie od bazy i kodowania – w Oracle przy wielobajtowych znakach mniej). Dłuższy tekst → <code>ProcessEngineException</code> przy zapisie. Rozwiązanie: <code>objectValue</code>/<code>json</code>/<code>bytes</code>.</li>
<li>Każda zmienna obiektowa = dodatkowy wiersz w <code>ACT_GE_BYTEARRAY</code> w runtime <strong>i</strong> historii. <code>ACT_GE_BYTEARRAY</code> bywa największą tabelą w bazie.</li>
<li>Odczyt <code>getVariables()</code> (wszystkich naraz) w delegacie potrafi zdeserializować wszystkie obiekty instancji – lepiej czytać pojedyncze zmienne lub <code>getVariables(names)</code>.</li>
<li>Zapytania po wartościach zmiennych (<code>processVariableValueEquals</code>) działają tylko na typach prostych i stringach mieszczących się w <code>TEXT_</code>.</li>
<li>Fetching zmiennych do external tasków: zawsze ogranicz <code>variables(...)</code> – domyślnie worker pobiera <strong>wszystkie</strong> zmienne instancji.</li>
</ul>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Z życia</b></div><p>„Tasklist i Cockpit chodzą wolno, a baza ma 300 GB” – typowa diagnoza: obiekty JSON po kilkaset KB w zmiennych procesu, <code>historyLevel=full</code> (każda aktualizacja w <code>ACT_HI_DETAIL</code>), brak <code>historyTimeToLive</code>. Naprawa: zmienne → referencje, poziom historii <code>audit</code> lub własny <code>HistoryEventHandler</code>, TTL + history cleanup, a dla istniejących danych – batch <em>set removal time</em>.</p></aside>
"""),
],
quiz=[
("Dwie równoległe gałęzie (async) wykonują setVariable(\"status\", ...) na zmiennej istniejącej w instancji procesu. Jaki jest typowy skutek?", ["Zmienna zostanie zamieniona na listę", "Konflikt aktualizacji tego samego wiersza → OptimisticLockingException w jednej z transakcji (job zostanie ponowiony)", "Obie wartości zostaną zachowane jako zmienne lokalne", "Deadlock w bazie"], 1, "Obie transakcje aktualizują ten sam wiersz w ACT_RU_VARIABLE (REV_). Jedna przegrywa. Używaj różnych nazw lub zmiennych lokalnych i agregacji."),
("Do czego służą zmienne transient?", ["Do danych potrzebnych tylko w bieżącej transakcji – nie są zapisywane w bazie ani historii", "Do zmiennych szyfrowanych", "Do zmiennych współdzielonych między instancjami", "Do zmiennych o krótkim TTL w historii"], 0, "Transient variables żyją do końca transakcji (do najbliższego wait state). Dobre na duże, tymczasowe dane."),
("Dlaczego serializacja Java jest domyślnie wyłączona od 7.9?", ["Bo jest wolniejsza od JSON", "Ze względów bezpieczeństwa – deserializacja dowolnych klas może prowadzić do wykonania kodu", "Bo nie działa z PostgreSQL", "Bo Spin jej nie obsługuje"], 1, "Java deserialization gadget chains to znana klasa podatności. Domyślnym bezpiecznym wyborem jest JSON przez Spin."),
("Po refaktoringu przeniesiono klasę Order do innego pakietu. Co się stanie z działającymi instancjami, które mają zmienną order zapisaną jako obiekt JSON?", ["Nic – JSON nie zawiera nazwy klasy", "Odczyt zmiennej się nie powiedzie, bo zapisana nazwa typu (objectTypeName) wskazuje na nieistniejącą klasę", "Silnik automatycznie zaktualizuje nazwę klasy", "Instancje zostaną zmigrowane"], 1, "Spin zapisuje pełną nazwę typu. Deserializacja wymaga klasy o tej nazwie. Rozwiązania: zgodność wsteczna, migracja danych, trzymanie w procesie tylko referencji."),
("Gdzie przy historyLevel=full trafia każda kolejna zmiana wartości zmiennej?", ["ACT_RU_VARIABLE", "ACT_HI_VARINST", "ACT_HI_DETAIL", "ACT_GE_PROPERTY"], 2, "ACT_HI_VARINST trzyma bieżący/ostatni stan zmiennej (od audit), a ACT_HI_DETAIL – każdą aktualizację (full). To częsta przyczyna rozrostu bazy."),
],
mins=[5, 5, 5, 4],
qmin=3,
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm05_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
M['mins'] = [n + _X['extra'](_X['PL'][i]) for i, n in enumerate(M['mins'])]
