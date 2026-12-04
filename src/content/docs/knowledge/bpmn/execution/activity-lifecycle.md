---
title: "The activity lifecycle"
description: "The states every BPMN activity passes through, from inactive to completed, failed, terminated or compensated, the transitions between them, and what they explain about boundary events, loops and sub-processes."
sidebar:
  order: 3
---

Every activity in a running process passes through a defined sequence of states. The specification describes them as a lifecycle, a small state machine with a handful of states and the transitions between them. The [activities overview](/knowledge/bpmn/activities/) introduced the lifecycle briefly. This page describes it in full, because it explains many rules that otherwise look arbitrary: when boundary events listen, why compensation applies only to some activities, what an engine's history records and what "cancelled" means for a task.

## The main path: inactive to completed

An activity begins **inactive**. Nothing has happened to it yet; no token has reached it. Most activities in most instances stay inactive for ever, because the instance takes a different path.

When a token arrives on an incoming sequence flow, the activity becomes **ready**. Being ready means that the activity has been reached and is allowed to start, but may still be waiting for something it needs, typically its input data. In most practical cases the transition from ready to the next state is immediate.

When the activity actually starts its work, it becomes **active**. A user task appears in someone's work list, a service task calls its service, a sub-process places a token at its inner start event. While the activity is active, its boundary events are listening for their triggers.

When the work is done, the activity enters **completing**. This intermediate state exists because some work may still be running on behalf of the activity: a non-interrupting boundary event may have started a path that has not yet finished, or a sub-process may still contain tokens. The activity stays completing until all such work is finished.

Then the activity becomes **completed**. Its output data is written, tokens are placed on its outgoing flows, and the instance moves on.

## The alternative paths

The lifecycle has three ways out other than successful completion.

**Failing and failed.** If something goes wrong while the activity is active, such as an error thrown inside a sub-process or a service that reports a business error, the activity moves to failing and then to failed. If an error boundary event catches the error, the process continues along the boundary path; the activity itself remains failed. If nothing catches it, the error propagates to the enclosing scope, as described on the page about [scopes and propagation](/knowledge/bpmn/execution/scopes-and-propagation/).

**Terminating and terminated.** If the activity is stopped from outside while it is active, it moves to terminating and then to terminated. This happens when an interrupting boundary event on the activity fires, when an interrupting event sub-process in the enclosing scope starts, when a terminate end event is reached in the same scope, or when the event-based gateway's race is won by a different event. A terminated activity did not fail; it was simply cut short.

**Withdrawn.** An activity that was ready but never became active can be withdrawn. The typical case is the event-based gateway: all the events and receive tasks after it are ready, the first one to be triggered becomes active, and the others are withdrawn.

## Compensation

A completed activity can later be compensated, if it has a compensation handler and compensation is triggered for it. It then moves to **compensating** while its compensation activity runs, and to **compensated** when that activity completes. If the compensation itself fails, the activity ends as failed.

Two rules follow from the lifecycle. Only completed activities can be compensated: an activity that failed, was terminated or never ran has nothing to undo, at least from the model's point of view. And compensation is a separate stage after completion, not a reversal of the transitions; the activity does not go back to inactive, it moves on to compensated. The page about [compensation and transactions](/knowledge/bpmn/execution/compensation-and-transactions/) describes the whole mechanism.

## What the lifecycle explains

**Boundary events listen only while their activity is active.** A timer boundary event starts counting when the task becomes active and stops when it completes, fails or is terminated. An error that happens before the activity starts or after it completes cannot be caught by its boundary event. This is why a timer attached to a task measures the duration of that task and nothing else.

**Interrupting and non-interrupting events lead to different states.** An interrupting boundary event moves the activity to terminating. A non-interrupting one leaves it active, but the extra path it starts must finish before the activity can leave completing.

**Loops and multi-instance activities have a lifecycle for each repetition.** A multi-instance activity as a whole is active while any instance runs, and each inner instance has its own lifecycle. When a completion condition is met, the inner instances that are still active are terminated, and the multi-instance activity completes.

**Sub-processes nest lifecycles.** A sub-process is active while its inner flow runs, and each activity inside has its own lifecycle. When the sub-process is terminated, every active activity inside it is terminated too.

## The lifecycle in monitoring and history

The lifecycle is what monitoring tools show. An activity marked as active in a running instance is in the active state; one shown as completed reached completed; one shown as cancelled or terminated was cut short. History tables in engines keep the start time, end time and final state of every activity instance. Knowing the lifecycle helps to read them correctly: a user task that ended as terminated after three days was not done badly, it was overtaken by a timer, a cancellation or a different event.

:::note[How engines handle it]
Camunda 7 and Camunda 8 use simplified versions of this lifecycle. Elements are activated, then completed or terminated; the ready and completing states are not visible as separate states. Technical failures that stop an activity, such as an exception in a delegate or a job that has run out of retries, are shown as incidents on the active element rather than as a failed state; the activity stays active until the incident is resolved. Compensation, where supported, appears as the execution of the compensation handler for each completed activity.
:::

## Common misunderstandings

The first misunderstanding is expecting a boundary timer to cover the time before its task starts, for example the time a task waits in a queue before a person picks it up. In BPMN terms the task is already active while it waits for a person, so the timer runs, but it does not cover the time before the token arrives. The second is expecting compensation for an activity that was terminated before it completed. The third is reading "terminated" in a monitoring tool as a failure, when it usually means that another event took precedence.

## Sources

- [OMG: BPMN 2.0.2 specification](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), the Execution Semantics clause, section on activities and the activity lifecycle diagram
