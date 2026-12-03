---
title: "Po co jest BPMN"
description: "Jaki problem rozwiązuje BPMN, komu służy, do czego się nadaje i czego celowo nie modeluje."
sidebar:
  order: 2
---

BPMN istnieje po to, żeby różne osoby mogły patrzeć na ten sam proces i rozumieć go w ten sam sposób. Brzmi to banalnie, ale w praktyce właśnie brak wspólnego rozumienia jest najczęstszą przyczyną nieudanych projektów usprawniania i automatyzacji procesów. Ta strona wyjaśnia, jaki dokładnie problem rozwiązuje notacja, do czego się ją wykorzystuje i gdzie kończy się jej zakres.

## Problem: każdy widzi inny proces

Weźmy prosty przykład obsługi faktury kosztowej. Księgowa wie, że fakturę trzeba sprawdzić pod względem formalnym. Kierownik wie, że musi ją zatwierdzić, ale nie wie, co się z nią działo wcześniej. Dział IT wie, że system finansowo-księgowy przyjmuje polecenie zapłaty przez jakiś interfejs. Audytor chce wiedzieć, kto i kiedy podjął decyzję o płatności. Każda z tych osób ma w głowie fragment procesu, a nikt nie ma całości. Kiedy zbiorą się, żeby proces poprawić albo zautomatyzować, okazuje się, że ich opisy się nie zgadzają, a słowne ustalenia z warsztatów po tygodniu każdy pamięta inaczej.

Rysunek pomaga, ale tylko pod warunkiem, że wszyscy czytają go tak samo. Jeśli jedna osoba rysuje decyzję jako romb, inna jako prostokąt z pytajnikiem, a trzecia w ogóle jej nie rysuje, bo „to oczywiste”, to diagram tylko przenosi nieporozumienie z rozmowy na papier. BPMN rozwiązuje ten problem, ustalając jeden słownik symboli o ściśle określonym znaczeniu. Okrąg to zawsze zdarzenie, prostokąt z zaokrąglonymi rogami to zawsze czynność, romb to zawsze bramka, a linia ciągła ze strzałką to zawsze kolejność wykonywania. Te znaczenia nie zależą od narzędzia, firmy ani osoby, która rysuje.

## Wspólny język dla biznesu i IT

Najważniejszą cechą BPMN jest to, że ten sam diagram może służyć różnym odbiorcom na różnych etapach. Na początku analityk i osoby z biznesu rysują proces na wysokim poziomie, żeby uzgodnić, jak on wygląda dziś albo jak ma wyglądać jutro. Taki diagram jest prosty i nie zawiera szczegółów technicznych. Później ten sam model może być uzupełniany o szczegóły: obsługę wyjątków, limity czasu, komunikację z innymi uczestnikami. Na końcu, jeśli proces ma być zautomatyzowany, programista dodaje do niego informacje potrzebne silnikowi, na przykład to, który system wywołać w danym zadaniu i jakie dane przekazać.

Kluczowe jest to, że na każdym z tych etapów diagram pozostaje czytelny dla wszystkich. Kierownik działu nie musi rozumieć konfiguracji technicznej zadania, żeby zobaczyć, że po trzech dniach bez decyzji system wysyła mu przypomnienie. Programista nie musi zgadywać, co miał na myśli analityk, bo znaczenie każdego elementu jest opisane w specyfikacji. To właśnie odróżnia BPMN od zwykłych schematów blokowych i od narzędzi, w których model biznesowy i implementacja to dwa zupełnie różne artefakty.

## Do czego BPMN się używa

Można wyróżnić cztery główne zastosowania, które w praktyce często się przenikają.

Pierwsze to **dokumentacja**. Organizacja opisuje swoje procesy, żeby nowi pracownicy wiedzieli, jak pracować, żeby spełnić wymagania regulacyjne albo audytowe, albo po prostu żeby mieć wspólny punkt odniesienia. Tu liczy się przede wszystkim czytelność, a poziom szczegółu jest umiarkowany.

Drugie to **analiza i usprawnianie**. Zespół rysuje proces w obecnej postaci, szuka w nim zbędnych kroków, oczekiwania, przekazań odpowiedzialności i miejsc, w których rodzą się błędy, a następnie rysuje proces docelowy. Do tego potrzebny jest już większy poziom szczegółu, w szczególności ścieżki wyjątków, bo to w nich zwykle kryje się najwięcej problemów.

Trzecie to **komunikacja między organizacjami**. Kiedy dwie firmy integrują swoje procesy, na przykład sklep i firma kurierska, diagram współpracy pokazuje, jakie komunikaty sobie wysyłają, w jakiej kolejności i co się dzieje, gdy odpowiedź nie przychodzi. Każda strona może przy tym ukryć swój wewnętrzny proces i pokazać tylko interfejs.

Czwarte to **automatyzacja**. Model BPMN jest wdrażany do silnika procesów, który tworzy instancje procesu, przydziela zadania ludziom, wywołuje systemy, pilnuje terminów i zapisuje historię. W tym zastosowaniu diagram przestaje być ilustracją, a staje się kodem źródłowym procesu. Każda nieścisłość w modelu przekłada się wtedy na błąd w działaniu.

## Czego BPMN nie modeluje

Równie ważne jak to, do czego BPMN służy, jest to, czego celowo nie obejmuje. Twórcy standardu świadomie ograniczyli jego zakres do procesów, czyli do przebiegu pracy w czasie. Kto próbuje użyć BPMN do czegoś innego, zwykle kończy z diagramem, który jest nieczytelny albo wprowadza w błąd.

BPMN nie opisuje **struktury organizacyjnej**. Tory na diagramie pokazują, kto wykonuje daną czynność w tym konkretnym procesie, ale nie są schematem organizacyjnym firmy. Nie wynika z nich, kto komu podlega ani jakie działy istnieją.

BPMN nie jest **modelem danych**. Na diagramie można pokazać obiekty danych, które proces czyta i tworzy, ale nie opisuje się ich struktury, pól ani relacji. Do tego służą inne modele, na przykład diagramy klas UML albo schematy baz danych.

BPMN nie służy do zapisywania **złożonych reguł biznesowych**. Bramka może pokierować procesem w zależności od wyniku decyzji, ale sama logika decyzji, na przykład tabela ustalająca rabat na podstawie wartości zamówienia, segmentu klienta i historii zakupów, powinna być opisana osobno. OMG wydało do tego osobny standard, DMN, a w BPMN wywołuje się decyzję przez zadanie reguły biznesowej.

BPMN słabo nadaje się do opisu **pracy nieustrukturyzowanej**, w której kolejność kroków zależy w dużej mierze od oceny człowieka i zmienia się z przypadku na przypadek. Standard ma na to tylko ograniczone środki, na przykład podproces ad hoc. Dla takich sytuacji OMG przygotowało standard CMMN, oparty na zupełnie innym sposobie myślenia o pracy.

BPMN nie opisuje też **strategii, celów ani wskaźników**, nie jest językiem do projektowania ekranów i nie jest językiem programowania. Nawet w modelu wykonywalnym logika techniczna, na przykład wywołanie usługi czy przekształcenie danych, jest zapisywana w kodzie albo w konfiguracji silnika, a diagram pokazuje tylko, kiedy i w jakim kontekście ona się wykonuje.

## Dlaczego standard, a nie dowolny rysunek

Można zapytać, po co trzymać się formalnego standardu, skoro prosty rysunek w narzędziu graficznym też coś pokazuje. Odpowiedź ma kilka warstw. Standard oznacza, że ludzie uczą się notacji raz i mogą jej używać w każdej firmie i każdym narzędziu. Oznacza też, że model jest zapisany w formacie, który da się przenieść między narzędziami i który nie jest własnością jednego producenta, więc organizacja nie zamyka się na jednym dostawcy. Wreszcie standard z opisaną semantyką wykonania pozwala zweryfikować model automatycznie: narzędzie potrafi wskazać bramkę, która może zablokować proces, albo ścieżkę, która nigdy się nie skończy. Na rysunku bez znaczenia formalnego takie błędy wychodzą dopiero w praktyce.

Jest też argument mniej oczywisty. Notacja z precyzyjnym znaczeniem zmusza do precyzyjnego myślenia. Kiedy analityk musi zdecydować, czy dwie czynności wykonują się równolegle, czy jedna po drugiej, albo czy zdarzenie przerywa pracę, czy tylko uruchamia dodatkową ścieżkę, zadaje pytania, których przy luźnym rysunku nikt by nie zadał. Bardzo często to właśnie te pytania okazują się najcenniejszym wynikiem modelowania.

## Źródła

- [OMG: specyfikacja BPMN 2.0.2](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), w szczególności rozdział o zakresie i celach standardu
- [OMG: DMN](https://www.omg.org/spec/DMN/) i [CMMN](https://www.omg.org/spec/CMMN/), standardy uzupełniające BPMN
