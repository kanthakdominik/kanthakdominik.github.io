---
title: "Modelling for automation"
description: "What changes when a BPMN model is meant to be executed by an engine: explicit waits and transaction boundaries, idempotent steps, data and correlation, error paths, versioning and the coexistence of running instances."
sidebar:
  order: 4
---

A model drawn to explain a process and a model meant to be executed by an engine look alike, but they answer different questions. The first must be understood by people; the second must also be unambiguous for a machine, and it must keep working while thousands of instances run, systems fail and the model itself changes. This page describes what a modeller has to think about when a model is meant to run, independently of any particular engine. The notes on individual elements throughout this knowledge base describe the specifics of Camunda 7 and Camunda 8.

## Every step must be something the engine does or waits for

In a descriptive model, "Discuss the offer with the customer" is a perfectly good task. In an executable model, every task must be one of a small number of things: something the engine does itself, such as calling a service or running a script; something it hands to a person and waits for, a user task; or something it waits for from outside, a message, a timer or a signal. Steps that happen outside the engine's knowledge, such as a phone call, are either represented by a user task in which someone records the result, or left out of the executable model.

This often makes executable models shorter than descriptive ones in some places, because purely manual steps disappear, and longer in others, because waits, retries and error paths that were implicit become explicit.

## Waiting is explicit

An engine does exactly what the model says. If the process must wait for a document, a reply or a deadline, the model must contain the wait: a receive task, a catching event, a timer, an event-based gateway. And every wait for something outside the engine's control should have a way out, typically a timer, because otherwise a lost message turns into an instance that waits for ever. The page about [messaging patterns](/knowledge/bpmn/patterns/messaging/) describes the details, including the problem of a message that arrives before the process waits for it.

## Transaction boundaries and persistence

An engine does not save the state of an instance after every element. It runs from one wait state to the next in a single step, and saves the state when it reaches a wait, a user task, a receive event, a timer or a step marked as asynchronous. If something fails in between, the engine goes back to the last saved state and tries again from there.

Two consequences follow for the modeller. First, steps between two wait states may be executed more than once, so they must be safe to repeat. Second, the placement of these boundaries decides what is retried after a failure and what the operator sees. Most engines offer a way to add such boundaries explicitly, and deciding where to put them is part of designing an executable model.

## Idempotence

Because steps can be repeated, after a retry, a restart or a failed acknowledgement, every step that changes something outside the engine should be idempotent: doing it twice should have the same effect as doing it once. A payment service that recognises a repeated request by its identifier, a booking that is looked up before it is created, a message whose duplicate is ignored by the receiver: each turns an accidental repetition into a harmless one. Idempotence is cheaper to design in from the start than to add after the first double charge.

## Data: as little as needed

An executable process carries data in variables, and every variable is stored with the instance. A good executable model keeps in the process only the data it needs to route and to correlate, such as identifiers, amounts and decisions, and leaves documents and large records in the systems that own them, referring to them by identifier. This keeps instances small, avoids copies that go out of date, and limits the amount of personal data held by the engine.

Every value used in a gateway condition must exist when the gateway is reached. Conditions that refer to missing variables are among the most common runtime failures of executable models.

## Correlation

Every message that reaches a running instance must be matched to it, and every message start event must avoid creating duplicates. The correlation key, typically a business identifier such as an order number, should be chosen early and be present in every message. Changing it in the middle of a process, or using a value that is not unique, leads to messages that reach the wrong instance or none at all.

## Error paths

A descriptive model may leave exceptions out to keep the picture clear; an executable model cannot. Each step that can fail in a business sense needs an explicit path for that failure, and the model must distinguish business errors, handled in the flow, from technical failures, handled by retries and incidents. The page about [exception handling](/knowledge/bpmn/patterns/exceptions/) describes the distinction in detail.

## Versioning and running instances

An executable process changes over time, but its running instances do not disappear when it does. When a new version is deployed, instances that started on the old version usually continue on it, while new instances start on the new one. For a while, sometimes for months, several versions run side by side. A modeller should therefore expect that any change will coexist with older instances, and design changes accordingly: new messages and variables should not be required by old instances, and removed elements may still be in use.

Moving running instances to a new version, migration, is possible in most engines but requires that each active element of the old version can be mapped to an element of the new one. Stable element ids make this much easier, which is one reason to give elements meaningful ids from the start and to keep them unchanged.

## Testing

An executable model is code, and it deserves tests. The most valuable tests drive an instance through each path of the model, the happy path and every exception, with the external services replaced by stubs, and check that it ends where it should. Such tests catch the structural problems described on the page about [soundness](/knowledge/bpmn/execution/soundness/) long before they reach production.

## Sources

- [OMG: BPMN 2.0.2 specification](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), the Execution Semantics clause and the conformance clause on process execution conformance
- [Camunda 8 documentation: process instance migration](https://docs.camunda.io/docs/components/concepts/process-instance-migration/)
