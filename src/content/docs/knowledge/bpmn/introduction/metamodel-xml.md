---
title: "Metamodel and XML format"
description: "How a .bpmn file is built: definitions, process, collaboration, the BPMN DI graphical layer and vendor extensions."
sidebar:
  order: 5
---

The BPMN diagram you see on screen is only one side of a model. Underneath is an XML file that describes the same process in a form tools and engines understand. Since version 2.0 the structure of this file is part of the standard, which is why the same file can be opened in different modelers and deployed to different engines. This page explains how such a file is built and shows why it pays to be able to read it, even if you normally work only with the diagram.

## Metamodel: what it actually means

A metamodel is a description of what a model consists of. For BPMN, the metamodel says for example that there is a "process" class, that a process contains flow elements, that one kind of flow element is a task, that a task has a name and can have incoming and outgoing flows, and that a service task additionally refers to the operation it invokes. The specification defines these classes and relationships formally, in MOF, the language the OMG uses for this, and provides an XML Schema (XSD) derived from it that says how to store such a model in a file.

Thanks to the metamodel, every element of a diagram has a precise definition that does not depend on how it is drawn. Two tools may render a task a little differently, but both know it is a `userTask` with specific attributes. That is what sets BPMN 2.0 apart from the 1.x versions, whose specifications mainly described what the symbols looked like.

## Two layers: semantics and graphics

The most important thing to understand about a `.bpmn` file is that it is split into two independent layers. The first, the **semantic layer**, describes what the process does: which elements it contains, how they are connected, which types and attributes they have. The second, the **graphical layer**, defined in the part of the specification called BPMN Diagram Interchange (BPMN DI), describes how the model looks: where each shape is, how big it is and where the lines run.

The layers are linked only by identifiers. Every shape in the graphical layer points to the semantic element it represents. This split has important consequences. A process engine needs only the semantic layer and usually ignores the graphical one. A file without the graphical layer is a valid model, but it cannot be drawn without automatic layout. And one semantic model can have several diagrams, for example a separate view for each sub-process.

## The file structure step by step

Below is a shortened file for a very simple process: a start event, one user task and an end event. I have left out declarations that do not matter for understanding the structure.

```xml
<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL"
                  xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI"
                  xmlns:dc="http://www.omg.org/spec/DD/20100524/DC"
                  xmlns:di="http://www.omg.org/spec/DD/20100524/DI"
                  id="Definitions_1"
                  targetNamespace="https://example.com/processes">

  <bpmn:process id="InvoiceCheck" name="Invoice check" isExecutable="true">
    <bpmn:startEvent id="InvoiceReceived" name="Invoice received">
      <bpmn:outgoing>Flow_1</bpmn:outgoing>
    </bpmn:startEvent>
    <bpmn:userTask id="CheckInvoice" name="Check invoice">
      <bpmn:incoming>Flow_1</bpmn:incoming>
      <bpmn:outgoing>Flow_2</bpmn:outgoing>
    </bpmn:userTask>
    <bpmn:endEvent id="InvoiceChecked" name="Invoice checked">
      <bpmn:incoming>Flow_2</bpmn:incoming>
    </bpmn:endEvent>
    <bpmn:sequenceFlow id="Flow_1" sourceRef="InvoiceReceived" targetRef="CheckInvoice" />
    <bpmn:sequenceFlow id="Flow_2" sourceRef="CheckInvoice" targetRef="InvoiceChecked" />
  </bpmn:process>

  <bpmndi:BPMNDiagram id="Diagram_1">
    <bpmndi:BPMNPlane id="Plane_1" bpmnElement="InvoiceCheck">
      <bpmndi:BPMNShape id="InvoiceReceived_di" bpmnElement="InvoiceReceived">
        <dc:Bounds x="152" y="102" width="36" height="36" />
      </bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="CheckInvoice_di" bpmnElement="CheckInvoice">
        <dc:Bounds x="240" y="80" width="100" height="80" />
      </bpmndi:BPMNShape>
      <bpmndi:BPMNShape id="InvoiceChecked_di" bpmnElement="InvoiceChecked">
        <dc:Bounds x="392" y="102" width="36" height="36" />
      </bpmndi:BPMNShape>
      <bpmndi:BPMNEdge id="Flow_1_di" bpmnElement="Flow_1">
        <di:waypoint x="188" y="120" />
        <di:waypoint x="240" y="120" />
      </bpmndi:BPMNEdge>
      <bpmndi:BPMNEdge id="Flow_2_di" bpmnElement="Flow_2">
        <di:waypoint x="340" y="120" />
        <di:waypoint x="392" y="120" />
      </bpmndi:BPMNEdge>
    </bpmndi:BPMNPlane>
  </bpmndi:BPMNDiagram>
</bpmn:definitions>
```

The root of the file is always the **`definitions`** element. It declares the namespaces the file uses and the `targetNamespace`, the namespace the definitions in this file belong to. The namespace `http://www.omg.org/spec/BPMN/20100524/MODEL` is shared by all 2.0.x versions: releases 2.0.1 and 2.0.2 kept the same namespace. The `definitions` element is a container and can hold many top-level elements: processes, collaborations, definitions of messages, signals and errors, and diagrams.

The **`process`** element holds the semantic layer of a process. Its children are the flow elements (events, activities and gateways) and the sequence flows that connect them. Note that a sequence flow is a separate element with `sourceRef` and `targetRef` attributes, and the `incoming` and `outgoing` elements inside events and tasks only repeat that information from the other side. The `isExecutable` attribute says whether the process is meant to be executed. Engines usually skip processes with this attribute set to `false` when deploying.

The **`BPMNDiagram`** element opens the graphical layer. It contains exactly one plane, `BPMNPlane`, which points to the top-level element shown on the diagram: a process or a collaboration. On the plane there are shapes, `BPMNShape`, each with a `Bounds` rectangle giving its position and size, and edges, `BPMNEdge`, each with a list of `waypoint` points the line passes through. The `bpmnElement` attribute links every shape and every edge to a semantic element.

## Collaboration, pools and lanes in XML

When a model contains several pools, a **`collaboration`** element appears. Each pool is stored in it as a `participant`, which points to its process with the `processRef` attribute. A black-box pool simply has no `processRef`. Message flows, `messageFlow`, are children of the collaboration rather than of the processes, because they connect elements of different processes. The diagram plane then points to the collaboration, not to a single process.

A detail that often surprises people is that a pool and a process are two different things. A pool is a graphical element representing a participant in a collaboration, and a process is a definition of how work flows. In theory one process can appear in different collaborations as the process of different participants. Lanes, `lane`, on the other hand are stored inside the process, in a `laneSet` element, and each lane holds a list of `flowNodeRef` references to the elements that belong to it. So a lane is not a container in which elements physically sit; it is a label attached to elements.

## Reusable definitions

Some things are defined at the `definitions` level and only referenced from the process. This applies for example to messages (`message`), signals (`signal`), errors (`error`) and escalations (`escalation`). A message event in a process then contains a `messageEventDefinition` with a `messageRef` attribute pointing to the message definition. That way the same message can be sent in one place and received in another, and tools know it is the same thing.

## Vendor extensions

The specification anticipates that tools and engines will need information the standard does not define. For that there is the **`extensionElements`** element, which can appear inside almost any element, as well as the ability to add attributes from your own namespaces. Engines use this heavily: assigning a task to a particular group of users, naming a Java class or a job type for a worker, mapping variables, configuring retries and many other settings are all stored as extensions.

:::note[How engines handle it]
In files prepared for Camunda 7 the extensions use the `camunda:` namespace prefix, and for Camunda 8 the `zeebe:` prefix. Flowable uses `flowable:`. These extensions are not portable, so moving an executable model between engines always requires reviewing and rewriting the configuration, even if the diagram itself stays the same.
:::

Extensions have one good property: a tool that does not understand them should skip them and keep them. A model with one engine's extensions can therefore usually be opened and viewed in any standard-conformant modeler.

## Why it pays to read the XML

Most of the time you work with the diagram in a modeler and do not need to look into the file. But there are situations where knowing its structure is very useful. Reviewing changes in version control is the most common: the difference between two versions of a process is a difference in XML, and being able to tell a semantic change from a shape moved by a few pixels saves a lot of time. The second is troubleshooting: when an engine rejects a model or behaves unexpectedly, the answer is almost always in attributes you cannot see on the diagram. The third is processing models automatically, for example generating documentation, checking naming rules or migrating models between engines.

## Sources

- [OMG: BPMN 2.0.2 specification](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), in particular the clauses on model structure, model interchange and BPMN Diagram Interchange, and the accompanying XSD files
- [bpmn.io: the bpmn-moddle library](https://github.com/bpmn-io/bpmn-moddle), which reads and writes `.bpmn` files according to the metamodel
