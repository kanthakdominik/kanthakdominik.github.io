---
title: "Słownik"
description: "Terminy BPMN po angielsku i po polsku, z krótkim wyjaśnieniem i odnośnikiem do strony, która opisuje je dokładnie."
sidebar:
  order: 100
---

Słownik zestawia angielskie terminy ze specyfikacji BPMN z polskimi odpowiednikami, których używam w całej tej bazie wiedzy. Tam, gdzie polska nazwa nie przyjęła się w praktyce, zostawiam termin angielski. Słownik rośnie razem z kolejnymi rozdziałami, a odnośniki prowadzą do stron, które opisują dany termin szczegółowo.

## Pojęcia ogólne

| Termin angielski | Termin polski | Znaczenie |
| --- | --- | --- |
| Business Process Model and Notation (BPMN) | BPMN | Standard OMG do modelowania procesów biznesowych; aktualna wersja to 2.0.2, zgodna z normą ISO/IEC 19510. Zob. [historia BPMN](/pl/knowledge/bpmn/introduction/history/). |
| process | proces | Przebieg pracy jednego uczestnika: zdarzenia, czynności i bramki połączone przepływami sekwencji. |
| process instance | instancja procesu | Jedno konkretne wykonanie procesu, na przykład obsługa jednej faktury. |
| private process | proces prywatny | Proces wewnętrzny organizacji, wykonywalny albo niewykonywalny. Zob. [rodzaje diagramów](/pl/knowledge/bpmn/introduction/diagram-types/). |
| public process | proces publiczny | Proces pokazujący tylko interakcje z innymi uczestnikami, bez kroków wewnętrznych. |
| executable process | proces wykonywalny | Proces przeznaczony do uruchomienia w silniku, oznaczony atrybutem `isExecutable="true"`. |
| orchestration | orkiestracja | Opis procesu z perspektywy jednego uczestnika, który steruje jego przebiegiem. |
| choreography | choreografia | Opis wymiany komunikatów między uczestnikami bez centralnego sterowania. |
| collaboration | współpraca | Diagram lub model pokazujący kilku uczestników i komunikaty, które wymieniają. |
| conversation | konwersacja | Logicznie powiązana grupa komunikatów między uczestnikami, rysowana jako sześciokąt. |
| conformance class | klasa zgodności | Zakres standardu, który narzędzie lub silnik musi obsługiwać. Zob. [poziomy modelowania i klasy zgodności](/pl/knowledge/bpmn/introduction/modelling-levels/). |
| token | token | Pojęcie pomocnicze opisujące, w którym miejscu procesu znajduje się wykonanie. |

## Elementy

| Termin angielski | Termin polski | Znaczenie |
| --- | --- | --- |
| flow object | obiekt przepływu | Wspólna nazwa zdarzeń, czynności i bramek. |
| event | zdarzenie | Coś, co się dzieje i wpływa na przebieg procesu; rysowane jako okrąg. |
| start event / intermediate event / end event | zdarzenie początkowe / pośrednie / końcowe | Zdarzenie rozpoczynające proces, występujące w jego trakcie albo go kończące. |
| boundary event | zdarzenie brzegowe | Zdarzenie przyczepione do krawędzi czynności, reagujące na coś w trakcie jej wykonywania. |
| activity | czynność | Praca wykonywana w procesie: zadanie, podproces albo wywołanie procesu. |
| task | zadanie | Niepodzielna czynność, na przykład zadanie użytkownika (user task) albo zadanie usługi (service task). |
| sub-process | podproces | Czynność złożona, która zawiera własny przebieg z elementów BPMN. |
| call activity | czynność wywołania (call activity) | Czynność uruchamiająca osobno zdefiniowany proces wielokrotnego użytku. |
| gateway | bramka | Element sterujący rozgałęzianiem i scalaniem przepływu; rysowana jako romb. |
| sequence flow | przepływ sekwencji | Linia ciągła ze strzałką, wyznaczająca kolejność wykonywania wewnątrz procesu. |
| message flow | przepływ komunikatów | Linia przerywana pokazująca komunikat między dwoma uczestnikami. |
| pool / participant | pula / uczestnik | Pula to graficzna reprezentacja uczestnika współpracy. |
| lane | tor | Podział puli według ról, działów lub systemów odpowiedzialnych za czynności. |
| data object | obiekt danych | Informacja tworzona lub używana przez proces w trakcie jednej instancji. |
| data store | magazyn danych | Trwałe źródło danych, z którego proces czyta lub do którego zapisuje. |
| artifact | artefakt | Element dodający informację bez wpływu na przebieg: adnotacja tekstowa, grupa. |

## Format pliku

| Termin angielski | Termin polski | Znaczenie |
| --- | --- | --- |
| metamodel | metamodel | Formalny opis klas, z których składa się model BPMN. Zob. [metamodel i format XML](/pl/knowledge/bpmn/introduction/metamodel-xml/). |
| BPMN Diagram Interchange (BPMN DI) | BPMN DI | Część standardu opisująca układ graficzny diagramu: położenie kształtów i przebieg linii. |
| extension elements | rozszerzenia | Mechanizm dodawania do modelu informacji spoza standardu, używany przez silniki do konfiguracji technicznej. |

## Przepływ i wykonanie

| Termin angielski | Termin polski | Znaczenie |
| --- | --- | --- |
| process definition | definicja procesu | Szablon procesu, czyli diagram opisujący przebieg pracy dla każdego przypadku. Zob. [proces, definicja i instancja](/pl/knowledge/bpmn/fundamentals/process-and-instance/). |
| conditional flow | przepływ warunkowy | Przepływ sekwencji wybierany tylko wtedy, gdy jego warunek jest spełniony; przy czynności oznaczany małym rombem. Zob. [przepływ sekwencji](/pl/knowledge/bpmn/fundamentals/sequence-flow/). |
| default flow | przepływ domyślny | Przepływ wybierany, gdy żaden inny przepływ warunkowy z tego samego elementu nie został wybrany; oznaczany ukośną kreską. |
| uncontrolled flow | przepływ niekontrolowany | Kilka przepływów bez warunków wychodzących z czynności, czyli niejawne rozgałęzienie równoległe. |
| association / data association | asocjacja / asocjacja danych | Linia kropkowana łącząca artefakty z elementami albo dane z czynnościami. Zob. [mapa elementów](/pl/knowledge/bpmn/fundamentals/element-families/). |
| text annotation / group | adnotacja tekstowa / grupa | Artefakty: komentarz dla czytelnika i wizualne zgrupowanie elementów, bez wpływu na wykonanie. |
| terminate end event | zdarzenie końcowe zakończenia (terminate) | Zdarzenie końcowe, które natychmiast kończy cały zakres, w którym się znajduje, wraz ze wszystkimi trwającymi w nim pracami; na najwyższym poziomie całą instancję. Zob. [zdarzenia końcowe](/pl/knowledge/bpmn/events/end-events/). |
| correlation | korelacja | Mechanizm przypisania przychodzącego komunikatu do właściwej, już trwającej instancji. |
| deadlock | zakleszczenie | Sytuacja, w której token czeka na coś, co nigdy nie nastąpi, na przykład scalenie równoległe po rozgałęzieniu wykluczającym. Zob. [token](/pl/knowledge/bpmn/fundamentals/tokens/). |
| happy path | ścieżka szczęśliwa | Najbardziej typowy przebieg procesu, bez wyjątków. Zob. [jak czytać diagram](/pl/knowledge/bpmn/fundamentals/reading-a-diagram/). |

## Zdarzenia

| Termin angielski | Termin polski | Znaczenie |
| --- | --- | --- |
| trigger | wyzwalacz | Czynnik, który powoduje wystąpienie zdarzenia łapiącego, albo to, co wytwarza zdarzenie rzucające: komunikat, czasomierz, błąd, sygnał i tak dalej. Pokazywany ikoną wewnątrz kółka. Zob. [przegląd zdarzeń](/pl/knowledge/bpmn/events/). |
| catching event / throwing event | zdarzenie łapiące / rzucające | Zdarzenie łapiące czeka na coś albo reaguje na coś (pusta ikona); zdarzenie rzucające coś wysyła lub ogłasza (wypełniona ikona). Zob. [zdarzenia pośrednie](/pl/knowledge/bpmn/events/intermediate-events/). |
| interrupting / non-interrupting event | zdarzenie przerywające / nieprzerywające | Zdarzenie przerywające anuluje pracę, do której jest przypięte (ciągła krawędź); nieprzerywające uruchamia dodatkową ścieżkę, a praca trwa dalej (przerywana krawędź). Zob. [zdarzenia brzegowe](/pl/knowledge/bpmn/events/boundary-events/). |
| event sub-process | podproces zdarzeniowy | Podproces bez przepływów wchodzących i wychodzących, uruchamiany przez swoje zdarzenie początkowe z wyzwalaczem, gdy trwa obejmujący go zakres. Zob. [zdarzenia początkowe](/pl/knowledge/bpmn/events/start-events/). |
| milestone | kamień milowy | Puste pośrednie zdarzenie rzucające, które oznacza, że proces osiągnął określony stan. |
| end of a path / end of an instance | koniec ścieżki / koniec instancji | Zdarzenie końcowe pochłania tylko token, który do niego dotarł; instancja kończy się, gdy nie zostaje w niej żaden token. Zob. [zdarzenia końcowe](/pl/knowledge/bpmn/events/end-events/). |
| transaction sub-process | podproces transakcyjny | Podproces z podwójną krawędzią, którego czynności albo wszystkie się udają, albo są razem cofane przez kompensację. Zob. [zdarzenia anulowania](/pl/knowledge/bpmn/events/cancel-events/). |
| compensation / compensation activity | kompensacja / czynność kompensująca | Cofnięcie skutków już zakończonej pracy przez czynność oznaczoną symbolem przewijania, przypiętą przez zdarzenie brzegowe kompensacji. Zob. [zdarzenia kompensacji](/pl/knowledge/bpmn/events/compensation-events/). |
| hazard | zagrożenie (hazard) | Wynik transakcji, którego nie da się czysto cofnąć; łapany zdarzeniem brzegowym błędu, bez automatycznej kompensacji. |
| error code / escalation code | kod błędu / kod eskalacji | Tożsamość błędu albo eskalacji, używana do dopasowania zdarzenia rzucającego do zdarzenia, które je łapie. Zob. [zdarzenia błędu](/pl/knowledge/bpmn/events/error-events/). |
| escalation | eskalacja | Powiadomienie przekazywane z zakresu poziomowi wyżej, które w odróżnieniu od błędu samo nie kończy żadnej pracy. Zob. [zdarzenia eskalacji](/pl/knowledge/bpmn/events/escalation-events/). |
| signal | sygnał | Informacja rozgłaszana do każdego procesu, który na nią czeka, bez adresata i bez korelacji. Zob. [zdarzenia sygnału](/pl/knowledge/bpmn/events/signal-events/). |
| timer: date / duration / cycle | czas: data / czas trwania / cykl | Trzy rodzaje definicji zdarzenia czasowego, zwykle zapisywane w ISO 8601. Zob. [zdarzenia czasowe](/pl/knowledge/bpmn/events/timer-events/). |
| link event | zdarzenie łącznika | Para zdarzeń pośrednich, która łączy dwa punkty tego samego poziomu procesu jak łącznik międzystronicowy. Zob. [zdarzenia łącznika](/pl/knowledge/bpmn/events/link-events/). |
| multiple / parallel multiple event | zdarzenie wielokrotne / równoległe wielokrotne | Zdarzenie z kilkoma wyzwalaczami, które występuje, gdy wystąpi którykolwiek z nich (wielokrotne) albo wszystkie (równoległe wielokrotne). Zob. [zdarzenia wielokrotne](/pl/knowledge/bpmn/events/multiple-events/). |

## Czynności

| Termin angielski | Termin polski | Znaczenie |
| --- | --- | --- |
| abstract task | zadanie ogólne | Zadanie bez typu, które zostawia otwartym sposób wykonania pracy. Zob. [zadanie ogólne](/pl/knowledge/bpmn/activities/abstract-task/). |
| user task / manual task | zadanie użytkownika / zadanie ręczne | Praca wykonywana przez człowieka ze wsparciem silnika procesów i bez niego. Zob. [zadania użytkownika i ręczne](/pl/knowledge/bpmn/activities/user-and-manual-task/). |
| potential owner / assignee | potencjalny właściciel / wykonawca | Osoby albo grupy, które mogą wykonać zadanie użytkownika, oraz osoba, której jest ono aktualnie przydzielone. |
| service task | zadanie usługi | Praca wykonywana przez system bez udziału człowieka. Zob. [zadanie usługi](/pl/knowledge/bpmn/activities/service-task/). |
| send task / receive task | zadanie wysyłania / zadanie odbioru | Komunikacja z innym uczestnikiem zamodelowana jako czynność. Zob. [zadania wysyłania i odbioru](/pl/knowledge/bpmn/activities/send-and-receive-task/). |
| script task | zadanie skryptu | Krótki fragment logiki uruchamiany przez sam silnik procesów. Zob. [zadanie skryptu](/pl/knowledge/bpmn/activities/script-task/). |
| business rule task | zadanie reguły biznesowej | Zadanie, które przekazuje decyzję regułom biznesowym, w praktyce zwykle decyzji DMN. Zob. [zadanie reguły biznesowej](/pl/knowledge/bpmn/activities/business-rule-task/). |
| activity marker | znacznik czynności | Symbol na dole czynności: pętla, wiele instancji, kompensacja, ad hoc albo zwinięty podproces. Zob. [przegląd czynności](/pl/knowledge/bpmn/activities/). |
| activity lifecycle | cykl życia czynności | Stany, przez które przechodzi czynność w trakcie wykonania procesu: nieaktywna, gotowa, aktywna, zakończona oraz stany niepowodzenia, przerwania i kompensacji. |
| idempotency | idempotentność | Właściwość, dzięki której powtórzenie operacji daje taki sam skutek jak jednokrotne wykonanie; kluczowa dla zadań usługi, które mogą być ponawiane. |
| embedded sub-process | podproces osadzony | Część procesu narysowana wewnątrz zaokrąglonego prostokąta, z własnymi zdarzeniami początkowymi i końcowymi, która tworzy osobny zakres. Zob. [podproces osadzony](/pl/knowledge/bpmn/activities/embedded-subprocess/). |
| scope | zakres | Kontekst, w którym działa część procesu: jej tokeny, jej dane i zdarzenia, które mogą ją przerwać. Proces, podproces i podproces zdarzeniowy tworzą własne zakresy. Zob. [podproces osadzony](/pl/knowledge/bpmn/activities/embedded-subprocess/). |
| transaction outcome | wynik transakcji | Jeden z trzech sposobów zakończenia podprocesu transakcyjnego: pomyślne zakończenie, anulowanie z kompensacją albo zagrożenie (hazard). Zob. [podproces transakcyjny](/pl/knowledge/bpmn/activities/transaction-subprocess/). |
| ad hoc sub-process | podproces ad hoc | Podproces, którego czynności nie mają ustalonej kolejności; wykonawcy decydują, co i kiedy zrobić, dopóki warunek zakończenia nie stwierdzi, że praca jest skończona. Zob. [podproces ad hoc](/pl/knowledge/bpmn/activities/ad-hoc-subprocess/). |
| completion condition | warunek zakończenia | Wyrażenie, które rozstrzyga, kiedy podproces ad hoc albo czynność wielu instancji jest skończona, nawet jeśli nie cała praca została wykonana. |
| call activity / global task | czynność wywołania / zadanie globalne | Czynność, która uruchamia osobno zdefiniowany proces albo zadanie globalne, możliwe do ponownego użycia w wielu miejscach. Zob. [czynność wywołania](/pl/knowledge/bpmn/activities/call-activity/). |
| standard loop / test before | pętla standardowa / sprawdzanie przed | Czynność powtarzana, dopóki spełniony jest warunek pętli; sprawdzanie przed decyduje, czy warunek jest obliczany przed pierwszym przebiegiem (while), czy po nim (do-while). Zob. [pętle](/pl/knowledge/bpmn/activities/loops/). |
| multi-instance activity | czynność wielu instancji | Czynność wykonywana raz dla każdego elementu kolekcji, sekwencyjnie (trzy poziome kreski) albo równolegle (trzy pionowe kreski). Zob. [czynności wielu instancji](/pl/knowledge/bpmn/activities/multi-instance/). |
| loop counter | licznik pętli | Liczba, która mówi każdemu przebiegowi pętli albo każdej instancji czynności wielu instancji, którym jest z kolei. |
| compensation activity | czynność kompensująca | Czynność oznaczona jako kompensująca, która działa tylko po to, by cofnąć zakończoną pracę, i nie należy do zwykłego przepływu. Zob. [czynność kompensująca](/pl/knowledge/bpmn/activities/compensation-activity/). |

## Bramki

| Termin angielski | Termin polski | Znaczenie |
| --- | --- | --- |
| diverging / converging gateway | bramka rozgałęziająca / scalająca | Bramka z jednym wejściem i kilkoma wyjściami, która rozgałęzia przepływ, albo z kilkoma wejściami i jednym wyjściem, która go scala. Zob. [przegląd bramek](/pl/knowledge/bpmn/gateways/). |
| block-structured model | model blokowo ustrukturyzowany | Model, w którym każde rozgałęzienie zamyka scalenie tego samego typu, zagnieżdżone jak nawiasy. |
| exclusive gateway (XOR) | bramka wykluczająca (XOR) | Wybiera dokładnie jedną ścieżkę: pierwszą z prawdziwym warunkiem, a w przeciwnym razie przepływ domyślny. Jako scalenie przepuszcza każdy token bez czekania. Zob. [bramka wykluczająca](/pl/knowledge/bpmn/gateways/exclusive/). |
| parallel gateway (AND) | bramka równoległa (AND) | Uruchamia wszystkie ścieżki wyjściowe; jako scalenie czeka na token na każdym przepływie wejściowym. Zob. [bramka równoległa](/pl/knowledge/bpmn/gateways/parallel/). |
| synchronisation | synchronizacja | Czekanie w scaleniu, aż dotrą wszystkie oczekiwane ścieżki, tak żeby następny krok wykonał się raz. |
| inclusive gateway (OR) | bramka włączająca (OR) | Uruchamia każdą ścieżkę z prawdziwym warunkiem; jako scalenie czeka na ścieżki, które mogą jeszcze dotrzeć. Zob. [bramka włączająca](/pl/knowledge/bpmn/gateways/inclusive/). |
| event-based gateway | bramka oparta na zdarzeniach | Czeka na kilka zdarzeń i wybiera ścieżkę tego, które nastąpi pierwsze. Zob. [bramka oparta na zdarzeniach](/pl/knowledge/bpmn/gateways/event-based/). |
| instantiating event-based gateway | bramka oparta na zdarzeniach tworząca instancję | Wariant bez przepływów wejściowych, który tworzy instancję procesu, gdy nastąpi pierwsze z jego zdarzeń, w formie wykluczającej albo równoległej. |
| complex gateway / activation condition | bramka złożona / warunek aktywacji | Bramka z własną regułą, na przykład dalszy ciąg po dwóch z trzech ścieżek; warunek aktywacji rozstrzyga, kiedy się uruchamia. Zob. [bramka złożona](/pl/knowledge/bpmn/gateways/complex/). |
| implicit split / implicit merge | niejawne rozgałęzienie / niejawne scalenie | Kilka przepływów wychodzących z czynności albo wchodzących do niej bezpośrednio, bez bramki. Zob. [rozgałęzianie i scalanie bez bramek](/pl/knowledge/bpmn/gateways/implicit-flows/). |

## Uczestnicy i współpraca

| Termin angielski | Termin polski | Znaczenie |
| --- | --- | --- |
| participant (role / entity) | uczestnik (rola / podmiot) | Niezależna strona współpracy, opisana jako rola, na przykład „Klient”, albo jako konkretna organizacja. Zob. [pule i uczestnicy](/pl/knowledge/bpmn/collaboration/pools/). |
| white-box pool / black-box pool | pula jako biała skrzynka / czarna skrzynka | Pula, która pokazuje proces uczestnika, oraz pusta pula, która pokazuje tylko, że uczestnik istnieje i wymienia komunikaty. Zob. [pule i uczestnicy](/pl/knowledge/bpmn/collaboration/pools/). |
| multi-instance participant | uczestnik wielu instancji | Pula oznaczona trzema pionowymi kreskami, reprezentująca kilku uczestników tego samego rodzaju, na przykład wielu oferentów. |
| nested lane | tor zagnieżdżony | Tor podzielony na kolejne tory, na przykład dział na zespoły. Zob. [tory](/pl/knowledge/bpmn/collaboration/lanes/). |
| handover | przekazanie | Miejsce, w którym przepływ sekwencji przechodzi z jednego toru do drugiego, a praca zmienia ręce. |
| message | komunikat | Każda forma komunikacji od jednego uczestnika do drugiego, niezależnie od kanału; treść niesiona przez przepływ komunikatów. Zob. [przepływ komunikatów](/pl/knowledge/bpmn/collaboration/message-flow/). |
| initiating / non-initiating message | komunikat inicjujący / odpowiadający | Komunikat, który rozpoczyna wymianę (biała koperta), i taki, który na niego odpowiada (szara koperta). |

## Dane i artefakty

| Termin angielski | Termin polski | Znaczenie |
| --- | --- | --- |
| data object reference | referencja do obiektu danych | Kształt na diagramie wskazujący obiekt danych; jeden obiekt danych można narysować kilka razy, za każdym razem w innym stanie. Zob. [obiekty danych](/pl/knowledge/bpmn/data/data-objects/). |
| collection | kolekcja | Obiekt danych (albo wejście lub wyjście danych) przechowujący listę elementów, oznaczony trzema pionowymi kreskami. |
| data state | stan danych | Stan obiektu danych w danym miejscu procesu, zapisywany w nawiasach kwadratowych po nazwie, na przykład „Wniosek [sprawdzony]”. |
| data input / data output | wejście danych / wyjście danych | To, czego proces albo czynność potrzebuje z zewnątrz, i to, co oddaje; razem tworzą jej interfejs danych. Zob. [wejścia i wyjścia danych](/pl/knowledge/bpmn/data/data-io/). |
| input-output specification / input set / output set | specyfikacja wejść i wyjść / zestaw wejść / zestaw wyjść | Formalna lista wejść i wyjść danych procesu albo czynności, pogrupowana w kombinacje, które wystarczają do startu albo są wytwarzane razem. |
| data input association / data output association | asocjacja danych wejściowych / wyjściowych | Kropkowane strzałki, które kopiują dane do elementu przed jego wykonaniem i z niego po zakończeniu. Zob. [asocjacje danych i właściwości](/pl/knowledge/bpmn/data/data-associations/). |
| property | właściwość | Zmienna procesu, czynności albo zdarzenia, której nie pokazuje się na diagramie; odpowiednik zmiennej lokalnej. |
| item definition | definicja elementu | Odwołanie do zewnętrznej definicji struktury elementu danych albo komunikatu, zwykle typu w XML Schema. |
| category value | wartość kategorii | To, co formalnie reprezentuje grupa: elementy w jej wnętrzu należą do nazwanej kategorii. Zob. [artefakty](/pl/knowledge/bpmn/data/artifacts/). |

## Semantyka wykonania

| Termin angielski | Termin polski | Znaczenie |
| --- | --- | --- |
| token game | gra w tokeny | Ręczne śledzenie tokenów na diagramie, element po elemencie, żeby sprawdzić, co naprawdę robi. Zob. [gra w tokeny](/pl/knowledge/bpmn/execution/token-game/). |
| scope | zakres | Kontekst z własnymi tokenami, danymi i procedurami obsługi zdarzeń, tworzony przez proces, podproces, podproces zdarzeniowy, wywołany proces albo instancję czynności wielu instancji. Zob. [zakresy i propagacja zdarzeń](/pl/knowledge/bpmn/execution/scopes-and-propagation/). |
| propagation | propagacja | Poszukiwanie procedury obsługi błędu albo eskalacji, postępujące na zewnątrz przez zagnieżdżone zakresy. |
| activity lifecycle | cykl życia czynności | Stany, przez które przechodzi czynność: nieaktywna, gotowa, aktywna, kończenie, zakończona, oraz alternatywne: nieudana, przerwana, wycofana i skompensowana. Zob. [cykl życia czynności](/pl/knowledge/bpmn/execution/activity-lifecycle/). |
| withdrawn | wycofana | Stan czynności albo zdarzenia, które było gotowe, ale nigdy nie stało się aktywne, na przykład przegranych w wyścigu przy bramce opartej na zdarzeniach. |
| completing | kończenie | Stan, w którym praca samej czynności jest wykonana, ale praca uruchomiona w jej imieniu, na przykład ścieżka nieprzerywającego zdarzenia brzegowego, jeszcze trwa. |
| hazard | hazard | Wynik transakcji, której nie da się czysto cofnąć; kończy się błędem, bez automatycznej kompensacji. Zob. [kompensacja i transakcje](/pl/knowledge/bpmn/execution/compensation-and-transactions/). |
| soundness | poprawność (soundness) | Własność modelu, w którym każda instancja może się zakończyć, nic nie zostaje po zakończeniu i każdy element jest osiągalny. Zob. [poprawność](/pl/knowledge/bpmn/execution/soundness/). |
| missing synchronisation | brak synchronizacji | Ścieżki równoległe scalone bez czekania, przez co wszystko za scaleniem wykonuje się raz na każdą ścieżkę. |
| dead element | martwy element | Element, do którego nie dociera żaden możliwy przebieg. |

## Choreografie i konwersacje

| Termin angielski | Termin polski | Znaczenie |
| --- | --- | --- |
| choreography task | zadanie choreografii | Interakcja między dwoma uczestnikami, rysowana jako zaokrąglony prostokąt z pasmem dla każdego uczestnika. Zob. [choreografie](/pl/knowledge/bpmn/choreography/choreography-diagrams/). |
| participant band | pasmo uczestnika | Pasek na czynności choreografii z nazwą uczestnika; niewypełniony dla uczestnika inicjującego, zacieniony dla pozostałych. |
| initiating participant | uczestnik inicjujący | Uczestnik, który wysyła pierwszy komunikat czynności choreografii. |
| return message | komunikat zwrotny | Odpowiedź w ramach zadania choreografii, rysowana jako zacieniona koperta. |
| sequencing rule | zasada kolejności | Inicjator czynności choreografii musi brać udział w czynności poprzedzającej. |
| sub-choreography / call choreography | podchoreografia / choreografia wywołania | Czynność choreografii, która zawiera własną choreografię albo odwołuje się do zdefiniowanej gdzie indziej (gruba ramka). Zob. [podchoreografie](/pl/knowledge/bpmn/choreography/sub-choreography/). |
| conversation node | węzeł konwersacji | Sześciokąt oznaczający grupę powiązanych, skorelowanych komunikatów między uczestnikami. Zob. [konwersacje](/pl/knowledge/bpmn/choreography/conversation-diagrams/). |
| sub-conversation / call conversation | podkonwersacja / konwersacja wywołania | Węzeł konwersacji, który zawiera dalsze konwersacje (znacznik plusa) albo odwołuje się do zdefiniowanej gdzie indziej (gruba ramka). |
| conversation link | łącze konwersacji | Podwójna linia łącząca węzeł konwersacji z uczestnikiem. |

## Wzorce

| Termin angielski | Termin polski | Znaczenie |
| --- | --- | --- |
| workflow pattern | wzorzec przepływu pracy | Powtarzająca się sytuacja w procesach, opisana niezależnie od notacji, z katalogu inicjatywy Workflow Patterns. Zob. [wzorce](/pl/knowledge/bpmn/patterns/). |
| multi-choice | wybór wielokrotny | Wybór jednej, kilku albo wszystkich ścieżek z pewnego zbioru, zależnie od niezależnych warunków; rozgałęzienie włączające. |
| synchronising merge | scalenie synchronizujące | Scalenie, które czeka dokładnie na wybrane ścieżki; scalenie włączające. Zob. [zaawansowane rozgałęzienia](/pl/knowledge/bpmn/patterns/advanced-branching/). |
| discriminator / partial join | dyskryminator / częściowe scalenie | Scalenie, które idzie dalej po zakończeniu pierwszej albo N z kilku ścieżek równoległych. |
| deferred choice | odroczony wybór | Wybór rozstrzygany przez to zdarzenie, które nastąpi pierwsze; bramka oparta na zdarzeniach. Zob. [stan i anulowanie](/pl/knowledge/bpmn/patterns/state-and-cancellation/). |
| milestone | kamień milowy | Reguła, że czynność jest możliwa tylko wtedy, gdy proces jest w określonym stanie. |
| cancel region | anulowanie obszaru | Zatrzymanie grupy czynności razem, zwykle zdarzeniem brzegowym na podprocesie. |
| four-eyes principle / separation of duties | zasada czterech oczu / rozdzielenie obowiązków | Reguła, że wrażliwe działanie muszą zatwierdzić dwie różne osoby. Zob. [zatwierdzanie](/pl/knowledge/bpmn/patterns/approvals/). |
| correlation key | klucz korelacji | Wartość wspólna dla komunikatu i instancji procesu, która wskazuje, do której instancji trafia komunikat. Zob. [komunikacja](/pl/knowledge/bpmn/patterns/messaging/). |
| saga | saga | Długotrwała transakcja podzielona na kroki, z których każdy ma krok kompensujący, który go cofa. Zob. [saga](/pl/knowledge/bpmn/patterns/saga/). |
| business error / technical failure | błąd biznesowy / awaria techniczna | Oczekiwany niekorzystny wynik obsługiwany w modelu, w odróżnieniu od awarii infrastruktury, która jest ponawiana i zamieniana w incydent. Zob. [obsługa wyjątków](/pl/knowledge/bpmn/patterns/exceptions/). |
| incident | incydent | Krok, który nie powiódł się z przyczyn technicznych i czeka na operatora, w silnikach takich jak Camunda. |

## Dobre praktyki

| Termin angielski | Termin polski | Znaczenie |
| --- | --- | --- |
| verb-object label | etykieta czasownik i rzeczownik | Konwencja nazewnictwa czynności, na przykład „Zarejestruj reklamację”. Zob. [nazewnictwo](/pl/knowledge/bpmn/good-practices/naming/). |
| decomposition | dekompozycja | Podział dużego procesu na podprocesy i czynności wywołania na kilku poziomach szczegółu. Zob. [dekompozycja](/pl/knowledge/bpmn/good-practices/decomposition/). |
| block-structured model | model o strukturze blokowej | Model, w którym każde rozgałęzienie jest zamknięte scaleniem tego samego typu, a bloki zagnieżdżają się jak nawiasy. |
| wait state | stan oczekiwania | Miejsce, w którym wykonywana instancja czeka, a silnik zapisuje jej stan, na przykład zadanie użytkownika, zdarzenie przechwytujące albo timer. Zob. [modelowanie pod automatyzację](/pl/knowledge/bpmn/good-practices/executable-models/). |
| idempotence | idempotencja | Własność kroku, którego dwukrotne wykonanie ma ten sam skutek co jednokrotne. |
| process instance migration | migracja instancji procesu | Przeniesienie działających instancji z jednej wersji procesu do innej. |

## Antywzorce

| Termin angielski | Termin polski | Znaczenie |
| --- | --- | --- |
| anti-pattern | antywzorzec | Rozwiązanie, które wygląda rozsądnie i jest często stosowane, ale sprawia kłopoty. Zob. [antywzorce](/pl/knowledge/bpmn/anti-patterns/). |
| deadlock | zakleszczenie | Stan, w którym instancja czeka w nieskończoność, na przykład na scaleniu równoległym po rozgałęzieniu wykluczającym. Zob. [błędy w przepływie](/pl/knowledge/bpmn/anti-patterns/flow-mistakes/). |
| black-box pool | pula jako czarna skrzynka | Pusta pula reprezentująca uczestnika, którego wewnętrzny proces nie jest modelowany. |
| spaghetti diagram | diagram-spaghetti | Model zbyt duży, splątany lub techniczny, aby dało się go prześledzić. Zob. [diagramy-spaghetti](/pl/knowledge/bpmn/anti-patterns/spaghetti/). |
| linting | linting | Automatyczne sprawdzanie modelu według zestawu reguł już w trakcie jego rysowania. |
