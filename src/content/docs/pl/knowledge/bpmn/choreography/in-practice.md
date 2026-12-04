---
title: "Choreografie w praktyce"
description: "Dlaczego narzędzia do modelowania i silniki procesów prawie nie wspierają choreografii i konwersacji, czego praktycy używają zamiast nich i kiedy mimo to warto je narysować."
sidebar:
  order: 4
---

Choreografie i konwersacje są częścią BPMN od wersji 2.0 i rozwiązują prawdziwy problem: opis współpracy niezależnych stron bez opisywania ich wnętrza. A jednak w większości projektów nigdy się nie pojawiają. Ta strona wyjaśnia dlaczego, czego używa się w ich miejsce i w jakich sytuacjach nadal są najlepszym narzędziem.

## Dlaczego narzędzia rzadko je wspierają

Większość narzędzi BPMN jest zbudowana wokół diagramów procesów i współpracy, bo tego potrzebuje większość użytkowników i to wykonują silniki. Choreografie wymagają innego zestawu kształtów, czyli pasm uczestników, zacienionych kopert i wielopasmowych podchoreografii, oraz innego zestawu reguł walidacji, takich jak zasada kolejności i ograniczenia bramek opisane na stronach o [choreografiach](/pl/knowledge/bpmn/choreography/choreography-diagrams/) i [podchoreografiach](/pl/knowledge/bpmn/choreography/sub-choreography/). Dla producenta narzędzia to duża inwestycja dla małej grupy użytkowników.

Biblioteka bpmn-js, której ta strona używa do wyświetlania diagramów i na której opiera się Camunda Modeler, nie renderuje elementów choreografii ani konwersacji. Dlatego rysunki w tym rozdziale są statyczne, a nie interaktywne. Istnieją narzędzia wyspecjalizowane: chor-js, otwartoźródłowy modeler choreografii zbudowany na bpmn-js przez uniwersytecką grupę badawczą, potrafi tworzyć i wyświetlać diagramy choreografii w przeglądarce. Niektóre komercyjne pakiety do modelowania również wspierają choreografie w różnym stopniu. Zanim zacznie się polegać na którymkolwiek narzędziu, warto sprawdzić, czy potrafi wymieniać choreografie z innymi przez standardowy format XML, bo wsparcie dla tych części standardu jest nierówne.

## Dlaczego silniki ich nie wykonują

Silnik procesów wykonuje proces jednego uczestnika: jest dyrygentem orkiestracji. Choreografia z definicji dyrygenta nie ma, więc silnik nie ma czego wykonać. Można natomiast użyć choreografii jako specyfikacji i wyprowadzić z niej procesy poszczególnych uczestników albo monitorować, czy faktycznie wymieniane komunikaty są zgodne z uzgodnioną choreografią. Oba kierunki to tematy badawcze z działającymi prototypami, w tym podejściami, które sprawdzają choreografie na podstawie zapisów w blockchainie, ale żaden z nich nie jest standardową funkcją komercyjnych silników.

W praktyce oznacza to, że choreografia jest dokumentem, a nie programem. Jej wartość leży w umowie, którą utrwala, i w sprawdzeniach, które umożliwia, zanim cokolwiek zostanie zbudowane.

## Czego używa się zamiast nich

Gdy zespół musi opisać wymianę między stronami, najczęściej rysuje **diagram współpracy** z jedną pulą na stronę i przepływami komunikatów między nimi. Jeśli procesy wewnętrzne nie mają znaczenia, pozostałe strony rysuje się jako puste pule, czarne skrzynki, a szczegółowo pokazuje się tylko własny proces. Pokrywa to sporą część tego, co powiedziałaby choreografia, i obsługuje to każde narzędzie BPMN. Słabością jest to, że kolejność wymiany jest tylko domyślna, rozproszona po kilku procesach, a jeśli wszystkie pule są czarnymi skrzynkami, kolejności w ogóle nie widać. Strony o [przepływie komunikatów](/pl/knowledge/bpmn/collaboration/message-flow/) i [diagramach współpracy w praktyce](/pl/knowledge/bpmn/collaboration/collaboration-diagrams/) opisują to podejście.

Poza BPMN wymianę między systemami często opisuje się **diagramami sekwencji UML**, które pokazują komunikaty między uczestnikami w kolejności ich występowania i są dobrze znane programistom. Dla interfejsów technicznych używa się formatów opisujących kontrakt: OpenAPI dla synchronicznych API i AsyncAPI dla interfejsów opartych na zdarzeniach. Opisują one precyzyjnie pojedyncze komunikaty, ale mówią niewiele o kolejności wieloetapowej wymiany, czyli dokładnie o tej części, którą obejmuje choreografia.

## Kiedy warto narysować choreografię

Mimo słabego wsparcia narzędzi choreografia bywa najlepszym sposobem dojścia do porozumienia. Warto ją narysować, gdy kilka niezależnych organizacji musi uzgodnić wieloetapową wymianę, a żadna z nich nie powinna narzucać innym swojego procesu wewnętrznego; gdy przedmiotem dyskusji jest kolejność wymiany i decyzje w jej trakcie, a nie przetwarzanie po którejkolwiek stronie; i gdy wymianę trzeba sprawdzić pod kątem luk przed wdrożeniem, bo zasada kolejności ujawnia brakujące powiadomienia, które łatwo przeoczyć w osobnych procesach.

Diagram konwersacji warto rysować jeszcze częściej, bo jest na tyle prosty, że da się go naszkicować ręcznie na tablicy, a mimo to jest użyteczny. Na początku każdego projektu, który łączy wiele stron, jedna strona pokazująca, kto komunikuje się z kim i o czym, oszczędza wiele spotkań.

Jeśli dostępne narzędzie nie potrafi rysować choreografii, idee nadal mają zastosowanie. Diagram współpracy można sprawdzić tymi samymi pytaniami: czy każda strona dowiaduje się wszystkiego, czego potrzebuje, zanim zacznie działać, czy każda decyzja opiera się na danych, które ma jej właściciel, i czy każda strona wie, która alternatywa została wybrana? Te pytania są prawdziwym wkładem choreografii i można je zadać każdemu modelowi wymiany.

:::note[Jak to obsługują silniki]
Ani Camunda 7, ani Camunda 8 nie wykonują choreografii ani diagramów konwersacji, a Camunda Modeler nie ma dla nich kształtów. W projektach z Camundą wymianę z partnerami modeluje się jako diagramy współpracy z wykonywalną pulą dla własnego procesu i pustymi pulami dla partnerów, a komunikaty koreluje się przez nazwy komunikatów i klucze korelacji.
:::

## Źródła

- [OMG: specyfikacja BPMN 2.0.2](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), rozdziały Choreography i Collaboration oraz rozdział o zgodności, który traktuje modelowanie choreografii jako osobny typ zgodności
- [chor-js](https://github.com/bptlab/chor-js), modeler choreografii zbudowany na bpmn-js
- [bpmn-js](https://github.com/bpmn-io/bpmn-js), biblioteka do renderowania i modelowania używana na tej stronie
