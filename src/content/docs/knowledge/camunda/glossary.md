---
title: "Glossary"
description: "Camunda terms from both versions, with their Polish equivalents, a short explanation and a link to the chapter that covers each one."
sidebar:
  order: 21
---

The glossary collects the terms used across the Camunda section, grouped by where they belong: the Camunda 8 platform, the way Camunda 8 executes processes, Camunda 7, and decisions. The last group lists the terms that exist in both versions but mean something different, which is where most misunderstandings in mixed teams start. BPMN terms themselves are in the [BPMN glossary](/knowledge/bpmn/glossary/).

## Camunda 8 platform

| Term | Polish term | Meaning |
| --- | --- | --- |
| Orchestration Cluster | Orchestration Cluster | The core of Camunda 8: Zeebe, Operate, Tasklist, Admin and the REST API, delivered as one application since 8.8. See [architecture](/knowledge/camunda/camunda-8/architecture/). |
| Zeebe | Zeebe | The process engine of Camunda 8, a distributed engine that keeps its state in a replicated log instead of a relational database. |
| broker | broker | A Zeebe node that stores partitions and executes processes. |
| gateway | gateway | The entry point of a cluster that receives client requests and forwards them to the right broker. Not to be confused with a BPMN gateway. |
| partition | partycja | A slice of the engine state; process instances are spread over partitions, which is how Zeebe scales. |
| replication factor | współczynnik replikacji | The number of copies of each partition kept on different brokers. |
| exporter | eksporter | A component that copies engine records to secondary storage for the web applications and search. |
| secondary storage | secondary storage | The database read by Operate, Tasklist and search queries: Elasticsearch, OpenSearch or, since 8.9, a relational database. |
| Operate | Operate | The web application for monitoring process instances and resolving incidents. See [Operate](/knowledge/camunda/camunda-8/operate/). |
| Tasklist | Tasklist | The web application where people work on user tasks. See [human tasks](/knowledge/camunda/camunda-8/human-tasks/). |
| Optimize | Optimize | Reporting and process analytics on top of engine data. See [Optimize](/knowledge/camunda/camunda-8/optimize/). |
| Admin | Admin | Users, groups, roles, tenants and authorisations inside the Orchestration Cluster. See [security](/knowledge/camunda/camunda-8/security/). |
| Management Identity | Management Identity | Identity management for the components outside the cluster, such as Optimize and Hub. |
| Hub | Hub | Since 8.10, the web application for modelling, collaboration and cluster management, replacing Web Modeler and Console. See [Hub and Modeler](/knowledge/camunda/camunda-8/hub-and-modeler/). |
| Desktop Modeler | Desktop Modeler | The desktop application for modelling BPMN, DMN and forms. |
| connector | konektor | A reusable integration configured in the model instead of programmed: outbound connectors call systems, inbound connectors start or continue processes. See [integrations](/knowledge/camunda/camunda-8/integrations/). |
| element template | szablon elementu | A JSON description that turns a generic task into a configured, form-based element in the modeler; connectors are built on it. |
| Self-Managed | Self-Managed | Running Camunda 8 on your own infrastructure, usually Kubernetes with the Helm chart. See [deployment](/knowledge/camunda/camunda-8/deployment/). |
| SaaS | SaaS | Camunda 8 operated by Camunda as a cloud service. |
| tenant | tenant | A logical separation of processes and data for different clients or units within one cluster. |

## How Camunda 8 executes work

| Term | Polish term | Meaning |
| --- | --- | --- |
| job | job | A unit of work that the engine creates when a token reaches a service task or similar element, waiting to be picked up by a worker. |
| job worker | job worker | Code in your application that activates jobs of one type, does the work and completes them. See [development](/knowledge/camunda/camunda-8/development/). |
| job type | typ joba | The name that connects a task in the model with the worker that handles it. |
| job streaming | job streaming | Pushing jobs to workers as soon as they are created instead of waiting for them to poll. |
| retries and backoff | ponowienia i backoff | How many times a failed job is tried again and how long the engine waits in between. See [reliability](/knowledge/camunda/camunda-8/reliability/). |
| incident | incydent | A stopped point in a process instance that needs a human: a job with no retries left, a failed expression, an unhandled error. |
| BPMN error | błąd BPMN | A business outcome thrown by a worker and caught by an error boundary event in the model. |
| input and output mapping | mapowanie wejść i wyjść | FEEL expressions that shape the variables a task sees and the variables it returns. See [FEEL](/knowledge/camunda/feel/). |
| execution listener | execution listener | A job created at the start or end of an element, handled by a worker, for work that should not appear as a task in the diagram. |
| task listener | task listener | A job created at points in the life of a user task, such as assignment or completion. |
| CamundaClient | CamundaClient | The Java client of Camunda 8, which replaced ZeebeClient; the Spring Boot starter builds on it. |
| Orchestration Cluster REST API | Orchestration Cluster REST API | The single REST API for processes, tasks, decisions, variables and searches, version 2. |
| Camunda Process Test (CPT) | Camunda Process Test (CPT) | The testing library for process tests against a real engine, replacing Zeebe Process Test. See [testing](/knowledge/camunda/camunda-8/testing/). |
| AI agent | agent AI | A process element, usually an ad-hoc sub-process with an AI agent connector, in which a language model chooses which tools to call. See [AI agents](/knowledge/camunda/camunda-8/ai-agents/). |

## Camunda 7

| Term | Polish term | Meaning |
| --- | --- | --- |
| process engine | silnik procesów | The Camunda 7 engine, a Java library that keeps its state in a relational database. See [architecture](/knowledge/camunda/camunda-7/architecture/). |
| embedded and shared engine | silnik osadzony i współdzielony | An engine inside the application, or one engine on an application server used by several applications. |
| engine services | serwisy silnika | The Java API: `RuntimeService`, `TaskService`, `RepositoryService`, `HistoryService` and others. |
| JavaDelegate | JavaDelegate | A Java class called by the engine when a token reaches a service task, inside the engine transaction. See [Java](/knowledge/camunda/camunda-7/java/). |
| external task | external task | A task that the engine does not execute itself; an external worker fetches and completes it, which is the closest equivalent of a Camunda 8 job. |
| wait state | stan oczekiwania | A point where the engine commits its transaction and stops, such as a user task, a message event or an asynchronous continuation. See [transactions](/knowledge/camunda/camunda-7/transactions/). |
| asynchronous continuation | kontynuacja asynchroniczna | `asyncBefore` or `asyncAfter` on an element, which adds a transaction boundary and hands the rest of the work to the job executor. |
| job executor | job executor | The thread pool that runs timers and asynchronous continuations in Camunda 7. |
| JUEL | JUEL | The expression language of Camunda 7 BPMN, able to call Java beans: `${...}`. |
| Cockpit | Cockpit | The Camunda 7 web application for monitoring and repairing process instances. See [operations](/knowledge/camunda/camunda-7/operations/). |
| history level | poziom historii | How much the engine writes to its history tables: none, activity, audit or full. |
| history time to live | czas życia historii | How long completed instances are kept before history cleanup removes them. |
| Camunda 7 Run | Camunda 7 Run | A pre-packaged distribution of the engine with the web applications and the REST API. |
| Community Edition and Enterprise Edition | Community Edition i Enterprise Edition | The open-source and the commercial edition of Camunda 7; the Community Edition ended with 7.24. See [after end of life](/knowledge/camunda/camunda-7/after-eol/). |

## Decisions

| Term | Polish term | Meaning |
| --- | --- | --- |
| decision table | tabela decyzyjna | Rules written as rows of input conditions and outputs. See [DMN](/knowledge/camunda/dmn/). |
| hit policy | polityka trafień | The rule that says how many rows may match and how their outputs are combined. |
| decision requirements diagram (DRD) | diagram wymagań decyzyjnych (DRD) | A diagram of decisions and the dependencies between them. |
| literal expression | wyrażenie literalne | A decision written as one FEEL expression instead of a table. |
| unary test | test jednoargumentowy | A short condition in an input cell of a decision table, such as `>= 1000`. See [FEEL](/knowledge/camunda/feel/). |
| business rule task | zadanie reguł biznesowych | The BPMN task that calls a decision. |

## Same word, different meaning

| Term | In Camunda 7 | In Camunda 8 |
| --- | --- | --- |
| job | An internal unit of asynchronous work of the job executor, such as a timer or an asynchronous continuation | The unit of work handed to a job worker for a service task or similar element |
| process definition key | The id from the BPMN file, such as `invoice` | A unique numeric key of one deployed version; the BPMN id is called process definition id |
| process definition id | A versioned database id, such as `invoice:3:abc` | The id from the BPMN file |
| Tasklist | A web application with embedded and generated forms | A web application with Camunda Forms, built on the REST API |
| Admin | The web application for users, groups and authorisations | The identity and authorisation part of the Orchestration Cluster |
| incident | A failed job or external task with no retries left | Any stopped point that needs a human, including failed expressions and unhandled errors |
| modeler | Camunda Modeler, a desktop application | Desktop Modeler, or modelling in Hub |
