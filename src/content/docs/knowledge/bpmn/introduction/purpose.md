---
title: "Why BPMN exists"
description: "The problem BPMN solves, who it serves, what it is used for and what it deliberately does not model."
sidebar:
  order: 2
---

BPMN exists so that different people can look at the same process and understand it the same way. That sounds trivial, but in practice a lack of shared understanding is the most common reason why process improvement and automation projects fail. This page explains exactly what problem the notation solves, what it is used for and where its scope ends.

## The problem: everyone sees a different process

Take a simple example: handling a supplier invoice. The accountant knows the invoice has to be checked for formal correctness. The manager knows they have to approve it, but not what happened to it before. The IT department knows the finance system accepts a payment instruction through some interface. The auditor wants to know who decided to pay and when. Each of them holds a fragment of the process in their head, and nobody has the whole. When they get together to improve or automate the process, their descriptions do not match, and a week after the workshop everyone remembers the verbal agreements differently.

A drawing helps, but only if everyone reads it the same way. If one person draws a decision as a diamond, another as a rectangle with a question mark and a third does not draw it at all because "it's obvious", the diagram merely moves the misunderstanding from the conversation onto paper. BPMN solves this by fixing one vocabulary of symbols with a precisely defined meaning. A circle is always an event, a rounded rectangle is always an activity, a diamond is always a gateway, and a solid line with an arrowhead always means order of execution. These meanings do not depend on the tool, the company or the person drawing.

## A shared language for business and IT

The most important property of BPMN is that the same diagram can serve different audiences at different stages. At the beginning, an analyst and business people draw the process at a high level to agree on how it works today or how it should work tomorrow. That diagram is simple and contains no technical detail. Later the same model can be refined: exception handling, time limits, communication with other participants. Finally, if the process is to be automated, a developer adds the information the engine needs, such as which system to call in a given task and which data to pass.

What matters is that the diagram stays readable to everyone at every stage. A department head does not need to understand a task's technical configuration to see that after three days without a decision the system sends them a reminder. A developer does not need to guess what the analyst meant, because the meaning of every element is defined in the specification. This is what distinguishes BPMN from ordinary flowcharts and from tools in which the business model and the implementation are two completely different artefacts.

## What BPMN is used for

There are four main uses, and in practice they often overlap.

The first is **documentation**. An organisation describes its processes so that new employees know how to work, to meet regulatory or audit requirements, or simply to have a shared reference point. Readability matters most here, and the level of detail is moderate.

The second is **analysis and improvement**. A team draws the process as it is, looks for unnecessary steps, waiting, hand-offs and places where errors arise, and then draws the target process. This needs more detail, especially the exception paths, because that is usually where most of the problems hide.

The third is **communication between organisations**. When two companies integrate their processes, for example an online shop and a courier, a collaboration diagram shows which messages they exchange, in what order, and what happens when a reply does not arrive. Each side can hide its internal process and show only the interface.

The fourth is **automation**. A BPMN model is deployed to a process engine, which creates process instances, assigns tasks to people, calls systems, watches deadlines and records history. Here the diagram stops being an illustration and becomes the source code of the process. Any imprecision in the model turns into a defect in behaviour.

## What BPMN does not model

Just as important as what BPMN is for is what it deliberately leaves out. Its authors consciously limited its scope to processes, meaning the flow of work over time. People who try to use BPMN for something else usually end up with a diagram that is unreadable or misleading.

BPMN does not describe **organisational structure**. Lanes show who performs an activity in this particular process, but they are not an org chart. They say nothing about who reports to whom or which departments exist.

BPMN is not a **data model**. A diagram can show the data objects a process reads and creates, but not their structure, fields or relationships. Other models are meant for that, such as UML class diagrams or database schemas.

BPMN is not meant for writing down **complex business rules**. A gateway can route the process according to the outcome of a decision, but the decision logic itself, for example a table that sets a discount from the order value, the customer segment and the purchase history, should be described separately. The OMG has a separate standard for this, DMN, and a BPMN process invokes a decision through a business rule task.

BPMN is a poor fit for **unstructured work**, where the order of steps depends largely on human judgement and changes from case to case. The standard has only limited means for this, such as the ad-hoc sub-process. For such situations the OMG created CMMN, which is built on a completely different way of thinking about work.

BPMN also does not describe **strategy, goals or metrics**, it is not a language for designing screens, and it is not a programming language. Even in an executable model, technical logic such as calling a service or transforming data is written in code or in the engine configuration, and the diagram only shows when and in what context it runs.

## Why a standard and not just any drawing

You might ask why bother with a formal standard when a simple sketch in a drawing tool also shows something. The answer has several layers. A standard means people learn the notation once and can use it in any company and any tool. It also means the model is stored in a format that can be moved between tools and is not owned by a single vendor, so the organisation is not locked in. Finally, a standard with defined execution semantics allows a model to be checked automatically: a tool can point out a gateway that may block the process or a path that never ends. In a drawing without formal meaning, such errors only show up in practice.

There is also a less obvious argument. A notation with precise meaning forces precise thinking. When an analyst has to decide whether two activities run in parallel or one after the other, or whether an event interrupts work or only starts an additional path, they ask questions that nobody would ask with a loose sketch. Very often those questions turn out to be the most valuable result of modelling.

## Sources

- [OMG: BPMN 2.0.2 specification](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), in particular the clause on the scope and goals of the standard
- [OMG: DMN](https://www.omg.org/spec/DMN/) and [CMMN](https://www.omg.org/spec/CMMN/), the standards that complement BPMN
