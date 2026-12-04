---
title: "Glossary"
description: "BPMN terms in English and Polish, with a short explanation and a link to the page that covers each one in detail."
sidebar:
  order: 100
---

The glossary pairs the English terms from the BPMN specification with the Polish terms used in the Polish version of this knowledge base. Where no Polish name has caught on in practice, the Polish pages keep the English term. The glossary grows with each chapter, and the links point to the pages that cover each term in detail.

## General concepts

| English term | Polish term | Meaning |
| --- | --- | --- |
| Business Process Model and Notation (BPMN) | BPMN | The OMG standard for modelling business processes; the current version is 2.0.2, aligned with ISO/IEC 19510. See [history of BPMN](/knowledge/bpmn/introduction/history/). |
| process | proces | The flow of work of one participant: events, activities and gateways connected by sequence flows. |
| process instance | instancja procesu | One concrete execution of a process, for example the handling of one invoice. |
| private process | proces prywatny | An organisation's internal process, executable or non-executable. See [diagram types](/knowledge/bpmn/introduction/diagram-types/). |
| public process | proces publiczny | A process that shows only the interactions with other participants, without internal steps. |
| executable process | proces wykonywalny | A process meant to run in an engine, marked with `isExecutable="true"`. |
| orchestration | orkiestracja | A description of a process from the point of view of one participant that controls it. |
| choreography | choreografia | A description of the message exchange between participants without central control. |
| collaboration | współpraca | A diagram or model showing several participants and the messages they exchange. |
| conversation | konwersacja | A logically related group of messages between participants, drawn as a hexagon. |
| conformance class | klasa zgodności | The part of the standard a tool or engine must support. See [modelling levels and conformance classes](/knowledge/bpmn/introduction/modelling-levels/). |
| token | token | A helper concept describing where in the process execution currently is. |

## Elements

| English term | Polish term | Meaning |
| --- | --- | --- |
| flow object | obiekt przepływu | The common name for events, activities and gateways. |
| event | zdarzenie | Something that happens and affects the flow of a process; drawn as a circle. |
| start event / intermediate event / end event | zdarzenie początkowe / pośrednie / końcowe | An event that starts a process, occurs during it or ends it. |
| boundary event | zdarzenie brzegowe | An event attached to the border of an activity that reacts to something while the activity runs. |
| activity | czynność | Work performed in a process: a task, a sub-process or a call activity. |
| task | zadanie | An atomic activity, for example a user task or a service task. |
| sub-process | podproces | A compound activity that contains its own flow of BPMN elements. |
| call activity | wywołanie procesu (call activity) | An activity that starts a separately defined, reusable process. |
| gateway | bramka | An element that controls the splitting and merging of flow; drawn as a diamond. |
| sequence flow | przepływ sekwencji | A solid line with an arrowhead that defines the order of execution within a process. |
| message flow | przepływ komunikatów | A dashed line showing a message between two participants. |
| pool / participant | pula / uczestnik | A pool is the graphical representation of a participant in a collaboration. |
| lane | tor | A subdivision of a pool by the roles, departments or systems responsible for activities. |
| data object | obiekt danych | Information created or used by a process within one instance. |
| data store | magazyn danych | A persistent data source the process reads from or writes to. |
| artifact | artefakt | An element that adds information without affecting the flow: text annotation, group. |

## File format

| English term | Polish term | Meaning |
| --- | --- | --- |
| metamodel | metamodel | The formal description of the classes a BPMN model consists of. See [metamodel and XML format](/knowledge/bpmn/introduction/metamodel-xml/). |
| BPMN Diagram Interchange (BPMN DI) | BPMN DI | The part of the standard that describes a diagram's graphical layout: shape positions and line routes. |
| extension elements | rozszerzenia | The mechanism for adding information outside the standard to a model, used by engines for technical configuration. |

## Flow and execution

| English term | Polish term | Meaning |
| --- | --- | --- |
| process definition | definicja procesu | The template of a process: the diagram that describes how work flows in every case. See [process, definition and instance](/knowledge/bpmn/fundamentals/process-and-instance/). |
| conditional flow | przepływ warunkowy | A sequence flow taken only if its condition is true; marked with a small diamond when it leaves an activity. See [sequence flow](/knowledge/bpmn/fundamentals/sequence-flow/). |
| default flow | przepływ domyślny | The flow taken when no other conditional flow from the same element has been taken; marked with a slash. |
| uncontrolled flow | przepływ niekontrolowany | Several unconditional flows leaving an activity, which is an implicit parallel split. |
| association / data association | asocjacja / asocjacja danych | A dotted line connecting artifacts to elements, or data to activities. See [map of elements](/knowledge/bpmn/fundamentals/element-families/). |
| text annotation / group | adnotacja tekstowa / grupa | Artifacts: a comment for the reader and a visual grouping of elements, with no effect on execution. |
| terminate end event | zdarzenie końcowe zakończenia (terminate) | An end event that immediately ends the whole scope it is in, including all work still running there; at the top level, the whole instance. See [end events](/knowledge/bpmn/events/end-events/). |
| correlation | korelacja | The mechanism that matches an incoming message to the right instance that is already running. |
| deadlock | zakleszczenie | A situation in which a token waits for something that will never happen, for example a parallel join after an exclusive split. See [tokens](/knowledge/bpmn/fundamentals/tokens/). |
| happy path | ścieżka szczęśliwa | The most typical flow of a process, without exceptions. See [how to read a diagram](/knowledge/bpmn/fundamentals/reading-a-diagram/). |

## Events

| English term | Polish term | Meaning |
| --- | --- | --- |
| trigger | wyzwalacz | What causes a catching event to occur, or what a throwing event produces: message, timer, error, signal and so on. Shown by the icon inside the circle. See [events overview](/knowledge/bpmn/events/). |
| catching event / throwing event | zdarzenie łapiące / rzucające | A catching event waits for or reacts to something (empty icon); a throwing event sends or announces something (filled icon). See [intermediate events](/knowledge/bpmn/events/intermediate-events/). |
| interrupting / non-interrupting event | zdarzenie przerywające / nieprzerywające | An interrupting event cancels the work it is attached to (solid border); a non-interrupting one starts an additional path while the work carries on (dashed border). See [boundary events](/knowledge/bpmn/events/boundary-events/). |
| event sub-process | podproces zdarzeniowy | A sub-process with no incoming or outgoing flows, started by its triggered start event while its enclosing scope is running. See [start events](/knowledge/bpmn/events/start-events/). |
| milestone | kamień milowy | A none intermediate throwing event used to mark that the process has reached a certain state. |
| end of a path / end of an instance | koniec ścieżki / koniec instancji | An end event consumes only the token that reached it; the instance ends when no token is left. See [end events](/knowledge/bpmn/events/end-events/). |
| transaction sub-process | podproces transakcyjny | A sub-process with a double border whose activities either all succeed or are undone together through compensation. See [cancel events](/knowledge/bpmn/events/cancel-events/). |
| compensation / compensation activity | kompensacja / czynność kompensująca | Undoing the effects of work already completed, by an activity marked with the rewind symbol and attached through a compensation boundary event. See [compensation events](/knowledge/bpmn/events/compensation-events/). |
| hazard | zagrożenie (hazard) | An outcome of a transaction that cannot be undone cleanly; caught with an error boundary event, without automatic compensation. |
| error code / escalation code | kod błędu / kod eskalacji | The identity of an error or escalation, used to match a thrown event with the event that catches it. See [error events](/knowledge/bpmn/events/error-events/). |
| escalation | eskalacja | A notification passed from a scope to the level above that, unlike an error, does not by itself end any work. See [escalation events](/knowledge/bpmn/events/escalation-events/). |
| signal | sygnał | Information broadcast to every process waiting for it, without an addressee and without correlation. See [signal events](/knowledge/bpmn/events/signal-events/). |
| timer: date / duration / cycle | czas: data / czas trwania / cykl | The three kinds of timer definition, usually written in ISO 8601. See [timer events](/knowledge/bpmn/events/timer-events/). |
| link event | zdarzenie łącznika | A pair of intermediate events that connects two points of the same process level like an off-page connector. See [link events](/knowledge/bpmn/events/link-events/). |
| multiple / parallel multiple event | zdarzenie wielokrotne / równoległe wielokrotne | An event with several triggers that occurs when any one of them (multiple) or all of them (parallel multiple) occur. See [multiple events](/knowledge/bpmn/events/multiple-events/). |

## Activities

| English term | Polish term | Meaning |
| --- | --- | --- |
| abstract task | zadanie ogólne | A task without a type, which leaves open how the work is done. See [abstract task](/knowledge/bpmn/activities/abstract-task/). |
| user task / manual task | zadanie użytkownika / zadanie ręczne | Work done by a person with the support of a process engine, and without it. See [user and manual tasks](/knowledge/bpmn/activities/user-and-manual-task/). |
| potential owner / assignee | potencjalny właściciel / wykonawca | The people or groups who may perform a user task, and the person it is currently assigned to. |
| service task | zadanie usługi | Work done by a system without a person. See [service task](/knowledge/bpmn/activities/service-task/). |
| send task / receive task | zadanie wysyłania / zadanie odbioru | Communication with another participant modelled as an activity. See [send and receive tasks](/knowledge/bpmn/activities/send-and-receive-task/). |
| script task | zadanie skryptu | A short piece of logic run by the process engine itself. See [script task](/knowledge/bpmn/activities/script-task/). |
| business rule task | zadanie reguły biznesowej | A task that hands a decision to business rules, in practice usually a DMN decision. See [business rule task](/knowledge/bpmn/activities/business-rule-task/). |
| activity marker | znacznik czynności | A symbol at the bottom of an activity: loop, multi-instance, compensation, ad hoc or collapsed sub-process. See [activities overview](/knowledge/bpmn/activities/). |
| activity lifecycle | cykl życia czynności | The states an activity passes through when a process runs: inactive, ready, active, completed, and the states for failure, termination and compensation. |
| idempotency | idempotentność | The property that repeating an operation has the same effect as doing it once; essential for service tasks that may be retried. |
| embedded sub-process | podproces osadzony | A part of the process drawn inside a rounded rectangle, with its own start and end events, that forms a scope of its own. See [embedded sub-process](/knowledge/bpmn/activities/embedded-subprocess/). |
| scope | zakres | The context in which a part of a process runs: its tokens, its data and the events that can interrupt it. A process, a sub-process and an event sub-process each form a scope. See [embedded sub-process](/knowledge/bpmn/activities/embedded-subprocess/). |
| transaction outcome | wynik transakcji | One of the three ways a transaction sub-process can end: successful completion, cancellation with compensation, or a hazard. See [transaction sub-process](/knowledge/bpmn/activities/transaction-subprocess/). |
| ad hoc sub-process | podproces ad hoc | A sub-process whose activities have no fixed order; the performers decide what to do and when, until a completion condition says the work is done. See [ad hoc sub-process](/knowledge/bpmn/activities/ad-hoc-subprocess/). |
| completion condition | warunek zakończenia | An expression that decides when an ad hoc sub-process or a multi-instance activity is finished, even if not all of its work has been done. |
| call activity / global task | czynność wywołania / zadanie globalne | An activity that runs a separately defined process or global task, which can be reused from many places. See [call activity](/knowledge/bpmn/activities/call-activity/). |
| standard loop / test before | pętla standardowa / sprawdzanie przed | An activity repeated while its loop condition holds; test before decides whether the condition is checked before the first run (while) or after it (do-while). See [loops](/knowledge/bpmn/activities/loops/). |
| multi-instance activity | czynność wielu instancji | An activity run once for each element of a collection, sequentially (three horizontal bars) or in parallel (three vertical bars). See [multi-instance activities](/knowledge/bpmn/activities/multi-instance/). |
| loop counter | licznik pętli | The number that tells each run of a loop or each instance of a multi-instance activity which one it is. |
| compensation activity | czynność kompensująca | An activity marked as for compensation, which runs only to undo completed work and is not part of the normal flow. See [compensation activity](/knowledge/bpmn/activities/compensation-activity/). |

## Gateways

| English term | Polish term | Meaning |
| --- | --- | --- |
| diverging / converging gateway | bramka rozgałęziająca / scalająca | A gateway with one input and several outputs, which splits the flow, or with several inputs and one output, which merges it. See [gateways overview](/knowledge/bpmn/gateways/). |
| block-structured model | model blokowo ustrukturyzowany | A model in which every split is closed by a merge of the same type, nested like brackets. |
| exclusive gateway (XOR) | bramka wykluczająca (XOR) | Chooses exactly one path: the first whose condition is true, otherwise the default flow. As a merge, lets every token through without waiting. See [exclusive gateway](/knowledge/bpmn/gateways/exclusive/). |
| parallel gateway (AND) | bramka równoległa (AND) | Starts all outgoing paths; as a merge, waits for a token on every incoming flow. See [parallel gateway](/knowledge/bpmn/gateways/parallel/). |
| synchronisation | synchronizacja | Waiting at a merge until all paths that are expected have arrived, so that the next step runs once. |
| inclusive gateway (OR) | bramka włączająca (OR) | Starts every path whose condition is true; as a merge, waits for the paths that can still arrive. See [inclusive gateway](/knowledge/bpmn/gateways/inclusive/). |
| event-based gateway | bramka oparta na zdarzeniach | Waits for several events and takes the path of the one that occurs first. See [event-based gateway](/knowledge/bpmn/gateways/event-based/). |
| instantiating event-based gateway | bramka oparta na zdarzeniach tworząca instancję | A variant without incoming flows that starts a process instance when the first of its events occurs, in an exclusive or a parallel form. |
| complex gateway / activation condition | bramka złożona / warunek aktywacji | A gateway with a custom rule, for example continuing after two of three paths; the activation condition decides when it fires. See [complex gateway](/knowledge/bpmn/gateways/complex/). |
| implicit split / implicit merge | niejawne rozgałęzienie / niejawne scalenie | Several flows leaving or entering an activity directly, without a gateway. See [splitting and merging without gateways](/knowledge/bpmn/gateways/implicit-flows/). |

## Participants and collaboration

| English term | Polish term | Meaning |
| --- | --- | --- |
| participant (role / entity) | uczestnik (rola / podmiot) | An independent party in a collaboration, described either as a role such as "Customer" or as a specific organisation. See [pools and participants](/knowledge/bpmn/collaboration/pools/). |
| white-box pool / black-box pool | pula jako biała skrzynka / czarna skrzynka | A pool that shows the participant's process, and an empty pool that shows only that the participant exists and exchanges messages. See [pools and participants](/knowledge/bpmn/collaboration/pools/). |
| multi-instance participant | uczestnik wielu instancji | A pool marked with three vertical lines, standing for several participants of the same kind, such as many bidders. |
| nested lane | tor zagnieżdżony | A lane divided into further lanes, for example a department into teams. See [lanes](/knowledge/bpmn/collaboration/lanes/). |
| handover | przekazanie | The point where a sequence flow crosses from one lane to another and the work changes hands. |
| message | komunikat | Any communication from one participant to another, whatever the channel; the content that a message flow carries. See [message flow](/knowledge/bpmn/collaboration/message-flow/). |
| initiating / non-initiating message | komunikat inicjujący / odpowiadający | A message that starts an exchange (white envelope) and one that answers it (grey envelope). |

## Data and artifacts

| English term | Polish term | Meaning |
| --- | --- | --- |
| data object reference | referencja do obiektu danych | A shape on the diagram that points to a data object; one data object can be drawn several times, each time in a different state. See [data objects](/knowledge/bpmn/data/data-objects/). |
| collection | kolekcja | A data object (or data input or output) that holds a list of items, marked with three vertical lines. |
| data state | stan danych | The state of a data object at a given point, written in square brackets after its name, such as "Application [checked]". |
| data input / data output | wejście danych / wyjście danych | What a process or activity needs from outside and what it hands back; together they form its data interface. See [data inputs and outputs](/knowledge/bpmn/data/data-io/). |
| input-output specification / input set / output set | specyfikacja wejść i wyjść / zestaw wejść / zestaw wyjść | The formal list of data inputs and outputs of a process or activity, grouped into combinations that are enough to start it or that it produces together. |
| data input association / data output association | asocjacja danych wejściowych / wyjściowych | The dotted arrows that copy data into an element before it runs and out of it after it completes. See [data associations and properties](/knowledge/bpmn/data/data-associations/). |
| property | właściwość | A variable of a process, activity or event that is not shown on the diagram, comparable to a local variable. |
| item definition | definicja elementu | The reference to an external definition of the structure of a data element or message, typically an XML Schema type. |
| category value | wartość kategorii | What a group formally represents: the elements inside it belong to the named category. See [artifacts](/knowledge/bpmn/data/artifacts/). |

## Execution semantics

| English term | Polish term | Meaning |
| --- | --- | --- |
| token game | gra w tokeny | Following tokens by hand through a diagram, element by element, to check what it really does. See [the token game](/knowledge/bpmn/execution/token-game/). |
| scope | zakres | A context with its own tokens, data and event handlers, created by a process, sub-process, event sub-process, called process or multi-instance instance. See [scopes and event propagation](/knowledge/bpmn/execution/scopes-and-propagation/). |
| propagation | propagacja | The outward search through nested scopes for a handler of an error or escalation. |
| activity lifecycle | cykl życia czynności | The states an activity passes through: inactive, ready, active, completing, completed, and the alternatives failed, terminated, withdrawn and compensated. See [the activity lifecycle](/knowledge/bpmn/execution/activity-lifecycle/). |
| withdrawn | wycofana | The state of an activity or event that was ready but never became active, for example the losers of an event-based gateway race. |
| completing | kończenie | The state in which an activity's own work is done but work started on its behalf, such as a non-interrupting boundary path, is still running. |
| hazard | hazard | The outcome of a transaction that cannot be undone cleanly; it ends with an error and no automatic compensation. See [compensation and transactions](/knowledge/bpmn/execution/compensation-and-transactions/). |
| soundness | poprawność (soundness) | The property of a model in which every instance can complete, nothing is left behind at completion and every element is reachable. See [soundness](/knowledge/bpmn/execution/soundness/). |
| missing synchronisation | brak synchronizacji | Parallel paths merged without waiting, so that everything after the merge runs once per path. |
| dead element | martwy element | An element that no possible run can reach. |

## Choreographies and conversations

| English term | Polish term | Meaning |
| --- | --- | --- |
| choreography task | zadanie choreografii | An interaction between two participants, drawn as a rounded rectangle with a band for each participant. See [choreographies](/knowledge/bpmn/choreography/choreography-diagrams/). |
| participant band | pasmo uczestnika | The strip on a choreography activity that names a participant; unfilled for the initiating participant, shaded for the others. |
| initiating participant | uczestnik inicjujący | The participant who sends the first message of a choreography activity. |
| return message | komunikat zwrotny | The reply within a choreography task, drawn as a shaded envelope. |
| sequencing rule | zasada kolejności | The initiator of a choreography activity must have taken part in the activity before it. |
| sub-choreography / call choreography | podchoreografia / choreografia wywołania | A choreography activity that contains its own choreography, or refers to one defined elsewhere (thick border). See [sub-choreographies](/knowledge/bpmn/choreography/sub-choreography/). |
| conversation node | węzeł konwersacji | A hexagon standing for a group of related, correlated messages between participants. See [conversations](/knowledge/bpmn/choreography/conversation-diagrams/). |
| sub-conversation / call conversation | podkonwersacja / konwersacja wywołania | A conversation node that contains further conversations (plus marker), or refers to one defined elsewhere (thick border). |
| conversation link | łącze konwersacji | The double line connecting a conversation node to a participant. |

## Patterns

| English term | Polish term | Meaning |
| --- | --- | --- |
| workflow pattern | wzorzec przepływu pracy | A recurring situation in processes, described independently of any notation, from the catalogue of the Workflow Patterns initiative. See [patterns](/knowledge/bpmn/patterns/). |
| multi-choice | wybór wielokrotny | Taking one, several or all of a set of paths, depending on independent conditions; an inclusive split. |
| synchronising merge | scalenie synchronizujące | A merge that waits for exactly the paths that were taken; an inclusive merge. See [advanced branching](/knowledge/bpmn/patterns/advanced-branching/). |
| discriminator / partial join | dyskryminator / częściowe scalenie | A merge that continues after the first, or after N, of several parallel paths have completed. |
| deferred choice | odroczony wybór | A choice made by whichever event occurs first; an event-based gateway. See [state and cancellation](/knowledge/bpmn/patterns/state-and-cancellation/). |
| milestone | kamień milowy | A rule that an activity is only possible while the process is in a certain state. |
| cancel region | anulowanie obszaru | Stopping a group of activities together, usually with a boundary event on a sub-process. |
| four-eyes principle / separation of duties | zasada czterech oczu / rozdzielenie obowiązków | The rule that two different people must approve a sensitive action. See [approvals](/knowledge/bpmn/patterns/approvals/). |
| correlation key | klucz korelacji | The value shared by a message and a process instance that identifies which instance receives the message. See [messaging](/knowledge/bpmn/patterns/messaging/). |
| saga | saga | A long-running transaction split into steps, each with a compensating step that undoes it. See [the saga](/knowledge/bpmn/patterns/saga/). |
| business error / technical failure | błąd biznesowy / awaria techniczna | An expected adverse outcome that the model handles, versus a failure of the infrastructure that is retried and turned into an incident. See [exception handling](/knowledge/bpmn/patterns/exceptions/). |
| incident | incydent | A step that has failed technically and waits for an operator, in engines such as Camunda. |

## Good practices

| English term | Polish term | Meaning |
| --- | --- | --- |
| verb-object label | etykieta czasownik i rzeczownik | The naming convention for activities, such as "Register complaint". See [naming](/knowledge/bpmn/good-practices/naming/). |
| decomposition | dekompozycja | Splitting a large process into sub-processes and call activities at several levels of detail. See [decomposition](/knowledge/bpmn/good-practices/decomposition/). |
| block-structured model | model o strukturze blokowej | A model in which every split is closed by a merge of the same type and the blocks nest like brackets. |
| wait state | stan oczekiwania | A point where an executing instance waits and the engine saves its state, such as a user task, a catching event or a timer. See [modelling for automation](/knowledge/bpmn/good-practices/executable-models/). |
| idempotence | idempotencja | The property of a step that doing it twice has the same effect as doing it once. |
| process instance migration | migracja instancji procesu | Moving running instances from one version of a process to another. |

## Anti-patterns

| English term | Polish term | Meaning |
| --- | --- | --- |
| anti-pattern | antywzorzec | A solution that looks reasonable and is used often, but causes problems. See [anti-patterns](/knowledge/bpmn/anti-patterns/). |
| deadlock | zakleszczenie | A state in which an instance waits for ever, for example at a parallel merge after an exclusive split. See [mistakes in the flow](/knowledge/bpmn/anti-patterns/flow-mistakes/). |
| black-box pool | pula jako czarna skrzynka | An empty pool that stands for a participant whose internal process is not modelled. |
| spaghetti diagram | diagram-spaghetti | A model too large, tangled or technical to be followed. See [spaghetti diagrams](/knowledge/bpmn/anti-patterns/spaghetti/). |
| linting | linting | Automated checking of a model against a set of rules while it is being drawn. |
