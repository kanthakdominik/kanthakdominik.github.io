M = dict(
n=19, t="Flowable komercyjny", short="Wersja komercyjna", track="Operacje i jakość",
intro="Co Flowable sprzedaje ponad silnik open source: Case Platform i Agentic Case Platform, Work, Design, Hub i formularze, agenci AI z zabezpieczeniami, serwery MCP, co jest zgodne z wersją open source, a co nie, i kiedy licencja ma sens.",
lessons=[
("Jeden silnik, dwa światy", r"""
<p>Przez cały kurs używaliśmy Flowable open source na licencji Apache 2.0. Ta sama firma sprzedaje platformę komercyjną, która jest zbudowana na tych samych silnikach. Według dokumentacji porównawczej Flowable funkcje potrzebne w wersji komercyjnej trafiają najpierw do projektu open source, a platforma używa silników BPMN, CMMN i DMN bez zmian. To ważne dla każdego, kto zaczyna od open source: praca włożona w modele i kod delegatów nie przepada.</p>
<table>
<thead><tr><th>Element</th><th>Zgodność między open source a wersją komercyjną</th></tr></thead>
<tbody>
<tr><td>Modele BPMN, CMMN i DMN</td><td>Pełna: te same pliki wdrażają się bez zmian</td></tr>
<tr><td>Tabele silników procesów, spraw i decyzji</td><td>Pełna: te same tabele, także dla jobów, zadań, zmiennych i powiązań tożsamości</td></tr>
<tr><td>Silnik aplikacji</td><td>Częściowa: aplikacja open source z samymi modelami BPMN, CMMN i DMN wdroży się w wersji komercyjnej, ale nie odwrotnie</td></tr>
<tr><td>Formularze</td><td>Brak: inny format JSON i inne tabele; formularze open source nie są obsługiwane</td></tr>
<tr><td>Tożsamość (IDM) i dokumenty</td><td>Tylko przez wspólne interfejsy API; tabele mają inne nazwy</td></tr>
</tbody>
</table>
<p>Wersja komercyjna dodaje też własne typy zadań serwisowych, na przykład inicjalizację zmiennych albo utworzenie dokumentu z szablonu. Technicznie to zwykłe zadania serwisowe wywołujące beany Springa, tyle że z gotowym kodem i polami w modelerze.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Silnik w wersji komercyjnej bywa nowszy</b></div><p>Notatki wydania platformy 2026.1.0 (lipiec 2026) podają jako zależność open source wersję 8.1.0.22, a kolejne poprawki przechodzą na wyższe numery. Na Maven Central najnowszą wersją open source pozostaje 8.0.0. Klienci komercyjni dostają więc poprawki silnika wcześniej, a społeczność czeka na kolejne publiczne wydanie.</p></aside>
"""),
("Produkty i komponenty", r"""
<p>Od wydania 2026.1 oferta składa się z dwóch produktów, które mają te same komponenty. Agentic Case Platform zawiera wszystko, co Case Platform, i dodaje agentów AI działających jako część logiki biznesowej w czasie wykonania, z regulowanym poziomem samodzielności.</p>
<table>
<thead><tr><th>Komponent</th><th>Do czego służy</th><th>Odpowiednik w open source</th></tr></thead>
<tbody>
<tr><td>Flowable Work</td><td>Środowisko uruchomieniowe z gotowym interfejsem dla użytkowników: listy zadań, sprawy, formularze, dokumenty, strony</td><td>Brak; interfejs piszesz sam na REST z modułu 13</td></tr>
<tr><td>Flowable Design</td><td>Modelowanie BPMN, CMMN, DMN, formularzy, stron, agentów i całych aplikacji</td><td>Brak od wersji 7; Design w chmurze jest bezpłatny dla użytkowników open source</td></tr>
<tr><td>Flowable Hub</td><td>Narzędzie administracyjne: instancje, joby, wdrożenia, panel agentów</td><td>Brak; REST zarządzania i własne miary z modułu 18</td></tr>
<tr><td>Formularze Flowable</td><td>Rozbudowany silnik formularzy i biblioteka do ich wyświetlania</td><td>Silnik formularzy usunięty w wersji 7</td></tr>
</tbody>
</table>
<p>Hub zastąpił w 2026.1 wcześniejsze narzędzie Flowable Control. Control jest jeszcze dołączony do 2026.1, zniknie od wersji 2026.2, a ograniczone wsparcie ma do 31 grudnia 2027. Jeśli trafisz na starszą instalację z Control, to właśnie ten kierunek zmian.</p>
<p>Platforma 2026.1 przeszła na Spring Boot 4.1 i wymaga kontenera zgodnego z Jakarta EE 11, w przypadku Tomcata co najmniej wersji 11. Zmienne JSON domyślnie używają Jacksona 3, z tym samym przełącznikiem <code>jackson2</code>, który poznaliśmy w module 18. Ceny nie są publiczne. Strona Flowable oferuje bezpłatne konto próbne rozliczane według użycia, bez limitu 30 dni, a pełną ofertę przez kontakt z działem sprzedaży.</p>
<aside class="call c7"><div class="call-h"><span class="tag">Porównanie</span><b>Podobny podział jak w Camundzie</b></div><p>Camunda 8 też ma silnik dostępny publicznie i komponenty sprzedawane w licencji: Operate, Tasklist, Optimize. W Camundzie 7 Cockpit był w wersji społecznościowej w podstawowej formie. Flowable od wersji 7 nie daje w open source żadnego interfejsu, nawet podstawowego.</p></aside>
"""),
("Agenci AI w modelu", r"""
<p>Najwięcej nowości w ostatnich wydaniach dotyczy agentów AI. Agent w Flowable to osobny model tworzony w Design, z ustawieniami modelu językowego, promptem i strukturą wejścia oraz wyjścia. Dokumentacja wymienia kilka typów:</p>
<table>
<thead><tr><th>Typ agenta</th><th>Co robi</th></tr></thead>
<tbody>
<tr><td>Utility</td><td>Prosty prompt z określonym wejściem i wyjściem, na przykład streszczenie albo klasyfikacja tekstu</td></tr>
<tr><td>Orchestrator</td><td>Agent nadrzędny sprawy CMMN: zarządza jej kontekstem, proponuje kolejne kroki albo podejmuje decyzje samodzielnie</td></tr>
<tr><td>Knowledge</td><td>Pobiera informacje z bazy wiedzy w czasie wykonania</td></tr>
<tr><td>Document</td><td>Klasyfikuje dokumenty i wyciąga z nich dane strukturalne</td></tr>
<tr><td>External i A2A</td><td>Łączy się z agentami innych dostawców, także przez protokół Agent2Agent</td></tr>
<tr><td>Guardrail</td><td>Ocenia treść przed wywołaniem modelu albo po nim i zwraca wynik zaliczony lub niezaliczony</td></tr>
<tr><td>Evaluator</td><td>Ocenia odpowiedź agenta po fakcie i zapisuje werdykt, nie wpływając na przebieg</td></tr>
</tbody>
</table>
<p>Agenta orkiestrującego uruchamia sprawa CMMN. Pozostałe typy wywołuje się zadaniem AI Agent Task w modelu BPMN albo CMMN, a jeśli model agenta na to pozwala, także przez REST. To spójne z tym, czego uczył moduł 9: sprawa ze swobodnym planem jest naturalnym miejscem dla agenta, który wybiera kolejne kroki, a proces BPMN pilnuje kroków obowiązkowych.</p>
<ol>
<li><b>Transakcje.</b> Według dokumentacji wywołanie agenta bez flagi asynchroniczności odbywa się w transakcji bazy, która je rozpoczęła. Odpowiedź modelu trwa sekundy, więc to ten sam problem długiego joba co w module 18. Zadania z agentem oznaczaj jako asynchroniczne.</li>
<li><b>Zabezpieczenia.</b> Guardrail może zablokować zapytanie albo odpowiedź, a naruszenie da się obsłużyć w procesie lub sprawie, na przykład przekazaniem do człowieka.</li>
<li><b>Ślad.</b> Każda wymiana z agentem jest zapisywana w bazie razem z wejściem, wyjściem, promptem i decyzją, a Hub pokazuje ją na osi czasu instancji i w panelu z liczbą wywołań, tokenów i naruszeń.</li>
</ol>
<aside class="call"><div class="call-h"><span class="tag">Zasada</span><b>Agent w modelu, nie zamiast modelu</b></div><p>Wartość tego podejścia polega na tym, że agent działa wewnątrz sprawy, która ma uprawnienia, terminy, kroki obowiązkowe i historię. Kroki, których skutków nie da się cofnąć, takie jak wypłata pieniędzy, zostają w modelu jako zadania z akceptacją człowieka, a agent może je najwyżej zaproponować.</p></aside>
"""),
("MCP w obie strony", r"""
<p>Model Context Protocol pozwala agentom AI korzystać z narzędzi udostępnianych przez inne systemy. Flowable 2026.1 używa go w obu kierunkach.</p>
<table>
<thead><tr><th>Kierunek</th><th>Co to daje</th></tr></thead>
<tbody>
<tr><td>Flowable jako klient MCP</td><td>Agent w sprawie może używać narzędzi z zewnętrznych serwerów MCP, na przykład systemu zgłoszeń albo bazy klientów</td></tr>
<tr><td>Serwer MCP Work</td><td>Zewnętrzny agent, na przykład asystent w czacie, może uruchamiać sprawy i procesy, sprawdzać ich stan i kończyć zadania</td></tr>
<tr><td>Serwer MCP Design</td><td>Agent może tworzyć i zmieniać modele</td></tr>
</tbody>
</table>
<p>Serwer MCP Work odwraca typowy układ. Zamiast procesu, który wywołuje model językowy, mamy model językowy, który wywołuje proces. Proces nadal pilnuje reguł: asystent może poprosić o zwrot pieniędzy, ale decyzja przejdzie przez te same bramki, uprawnienia i zadania akceptacji co każde inne zgłoszenie.</p>
<p>W wersji open source nic z tego nie ma w gotowej postaci, ale mechanizmy z kursu wystarczą do prostych odpowiedników. Wywołanie modelu językowego to zadanie serwisowe albo worker zewnętrzny z modułu 13, a własny serwer MCP może opakować REST z tego samego modułu. Brakuje gotowych zabezpieczeń, oceny i panelu, które trzeba by zbudować samodzielnie.</p>
<aside class="call c7"><div class="call-h"><span class="tag">Porównanie</span><b>Camunda 8.10</b></div><p>Camunda 8 rozwija agentów inną drogą: podproces ad hoc z konektorem agenta AI, który wybiera, które czynności podprocesu uruchomić. Oba produkty dochodzą do podobnego miejsca, czyli agenta ograniczonego przez model, ale Flowable opiera go na CMMN, a Camunda na BPMN.</p></aside>
"""),
("Kiedy licencja ma sens", r"""
<p>Wybór nie dotyczy silnika, bo silnik jest ten sam. Dotyczy tego, ile z otoczenia silnika chcesz zbudować samodzielnie. Moduły 13, 14 i 18 pokazały, czego brakuje w open source: interfejsu dla użytkowników, narzędzia administracyjnego, formularzy i monitoringu. Każdą z tych rzeczy da się zrobić, ale każda kosztuje czas zespołu.</p>
<table>
<thead><tr><th>Open source wystarczy, gdy</th><th>Licencja się opłaca, gdy</th></tr></thead>
<tbody>
<tr><td>Silnik jest wbudowany w aplikację Java, a interfejs i tak powstaje własny</td><td>Użytkownicy biznesowi potrzebują gotowych list zadań, formularzy i spraw</td></tr>
<tr><td>Procesy są techniczne, bez wielu zadań ludzkich</td><td>Analitycy mają sami modelować formularze, strony i aplikacje w Design</td></tr>
<tr><td>Zespół ma doświadczenie w utrzymaniu i umie diagnozować przez REST i SQL</td><td>Operatorzy potrzebują narzędzia administracyjnego bez programowania</td></tr>
<tr><td>Wystarczy wsparcie społeczności na forum</td><td>Potrzebne jest wsparcie producenta z gwarantowanym czasem reakcji i wcześniejsze poprawki silnika</td></tr>
<tr><td>AI to pojedyncze wywołania modelu w zadaniach serwisowych</td><td>Agenci mają działać w regulowanych procesach z zabezpieczeniami, oceną i pełnym śladem</td></tr>
</tbody>
</table>
<ol>
<li>Zacznij od open source, jeśli nie wiesz, czego potrzebujesz. Modele BPMN, CMMN i DMN oraz tabele silników przejdą do wersji komercyjnej bez zmian.</li>
<li>Nie inwestuj w rzeczy, które nie przejdą: formularze open source z wersji 6 i własne rozszerzenia tabel IDM trzeba będzie porzucić.</li>
<li>Zanim zbudujesz własny interfejs list zadań, policz koszt jego utrzymania przez kilka lat i porównaj z ofertą. To zwykle największa pozycja.</li>
</ol>
"""),
],
quiz=[
("Co według dokumentacji Flowable łączy open source z wersją komercyjną?", ["Nic, to inne produkty", "Te same silniki BPMN, CMMN i DMN oraz te same tabele", "Tylko interfejs REST", "Tylko modeler"], 1, "Modele i tabele tych silników są w pełni zgodne."),
("Co nie przechodzi z open source do wersji komercyjnej?", ["Modele BPMN", "Modele DMN", "Formularze open source", "Tabele jobów"], 2, "Formularze komercyjne mają inny format JSON i inne tabele."),
("Które narzędzie zastąpił Flowable Hub?", ["Flowable Design", "Flowable Control", "Flowable Modeler", "Flowable Work"], 1, "Control zniknie od 2026.2, ograniczone wsparcie do końca 2027 roku."),
("Gdzie uruchamia się agenta orkiestrującego?", ["W zadaniu skryptowym BPMN", "W sprawie CMMN", "Tylko przez REST", "W tabeli decyzyjnej"], 1, "Pozostałe typy agentów wywołuje AI Agent Task w BPMN lub CMMN."),
("Dlaczego zadania z agentem warto oznaczać jako asynchroniczne?", ["Bo inaczej nie działają", "Bo bez tego wywołanie modelu trwa w transakcji bazy, która je rozpoczęła", "Bo wymaga tego licencja", "Bo agent nie widzi zmiennych"], 1, "To ten sam problem długiego joba co w module 18."),
("Co umożliwia serwer MCP Work?", ["Modelowanie procesów", "Zewnętrznemu agentowi uruchamianie spraw i procesów, sprawdzanie stanu i kończenie zadań", "Podgląd logów", "Migrację instancji"], 1, "Model językowy wywołuje proces, a proces nadal pilnuje reguł."),
("Która wersja silnika open source jest najnowsza na Maven Central w chwili pisania kursu?", ["7.2.0", "8.0.0", "8.1.0", "2026.1"], 1, "Platforma komercyjna 2026.1 korzysta już z wewnętrznych wersji 8.1.0."),
],
)
