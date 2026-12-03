---
title: "None events"
description: "Events without a trigger or result: the none start event, the none intermediate event used as a milestone, and the none end event, and when each of them is the right choice."
sidebar:
  order: 10
---

A none event is an event with no icon inside the circle. It defines no trigger and produces no result that the model describes. It is the simplest event in BPMN and also the most common one: almost every diagram contains at least one none start event or none end event. Some books and tools call it a blank or untyped event. This page opens the second part of the chapter, in which each trigger type has its own page, and it starts with the case where there is no trigger at all.

## Where a none event can appear

A none event can stand in three positions: as a start event, as an intermediate throwing event on the path of the process, and as an end event. It cannot be an intermediate catching event or a boundary event, and it cannot start an event sub-process. The reason is the same in all these cases. A catching event waits for something, and an event without a trigger would have nothing to wait for, so it would either never occur or occur immediately, and neither makes sense.

## The none start event

A none start event says that the process starts, but does not say what starts it. That is not a weakness of the model. Very often the trigger is outside the scope of what the diagram is meant to show: a clerk opens a form and clicks "start", another system calls the engine through its programming interface, or the process is called from a parent process through a call activity. In each of these cases the model does not need to know the details.

There is one place where the none start event is not just allowed but required: inside an embedded sub-process. The sub-process starts when a token reaches it in the parent process, so its start event only shows where the inner flow begins, and it must not have a trigger. A process that is meant to be called through a call activity normally has a none start event for the same reason: it is started by the call, not by a trigger of its own.

In a descriptive model, the none start event is often a sign that the author has not yet decided how the process starts. That is fine at an early stage, but once the trigger is known, it is worth showing it. A message start event called "Application received" tells the reader much more than a none event with the same name, because it says that the application comes from outside, from a participant who sent it.

## The none intermediate event

A none intermediate event is always a throwing event. The token passes through it instantly; nothing is sent, nothing is waited for. Its only role is to mark that the process has reached a certain state. This is why it is usually called a milestone. "Contract signed", "Goods packed" or "Application complete" are typical names.

Although it does nothing, a milestone is useful for two reasons. For the reader, it divides a long process into stages and names the moments that the business cares about. For an engine, the passage through the event is recorded in the history of the instance, so it can be used to measure how long each stage took and how many instances reached a given point. A good milestone marks a state that is not obvious from the activities around it. A milestone that only repeats the name of the preceding task ("Invoice checked" right after "Check invoice") adds nothing and makes the diagram longer.

## The none end event

A none end event ends the path of the token that reached it and does nothing else. As described on the page about [end events](/knowledge/bpmn/events/end-events/), it ends only that path: the instance ends when no token is left in it. The none end event is by far the most common end event, and in most processes it is the right choice. A different end event is needed only when the end of a path must have an effect: send a message, throw an error, raise an escalation, trigger compensation or terminate the whole scope.

What a none end event lacks in behaviour, its name must make up for. "Application approved" and "Application rejected" are two different outcomes, and they should be two different end events, even if both are none events. A process with one end event called "End" tells the reader nothing about the possible outcomes.

## Common mistakes

The most common mistake is the none start event used where the trigger is well known and important for understanding the process, especially when the process is started by a message from a customer. The second is a milestone after every activity, which makes the diagram longer without adding information. The third is an attempt to draw a none intermediate catching event in the belief that it will "wait for something unspecified". Such an event does not exist; if the process has to wait, the model must say what for.

## Sources

- [OMG: BPMN 2.0.2 specification](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), the sub-clauses on Start, Intermediate and End Events and the trigger tables for each position
