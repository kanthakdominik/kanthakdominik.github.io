---
title: "BPMN"
description: "Baza wiedzy o BPMN 2.0 jako niezależnym od dostawcy standardzie: historia, elementy, semantyka wykonania, wzorce i dobre praktyki."
sidebar:
  order: 0
  label: "Przegląd"
---

Ta część strony to baza wiedzy o BPMN 2.0, czyli o notacji do modelowania procesów biznesowych opracowanej przez Object Management Group (OMG). Opisuję tu sam standard, a nie konkretny produkt. Jeśli coś działa w Camundzie, Flowable czy innym silniku inaczej, niż mówi specyfikacja, zaznaczam to w osobnej ramce, ale główny tekst zawsze dotyczy tego, co BPMN definiuje sam z siebie. Dzięki temu wiedza z tej sekcji przydaje się niezależnie od tego, w jakim narzędziu modelujesz i na jakim silniku uruchamiasz procesy.

## Dla kogo jest ta sekcja

Piszę z myślą o dwóch grupach czytelników. Pierwsza to analitycy i osoby z biznesu, którzy rysują procesy po to, żeby je zrozumieć, opisać i poprawić. Dla nich najważniejsze jest to, co znaczy każdy symbol i jak zbudować diagram, który inni przeczytają tak samo. Druga grupa to programiści i architekci, którzy procesy automatyzują. Oni potrzebują dodatkowo dokładnej wiedzy o tym, jak model się zachowuje w trakcie wykonania: kiedy powstaje instancja, dokąd idzie token po bramce, co dzieje się z pracą w toku, gdy przyjdzie zdarzenie przerywające. Większość stron jest napisana tak, żeby obie grupy wyniosły z nich coś dla siebie: najpierw znaczenie biznesowe, potem semantyka wykonania.

## Jak czytać tę bazę wiedzy

Rozdziały ułożyłem w kolejności, w której najłatwiej się uczyć. Jeśli zaczynasz od zera, czytaj je po kolei. Jeśli znasz już BPMN i szukasz konkretnej odpowiedzi, każda strona jest napisana tak, żeby dało się ją przeczytać osobno, a powiązane pojęcia są podlinkowane.

Rozdział **Wprowadzenie** wyjaśnia, skąd BPMN się wziął, jaki problem rozwiązuje, jakie rodzaje diagramów definiuje, jak wygląda plik `.bpmn` od środka i czym BPMN różni się od innych notacji. Zaczynasz od [historii BPMN](/pl/knowledge/bpmn/introduction/history/), a potem przechodzisz przez [cel notacji](/pl/knowledge/bpmn/introduction/purpose/), [poziomy modelowania i klasy zgodności](/pl/knowledge/bpmn/introduction/modelling-levels/), [rodzaje diagramów](/pl/knowledge/bpmn/introduction/diagram-types/), [metamodel i format XML](/pl/knowledge/bpmn/introduction/metamodel-xml/) oraz [porównanie z innymi notacjami](/pl/knowledge/bpmn/introduction/related-notations/).

Rozdział **Podstawy** wprowadza pojęcia, na których opiera się cała reszta: [proces, definicję i instancję](/pl/knowledge/bpmn/fundamentals/process-and-instance/), [mapę rodzin elementów](/pl/knowledge/bpmn/fundamentals/element-families/), [przepływ sekwencji](/pl/knowledge/bpmn/fundamentals/sequence-flow/) i [token](/pl/knowledge/bpmn/fundamentals/tokens/), a na koniec pokazuje, [jak czytać diagram](/pl/knowledge/bpmn/fundamentals/reading-a-diagram/) krok po kroku.

Rozdział **Zdarzenia** zaczyna się od [przeglądu](/pl/knowledge/bpmn/events/), który pokazuje, jak czytać kółko na diagramie i który wyzwalacz może wystąpić w którym miejscu, a potem opisuje zdarzenia według ich miejsca w procesie: [zdarzenia początkowe](/pl/knowledge/bpmn/events/start-events/), [pośrednie](/pl/knowledge/bpmn/events/intermediate-events/), [brzegowe](/pl/knowledge/bpmn/events/boundary-events/) i [końcowe](/pl/knowledge/bpmn/events/end-events/). Druga część rozdziału ma osobną stronę dla każdego wyzwalacza: [zdarzenia puste](/pl/knowledge/bpmn/events/none-events/), [komunikatu](/pl/knowledge/bpmn/events/message-events/), [czasowe](/pl/knowledge/bpmn/events/timer-events/), [błędu](/pl/knowledge/bpmn/events/error-events/), [eskalacji](/pl/knowledge/bpmn/events/escalation-events/), [anulowania](/pl/knowledge/bpmn/events/cancel-events/), [kompensacji](/pl/knowledge/bpmn/events/compensation-events/), [warunkowe](/pl/knowledge/bpmn/events/conditional-events/), [łącznika](/pl/knowledge/bpmn/events/link-events/), [sygnału](/pl/knowledge/bpmn/events/signal-events/), [zakończenia](/pl/knowledge/bpmn/events/terminate-events/) i [wielokrotne](/pl/knowledge/bpmn/events/multiple-events/).

Rozdział **Czynności** zaczyna się od [przeglądu](/pl/knowledge/bpmn/activities/) zadań, podprocesów, czynności wywołania, znaczników i cyklu życia czynności, a potem opisuje każdy typ zadania: [zadanie ogólne](/pl/knowledge/bpmn/activities/abstract-task/), [zadania użytkownika i ręczne](/pl/knowledge/bpmn/activities/user-and-manual-task/), [zadanie usługi](/pl/knowledge/bpmn/activities/service-task/), [zadania wysyłania i odbioru](/pl/knowledge/bpmn/activities/send-and-receive-task/), [zadanie skryptu](/pl/knowledge/bpmn/activities/script-task/) i [zadanie reguły biznesowej](/pl/knowledge/bpmn/activities/business-rule-task/). Druga część opisuje [podproces osadzony](/pl/knowledge/bpmn/activities/embedded-subprocess/), [podproces zdarzeniowy](/pl/knowledge/bpmn/activities/event-subprocess/), [podproces transakcyjny](/pl/knowledge/bpmn/activities/transaction-subprocess/), [podproces ad hoc](/pl/knowledge/bpmn/activities/ad-hoc-subprocess/), [czynność wywołania](/pl/knowledge/bpmn/activities/call-activity/), [pętle](/pl/knowledge/bpmn/activities/loops/), [czynności wielu instancji](/pl/knowledge/bpmn/activities/multi-instance/) i [czynność kompensującą](/pl/knowledge/bpmn/activities/compensation-activity/).

Rozdział **Bramki** zaczyna się od [przeglądu](/pl/knowledge/bpmn/gateways/) rozgałęziania, scalania i zasad używania bramek, a potem opisuje bramki [wykluczającą](/pl/knowledge/bpmn/gateways/exclusive/), [równoległą](/pl/knowledge/bpmn/gateways/parallel/), [włączającą](/pl/knowledge/bpmn/gateways/inclusive/), [opartą na zdarzeniach](/pl/knowledge/bpmn/gateways/event-based/) i [złożoną](/pl/knowledge/bpmn/gateways/complex/) oraz [rozgałęzianie i scalanie bez bramek](/pl/knowledge/bpmn/gateways/implicit-flows/).

Rozdział **Uczestnicy i współpraca** opisuje [pule i uczestników](/pl/knowledge/bpmn/collaboration/pools/), [tory](/pl/knowledge/bpmn/collaboration/lanes/) i [przepływ komunikatów](/pl/knowledge/bpmn/collaboration/message-flow/), a potem łączy je w pełny przykład na stronie [diagramy współpracy w praktyce](/pl/knowledge/bpmn/collaboration/collaboration-diagrams/).

Rozdział **Dane i artefakty** zaczyna się od [przeglądu](/pl/knowledge/bpmn/data/) tego, co standard mówi o danych, a potem opisuje [obiekty danych](/pl/knowledge/bpmn/data/data-objects/), [wejścia i wyjścia danych](/pl/knowledge/bpmn/data/data-io/), [magazyny danych](/pl/knowledge/bpmn/data/data-stores/), [asocjacje danych i właściwości](/pl/knowledge/bpmn/data/data-associations/) oraz [artefakty](/pl/knowledge/bpmn/data/artifacts/).

Rozdział **Semantyka wykonania** zbiera reguły z wcześniejszych rozdziałów w jeden obraz tego, jak działa proces. Opisuje [grę w tokeny](/pl/knowledge/bpmn/execution/token-game/), [rozpoczęcie i zakończenie instancji](/pl/knowledge/bpmn/execution/instance-lifecycle/), [cykl życia czynności](/pl/knowledge/bpmn/execution/activity-lifecycle/), [zakresy i propagację zdarzeń](/pl/knowledge/bpmn/execution/scopes-and-propagation/), [kompensację i transakcje](/pl/knowledge/bpmn/execution/compensation-and-transactions/) oraz na koniec [poprawność](/pl/knowledge/bpmn/execution/soundness/), czyli pytanie, czy model w ogóle może działać.

Rozdział **Choreografie i konwersacje** przechodzi do widoków, które opisują współpracę niezależnych stron bez pokazywania ich procesów wewnętrznych: [choreografii](/pl/knowledge/bpmn/choreography/choreography-diagrams/), [podchoreografii i bramek w choreografii](/pl/knowledge/bpmn/choreography/sub-choreography/), [konwersacji](/pl/knowledge/bpmn/choreography/conversation-diagrams/) oraz, ponieważ narzędzia prawie ich nie wspierają, [choreografii w praktyce](/pl/knowledge/bpmn/choreography/in-practice/).

Kolejne rozdziały są w przygotowaniu i będą pojawiać się po jednym: **Wzorce**, **Dobre praktyki** oraz **Złe praktyki i antywzorce**, w których każdy problem jest pokazany na parze diagramów: źle i dobrze.

Na końcu sekcji jest [słownik](/pl/knowledge/bpmn/glossary/), który zestawia angielskie terminy ze specyfikacji z polskimi odpowiednikami używanymi na tej stronie. Słownik rośnie razem z kolejnymi rozdziałami.

## Kilka zasad, których się trzymam

Wszystkie teksty piszę od zera, własnymi słowami. Fakty sprawdzam w specyfikacji OMG i w innych źródłach pierwotnych, a na końcu każdej strony podaję linki do tych źródeł, zamiast je przepisywać. Diagramy na stronach są rysowane specjalnie dla tej bazy wiedzy i można je powiększać, przesuwać oraz pobrać jako plik `.bpmn`, żeby otworzyć je we własnym modelerze.

Przy nazwach elementów używam polskich terminów, które są przyjęte wśród praktyków, a przy pierwszym wystąpieniu podaję też termin angielski, bo to on występuje w specyfikacji, w narzędziach i w pliku XML. Tam, gdzie polski odpowiednik brzmiałby sztucznie albo nikt go nie używa, zostawiam angielską nazwę.
