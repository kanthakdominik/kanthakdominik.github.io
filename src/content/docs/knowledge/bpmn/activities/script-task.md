---
title: "Script task"
description: "How the script task runs a piece of logic inside the process engine, what it is suitable for, and where its limits lie compared with service tasks and business rules."
sidebar:
  order: 5
---

A script task, marked with a small scroll of paper, is work done by the process engine itself, by running a short script. Unlike a service task, which hands the work to an external system or to code outside the engine, a script task carries its logic inside the model. That makes it convenient and, used carelessly, a source of models that are hard to maintain.

## What the specification says

The specification defines the script task with two attributes: the script itself and its format, such as a MIME type that identifies the language. When the token reaches the task, the engine runs the script, and when the script finishes, the task completes. The script is part of the BPMN file. The specification does not prescribe any language; which languages are available depends entirely on the engine.

## What a script task is good for

A script task is good for small transformations of process data that belong to the process itself and are not worth a separate service. Typical examples are computing a deadline from a date in the data, combining several variables into one, setting a flag that a later gateway will read, or preparing the input of the next task in the shape it expects. Such logic is short, has no side effects outside the instance and does not need to be shared with anything else.

In these cases, a script task has real advantages. The logic is visible in the model, it runs without any additional deployment, and a reader can see that at this point the process does a calculation. In a descriptive diagram, a script task also tells the reader that the step is automatic and internal, as opposed to a service task, which involves another system.

## Where its limits lie

A script task becomes a problem when it grows. A script of hundreds of lines inside an XML file has no tests, no code review in the normal sense, no debugger and no reuse. It cannot be versioned separately from the process, and a fix to it means deploying a new version of the process. Scripts that call external systems are worse still: they mix integration logic into the model, and they bypass the retry and error handling that the engine provides for service tasks.

A useful rule is that a script task should be readable at a glance. If understanding it needs scrolling, or if it talks to anything outside the instance, it belongs in a service task with proper code behind it. If it encodes business rules, such as discount levels or approval limits, it belongs in a [business rule task](/knowledge/bpmn/activities/business-rule-task/), where the rules can be maintained by the people who own them.

## Scripts outside script tasks

Many engines allow scripts and expressions in other places too: in conditions on sequence flows, in input and output mappings, in listeners attached to activities. These are not script tasks and are not visible on the diagram, which makes them even easier to overuse. The same limits apply to them as to script tasks, with one more: logic that the reader cannot see in the diagram should be kept to what is strictly technical.

:::note[How engines handle it]
Camunda 7 runs script tasks through the Java scripting interface, with languages such as Groovy or JavaScript available when their engines are on the classpath, and can store the result in a variable. Camunda 8 offers two forms: a script task that evaluates a FEEL expression inside the engine and stores the result in a variable, and a script task implemented by a job worker, which in practice behaves like a service task.
:::

## Common mistakes

The first mistake is a long script that is really a piece of application code hidden in the model. The second is a script that calls external systems, bypassing the engine's error handling and retries. The third is business rules written as script conditions, where they cannot be found or changed by the business. The fourth is many small script tasks that only shuffle variables, which make the diagram longer without telling the reader anything about the business; such mappings are usually better placed in input and output mappings of the tasks that need them.

## Sources

- [OMG: BPMN 2.0.2 specification](https://www.omg.org/spec/BPMN/2.0.2/About-BPMN), the Script Task sub-clause
