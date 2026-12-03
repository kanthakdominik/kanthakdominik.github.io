---
title: "Zadanie ogólne"
description: "Zadanie bez typu: co oznacza, kiedy pozostawienie typu otwartym jest właściwym wyborem, a kiedy ukrywa informacje potrzebne czytelnikowi."
sidebar:
  order: 1
---

Zadanie ogólne to zwykły zaokrąglony prostokąt z nazwą i bez ikony. Specyfikacja nazywa je po prostu zadaniem (task), czasem zadaniem pustym (none task); w narzędziach często występuje jako „zadanie” albo „zadanie nieokreślone”. Od tej czynności zaczyna się większość diagramów, a w wielu modelach opisowych jest to jedyny używany rodzaj czynności. Ta strona wyjaśnia, co ono mówi, czego celowo nie mówi i kiedy to dobrze, a kiedy źle.

## Co mówi zadanie ogólne

Zadanie ogólne mówi, że w tym miejscu procesu wykonywana jest pewna praca, i nadaje jej nazwę. Nie mówi nic o tym, jak praca jest wykonywana: czy robi ją człowiek z pomocą systemu, człowiek ręcznie, sam system, czy wysyłany jest komunikat. Specyfikacja opisuje je jako zadanie, którego typ nie jest zdefiniowany, a silnik nie ma żadnej instrukcji, jak je wykonać.

To nie jest wada. Model zawsze pomija jakieś szczegóły, a sposób wykonania kroku jest często jednym ze szczegółów nieistotnych dla celu diagramu. Mapa procesów na spotkanie zarządu, pierwsze warsztaty z biznesem albo diagram, który wyjaśnia nowym pracownikom kolejność pracy, nie muszą wiedzieć, które kroki są zautomatyzowane.

## Kiedy zadanie ogólne jest właściwym wyborem

Zadanie ogólne jest właściwym wyborem w modelach opisowych, w których celem jest pokazanie przebiegu pracy i odpowiedzialności. Jego neutralność tu pomaga. Czytelnicy z biznesu nie zatrzymują się, żeby zastanawiać się, co oznaczają małe zębatki w rogu, a dyskusja pozostaje przy tym, co jest robione i w jakiej kolejności.

Jest też właściwym wyborem, gdy sposób wykonania kroku nie został jeszcze ustalony. Na początku projektu często nie wiadomo, czy sprawdzenie będzie robił urzędnik, czy silnik reguł. Oznaczenie go jako zadania użytkownika sugerowałoby decyzję, której nie podjęto. Pozostawienie go ogólnym uczciwie mówi, że pytanie jest otwarte.

## Kiedy ukrywa informacje

W miarę jak model zmierza ku poziomowi analitycznemu albo wykonywalnemu, zadanie ogólne staje się słabością. Różnica między pracą człowieka a pracą systemu to jeden z najważniejszych faktów o kroku. Wpływa na to, jak długo krok trwa, ile kosztuje, jak może się nie udać i kto musi być dostępny. Diagram, w którym każdy krok jest ogólny, ukrywa to wszystko. Czytelnik, który widzi „Sprawdź historię kredytową”, nie wie, czy proces czeka na człowieka, czy dostaje odpowiedź w milisekundach.

Dobrą zasadą jest nadawać typ każdemu zadaniu, którego sposób wykonania jest znany i ważny dla czytelnika. W modelu analitycznym oznacza to zwykle wszystkie zadania. W modelu opisowym może oznaczać tylko te, w których typ jest sednem, na przykład żeby pokazać, które kroki są zautomatyzowane.

## Zadania ogólne w modelach wykonywalnych

W modelu wykonywalnym zadanie ogólne nie ma implementacji, więc silnik nie ma czego wykonać. Większość silników traktuje je jako przejście: token wchodzi do zadania i natychmiast z niego wychodzi. Czasem używa się tego celowo, jako miejsca na coś w niedokończonym modelu albo jako kroku, który tylko oznacza stan, choć puste zdarzenie pośrednie robi to zwykle czytelniej. Zadanie ogólne pozostawione przez pomyłkę w modelu produkcyjnym, w miejscu, gdzie miała być prawdziwa praca, to błąd, którego żaden komunikat nie ujawni: krok zostanie po prostu pominięty.

:::note[Jak to obsługują silniki]
Camunda 7 i Camunda 8 traktują zadanie ogólne jako czynność przejściową, która kończy się natychmiast. Można do niego nadal przypiąć słuchacze wykonania (execution listeners) albo podobne mechanizmy, ale jeśli krok oznacza prawdziwą pracę, powinien dostać właściwy typ zadania.
:::

## Częste błędy

Pierwszym błędem jest model analityczny, w którym każdy krok jest ogólny, przez co czytelnik nie odróżni ludzi od systemów. Drugim jest sytuacja odwrotna: model opisowy dla czytelników z biznesu pełen ikon zadań, o które nikt nie prosił. Trzecim jest zadanie ogólne w modelu wykonywalnym, które miało coś robić. Czwartym jest używanie zadania ogólnego do przedstawienia stanu („Zamówienie zatwierdzone”), co jest zadaniem zdarzenia.

## Źródła

- [OMG: specyfikacja BPMN 2.0.2](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), podrozdział o zadaniu (Task) i definicja typów zadań
