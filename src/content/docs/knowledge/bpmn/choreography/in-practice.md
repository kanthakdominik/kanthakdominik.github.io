---
title: "Choreographies in practice"
description: "Why modelling tools and process engines hardly support choreographies and conversations, what practitioners use instead, and when it is still worth drawing them."
sidebar:
  order: 4
---

Choreographies and conversations have been part of BPMN since version 2.0, and they solve a real problem: describing how independent parties work together without describing their insides. Yet in most projects they never appear. This page explains why, what is used in their place, and in which situations they are still the best tool.

## Why tools rarely support them

Most BPMN tools are built around process and collaboration diagrams, because that is what most users need and what engines execute. Choreographies require a different set of shapes, participant bands, shaded envelopes, multi-band sub-choreographies, and a different set of validation rules, such as the sequencing rule and the gateway constraints described on the pages about [choreographies](/knowledge/bpmn/choreography/choreography-diagrams/) and [sub-choreographies](/knowledge/bpmn/choreography/sub-choreography/). For a tool vendor, this is a large investment for a small group of users.

The bpmn-js library, which this site uses to display diagrams and on which Camunda Modeler is based, does not render choreography or conversation elements. This is why the figures in this chapter are static drawings rather than interactive diagrams. There are specialised tools: chor-js, an open-source choreography modeller built on top of bpmn-js by a university research group, can create and display choreography diagrams in the browser. Some commercial modelling suites also support choreographies to varying degrees. Before relying on any tool, it is worth checking whether it can exchange choreographies with others through the standard XML format, since support for these parts of the standard is uneven.

## Why engines do not execute them

A process engine executes a process for one participant: it is the conductor of an orchestration. A choreography has, by definition, no conductor, so there is nothing for an engine to execute. What can be done is to use the choreography as a specification and derive from it the processes of the individual participants, or to monitor whether the messages actually exchanged follow the agreed choreography. Both are research topics with working prototypes, including approaches that check choreographies against blockchain-based records, but neither is a standard feature of commercial engines.

In practice, this means that a choreography is a document, not a program. Its value lies in the agreement it records and in the checks it allows before anything is built.

## What is used instead

When a team needs to describe an exchange between parties, it most often draws a **collaboration diagram** with one pool per party and message flows between them. If the internal processes are not relevant, the other parties are drawn as empty pools, black boxes, and only the own process is shown in detail. This covers much of what a choreography would say, and every BPMN tool supports it. Its weakness is that the order of the exchange is only implicit, spread across several processes, and if all the pools are black boxes, the order is not shown at all. The pages about [message flow](/knowledge/bpmn/collaboration/message-flow/) and [collaboration diagrams in practice](/knowledge/bpmn/collaboration/collaboration-diagrams/) describe this approach.

Outside BPMN, exchanges between systems are often described with **UML sequence diagrams**, which show messages between participants in the order they occur and are well known to developers. For technical interfaces, contract-oriented formats are used: OpenAPI for synchronous APIs and AsyncAPI for event-driven ones. They describe the individual messages precisely, but say little about the order of a multi-step exchange, which is exactly the part a choreography covers.

## When it is worth drawing a choreography

Despite the weak tool support, a choreography is sometimes the best way to reach an agreement. It is worth drawing when several independent organisations must agree on a multi-step exchange and none of them should impose its internal process on the others; when the order of the exchange and the decisions within it are the subject of the discussion, not the processing on either side; and when the exchange must be checked for gaps before implementation, because the sequencing rule exposes missing notifications that are easy to overlook in separate processes.

A conversation diagram is worth drawing even more often, because it is simple enough to be sketched by hand on a whiteboard and still useful. At the start of any project that connects many parties, a page showing who communicates with whom about what saves many meetings.

If the tool at hand cannot draw choreographies, the ideas still apply. A collaboration diagram can be checked with the same questions: does each party learn everything it needs before it acts, does each decision rest on data its owner has, and does every party know which alternative was taken? These questions are the real contribution of choreographies, and they can be asked about any model of an exchange.

:::note[How engines handle it]
Neither Camunda 7 nor Camunda 8 executes choreographies or conversation diagrams, and Camunda Modeler does not provide shapes for them. In Camunda projects, exchanges with partners are modelled as collaboration diagrams with an executable pool for the own process and empty pools for the partners, and messages are correlated through message names and correlation keys.
:::

## Sources

- [OMG: BPMN 2.0.2 specification](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), the Choreography and Collaboration clauses and the conformance clause, which treats choreography modelling as a separate conformance type
- [chor-js](https://github.com/bptlab/chor-js), a choreography modeller built on bpmn-js
- [bpmn-js](https://github.com/bpmn-io/bpmn-js), the rendering and modelling library used on this site
