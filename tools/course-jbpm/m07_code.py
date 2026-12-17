import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


TASK_XML = """
<bpmn2:userTask id="mgr" name="Manager approval">
  <bpmn2:ioSpecification>
    <bpmn2:dataInput id="mgr_TaskName" name="TaskName"/>
    <bpmn2:dataInput id="mgr_GroupId" name="GroupId"/>
    <bpmn2:dataInput id="mgr_ExcludedOwnerId" name="ExcludedOwnerId"/>
    <bpmn2:dataInput id="mgr_BusinessAdministratorId" name="BusinessAdministratorId"/>
    <bpmn2:dataInput id="mgr_Description" name="Description"/>
    <bpmn2:dataInput id="mgr_Priority" name="Priority"/>
    <bpmn2:dataInput id="mgr_employee" name="employee"/>
    <bpmn2:dataInput id="mgr_days" name="days"/>
    <bpmn2:dataOutput id="mgr_approved" name="approved"/>
    <bpmn2:dataOutput id="mgr_comment" name="comment"/>
    ...
  </bpmn2:ioSpecification>
  <!-- literal assignments: TaskName=ManagerApproval, GroupId=managers,
       ExcludedOwnerId=#{employee}, BusinessAdministratorId=boss,
       Description=#{summary}, Priority=3 -->
  <!-- employee and days come from process variables, approved and comment go back -->
</bpmn2:userTask>

<bpmn2:userTask id="hr" name="Record in HR">
  <!-- TaskName=RecordInHR, ActorId=hr1,hr2, Skippable=true; output hrRef -->
</bpmn2:userTask>
"""

APIS = """
$ curl -s localhost:8080/q/openapi | grep -E "^  /(usertasks|leave)"
  /leave:
  /leave/{id}:
  /leave/{id}/tasks:
  /leave/{id}/ManagerApproval/{taskId}:
  /leave/{id}/ManagerApproval/{taskId}/phases/{phase}:
  /leave/{id}/RecordInHR/{taskId}:
  ...
  /usertasks/instance:
  /usertasks/instance/{taskId}:
  /usertasks/instance/{taskId}/transition:
  /usertasks/instance/{taskId}/inputs:
  /usertasks/instance/{taskId}/outputs:
  /usertasks/instance/{taskId}/comments:
  /usertasks/instance/{taskId}/attachments:
"""

TWO_IDS = """
$ curl -s "localhost:8080/leave/ba0ba4a7-.../tasks?user=mark&group=managers"
[{"id":"a0ac1190-b107-4d72-b031-8356248651dd","name":"ManagerApproval","state":1,
  "phase":"activate","phaseStatus":"Activated","parameters":{"days":2,"employee":"tom"},
  "results":{"approved":null,"comment":null}}]

$ curl -s "localhost:8080/usertasks/instance?user=mark&group=managers"
[{"id":"f95c917c-9cdf-4621-9d17-6cdef9e8e9bf","userTaskId":"mgr","taskName":"ManagerApproval",
  "externalReferenceId":"a0ac1190-b107-4d72-b031-8356248651dd", ...}]

# the work item id from the first call, used on the new API:
$ curl -s -i -X POST "localhost:8080/usertasks/instance/a0ac1190-.../transition?user=mark&group=managers" \\
       -H 'Content-Type: application/json' -d '{"transitionId":"skip"}'
HTTP/1.1 404 Not Found
"""

LIST = """
$ curl -s -X POST localhost:8080/leave -H 'Content-Type: application/json' -d '{"employee":"anna","days":5}'
{"id":"1c54fa56-cd72-4f62-9261-c250392cfc94","approved":null,"hrRef":null,"comment":null}

$ curl -s "localhost:8080/usertasks/instance?user=mark&group=managers"
[{"id":"5dc66806-bae1-4cb5-8b69-6843fd41595f",
  "userTaskId":"mgr",
  "status":{"terminate":null,"name":"Ready"},
  "processInfo":{"processInstanceId":"1c54fa56-...","processId":"leave","processVersion":"1.0"},
  "taskName":"ManagerApproval",
  "taskPriority":"3",
  "potentialUsers":[],
  "potentialGroups":["managers"],
  "adminUsers":["boss"],
  "excludedUsers":["anna"],
  "externalReferenceId":"12c3fb3a-5ab7-4f7e-8faf-26709d2e6733",
  "inputs":{"days":5,"employee":"anna"},
  "outputs":{},
  "metadata":{"ProcessType":"BPMN","Lifecycle":"kogito","Skippable":null, ...}}]

$ curl -s "localhost:8080/usertasks/instance?user=mark"
[]
"""

WHO = """
# anna asked for the leave and is excluded
$ curl -s "localhost:8080/usertasks/instance?user=anna&group=managers" | jq length
1
$ curl -s -i -X POST "localhost:8080/usertasks/instance/5dc66806-.../transition?user=anna&group=managers" \\
       -H 'Content-Type: application/json' -d '{"transitionId":"claim"}'
HTTP/1.1 403 Forbidden
{"message":"User 'anna' is not authorized to perform an operation on user task '5dc66806-...'"}

# bob is not in the group at all
$ curl -s -i "localhost:8080/usertasks/instance/5dc66806-...?user=bob" | head -1
HTTP/1.1 200 OK
"""

TRANSITIONS = """
$ T=localhost:8080/usertasks/instance/5dc66806-...; Q="user=mark&group=managers"

$ curl -s "$T/transition?$Q"
[{"transitionId":"claim",   "source":{"name":"Ready"},"target":{"name":"Reserved"}},
 {"transitionId":"skip",    "source":{"name":"Ready"},"target":{"terminate":"OBSOLETE","name":"Obsolete"}},
 {"transitionId":"fail",    "source":{"name":"Ready"},"target":{"terminate":"ERROR","name":"Error"}},
 {"transitionId":"reassign","source":{"name":"Ready"},"target":{"name":"Ready"}}]

$ curl -s -i -X POST "$T/transition?$Q" -H 'Content-Type: application/json' \\
       -d '{"transitionId":"complete","data":{"approved":true}}' | head -1
HTTP/1.1 500 Internal Server Error
# log: RuntimeException: Invalid transition complete from UserTaskState [terminate=null, name=Ready]

$ curl -s -X POST "$T/transition?$Q" -H 'Content-Type: application/json' -d '{"transitionId":"claim"}'
{..."status":{"terminate":null,"name":"Reserved"}, "actualOwner":"mark", ...}

$ curl -s "$T/transition?$Q" | jq -c '[.[].transitionId]'
["release","complete","skip","fail","reassign"]

# lucy is in managers too, but the task is mark's now
$ curl -s -i -X POST "$T/transition?user=lucy&group=managers" -H 'Content-Type: application/json' \\
       -d '{"transitionId":"complete","data":{}}'
HTTP/1.1 403 Forbidden
{"message":"user lucy with roles [managers] not authorized to perform an operation on user task 5dc66806-..."}
"""

SKIP = """
# a fresh instance; the manager task has no Skippable input
$ curl -s -X POST "localhost:8080/usertasks/instance/f95c917c-.../transition?user=mark&group=managers" \\
       -H 'Content-Type: application/json' -d '{"transitionId":"skip"}' | jq -c .status
{"terminate":"OBSOLETE","name":"Obsolete"}

$ curl -s -i localhost:8080/leave/ba0ba4a7-... | head -1
HTTP/1.1 404 Not Found     # approved stayed null, the default flow led to "Rejected"

# the same with fail on another instance (after claim and release)
{"terminate":"ERROR","name":"Error"}
HTTP/1.1 404 Not Found
"""

DATA = """
$ T=localhost:8080/usertasks/instance/5dc66806-...; Q="user=mark&group=managers"

$ curl -s -X POST "$T/comments?$Q" -H 'Content-Type: application/json' -d '{"comment":"Covered by Piotr"}'
{"id":"f5765e4f-3edf-49eb-9462-f98289668bf5","content":"Covered by Piotr",
 "updatedAt":"2026-12-17T03:50:46.565+00:00","updatedBy":"mark"}

$ curl -s -X PUT "$T/outputs?$Q" -H 'Content-Type: application/json' \\
       -d '{"approved":true,"comment":"ok, Piotr covers"}' | jq -c '[.status.name, .outputs]'
["Reserved",{"approved":true,"comment":"ok, Piotr covers"}]

$ curl -s localhost:8080/leave/1c54fa56-...
{"id":"1c54fa56-...","approved":null,"hrRef":null,"comment":null}

$ curl -s -X POST "$T/transition?$Q" -H 'Content-Type: application/json' \\
       -d '{"transitionId":"complete","data":{}}' | jq -c '[.status.name, .outputs]'
["Completed",{"approved":true,"comment":"ok, Piotr covers"}]

$ curl -s localhost:8080/leave/1c54fa56-...
{"id":"1c54fa56-...","approved":true,"hrRef":null,"comment":"ok, Piotr covers"}
"""

ATTACH = """
$ curl -s -X POST "localhost:8080/usertasks/instance/d03e28ba-.../attachments?user=hr1" \\
       -H 'Content-Type: application/json' \\
       -d '{"uri":"https://files.example.com/leave/anna.pdf","name":"anna.pdf"}'
{"id":"4ce589ac-9653-41a2-a6a0-9dfbfc6f282d","content":"https://files.example.com/leave/anna.pdf",
 "updatedAt":"2026-12-17T03:54:43.706+00:00","updatedBy":"hr1","name":"anna.pdf"}
"""

DESC = """
<!-- in the model: Description = "Leave for #{employee}: #{days} days" -->

// what the generator wrote into LeaveProcess.java
humanTaskNodemgr.workParameter("Description", "employee");

// and what the task list showed
"taskDescription":"anna"
"""

DESC_FIX = """
<bpmn2:scriptTask id="prep" name="Prepare" scriptFormat="http://www.java.com/java">
  <bpmn2:script>kcontext.setVariable("summary", employee + " asks for " + days + " days");</bpmn2:script>
</bpmn2:scriptTask>
<!-- and in the user task: Description = #{summary} -->

"taskDescription":"anna asks for 5 days"
"""

RESTART_NO = """
# kie-addons-quarkus-persistence-jdbc only, an instance waiting at Manager approval
$ ./run.sh        # restart the service

$ curl -s localhost:8080/leave | jq -c '[.[].id[0:8]]'
["422bec15","e58df49c"]

$ curl -s "localhost:8080/usertasks/instance?user=mark&group=managers"
[]

$ curl -s "localhost:8080/leave/e58df49c-.../tasks?user=mark&group=managers"
[{"id":"5deb850f-215c-4bb3-8f4c-b973c741b675","name":"ManagerApproval","state":1, ...}]

$ curl -s -X POST "localhost:8080/leave/e58df49c-.../ManagerApproval/5deb850f-...?user=mark&group=managers" \\
       -H 'Content-Type: application/json' -d '{"approved":false,"comment":"no"}'
{"id":"e58df49c-...","approved":false,"hrRef":null,"comment":"no"}
"""

STORAGE_POM = """
<dependency>
  <groupId>org.kie</groupId>
  <artifactId>kie-addons-quarkus-persistence-jdbc</artifactId>
</dependency>
<dependency>
  <groupId>org.jbpm</groupId>
  <artifactId>jbpm-addons-quarkus-usertask-storage-jpa</artifactId>
</dependency>
<dependency>
  <groupId>io.quarkus</groupId>
  <artifactId>quarkus-jdbc-postgresql</artifactId>
</dependency>
<dependency>
  <groupId>io.quarkus</groupId>
  <artifactId>quarkus-agroal</artifactId>
</dependency>
"""

STORAGE_PROPS = """
kogito.persistence.type=jdbc
kie.flyway.enabled=true
quarkus.datasource.db-kind=postgresql
quarkus.datasource.username=kogito
quarkus.datasource.password=kogito
quarkus.datasource.jdbc.url=jdbc:postgresql://localhost:5432/leave
"""

STORAGE_RUN = """
Migrating schema "public" to version "1.0.0 - jBPM user task create"
...
Migrating schema "public" to version "1.0.5 - jBPM usertasks add process info"
Installed features: [agroal, cdi, flyway, hibernate-orm, jbpm-addon-usertask-storage-jpa, jdbc-postgresql, ...]

$ psql -d leave -c "select task_name, status, actual_owner, task_description from jbpm_user_tasks"
    task_name    |  status  | actual_owner |   task_description
-----------------+----------+--------------+----------------------
 ManagerApproval | Reserved | mark         | anna asks for 5 days

$ ./run.sh
leave-jbpm 1.0 on JVM (powered by Quarkus 3.27.2) started in 3.102s.

$ curl -s "localhost:8080/usertasks/instance?user=mark&group=managers" \\
    | jq -c '.[] | [.status.name, .actualOwner, .outputs]'
["Reserved","mark",{"approved":true}]

$ curl -s "localhost:8080/usertasks/instance/0f735532-.../comments?user=mark&group=managers"
[{"id":"8be335ec-...","content":"Checking the rota","updatedAt":"2026-12-17T03:53:58.509+00:00","updatedBy":"mark"}]

# after complete
$ psql -d leave -tc "select count(*) from jbpm_user_tasks"
     0
"""
