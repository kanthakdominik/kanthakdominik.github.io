---
title: "Anti-patterns: overview"
description: "Why bad process models are created, what an anti-pattern is, how to recognise a problem before it reaches production, and how the pages of this chapter show each problem as a pair of diagrams."
sidebar:
  order: 0
  label: "Overview"
---

The chapter on [patterns](/knowledge/bpmn/patterns/) collected solutions that work. This chapter collects the opposite: **anti-patterns**, solutions that look reasonable, are used often, and cause problems. Some break the process at runtime, some make the model misleading, and some only make it harder to read and change. Each of them is common enough that most modellers make it at least once, which is exactly why it is worth knowing.

## Why bad models are created

Few bad models are drawn by people who do not care. Most come from understandable causes.

**Habits from other notations.** Flowcharts have one kind of decision diamond and no notion of tokens; people used to them draw BPMN gateways the same way and are surprised when a parallel merge waits for ever. Swimlane diagrams from older methods put phases into lanes; BPMN lanes mean responsibility.

**Modelling the happy path and adding exceptions later.** A model that starts as the normal case and receives each exception as a patch, wherever there is room, ends up with crossing flows, duplicated steps and merges of the wrong type.

**Mixing purposes.** A model meant both to explain the process to the business and to run in an engine tends to collect technical detail that the business cannot read and simplifications that the engine cannot run.

**Not playing the game.** Many errors would be found in minutes by following tokens through the unusual paths. Models that are only read, never played, keep their errors until a real instance finds them.

**No review.** The author reads the model as it was meant. A second reader sees what it says.

## Recognising a problem early

Three practices catch most anti-patterns before they cause harm. The [model review checklist](/knowledge/bpmn/good-practices/review-checklist/) gives a reviewer the questions to ask. The [token game](/knowledge/bpmn/execution/token-game/), played for every path, finds structural errors. And automated linting, available in most modelling tools, catches the mechanical problems, such as gateways without default flows, unconnected elements and merges of the wrong type, at the moment they are drawn.

## How the pages are organised

Each page in this chapter groups related anti-patterns. For every problem it describes what the anti-pattern looks like, why people use it, what goes wrong, and how to fix it. Where a picture helps, the problem is shown as a pair of diagrams: first the wrong version, then the corrected one, with the same subject so that the difference stands out.

The chapter covers [mistakes in the flow](/knowledge/bpmn/anti-patterns/flow-mistakes/), such as missing synchronisation, deadlocks and decisions hidden in the wrong elements; [mistakes with events](/knowledge/bpmn/anti-patterns/event-mistakes/), such as errors used for normal outcomes and signals used instead of messages; [mistakes in collaboration](/knowledge/bpmn/anti-patterns/collaboration-mistakes/), such as one pool for every participant and lanes used as phases; and [spaghetti diagrams](/knowledge/bpmn/anti-patterns/spaghetti/), models that are too large or too technical to be understood.

## Sources

- [Jan Mendling, Hajo Reijers and Wil van der Aalst: Seven process modeling guidelines (7PMG)](https://doi.org/10.1016/j.infsof.2009.08.004), Information and Software Technology, 2010
- [bpmnlint](https://github.com/bpmn-io/bpmnlint), a library of automated checks for BPMN models
