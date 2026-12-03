---
title: "Zdarzenia wielokrotne i równoległe wielokrotne"
description: "Jak zdarzenia wielokrotne łączą kilka wyzwalaczy albo rezultatów w jednym symbolu, jak zdarzenie równoległe wielokrotne czeka na wszystkie z nich i dlaczego rzadko używa się ich w modelach wykonywalnych."
sidebar:
  order: 21
---

Ostatnie dwa typy zdarzeń nie dodają nowych wyzwalaczy. Łączą istniejące. Zdarzenie **wielokrotne** (multiple), oznaczone pięciokątem, oznacza kilka wyzwalaczy albo kilka rezultatów naraz. Zdarzenie **równoległe wielokrotne** (parallel multiple), oznaczone znakiem plus, oznacza kilka wyzwalaczy, które muszą wystąpić wszystkie. Oba są częścią specyfikacji i przydają się w modelach opisowych, ale należą do najsłabiej obsługiwanych elementów w silnikach.

## Łapiące zdarzenia wielokrotne: dowolny z kilku wyzwalaczy

Łapiące zdarzenie wielokrotne, z pustym pięciokątem, ma dwie albo więcej definicji zdarzeń, na przykład komunikat i sygnał albo komunikat i czas. Występuje, gdy wystąpi którakolwiek z nich. Może być zdarzeniem początkowym, pośrednim zdarzeniem łapiącym, zdarzeniem brzegowym w obu wariantach albo zdarzeniem początkowym podprocesu zdarzeniowego.

Weźmy proces reklamacji, który może uruchomić list od klienta albo zgłoszenie z infolinii. Zamiast dwóch zdarzeń początkowych modelujący może narysować jedno wielokrotne zdarzenie początkowe „Reklamacja otrzymana”, które obejmuje oba wyzwalacze. Diagram jest bardziej zwarty, ale czytelnik nie widzi już, jakie są wyzwalacze, dopóki nie zajrzy we właściwości zdarzenia. To główna słabość zdarzeń wielokrotnych: pięciokąt mówi „kilka rzeczy”, ale nie mówi których.

## Zdarzenia równoległe wielokrotne: wszystkie z kilku wyzwalaczy

Zdarzenie równoległe wielokrotne, z pustym znakiem plus, też ma dwie albo więcej definicji zdarzeń, ale występuje dopiero wtedy, gdy wystąpiły wszystkie. Istnieje tylko jako zdarzenie łapiące: jako zdarzenie początkowe, pośrednie zdarzenie łapiące, zdarzenie brzegowe i zdarzenie początkowe podprocesu zdarzeniowego.

Najbardziej znanym zastosowaniem jest problem opisany na stronie o [zdarzeniach początkowych](/pl/knowledge/bpmn/events/start-events/): proces, który ma się zacząć dopiero wtedy, gdy nadeszły i zamówienie, i płatność. Równoległe wielokrotne zdarzenie początkowe wyraża dokładnie to. Praktyczna trudność polega na tym, że silnik musi zapamiętać pierwszy wyzwalacz, czekając na drugi, i zdecydować, który pierwszy wyzwalacz należy do którego drugiego. Dla zdarzenia początkowego to problem korelacji bez instancji, z którą można by korelować. Dlatego większość silników go nie obsługuje i dlatego częstszym rozwiązaniem jest uruchomienie procesu jednym zdarzeniem i czekanie na drugie zdarzeniem pośrednim.

## Rzucające zdarzenia wielokrotne: kilka rezultatów naraz

Rzucające zdarzenie wielokrotne, z wypełnionym pięciokątem, wykonuje wszystkie swoje definicje zdarzeń: na przykład wysyła komunikat i rozgłasza sygnał. Może być pośrednim zdarzeniem rzucającym albo zdarzeniem końcowym. Nie ma rzucającego zdarzenia równoległego wielokrotnego, bo przy rzucaniu nie ma różnicy między „którekolwiek” a „wszystkie”: zdarzenie rzucające zawsze wykonuje wszystkie swoje rezultaty.

W większości przypadków dwa zdarzenia rzucające jedno po drugim albo zdarzenie rzucające, a po nim zdarzenie końcowe, są czytelniejsze niż jedno zdarzenie wielokrotne. Pięciokąt ukrywa, co jest wysyłane; dwa osobne symbole to pokazują.

## Zdarzenia wielokrotne czy kilka osobnych elementów

Dla każdego użycia zdarzenia wielokrotnego istnieje alternatywa złożona tylko z prostych zdarzeń i zwykle jest łatwiejsza w czytaniu:

Kilka zdarzeń początkowych zamiast wielokrotnego zdarzenia początkowego. Każde samodzielnie tworzy instancje, co robi też wielokrotne zdarzenie początkowe.

Kilka zdarzeń brzegowych zamiast wielokrotnego zdarzenia brzegowego. Każde może mieć własną ścieżkę, co i tak często się przydaje, bo różne wyzwalacze zwykle wymagają różnej obsługi.

Bramka oparta na zdarzeniach z kilkoma zdarzeniami łapiącymi zamiast wielokrotnego pośredniego zdarzenia łapiącego. Czeka na to, co przyjdzie pierwsze, i pokazuje każdą możliwość jawnie.

Dwa zdarzenia rzucające po kolei zamiast wielokrotnego zdarzenia rzucającego.

Zdarzenie wielokrotne pozostaje przydatne w ogólnych modelach opisowych, w których chodzi o powiedzenie „to można uruchomić na kilka sposobów” bez wchodzenia w szczegóły. Gdy model ma być czytany dokładnie albo wykonywany, zwykle lepiej zastąpić je jawnymi elementami.

:::note[Jak to obsługują silniki]
Zdarzenia wielokrotne i równoległe wielokrotne rzadko są obsługiwane w wykonaniu. Ani Camunda 7, ani Camunda 8 nie wykonuje ich, więc model wykonywalny musi korzystać z opisanych wyżej alternatyw. Przed ich użyciem sprawdź pokrycie BPMN w swoim silniku.
:::

## Źródła

- [OMG: specyfikacja BPMN 2.0.2](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), typy zdarzeń wielokrotnych i równoległych wielokrotnych (Multiple, Parallel Multiple) w rozdziale o zdarzeniach oraz tabele wyzwalaczy dla każdego miejsca
