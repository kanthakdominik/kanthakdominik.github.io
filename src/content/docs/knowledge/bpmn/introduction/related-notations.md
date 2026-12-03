---
title: "BPMN and other notations"
description: "How BPMN relates to DMN and CMMN, and to EPC, UML activity diagrams, flowcharts, value stream mapping and BPEL."
sidebar:
  order: 6
---

BPMN did not appear in a vacuum, and it is not the only way to describe processes. Several other notations existed before it and alongside it, and some are still widely used. This page sorts out those relationships: which standards complement BPMN, which compete with it, and when it makes sense to reach for something else.

## Siblings from the OMG: DMN and CMMN

The Object Management Group looks after three standards that together cover most of what organisations want to model in operational work. BPMN describes processes, DMN describes decisions and CMMN describes cases. They are sometimes called the "triple crown", although that is an informal name used by parts of the community and by tool vendors.

**DMN** (Decision Model and Notation) is for modelling business decisions. The first version came out in September 2015, and the standard has been revised regularly since. DMN defines a decision requirements diagram, which shows which decisions depend on which data and on which other decisions, and decision tables and the FEEL expression language for writing the logic itself. Combined with BPMN, DMN solves one of the most common problems in process modelling: diagrams overloaded with gateways that try to encode complicated logic. Instead of ten gateways with conditions in the process, there is one business rule task that invokes the decision, followed by one gateway that routes the process by the result. The decision logic lives separately, is readable by the business and can change without changing the process.

**CMMN** (Case Management Model and Notation) is for modelling work whose course cannot be fixed in advance. Version 1.0 came out in May 2014 and 1.1 in December 2016. In CMMN, instead of a sequence of steps, you model a case: a set of tasks that may be performed, conditions that make them available, and milestones that mark progress. What actually gets done and in what order is largely decided by the person handling the case. Typical examples are handling an insurance claim, managing a patient's care or investigating a complaint. CMMN never became as popular as BPMN and DMN, and some vendors that supported it have dropped that support, but the idea of separating structured from unstructured work remains very valuable.

The three standards touch at well-defined points. A BPMN process can invoke a DMN decision through a business rule task. A CMMN case can start a BPMN process as one of its tasks, and some engines also let a BPMN process start a case through their own extensions. So within one organisation, the predictable part of the work can be described as a process, the flexible part as a case and the rules as decisions, each in the notation that fits it.

## EPC: the event-driven process chain

The EPC notation (Event-driven Process Chain, in German Ereignisgesteuerte Prozesskette) was created in the early 1990s in August-Wilhelm Scheer's group and became popular through the ARIS tool and the documentation of SAP's reference models. In German-speaking countries and in many large companies it was the de facto standard for years before BPMN arrived.

An EPC diagram consists of alternating events (hexagons), which describe states, and functions (rounded rectangles), which describe activities. They are connected by AND, OR and XOR logical operators. A characteristic rule is that every function is followed by an event and vice versa, which makes EPC diagrams rather long-winded. The extended version, eEPC, adds organisational units, systems and data.

BPMN took a few ideas from EPC, but differs from it in important ways. It does not require an event between every pair of activities, it has a rich system of event and task types, it distinguishes sequence flow from message flow, and above all it has a standard file format and defined execution semantics. EPC is not the standard of any standards body and has no single official semantics, which makes exchanging and automating models harder. If you meet an organisation with a large repository of EPC models, migrating to BPMN is usually possible, but it takes more than a mechanical translation of symbols.

## UML activity diagram

UML, also an OMG standard, contains the activity diagram, which at first glance looks similar to a BPMN process diagram: it has initial and final nodes, actions, decisions, forks and joins, and even partitions that work like lanes. Many development teams used it to describe processes before BPMN became widespread.

The difference lies in purpose. UML is a language for modelling software, and its activity diagram mainly describes control and data flow in a system. It has no concepts such as a business participant, a message between organisations, a human task, a deadline or compensation, and the ones that can be expressed need stereotypes and team conventions. BPMN was designed from the outset for business processes, so these concepts are built in. In practice the UML activity diagram works well for describing algorithms and logic inside a system, and BPMN for describing processes that involve people and many systems.

## Flowcharts

The classic flowchart, with rectangles for operations, diamonds for decisions and ovals for start and end, is the ancestor of all process notations. Its symbols were standardised decades ago, and anyone who has seen a computer science class can read one. BPMN deliberately builds on this tradition: activities are rectangles, gateways are diamonds and events are circles, so people who know flowcharts quickly find their way around basic BPMN diagrams.

A flowchart, however, lacks the concepts needed to describe business processes: waiting for an event from outside, parallel work by several people, communication between participants, or handling exceptions while an activity is running. It is fine for a quick sketch, but once a process is to be analysed or automated, its limits show quickly.

## Value stream mapping

Value stream mapping comes from Lean and serves a different purpose than BPMN. It does not describe in detail who does what and in what order. Instead, it shows the flow of materials and information through the whole organisation, with an emphasis on processing times, waiting times, inventory and waste. Its goal is to find where time and money are lost.

The two techniques complement each other well. A value stream map shows the whole chain and points to areas for improvement, and BPMN then lets you design the new process in those areas precisely and, if needed, automate it.

## BPEL and XPDL: execution and interchange languages from the past

On the [history of BPMN](/knowledge/bpmn/introduction/history/) page I mentioned two formats that played an important role in the BPMN 1.x days. **WS-BPEL** (Web Services Business Process Execution Language), an OASIS standard at version 2.0 since 2007, was a language for executing processes built on web services. It had no graphical notation, so BPMN diagrams were translated into BPEL to run them. **XPDL** (XML Process Definition Language) from the Workflow Management Coalition was a format for exchanging models between tools, and from version 2.x it could store BPMN 1.x diagrams.

Both formats lost importance after BPMN 2.0, which has its own file format and its own execution semantics. You can still meet them in older systems, but new projects almost always use the native BPMN format.

## When to choose what

If you are describing a flow of work in which you can identify the order of steps, the participants and the decisions, choose BPMN. If the decision logic is complex and should be managed by the business, describe it in DMN and invoke it from the process. If the work is largely unpredictable and depends on expert judgement, consider CMMN or an ad-hoc sub-process in BPMN, and in practice often a solution outside the standards. If you first want to see the whole value chain and find waste, start with a value stream map. If you are describing an algorithm inside a single system, a UML activity diagram or a plain flowchart is enough.

Choosing a notation is not a choice for life, and in a mature organisation all these techniques can live side by side. What matters is that each one is used for what it was designed to do.

## Sources

- [OMG: DMN](https://www.omg.org/spec/DMN/1.0/About-DMN) and the [OMG list of business modelling standards](https://www.omg.org/spec/category/business-modeling/)
- [OMG: CMMN](https://www.omg.org/spec/CMMN/)
- [OMG: UML](https://www.omg.org/spec/UML/)
- [OASIS: WS-BPEL 2.0](https://docs.oasis-open.org/wsbpel/2.0/OS/wsbpel-v2.0-OS.html)
- [Workflow Management Coalition: XPDL](https://www.wfmc.org/standards/xpdl)
