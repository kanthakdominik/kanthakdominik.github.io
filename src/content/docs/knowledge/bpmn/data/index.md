---
title: "Data in BPMN: overview"
description: "What the BPMN standard says about data, what it deliberately leaves to process engines and other models, and how the data elements and artifacts of this chapter fit together."
sidebar:
  order: 0
  label: "Overview"
---

Every process works with information. An order has items and a delivery address, a loan application has an amount and an applicant, an insurance claim has photos and an estimate. BPMN is a language for describing the flow of work, not the structure of information, but it does have a family of elements for showing which information a process needs, produces and keeps. This chapter describes those elements, and also the artifacts: text annotations, groups and associations, which add information for the reader without affecting how the process runs.

## What BPMN says about data

The specification gives data a modest but clear place. It lets a model show that information exists, where it comes from, which activities read it and which write it, and whether it lives only for the duration of one process instance or longer. It also lets a model define formally what goes into a process or an activity and what comes out of it.

What BPMN does not do is describe the structure of the data. A data object called "Order" says that an order exists; it does not say which fields an order has, what types they are or how they relate to a customer or a product. The specification allows a data element to point to an external definition of its structure, typically an XML Schema type, but it does not define a data modelling language of its own. Data models belong in other notations, such as UML class diagrams, entity-relationship diagrams or database schemas, and the BPMN model only refers to them.

BPMN also does not prescribe how data moves at run time. It does not say whether data is copied or shared, how it is stored, how two activities working on the same data at the same time are coordinated, or how data is passed to an external system. These are questions for process engines, which each answer them in their own way. In practice, engines keep the data of a process instance in variables and map them to activities with their own mechanisms, and the BPMN data elements on the diagram are mostly documentation of that.

## The data elements

The data elements can be divided by how long the data lives and where it comes from.

A **data object** stands for information that exists within one process instance. It is created when the process needs it and disappears when the process ends. The order in an order-handling process, or the application in a loan process, are typical data objects. A data object can be marked as a collection, and it can carry a state, such as "draft" or "approved". It is described on the page about [data objects](/knowledge/bpmn/data/data-objects/).

A **data input** and a **data output** describe what a process or an activity needs from outside and what it hands back. They are the interface of a process: the input a caller must provide and the result it receives. They are described on the page about [data inputs and outputs](/knowledge/bpmn/data/data-io/).

A **data store** stands for information that exists independently of the process and outlives every instance: a customer database, a document archive, an ERP system. Many instances read from it and write to it. It is described on the page about [data stores](/knowledge/bpmn/data/data-stores/).

**Data associations** connect these elements to the activities and events that use them, and show the direction in which information flows. **Properties** are variables that belong to a process or an activity but are not shown on the diagram. **Messages** carry data between participants. These three are described together on the page about [data associations and properties](/knowledge/bpmn/data/data-associations/).

## Artifacts

Artifacts are a separate family. A **text annotation** adds a comment for the reader. A **group** visually gathers elements that belong together, even across lanes. An **association** attaches an annotation to the element it comments on. None of them affects the flow of the process; they exist to make a diagram easier to understand. They are described on the page about [artifacts](/knowledge/bpmn/data/artifacts/).

## How much data to show

Data elements make a diagram richer and also busier. Every data object adds a shape and at least one dotted line, and a process with ten activities that each read and write three pieces of data quickly becomes unreadable. A good rule is to show data where it helps the reader understand the process: where a document is created, where its state changes in a way that matters, where a decision depends on it, and where information leaves the process for good. Data that every activity uses, such as the order in an order-handling process, does not need to be connected to every activity; it is often enough to show it once, or to say in a text annotation that all activities work on it.

Diagrams meant for execution are a slightly different case. There the data is defined in the engine's own terms, as variables and mappings, and drawing every variable as a data object duplicates information that is already in the model. Many teams draw data objects only for the documents and records that matter to business readers, and leave the technical data to the engine configuration.

## Sources

- [OMG: BPMN 2.0.2 specification](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), the Items and Data sub-clause and the Artifacts sub-clause
