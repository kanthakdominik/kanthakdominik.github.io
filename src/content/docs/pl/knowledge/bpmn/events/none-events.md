---
title: "Zdarzenia puste"
description: "Zdarzenia bez wyzwalacza i bez rezultatu: puste zdarzenie początkowe, puste zdarzenie pośrednie jako kamień milowy i puste zdarzenie końcowe oraz to, kiedy każde z nich jest właściwym wyborem."
sidebar:
  order: 10
---

Zdarzenie puste (none) to zdarzenie bez ikony wewnątrz kółka. Nie definiuje wyzwalacza i nie wytwarza żadnego rezultatu opisanego w modelu. To najprostsze zdarzenie w BPMN i zarazem najczęstsze: niemal każdy diagram zawiera przynajmniej jedno puste zdarzenie początkowe albo puste zdarzenie końcowe. W niektórych książkach i narzędziach nazywa się je zdarzeniem zwykłym albo nieokreślonym. Ta strona otwiera drugą część rozdziału, w której każdy typ wyzwalacza ma własną stronę, i zaczyna od przypadku, w którym wyzwalacza nie ma wcale.

## Gdzie może wystąpić zdarzenie puste

Zdarzenie puste może stać w trzech miejscach: jako zdarzenie początkowe, jako pośrednie zdarzenie rzucające na ścieżce procesu i jako zdarzenie końcowe. Nie może być pośrednim zdarzeniem łapiącym ani zdarzeniem brzegowym i nie może uruchamiać podprocesu zdarzeniowego. Powód jest we wszystkich tych przypadkach ten sam. Zdarzenie łapiące na coś czeka, a zdarzenie bez wyzwalacza nie miałoby na co czekać, więc albo nie wystąpiłoby nigdy, albo natychmiast, i żadna z tych możliwości nie ma sensu.

## Puste zdarzenie początkowe

Puste zdarzenie początkowe mówi, że proces się zaczyna, ale nie mówi, co go uruchamia. To nie jest słabość modelu. Bardzo często wyzwalacz leży poza tym, co diagram ma pokazać: urzędnik otwiera formularz i klika „rozpocznij”, inny system wywołuje silnik przez jego interfejs programistyczny albo proces jest wywoływany z procesu nadrzędnego przez czynność wywołania (call activity). W każdym z tych przypadków model nie musi znać szczegółów.

Jest jedno miejsce, w którym puste zdarzenie początkowe jest nie tylko dozwolone, ale wymagane: wnętrze osadzonego podprocesu. Podproces zaczyna się, gdy dotrze do niego token w procesie nadrzędnym, więc jego zdarzenie początkowe pokazuje tylko, gdzie zaczyna się wewnętrzny przepływ, i nie może mieć wyzwalacza. Proces przeznaczony do wywoływania przez czynność wywołania z tego samego powodu zwykle ma puste zdarzenie początkowe: uruchamia go wywołanie, a nie własny wyzwalacz.

W modelu opisowym puste zdarzenie początkowe bywa sygnałem, że autor jeszcze nie zdecydował, jak proces się zaczyna. Na wczesnym etapie to w porządku, ale gdy wyzwalacz jest znany, warto go pokazać. Zdarzenie początkowe komunikatu „Wniosek otrzymany” mówi czytelnikowi znacznie więcej niż zdarzenie puste o tej samej nazwie, bo mówi, że wniosek przychodzi z zewnątrz, od uczestnika, który go wysłał.

## Puste zdarzenie pośrednie

Puste zdarzenie pośrednie jest zawsze zdarzeniem rzucającym. Token przechodzi przez nie natychmiast; nic nie jest wysyłane i na nic się nie czeka. Jego jedyną rolą jest zaznaczenie, że proces osiągnął pewien stan. Dlatego zwykle nazywa się je kamieniem milowym. Typowe nazwy to „Umowa podpisana”, „Towar spakowany” albo „Wniosek kompletny”.

Choć nic nie robi, kamień milowy jest przydatny z dwóch powodów. Czytelnikowi dzieli długi proces na etapy i nazywa momenty, na których zależy biznesowi. Silnikowi daje punkt, którego przejście jest zapisywane w historii instancji, więc można na jego podstawie mierzyć, ile trwał każdy etap i ile instancji dotarło do danego miejsca. Dobry kamień milowy oznacza stan, który nie wynika oczywiście z otaczających go czynności. Kamień milowy, który tylko powtarza nazwę poprzedniego zadania („Faktura sprawdzona” zaraz po „Sprawdź fakturę”), niczego nie dodaje i wydłuża diagram.

## Puste zdarzenie końcowe

Puste zdarzenie końcowe kończy ścieżkę tokenu, który do niego dotarł, i nic więcej nie robi. Jak opisuje strona o [zdarzeniach końcowych](/pl/knowledge/bpmn/events/end-events/), kończy tylko tę ścieżkę: instancja kończy się, gdy nie zostaje w niej żaden token. Puste zdarzenie końcowe jest zdecydowanie najczęstszym zdarzeniem końcowym i w większości procesów jest właściwym wyborem. Inne zdarzenie końcowe jest potrzebne tylko wtedy, gdy koniec ścieżki ma mieć skutek: wysłać komunikat, rzucić błąd, zgłosić eskalację, uruchomić kompensację albo zakończyć cały zakres.

Czego puste zdarzenie końcowe nie ma w zachowaniu, musi nadrobić nazwą. „Wniosek zatwierdzony” i „Wniosek odrzucony” to dwa różne wyniki i powinny być dwoma różnymi zdarzeniami końcowymi, nawet jeśli oba są puste. Proces z jednym zdarzeniem końcowym o nazwie „Koniec” nic nie mówi czytelnikowi o możliwych wynikach.

## Częste błędy

Najczęstszym błędem jest puste zdarzenie początkowe tam, gdzie wyzwalacz jest dobrze znany i ważny dla zrozumienia procesu, zwłaszcza gdy proces uruchamia komunikat od klienta. Drugim jest kamień milowy po każdej czynności, który wydłuża diagram, nie dodając informacji. Trzecim jest próba narysowania pustego pośredniego zdarzenia łapiącego w przekonaniu, że „poczeka na coś nieokreślonego”. Takie zdarzenie nie istnieje; jeśli proces ma czekać, model musi powiedzieć, na co.

## Źródła

- [OMG: specyfikacja BPMN 2.0.2](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), podrozdziały o zdarzeniach początkowych, pośrednich i końcowych (Start, Intermediate i End Events) oraz tabele wyzwalaczy dla każdego miejsca
