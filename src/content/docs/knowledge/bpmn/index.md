---
title: "BPMN"
description: "A knowledge base on BPMN 2.0 as a vendor-neutral standard: history, elements, execution semantics, patterns and good practices."
sidebar:
  order: 0
  label: "Overview"
---

This part of the site is a knowledge base about BPMN 2.0, the notation for modelling business processes maintained by the Object Management Group (OMG). It describes the standard itself, not a particular product. Where Camunda, Flowable or another engine behaves differently from what the specification says, I point that out in a separate note, but the main text is always about what BPMN defines on its own. That way, what you learn here is useful whichever tool you model in and whichever engine runs your processes.

## Who this section is for

I write with two groups of readers in mind. The first are analysts and business people who draw processes to understand, document and improve them. For them the most important thing is what each symbol means and how to build a diagram that everyone else reads the same way. The second group are developers and architects who automate processes. They also need a precise understanding of how a model behaves at run time: when an instance is created, where the token goes after a gateway, and what happens to work in progress when an interrupting event arrives. Most pages are written so that both groups get something out of them: first the business meaning, then the execution semantics.

## How to read this knowledge base

The chapters are ordered the way that is easiest to learn. If you are starting from scratch, read them in order. If you already know BPMN and are looking for a specific answer, every page is written to stand on its own, and related concepts are linked.

The **Introduction** chapter explains where BPMN came from, what problem it solves, which kinds of diagrams it defines, what a `.bpmn` file looks like inside, and how BPMN differs from other notations. Start with the [history of BPMN](/knowledge/bpmn/introduction/history/), then continue with [why BPMN exists](/knowledge/bpmn/introduction/purpose/), [modelling levels and conformance classes](/knowledge/bpmn/introduction/modelling-levels/), [diagram types](/knowledge/bpmn/introduction/diagram-types/), [the metamodel and XML format](/knowledge/bpmn/introduction/metamodel-xml/) and [the comparison with other notations](/knowledge/bpmn/introduction/related-notations/).

The **Fundamentals** chapter introduces the concepts everything else rests on: [process, definition and instance](/knowledge/bpmn/fundamentals/process-and-instance/), the [map of element families](/knowledge/bpmn/fundamentals/element-families/), [sequence flow](/knowledge/bpmn/fundamentals/sequence-flow/) and [tokens](/knowledge/bpmn/fundamentals/tokens/), and finally shows [how to read a diagram](/knowledge/bpmn/fundamentals/reading-a-diagram/) step by step.

The **Events** chapter starts with an [overview](/knowledge/bpmn/events/) of how to read the circle on a diagram and which trigger may appear in which position, and then describes events by their place in the process: [start events](/knowledge/bpmn/events/start-events/), [intermediate events](/knowledge/bpmn/events/intermediate-events/), [boundary events](/knowledge/bpmn/events/boundary-events/) and [end events](/knowledge/bpmn/events/end-events/). The second part of the chapter has a page for each trigger: [none](/knowledge/bpmn/events/none-events/), [message](/knowledge/bpmn/events/message-events/), [timer](/knowledge/bpmn/events/timer-events/), [error](/knowledge/bpmn/events/error-events/), [escalation](/knowledge/bpmn/events/escalation-events/), [cancel](/knowledge/bpmn/events/cancel-events/), [compensation](/knowledge/bpmn/events/compensation-events/), [conditional](/knowledge/bpmn/events/conditional-events/), [link](/knowledge/bpmn/events/link-events/), [signal](/knowledge/bpmn/events/signal-events/), [terminate](/knowledge/bpmn/events/terminate-events/) and [multiple](/knowledge/bpmn/events/multiple-events/).

The **Activities** chapter starts with an [overview](/knowledge/bpmn/activities/) of tasks, sub-processes, call activities, markers and the activity lifecycle, and then describes each type of task: the [abstract task](/knowledge/bpmn/activities/abstract-task/), [user and manual tasks](/knowledge/bpmn/activities/user-and-manual-task/), the [service task](/knowledge/bpmn/activities/service-task/), [send and receive tasks](/knowledge/bpmn/activities/send-and-receive-task/), the [script task](/knowledge/bpmn/activities/script-task/) and the [business rule task](/knowledge/bpmn/activities/business-rule-task/). The second part covers the [embedded sub-process](/knowledge/bpmn/activities/embedded-subprocess/), the [event sub-process](/knowledge/bpmn/activities/event-subprocess/), the [transaction sub-process](/knowledge/bpmn/activities/transaction-subprocess/), the [ad hoc sub-process](/knowledge/bpmn/activities/ad-hoc-subprocess/), the [call activity](/knowledge/bpmn/activities/call-activity/), [loops](/knowledge/bpmn/activities/loops/), [multi-instance activities](/knowledge/bpmn/activities/multi-instance/) and the [compensation activity](/knowledge/bpmn/activities/compensation-activity/).

The **Gateways** chapter starts with an [overview](/knowledge/bpmn/gateways/) of splitting and merging and the rules for using gateways, and then describes the [exclusive](/knowledge/bpmn/gateways/exclusive/), [parallel](/knowledge/bpmn/gateways/parallel/), [inclusive](/knowledge/bpmn/gateways/inclusive/), [event-based](/knowledge/bpmn/gateways/event-based/) and [complex](/knowledge/bpmn/gateways/complex/) gateways, and [splitting and merging without gateways](/knowledge/bpmn/gateways/implicit-flows/).

The **Participants and collaboration** chapter describes [pools and participants](/knowledge/bpmn/collaboration/pools/), [lanes](/knowledge/bpmn/collaboration/lanes/) and [message flow](/knowledge/bpmn/collaboration/message-flow/), and then puts them together on a complete example in [collaboration diagrams in practice](/knowledge/bpmn/collaboration/collaboration-diagrams/).

The **Data and artifacts** chapter starts with an [overview](/knowledge/bpmn/data/) of what the standard says about data, and then describes [data objects](/knowledge/bpmn/data/data-objects/), [data inputs and outputs](/knowledge/bpmn/data/data-io/), [data stores](/knowledge/bpmn/data/data-stores/), [data associations and properties](/knowledge/bpmn/data/data-associations/) and [artifacts](/knowledge/bpmn/data/artifacts/).

The **Execution semantics** chapter brings the rules of the earlier chapters together into one picture of how a process runs. It describes [the token game](/knowledge/bpmn/execution/token-game/), [starting and ending instances](/knowledge/bpmn/execution/instance-lifecycle/), [the activity lifecycle](/knowledge/bpmn/execution/activity-lifecycle/), [scopes and event propagation](/knowledge/bpmn/execution/scopes-and-propagation/), [compensation and transactions](/knowledge/bpmn/execution/compensation-and-transactions/) and, finally, [soundness](/knowledge/bpmn/execution/soundness/), the question of whether a model can work at all.

The **Choreographies and conversations** chapter turns to the views that describe how independent parties work together without showing their internal processes: [choreographies](/knowledge/bpmn/choreography/choreography-diagrams/), [sub-choreographies and gateways in choreographies](/knowledge/bpmn/choreography/sub-choreography/), [conversations](/knowledge/bpmn/choreography/conversation-diagrams/) and, because tools hardly support them, [choreographies in practice](/knowledge/bpmn/choreography/in-practice/).

The following chapters are being written and will appear one at a time: **Patterns**, **Good practices** and **Bad practices and anti-patterns**, where every problem is shown as a pair of diagrams: wrong and right.

At the end of the section there is a [glossary](/knowledge/bpmn/glossary/) that pairs the English terms from the specification with the Polish terms used in the Polish version of this site. It grows with each chapter.

## A few rules I follow

Everything here is written from scratch, in my own words. I check facts against the OMG specification and other primary sources, and each page ends with links to those sources instead of restating them. The diagrams are drawn specifically for this knowledge base; you can zoom and pan them and download them as `.bpmn` files to open in your own modeler.

I use the element names from the specification, because those are the names you will find in tools and in the XML. In the Polish version I use the Polish terms that practitioners actually use and give the English term on first use.
