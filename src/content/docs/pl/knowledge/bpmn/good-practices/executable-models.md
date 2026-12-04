---
title: "Modelowanie pod automatyzację"
description: "Co zmienia się, gdy model BPMN ma być wykonywany przez silnik: jawne czekanie i granice transakcji, idempotentne kroki, dane i korelacja, ścieżki błędów, wersjonowanie i współistnienie działających instancji."
sidebar:
  order: 4
---

Model rysowany po to, by wyjaśnić proces, i model, który ma wykonywać silnik, wyglądają podobnie, ale odpowiadają na inne pytania. Pierwszy musi być zrozumiały dla ludzi; drugi musi być też jednoznaczny dla maszyny i musi działać, gdy biegną tysiące instancji, systemy zawodzą, a sam model się zmienia. Ta strona opisuje, o czym musi myśleć modelujący, gdy model ma się wykonywać, niezależnie od konkretnego silnika. Szczegóły Camundy 7 i Camundy 8 opisują notki przy poszczególnych elementach w całej tej bazie wiedzy.

## Każdy krok musi być czymś, co silnik robi albo na co czeka

W modelu opisowym „Omów ofertę z klientem” to całkiem dobre zadanie. W modelu wykonywalnym każde zadanie musi być jedną z kilku rzeczy: czymś, co silnik robi sam, na przykład wywołaniem usługi albo uruchomieniem skryptu; czymś, co przekazuje człowiekowi i na co czeka, czyli zadaniem użytkownika; albo czymś, na co czeka z zewnątrz, komunikatem, timerem albo sygnałem. Kroki, które dzieją się poza wiedzą silnika, jak rozmowa telefoniczna, albo są reprezentowane przez zadanie użytkownika, w którym ktoś zapisuje wynik, albo zostają pominięte w modelu wykonywalnym.

Przez to modele wykonywalne są często w niektórych miejscach krótsze od opisowych, bo znikają kroki czysto ręczne, a w innych dłuższe, bo czekania, ponowienia i ścieżki błędów, które były domyślne, stają się jawne.

## Czekanie jest jawne

Silnik robi dokładnie to, co mówi model. Jeśli proces musi czekać na dokument, odpowiedź albo termin, model musi zawierać to czekanie: zadanie odbioru, zdarzenie przechwytujące, timer, bramkę opartą na zdarzeniach. A każde czekanie na coś, nad czym silnik nie ma kontroli, powinno mieć wyjście, zwykle timer, bo inaczej zgubiony komunikat zamienia się w instancję, która czeka w nieskończoność. Szczegóły, w tym problem komunikatu, który przychodzi, zanim proces zacznie na niego czekać, opisuje strona o [wzorcach komunikacji](/pl/knowledge/bpmn/patterns/messaging/).

## Granice transakcji i utrwalanie stanu

Silnik nie zapisuje stanu instancji po każdym elemencie. Przechodzi od jednego stanu oczekiwania do następnego w jednym kroku i zapisuje stan, gdy dochodzi do czekania, zadania użytkownika, zdarzenia odbioru, timera albo kroku oznaczonego jako asynchroniczny. Jeśli coś zawiedzie pomiędzy, silnik wraca do ostatniego zapisanego stanu i próbuje od niego ponownie.

Dla modelującego wynikają z tego dwie konsekwencje. Po pierwsze, kroki między dwoma stanami oczekiwania mogą zostać wykonane więcej niż raz, więc muszą być bezpieczne do powtórzenia. Po drugie, rozmieszczenie tych granic decyduje o tym, co jest ponawiane po awarii i co widzi operator. Większość silników pozwala jawnie dodawać takie granice, a decyzja, gdzie je umieścić, jest częścią projektowania modelu wykonywalnego.

## Idempotencja

Ponieważ kroki mogą się powtarzać, po ponowieniu, restarcie albo nieudanym potwierdzeniu, każdy krok, który coś zmienia poza silnikiem, powinien być idempotentny: wykonanie go dwa razy powinno mieć ten sam skutek co jednokrotne. Usługa płatności, która rozpoznaje powtórzone żądanie po identyfikatorze, rezerwacja, którą najpierw się wyszukuje, a dopiero potem tworzy, komunikat, którego duplikat odbiorca ignoruje: każde z nich zamienia przypadkowe powtórzenie w nieszkodliwe. Idempotencję taniej jest zaprojektować od początku niż dodawać po pierwszym podwójnym obciążeniu karty.

## Dane: tylko tyle, ile trzeba

Wykonywalny proces niesie dane w zmiennych, a każda zmienna jest przechowywana razem z instancją. Dobry model wykonywalny trzyma w procesie tylko dane potrzebne do kierowania przepływem i korelacji, takie jak identyfikatory, kwoty i decyzje, a dokumenty i duże rekordy zostawia w systemach, które są ich właścicielami, odwołując się do nich po identyfikatorze. Dzięki temu instancje są małe, nie powstają kopie, które się dezaktualizują, a silnik przechowuje mniej danych osobowych.

Każda wartość używana w warunku bramki musi istnieć w chwili, gdy proces do bramki dociera. Warunki odwołujące się do brakujących zmiennych należą do najczęstszych błędów modeli wykonywalnych w czasie działania.

## Korelacja

Każdy komunikat, który trafia do działającej instancji, musi zostać do niej dopasowany, a każde zdarzenie startowe komunikatu musi unikać tworzenia duplikatów. Klucz korelacji, zwykle identyfikator biznesowy, na przykład numer zamówienia, należy wybrać wcześnie i umieszczać w każdym komunikacie. Zmiana klucza w środku procesu albo użycie wartości, która nie jest unikalna, prowadzi do komunikatów, które trafiają do złej instancji albo do żadnej.

## Ścieżki błędów

Model opisowy może pominąć wyjątki, żeby obraz był czytelny; model wykonywalny nie może. Każdy krok, który może się nie powieść w sensie biznesowym, potrzebuje jawnej ścieżki dla tego niepowodzenia, a model musi odróżniać błędy biznesowe, obsługiwane w przepływie, od awarii technicznych, obsługiwanych ponowieniami i incydentami. Rozróżnienie szczegółowo opisuje strona o [obsłudze wyjątków](/pl/knowledge/bpmn/patterns/exceptions/).

## Wersjonowanie i działające instancje

Proces wykonywalny zmienia się w czasie, ale jego działające instancje nie znikają, gdy się zmienia. Gdy wdrażana jest nowa wersja, instancje uruchomione na starej zwykle biegną na niej dalej, a nowe instancje startują na nowej. Przez jakiś czas, czasem przez miesiące, kilka wersji działa obok siebie. Modelujący powinien więc zakładać, że każda zmiana będzie współistnieć ze starszymi instancjami, i projektować zmiany odpowiednio: stare instancje nie powinny wymagać nowych komunikatów i zmiennych, a usunięte elementy mogą być wciąż w użyciu.

Przeniesienie działających instancji do nowej wersji, czyli migracja, jest w większości silników możliwe, ale wymaga, by każdy aktywny element starej wersji dało się odwzorować na element nowej. Stabilne identyfikatory elementów bardzo to ułatwiają, co jest jednym z powodów, by od początku nadawać elementom znaczące identyfikatory i ich nie zmieniać.

## Testy

Model wykonywalny jest kodem i zasługuje na testy. Najcenniejsze testy prowadzą instancję przez każdą ścieżkę modelu, szczęśliwą i każdą wyjątkową, z zewnętrznymi usługami zastąpionymi atrapami, i sprawdzają, czy kończy się tam, gdzie powinna. Takie testy wyłapują problemy strukturalne opisane na stronie o [poprawności](/pl/knowledge/bpmn/execution/soundness/) na długo przed tym, zanim trafią na produkcję.

## Źródła

- [OMG: specyfikacja BPMN 2.0.2](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), rozdział Execution Semantics i rozdział o zgodności dotyczący zgodności wykonania procesów
- [Dokumentacja Camunda 8: migracja instancji procesu](https://docs.camunda.io/docs/components/concepts/process-instance-migration/)
