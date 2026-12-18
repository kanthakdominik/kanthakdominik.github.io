M = dict(
n=16, t="Własny konektor i element templates", short="Własne konektory", track="Ludzie, decyzje i integracje",
intro="Jak zespół platformowy ujednolica integracje: szablony elementów w JSON, ich wersjonowanie i dystrybucja, własny konektor wychodzący z Connector SDK oraz szablony generowane z OpenAPI.",
lessons=[
("Element templates", r"""
<p><strong>Element template</strong> to plik JSON, który mówi modelerowi, jak skonfigurować element BPMN: jaki typ joba ustawić, jakie pola pokazać, które są wymagane i które wartości ukryć. Zastosowany do zadania zastępuje ogólny panel właściwości małym formularzem zaprojektowanym do jednego celu.</p>
<pre><code class="language-json">{
  "$schema": "https://unpkg.com/@camunda/zeebe-element-templates-json-schema/resources/schema.json",
  "name": "Obciąż kartę",
  "id": "com.example.payments.charge-card",
  "version": 1,
  "appliesTo": ["bpmn:Task"],
  "elementType": { "value": "bpmn:ServiceTask" },
  "properties": [
    { "type": "Hidden", "value": "charge-card",
      "binding": { "type": "zeebe:taskDefinition", "property": "type" } },
    { "label": "Numer zamówienia", "type": "String", "feel": "optional",
      "constraints": { "notEmpty": true },
      "binding": { "type": "zeebe:input", "name": "orderId" } }
  ]
}
</code></pre>
<p>Osoba modelująca widzi krok „Obciąż kartę” z jednym polem. Nie musi znać typu joba ani nazw zmiennych, a pomyłka w typie joba jest niemożliwa, bo jest ukryty w szablonie.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Szablony jako katalog usług</b></div><p>Zestaw szablonów dla wspólnych usług firmy (płatności, klienci, dokumenty) to najprostszy „katalog integracji”. Modelujący wybiera krok z listy, a zespół platformowy ma pewność, że każdy proces wywołuje usługę tak samo.</p></aside>
"""),
("Wersje i dystrybucja szablonów", r"""
<p>Szablony mają <strong>wersje</strong>. Gdy szablon się zmienia, modele używające starszej wersji zachowują ją, dopóki ktoś nie zaktualizuje ich w modelerze. Chroni to działające procesy przed nieoczekiwanymi zmianami, ale oznacza, że zespół platformowy musi ogłaszać nowe wersje i pilnować, by stare dało się jeszcze wykonać.</p>
<table>
<thead><tr><th>Narzędzie</th><th>Jak dostarczyć szablony</th></tr></thead>
<tbody>
<tr><td>Desktop Modeler</td><td>folder z plikami JSON, najlepiej synchronizowany z repozytorium</td></tr>
<tr><td>Camunda Hub</td><td>publikacja w przestrzeni roboczej albo udostępnienie przez katalog</td></tr>
</tbody>
</table>
<p>Zmiana, która nie psuje zgodności, to na przykład nowe opcjonalne pole albo lepszy opis. Zmiana łamiąca to zmiana typu joba, usunięcie pola, zmiana nazwy zmiennej wejściowej. Przy zmianie łamiącej worker musi obsługiwać obie wersje, dopóki istnieją instancje ze starszą.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Wersja szablonu w typie joba</b></div><p>Dobrą praktyką jest umieszczenie numeru wersji w typie joba, na przykład <code>io.example:create-ticket:1</code>. Nowa, niekompatybilna wersja dostaje <code>:2</code> i może działać obok starej, a usunięcie starego workera jest świadomą decyzją, gdy nie ma już instancji, które go potrzebują.</p></aside>
"""),
("Własny konektor wychodzący", r"""
<p>Gdy wywołanie jest za złożone na konektor REST, a ma być używane w wielu procesach jak konektor, pisze się <strong>własny konektor</strong> z Connector SDK. To mała klasa Javy:</p>
<pre><code class="language-java">@OutboundConnector(
    name = "Create ticket",
    inputVariables = {"title", "priority"},
    type = "io.example:create-ticket:1")
public class CreateTicketConnector implements OutboundConnectorFunction {

    private final TicketClient tickets = new TicketClient();

    @Override
    public Object execute(OutboundConnectorContext context) {
        TicketRequest request = context.bindVariables(TicketRequest.class);
        String ticketId = tickets.create(request.title(), request.priority());
        return Map.of("ticketId", ticketId);
    }
}
</code></pre>
<p>SDK wiąże pola wejściowe z rekordem, waliduje je, rozwiązuje sekrety i zamienia wynik na zmienne. Klasa zajmuje się tylko wywołaniem. Do tego dochodzi szablon elementu opisujący pola i typ joba.</p>
<p>Konektor uruchamia się w środowisku konektorów: w Self-Managed dodaje się go jako dodatkową bibliotekę do obrazu albo uruchamia własne środowisko z wybranymi konektorami. Można też uruchomić go jako osobną aplikację, bo w gruncie rzeczy to worker z dodatkami.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Odpowiednik</b></div><p>W C7 podobny efekt dawała para: element template dla Camunda Modeler i <code>JavaDelegate</code> w bibliotece współdzielonej przez aplikacje. Różnica polega na tym, że konektor C8 działa poza aplikacją biznesową i może być używany przez procesy wielu zespołów bez wspólnych zależności.</p></aside>
"""),
("Szablony z OpenAPI i inne generatory", r"""
<p>Dla usług, które mają specyfikację OpenAPI, nie trzeba pisać szablonów ręcznie. Camunda dostarcza generator, który z opisu API tworzy szablony elementów oparte na konektorze REST: każda operacja API staje się wyborem w szablonie, a parametry polami formularza.</p>
<ol>
<li>Weź specyfikację OpenAPI usługi.</li>
<li>Wygeneruj szablony, wybierając operacje, które mają być dostępne w modelach.</li>
<li>Uzupełnij opisy pól językiem biznesu i ukryj parametry techniczne.</li>
<li>Opublikuj szablony w Hub albo w repozytorium szablonów Desktop Modelera.</li>
</ol>
<p>Generator daje szybki start, ale wygenerowany szablon odbija strukturę API, a nie język procesu. Najlepsze katalogi integracji powstają, gdy po wygenerowaniu ktoś przejrzy pola i nazwie je tak, jak mówią o nich modelujący.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Szablon dla własnego workera</b></div><p>Szablon nie musi być związany z konektorem. Szablon z ukrytym typem joba i kilkoma polami świetnie sprawdza się dla zwykłych workerów w Twojej usłudze: modelujący dostaje formularz, a Ty pewność, że typ joba i zmienne się zgadzają.</p></aside>
"""),
],
quiz=[
("Co daje ukryte pole typu joba w szablonie elementu?", ["Szyfrowanie typu", "Modelujący nie może pomylić typu joba", "Szybsze wykonanie", "Automatyczne wdrożenie workera"], 1, "Typ joba jest ustawiany przez szablon i niewidoczny w formularzu."),
("Co dzieje się z modelami po wydaniu nowej wersji szablonu?", ["Aktualizują się automatycznie", "Zachowują starszą wersję, dopóki ktoś ich nie zaktualizuje", "Przestają się wdrażać", "Są usuwane"], 1, "Wersjonowanie chroni działające procesy przed nieoczekiwaną zmianą."),
("Która zmiana szablonu jest łamiąca?", ["Lepszy opis pola", "Nowe pole opcjonalne", "Zmiana typu joba", "Zmiana ikony"], 2, "Zmiana typu joba wymaga workera obsługującego obie wersje."),
("Czym jest własny konektor wychodzący w Connector SDK?", ["Plikiem BPMN", "Klasą implementującą OutboundConnectorFunction z adnotacją @OutboundConnector", "Formularzem w Tasklist", "Skryptem FEEL"], 1, "SDK zajmuje się wiązaniem zmiennych i sekretami, klasa tylko wywołaniem."),
("Co generuje się ze specyfikacji OpenAPI?", ["Workery w Javie", "Szablony elementów oparte na konektorze REST", "Modele BPMN", "Testy CPT"], 1, "Każda operacja API staje się wyborem w szablonie."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm16_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
