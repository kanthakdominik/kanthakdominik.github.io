---
title: "Metamodel i format XML"
description: "Jak zbudowany jest plik .bpmn: definitions, process, collaboration, warstwa graficzna BPMN DI i rozszerzenia producentów."
sidebar:
  order: 5
---

Diagram BPMN, który widzisz na ekranie, jest tylko jedną stroną modelu. Pod spodem znajduje się plik XML, który opisuje ten sam proces w formie zrozumiałej dla narzędzi i silników. Od wersji 2.0 struktura tego pliku jest częścią standardu, dlatego ten sam plik można otworzyć w różnych modelerach i wdrożyć na różnych silnikach. Ta strona wyjaśnia, jak taki plik jest zbudowany, i pokazuje, dlaczego warto umieć go czytać nawet wtedy, gdy na co dzień pracujesz tylko z diagramem.

## Metamodel: co to właściwie znaczy

Metamodel to opis tego, z czego składa się model. W przypadku BPMN metamodel mówi na przykład, że istnieje klasa „proces”, że proces zawiera elementy przepływu, że jednym z rodzajów elementów przepływu jest zadanie, że zadanie ma nazwę, może mieć przepływy przychodzące i wychodzące, a zadanie usługi dodatkowo wskazuje operację, którą wywołuje. Specyfikacja definiuje te klasy i relacje formalnie, w języku MOF używanym przez OMG, i dostarcza na tej podstawie schemat XML (XSD), który mówi, jak taki model zapisać w pliku.

Dzięki metamodelowi każdy element diagramu ma precyzyjną definicję niezależną od tego, jak jest narysowany. Dwa narzędzia mogą rysować zadanie trochę inaczej, ale oba wiedzą, że to `userTask` z określonymi atrybutami. To właśnie odróżnia BPMN 2.0 od wersji 1.x, w których specyfikacja opisywała przede wszystkim wygląd symboli.

## Dwie warstwy: semantyka i grafika

Najważniejsza rzecz, którą trzeba zrozumieć o pliku `.bpmn`, to podział na dwie niezależne warstwy. Pierwsza, **warstwa semantyczna**, opisuje, co proces robi: jakie zawiera elementy, jak są połączone, jakie mają typy i atrybuty. Druga, **warstwa graficzna**, opisana w części specyfikacji nazywanej BPMN Diagram Interchange (BPMN DI), mówi, jak model wygląda: gdzie leży każdy kształt, jakiej jest wielkości i którędy biegną linie.

Te warstwy są połączone tylko przez identyfikatory. Każdy kształt w warstwie graficznej wskazuje element semantyczny, który przedstawia. Z tego podziału wynikają ważne konsekwencje. Silnik procesów potrzebuje wyłącznie warstwy semantycznej i warstwę graficzną zwykle ignoruje. Plik bez warstwy graficznej jest poprawnym modelem, ale nie da się go narysować bez automatycznego rozmieszczenia elementów. Jeden model semantyczny może też mieć kilka diagramów, na przykład osobny widok dla każdego podprocesu.

## Struktura pliku krok po kroku

Poniżej jest skrócony plik dla bardzo prostego procesu: zdarzenie początkowe, jedno zadanie użytkownika i zdarzenie końcowe. Pominąłem deklaracje, które nie są istotne dla zrozumienia struktury.

```xml
<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL"
                  xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI"
                  xmlns:dc="http://www.omg.org/spec/DD/20100524/DC"
                  xmlns:di="http://www.omg.org/spec/DD/20100524/DI"
                  id="Definitions_1"
                  targetNamespace="https://example.com/processes">

  <bpmn:process id="InvoiceCheck" name="Sprawdzenie faktury" isExecutable="true">
    <bpmn:startEvent id="InvoiceReceived" name="Faktura otrzymana">
      <bpmn:outgoing>Flow_1</bpmn:outgoing>
    </bpmn:startEvent>
    <bpmn:userTask id="CheckInvoice" name="Sprawdź fakturę">
      <bpmn:incoming>Flow_1</bpmn:incoming>
      <bpmn:outgoing>Flow_2</bpmn:outgoing>
    </bpmn:userTask>
    <bpmn:endEvent id="InvoiceChecked" name="Faktura sprawdzona">
      <bpmn:incoming>Flow_2</bpmn:incoming>
    </bpmn:endEvent>
    <bpmn:sequenceFlow id="Flow_1" sourceRef="InvoiceReceived" targetRef="CheckInvoice" />
    <bpmn:sequenceFlow id="Flow_2" sourceRef="CheckInvoice" targetRef="InvoiceChecked" />
  </bpmn:process>

  <bpmndi:BPMNDiagram id="Diagram_1">
    <bpmndi:BPMNPlane id="Plane_1" bpmnElement="InvoiceCheck">
      <bpmndi:BPMNShape id="InvoiceReceived_di" bpmnElement="InvoiceReceived">
        <dc:Bounds x="152" y="102" width="36" height="36" />
      </bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="CheckInvoice_di" bpmnElement="CheckInvoice">
        <dc:Bounds x="240" y="80" width="100" height="80" />
      </bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="InvoiceChecked_di" bpmnElement="InvoiceChecked">
        <dc:Bounds x="392" y="102" width="36" height="36" />
      </bpmndi:BPMNShape>
      <bpmndi:BPMNEdge id="Flow_1_di" bpmnElement="Flow_1">
        <di:waypoint x="188" y="120" />
        <di:waypoint x="240" y="120" />
      </bpmndi:BPMNEdge>
      <bpmndi:BPMNEdge id="Flow_2_di" bpmnElement="Flow_2">
        <di:waypoint x="340" y="120" />
        <di:waypoint x="392" y="120" />
      </bpmndi:BPMNEdge>
    </bpmndi:BPMNPlane>
  </bpmndi:BPMNDiagram>
</bpmn:definitions>
```

Korzeniem pliku jest zawsze element **`definitions`**. Deklaruje on przestrzenie nazw, z których korzysta plik, oraz `targetNamespace`, czyli przestrzeń nazw, do której należą definicje w tym pliku. Przestrzeń nazw `http://www.omg.org/spec/BPMN/20100524/MODEL` jest wspólna dla wszystkich wersji 2.0.x: wydania 2.0.1 i 2.0.2 zachowały tę samą przestrzeń nazw. Element `definitions` jest kontenerem i może zawierać wiele elementów najwyższego poziomu: procesy, współprace, definicje komunikatów, sygnałów i błędów, a także diagramy.

Element **`process`** zawiera warstwę semantyczną procesu. Jego dzieci to elementy przepływu, czyli zdarzenia, czynności i bramki, oraz przepływy sekwencji, które je łączą. Warto zwrócić uwagę na to, że przepływ sekwencji jest osobnym elementem z atrybutami `sourceRef` i `targetRef`, a elementy `incoming` i `outgoing` wewnątrz zdarzeń i zadań tylko powtarzają tę informację z drugiej strony. Atrybut `isExecutable` mówi, czy proces jest przeznaczony do wykonania. Silniki zwykle pomijają przy wdrożeniu procesy, w których ten atrybut ma wartość `false`.

Element **`BPMNDiagram`** otwiera warstwę graficzną. Zawiera dokładnie jedną płaszczyznę, `BPMNPlane`, która wskazuje element najwyższego poziomu przedstawiany na diagramie, czyli proces albo współpracę. Na płaszczyźnie leżą kształty, `BPMNShape`, każdy z prostokątem `Bounds` określającym położenie i rozmiar, oraz krawędzie, `BPMNEdge`, każda z listą punktów `waypoint`, przez które przechodzi linia. Atrybut `bpmnElement` łączy każdy kształt i każdą krawędź z elementem semantycznym.

## Współpraca, pule i tory w XML

Gdy model zawiera kilka pul, pojawia się element **`collaboration`**. Każda pula jest w nim zapisana jako `participant`, który przez atrybut `processRef` wskazuje swój proces. Pula będąca czarną skrzynką po prostu nie ma `processRef`. Przepływy komunikatów, `messageFlow`, są dziećmi współpracy, a nie procesów, bo łączą elementy różnych procesów. Płaszczyzna diagramu wskazuje wtedy współpracę, a nie pojedynczy proces.

Ciekawostką, która często zaskakuje, jest to, że pula i proces to dwie różne rzeczy. Pula to element graficzny reprezentujący uczestnika współpracy, a proces to definicja przebiegu pracy. Jeden proces może teoretycznie występować w różnych współpracach jako proces różnych uczestników. Z kolei tory, `lane`, są zapisane wewnątrz procesu, w elemencie `laneSet`, a każdy tor zawiera listę odwołań `flowNodeRef` do elementów, które do niego należą. Tor nie jest więc kontenerem, w którym elementy fizycznie leżą, tylko etykietą przypisaną do elementów.

## Definicje wielokrotnego użytku

Niektóre rzeczy są zdefiniowane na poziomie `definitions` i tylko wskazywane w procesie. Dotyczy to na przykład komunikatów (`message`), sygnałów (`signal`), błędów (`error`) i eskalacji (`escalation`). Zdarzenie komunikatu w procesie zawiera wtedy `messageEventDefinition` z atrybutem `messageRef`, który wskazuje definicję komunikatu. Dzięki temu ten sam komunikat może być wysyłany w jednym miejscu i odbierany w innym, a narzędzia wiedzą, że chodzi o tę samą rzecz.

## Rozszerzenia producentów

Specyfikacja przewiduje, że narzędzia i silniki będą potrzebować informacji, których standard nie definiuje. Służy do tego element **`extensionElements`**, który może wystąpić wewnątrz niemal każdego elementu, oraz możliwość dodawania atrybutów z własnych przestrzeni nazw. Silniki korzystają z tego bardzo intensywnie: przypisanie zadania do konkretnej grupy użytkowników, wskazanie klasy Java albo typu zadania dla workera, mapowanie zmiennych, konfiguracja ponawiania i wiele innych ustawień jest zapisywanych właśnie jako rozszerzenia.

:::note[W praktyce silników]
W plikach przygotowanych dla Camundy 7 rozszerzenia mają przestrzeń nazw z prefiksem `camunda:`, a dla Camundy 8 prefiks `zeebe:`. Flowable używa prefiksu `flowable:`. Te rozszerzenia nie są przenośne, dlatego przeniesienie modelu wykonywalnego między silnikami zawsze wymaga przejrzenia i przepisania konfiguracji, nawet jeśli sam diagram pozostaje bez zmian.
:::

Rozszerzenia mają jedną dobrą cechę: narzędzie, które ich nie rozumie, powinno je pominąć i zachować. Model z rozszerzeniami jednego silnika da się więc zwykle otworzyć i obejrzeć w dowolnym modelerze zgodnym ze standardem.

## Dlaczego warto umieć czytać XML

Większość czasu pracujesz z diagramem w modelerze i nie musisz zaglądać do pliku. Są jednak sytuacje, w których znajomość jego struktury bardzo się przydaje. Przegląd zmian w systemie kontroli wersji to najczęstsza z nich: różnica między dwiema wersjami procesu jest różnicą w XML, a umiejętność odróżnienia zmiany semantycznej od przesunięcia kształtu o kilka pikseli oszczędza dużo czasu. Druga sytuacja to diagnozowanie problemów: gdy silnik odrzuca model albo zachowuje się niezgodnie z oczekiwaniami, odpowiedź prawie zawsze jest w atrybutach, których nie widać na diagramie. Trzecia to automatyczne przetwarzanie modeli, na przykład generowanie dokumentacji, sprawdzanie reguł nazewnictwa albo migracja modeli między silnikami.

## Źródła

- [OMG: specyfikacja BPMN 2.0.2](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), w szczególności rozdziały o strukturze modelu, wymianie modeli i BPMN Diagram Interchange, oraz dołączone pliki schematów XSD
- [bpmn.io: biblioteka bpmn-moddle](https://github.com/bpmn-io/bpmn-moddle), która czyta i zapisuje pliki `.bpmn` zgodnie z metamodelem
