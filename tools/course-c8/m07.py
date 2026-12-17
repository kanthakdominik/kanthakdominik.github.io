M = dict(
n=7, t="Wiadomości, sygnały i korelacja", short="Wiadomości i korelacja", track="Modelowanie",
intro="Jak proces czeka na zdarzenia z zewnątrz: subskrypcje komunikatów, klucz korelacji, czas życia i buforowanie, publikowanie i korelowanie, komunikaty startowe oraz sygnały.",
lessons=[
("Komunikat w Zeebe", r"""
<p>Procesy rzadko żyją w próżni. Czekają na płatność, na odpowiedź klienta, na wynik pracy innego systemu. W BPMN takie czekanie modeluje się <strong>komunikatem</strong>: pośrednim zdarzeniem przechwytującym, zadaniem odbierającym, zdarzeniem brzegowym albo komunikatowym zdarzeniem startowym.</p>
<p>Komunikat w Zeebe ma trzy najważniejsze cechy:</p>
<table>
<thead><tr><th>Cecha</th><th>Znaczenie</th></tr></thead>
<tbody>
<tr><td><strong>nazwa</strong></td><td>rodzaj komunikatu, na przykład <code>payment-received</code>; musi zgadzać się z nazwą w modelu</td></tr>
<tr><td><strong>klucz korelacji</strong></td><td>wartość, która wskazuje konkretną sprawę, na przykład numer zamówienia</td></tr>
<tr><td><strong>czas życia</strong> (TTL)</td><td>jak długo komunikat może czekać na subskrypcję, jeśli jeszcze jej nie ma</td></tr>
</tbody>
</table>
<p>W modelu przy zdarzeniu ustawia się nazwę komunikatu i wyrażenie klucza korelacji, zwykle <code>= orderId</code>. Wyrażenie jest liczone w chwili, gdy token dociera do zdarzenia: wtedy Zeebe otwiera <strong>subskrypcję</strong> na parę „nazwa + wartość klucza”.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Korelacja po business key i zmiennych</b></div><p>W C7 korelowało się zwykle po business key albo po zmiennych procesu, wywołując <code>correlateMessage</code>, i jeśli instancja jeszcze nie czekała, wywołanie kończyło się błędem. W C8 klucz korelacji jest częścią subskrypcji, a komunikat może poczekać na subskrypcję przez swój czas życia.</p></aside>
"""),
("Publikować czy korelować", r"""
<p>Komunikat można wysłać do klastra na dwa sposoby, i różnica jest ważna.</p>
<table>
<thead><tr><th></th><th>Publikacja</th><th>Korelacja</th></tr></thead>
<tbody>
<tr><td>REST</td><td><code>POST /v2/messages/publication</code></td><td><code>POST /v2/messages/correlation</code></td></tr>
<tr><td>Java</td><td><code>newPublishMessageCommand()</code></td><td><code>newCorrelateMessageCommand()</code></td></tr>
<tr><td>Gdy nie ma subskrypcji</td><td>komunikat jest buforowany przez TTL</td><td>od razu wiadomo, że nic nie pasowało</td></tr>
<tr><td>Odpowiedź</td><td>komunikat przyjęty</td><td>czy i z którą instancją skorelowano</td></tr>
</tbody>
</table>
<pre><code class="language-java">client.newPublishMessageCommand()
      .messageName("payment-received")
      .correlationKey(orderId)
      .timeToLive(Duration.ofMinutes(10))
      .variables(Map.of("paymentId", paymentId))
      .execute();
</code></pre>
<p><strong>Publikacja z buforowaniem</strong> rozwiązuje klasyczny problem kolejności: system płatności potrafi odpowiedzieć szybciej, niż proces dotrze do zdarzenia „Czekaj na płatność”. Z TTL komunikat poczeka i zostanie skorelowany, gdy tylko subskrypcja się otworzy. <strong>Korelacja</strong> przydaje się, gdy nadawca musi wiedzieć, czy trafił, na przykład gdy UI ma pokazać błąd, jeśli sprawa nie czeka na odpowiedź.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>TTL dobieraj do opóźnień, nie „na zapas”</b></div><p>TTL powinien pokrywać realne opóźnienie między nadawcą a procesem, zwykle sekundy lub minuty. Bardzo długi TTL oznacza, że stary komunikat może trafić do nowej instancji z tym samym kluczem korelacji.</p></aside>
"""),
("Jak Zeebe dopasowuje komunikat", r"""
<p>Proces dopasowania wygląda tak:</p>
<ol>
<li><strong>Proces subskrybuje.</strong> Token dociera do zdarzenia, Zeebe liczy klucz korelacji i otwiera subskrypcję.</li>
<li><strong>Nadawca publikuje.</strong> Komunikat trafia do partycji wyznaczonej na podstawie klucza korelacji, więc komunikaty i subskrypcje z tym samym kluczem spotykają się w jednym miejscu.</li>
<li><strong>Zeebe koreluje albo buforuje.</strong> Jeśli subskrypcja jest otwarta, zmienne komunikatu trafiają do instancji, a token idzie dalej. Jeśli nie, komunikat czeka przez TTL.</li>
<li><strong>Raz na proces.</strong> Ten sam komunikat trafia najwyżej do jednej instancji każdego procesu (po id procesu, we wszystkich wersjach). Instancje różnych procesów czekające na ten sam klucz dostaną go wszystkie.</li>
</ol>
<p>Opcjonalny <strong>identyfikator komunikatu</strong> (message id) pozwala odrzucić duplikat: drugi komunikat z tym samym id, opublikowany w czasie życia pierwszego, nie zostanie przyjęty. To przydatne, gdy nadawca ponawia wysyłkę po błędzie sieci.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Klucz korelacji musi wskazywać jedną sprawę</b></div><p>Klucz typu <code>customerId</code> wydaje się wygodny, dopóki klient nie ma dwóch otwartych zamówień. Wtedy płatność za pierwsze trafi do obu. Używaj identyfikatora sprawy, a nie osoby czy systemu.</p></aside>
"""),
("Komunikaty startowe i między procesami", r"""
<p><strong>Komunikatowe zdarzenie startowe</strong> uruchamia nową instancję, gdy przychodzi komunikat o danej nazwie. Klucz korelacji ma tu inne znaczenie: Zeebe pilnuje, by dla jednego klucza nie było jednocześnie dwóch aktywnych instancji uruchomionych tym samym komunikatem startowym. Komunikat z tym samym kluczem, który przyjdzie w trakcie, zostanie zbuforowany do zakończenia instancji, jeśli ma TTL.</p>
<p>Komunikaty są też podstawowym sposobem komunikacji między procesami. Proces A w zadaniu wysyłającym albo w workerze publikuje komunikat, a proces B na niego czeka. W odróżnieniu od call activity procesy są wtedy luźno powiązane: mogą być wdrażane osobno i mogą należeć do różnych zespołów.</p>
<table>
<thead><tr><th>Potrzeba</th><th>Najlepszy wybór</th></tr></thead>
<tbody>
<tr><td>Proces potomny jest częścią rodzica i rodzic czeka na wynik</td><td>call activity</td></tr>
<tr><td>Dwa niezależne procesy wymieniają informacje</td><td>komunikaty z kluczem korelacji</td></tr>
<tr><td>Jedno zdarzenie ma dotrzeć do wielu instancji bez znajomości kluczy</td><td>sygnał</td></tr>
</tbody>
</table>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Unikalny Business ID jako druga linia obrony</b></div><p>Jeśli komunikat startowy przychodzi z systemu, który bywa niesolidny i wysyła duplikaty, połącz identyfikator komunikatu z unikalnym Business ID. Nawet duplikat z nowym identyfikatorem nie uruchomi drugiej instancji dla tej samej sprawy.</p></aside>
"""),
("Sygnały", r"""
<p><strong>Sygnał</strong> to rozgłoszenie: trafia do wszystkich subskrypcji o danej nazwie, bez klucza korelacji. Sygnałowe zdarzenia startowe uruchamiają nowe instancje, a pośrednie i brzegowe zdarzenia sygnału reagują w instancjach, które akurat na nie czekają.</p>
<pre><code class="language-http">POST /v2/signals/broadcast
{ "signalName": "price-list-updated", "variables": { "validFrom": "2027-01-01" } }
</code></pre>
<p>Typowe zastosowania to zdarzenia dotyczące wielu spraw naraz: zmiana cennika, wyłączenie produktu, koniec okresu rozliczeniowego. Zdarzenie brzegowe sygnału na długim podprocesie pozwala na przykład przerwać wszystkie otwarte wnioski o dany produkt, gdy zostanie wycofany.</p>
<p>Sygnał nie jest buforowany. Trafia tylko do subskrypcji, które istnieją w chwili rozgłoszenia; instancja, która dotrze do zdarzenia sygnału minutę później, już go nie dostanie.</p>
<aside class="call warn"><div class="call-h"><span class="tag">Uwaga</span><b>Sygnał to młotek</b></div><p>Sygnał dociera do wszystkich instancji wszystkich procesów, które subskrybują jego nazwę, także w procesach innych zespołów. Nadawaj sygnałom nazwy z prefiksem domeny i używaj ich tylko wtedy, gdy naprawdę chodzi o „wszystkich”.</p></aside>
"""),
],
quiz=[
("Kiedy Zeebe liczy wyrażenie klucza korelacji na zdarzeniu przechwytującym?", ["Przy wdrożeniu modelu", "Gdy token dociera do zdarzenia i otwiera subskrypcję", "Gdy przychodzi komunikat", "Przy starcie instancji"], 1, "Wartość klucza jest ustalana przy wejściu do elementu."),
("Co się stanie z opublikowanym komunikatem, gdy subskrypcja jeszcze nie istnieje, a TTL wynosi 10 minut?", ["Zostanie odrzucony", "Poczeka do 10 minut i zostanie skorelowany, gdy pojawi się subskrypcja", "Uruchomi nową instancję", "Trafi do incydentów"], 1, "Publikacja z TTL buforuje komunikat."),
("Kiedy lepiej użyć korelacji niż publikacji?", ["Gdy nadawca musi wiedzieć, czy komunikat trafił", "Gdy komunikat ma poczekać na subskrypcję", "Gdy chcemy rozgłosić zdarzenie do wszystkich", "Nigdy"], 0, "Korelacja odpowiada, czy i z którą instancją skorelowano komunikat."),
("Dlaczego customerId to zły klucz korelacji dla płatności za zamówienie?", ["Bo jest za długi", "Bo klient może mieć kilka otwartych zamówień i komunikat trafi do niewłaściwej sprawy", "Bo FEEL nie obsługuje identyfikatorów", "Bo klucz musi być liczbą"], 1, "Klucz musi jednoznacznie wskazywać sprawę."),
("Czym sygnał różni się od komunikatu?", ["Sygnał ma klucz korelacji", "Sygnał jest rozgłaszany do wszystkich subskrypcji i nie jest buforowany", "Sygnał działa tylko w podprocesach", "Sygnał wymaga TTL"], 1, "Sygnał nie ma klucza i trafia tylko do subskrypcji istniejących w chwili rozgłoszenia."),
("Co daje message id przy publikacji?", ["Szyfrowanie treści", "Odrzucenie duplikatu opublikowanego w czasie życia pierwszego komunikatu", "Priorytet korelacji", "Start nowej instancji"], 1, "Identyfikator komunikatu chroni przed duplikatami przy ponowieniach nadawcy."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm07_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
