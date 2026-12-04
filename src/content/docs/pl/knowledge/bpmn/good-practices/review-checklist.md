---
title: "Lista kontrolna przeglądu modelu"
description: "Pytania, które warto zadać przy każdym przeglądzie modelu BPMN, pogrupowane według celu, czytelności, struktury, zdarzeń i danych, współpracy i wykonania, z uzasadnieniem każdego pytania."
sidebar:
  order: 5
---

Przegląd przez drugą osobę to najskuteczniejszy sposób na ulepszenie modelu procesu. Autor wie, co model ma mówić, więc tak go czyta; recenzent czyta to, co model mówi naprawdę. Ta strona zbiera pytania, które warto zadać przy każdym przeglądzie. Każdemu towarzyszy krótkie uzasadnienie, bo lista kontrolna jest użyteczna tylko wtedy, gdy recenzent rozumie, dlaczego każdy punkt ma znaczenie, i potrafi ocenić, kiedy go nie stosować.

## Cel i odbiorcy

**Czy jest jasne, dla kogo jest model i na jakie pytanie odpowiada?** Model bez określonego celu bywa zbyt szczegółowy dla jednych czytelników i zbyt ogólny dla innych. To cel decyduje o właściwym poziomie szczegółu, jak opisuje strona o [dekompozycji](/pl/knowledge/bpmn/good-practices/decomposition/).

**Czy model zaczyna się i kończy tam, gdzie naprawdę zaczyna się i kończy proces?** Proces, który zaczyna się w środku rzeczywistej pracy albo kończy przed dostarczeniem wyniku, każe czytelnikowi zgadywać, co dzieje się wokół niego.

**Czy zakres modelu jest określony, a wszystko poza nim pokazane jako uczestnik zewnętrzny?** Praca wykonywana przez inne działy albo partnerów powinna być widoczna jako pule albo przepływy komunikatów, a nie po cichu zakładana.

## Czytelność

**Czy osoba spoza zespołu przeczyta model bez objaśnień?** To najważniejszy pojedynczy test i najłatwiejszy do przeprowadzenia: daj diagram koledze i poproś, żeby opowiedział historię.

**Czy czynności mają nazwy z czasownikiem i rzeczownikiem, zdarzenia nazwy stanów, bramki pytania, a ich przepływy odpowiedzi?** Konwencje wyjaśnia strona o [nazewnictwie](/pl/knowledge/bpmn/good-practices/naming/). Nazwy najtaniej poprawić i najczęściej są złe.

**Czy ścieżka szczęśliwa biegnie prostą linią od lewej do prawej?** Czytelnik powinien znaleźć zwykły przypadek na pierwszy rzut oka; konwencje opisuje strona o [układzie](/pl/knowledge/bpmn/good-practices/layout/).

**Czy są skrzyżowania, przepływy biegnące wstecz, choć nie są pętlami, albo etykiety oddalone od swoich elementów?** Każda z tych rzeczy kosztuje czytelnika uwagę i grozi błędnym odczytaniem.

**Czy diagram mieści się na jednym ekranie w czytelnym rozmiarze?** Jeśli nie, prawdopodobnie wymaga dekompozycji.

## Struktura i przepływ

**Czy każde rozgałęzienie jest zamknięte scaleniem tego samego typu?** Niedopasowane pary są źródłem dwóch klasycznych błędów strukturalnych, zakleszczenia i braku synchronizacji, opisanych na stronie o [poprawności](/pl/knowledge/bpmn/execution/soundness/).

**Czy każda bramka wykluczająca i włączająca ma przepływ domyślny albo warunki obejmujące każdy przypadek?** Bramka bez prawidłowej ścieżki zatrzymuje proces w czasie wykonania.

**Czy do każdego elementu da się dotrzeć i czy każda ścieżka może dotrzeć do końca?** Martwe elementy i ścieżki prowadzące donikąd zwykle wskazują na nieporozumienie albo zapomniany przypadek.

**Czy każda pętla ma niezawodne wyjście?** Pętle zależne od tego, że ktoś w końcu zdecyduje inaczej, mogą trwać w nieskończoność; limit rund albo czasu utrzymuje je w ryzach.

**Czy decyzje podejmują bramki, a pracę wykonują czynności?** Zadanie „Sprawdź, czy zaakceptowano”, a za nim nienazwana bramka, ukrywa decyzję; czynność, która w istocie jest tabelą decyzyjną, należy do zadania reguły biznesowej.

**Czy gra w tokeny została rozegrana dla nietypowych ścieżek, a nie tylko dla szczęśliwej?** Większość błędów mieszka na ścieżkach, którym autor przyglądał się najmniej. Technikę opisuje strona o [grze w tokeny](/pl/knowledge/bpmn/execution/token-game/).

## Zdarzenia i wyjątki

**Czy ważne wyjątki są zamodelowane i czy są to wyjątki biznesowe?** Model pokazujący tylko ścieżkę szczęśliwą opisuje proces, który nie istnieje. Ale awarii technicznych, takich jak niedostępne usługi, nie należy rysować wszędzie; należą do ponowień i monitoringu, jak opisuje strona o [obsłudze wyjątków](/pl/knowledge/bpmn/patterns/exceptions/).

**Czy każde czekanie na coś spoza procesu ma limit czasu?** Czekanie bez limitu zamienia zgubiony komunikat w instancję, która nigdy się nie kończy.

**Czy każdy typ zdarzenia jest właściwy?** Sygnał trafia do wszystkich; komunikat do jednego odbiorcy. Błąd kończy czynność; eskalacja nie musi. Użycie niewłaściwego zmienia zachowanie, a nie tylko wygląd.

**Czy przerywające i nieprzerywające zdarzenia brzegowe są użyte świadomie?** Różnica, ciągła albo przerywana obwódka, decyduje, czy praca toczy się dalej, i łatwo ją pomylić przez nieuwagę.

## Dane i współpraca

**Czy jest jasne, na jakich danych opiera się każda decyzja, i czy te dane są w tym miejscu dostępne?** Pytanie bramki, na które nie da się odpowiedzieć z obecnych danych, to ukryty krok ręczny.

**Czy przepływy sekwencji są użyte tylko wewnątrz puli, a przepływy komunikatów tylko między pulami?** Mieszanie ich łamie reguły notacji i, co ważniejsze, ukrywa, kto za co odpowiada.

**Czy tory reprezentują role, a nie osoby albo fazy?** Tory nazwane od faz procesu powielają to, co pokazuje już przepływ, i utrudniają zmiany diagramu.

## Wykonanie, jeśli model ma działać

**Czy każde zadanie jest czymś, co silnik robi, przekazuje człowiekowi albo na co czeka?** Kroki dziejące się poza wiedzą silnika albo potrzebują zadania użytkownika, by zapisać wynik, albo nie należą do modelu wykonywalnego.

**Czy kroki wywołujące inne systemy są bezpieczne do powtórzenia?** Ponowienia i restarty będą je powtarzać; strona o [modelowaniu pod automatyzację](/pl/knowledge/bpmn/good-practices/executable-models/) wyjaśnia, dlaczego idempotencja ma znaczenie.

**Czy jest jasne, jak korelowane są komunikaty, i czy klucz jest w każdym komunikacie?** Problemy z korelacją należą do najtrudniejszych do zdiagnozowania na produkcji.

**Czy identyfikatory elementów mają znaczące, stabilne wartości?** Pojawiają się w logach, kodzie i monitoringu, a ich późniejsza zmiana psuje migrację działających instancji.

**Czy testy obejmują każdą ścieżkę modelu?** Model wykonywalny jest kodem, a ścieżki, które nie są testowane, to te, które zawiodą.

## Jak korzystać z listy

Nie każde pytanie dotyczy każdego modelu: przegląd na wysokim poziomie nie potrzebuje limitów czasu, a model opisowy nie potrzebuje idempotentnych kroków. Lista kontrolna to zestaw podpowiedzi, a nie formularz do wypełnienia. Używana regularnie zmienia sposób, w jaki modele powstają od początku, i tam przynosi najwięcej pożytku.

## Źródła

- [Jan Mendling, Hajo Reijers i Wil van der Aalst: Seven process modeling guidelines (7PMG)](https://doi.org/10.1016/j.infsof.2009.08.004), Information and Software Technology, 2010
- [bpmnlint](https://github.com/bpmn-io/bpmnlint), biblioteka automatycznych reguł sprawdzających modele BPMN, z których kilka odpowiada pytaniom z tej listy
