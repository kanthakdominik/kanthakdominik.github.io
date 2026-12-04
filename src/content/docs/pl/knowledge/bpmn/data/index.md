---
title: "Dane w BPMN: przegląd"
description: "Co standard BPMN mówi o danych, co celowo zostawia silnikom procesów i innym modelom oraz jak łączą się ze sobą elementy danych i artefakty opisane w tym rozdziale."
sidebar:
  order: 0
  label: "Przegląd"
---

Każdy proces pracuje z informacjami. Zamówienie ma pozycje i adres dostawy, wniosek kredytowy kwotę i wnioskodawcę, zgłoszenie szkody zdjęcia i kosztorys. BPMN to język do opisu przepływu pracy, a nie struktury informacji, ale ma rodzinę elementów, które pokazują, jakich informacji proces potrzebuje, jakie wytwarza i jakie przechowuje. Ten rozdział opisuje te elementy, a także artefakty: adnotacje tekstowe, grupy i asocjacje, które dodają informacje dla czytelnika, nie wpływając na wykonanie procesu.

## Co BPMN mówi o danych

Specyfikacja daje danym skromne, ale jasne miejsce. Pozwala pokazać w modelu, że informacja istnieje, skąd pochodzi, które czynności ją odczytują, a które zapisują, i czy żyje tylko przez czas jednej instancji procesu, czy dłużej. Pozwala też formalnie określić, co wchodzi do procesu albo czynności, a co z nich wychodzi.

Czego BPMN nie robi, to opis struktury danych. Obiekt danych „Zamówienie” mówi, że zamówienie istnieje; nie mówi, jakie ma pola, jakich są typów ani jak się ma do klienta czy produktu. Specyfikacja pozwala, żeby element danych wskazywał zewnętrzną definicję struktury, zwykle typ w XML Schema, ale nie definiuje własnego języka modelowania danych. Modele danych należą do innych notacji, takich jak diagramy klas UML, diagramy związków encji albo schematy baz danych, a model BPMN tylko się do nich odwołuje.

BPMN nie przesądza też, jak dane przemieszczają się w trakcie wykonania. Nie mówi, czy dane są kopiowane, czy współdzielone, jak są przechowywane, jak koordynuje się dwie czynności pracujące jednocześnie na tych samych danych ani jak przekazuje się dane do zewnętrznego systemu. To pytania dla silników procesów, z których każdy odpowiada na nie po swojemu. W praktyce silniki trzymają dane instancji procesu w zmiennych i mapują je na czynności własnymi mechanizmami, a elementy danych BPMN na diagramie są głównie dokumentacją tego.

## Elementy danych

Elementy danych można podzielić według tego, jak długo żyją dane i skąd pochodzą.

**Obiekt danych** (data object) reprezentuje informację, która istnieje w obrębie jednej instancji procesu. Powstaje, gdy proces jej potrzebuje, i znika, gdy proces się kończy. Typowe obiekty danych to zamówienie w procesie obsługi zamówień albo wniosek w procesie kredytowym. Obiekt danych można oznaczyć jako kolekcję i może mieć stan, na przykład „szkic” albo „zatwierdzony”. Opisuje go strona o [obiektach danych](/pl/knowledge/bpmn/data/data-objects/).

**Wejście danych** (data input) i **wyjście danych** (data output) opisują, czego proces albo czynność potrzebuje z zewnątrz i co oddaje. To interfejs procesu: dane, które wywołujący musi przekazać, i wynik, który otrzymuje. Opisuje je strona o [wejściach i wyjściach danych](/pl/knowledge/bpmn/data/data-io/).

**Magazyn danych** (data store) reprezentuje informację, która istnieje niezależnie od procesu i przeżywa każdą instancję: bazę klientów, archiwum dokumentów, system ERP. Wiele instancji z niego czyta i do niego pisze. Opisuje go strona o [magazynach danych](/pl/knowledge/bpmn/data/data-stores/).

**Asocjacje danych** (data associations) łączą te elementy z czynnościami i zdarzeniami, które ich używają, i pokazują kierunek przepływu informacji. **Właściwości** (properties) to zmienne należące do procesu albo czynności, ale niepokazywane na diagramie. **Komunikaty** przenoszą dane między uczestnikami. Wszystkie trzy opisuje razem strona o [asocjacjach danych i właściwościach](/pl/knowledge/bpmn/data/data-associations/).

## Artefakty

Artefakty to osobna rodzina. **Adnotacja tekstowa** dodaje komentarz dla czytelnika. **Grupa** wizualnie zbiera elementy, które do siebie należą, nawet ponad torami. **Asocjacja** przypina adnotację do elementu, którego dotyczy. Żaden z nich nie wpływa na przepływ procesu; istnieją po to, żeby diagram był łatwiejszy do zrozumienia. Opisuje je strona o [artefaktach](/pl/knowledge/bpmn/data/artifacts/).

## Ile danych pokazywać

Elementy danych wzbogacają diagram, ale też go zagęszczają. Każdy obiekt danych dodaje kształt i co najmniej jedną kropkowaną linię, a proces z dziesięcioma czynnościami, z których każda czyta i zapisuje trzy porcje danych, szybko staje się nieczytelny. Dobra reguła to pokazywać dane tam, gdzie pomagają czytelnikowi zrozumieć proces: gdzie powstaje dokument, gdzie jego stan zmienia się w istotny sposób, gdzie zależy od niego decyzja i gdzie informacja na dobre opuszcza proces. Danych, których używa każda czynność, na przykład zamówienia w procesie obsługi zamówień, nie trzeba łączyć z każdą czynnością; często wystarczy pokazać je raz albo napisać w adnotacji tekstowej, że wszystkie czynności na nich pracują.

Diagramy przeznaczone do wykonania to nieco inny przypadek. Dane są tam zdefiniowane w kategoriach silnika, jako zmienne i mapowania, a rysowanie każdej zmiennej jako obiektu danych powiela informacje, które już są w modelu. Wiele zespołów rysuje obiekty danych tylko dla dokumentów i rekordów ważnych dla czytelników biznesowych, a dane techniczne zostawia konfiguracji silnika.

## Źródła

- [OMG: specyfikacja BPMN 2.0.2](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), podrozdział o elementach i danych (Items and Data) oraz podrozdział o artefaktach (Artifacts)
