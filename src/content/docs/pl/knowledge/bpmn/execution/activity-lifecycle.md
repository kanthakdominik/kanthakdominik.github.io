---
title: "Cykl życia czynności"
description: "Stany, przez które przechodzi każda czynność BPMN, od nieaktywnej po zakończoną, nieudaną, przerwaną albo skompensowaną, przejścia między nimi i to, co wyjaśniają w sprawie zdarzeń brzegowych, pętli i podprocesów."
sidebar:
  order: 3
---

Każda czynność w działającym procesie przechodzi przez określony ciąg stanów. Specyfikacja opisuje je jako cykl życia, niewielką maszynę stanów z kilkoma stanami i przejściami między nimi. [Przegląd czynności](/pl/knowledge/bpmn/activities/) krótko wprowadził ten cykl. Ta strona opisuje go w całości, bo wyjaśnia wiele reguł, które bez niego wyglądają na przypadkowe: kiedy nasłuchują zdarzenia brzegowe, dlaczego kompensacja dotyczy tylko niektórych czynności, co zapisuje historia silnika i co oznacza „anulowane” w przypadku zadania.

## Ścieżka główna: od nieaktywnej do zakończonej

Czynność zaczyna jako **nieaktywna** (inactive). Nic się z nią jeszcze nie stało; nie dotarł do niej żaden token. Większość czynności w większości instancji pozostaje nieaktywna na zawsze, bo instancja idzie inną ścieżką.

Gdy na przepływie wejściowym pojawia się token, czynność staje się **gotowa** (ready). Gotowość oznacza, że czynność została osiągnięta i może się rozpocząć, ale może jeszcze czekać na coś, czego potrzebuje, zwykle na dane wejściowe. W większości praktycznych przypadków przejście z gotowości do następnego stanu jest natychmiastowe.

Gdy czynność rzeczywiście zaczyna pracę, staje się **aktywna** (active). Zadanie użytkownika pojawia się na czyjejś liście zadań, zadanie usługi wywołuje swoją usługę, podproces kładzie token w swoim wewnętrznym zdarzeniu startowym. Dopóki czynność jest aktywna, jej zdarzenia brzegowe nasłuchują swoich wyzwalaczy.

Gdy praca jest wykonana, czynność wchodzi w stan **kończenia** (completing). Ten stan pośredni istnieje, bo w imieniu czynności może jeszcze trwać jakaś praca: nieprzerywające zdarzenie brzegowe mogło uruchomić ścieżkę, która jeszcze się nie skończyła, albo w podprocesie wciąż są tokeny. Czynność pozostaje w stanie kończenia, dopóki cała taka praca się nie zakończy.

Wtedy czynność staje się **zakończona** (completed). Jej dane wyjściowe zostają zapisane, tokeny trafiają na przepływy wyjściowe, a instancja idzie dalej.

## Ścieżki alternatywne

Cykl życia ma trzy wyjścia inne niż pomyślne zakończenie.

**Niepowodzenie i stan nieudany** (failing, failed). Jeśli coś pójdzie źle, gdy czynność jest aktywna, na przykład wewnątrz podprocesu zostanie rzucony błąd albo usługa zgłosi błąd biznesowy, czynność przechodzi w stan niepowodzenia, a potem w stan nieudany. Jeśli błąd przechwyci zdarzenie brzegowe błędu, proces idzie dalej ścieżką tego zdarzenia; sama czynność pozostaje nieudana. Jeśli nic go nie przechwyci, błąd przechodzi do zakresu nadrzędnego, jak opisuje strona o [zakresach i propagacji](/pl/knowledge/bpmn/execution/scopes-and-propagation/).

**Przerywanie i stan przerwany** (terminating, terminated). Jeśli czynność zostaje zatrzymana z zewnątrz w trakcie działania, przechodzi w stan przerywania, a potem w stan przerwany. Dzieje się tak, gdy odpala przerywające zdarzenie brzegowe na czynności, gdy startuje przerywający podproces zdarzeniowy w zakresie nadrzędnym, gdy w tym samym zakresie zostanie osiągnięte zdarzenie końcowe zakończenia albo gdy wyścig przy bramce opartej na zdarzeniach wygra inne zdarzenie. Przerwana czynność nie poniosła porażki; została po prostu ucięta.

**Wycofanie** (withdrawn). Czynność, która była gotowa, ale nigdy nie stała się aktywna, może zostać wycofana. Typowy przypadek to bramka oparta na zdarzeniach: wszystkie zdarzenia i zadania odbioru za nią są gotowe, pierwsze wyzwolone staje się aktywne, a pozostałe zostają wycofane.

## Kompensacja

Zakończona czynność może później zostać skompensowana, jeśli ma procedurę kompensacji i kompensacja zostanie dla niej wyzwolona. Przechodzi wtedy w stan **kompensowania** (compensating), gdy działa jej czynność kompensacyjna, i w stan **skompensowana** (compensated), gdy ta czynność się zakończy. Jeśli sama kompensacja się nie powiedzie, czynność kończy jako nieudana.

Z cyklu życia wynikają dwie reguły. Kompensować można tylko czynności zakończone: czynność nieudana, przerwana albo taka, która nigdy się nie wykonała, nie ma czego cofać, przynajmniej z punktu widzenia modelu. A kompensacja jest osobnym etapem po zakończeniu, a nie odwróceniem przejść; czynność nie wraca do stanu nieaktywnego, tylko przechodzi dalej, do stanu skompensowanego. Cały mechanizm opisuje strona o [kompensacji i transakcjach](/pl/knowledge/bpmn/execution/compensation-and-transactions/).

## Co wyjaśnia cykl życia

**Zdarzenia brzegowe nasłuchują tylko wtedy, gdy ich czynność jest aktywna.** Brzegowy timer zaczyna odliczanie, gdy zadanie staje się aktywne, i przestaje, gdy zadanie się kończy, zawodzi albo zostaje przerwane. Błędu, który wydarzy się przed startem czynności albo po jej zakończeniu, jej zdarzenie brzegowe nie przechwyci. Dlatego timer przyczepiony do zadania mierzy czas trwania tego zadania i nic poza nim.

**Zdarzenia przerywające i nieprzerywające prowadzą do różnych stanów.** Przerywające zdarzenie brzegowe przenosi czynność w stan przerywania. Nieprzerywające pozostawia ją aktywną, ale dodatkowa ścieżka, którą uruchamia, musi się skończyć, zanim czynność opuści stan kończenia.

**Pętle i czynności wielu instancji mają cykl życia dla każdego powtórzenia.** Czynność wielu instancji jako całość jest aktywna, dopóki działa którakolwiek instancja, a każda instancja wewnętrzna ma własny cykl życia. Gdy spełni się warunek zakończenia, instancje wewnętrzne, które wciąż są aktywne, zostają przerwane, a czynność wielu instancji się kończy.

**Podprocesy zagnieżdżają cykle życia.** Podproces jest aktywny, dopóki działa jego wewnętrzny przepływ, a każda czynność w środku ma własny cykl życia. Gdy podproces zostaje przerwany, przerwana zostaje też każda aktywna czynność w jego wnętrzu.

## Cykl życia w monitoringu i historii

Cykl życia to właśnie to, co pokazują narzędzia monitorujące. Czynność oznaczona jako aktywna w działającej instancji jest w stanie aktywnym; czynność pokazana jako zakończona osiągnęła stan zakończony; czynność pokazana jako anulowana albo przerwana została ucięta. Tabele historii w silnikach przechowują czas rozpoczęcia, czas zakończenia i stan końcowy każdej instancji czynności. Znajomość cyklu życia pomaga je poprawnie czytać: zadanie użytkownika, które po trzech dniach skończyło się jako przerwane, nie zostało źle wykonane, tylko wyprzedził je timer, anulowanie albo inne zdarzenie.

:::note[Jak to obsługują silniki]
Camunda 7 i Camunda 8 stosują uproszczone wersje tego cyklu życia. Elementy są aktywowane, a potem kończone albo przerywane; stany gotowości i kończenia nie są widoczne jako osobne stany. Awarie techniczne, które zatrzymują czynność, takie jak wyjątek w delegacie albo zadanie, któremu skończyły się ponowienia, są pokazywane jako incydenty na aktywnym elemencie, a nie jako stan nieudany; czynność pozostaje aktywna, dopóki incydent nie zostanie rozwiązany. Kompensacja, tam gdzie jest obsługiwana, widoczna jest jako wykonanie procedury kompensacji dla każdej zakończonej czynności.
:::

## Częste nieporozumienia

Pierwsze nieporozumienie to oczekiwanie, że brzegowy timer obejmie czas przed startem zadania, na przykład czas, w którym zadanie czeka w kolejce, aż ktoś je podejmie. W kategoriach BPMN zadanie jest już aktywne, gdy czeka na człowieka, więc timer biegnie, ale nie obejmuje czasu sprzed dotarcia tokenu. Drugie to oczekiwanie kompensacji dla czynności, która została przerwana przed zakończeniem. Trzecie to odczytywanie stanu „przerwana” w narzędziu monitorującym jako porażki, podczas gdy zwykle oznacza on, że pierwszeństwo miało inne zdarzenie.

## Źródła

- [OMG: specyfikacja BPMN 2.0.2](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), rozdział Execution Semantics, sekcja o czynnościach i diagram cyklu życia czynności
