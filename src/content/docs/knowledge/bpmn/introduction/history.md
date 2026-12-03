---
title: "History of BPMN"
description: "How BPMN started at BPMI.org, moved to the OMG and matured in version 2.0, which is also the ISO/IEC 19510 standard today."
sidebar:
  order: 1
---

BPMN is more than twenty years old. Over that time it changed from a graphical notation meant simply to make process drawings consistent into a full standard with a metamodel, a file interchange format and a description of how a process should execute. You do not need this history to draw a correct diagram, but it helps a great deal in understanding why some elements look the way they do, and why older material, tools and discussions use terms that changed meaning or disappeared in version 2.0.

## The starting point: every tool had its own symbols

Around the turn of the century the market for process modelling and automation tools was very fragmented. Every vendor had its own set of symbols, its own meaning for those symbols and its own file format. An analyst who had learned to model in one tool had to start over after changing jobs, and a model drawn in one product was useless in another. There was a second, more serious problem as well: the gap between what the business drew and what developers built. A diagram from a workshop with the business was usually a loose picture, and the system that implemented the process was built separately, following its own logic, so after a few months the two had little in common.

At the same time, languages for executing processes were being developed, such as BPML from the Business Process Management Initiative (BPMI.org) and BPEL4WS, which later became an OASIS standard under the name WS-BPEL. These were XML-based languages for machines, not for people. What was missing was a notation that a business person could understand and that was still precise enough to be translated into such an executable language.

## BPMN 1.0 at BPMI.org (2004)

The answer was the work of a working group at BPMI.org, a consortium of tool vendors and consulting firms. The group was chaired by Stephen A. White of IBM. In May 2004 BPMI.org announced the release of the Business Process Modeling Notation, version 1.0. The press release said that at least twenty companies, including more than a dozen modelling tool vendors, had committed to supporting the new notation.

The goals of this first version were quite clear. The notation was to be understandable to everyone involved in a process: the analyst who designs it, the developer who implements it and the manager who oversees it. It was to replace the vendors' individual symbol sets with one shared vocabulary. And it was to provide a bridge to execution, which is why the specification described a mapping from BPMN diagrams to BPEL4WS. That mapping was presented at the time as one of the notation's key strengths, although in practice it proved difficult, because the graph-like nature of BPMN diagrams does not translate easily into the block structure of BPEL.

It is worth remembering that in version 1.x BPMN was above all a graphical notation. The specification described what the elements look like and what they mean, but it did not define a file format in which a diagram could be saved and moved to another tool. Models were usually exchanged in XPDL, a format from the Workflow Management Coalition that was later extended to hold BPMN diagrams.

## The move to the OMG and versions 1.1 and 1.2

BPMI.org was not a formal standards body, so from the start the plan was for BPMN to end up in the care of one. In 2005 BPMI.org's activities were combined with the Object Management Group, the organisation known among other things for UML. Documents from that time stress that this was not a merger of two companies but a combination of both organisations' activities: BPMI's specifications passed to the OMG, and the OMG began the formal process of adopting BPMN as its own standard.

The formal OMG version 1.0 was published in 2007. The following releases, 1.1 in January 2008 and 1.2 in January 2009, still carried the name Business Process Modeling Notation. These were clean-up releases: they resolved ambiguities, aligned definitions and fixed errors reported by tool vendors, but they did not change the basic character of the notation. BPMN was still primarily a way of drawing, and every engine that claimed to execute BPMN was in practice executing its own interpretation of the diagram.

## BPMN 2.0: the notation becomes a model (2010–2011)

The real breakthrough came with version 2.0. Work on it took several years, and the largest companies in the process management software industry took part at the OMG. Beta 2 appeared in September 2010, and the formal specification was published in December 2010 as document formal/11-01-03, which is why many sources give January 2011 as the release date of BPMN 2.0.

The change of name says a lot about what happened. Business Process Modeling Notation became Business Process Model and Notation. The acronym stayed the same, but the word "model" was added for a reason. Version 2.0 defined a formal metamodel: a precise description of the classes a process model consists of, their attributes and how they relate to each other. On that basis came a standard XML serialisation and a separate part, BPMN Diagram Interchange, which describes the graphical layout: where each shape sits and where each line runs. For the first time a model drawn in one tool could be opened in another without intermediate formats.

The second big change was the description of execution semantics. The 2.0 specification says not only what an element means to a reader but also how it must behave when the process runs in an engine: when an activity starts and completes, how gateways split and join tokens, how events interrupt work and how compensation works. This is what made it possible to build engines that execute BPMN diagrams directly, without translating them into BPEL or another language. Camunda, Flowable, Activiti and many other products grew out of this.

Version 2.0 also extended the notation itself. It added non-interrupting events, event sub-processes, the escalation event, data stores, explicit data inputs and outputs, and new kinds of diagrams: choreographies and conversations, which describe the collaboration of several participants from a different angle than the classic process diagram. The specification also defined conformance classes, so that a tool vendor can state precisely which part of the standard it supports. I cover these separately on the page about [modelling levels and conformance classes](/knowledge/bpmn/introduction/modelling-levels/).

## Versions 2.0.1, 2.0.2 and ISO/IEC 19510

After 2.0 the standard settled down for a long time. In September 2013 the OMG published version 2.0.1, and in December of the same year version 2.0.2, formally adopted in January 2014. Both were revision releases: they tidied the text and removed small inconsistencies, but they did not change the notation or the semantics in any way a modeller would notice.

In July 2013 the International Organization for Standardization published ISO/IEC 19510:2013, whose content is identical to BPMN 2.0.1. For many organisations, especially in the public sector, this is an important detail, because procurement rules and regulations can refer to an ISO standard more easily than to a consortium specification. According to the ISO website, the standard was last reviewed and confirmed in 2022, so it remains current.

The current OMG specification is BPMN 2.0.2. The OMG has not released a newer version in more than ten years, and its list of business modelling standards still shows BPMN as 2.0.2. Development has largely moved to the tools and engines, which add their own extensions through the extension mechanism the standard itself provides, and to neighbouring standards, above all DMN, which is revised regularly.

## What this means in practice

Three practical conclusions follow from this history. First, if you come across material that talks about "Business Process Modeling Notation", a mapping to BPEL or storage in XPDL, it most likely refers to version 1.x and should be read with that in mind. Second, when people say "BPMN" today they mean BPMN 2.0, or more precisely 2.0.2, and that is the version this whole knowledge base describes. Third, the specification itself has not changed for years, so knowledge of the standard is durable, and the differences you meet in practice come from which elements a given tool supports and which extensions it adds, not from the standard evolving.

## Timeline

| Year | Event |
| --- | --- |
| 2004 | BPMI.org releases BPMN 1.0 (May). |
| 2005 | BPMI.org's activities are combined with the OMG. |
| 2007 | The OMG publishes the formal BPMN 1.0. |
| 2008 | BPMN 1.1 (January). |
| 2009 | BPMN 1.2 (January), the last version named Business Process Modeling Notation. |
| 2010 | BPMN 2.0 beta 2 (September) and the formal 2.0 specification (December, document formal/11-01-03). |
| 2013 | ISO/IEC 19510:2013 (July, identical to 2.0.1), BPMN 2.0.1 (September) and 2.0.2 (December). |
| 2014 | Formal adoption of BPMN 2.0.2 (January), still the current version. |

## Sources

- [OMG: BPMN 2.0.2 specification page with version history](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN)
- [OMG: BPMN 2.0](https://www.omg.org/spec/BPMN/2.0), [BPMN 2.0.1](https://www.omg.org/spec/BPMN/2.0.1), [BPMN 1.2](https://www.omg.org/spec/BPMN/1.2), [BPMN 1.1](https://www.omg.org/spec/BPMN/1.1), [BPMN 1.0](https://www.omg.org/spec/BPMN/1.0/About-BPMN)
- [BPMI.org: press release announcing BPMN 1.0 (May 2004)](https://www.omg.org/bpmn/Documents/Press_Release_5-4-04.htm)
- [BPMI and OMG: FAQ on combining the organisations](https://www.omg.org/BPMI-OMG-Merger-FAQs.pdf)
- [ADTmag: interview with Stephen White on the goals of BPMN (May 2004)](https://adtmag.com/Articles/2004/05/11/QA-Stephen-White-IBM-BPMN-spec-aims-to-help-join-business-and-IT.aspx)
- [ISO/IEC 19510:2013](https://www.iso.org/standard/62652.html)
- [OMG: list of business modelling standards](https://www.omg.org/spec/category/business-modeling/)
