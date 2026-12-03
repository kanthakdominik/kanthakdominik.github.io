---
title: "Abstract task"
description: "The task without a type: what it means, when leaving the type open is the right choice, and when it hides information the reader needs."
sidebar:
  order: 1
---

The abstract task is the plain rounded rectangle with a name and no icon. The specification simply calls it a task, or sometimes a none task; in tools it often appears as "task" or "undefined task". It is the activity that most diagrams start with, and in many descriptive models it is the only kind of activity used. This page explains what it says, what it deliberately does not say, and when that is a good or a bad thing.

## What an abstract task says

An abstract task says that a piece of work is done at this point of the process, and names it. It says nothing about how the work is performed: whether a person does it with the help of a system, a person does it by hand, a system does it alone, or a message is sent. The specification describes it as a task whose type is not defined, and an engine has no instruction for performing it.

This is not a defect. A model always leaves out some details, and how a step is carried out is often one of the details that does not matter for the purpose of the diagram. A process map for a management meeting, a first workshop with the business, or a diagram that explains the order of work to new employees does not need to know which steps are automated.

## When the abstract task is the right choice

The abstract task is the right choice in descriptive models, where the goal is to show the flow of work and its responsibilities. Its neutrality helps here. Business readers do not stop to wonder what the small gears in the corner mean, and the discussion stays on what is done and in what order.

It is also the right choice when the way of performing a step has not been decided. Early in a project, it is often unclear whether a check will be done by a clerk or by a rule engine. Marking it as a user task would suggest a decision that has not been taken. Leaving it abstract states honestly that the question is open.

## When it hides information

As a model moves towards an analytic or executable level, the abstract task becomes a weakness. The difference between work done by a person and work done by a system is one of the most important facts about a step. It affects how long the step takes, what it costs, how it can fail and who must be available. A diagram in which every step is abstract hides all of this. A reader who sees "Check credit history" does not know whether the process waits for a person or gets an answer in milliseconds.

A good rule is to type every task whose way of being performed is known and matters to the reader. In an analytic model that usually means all tasks. In a descriptive model it can mean only those where the type is the point, for example to show which steps are automated.

## Abstract tasks in executable models

In an executable model, an abstract task has no implementation, so an engine has nothing to execute. Most engines treat it as a pass-through: the token enters the task and leaves it immediately. This is sometimes used deliberately, as a placeholder in a model that is not finished yet, or as a step that only marks a state, although a none intermediate event usually does that more clearly. An abstract task left in a production model by accident, where real work was meant, is a bug that no error message will reveal: the step will simply be skipped.

:::note[How engines handle it]
Camunda 7 and Camunda 8 both treat an abstract task as a pass-through activity that completes immediately. Execution listeners or similar hooks can still be attached to it, but if the step stands for real work, it should be given a proper task type.
:::

## Common mistakes

The first mistake is an analytic model in which every step is abstract, so that the reader cannot tell people from systems. The second is the opposite: a descriptive model for business readers full of task icons that nobody asked for. The third is an abstract task in an executable model that was meant to do something. The fourth is using an abstract task to represent a state ("Order approved"), which is the job of an event.

## Sources

- [OMG: BPMN 2.0.2 specification](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), the Task sub-clause and the definition of task types
