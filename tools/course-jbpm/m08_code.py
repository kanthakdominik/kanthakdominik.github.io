import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


TICK_XML = """
<bpmn2:startEvent id="start" name="every 3 s">
  <bpmn2:timerEventDefinition>
    <bpmn2:timeCycle xsi:type="bpmn2:tFormalExpression">R3/PT3S</bpmn2:timeCycle>
  </bpmn2:timerEventDefinition>
</bpmn2:startEvent>
<!-- then a script task: System.out.println(LocalTime.now() + " tick " + processInstanceId) -->
"""

TICK_RUN = """
04:00:09.684 INFO time-jbpm 1.0 on JVM (powered by Quarkus 3.27.2) started in 1.181s.
04:00:12 tick f93df8d5-9f2b-4afe-aab2-86267c606d17
04:00:15 tick 8bb81424-9dc9-49e7-a708-84db88ebdd7a
04:00:18 tick 96995f40-05c0-4fdc-b751-ed22daf34fa0
"""

INVOICE_XML = """
<bpmn2:userTask id="pay" name="Pay invoice">...</bpmn2:userTask>

<!-- non-interrupting: the task stays, a reminder runs every 2 seconds -->
<bpmn2:boundaryEvent id="tRem" name="every 2 s" attachedToRef="pay" cancelActivity="false">
  <bpmn2:timerEventDefinition>
    <bpmn2:timeCycle xsi:type="bpmn2:tFormalExpression">R/PT2S</bpmn2:timeCycle>
  </bpmn2:timerEventDefinition>
</bpmn2:boundaryEvent>

<!-- interrupting: after 7 seconds the task is cancelled and the process escalates -->
<bpmn2:boundaryEvent id="tEsc" name="7 s" attachedToRef="pay" cancelActivity="true">
  <bpmn2:timerEventDefinition>
    <bpmn2:timeDuration xsi:type="bpmn2:tFormalExpression">PT7S</bpmn2:timeDuration>
  </bpmn2:timerEventDefinition>
</bpmn2:boundaryEvent>
"""

INVOICE_RUN = """
$ curl -s -X POST localhost:8080/invoice -H 'Content-Type: application/json' -d '{"number":"FV/12/2026"}'
{"id":"1e42c620-ef55-4cf4-8c45-e5868c63c505","reminders":0,"outcome":null}

# service log
04:00:27 invoice FV/12/2026 waiting
04:00:29 reminder 1
04:00:31 reminder 2
04:00:33 reminder 3
04:00:34 escalated after 3 reminders

$ curl -s localhost:8080/invoice
[]
"""

INVOICE_PAID = """
04:00:44 invoice FV/13/2026 waiting
04:00:46 reminder 1
# 04:00:47: clerk1 claims and completes the task
04:00:47 paid
# nothing more in the log: both timers were cancelled with the task
"""

EXPR_XML = """
<bpmn2:intermediateCatchEvent id="t" name="Wait">
  <bpmn2:timerEventDefinition>
    <bpmn2:timeDuration xsi:type="bpmn2:tFormalExpression">#{wait}</bpmn2:timeDuration>
  </bpmn2:timerEventDefinition>
</bpmn2:intermediateCatchEvent>
...
<bpmn2:intermediateCatchEvent id="t2" name="Until">
  <bpmn2:timerEventDefinition>
    <bpmn2:timeDate xsi:type="bpmn2:tFormalExpression">#{until}</bpmn2:timeDate>
  </bpmn2:timerEventDefinition>
</bpmn2:intermediateCatchEvent>
"""

EXPR_RUN = """
$ curl -s -X POST localhost:8080/delay -H 'Content-Type: application/json' \\
       -d '{"wait":"PT3S","until":"2026-12-17T04:01:08Z"}'
{"id":"c259f90f-195d-4f0d-a57c-41e4b85b1f75"}

04:01 before wait wait=PT3S
04:01:03 after wait, until=2026-12-17T04:01:08Z
04:01:08 after date
"""

EXPR_BAD = """
$ curl -s -i -X POST localhost:8080/delay -H 'Content-Type: application/json' -d '{"wait":"3 seconds","until":"x"}'
HTTP/1.1 500 Internal Server Error
{"message":"Error parsing time string: [ 3 seconds ]","failedNodeId":"t","id":"768d637f-..."}

$ curl -s -i -X POST localhost:8080/delay -H 'Content-Type: application/json' -d '{}'
HTTP/1.1 201 Created
{"id":"a431529a-f133-4225-97d0-6115545d95be"}

04:01:10 before wait wait=null
04:01:10 after wait, until=null
ERROR ... Error Text '' could not be parsed at index 0 executing node instance ... (node 'Until' id: 't2')

$ curl -s localhost:8080/management/processes/delay/instances/a431529a-.../error
Process instance with id a431529a-... is not in error state
$ curl -s localhost:8080/management/processes/delay/instances/a431529a-.../nodeInstances
[]
$ curl -s localhost:8080/delay
[{"id":"a431529a-f133-4225-97d0-6115545d95be"},{"id":"768d637f-dd7a-4862-ba64-650ba3a2553a"}]
"""

DEADLINE_XML = """
<bpmn2:dataInput id="pay_ActorId" name="ActorId"/>
<bpmn2:dataInput id="pay_NotStartedReassign" name="NotStartedReassign"/>
...
<!-- ActorId = clerk1,clerk2 -->
<!-- NotStartedReassign = [users:boss]@[PT4S] -->
"""

DEADLINE_RUN = """
# 1 second after start
$ curl -s "localhost:8080/usertasks/instance?user=clerk1" | jq -c '.[] | [.status.name, .potentialUsers, .actualOwner]'
["Ready",["clerk2","clerk1"],null]

# 5 seconds after start, nobody claimed the task
$ curl -s "localhost:8080/usertasks/instance?user=boss" | jq -c '.[] | [.status.name, .potentialUsers, .actualOwner]'
["Reserved",["boss"],"boss"]
$ curl -s "localhost:8080/usertasks/instance?user=clerk1" | jq length
0
"""

CALENDAR = """
# src/main/resources/calendar.properties
business.start.hour=9
business.end.hour=17
business.weekend.days=1,7
business.holidays=2026-12-24:2026-12-26
"""

CAL_OUT = """
# service clock: 04:01 UTC, outside 9-17
04:01:56 invoice FV/14/2026 waiting
04:01:56 before wait wait=PT2S
# 12 seconds later: no tick, no reminder, no escalation, no "after wait"
"""

CAL_LOOP = """
# calendar with working hours that include the current time (4-5, then 0-23)
04:03:06 tick b9c11f...
04:03:06 tick d16c53...
04:03:06 tick 5de394...
...
cal 4-5:  ticks=37264    # in 8 seconds, instead of 3
cal 0-23: ticks=26531

# the same hours, the delay process
04:04:20 before wait wait=PT1S
04:04:21 after wait, until=2026-12-17T04:04:23Z
ERROR ... Error Text '#{until}' could not be parsed at index 0 ... (node 'Until' id: 't2')
"""

JDBC_ONLY = """
# kie-addons-quarkus-persistence-jdbc, no jobs add-on; restart 3 s after start
$ curl -s localhost:8080/invoice
[{"id":"0480d184-3914-4da2-96b7-fcf2941f3061","reminders":1,"outcome":null}]
# 10 seconds after the restart: no reminder, no escalation, the task is still Ready for clerk1 and clerk2
"""

JOBS_POM = """
<!-- dependencyManagement -->
<dependency>
  <groupId>org.kie.kogito</groupId>
  <artifactId>kogito-apps-bom</artifactId>
  <version>${kogito.version}</version>
  <type>pom</type>
  <scope>import</scope>
</dependency>

<!-- dependencies, next to persistence-jdbc -->
<dependency>
  <groupId>org.kie</groupId>
  <artifactId>kogito-addons-quarkus-embedded-jobs</artifactId>
</dependency>
<dependency>
  <groupId>org.kie</groupId>
  <artifactId>kogito-addons-quarkus-embedded-jobs-jpa</artifactId>
</dependency>
"""

JOBS_RUN = """
Migrating schema "public" to version "2.0.0 - Create Table"
...
Migrating schema "public" to version "3.0.0 - Create Jobs Table V2"

04:06:20 invoice FV/17/2026 waiting
04:06:22 reminder 1

$ psql -d timers -c "select id, status, fire_time, retries from job_details"
                  id                  |  status   |         fire_time          | retries
--------------------------------------+-----------+----------------------------+---------
 24367de8-fc7f-47e4-8d45-b5066c6147ba | SCHEDULED | 2026-12-17 04:06:27.352+00 |       0
 6ef027c1-f788-428e-97f8-0644e01fd003 | SCHEDULED | 2026-12-17 04:06:24.428+00 |       0
 6d646e95-cd7a-43f4-93ac-11cc70aee47d | SCHEDULED | 2026-12-17 04:06:24.359+00 |       0

# 04:06:23 service stopped, 04:06:36 started again
04:06:36 escalated after 1 reminders
"""
