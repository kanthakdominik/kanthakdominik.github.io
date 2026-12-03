---
title: "Proces, definicja i instancja"
description: "Czym jest proces w rozumieniu BPMN, czym różni się definicja procesu od jego instancji i jak instancja powstaje, żyje i się kończy."
sidebar:
  order: 1
---

Zanim zaczniemy rozmawiać o zdarzeniach, zadaniach i bramkach, warto dokładnie ustalić, czym w ogóle jest proces. W codziennym języku słowo „proces” znaczy wiele rzeczy naraz: sposób pracy w firmie, konkretną sprawę, która właśnie się toczy, a czasem nawet cały dział. BPMN używa go w znaczeniu znacznie węższym i precyzyjnym, a rozróżnienie między definicją procesu a jego instancją jest jednym z najważniejszych pojęć, które trzeba opanować, zanim zacznie się modelować.

## Proces jako opis przebiegu pracy

W BPMN proces to opis tego, jak przebiega praca jednego uczestnika: jakie czynności są wykonywane, w jakiej kolejności, jakie decyzje wpływają na dalszy przebieg i na jakie zdarzenia proces reaguje. Proces ma początek, czyli jedno lub więcej zdarzeń początkowych, ma koniec, czyli jedno lub więcej zdarzeń końcowych, a pomiędzy nimi graf czynności, bramek i zdarzeń pośrednich połączonych przepływami sekwencji.

Słowo „jednego uczestnika” jest tu bardzo ważne. Proces w BPMN zawsze należy do kogoś, kto nad nim panuje: do firmy, działu, systemu albo osoby. Jeśli w obsłudze zamówienia biorą udział sklep, klient i firma kurierska, to z punktu widzenia BPMN są to trzy różne procesy, po jednym na każdego uczestnika, które komunikują się ze sobą komunikatami. Proces sklepu nie może bezpośrednio sterować tym, co robi kurier. Może mu tylko wysłać zlecenie i czekać na odpowiedź. Na tym rozróżnieniu opiera się cała idea [diagramów współpracy](/pl/knowledge/bpmn/introduction/diagram-types/), w których każdy uczestnik ma własną pulę.

Proces nie musi być duży. Może obejmować całą obsługę zamówienia od złożenia do dostawy, ale równie dobrze może opisywać tylko sprawdzenie dokumentów przez jeden dział. Granice procesu wyznacza modelarz, kierując się tym, co ma sens biznesowy: proces powinien zaczynać się od wyraźnego wyzwalacza, kończyć się wyraźnym rezultatem i mieć jednego właściciela, który odpowiada za jego przebieg.

## Definicja a instancja

Diagram procesu, który rysujesz w modelerze, jest **definicją procesu**. To szablon, który mówi, jak praca powinna przebiegać w każdym przypadku. Definicja jest jedna: proces obsługi faktury kosztowej w firmie ma jeden diagram, nawet jeśli firma dostaje tysiąc faktur miesięcznie.

Każda faktura, która trafia do firmy, uruchamia natomiast osobną **instancję procesu**. Instancja to jedno konkretne wykonanie definicji: obsługa faktury numer 123 od dostawcy X na kwotę Y. Każda instancja ma własny stan, czyli informację o tym, w którym miejscu procesu się znajduje, własne dane i własną historię. Jedna faktura może czekać na zatwierdzenie kierownika, druga może być właśnie płacona, a trzecia mogła zostać odrzucona tydzień temu. Wszystkie trzy są instancjami tej samej definicji, ale każda jest w innym miejscu.

Dobrą analogią jest relacja między klasą a obiektem w programowaniu obiektowym albo między formularzem a wypełnionymi egzemplarzami tego formularza. Definicja mówi, jakie są reguły. Instancja to konkretny przypadek, który według tych reguł się toczy.

To rozróżnienie ma bardzo praktyczne skutki. Kiedy ktoś mówi „proces się zawiesił”, zwykle chodzi mu o jedną instancję, a nie o definicję. Kiedy ktoś mówi „zmieniliśmy proces”, chodzi mu o definicję, i od razu pojawia się pytanie, co z instancjami, które już trwają według starej wersji. Kiedy analityk mierzy czas trwania procesu, liczy średnią po wielu instancjach. Dobre modelowanie wymaga, żeby przy każdym elemencie diagramu pamiętać, że będzie on wykonywany wiele razy, dla wielu różnych przypadków, często równolegle.

## Jak powstaje instancja

Instancja procesu powstaje wtedy, gdy zajdzie jedno ze zdarzeń początkowych procesu. Typ zdarzenia początkowego mówi, co to jest za wyzwalacz. Zdarzenie z ikoną koperty oznacza, że instancja powstaje po otrzymaniu komunikatu, na przykład zamówienia od klienta. Zdarzenie z ikoną zegara oznacza, że instancja powstaje o określonej porze albo cyklicznie, na przykład w każdy poniedziałek o ósmej rano. Zdarzenie bez ikony, czyli zdarzenie puste, oznacza, że specyfikacja nie określa wyzwalacza: w praktyce instancję uruchamia wtedy ktoś ręcznie albo inny system, który wywołuje silnik.

Proces może mieć kilka zdarzeń początkowych, na przykład osobne dla zamówienia złożonego w sklepie internetowym i dla zamówienia złożonego telefonicznie. Każde z nich, gdy zajdzie, tworzy nową, niezależną instancję. Nie jest to więc sposób na to, żeby jedna instancja czekała na kilka rzeczy naraz, tylko na to, żeby ten sam proces można było uruchomić na kilka różnych sposobów. Do czekania na kilka zdarzeń w ramach jednej instancji służą inne konstrukcje, które omówię w rozdziałach o zdarzeniach i bramkach.

Warto też wiedzieć, że komunikat może trafić nie tylko do zdarzenia początkowego, ale również do instancji, która już trwa, na przykład wtedy, gdy klient dosyła brakujący dokument do swojej sprawy. Wtedy pojawia się pytanie, do której z wielu trwających instancji ten komunikat należy. Mechanizm, który to rozstrzyga, nazywa się korelacją i jest szczegółowo opisany w rozdziale o zdarzeniu komunikatu.

## Jak instancja żyje

Od chwili powstania do zakończenia instancja przechodzi przez kolejne elementy procesu. Najwygodniej opisywać ten ruch za pomocą tokenu, czyli wyobrażonego znacznika, który wskazuje, w którym miejscu procesu znajduje się wykonanie. Zdarzenie początkowe tworzy token, każda czynność go przejmuje, wykonuje swoją pracę i przekazuje dalej, a bramki decydują, którędy token pójdzie albo czy ma się rozdzielić na kilka tokenów. Szczegółowo omawiam to na stronie o [tokenach](/pl/knowledge/bpmn/fundamentals/tokens/).

Istotne jest to, że instancja przez większość czasu na coś czeka. Czeka, aż człowiek wykona zadanie, aż przyjdzie odpowiedź od partnera, aż minie termin. Rzadko kiedy coś się w niej dzieje w sposób ciągły. Instancja procesu obsługi wniosku kredytowego może trwać trzy tygodnie, z czego faktyczna praca zajmuje łącznie kilka godzin. Model procesu powinien to odzwierciedlać: miejsca oczekiwania są tak samo ważne jak miejsca pracy, bo to w nich zwykle ginie czas i to w nich trzeba zaplanować, co się stanie, jeśli oczekiwanie się przedłuży.

## Jak instancja się kończy

Instancja kończy się wtedy, gdy nie ma w niej już nic do zrobienia, czyli gdy wszystkie ścieżki, którymi biegło wykonanie, dotarły do zdarzeń końcowych. Jeśli proces w pewnym miejscu rozdzielił się na dwie równoległe ścieżki i jedna z nich dotarła do końca, instancja trwa dalej, dopóki nie skończy się druga. Zdarzenie końcowe kończy więc tylko tę ścieżkę, która do niego dotarła, a nie cały proces.

Wyjątkiem jest zdarzenie końcowe typu zakończenie (terminate), oznaczane grubym okręgiem z wypełnionym kołem w środku. Gdy wykonanie do niego dotrze, cała instancja kończy się natychmiast, a wszystkie inne trwające w niej prace zostają przerwane. Używa się go świadomie, w sytuacjach, w których dalsze kontynuowanie innych ścieżek nie ma sensu.

Instancja może się też zakończyć w sposób nieprzewidziany w modelu, na przykład gdy administrator ją anuluje albo gdy wystąpi błąd, którego nic w procesie nie obsługuje. Specyfikacja opisuje takie sytuacje w części o cyklu życia czynności i procesu, a silniki mają na nie własne mechanizmy: zapisują stan błędu, pozwalają na ręczną naprawę i ponowienie.

:::note[W praktyce silników]
Silniki procesów wersjonują definicje. Po wdrożeniu nowej wersji diagramu nowe instancje startują już według niej, a instancje rozpoczęte wcześniej zwykle kończą się według wersji, z którą wystartowały. Przeniesienie trwających instancji na nową wersję to osobna operacja, nazywana migracją instancji, i wymaga sprawdzenia, czy każde miejsce, w którym instancja może teraz stać, ma swój odpowiednik w nowym modelu.
:::

## Co z tego wynika dla modelarza

Z rozróżnienia między definicją a instancją wynika kilka praktycznych zasad. Nazwy elementów powinny opisywać pracę dla jednego przypadku, a nie dla wszystkich naraz, dlatego piszemy „Sprawdź fakturę”, a nie „Sprawdzanie faktur”. Zdarzenie początkowe powinno jednoznacznie mówić, co tworzy nowy przypadek. Każda ścieżka powinna prowadzić do jakiegoś końca, bo instancja, która nie ma dokąd pójść, nigdy się nie skończy. Wreszcie każde miejsce oczekiwania warto rozważyć z punktu widzenia pojedynczego przypadku: co się stanie z tą jedną fakturą, jeśli nikt jej nie zatwierdzi przez miesiąc?

## Źródła

- [OMG: specyfikacja BPMN 2.0.2](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), rozdziały o procesie (Process) i o semantyce wykonania (Execution Semantics), w tym o tworzeniu i kończeniu instancji
