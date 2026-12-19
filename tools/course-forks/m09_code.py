# Real outputs from the module 9 lab (19.12.2026): one PostgreSQL database copied from Camunda 7.24.0 with running orders

STATE = """
orders=# select p.business_key_, j.type_, j.handler_type_, j.duedate_, j.retries_
         from act_ru_job j join act_ru_execution p on p.id_ = j.process_instance_id_ and p.parent_id_ is null;
 business_key_ |  type_  |   handler_type_    |        duedate_         | retries_
---------------+---------+--------------------+-------------------------+----------
 W-200         | timer   | timer-transition   | 2026-12-22 14:47:57.212 |        3
 W-201         | timer   | timer-transition   | 2026-12-22 14:47:57.298 |        3
 W-203         | message | async-continuation |                         |        3
"""

TIMER = """
# the P3D timer of W-201 moved into the past while no engine was running
orders=# update act_ru_job set duedate_ = now() - interval '1 day'
         where handler_type_ = 'timer-transition' and process_instance_id_ = (... W-201 ...);
UPDATE 1

$ java -jar orders-operaton.jar
2026-12-19T15:41:48.505Z  INFO ... Started OrdersApp in 6.1 seconds

orders=# select business_key_, state_, end_act_id_, end_time_ from act_hi_procinst where business_key_ in ('W-200','W-201','W-203');
 business_key_ |  state_   | end_act_id_ |       end_time_
---------------+-----------+-------------+------------------------
 W-200         | ACTIVE    |             |
 W-203         | ACTIVE    |             |                  -- async job done, now waiting at "Ship order"
 W-201         | COMPLETED | endExpired  | 2026-12-19 15:41:48.72
"""

SNAPSHOT_C7 = """
# Camunda 7.24: a variable holding a Camunda class, serialized with Java serialization
# (for example the VariableMap returned by execution.getVariables(), saved as a whole)
GET /engine-rest/process-instance/{id}/variables
 'snapshot': ('Object', {'approvedBy': 'anna', 'limit': 5000}, 'org.camunda.bpm.engine.variable.impl.VariableMapImpl')
 'order':    ('Object', ..., 'shop.Order')

orders=# select name_, type_, text2_ from act_ru_variable where type_ = 'serializable';
  name_   |    type_     |                        text2_
----------+--------------+------------------------------------------------------
 order    | serializable | shop.Order
 snapshot | serializable | org.camunda.bpm.engine.variable.impl.VariableMapImpl
"""

SNAPSHOT_FORK = """
# the same instance on Operaton 2.2.3
-- GET /process-instance/{id}/variables
{"type":"ProcessEngineException","message":"Cannot deserialize object in variable 'snapshot':
  ENGINE-09017 Cannot load class 'org.camunda.bpm.engine.variable.impl.VariableMapImpl':
  org.camunda.bpm.engine.variable.impl.VariableMapImpl","code":0}

-- GET /process-instance/{id}/variables?deserializeValues=false
{'amount': 'Integer', 'orderNumber': 'String', 'inStock': 'Boolean',
 'snapshot': ('Object', 'org.camunda.bpm.engine.variable.impl.VariableMapImpl'), 'order': ('Object', 'shop.Order')}

-- GET /process-instance/{id}/variables/amount
{"type":"Integer","value":500,"valueInfo":{}}

-- GET /task/{id}/form-variables
{"type":"ProcessEngineException","message":"Cannot deserialize object in variable 'snapshot': ENGINE-09017 ..."}

-- POST /task/{id}/complete
204

-- POST /external-task/fetchAndLock  (no variable list, deserializeValues not set)
[('W-500', {'amount': 500, 'orderNumber': 'W-500', 'inStock': True,
            'snapshot': ('Object', 'org.camunda...VariableMapImpl', 'rO0ABXNyADRvcmcuY2FtdW5kYS5icG...'), ...})]
-- POST /external-task/fetchAndLock  ("deserializeValues": true)
{"type":"ProcessEngineException","message":"Cannot deserialize object in variable 'snapshot': ENGINE-09017 ..."}
"""

CONVERT = """
# on Camunda 7, before the switch: read the value (C7 can still deserialize it) and write it back as JSON
$ curl -s $B/process-instance/$PI/variables/snapshot | jq -c .value
{"approvedBy":"anna","limit":5000}
$ curl -s -X PUT -H 'Content-Type: application/json' \\
    -d '{"type":"Json","value":"{\\"approvedBy\\":\\"anna\\",\\"limit\\":5000}"}' $B/process-instance/$PI/variables/snapshot
204
orders=# select name_, type_, text2_ from act_ru_variable where name_ = 'snapshot';
  name_   | type_ | text2_
----------+-------+--------
 snapshot | json  |

# after the switch, on Operaton
GET /process-instance/{id}/variables  ->  200, 'snapshot': ('Json', ...)
"""

REVERSE = """
# Operaton writes a VariableMap of its own, then the database goes back to Camunda 7.24
Operaton PUT snapshot2 (org.operaton.bpm.engine.variable.impl.VariableMapImpl)  204
-- back on Camunda 7: GET /process-instance/{id}/variables
{"type":"ProcessEngineException","message":"Cannot deserialize object in variable 'snapshot2':
  ENGINE-09017 Cannot load class 'org.operaton.bpm.engine.variable.impl.VariableMapImpl': ..."}
"""

DUAL = """
# Camunda 7.24 on :8080 and Operaton 2.2.3 on :8098, both with the job executor and the ship worker,
# on the same database: 30 orders started on each, the 62 "Approve order" tasks completed alternately on both
204 204 204 204 204 204 ... (62 x 204)

 started_on |  state_   | count
------------+-----------+-------
 C          | COMPLETED |    30
 O          | COMPLETED |    30
 incidents: 0      failed job log entries: 0
SHIP lines: Camunda 35, Operaton 28
"""

SUSPEND = """
C7: PUT /job-definition/suspended {"processDefinitionKey":"order","suspended":true,"includeJobs":true}   204
# stop Camunda, start Operaton with the job executor on
after 8 s on Operaton: timer 2, timer 2, message 2        -- suspension_state_ 2 = suspended, nothing runs
Operaton: PUT /job-definition/suspended {..."suspended":false,"includeJobs":true}   204
after activation: timer 1, timer 1                       -- the async job ran, W-203 is at "Ship order"
"""
