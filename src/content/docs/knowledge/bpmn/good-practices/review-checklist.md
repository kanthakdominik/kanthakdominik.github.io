---
title: "Model review checklist"
description: "The questions worth asking in every review of a BPMN model, grouped by purpose, readability, structure, events and data, collaboration and execution, with the reason behind each question."
sidebar:
  order: 5
---

A review by a second person is the most effective way to improve a process model. The author knows what the model is meant to say, and therefore reads it that way; a reviewer reads what it actually says. This page collects the questions that are worth asking in every review. Each comes with a short reason, because a checklist is only useful when the reviewer understands why each point matters and can judge when it does not apply.

## Purpose and audience

**Is it clear who the model is for and what question it answers?** A model without a stated purpose tends to be too detailed for some readers and too coarse for others. The purpose decides the right level of detail, as described on the page about [decomposition](/knowledge/bpmn/good-practices/decomposition/).

**Does the model start and end where the process really starts and ends?** A process that begins in the middle of the real work, or stops before the outcome is delivered, leaves the reader guessing about what happens around it.

**Is the scope of the model stated, and is everything outside it shown as an outside participant?** Work done by other departments or partners should be visible as pools or message flows, not silently assumed.

## Readability

**Can a person outside the team read the model without explanation?** This is the most important single test, and the easiest to run: give the diagram to a colleague and ask them to tell the story.

**Do activities have verb-and-object names, events state names, gateways questions and their flows answers?** The page about [naming](/knowledge/bpmn/good-practices/naming/) explains the conventions. Names are the cheapest thing to fix and the most common thing to be wrong.

**Does the happy path run on a straight line from left to right?** A reader should be able to find the normal case at a glance; the page about [layout](/knowledge/bpmn/good-practices/layout/) describes the conventions.

**Are there crossings, flows running backwards without being loops, or labels away from their elements?** Each costs the reader attention and risks a misreading.

**Does the diagram fit on one screen at a readable size?** If not, it probably needs decomposition.

## Structure and flow

**Is every split closed by a merge of the same type?** Mismatched pairs are the source of the two classic structural errors, the deadlock and the missing synchronisation, described on the page about [soundness](/knowledge/bpmn/execution/soundness/).

**Does every exclusive and inclusive gateway have a default flow, or conditions that cover every case?** A gateway with no valid path stops the process at runtime.

**Can every element be reached, and can every path reach an end?** Dead elements and paths that lead nowhere usually point to a misunderstanding or a forgotten case.

**Does every loop have a reliable exit?** Loops that depend on a person eventually deciding differently can run for ever; a limit on rounds or time keeps them bounded.

**Are decisions made by gateways and work done by activities?** A task called "Check whether approved" followed by an unnamed gateway hides the decision; an activity that is really a decision table belongs in a business rule task.

**Has the token game been played for the unusual paths, not only the happy one?** Most errors live in the paths that the author looked at least. The [token game](/knowledge/bpmn/execution/token-game/) page describes the technique.

## Events and exceptions

**Are the important exceptions modelled, and are they the business ones?** A model that shows only the happy path describes a process that does not exist. But technical failures, such as unreachable services, should not be drawn everywhere; they belong to retries and monitoring, as described on the page about [exception handling](/knowledge/bpmn/patterns/exceptions/).

**Does every wait for something outside the process have a time limit?** A wait without a timeout turns a lost message into an instance that never ends.

**Is each event type the right one?** A signal broadcasts to everyone; a message goes to one recipient. An error ends the activity; an escalation may not. Using the wrong one changes the behaviour, not just the look.

**Are interrupting and non-interrupting boundary events used deliberately?** The difference, solid or dashed border, decides whether the work continues, and is easy to get wrong by accident.

## Data and collaboration

**Is it clear what data each decision is based on, and is that data available at that point?** A gateway question that cannot be answered from the data present is a hidden manual step.

**Are sequence flows only used inside a pool, and message flows only between pools?** Mixing them breaks the rules of the notation and, more importantly, hides who is responsible for what.

**Do lanes represent roles, not people or phases?** Lanes named after phases of the process duplicate what the flow already shows and make the diagram harder to change.

## Execution, if the model is meant to run

**Is every task something the engine does, hands to a person, or waits for?** Steps that happen outside the engine's knowledge either need a user task to record their result or do not belong in the executable model.

**Are the steps that call other systems safe to repeat?** Retries and restarts will repeat them; the page about [executable models](/knowledge/bpmn/good-practices/executable-models/) explains why idempotence matters.

**Is it clear how messages are correlated, and is the key present in every message?** Correlation problems are among the hardest to diagnose in production.

**Do element ids have meaningful, stable values?** They appear in logs, code and monitoring, and changing them later breaks the migration of running instances.

**Do tests cover every path of the model?** An executable model is code, and the paths that are not tested are the ones that will fail.

## Using the checklist

Not every question applies to every model: a high-level overview does not need timeouts, and a descriptive model does not need idempotent steps. The checklist is a set of prompts, not a form to fill in. Used regularly, it changes how models are written in the first place, which is where it does the most good.

## Sources

- [Jan Mendling, Hajo Reijers and Wil van der Aalst: Seven process modeling guidelines (7PMG)](https://doi.org/10.1016/j.infsof.2009.08.004), Information and Software Technology, 2010
- [bpmnlint](https://github.com/bpmn-io/bpmnlint), a library of automated checks for BPMN models, several of which correspond to questions on this list
