---
title: "Zadanie skryptu"
description: "Jak zadanie skryptu uruchamia fragment logiki wewnątrz silnika procesów, do czego się nadaje i gdzie leżą jego granice w porównaniu z zadaniami usługi i regułami biznesowymi."
sidebar:
  order: 5
---

Zadanie skryptu (script task), oznaczone małym zwojem papieru, to praca wykonywana przez sam silnik procesów, przez uruchomienie krótkiego skryptu. W odróżnieniu od zadania usługi, które przekazuje pracę zewnętrznemu systemowi albo kodowi poza silnikiem, zadanie skryptu niesie swoją logikę wewnątrz modelu. To czyni je wygodnym, a używane bez umiaru staje się źródłem modeli trudnych w utrzymaniu.

## Co mówi specyfikacja

Specyfikacja definiuje zadanie skryptu dwoma atrybutami: samym skryptem i jego formatem, na przykład typem MIME, który wskazuje język. Gdy token dotrze do zadania, silnik uruchamia skrypt, a gdy skrypt się skończy, zadanie się kończy. Skrypt jest częścią pliku BPMN. Specyfikacja nie narzuca żadnego języka; to, jakie języki są dostępne, zależy w całości od silnika.

## Do czego nadaje się zadanie skryptu

Zadanie skryptu nadaje się do małych przekształceń danych procesu, które należą do samego procesu i nie są warte osobnej usługi. Typowe przykłady to wyliczenie terminu z daty zapisanej w danych, połączenie kilku zmiennych w jedną, ustawienie flagi, którą odczyta późniejsza bramka, albo przygotowanie danych wejściowych następnego zadania w oczekiwanym przez nie kształcie. Taka logika jest krótka, nie ma skutków ubocznych poza instancją i nie musi być z niczym współdzielona.

W tych przypadkach zadanie skryptu ma prawdziwe zalety. Logika jest widoczna w modelu, działa bez dodatkowego wdrożenia, a czytelnik widzi, że w tym miejscu proces wykonuje obliczenie. Na diagramie opisowym zadanie skryptu mówi też czytelnikowi, że krok jest automatyczny i wewnętrzny, w odróżnieniu od zadania usługi, które angażuje inny system.

## Gdzie leżą jego granice

Zadanie skryptu staje się problemem, gdy rośnie. Skrypt na setki linii w pliku XML nie ma testów, przeglądu kodu w zwykłym sensie, debuggera ani możliwości ponownego użycia. Nie da się go wersjonować oddzielnie od procesu, a poprawka oznacza wdrożenie nowej wersji procesu. Skrypty, które wywołują zewnętrzne systemy, są jeszcze gorsze: wplatają logikę integracji w model i omijają ponowienia i obsługę błędów, które silnik zapewnia zadaniom usługi.

Przydatna zasada brzmi: zadanie skryptu powinno dać się przeczytać jednym spojrzeniem. Jeśli zrozumienie go wymaga przewijania albo jeśli rozmawia z czymkolwiek poza instancją, należy do zadania usługi z porządnym kodem za nim. Jeśli zawiera reguły biznesowe, na przykład progi rabatów albo limity zatwierdzeń, należy do [zadania reguły biznesowej](/pl/knowledge/bpmn/activities/business-rule-task/), gdzie reguły mogą utrzymywać osoby, do których należą.

## Skrypty poza zadaniami skryptu

Wiele silników dopuszcza skrypty i wyrażenia także w innych miejscach: w warunkach na przepływach sekwencji, w mapowaniach wejścia i wyjścia, w słuchaczach przypiętych do czynności. To nie są zadania skryptu i nie widać ich na diagramie, przez co jeszcze łatwiej ich nadużyć. Obowiązują je te same granice co zadania skryptu, z jedną dodatkową: logika, której czytelnik nie widzi na diagramie, powinna ograniczać się do tego, co ściśle techniczne.

:::note[Jak to obsługują silniki]
Camunda 7 uruchamia zadania skryptu przez interfejs skryptowy Javy, z językami takimi jak Groovy albo JavaScript dostępnymi, gdy ich silniki są na ścieżce klas, i może zapisać wynik w zmiennej. Camunda 8 oferuje dwie formy: zadanie skryptu, które oblicza wyrażenie FEEL wewnątrz silnika i zapisuje wynik w zmiennej, oraz zadanie skryptu realizowane przez job workera, które w praktyce zachowuje się jak zadanie usługi.
:::

## Częste błędy

Pierwszym błędem jest długi skrypt, który w istocie jest kawałkiem kodu aplikacji ukrytym w modelu. Drugim jest skrypt wywołujący zewnętrzne systemy z pominięciem obsługi błędów i ponowień silnika. Trzecim są reguły biznesowe zapisane jako warunki w skryptach, gdzie biznes nie może ich znaleźć ani zmienić. Czwartym jest wiele małych zadań skryptu, które tylko przekładają zmienne, przez co diagram się wydłuża, nie mówiąc czytelnikowi nic o biznesie; takie mapowania lepiej umieścić w mapowaniach wejścia i wyjścia zadań, które ich potrzebują.

## Źródła

- [OMG: specyfikacja BPMN 2.0.2](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), podrozdział o zadaniu skryptu (Script Task)
