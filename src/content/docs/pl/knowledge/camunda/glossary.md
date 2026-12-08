---
title: "Słownik"
description: "Pojęcia Camundy z obu wersji, z angielskimi odpowiednikami, krótkim wyjaśnieniem i linkiem do rozdziału, który opisuje każde z nich."
sidebar:
  order: 21
---

Słownik zbiera pojęcia używane w całej sekcji Camunda, pogrupowane według tego, gdzie należą: platforma Camunda 8, sposób wykonywania procesów w Camundzie 8, Camunda 7 oraz decyzje. Ostatnia grupa wymienia pojęcia, które istnieją w obu wersjach, ale znaczą coś innego, bo właśnie tam zaczyna się większość nieporozumień w mieszanych zespołach. Same pojęcia BPMN są w [słowniku BPMN](/pl/knowledge/bpmn/glossary/).

## Platforma Camunda 8

| Pojęcie | Termin angielski | Znaczenie |
| --- | --- | --- |
| Orchestration Cluster | Orchestration Cluster | Rdzeń Camundy 8: Zeebe, Operate, Tasklist, Admin i REST API, od wersji 8.8 dostarczane jako jedna aplikacja. Zob. [architektura](/pl/knowledge/camunda/camunda-8/architecture/). |
| Zeebe | Zeebe | Silnik procesów Camundy 8, rozproszony silnik, który trzyma stan w replikowanym logu zamiast w relacyjnej bazie danych. |
| broker | broker | Węzeł Zeebe, który przechowuje partycje i wykonuje procesy. |
| gateway | gateway | Punkt wejścia klastra, który przyjmuje żądania klientów i przekazuje je do właściwego brokera. Nie mylić z bramką BPMN. |
| partycja | partition | Wycinek stanu silnika; instancje procesów są rozłożone na partycje i w ten sposób Zeebe się skaluje. |
| współczynnik replikacji | replication factor | Liczba kopii każdej partycji przechowywanych na różnych brokerach. |
| eksporter | exporter | Komponent, który kopiuje rekordy silnika do secondary storage na potrzeby aplikacji webowych i wyszukiwania. |
| secondary storage | secondary storage | Baza czytana przez Operate, Tasklist i zapytania wyszukujące: Elasticsearch, OpenSearch albo, od wersji 8.9, relacyjna baza danych. |
| Operate | Operate | Aplikacja webowa do monitorowania instancji procesów i rozwiązywania incydentów. Zob. [Operate](/pl/knowledge/camunda/camunda-8/operate/). |
| Tasklist | Tasklist | Aplikacja webowa, w której ludzie pracują z zadaniami użytkownika. Zob. [zadania ludzkie](/pl/knowledge/camunda/camunda-8/human-tasks/). |
| Optimize | Optimize | Raporty i analityka procesów oparte na danych silnika. Zob. [Optimize](/pl/knowledge/camunda/camunda-8/optimize/). |
| Admin | Admin | Użytkownicy, grupy, role, tenanty i uprawnienia wewnątrz Orchestration Cluster. Zob. [bezpieczeństwo](/pl/knowledge/camunda/camunda-8/security/). |
| Management Identity | Management Identity | Zarządzanie tożsamością dla komponentów poza klastrem, takich jak Optimize i Hub. |
| Hub | Hub | Od wersji 8.10 aplikacja webowa do modelowania, współpracy i zarządzania klastrami, zastępująca Web Modeler i Console. Zob. [Hub i Modeler](/pl/knowledge/camunda/camunda-8/hub-and-modeler/). |
| Desktop Modeler | Desktop Modeler | Aplikacja desktopowa do modelowania BPMN, DMN i formularzy. |
| konektor | connector | Integracja wielokrotnego użytku, konfigurowana w modelu zamiast programowana: konektory wychodzące wywołują systemy, przychodzące uruchamiają albo kontynuują procesy. Zob. [integracje](/pl/knowledge/camunda/camunda-8/integrations/). |
| szablon elementu | element template | Opis w JSON, który zamienia ogólne zadanie w skonfigurowany element z formularzem w modelerze; na nim zbudowane są konektory. |
| Self-Managed | Self-Managed | Uruchamianie Camundy 8 na własnej infrastrukturze, zwykle na Kubernetesie z chartem Helm. Zob. [wdrożenie](/pl/knowledge/camunda/camunda-8/deployment/). |
| SaaS | SaaS | Camunda 8 utrzymywana przez Camundę jako usługa w chmurze. |
| tenant | tenant | Logiczne rozdzielenie procesów i danych różnych klientów albo jednostek w ramach jednego klastra. |

## Jak Camunda 8 wykonuje pracę

| Pojęcie | Termin angielski | Znaczenie |
| --- | --- | --- |
| job | job | Jednostka pracy, którą silnik tworzy, gdy token dociera do zadania serwisowego lub podobnego elementu, czekająca na odebranie przez workera. |
| job worker | job worker | Kod w Twojej aplikacji, który aktywuje joby jednego typu, wykonuje pracę i je kończy. Zob. [programowanie](/pl/knowledge/camunda/camunda-8/development/). |
| typ joba | job type | Nazwa, która łączy zadanie w modelu z workerem, który je obsługuje. |
| job streaming | job streaming | Wypychanie jobów do workerów, gdy tylko powstaną, zamiast czekania, aż workery o nie zapytają. |
| ponowienia i backoff | retries and backoff | Ile razy nieudany job jest ponawiany i ile silnik czeka między próbami. Zob. [niezawodność](/pl/knowledge/camunda/camunda-8/reliability/). |
| incydent | incident | Zatrzymane miejsce w instancji procesu, które wymaga człowieka: job bez ponowień, nieudane wyrażenie, nieobsłużony błąd. |
| błąd BPMN | BPMN error | Wynik biznesowy zgłoszony przez workera i przechwycony przez brzegowe zdarzenie błędu w modelu. |
| mapowanie wejść i wyjść | input and output mapping | Wyrażenia FEEL, które kształtują zmienne widoczne dla zadania i zmienne, które ono zwraca. Zob. [FEEL](/pl/knowledge/camunda/feel/). |
| execution listener | execution listener | Job tworzony na początku albo na końcu elementu, obsługiwany przez workera, dla pracy, która nie powinna być widoczna na diagramie jako zadanie. |
| task listener | task listener | Job tworzony w określonych momentach życia zadania użytkownika, takich jak przydzielenie czy zakończenie. |
| CamundaClient | CamundaClient | Klient Javy dla Camundy 8, który zastąpił ZeebeClient; na nim opiera się starter Spring Boot. |
| Orchestration Cluster REST API | Orchestration Cluster REST API | Jedno REST API dla procesów, zadań, decyzji, zmiennych i wyszukiwania, w wersji 2. |
| Camunda Process Test (CPT) | Camunda Process Test (CPT) | Biblioteka do testów procesów na prawdziwym silniku, zastępująca Zeebe Process Test. Zob. [testowanie](/pl/knowledge/camunda/camunda-8/testing/). |
| agent AI | AI agent | Element procesu, zwykle podproces ad hoc z konektorem agenta AI, w którym model językowy wybiera, które narzędzia wywołać. Zob. [agenci AI](/pl/knowledge/camunda/camunda-8/ai-agents/). |

## Camunda 7

| Pojęcie | Termin angielski | Znaczenie |
| --- | --- | --- |
| silnik procesów | process engine | Silnik Camundy 7, biblioteka Javy, która trzyma stan w relacyjnej bazie danych. Zob. [architektura](/pl/knowledge/camunda/camunda-7/architecture/). |
| silnik osadzony i współdzielony | embedded and shared engine | Silnik wewnątrz aplikacji albo jeden silnik na serwerze aplikacyjnym używany przez kilka aplikacji. |
| serwisy silnika | engine services | API Javy: `RuntimeService`, `TaskService`, `RepositoryService`, `HistoryService` i inne. |
| JavaDelegate | JavaDelegate | Klasa Javy wywoływana przez silnik, gdy token dociera do zadania serwisowego, wewnątrz transakcji silnika. Zob. [Java](/pl/knowledge/camunda/camunda-7/java/). |
| external task | external task | Zadanie, którego silnik nie wykonuje sam; zewnętrzny worker je pobiera i kończy, co najbardziej przypomina job w Camundzie 8. |
| stan oczekiwania | wait state | Miejsce, w którym silnik zatwierdza transakcję i się zatrzymuje, takie jak zadanie użytkownika, zdarzenie wiadomości albo kontynuacja asynchroniczna. Zob. [transakcje](/pl/knowledge/camunda/camunda-7/transactions/). |
| kontynuacja asynchroniczna | asynchronous continuation | `asyncBefore` albo `asyncAfter` na elemencie, co dodaje granicę transakcji i przekazuje dalszą pracę do job executora. |
| job executor | job executor | Pula wątków, która w Camundzie 7 wykonuje timery i kontynuacje asynchroniczne. |
| JUEL | JUEL | Język wyrażeń BPMN w Camundzie 7, zdolny do wywoływania beanów Javy: `${...}`. |
| Cockpit | Cockpit | Aplikacja webowa Camundy 7 do monitorowania i naprawiania instancji procesów. Zob. [utrzymanie](/pl/knowledge/camunda/camunda-7/operations/). |
| poziom historii | history level | Ile silnik zapisuje do tabel historii: none, activity, audit albo full. |
| czas życia historii | history time to live | Jak długo zakończone instancje są przechowywane, zanim usunie je czyszczenie historii. |
| Camunda 7 Run | Camunda 7 Run | Gotowa dystrybucja silnika z aplikacjami webowymi i REST API. |
| Community Edition i Enterprise Edition | Community Edition and Enterprise Edition | Otwartoźródłowa i komercyjna edycja Camundy 7; Community Edition zakończyła się na wersji 7.24. Zob. [po końcu wsparcia](/pl/knowledge/camunda/camunda-7/after-eol/). |

## Decyzje

| Pojęcie | Termin angielski | Znaczenie |
| --- | --- | --- |
| tabela decyzyjna | decision table | Reguły zapisane jako wiersze warunków wejściowych i wyjść. Zob. [DMN](/pl/knowledge/camunda/dmn/). |
| polityka trafień | hit policy | Zasada mówiąca, ile wierszy może pasować i jak łączy się ich wyjścia. |
| diagram wymagań decyzyjnych (DRD) | decision requirements diagram (DRD) | Diagram decyzji i zależności między nimi. |
| wyrażenie literalne | literal expression | Decyzja zapisana jako jedno wyrażenie FEEL zamiast tabeli. |
| test jednoargumentowy | unary test | Krótki warunek w komórce wejściowej tabeli decyzyjnej, na przykład `>= 1000`. Zob. [FEEL](/pl/knowledge/camunda/feel/). |
| zadanie reguł biznesowych | business rule task | Zadanie BPMN, które wywołuje decyzję. |

## To samo słowo, inne znaczenie

| Pojęcie | W Camundzie 7 | W Camundzie 8 |
| --- | --- | --- |
| job | Wewnętrzna jednostka pracy asynchronicznej job executora, na przykład timer albo kontynuacja asynchroniczna | Jednostka pracy przekazywana job workerowi dla zadania serwisowego lub podobnego elementu |
| process definition key | Id z pliku BPMN, na przykład `invoice` | Unikalny klucz liczbowy jednej wdrożonej wersji; id z BPMN nazywa się process definition id |
| process definition id | Id z wersją w bazie danych, na przykład `invoice:3:abc` | Id z pliku BPMN |
| Tasklist | Aplikacja webowa z formularzami osadzonymi i generowanymi | Aplikacja webowa z Camunda Forms, zbudowana na REST API |
| Admin | Aplikacja webowa do użytkowników, grup i uprawnień | Część Orchestration Cluster odpowiedzialna za tożsamość i uprawnienia |
| incydent | Nieudany job albo external task bez pozostałych ponowień | Każde zatrzymane miejsce wymagające człowieka, także nieudane wyrażenia i nieobsłużone błędy |
| modeler | Camunda Modeler, aplikacja desktopowa | Desktop Modeler albo modelowanie w Hubie |
