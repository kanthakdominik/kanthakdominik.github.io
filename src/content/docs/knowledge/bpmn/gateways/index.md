---
title: "Gateways: overview"
description: "What a gateway is in BPMN, why it routes the flow without deciding anything itself, the difference between splitting and merging, the five types of gateway and the rules for using them well."
sidebar:
  order: 0
  label: "Overview"
---

Gateways are the points of a process where the flow branches or comes together. They are drawn as diamonds, and the marker inside the diamond says how the gateway behaves. Gateways are among the most frequently used elements of BPMN and, at the same time, the elements where most modelling mistakes happen, because a diagram can look perfectly reasonable and still describe a process that hangs, runs a step twice or never ends. This chapter explains each type of gateway precisely enough that such mistakes can be recognised by reading the diagram.

## A gateway routes, it does not decide

A gateway is not work. It takes no time, nobody performs it and it has no result of its own. It only looks at the situation when a token arrives and sends the token on accordingly. This is why the specification places gateways next to activities and events as a separate family of flow objects: they control the flow, but they are not part of what the process does.

This distinction has a practical consequence that is worth taking seriously. If a decision has to be made, for example whether a loan application is creditworthy, the decision is made by an activity: a person assesses the application, a service calculates a score, or a business rule task evaluates a DMN table. The gateway after that activity only reads the result and routes the process. A diagram in which the gateway itself is called "Assess creditworthiness" hides real work inside an element that, by definition, does none. Nobody can be assigned to it, nothing about it can be measured, and an engine cannot run it. The correct form is an activity "Assess creditworthiness" followed by a gateway "Creditworthy?".

The only exception to the rule that a gateway takes no time is the event-based gateway, which waits for one of several events. Even there, however, the waiting is done by the events after the gateway; the gateway only expresses that they compete with each other.

## Splitting and merging

A gateway can do one of two things with the flow. A **splitting** gateway, which the specification calls *diverging*, has one incoming flow and several outgoing flows. It decides which of the outgoing paths the token, or tokens, will take. A **merging** gateway, which the specification calls *converging*, has several incoming flows and one outgoing flow. It decides when the paths that arrive at it may continue as one.

The same type of gateway behaves differently in the two roles, and that is the key to understanding them. An exclusive gateway used as a split chooses one path; used as a merge, it lets every arriving token through immediately. A parallel gateway used as a split starts all paths; used as a merge, it waits for all of them. Each page of this chapter therefore describes both roles separately.

The specification also allows a gateway to have several incoming and several outgoing flows at the same time, so that one diamond merges and splits in a single step. Such a mixed gateway is valid, but it is hard to read, because the reader has to work out two behaviours from one symbol. Practically every style guide recommends drawing two gateways instead: one that merges, followed by one that splits.

## The five types of gateway

BPMN has five types of gateway, distinguished by the marker inside the diamond.

The **exclusive gateway**, marked with an X or with no marker at all, chooses exactly one of several paths. It is the gateway for alternatives: either this or that. It is described on the page about the [exclusive gateway](/knowledge/bpmn/gateways/exclusive/).

The **parallel gateway**, marked with a plus sign, starts all outgoing paths at once and, as a merge, waits until all incoming paths have arrived. It is the gateway for work that happens at the same time. It is described on the page about the [parallel gateway](/knowledge/bpmn/gateways/parallel/).

The **inclusive gateway**, marked with a circle, starts every path whose condition is true, which may be one, several or all of them. As a merge, it waits for exactly those paths that are still on their way. It is the most flexible gateway and also the hardest to understand; it is described on the page about the [inclusive gateway](/knowledge/bpmn/gateways/inclusive/).

The **event-based gateway**, marked with a pentagon inside a double circle, chooses a path not according to data, but according to which event happens first. It is described on the page about the [event-based gateway](/knowledge/bpmn/gateways/event-based/).

The **complex gateway**, marked with an asterisk, expresses rules that the other gateways cannot, such as "continue when two of the three reviews have arrived". It is rarely used and rarely supported by engines; it is described on the page about the [complex gateway](/knowledge/bpmn/gateways/complex/).

Finally, a process can also split and merge without any gateway at all, by drawing several flows out of or into an activity. These implicit splits and merges are described on the page about [splitting and merging without gateways](/knowledge/bpmn/gateways/implicit-flows/).

## Conditions and the data they read

Exclusive, inclusive and complex gateways choose their paths using conditions written on the outgoing sequence flows. A condition is an expression over the data of the process instance, such as "amount is at most 1,000". On a diagram meant for people, the condition is usually written as the name of the flow, in a form that reads naturally after the name of the gateway: the gateway asks "Claim amount?" and the flows answer "up to 1,000", "1,000 to 10,000" and "otherwise". In an executable model, the condition is also stored as a formal expression that the engine evaluates; the name and the expression should say the same thing.

A gateway can only read data that already exists when the token arrives. This is another reason why the decision belongs in the activity before the gateway: the activity produces the result, the gateway reads it.

Each conditional gateway may also have one **default flow**, marked with a short slash across its start. The default flow is taken when no condition on the other flows is true. It has no condition of its own and guarantees that the token always has somewhere to go. Conditional and default flows in general are introduced on the page about [sequence flow](/knowledge/bpmn/fundamentals/sequence-flow/).

## Pairs of gateways

In most well-structured processes, gateways come in pairs: a split opens a section of the process with several paths, and a merge of the same type closes it. An exclusive split is closed by an exclusive merge, a parallel split by a parallel merge, an inclusive split by an inclusive merge. A process built from such pairs, nested inside each other like brackets, is called block-structured. It is easy to read, because the reader can see at a glance where each section begins and ends, and it is safe, because a pair of gateways of the same type cannot by itself cause a deadlock or a duplicated path.

Not every process can or should be strictly block-structured. Paths may end separately at their own end events, a path may lead back into a loop, or an exception path may leave a section and never return. But when a split and a merge of different types meet, it is worth pausing, because that is where the classic mistakes live: a parallel merge after an exclusive split waits forever for a path that was never started, and an exclusive merge after a parallel split lets the following steps run more than once. Both are explained in detail on the page about the [parallel gateway](/knowledge/bpmn/gateways/parallel/).

## Naming gateways

A splitting exclusive or inclusive gateway is usually named with a short question, and its outgoing flows with the answers. "Order complete?" with "yes" and "no", or "Claim amount?" with ranges, read naturally and make the diagram understandable without opening any properties. A parallel gateway is usually not named at all, because it makes no choice. A merging gateway is usually not named either, because its behaviour follows from its type. An event-based gateway is often left unnamed, because the events after it say what the process is waiting for.

## The pages of this chapter

The chapter continues with one page for each type of gateway. The [exclusive gateway](/knowledge/bpmn/gateways/exclusive/) page covers the choice of one path, the order of conditions, the default flow and the exclusive merge. The [parallel gateway](/knowledge/bpmn/gateways/parallel/) page covers splitting and synchronising, and the typical deadlocks. The [inclusive gateway](/knowledge/bpmn/gateways/inclusive/) page covers choosing one or more paths and, in detail, the semantics of the inclusive merge. The [event-based gateway](/knowledge/bpmn/gateways/event-based/) page covers the race between events, the elements that may follow it and the variant that starts a process. The [complex gateway](/knowledge/bpmn/gateways/complex/) page covers custom activation rules. The last page, on [splitting and merging without gateways](/knowledge/bpmn/gateways/implicit-flows/), covers multiple flows leaving and entering activities, and when that is a mistake and when it is a useful shortcut.

## Sources

- [OMG: BPMN 2.0.2 specification](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), the Gateways sub-clause and the gateway part of the Execution Semantics clause
- [Workflow Patterns initiative](http://www.workflowpatterns.com/patterns/control/), the basic control-flow patterns, for the background of splits, merges and synchronisation
