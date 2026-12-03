---
title: "Bramki: przegląd"
description: "Czym jest bramka w BPMN, dlaczego kieruje przepływem, ale sama niczego nie rozstrzyga, czym różni się rozgałęzianie od scalania, jakie jest pięć typów bramek i jak dobrze ich używać."
sidebar:
  order: 0
  label: "Przegląd"
---

Bramki to miejsca procesu, w których przepływ się rozgałęzia albo schodzi z powrotem. Rysuje się je jako romby, a znacznik wewnątrz rombu mówi, jak bramka się zachowuje. Bramki należą do najczęściej używanych elementów BPMN i zarazem do tych, przy których popełnia się najwięcej błędów, bo diagram może wyglądać zupełnie rozsądnie, a mimo to opisywać proces, który się zawiesza, wykonuje krok dwa razy albo nigdy się nie kończy. Ten rozdział opisuje każdy typ bramki na tyle dokładnie, żeby takie błędy dało się rozpoznać przy czytaniu diagramu.

## Bramka kieruje, nie rozstrzyga

Bramka nie jest pracą. Nie zajmuje czasu, nikt jej nie wykonuje i nie ma własnego wyniku. Patrzy tylko na sytuację w chwili, gdy dociera do niej token, i odpowiednio przesyła token dalej. Dlatego specyfikacja traktuje bramki jako osobną rodzinę obiektów przepływu, obok czynności i zdarzeń: sterują przepływem, ale nie są częścią tego, co proces robi.

To rozróżnienie ma praktyczną konsekwencję, którą warto traktować poważnie. Jeśli trzeba podjąć decyzję, na przykład czy wnioskodawca kredytu jest wiarygodny, podejmuje ją czynność: człowiek ocenia wniosek, usługa oblicza scoring albo zadanie reguły biznesowej oblicza tabelę DMN. Bramka za tą czynnością tylko odczytuje wynik i kieruje procesem. Diagram, na którym sama bramka nazywa się „Oceń zdolność kredytową”, ukrywa prawdziwą pracę w elemencie, który z definicji żadnej pracy nie wykonuje. Nie da się jej nikomu przydzielić, niczego w niej zmierzyć, a silnik nie potrafi jej wykonać. Poprawna postać to czynność „Oceń zdolność kredytową”, a po niej bramka „Zdolność kredytowa?”.

Jedynym wyjątkiem od zasady, że bramka nie zajmuje czasu, jest bramka oparta na zdarzeniach, która czeka na jedno z kilku zdarzeń. Ale i tam czekają w istocie zdarzenia za bramką; bramka wyraża tylko, że rywalizują one ze sobą.

## Rozgałęzianie i scalanie

Bramka może zrobić z przepływem jedną z dwóch rzeczy. Bramka **rozgałęziająca**, którą specyfikacja nazywa *diverging*, ma jeden przepływ wejściowy i kilka wyjściowych. Rozstrzyga, którymi ścieżkami pójdzie token albo tokeny. Bramka **scalająca**, w specyfikacji *converging*, ma kilka przepływów wejściowych i jeden wyjściowy. Rozstrzyga, kiedy ścieżki, które do niej docierają, mogą iść dalej jako jedna.

Ten sam typ bramki zachowuje się w obu rolach inaczej i to jest klucz do ich zrozumienia. Bramka wykluczająca jako rozgałęzienie wybiera jedną ścieżkę, a jako scalenie przepuszcza natychmiast każdy token, który do niej dotrze. Bramka równoległa jako rozgałęzienie uruchamia wszystkie ścieżki, a jako scalenie czeka na wszystkie. Dlatego każda strona tego rozdziału opisuje obie role osobno.

Specyfikacja pozwala też, żeby bramka miała jednocześnie kilka przepływów wejściowych i kilka wyjściowych, czyli żeby jeden romb scalał i rozgałęział w jednym kroku. Taka mieszana bramka jest poprawna, ale trudna w czytaniu, bo czytelnik musi z jednego symbolu odczytać dwa zachowania. Praktycznie każdy przewodnik stylu zaleca narysować zamiast niej dwie bramki: najpierw scalającą, a po niej rozgałęziającą.

## Pięć typów bramek

BPMN ma pięć typów bramek, które różnią się znacznikiem wewnątrz rombu.

**Bramka wykluczająca**, oznaczona literą X albo bez znacznika, wybiera dokładnie jedną z kilku ścieżek. To bramka dla alternatyw: albo to, albo tamto. Opisuje ją strona o [bramce wykluczającej](/pl/knowledge/bpmn/gateways/exclusive/).

**Bramka równoległa**, oznaczona znakiem plus, uruchamia od razu wszystkie ścieżki wyjściowe, a jako scalenie czeka, aż dotrą wszystkie ścieżki wejściowe. To bramka dla pracy, która dzieje się w tym samym czasie. Opisuje ją strona o [bramce równoległej](/pl/knowledge/bpmn/gateways/parallel/).

**Bramka włączająca**, oznaczona okręgiem, uruchamia każdą ścieżkę, której warunek jest prawdziwy, czyli jedną, kilka albo wszystkie. Jako scalenie czeka dokładnie na te ścieżki, które są jeszcze w drodze. To najbardziej elastyczna bramka i zarazem najtrudniejsza do zrozumienia; opisuje ją strona o [bramce włączającej](/pl/knowledge/bpmn/gateways/inclusive/).

**Bramka oparta na zdarzeniach**, oznaczona pięciokątem w podwójnym okręgu, wybiera ścieżkę nie według danych, lecz według tego, które zdarzenie nastąpi pierwsze. Opisuje ją strona o [bramce opartej na zdarzeniach](/pl/knowledge/bpmn/gateways/event-based/).

**Bramka złożona**, oznaczona gwiazdką, wyraża reguły, których inne bramki wyrazić nie potrafią, na przykład „idź dalej, gdy przyjdą dwie z trzech recenzji”. Jest rzadko używana i rzadko obsługiwana przez silniki; opisuje ją strona o [bramce złożonej](/pl/knowledge/bpmn/gateways/complex/).

Wreszcie proces może się też rozgałęziać i scalać bez żadnej bramki, przez narysowanie kilku przepływów wychodzących z czynności albo do niej wchodzących. Te niejawne rozgałęzienia i scalenia opisuje strona o [rozgałęzianiu i scalaniu bez bramek](/pl/knowledge/bpmn/gateways/implicit-flows/).

## Warunki i dane, które odczytują

Bramki wykluczające, włączające i złożone wybierają ścieżki za pomocą warunków zapisanych na wychodzących przepływach sekwencji. Warunek to wyrażenie na danych instancji procesu, na przykład „kwota wynosi co najwyżej 1000”. Na diagramie przeznaczonym dla ludzi warunek zapisuje się zwykle jako nazwę przepływu, w formie, która naturalnie brzmi po nazwie bramki: bramka pyta „Kwota szkody?”, a przepływy odpowiadają „do 1000”, „od 1000 do 10 000” i „w pozostałych przypadkach”. W modelu wykonywalnym warunek jest też zapisany jako formalne wyrażenie, które oblicza silnik; nazwa i wyrażenie powinny mówić to samo.

Bramka może odczytać tylko dane, które już istnieją w chwili, gdy dociera do niej token. To kolejny powód, dla którego decyzja należy do czynności przed bramką: czynność wytwarza wynik, a bramka go odczytuje.

Każda bramka z warunkami może też mieć jeden **przepływ domyślny**, oznaczony krótką kreską przy jego początku. Przepływ domyślny jest wybierany, gdy żaden warunek na pozostałych przepływach nie jest prawdziwy. Nie ma własnego warunku i gwarantuje, że token zawsze ma dokąd pójść. Przepływy warunkowe i domyślne w ogólności przedstawia strona o [przepływie sekwencji](/pl/knowledge/bpmn/fundamentals/sequence-flow/).

## Pary bramek

W większości dobrze zbudowanych procesów bramki występują parami: rozgałęzienie otwiera fragment procesu z kilkoma ścieżkami, a scalenie tego samego typu go zamyka. Rozgałęzienie wykluczające zamyka scalenie wykluczające, równoległe zamyka równoległe, włączające zamyka włączające. Proces zbudowany z takich par, zagnieżdżonych w sobie jak nawiasy, nazywa się blokowo ustrukturyzowanym. Łatwo go czytać, bo od razu widać, gdzie każdy fragment się zaczyna i kończy, i jest bezpieczny, bo para bramek tego samego typu sama z siebie nie spowoduje zakleszczenia ani podwojenia ścieżki.

Nie każdy proces może albo powinien być ściśle blokowy. Ścieżki mogą kończyć się osobno, każda własnym zdarzeniem końcowym, ścieżka może wracać w pętli, a ścieżka wyjątku może opuścić fragment i nigdy do niego nie wrócić. Ale gdy spotykają się rozgałęzienie i scalenie różnych typów, warto się zatrzymać, bo tam właśnie mieszkają klasyczne błędy: scalenie równoległe po rozgałęzieniu wykluczającym czeka bez końca na ścieżkę, która nigdy nie ruszyła, a scalenie wykluczające po rozgałęzieniu równoległym sprawia, że następne kroki wykonują się więcej niż raz. Oba przypadki wyjaśnia szczegółowo strona o [bramce równoległej](/pl/knowledge/bpmn/gateways/parallel/).

## Nazywanie bramek

Rozgałęziającą bramkę wykluczającą albo włączającą nazywa się zwykle krótkim pytaniem, a jej przepływy wyjściowe odpowiedziami. „Zamówienie kompletne?” z „tak” i „nie” albo „Kwota szkody?” z przedziałami czyta się naturalnie, a diagram jest zrozumiały bez otwierania żadnych właściwości. Bramki równoległej zwykle się nie nazywa, bo niczego nie wybiera. Bramki scalającej zwykle też nie, bo jej zachowanie wynika z typu. Bramkę opartą na zdarzeniach często zostawia się bez nazwy, bo to zdarzenia za nią mówią, na co proces czeka.

## Strony tego rozdziału

Rozdział ma po jednej stronie na każdy typ bramki. Strona o [bramce wykluczającej](/pl/knowledge/bpmn/gateways/exclusive/) opisuje wybór jednej ścieżki, kolejność warunków, przepływ domyślny i scalenie wykluczające. Strona o [bramce równoległej](/pl/knowledge/bpmn/gateways/parallel/) opisuje rozgałęzianie i synchronizację oraz typowe zakleszczenia. Strona o [bramce włączającej](/pl/knowledge/bpmn/gateways/inclusive/) opisuje wybór jednej lub wielu ścieżek i szczegółowo semantykę scalania włączającego. Strona o [bramce opartej na zdarzeniach](/pl/knowledge/bpmn/gateways/event-based/) opisuje wyścig zdarzeń, elementy, które mogą po niej wystąpić, i wariant, który uruchamia proces. Strona o [bramce złożonej](/pl/knowledge/bpmn/gateways/complex/) opisuje własne reguły aktywacji. Ostatnia strona, o [rozgałęzianiu i scalaniu bez bramek](/pl/knowledge/bpmn/gateways/implicit-flows/), opisuje wiele przepływów wychodzących z czynności i do niej wchodzących oraz to, kiedy jest to błąd, a kiedy przydatny skrót.

## Źródła

- [OMG: specyfikacja BPMN 2.0.2](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), podrozdział o bramkach (Gateways) i część o bramkach w rozdziale o semantyce wykonania (Execution Semantics)
- [Workflow Patterns initiative](http://www.workflowpatterns.com/patterns/control/), podstawowe wzorce przepływu sterowania jako tło dla rozgałęzień, scaleń i synchronizacji
