---
title: "Antywzorce: przegląd"
description: "Skąd biorą się złe modele procesów, czym jest antywzorzec, jak rozpoznać problem, zanim trafi na produkcję, i jak strony tego rozdziału pokazują każdy problem na parze diagramów."
sidebar:
  order: 0
  label: "Przegląd"
---

Rozdział o [wzorcach](/pl/knowledge/bpmn/patterns/) zebrał rozwiązania, które działają. Ten rozdział zbiera ich przeciwieństwo: **antywzorce**, czyli rozwiązania, które wyglądają rozsądnie, są często stosowane i sprawiają kłopoty. Niektóre psują proces w czasie wykonania, inne sprawiają, że model wprowadza w błąd, a jeszcze inne tylko utrudniają jego czytanie i zmienianie. Każdy z nich jest na tyle powszechny, że większość modelujących popełnia go przynajmniej raz, i właśnie dlatego warto go znać.

## Skąd biorą się złe modele

Niewiele złych modeli rysują ludzie, którym nie zależy. Większość ma zrozumiałe przyczyny.

**Nawyki z innych notacji.** Schematy blokowe mają jeden rodzaj rombu decyzyjnego i nie znają pojęcia tokenu. Osoby do nich przyzwyczajone rysują bramki BPMN w ten sam sposób i są zaskoczone, gdy bramka równoległa scalająca czeka w nieskończoność. Diagramy torów ze starszych metod umieszczają w torach etapy, a w BPMN tory oznaczają odpowiedzialność.

**Modelowanie ścieżki szczęśliwej i dokładanie wyjątków później.** Model, który zaczyna się jako przypadek typowy i otrzymuje każdy wyjątek jako łatkę, tam gdzie akurat jest miejsce, kończy z krzyżującymi się przepływami, powielonymi krokami i scaleniami niewłaściwego typu.

**Mieszanie celów.** Model, który ma jednocześnie objaśniać proces biznesowi i działać w silniku, zbiera szczegóły techniczne, których biznes nie potrafi przeczytać, i uproszczenia, których silnik nie potrafi wykonać.

**Brak gry w tokeny.** Wiele błędów dałoby się znaleźć w kilka minut, przechodząc tokenami przez nietypowe ścieżki. Modele, które są tylko czytane, a nigdy nie „rozgrywane”, zachowują swoje błędy, dopóki nie znajdzie ich prawdziwa instancja.

**Brak przeglądu.** Autor czyta model tak, jak go zamierzył. Drugi czytelnik widzi to, co model faktycznie mówi.

## Wczesne rozpoznawanie problemów

Trzy praktyki wyłapują większość antywzorców, zanim wyrządzą szkodę. [Lista kontrolna przeglądu modelu](/pl/knowledge/bpmn/good-practices/review-checklist/) daje recenzentowi pytania, które warto zadać. [Gra w tokeny](/pl/knowledge/bpmn/execution/token-game/), rozegrana dla każdej ścieżki, znajduje błędy strukturalne. Automatyczny linting, dostępny w większości narzędzi do modelowania, wyłapuje problemy mechaniczne, takie jak bramki bez przepływu domyślnego, niepołączone elementy czy scalenia niewłaściwego typu, już w chwili ich narysowania.

## Jak zorganizowane są strony

Każda strona tego rozdziału grupuje pokrewne antywzorce. Dla każdego problemu opisuje, jak wygląda antywzorzec, dlaczego ludzie go stosują, co idzie nie tak i jak go naprawić. Tam, gdzie obraz pomaga, problem jest pokazany na parze diagramów: najpierw wersja błędna, potem poprawiona, na tym samym przykładzie, aby różnica była dobrze widoczna.

Rozdział obejmuje [błędy w przepływie](/pl/knowledge/bpmn/anti-patterns/flow-mistakes/), takie jak brak synchronizacji, zakleszczenia i decyzje ukryte w niewłaściwych elementach; [błędy w zdarzeniach](/pl/knowledge/bpmn/anti-patterns/event-mistakes/), takie jak błąd użyty dla normalnego wyniku czy sygnał użyty zamiast komunikatu; [błędy we współpracy](/pl/knowledge/bpmn/anti-patterns/collaboration-mistakes/), takie jak jedna pula dla wszystkich uczestników i tory użyte jako etapy; oraz [diagramy-spaghetti](/pl/knowledge/bpmn/anti-patterns/spaghetti/), czyli modele zbyt duże lub zbyt techniczne, aby dało się je zrozumieć.

## Źródła

- [Jan Mendling, Hajo Reijers i Wil van der Aalst: Seven process modeling guidelines (7PMG)](https://doi.org/10.1016/j.infsof.2009.08.004), Information and Software Technology, 2010
- [bpmnlint](https://github.com/bpmn-io/bpmnlint), biblioteka automatycznych reguł sprawdzających modele BPMN
