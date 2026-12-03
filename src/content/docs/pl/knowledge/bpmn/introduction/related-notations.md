---
title: "BPMN a inne notacje"
description: "Jak BPMN ma się do DMN i CMMN, a także do EPC, diagramów aktywności UML, schematów blokowych, mapowania strumienia wartości i BPEL."
sidebar:
  order: 6
---

BPMN nie powstał w próżni i nie jest jedynym sposobem opisywania procesów. Przed nim i obok niego funkcjonuje kilka innych notacji, a niektóre z nich nadal są powszechnie używane. Ta strona porządkuje te relacje: pokazuje, które standardy uzupełniają BPMN, które z nim konkurują i w jakich sytuacjach warto sięgnąć po coś innego.

## Rodzeństwo z OMG: DMN i CMMN

Object Management Group opiekuje się trzema standardami, które razem obejmują większość tego, co organizacje chcą modelować w obszarze pracy operacyjnej. BPMN opisuje procesy, DMN opisuje decyzje, a CMMN opisuje sprawy. Bywają one nazywane potrójną koroną (triple crown), choć to nazwa nieformalna, używana przez część środowiska i producentów narzędzi.

**DMN** (Decision Model and Notation) służy do modelowania decyzji biznesowych. Pierwsza wersja ukazała się we wrześniu 2015 roku, a standard jest od tego czasu regularnie aktualizowany. DMN definiuje diagram wymagań decyzyjnych, który pokazuje, jakie decyzje zależą od jakich danych i innych decyzji, oraz tabele decyzyjne i język wyrażeń FEEL do zapisu samej logiki. W połączeniu z BPMN DMN rozwiązuje jeden z najczęstszych problemów modelowania procesów: przeładowanie diagramu bramkami, które próbują zakodować skomplikowaną logikę. Zamiast dziesięciu bramek z warunkami w procesie pojawia się jedno zadanie reguły biznesowej, które wywołuje decyzję, a za nim jedna bramka kierująca proces według wyniku. Logika decyzji żyje osobno, jest czytelna dla biznesu i może się zmieniać bez zmiany procesu.

**CMMN** (Case Management Model and Notation) służy do modelowania pracy, której przebiegu nie da się z góry ustalić. Wersja 1.0 ukazała się w maju 2014 roku, a 1.1 w grudniu 2016 roku. W CMMN zamiast sekwencji kroków modeluje się sprawę, czyli zbiór zadań, które mogą być wykonane, warunków, które je udostępniają, i kamieni milowych, które oznaczają postęp. To, co faktycznie zostanie zrobione i w jakiej kolejności, decyduje w dużej mierze człowiek prowadzący sprawę. Typowe przykłady to obsługa szkody ubezpieczeniowej, prowadzenie pacjenta czy dochodzenie w sprawie reklamacji. CMMN nie zyskał takiej popularności jak BPMN i DMN, a część producentów, którzy go wspierali, wycofała się z tego wsparcia, ale sam pomysł oddzielenia pracy ustrukturyzowanej od nieustrukturyzowanej pozostaje bardzo wartościowy.

Te trzy standardy mają wspólne punkty styku. Proces BPMN może wywołać decyzję DMN przez zadanie reguły biznesowej. Sprawa CMMN może uruchomić proces BPMN jako jedno ze swoich zadań, a niektóre silniki pozwalają też procesowi BPMN uruchomić sprawę przez własne rozszerzenia. Dzięki temu w jednej organizacji można opisać przewidywalną część pracy procesem, elastyczną częścią sprawą, a reguły decyzjami, i każdą z tych rzeczy w notacji, która do niej pasuje.

## EPC: łańcuch procesów sterowany zdarzeniami

Notacja EPC (Event-driven Process Chain, po niemiecku Ereignisgesteuerte Prozesskette) powstała na początku lat 90. w zespole Augusta-Wilhelma Scheera i spopularyzowała się dzięki narzędziu ARIS oraz dokumentacji modeli referencyjnych SAP. W krajach niemieckojęzycznych i w wielu dużych firmach była przez lata standardem de facto, zanim pojawił się BPMN.

Diagram EPC składa się z naprzemiennych zdarzeń (sześciokąty), które opisują stany, oraz funkcji (prostokąty z zaokrąglonymi rogami), które opisują czynności. Łączą je operatory logiczne AND, OR i XOR. Charakterystyczna jest zasada, że po każdej funkcji następuje zdarzenie i odwrotnie, co sprawia, że diagramy EPC są dość rozwlekłe. Rozszerzona wersja, eEPC, dodaje jednostki organizacyjne, systemy i dane.

BPMN przejął z EPC kilka idei, ale różni się od niego w ważnych punktach. Nie wymaga zdarzenia między każdą parą czynności, ma bogaty system typów zdarzeń i zadań, rozróżnia przepływ sekwencji i przepływ komunikatów, a przede wszystkim ma standardowy format zapisu i opisaną semantykę wykonania. EPC nie jest standardem żadnej organizacji normalizacyjnej i nie ma jednej oficjalnej semantyki, co utrudnia wymianę modeli i ich automatyzację. Jeśli trafisz na organizację z dużym repozytorium modeli EPC, migracja do BPMN jest zwykle możliwa, ale wymaga więcej niż mechanicznego przetłumaczenia symboli.

## Diagram aktywności UML

UML, również standard OMG, zawiera diagram aktywności, który na pierwszy rzut oka wygląda podobnie do diagramu procesu BPMN: ma węzły początkowe i końcowe, akcje, decyzje, rozgałęzienia i złączenia, a nawet tory. Wiele zespołów programistycznych używało go do opisywania procesów, zanim BPMN się rozpowszechnił.

Różnica tkwi w przeznaczeniu. UML jest językiem do modelowania oprogramowania i jego diagram aktywności opisuje przede wszystkim przepływ sterowania i danych w systemie. Nie ma w nim pojęć takich jak uczestnik biznesowy, komunikat między organizacjami, zadanie człowieka, termin albo kompensacja, a te, które można wyrazić, wymagają stereotypów i umów w zespole. BPMN został zaprojektowany od początku z myślą o procesach biznesowych, więc tego rodzaju pojęcia ma wbudowane. W praktyce diagram aktywności UML dobrze sprawdza się do opisu algorytmów i logiki wewnątrz systemu, a BPMN do opisu procesów, w których uczestniczą ludzie i wiele systemów.

## Schematy blokowe

Klasyczny schemat blokowy, z prostokątami dla operacji, rombami dla decyzji i owalami dla początku i końca, to przodek wszystkich notacji procesowych. Jego symbole zostały znormalizowane dziesiątki lat temu, a każdy, kto widział informatykę w szkole, umie go przeczytać. BPMN świadomie nawiązuje do tej tradycji: czynności są prostokątami, bramki rombami, a zdarzenia okręgami, dlatego osoby znające schematy blokowe szybko odnajdują się w podstawowych diagramach BPMN.

Schemat blokowy nie ma jednak pojęć potrzebnych do opisu procesów biznesowych: oczekiwania na zdarzenie z zewnątrz, równoległej pracy wielu osób, komunikacji między uczestnikami czy obsługi wyjątków w trakcie wykonywania czynności. Nadaje się do szybkiego szkicu, ale gdy proces ma być analizowany albo automatyzowany, jego ograniczenia szybko wychodzą na jaw.

## Mapowanie strumienia wartości

Mapowanie strumienia wartości (value stream mapping) pochodzi z metodyki Lean i służy do czegoś innego niż BPMN. Nie opisuje szczegółowo, kto co robi i w jakiej kolejności, tylko pokazuje przepływ materiałów i informacji przez całą organizację, z naciskiem na czasy wykonania, czasy oczekiwania, zapasy i marnotrawstwo. Jego celem jest znalezienie miejsc, w których traci się czas i pieniądze.

Te dwie techniki dobrze się uzupełniają. Mapa strumienia wartości pozwala zobaczyć cały łańcuch i wskazać obszary do poprawy, a BPMN pozwala potem precyzyjnie zaprojektować nowy proces w tych obszarach i ewentualnie go zautomatyzować.

## BPEL i XPDL: języki wykonania i wymiany z przeszłości

Na stronie o [historii BPMN](/pl/knowledge/bpmn/introduction/history/) wspomniałem o dwóch formatach, które odgrywały ważną rolę w czasach BPMN 1.x. **WS-BPEL** (Web Services Business Process Execution Language), standard OASIS w wersji 2.0 z 2007 roku, był językiem wykonywania procesów opartych na usługach sieciowych. Nie miał notacji graficznej, więc diagramy BPMN tłumaczono na BPEL, żeby dało się je uruchomić. **XPDL** (XML Process Definition Language) od Workflow Management Coalition był formatem wymiany modeli między narzędziami i w wersji 2.x potrafił przechowywać diagramy BPMN 1.x.

Oba formaty straciły na znaczeniu po wydaniu BPMN 2.0, który ma własny format zapisu i własną semantykę wykonania. Wciąż można je spotkać w starszych systemach, ale nowe projekty praktycznie zawsze używają natywnego formatu BPMN.

## Kiedy co wybrać

Jeśli opisujesz przebieg pracy, w którym da się wskazać kolejność kroków, uczestników i decyzje, wybierz BPMN. Jeśli logika decyzji jest złożona i ma być zarządzana przez biznes, opisz ją w DMN i wywołaj z procesu. Jeśli praca jest w dużej mierze nieprzewidywalna i zależy od oceny eksperta, rozważ CMMN albo podproces ad hoc w BPMN, a w praktyce często także rozwiązanie spoza standardów. Jeśli chcesz najpierw zobaczyć cały łańcuch wartości i znaleźć marnotrawstwo, zacznij od mapy strumienia wartości. Jeśli opisujesz algorytm wewnątrz jednego systemu, wystarczy diagram aktywności UML albo zwykły schemat blokowy.

Wybór notacji nie jest wyborem na zawsze, a w dojrzałej organizacji wszystkie te techniki mogą żyć obok siebie. Ważne jest tylko to, żeby każda była używana do tego, do czego została zaprojektowana.

## Źródła

- [OMG: DMN](https://www.omg.org/spec/DMN/1.0/About-DMN) i [lista standardów modelowania biznesowego OMG](https://www.omg.org/spec/category/business-modeling/)
- [OMG: CMMN](https://www.omg.org/spec/CMMN/)
- [OMG: UML](https://www.omg.org/spec/UML/)
- [OASIS: WS-BPEL 2.0](https://docs.oasis-open.org/wsbpel/2.0/OS/wsbpel-v2.0-OS.html)
- [Workflow Management Coalition: XPDL](https://www.wfmc.org/standards/xpdl)
