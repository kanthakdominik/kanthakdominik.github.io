M = dict(
n=25, t="Migracja z Camunda 7", short="Migracja z C7", track="Na koniec",
intro="Jak przenieść istniejące rozwiązanie z Camundy 7 na 8.10: ocena i wybór strategii, narzędzia (skill migracyjny, Diagram Converter, receptury OpenRewrite, Data Migrator), przepisanie kodu, przeniesienie działających instancji i historii oraz kolejność kroków w dniu przełączenia.",
lessons=[
("Dlaczego i kiedy", r"""
<p>Camunda 7 Community Edition nie dostaje już nowych wydań, a wersja Enterprise ma wydłużone, ale skończone wsparcie. Część firm przechodzi na forki (Operaton, CIB seven), ale jeśli zostajesz przy Camundzie, docelową platformą jest Camunda 8. Migracja nie jest aktualizacją wersji: zmienia się architektura, sposób integracji kodu i sposób przechowywania danych.</p>
<p>Zanim ktokolwiek dotknie kodu, warto odpowiedzieć na trzy pytania:</p>
<ol>
<li><strong>Jak bardzo kod jest spleciony z silnikiem?</strong> Delegaty Java, listenery i zapytania do API silnika w środku transakcji to najwięcej pracy. Zewnętrzne zadania (external tasks) przenoszą się najłatwiej, bo już działają jak job workery.</li>
<li><strong>Czy trzeba przenosić działające instancje?</strong> Procesy trwające minuty można „wygasić” w C7, a nowe uruchamiać w C8. Procesy trwające miesiące zwykle trzeba przenieść.</li>
<li><strong>Czy potrzebna jest historia w C8?</strong> Często wystarczy zostawić ją w archiwum C7 tylko do odczytu.</li>
</ol>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Wygaszanie to najprostsza migracja danych</b></div><p>Jeśli procesy kończą się w ciągu dni, uruchamiaj nowe instancje w C8 od ustalonej daty, a stare dokończ w C7. Odpada przenoszenie stanu, ryzyko jest najmniejsze, a koszt to tylko utrzymanie obu platform przez krótki czas.</p></aside>
"""),
("Narzędzia w 8.10", r"""
<p>Camunda dostarcza zestaw narzędzi, które pokrywają różne części migracji. Żadne nie robi wszystkiego, więc dobrze wiedzieć, co jest od czego.</p>
<table>
<thead><tr><th>Narzędzie</th><th>Co robi</th><th>Na co uważać</th></tr></thead>
<tbody>
<tr><td>Skill migracyjny dla agentów AI</td><td>prowadzi przez fazy: ocena, konwersja modeli, konwersja kodu, walidacja; potrafi też przenieść testy na CPT</td><td>przeniesienie testów wymaga docelowej wersji 8.9 lub nowszej, inaczej daje tylko raport</td></tr>
<tr><td>Diagram Converter</td><td>konwertuje BPMN, DMN i formularze C7, raportuje znaleziska jako REVIEW, WARNING albo TASK</td><td>znaleziska trzeba przejrzeć, konwersja nie naprawia logiki</td></tr>
<tr><td>Code Conversion Utilities</td><td>tabele odpowiedników, katalog wzorców i receptury OpenRewrite przepisujące kod klienta, delegatów i workerów</td><td>receptury są w repozytorium Enterprise i wciąż rozwijane</td></tr>
<tr><td>Data Migrator</td><td>przenosi działające instancje w stanach oczekiwania, opcjonalnie historię</td><td>ma wymagania wobec modeli i pomija niektóre przypadki</td></tr>
</tbody>
</table>
<p>Rozsądna kolejność to: najpierw Diagram Converter na wszystkich modelach, żeby zobaczyć skalę problemów, potem receptury na jednym module, żeby ocenić, ile kodu przepisze automat, a ile trzeba ręcznie. Skill migracyjny może te kroki prowadzić, ale wyniki i tak przegląda człowiek.</p>
"""),
("Modele i kod", r"""
<p>Większość elementów BPMN przenosi się bez zmian, ale atrybuty rozszerzeń Camundy 7 nie mają bezpośrednich odpowiedników. Najczęstsze zmiany w modelach:</p>
<table>
<thead><tr><th>Camunda 7</th><th>Camunda 8</th></tr></thead>
<tbody>
<tr><td><code>camunda:class</code>, <code>camunda:delegateExpression</code></td><td>typ zadania (<code>zeebe:taskDefinition</code>) obsługiwany przez job workera</td></tr>
<tr><td>wyrażenia JUEL <code>${amount &gt; 1000}</code></td><td>FEEL <code>=amount &gt; 1000</code></td></tr>
<tr><td>skrypty JavaScript lub Groovy w zadaniach</td><td>FEEL w zadaniu skryptowym albo job worker</td></tr>
<tr><td>execution listeners z klasami Java</td><td>execution listeners obsługiwane przez job workery</td></tr>
<tr><td>formularze osadzone HTML</td><td>Camunda Forms albo własna aplikacja na API v2</td></tr>
</tbody>
</table>
<p>W kodzie najwięcej zmian wymaga <code>JavaDelegate</code>. Delegat działał w transakcji silnika i mógł czytać i zmieniać wszystko przez <code>DelegateExecution</code>. Worker dostaje job z wybranymi zmiennymi i zwraca wynik:</p>
<pre><code class="language-java">// Camunda 7
public class ChargeCard implements JavaDelegate {
    public void execute(DelegateExecution ex) {
        String id = (String) ex.getVariable("paymentId");
        ex.setVariable("charged", payments.charge(id));
    }
}

// Camunda 8
@JobWorker(type = "charge-card")
public Map&lt;String, Object&gt; chargeCard(@Variable String paymentId) {
    return Map.of("charged", payments.charge(paymentId));
}
</code></pre>
<p>Zmiana wygląda niewinnie, ale niesie zmianę semantyki: nie ma już wspólnej transakcji z silnikiem, więc worker musi być idempotentny, a błędy techniczne zamieniają się w ponowienia i incydenty, nie w wycofanie transakcji.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Zamienione znaczenia kluczy</b></div><p>W C7 <code>processDefinitionKey</code> to identyfikator procesu z modelu, a <code>processDefinitionId</code> to techniczny identyfikator wersji. W C8 jest odwrotnie: <code>processDefinitionId</code> to identyfikator z modelu, a <code>processDefinitionKey</code> to liczbowy klucz wdrożonej wersji. Przy przepisywaniu zapytań i integracji to częsta pułapka.</p></aside>
"""),
("Przenoszenie działających instancji i historii", r"""
<p>Data Migrator przenosi instancje, które stoją w stanie oczekiwania (zadanie użytkownika, odbieranie wiadomości, timer i podobne). W C8 tworzy dla każdej instancję startującą od zdarzenia startowego bez wyzwalacza i od razu przesuwa ją do odpowiedniego miejsca. Stąd wymaganie wobec modelu: musi mieć zdarzenie startowe bez wyzwalacza, a na nim execution listener typu <code>migrator</code>, który rozpoznaje instancje migrowane i pomija dla nich logikę startu. Diagram Converter może ten listener dodać.</p>
<p>Migrator pomija instancje, których nie da się przenieść bezpiecznie, na przykład z aktywnym multi-instance albo gdy brakuje odpowiedniego elementu w modelu C8, i raportuje je, żeby można je było obsłużyć ręcznie. Nie przenosi modeli, kodu ani użytkowników. Terminy i priorytety zadań też trzeba przenieść osobno. Zmienne serializowane jako obiekty Java wymagają własnej konwersji, bo C8 przechowuje zmienne jako JSON.</p>
<p>Historia jest osobnym trybem migratora i ma węższy zakres: działa dla Self-Managed z magazynem drugorzędnym na bazie relacyjnej, przy zatrzymanym C7. Jej status dojrzałości sprawdź w dokumentacji swojej wersji przed planowaniem.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Zmienne jako obiekty Java</b></div><p>W C7 można było zapisać w zmiennej dowolny serializowalny obiekt Java. Po migracji takie dane są nieczytelne dla FEEL i dla workerów w innych językach. Dobrze zacząć porządki jeszcze w C7: zamienić obiekty na JSON i przetestować to przed migracją.</p></aside>
"""),
("Dzień przełączenia", r"""
<p>Gdy przenosisz działające instancje, kolejność kroków jest ważna, bo żadna instancja nie może jednocześnie żyć w obu systemach:</p>
<ol>
<li><strong>Zatrzymaj C7.</strong> Silnik nie może już przesuwać instancji, bo migrator czyta jego stan.</li>
<li><strong>Uruchom migrację instancji.</strong> Instancje w stanach oczekiwania trafiają do C8, a pominięte lądują w raporcie.</li>
<li><strong>Uruchom C8 z workerami.</strong> Instancje ruszają od miejsc, w których stały.</li>
<li><strong>Jeśli potrzeba, przenieś historię.</strong> Może działać, gdy C8 już pracuje.</li>
<li><strong>Usuń listenery <code>migrator</code> i wdroż modele ponownie.</strong> Nowe instancje startują już bez śladów migracji.</li>
<li><strong>Obsłuż pominięte instancje.</strong> Ręcznie albo przez dokończenie w C7 uruchomionym tylko do odczytu i obsługi tych przypadków.</li>
</ol>
<p>Przełączenie przećwicz na kopii danych produkcyjnych co najmniej raz, mierząc czas. To on wyznacza okno serwisowe, a niespodzianki z danymi (stare wersje procesów, dziwne zmienne) wychodzą tylko na prawdziwych danych.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Migracja falami</b></div><p>Zamiast przenosić wszystkie procesy naraz, zespół migrował po jednym obszarze biznesowym co kilka tygodni. Każda fala uczyła czegoś, co przyspieszało następną, a ryzyko w każdym oknie serwisowym było małe. Ceną było utrzymywanie obu platform przez pół roku.</p></aside>
"""),
],
quiz=[
("Który styl integracji z C7 przenosi się najłatwiej?", ["JavaDelegate", "External tasks", "Skrypty Groovy", "Formularze osadzone"], 1, "External tasks działają już podobnie do job workerów."),
("Co robi Diagram Converter?", ["Przenosi instancje", "Konwertuje BPMN, DMN i formularze i raportuje znaleziska", "Przepisuje kod Java", "Tworzy klaster"], 1, "Znaleziska mają poziomy REVIEW, WARNING i TASK."),
("Czego wymaga Data Migrator od modelu C8?", ["Zdarzenia startowego wiadomości", "Zdarzenia startowego bez wyzwalacza z listenerem migrator", "Braku zadań użytkownika", "Formularza startowego"], 1, "Listener pozwala pominąć logikę startu dla migrowanych instancji."),
("Co oznacza processDefinitionKey w C8?", ["Identyfikator z modelu", "Liczbowy klucz wdrożonej wersji", "Nazwę pliku", "Tenant"], 1, "Znaczenia kluczy są zamienione względem C7."),
("Jaka jest właściwa kolejność w dniu przełączenia?", ["Start C8, migracja, stop C7", "Stop C7, migracja instancji, start C8, historia, usunięcie listenerów", "Migracja historii, potem instancji", "Wszystko równolegle"], 1, "Instancja nie może żyć w obu systemach naraz."),
("Kiedy wygaszanie C7 jest dobrym wyborem?", ["Gdy procesy trwają miesiącami", "Gdy procesy kończą się szybko", "Nigdy", "Tylko w SaaS"], 1, "Krótkie procesy można dokończyć w C7, a nowe uruchamiać w C8."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm25_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
