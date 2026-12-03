---
title: "Multiple and parallel multiple events"
description: "How multiple events combine several triggers or results in one symbol, how the parallel multiple event waits for all of them, and why they are rarely used in executable models."
sidebar:
  order: 21
---

The last two event types do not add new triggers. They combine the existing ones. A **multiple** event, marked with a pentagon, stands for several triggers or several results at once. A **parallel multiple** event, marked with a plus sign, stands for several triggers that must all occur. Both are part of the specification and are useful in descriptive models, but they are among the least supported elements in engines.

## Multiple catching events: any one of several triggers

A catching multiple event, with an empty pentagon, has two or more event definitions, such as a message and a signal, or a message and a timer. It occurs when any one of them occurs. It can be a start event, an intermediate catching event, a boundary event in both variants, or the start event of an event sub-process.

Take a complaints process that can be started either by a letter from a customer or by a report from the call centre. Instead of two start events, a modeller can draw one multiple start event, "Complaint received", that covers both triggers. The diagram is more compact, but the reader no longer sees which triggers there are without looking into the properties of the event. That is the main weakness of multiple events: the pentagon says "several things", but not which.

## Parallel multiple events: all of several triggers

A parallel multiple event, with an empty plus sign, also has two or more event definitions, but it occurs only when all of them have occurred. It exists only as a catching event: as a start event, an intermediate catching event, a boundary event and an event sub-process start event.

The best-known use is the problem described on the page about [start events](/knowledge/bpmn/events/start-events/): a process that should start only when both an order and a payment have arrived. A parallel multiple start event expresses exactly this. The practical difficulty is that the engine has to remember the first trigger while waiting for the second, and to decide which first trigger belongs to which second one. For a start event, this is a correlation problem without an instance to correlate with. This is why most engines do not support it, and why the more common solution is to start the process with one event and wait for the other with an intermediate event.

## Multiple throwing events: several results at once

A throwing multiple event, with a filled pentagon, performs all of its event definitions: for example, it sends a message and broadcasts a signal. It can be an intermediate throwing event or an end event. There is no throwing parallel multiple event, because for throwing there is no difference between "any" and "all": a throwing event always performs all its results.

In most cases, two throwing events one after the other, or a throwing event followed by an end event, are clearer than one multiple event. The pentagon hides what is sent; two separate symbols show it.

## Multiple events or several separate elements

For every use of a multiple event there is an alternative that uses only simple events, and it is usually easier to read:

Several start events instead of a multiple start event. Each creates instances on its own, which is what a multiple start event does too.

Several boundary events instead of a multiple boundary event. Each can have its own path, which is often useful anyway, because different triggers usually need different handling.

An event-based gateway with several catching events instead of a multiple intermediate catching event. It waits for whichever comes first and shows each possibility explicitly.

Two throwing events in sequence instead of a multiple throwing event.

The multiple event remains useful in high-level descriptive models, where the point is to say "this can be started in several ways" without going into detail. Once a model is meant to be read precisely or executed, it is usually better to replace it with explicit elements.

:::note[How engines handle it]
Multiple and parallel multiple events are rarely supported for execution. Neither Camunda 7 nor Camunda 8 supports them for execution, so an executable model has to use the alternatives described above. Check the BPMN coverage of your engine before using them.
:::

## Sources

- [OMG: BPMN 2.0.2 specification](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), the Multiple and Parallel Multiple event types in the Events clause and the trigger tables for each position
