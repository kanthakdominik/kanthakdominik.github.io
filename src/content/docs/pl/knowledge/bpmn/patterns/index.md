---
title: "Wzorce: przegląd"
description: "Skąd się wzięły wzorce procesów, inicjatywa Workflow Patterns i jej katalog, jak wzorce przekładają się na BPMN i jak czytać strony z wzorcami w tym rozdziale."
sidebar:
  order: 0
  label: "Przegląd"
---

Większość modeli procesów, choć dotyczą bardzo różnych spraw, składa się z niewielkiej liczby powtarzających się kształtów. Zamówienie jest sprawdzane jednocześnie przez dwa działy, a potem idzie dalej; wniosek zostaje zatwierdzony albo odrzucony; jeśli nikt nie zareaguje w ciągu dwóch dni, wychodzi przypomnienie; jeśli zamówienie zostanie anulowane, płatność jest zwracana. Te kształty to **wzorce**: sprawdzone rozwiązania problemów, które pojawiają się wciąż na nowo. Ich znajomość oszczędza czas, bo modelujący, który rozpozna wzorzec, nie musi wymyślać rozwiązania, i poprawia jakość, bo znane rozwiązanie zostało już sprawdzone pod kątem błędów, które nowe najpewniej by powtórzyło.

## Skąd pochodzą wzorce

Najbardziej znany katalog wzorców procesów to dorobek **inicjatywy Workflow Patterns**, zapoczątkowanej około roku 2000 przez Wila van der Aalsta, Arthura ter Hofstede i ich współpracowników z Politechniki w Eindhoven i Queensland University of Technology. Ich celem nie była promocja jakiejś notacji, tylko porównanie ówczesnych systemów workflow. Zebrali sytuacje występujące w prawdziwych procesach, opisali każdą niezależnie od narzędzi, a potem sprawdzili, które systemy potrafią ją wyrazić.

Pierwszy katalog, opublikowany w 2003 roku, opisywał dwadzieścia wzorców przepływu sterowania. Poprawiona wersja z 2006 roku rozszerzyła go do ponad czterdziestu i doprecyzowała definicje. Obok wzorców przepływu sterowania inicjatywa opublikowała katalogi wzorców danych, o tym, jak dane są przekazywane i widoczne; wzorców zasobów, o tym, jak praca jest przydzielana ludziom; oraz wzorców obsługi wyjątków. Katalogi posłużyły do oceny wielu języków i produktów, w tym BPMN, i wpłynęły na kształt samego BPMN 2.0: kilka konstrukcji, takich jak bramka oparta na zdarzeniach i bramka złożona, istnieje głównie dlatego, że potrzebował ich jakiś wzorzec.

## Jak wzorce przekładają się na BPMN

Niektóre wzorce odpowiadają jeden do jednego elementowi BPMN. Rozgałęzienie równoległe to bramka równoległa; odroczony wybór to bramka oparta na zdarzeniach. Inne wymagają połączenia elementów, na przykład podprocesu ze zdarzeniem brzegowym do anulowania obszaru pracy. Kilka nie ma bezpośredniego odpowiednika i trzeba je przybliżać, zwykle warunkami na danych. Strony tego rozdziału pokazują dla każdego wzorca konstrukcję BPMN, która wyraża go najlepiej, omawiają alternatywy i mówią, gdzie konstrukcja jest słaba.

Oryginalny katalog opisuje wzorce abstrakcyjnie, nazwami takimi jak „Structured Synchronizing Merge” czy „Cancelling Partial Join”. Nazwy są precyzyjne, ale nie zawsze intuicyjne. Strony używają ich tam, gdzie pomaga to znaleźć wzorzec w literaturze, ale skupiają się na tym, co wzorzec robi i kiedy jest potrzebny.

## Strony tego rozdziału

Rozdział zaczyna się od wzorców przepływu sterowania z katalogu, w kolejności trudności: [podstawowe wzorce przepływu](/pl/knowledge/bpmn/patterns/basic-control-flow/), z sekwencją, ścieżkami równoległymi i wyborami; [zaawansowane rozgałęzienia i synchronizacja](/pl/knowledge/bpmn/patterns/advanced-branching/), z wyborem wielokrotnym, dyskryminatorami i częściowymi scaleniami; [wzorce wielu instancji](/pl/knowledge/bpmn/patterns/multiple-instances/); oraz [wzorce stanu i anulowania](/pl/knowledge/bpmn/patterns/state-and-cancellation/), z odroczonym wyborem, kamieniami milowymi i anulowaniem czynności, obszarów i całych przypadków.

Potem przechodzi do wzorców praktycznych, które spotyka każdy projektant procesów, niezależnie od katalogu: [czas](/pl/knowledge/bpmn/patterns/time/), z terminami, przypomnieniami i limitami czasu; [zatwierdzanie i zasada czterech oczu](/pl/knowledge/bpmn/patterns/approvals/); [komunikacja i korelacja](/pl/knowledge/bpmn/patterns/messaging/); [kompensacja i saga](/pl/knowledge/bpmn/patterns/saga/), dla długotrwałych transakcji rozproszonych; oraz [obsługa wyjątków](/pl/knowledge/bpmn/patterns/exceptions/).

## Jak czytać stronę z wzorcem

Każdy wzorzec jest opisany w tej samej kolejności: problem, który rozwiązuje, rozwiązanie w BPMN, diagram tam, gdzie pomaga, oraz warianty i pułapki. Tam, gdzie zachowanie silników ma znaczenie dla wzorca, krótka notka mówi, jak radzą sobie z nim Camunda 7 i Camunda 8. Wzorzec to punkt wyjścia, a nie szablon do bezmyślnego kopiowania: prawdziwy proces często łączy kilka wzorców, a sztuka polega na tym, by rozpoznać które i złożyć je razem bez łamania reguł opisanych w rozdziale o [semantyce wykonania](/pl/knowledge/bpmn/execution/token-game/).

## Źródła

- [Inicjatywa Workflow Patterns](http://www.workflowpatterns.com/), z katalogami wzorców przepływu sterowania, danych, zasobów i obsługi wyjątków
- [Workflow Patterns: wzorce przepływu sterowania](http://www.workflowpatterns.com/patterns/control/)
- [OMG: specyfikacja BPMN 2.0.2](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN)
