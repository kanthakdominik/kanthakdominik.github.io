---
title: "Historia BPMN"
description: "Jak BPMN powstał w BPMI.org, przeszedł do OMG i dojrzał w wersji 2.0, która jest dziś także normą ISO/IEC 19510."
sidebar:
  order: 1
---

BPMN ma ponad dwadzieścia lat i w tym czasie zmienił się z notacji graficznej, która miała po prostu ujednolicić rysowanie procesów, w pełny standard z metamodelem, formatem wymiany plików i opisem tego, jak proces ma się wykonywać. Znajomość tej historii nie jest potrzebna, żeby narysować poprawny diagram, ale bardzo pomaga zrozumieć, dlaczego niektóre elementy wyglądają tak, a nie inaczej, i dlaczego w starszych materiałach, narzędziach i dyskusjach spotyka się pojęcia, które w wersji 2.0 zmieniły znaczenie albo zniknęły.

## Punkt wyjścia: każde narzędzie miało własne symbole

Na przełomie XX i XXI wieku rynek narzędzi do modelowania i automatyzacji procesów był bardzo rozdrobniony. Każdy producent miał własny zestaw symboli, własne znaczenia tych symboli i własny format zapisu. Analityk, który nauczył się modelować w jednym narzędziu, po zmianie pracy musiał uczyć się od nowa, a model narysowany w jednym produkcie był bezużyteczny w innym. Do tego dochodził drugi, poważniejszy problem: rozjazd między tym, co rysuje biznes, a tym, co budują programiści. Diagram z warsztatów z biznesem był zwykle luźnym obrazkiem, a system realizujący proces powstawał osobno, według własnej logiki, więc po kilku miesiącach jedno nie miało wiele wspólnego z drugim.

W tym samym czasie powstawały języki do wykonywania procesów, takie jak BPML rozwijany przez Business Process Management Initiative (BPMI.org) oraz BPEL4WS, który później stał się standardem OASIS pod nazwą WS-BPEL. Były to języki oparte na XML, przeznaczone dla maszyn, a nie dla ludzi. Brakowało notacji, którą zrozumie człowiek z biznesu, a która jednocześnie będzie na tyle precyzyjna, żeby dało się ją przełożyć na taki wykonywalny język.

## BPMN 1.0 w BPMI.org (2004)

Odpowiedzią na ten problem była praca grupy roboczej w BPMI.org, konsorcjum producentów narzędzi i firm doradczych. Grupie przewodniczył Stephen A. White z IBM. W maju 2004 roku BPMI.org ogłosiło publikację specyfikacji Business Process Modeling Notation w wersji 1.0. W komunikacie prasowym podano, że co najmniej dwadzieścia firm, w tym kilkanaście firm produkujących narzędzia do modelowania, zobowiązało się wspierać nową notację.

Cele tej pierwszej wersji były dość jasne. Notacja miała być zrozumiała dla wszystkich uczestników procesu: od analityka, który go projektuje, przez programistę, który go wdraża, po menedżera, który go nadzoruje. Miała zastąpić zestawy symboli poszczególnych producentów jednym wspólnym słownikiem. Miała też dawać pomost do świata wykonania, dlatego specyfikacja zawierała opis odwzorowania diagramów BPMN na BPEL4WS. To odwzorowanie było wtedy przedstawiane jako jedna z kluczowych zalet notacji, choć w praktyce okazało się trudne, bo grafowa natura diagramów BPMN nie przekłada się łatwo na blokową strukturę BPEL.

Warto pamiętać, że w wersji 1.x BPMN był przede wszystkim notacją graficzną. Specyfikacja opisywała, jak elementy wyglądają i co oznaczają, ale nie definiowała formatu pliku, w którym diagram można zapisać i przenieść do innego narzędzia. Do wymiany modeli używano zwykle formatu XPDL, rozwijanego przez Workflow Management Coalition, który z czasem rozszerzono tak, żeby mógł przechowywać diagramy BPMN.

## Przejście do OMG i wersje 1.1 oraz 1.2

BPMI.org nie było formalną organizacją standaryzacyjną, więc od początku zakładano, że BPMN trafi kiedyś pod opiekę takiej organizacji. W 2005 roku działalność BPMI.org została połączona z Object Management Group, organizacją znaną między innymi z UML. W dokumentach z tamtego okresu podkreślano, że nie była to fuzja dwóch firm, tylko połączenie działalności obu organizacji: specyfikacje BPMI przeszły pod opiekę OMG, a OMG rozpoczęło formalny proces przyjęcia BPMN jako własnego standardu.

Formalna wersja 1.0 w OMG została opublikowana w 2007 roku. Kolejne wydania, 1.1 ze stycznia 2008 roku i 1.2 ze stycznia 2009 roku, wciąż nosiły nazwę Business Process Modeling Notation. Były to wersje porządkujące: poprawiały niejasności, ujednolicały definicje i usuwały błędy zgłaszane przez producentów narzędzi, ale nie zmieniały podstawowego charakteru notacji. BPMN nadal był przede wszystkim sposobem rysowania, a każdy silnik, który twierdził, że wykonuje BPMN, w praktyce wykonywał własną interpretację diagramu.

## BPMN 2.0: notacja staje się modelem (2010–2011)

Prawdziwy przełom przyniosła wersja 2.0. Prace nad nią trwały kilka lat, a w OMG brały w nich udział największe firmy z branży oprogramowania do zarządzania procesami. Wersja beta 2 pojawiła się we wrześniu 2010 roku, a formalna specyfikacja została opublikowana w grudniu 2010 roku jako dokument formal/11-01-03, dlatego w wielu źródłach jako datę wydania BPMN 2.0 podaje się styczeń 2011 roku.

Już sama zmiana nazwy dobrze oddaje to, co się stało. Business Process Modeling Notation stał się Business Process Model and Notation. Skrót został ten sam, ale słowo „model” pojawiło się w nazwie nie bez powodu. Wersja 2.0 zdefiniowała formalny metamodel, czyli dokładny opis tego, z jakich klas składa się model procesu, jakie mają atrybuty i jak są ze sobą powiązane. Na tej podstawie powstał standardowy format zapisu w XML oraz osobna część, BPMN Diagram Interchange, która opisuje układ graficzny: gdzie leży każdy kształt i którędy biegnie każda linia. Po raz pierwszy model narysowany w jednym narzędziu dało się otworzyć w innym bez pośrednich formatów.

Druga wielka zmiana to opis semantyki wykonania. Specyfikacja 2.0 mówi nie tylko, co dany element oznacza dla czytelnika, ale także jak ma się zachowywać, gdy proces działa w silniku: kiedy czynność się zaczyna i kończy, jak bramki rozdzielają i łączą tokeny, jak zdarzenia przerywają pracę i jak działa kompensacja. To właśnie dzięki temu powstały silniki, które wykonują diagram BPMN bezpośrednio, bez tłumaczenia go na BPEL czy inny język. Camunda, Flowable, Activiti i wiele innych produktów wyrosło na tej podstawie.

Wersja 2.0 rozbudowała też samą notację. Pojawiły się zdarzenia nieprzerywające, podprocesy zdarzeniowe, zdarzenie eskalacji, magazyny danych, jawne wejścia i wyjścia danych oraz nowe rodzaje diagramów: choreografie i konwersacje, które opisują współpracę wielu uczestników z innej perspektywy niż klasyczny diagram procesu. Specyfikacja zdefiniowała również klasy zgodności, dzięki którym producent narzędzia może precyzyjnie powiedzieć, którą część standardu obsługuje. Piszę o nich osobno na stronie o [poziomach modelowania i klasach zgodności](/pl/knowledge/bpmn/introduction/modelling-levels/).

## Wersje 2.0.1, 2.0.2 i norma ISO/IEC 19510

Po wydaniu 2.0 standard ustabilizował się na długo. We wrześniu 2013 roku OMG opublikowało wersję 2.0.1, a w grudniu tego samego roku wersję 2.0.2, przyjętą formalnie w styczniu 2014 roku. Obie były wydaniami poprawkowymi: porządkowały tekst i usuwały drobne niespójności, ale nie zmieniały notacji ani semantyki w sposób, który zauważyłby modelarz.

W lipcu 2013 roku Międzynarodowa Organizacja Normalizacyjna opublikowała normę ISO/IEC 19510:2013, której treść jest identyczna z BPMN 2.0.1. Dla wielu organizacji, zwłaszcza z sektora publicznego, to ważny szczegół, bo w zamówieniach i regulacjach łatwiej powołać się na normę ISO niż na specyfikację konsorcjum. Według strony ISO norma była ostatnio przeglądana i potwierdzona w 2022 roku, więc nadal jest aktualna.

Aktualną wersją specyfikacji OMG jest BPMN 2.0.2. Od ponad dziesięciu lat OMG nie wydało nowszej wersji, a na liście standardów modelowania biznesowego OMG BPMN wciąż figuruje z numerem 2.0.2. Rozwój przeniósł się w dużej mierze do narzędzi i silników, które dodają własne rozszerzenia przez mechanizm rozszerzeń przewidziany w samym standardzie, oraz do standardów sąsiednich, przede wszystkim DMN, który jest regularnie aktualizowany.

## Co z tego wynika w praktyce

Z tej historii płyną trzy praktyczne wnioski. Po pierwsze, jeśli trafisz na materiał, który mówi o „Business Process Modeling Notation”, odwzorowaniu na BPEL albo zapisie w XPDL, to najpewniej dotyczy wersji 1.x i trzeba go czytać z tą świadomością. Po drugie, gdy dziś mówimy „BPMN”, mamy na myśli BPMN 2.0, a dokładniej 2.0.2, i to wersja, którą opisuje cała ta baza wiedzy. Po trzecie, sama specyfikacja od lat się nie zmienia, więc wiedza o standardzie jest trwała, a różnice, które spotkasz w praktyce, wynikają z tego, które elementy dane narzędzie wspiera i jakie rozszerzenia dodaje, a nie z tego, że standard ewoluuje.

## Oś czasu

| Rok | Wydarzenie |
| --- | --- |
| 2004 | BPMI.org publikuje BPMN 1.0 (maj). |
| 2005 | Działalność BPMI.org zostaje połączona z OMG. |
| 2007 | OMG publikuje formalną wersję BPMN 1.0. |
| 2008 | BPMN 1.1 (styczeń). |
| 2009 | BPMN 1.2 (styczeń), ostatnia wersja pod nazwą Business Process Modeling Notation. |
| 2010 | BPMN 2.0 beta 2 (wrzesień) i formalna specyfikacja 2.0 (grudzień, dokument formal/11-01-03). |
| 2013 | ISO/IEC 19510:2013 (lipiec, treść równa 2.0.1), BPMN 2.0.1 (wrzesień) i 2.0.2 (grudzień). |
| 2014 | Formalne przyjęcie BPMN 2.0.2 (styczeń), wersji aktualnej do dziś. |

## Źródła

- [OMG: strona specyfikacji BPMN 2.0.2 z historią wersji](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN)
- [OMG: BPMN 2.0](https://www.omg.org/spec/BPMN/2.0), [BPMN 2.0.1](https://www.omg.org/spec/BPMN/2.0.1), [BPMN 1.2](https://www.omg.org/spec/BPMN/1.2), [BPMN 1.1](https://www.omg.org/spec/BPMN/1.1), [BPMN 1.0](https://www.omg.org/spec/BPMN/1.0/About-BPMN)
- [BPMI.org: komunikat o wydaniu BPMN 1.0 (maj 2004)](https://www.omg.org/bpmn/Documents/Press_Release_5-4-04.htm)
- [BPMI i OMG: pytania i odpowiedzi o połączeniu organizacji](https://www.omg.org/BPMI-OMG-Merger-FAQs.pdf)
- [ADTmag: wywiad ze Stephenem White'em o celach BPMN (maj 2004)](https://adtmag.com/Articles/2004/05/11/QA-Stephen-White-IBM-BPMN-spec-aims-to-help-join-business-and-IT.aspx)
- [ISO/IEC 19510:2013](https://www.iso.org/standard/62652.html)
- [OMG: lista standardów modelowania biznesowego](https://www.omg.org/spec/category/business-modeling/)
