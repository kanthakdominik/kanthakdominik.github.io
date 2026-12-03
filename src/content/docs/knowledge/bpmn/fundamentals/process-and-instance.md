---
title: "Process, definition and instance"
description: "What a process is in BPMN terms, how a process definition differs from its instances, and how an instance is created, lives and ends."
sidebar:
  order: 1
---

Before we talk about events, tasks and gateways, it is worth being precise about what a process actually is. In everyday language the word "process" means many things at once: a way of working in a company, a specific case that is currently in progress, sometimes even a whole department. BPMN uses it in a much narrower and more precise sense, and the distinction between a process definition and a process instance is one of the most important concepts to master before you start modelling.

## A process as a description of how work flows

In BPMN, a process is a description of how the work of one participant flows: which activities are performed, in what order, which decisions affect what happens next and which events the process reacts to. A process has a beginning, one or more start events, an end, one or more end events, and between them a graph of activities, gateways and intermediate events connected by sequence flows.

The words "one participant" matter a great deal here. A process in BPMN always belongs to someone who is in control of it: a company, a department, a system or a person. If an online shop, a customer and a courier company all take part in fulfilling an order, then from BPMN's point of view there are three different processes, one per participant, which communicate with each other through messages. The shop's process cannot directly control what the courier does. It can only send it an order and wait for a reply. The whole idea of [collaboration diagrams](/knowledge/bpmn/introduction/diagram-types/), where each participant has its own pool, rests on this distinction.

A process does not have to be large. It may cover the whole handling of an order from placement to delivery, but it may just as well describe only how one department checks documents. The modeller sets the boundaries of a process according to what makes business sense: a process should start from a clear trigger, end with a clear result, and have one owner who is responsible for how it runs.

## Definition and instance

The process diagram you draw in a modeler is a **process definition**. It is a template that says how work should flow in every case. There is one definition: a company's supplier invoice process has one diagram, even if the company receives a thousand invoices a month.

Each invoice that arrives, on the other hand, starts a separate **process instance**. An instance is one concrete execution of the definition: the handling of invoice number 123 from supplier X for amount Y. Each instance has its own state, meaning where in the process it currently is, its own data and its own history. One invoice may be waiting for the manager's approval, a second may be being paid right now, and a third may have been rejected a week ago. All three are instances of the same definition, but each is somewhere else.

A good analogy is the relationship between a class and an object in object-oriented programming, or between a form and the filled-in copies of that form. The definition states the rules. The instance is a concrete case that proceeds according to those rules.

This distinction has very practical consequences. When someone says "the process is stuck", they usually mean one instance, not the definition. When someone says "we changed the process", they mean the definition, and the question immediately arises of what happens to instances already running on the old version. When an analyst measures how long a process takes, they average over many instances. Good modelling means remembering, for every element of the diagram, that it will be executed many times, for many different cases, often in parallel.

## How an instance is created

A process instance is created when one of the process's start events occurs. The type of the start event says what the trigger is. An event with an envelope icon means the instance is created when a message is received, for example an order from a customer. An event with a clock icon means the instance is created at a certain time or periodically, for example every Monday at eight in the morning. An event with no icon, the none start event, means the specification does not define the trigger: in practice the instance is started manually by someone or by another system that calls the engine.

A process can have several start events, for example one for an order placed in the online shop and one for an order placed by phone. Each of them, when it occurs, creates a new, independent instance. So this is not a way for one instance to wait for several things at once, but a way to start the same process in several different ways. Other constructs are used for waiting for several events within one instance, and I cover them in the chapters on events and gateways.

It is also worth knowing that a message can arrive not only at a start event but also at an instance that is already running, for example when a customer sends a missing document for their case. Then the question is which of the many running instances the message belongs to. The mechanism that settles this is called correlation, and it is covered in detail in the chapter on the message event.

## How an instance lives

From creation to completion, an instance moves through the elements of the process. The most convenient way to describe this movement is with a token, an imaginary marker that shows where in the process execution currently is. The start event creates a token, each activity takes it, does its work and passes it on, and gateways decide which way the token goes or whether it should split into several tokens. I cover this in detail on the page about [tokens](/knowledge/bpmn/fundamentals/tokens/).

What matters is that an instance spends most of its time waiting for something. It waits for a person to complete a task, for a reply from a partner, for a deadline to pass. Things rarely happen in it continuously. An instance of a loan application process may last three weeks, of which the actual work takes a few hours in total. The process model should reflect this: places where the instance waits are just as important as places where work is done, because that is usually where time is lost, and where you have to plan what happens if the wait goes on too long.

## How an instance ends

An instance ends when there is nothing left to do in it, that is, when every path that execution took has reached an end event. If the process split into two parallel paths at some point and one of them has reached its end, the instance carries on until the other one finishes. An end event therefore ends only the path that reached it, not the whole process.

The exception is the terminate end event, drawn as a thick circle with a filled disc inside. When execution reaches it, the whole instance ends immediately, and all other work still running in it is cancelled. It is used deliberately, in situations where continuing the other paths makes no sense.

An instance can also end in a way the model does not foresee, for example when an administrator cancels it or when an error occurs that nothing in the process handles. The specification describes such situations in its clauses on the lifecycle of activities and processes, and engines have their own mechanisms for them: they record the error state and allow manual repair and retry.

:::note[How engines handle it]
Process engines version their definitions. After a new version of a diagram is deployed, new instances start on it, while instances started earlier usually finish on the version they started with. Moving running instances to the new version is a separate operation, called instance migration, and requires checking that every place where an instance might currently be waiting has a counterpart in the new model.
:::

## What this means for the modeller

A few practical rules follow from the distinction between definition and instance. Element names should describe the work for one case, not for all cases at once, which is why we write "Check invoice" rather than "Invoice checking". The start event should state unambiguously what creates a new case. Every path should lead to some end, because an instance with nowhere to go will never finish. And every place where the process waits is worth considering from the point of view of a single case: what will happen to this one invoice if nobody approves it for a month?

## Sources

- [OMG: BPMN 2.0.2 specification](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), the clauses on Process and on Execution Semantics, including process instantiation and termination
