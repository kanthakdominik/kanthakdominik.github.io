M = dict(
n=17, t="Agentic orchestration: agenci AI w procesie", short="Agenci AI", track="Ludzie, decyzje i integracje",
intro="Jak Camunda łączy deterministyczne procesy z agentami AI: podproces ad hoc jako przestrzeń narzędzi, AI Agent Sub-process i AI Agent Task w 8.10, MCP w trzech kierunkach, widoczność agentów i wzorce na produkcję.",
lessons=[
("Deterministycznie tam, gdzie trzeba", r"""
<p>Agent AI to program, w którym model językowy sam decyduje, jakie kroki wykonać, by osiągnąć cel. To potężne przy pracy, której nie da się z góry rozpisać: analiza nietypowego zgłoszenia, zebranie informacji z kilku źródeł, przygotowanie odpowiedzi. Ale większość procesów biznesowych ma też części, które muszą być przewidywalne: zgodność z przepisami, zatwierdzenia, płatności.</p>
<p>Podejście Camundy, nazywane <strong>agentic orchestration</strong>, łączy oba światy w jednym modelu:</p>
<ul>
<li>proces BPMN wyznacza ramę: kolejność etapów, zatwierdzenia, terminy, obsługę błędów,</li>
<li>agent działa w wyznaczonym miejscu tej ramy i sam wybiera narzędzia,</li>
<li>narzędzia agenta są elementami BPMN, więc każde ich wywołanie jest zapisane, ponawiane i widoczne jak każdy inny krok.</li>
</ul>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Pytanie przed dodaniem agenta</b></div><p>Czy ten krok da się opisać regułami? Jeśli tak, tabela DMN albo zwykły worker będą tańsze, szybsze i przewidywalne. Agent ma sens tam, gdzie reguły się nie mieszczą albo zmieniają z każdym przypadkiem.</p></aside>
"""),
("Jak agent działa w procesie", r"""
<p>Agent w Camundzie jest zbudowany wokół <strong>podprocesu ad hoc</strong>: kontenera, w którym elementy nie są połączone przepływami i mogą być uruchamiane w dowolnej kolejności. Każdy element w środku to <strong>narzędzie</strong>: jego id staje się nazwą narzędzia, dokumentacja elementu opisem dla modelu, a parametry model wypełnia przez funkcję FEEL <code>fromAi()</code>.</p>
<ol>
<li><strong>Agent dostaje zadanie</strong>: prompt systemowy, prompt użytkownika ze zmiennych procesu i definicje narzędzi trafiają do modelu.</li>
<li><strong>Model prosi o narzędzia</strong>: odpowiada jednym lub kilkoma wywołaniami z parametrami.</li>
<li><strong>Silnik wykonuje narzędzia jako BPMN</strong>: zadanie serwisowe, konektor, zadanie użytkownika, call activity. Ponowienia, incydenty i timery działają normalnie.</li>
<li><strong>Wyniki wracają do modelu</strong> i są dopisywane do rozmowy, przechowywanej jako pamięć w obrębie instancji.</li>
<li><strong>Agent kończy</strong>, gdy model poda ostateczną odpowiedź; proces idzie dalej ścieżką deterministyczną.</li>
</ol>
<pre><code class="language-text">Parametr narzędzia "orderId":
= fromAi(toolCall.orderId, "Numer zamówienia, którego dotyczy pytanie klienta", "string")
</code></pre>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Opis narzędzia to prompt</b></div><p>Model wybiera narzędzia na podstawie ich nazw i opisów. „Task_1” bez dokumentacji zostanie użyty przypadkowo albo wcale. Opisuj narzędzia tak, jak opisałbyś je nowemu pracownikowi: co robi, kiedy go użyć, czego nie robi.</p></aside>
"""),
("AI Agent Sub-process i AI Agent Task", r"""
<p>Wersja 8.10 zastępuje wcześniejsze szablony konektora AI Agent, które są przestarzałe, dwoma natywnymi szablonami.</p>
<table>
<thead><tr><th></th><th>AI Agent Sub-process</th><th>AI Agent Task</th></tr></thead>
<tbody>
<tr><td>Budowa</td><td>podproces ad hoc jest agentem, narzędzia w środku</td><td>agent jest zadaniem, pętla do podprocesu z narzędziami narysowana jawnie</td></tr>
<tr><td>Kiedy</td><td>większość przypadków; zalecany przez Camundę</td><td>gdy wywołania narzędzi trzeba przechwycić, na przykład zatwierdzić albo przefiltrować</td></tr>
<tr><td>Zdarzenia</td><td>podprocesy zdarzeniowe w środku reagują na komunikaty i timery</td><td>obsługa w jawnej pętli modelu</td></tr>
</tbody>
</table>
<p>Oba szablony obsługują głównych dostawców modeli, w tym Anthropic, OpenAI, Google Gemini, Amazon Bedrock i Microsoft Foundry, korzystając z własnego API każdego dostawcy. Klucze dostępu do modeli trzyma się jako sekrety.</p>
<p>Agent ma limity: maksymalną liczbę wywołań modelu i, jak każdy element, może mieć timer brzegowy. To najprostsza ochrona przed agentem, który kręci się w kółko i zużywa tokeny.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Brak odpowiednika</b></div><p>C7 nie ma podprocesu ad hoc w wykonaniu ani wsparcia dla agentów. W C7 można wywołać model językowy z delegata, ale cała pętla agenta i jej widoczność leżą wtedy po stronie Twojego kodu.</p></aside>
"""),
("MCP i widoczność agentów", r"""
<p><strong>Model Context Protocol</strong> (MCP) to standardowy sposób, w jaki aplikacje AI odkrywają i wywołują narzędzia. Camunda używa go w trzech kierunkach:</p>
<table>
<thead><tr><th>Kierunek</th><th>Znaczenie</th></tr></thead>
<tbody>
<tr><td>Camunda jako klient MCP</td><td>agent w procesie używa narzędzi zewnętrznego serwera MCP przez konektor MCP Client w podprocesie ad hoc</td></tr>
<tr><td>Camunda jako serwer MCP</td><td>zewnętrzny asystent AI przegląda klaster: wyszukuje instancje, czyta incydenty, uruchamia procesy, z autoryzacją jak w REST API</td></tr>
<tr><td>Proces jako narzędzie MCP</td><td>zewnętrzny agent uruchamia proces biznesowy jako swoje narzędzie, przez Processes MCP Server i zdarzenie startowe z szablonem MCP</td></tr>
</tbody>
</table>
<p>W 8.10 <strong>Operate pokazuje agentów</strong>: bieżący stan (myśli, wywołuje narzędzie, czeka), model, prompt systemowy, rozmowę i zużycie tokenów. Optimize ma dashboard z adopcją, kosztami i niezawodnością agentów. Agenci działający poza Camundą mogą raportować do tych samych widoków przez Agent Instance API.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>A2A</b></div><p>Poza MCP Camunda rozwija konektory protokołu Agent2Agent do współpracy z agentami innych systemów; w chwili pisania są we wczesnym dostępie, więc sprawdź ich status przed użyciem w produkcji.</p></aside>
"""),
("Agenci na produkcji", r"""
<p>Większość problemów z agentami na produkcji to nie problemy modelu, tylko projektu. Wzorce, które wykorzystują BPMN do tego, w czym BPMN jest dobry:</p>
<table>
<thead><tr><th>Wzorzec</th><th>W modelu</th></tr></thead>
<tbody>
<tr><td>Kontrola przed i po agencie</td><td>zadania walidujące albo drugi agent sprawdzający; niepowodzenia trafiają do człowieka</td></tr>
<tr><td>Człowiek w pętli</td><td>zadanie użytkownika jako narzędzie albo ścieżka eskalacji przy niskiej pewności</td></tr>
<tr><td>Nieodwracalne akcje za bramką</td><td>AI Agent Task z wywołaniami kierowanymi przez krok zatwierdzenia</td></tr>
<tr><td>Ograniczony wysiłek</td><td>limit wywołań modelu i timer brzegowy</td></tr>
<tr><td>Wersjonowane prompty</td><td>prompty w zasobach wdrażanych razem z procesem</td></tr>
</tbody>
</table>
<p>Testowanie agentów opisuje moduł 20: od 8.10 Camunda Process Test potrafi podstawić odpowiedzi modelu i oceniać wyniki agenta przez podobieństwo semantyczne albo model w roli sędziego.</p>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Agent, który zwracał pieniądze</b></div><p>W pilotażu agent obsługi reklamacji miał narzędzie „Zwróć płatność” bez żadnej kontroli. Po kilku dniach okazało się, że uprzejmy klient potrafi przekonać model do zwrotu, który nie przysługiwał. Po zmianie zwrot powyżej progu wymagał zatwierdzenia przez człowieka, a agent nadal oszczędzał zespołowi większość pracy.</p></aside>
"""),
],
quiz=[
("Na jakim elemencie BPMN opiera się agent AI w Camundzie?", ["Bramce opartej na zdarzeniach", "Podprocesie ad hoc", "Podprocesie transakcyjnym", "Zadaniu ręcznym"], 1, "Elementy podprocesu ad hoc są narzędziami, które agent wywołuje w dowolnej kolejności."),
("Co staje się opisem narzędzia dla modelu językowego?", ["Typ joba", "Dokumentacja elementu", "Id procesu", "Nazwa workera"], 1, "Id to nazwa narzędzia, dokumentacja to jego opis."),
("Do czego służy fromAi() w parametrach narzędzia?", ["Do wywołania modelu", "Do oznaczenia parametru, który wypełnia model", "Do szyfrowania", "Do testów"], 1, "Funkcja oznacza wartość jako generowaną przez AI i opisuje ją dla modelu."),
("Kiedy wybrać AI Agent Task zamiast AI Agent Sub-process?", ["Zawsze", "Gdy wywołania narzędzi trzeba przechwycić, np. zatwierdzić", "Gdy nie ma narzędzi", "Gdy proces nie ma zadań użytkownika"], 1, "Jawna pętla pozwala wstawić kontrolę między decyzją modelu a wykonaniem."),
("Co oznacza „Camunda jako serwer MCP”?", ["Agent w procesie korzysta z zewnętrznych narzędzi", "Zewnętrzny asystent AI może przeglądać i obsługiwać klaster", "Proces uruchamia serwer", "Operate działa jako agent"], 1, "Orchestration Cluster udostępnia endpoint MCP."),
("Jak ograniczyć agenta, który kręci się w kółko?", ["Usunąć narzędzia", "Limitem wywołań modelu i timerem brzegowym", "Zwiększyć liczbę partycji", "Wyłączyć Operate"], 1, "To proste ograniczenie wysiłku i kosztu."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm17_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
