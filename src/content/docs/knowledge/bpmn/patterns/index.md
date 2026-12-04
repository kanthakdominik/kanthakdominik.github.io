---
title: "Patterns: overview"
description: "Where process patterns come from, the Workflow Patterns initiative and its catalogue, how the patterns map to BPMN, and how to read the pattern pages in this chapter."
sidebar:
  order: 0
  label: "Overview"
---

Most process models, however different their subject, are built from a small number of recurring shapes. An order is checked by two departments at once and then continues; a request is approved or rejected; a reminder goes out if nobody reacts within two days; a payment is refunded if the order is cancelled. These shapes are **patterns**: proven solutions to problems that come up again and again. Knowing them saves time, because a modeller who recognises a pattern does not have to invent a solution, and it improves quality, because the known solution has already been examined for the mistakes that a new one would probably repeat.

## Where the patterns come from

The best-known catalogue of process patterns is the work of the **Workflow Patterns initiative**, started around the year 2000 by Wil van der Aalst, Arthur ter Hofstede and their colleagues at Eindhoven University of Technology and Queensland University of Technology. Their goal was not to promote a notation but to compare the workflow systems of the time. They collected the situations that occur in real processes, described each one independently of any tool, and then checked which systems could express it.

The first catalogue, published in 2003, described twenty control-flow patterns. A revised version from 2006 extended it to more than forty and sharpened the definitions. Alongside the control-flow patterns, the initiative published catalogues of data patterns, about how data is passed and visible; resource patterns, about how work is assigned to people; and exception handling patterns. The catalogues were used to evaluate many languages and products, BPMN among them, and they influenced the design of BPMN 2.0 itself: several constructs, such as the event-based gateway and the complex gateway, exist mainly because a pattern needed them.

## How the patterns map to BPMN

Some patterns map one to one to a BPMN element. The parallel split is the parallel gateway; the deferred choice is the event-based gateway. Others need a combination of elements, such as a sub-process with a boundary event to cancel a region of work. A few have no direct equivalent and must be approximated, usually with conditions on data. The pages in this chapter show for each pattern the BPMN construct that expresses it best, explain the alternatives, and say where the construct is weak.

The original catalogue describes patterns abstractly, with names such as "Structured Synchronizing Merge" or "Cancelling Partial Join". These names are precise but not always intuitive. The pages use them where it helps to find the pattern in the literature, but they focus on what the pattern does and when it is needed.

## The pages of this chapter

The chapter starts with the control-flow patterns from the catalogue, in order of difficulty: [basic control flow](/knowledge/bpmn/patterns/basic-control-flow/), with sequence, parallel paths and choices; [advanced branching and synchronisation](/knowledge/bpmn/patterns/advanced-branching/), with multiple choices, discriminators and partial joins; [multiple instances](/knowledge/bpmn/patterns/multiple-instances/); and [state and cancellation](/knowledge/bpmn/patterns/state-and-cancellation/), with the deferred choice, milestones and the cancellation of activities, regions and whole cases.

It then turns to practical patterns that every process designer meets, regardless of the catalogue: [time](/knowledge/bpmn/patterns/time/), with deadlines, reminders and timeouts; [approvals and the four-eyes principle](/knowledge/bpmn/patterns/approvals/); [messaging and correlation](/knowledge/bpmn/patterns/messaging/); [compensation and the saga](/knowledge/bpmn/patterns/saga/), for long-running distributed transactions; and [exception handling](/knowledge/bpmn/patterns/exceptions/).

## How to read a pattern page

Each pattern is described in the same order: the problem it solves, the BPMN solution, a diagram where it helps, and the variants and pitfalls. Where engines behave in a way that matters for the pattern, a short note says how Camunda 7 and Camunda 8 handle it. A pattern is a starting point, not a template to copy blindly: a real process often combines several, and the art is in recognising which ones and fitting them together without breaking the rules described in the chapter on [execution semantics](/knowledge/bpmn/execution/token-game/).

## Sources

- [Workflow Patterns initiative](http://www.workflowpatterns.com/), with the control-flow, data, resource and exception handling catalogues
- [Workflow Patterns: control-flow patterns](http://www.workflowpatterns.com/patterns/control/)
- [OMG: BPMN 2.0.2 specification](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN)
