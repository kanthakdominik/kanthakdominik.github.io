import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


PROC = """
<bpmn2:process id="order" name="Order" isExecutable="true"
    drools:packageName="com.example" drools:version="1.0">
  <!-- start → Register → zdarzenie sygnału Paid (id="wait") → Ship → koniec -->
</bpmn2:process>
"""
PROC_EN = PROC.replace('zdarzenie sygnału Paid', 'signal event Paid').replace('koniec', 'end')

START = """
$ for k in A1 A2 A3 A4; do curl -s ... -d "{\\"orderId\\":\\"$k\\"}" localhost:8080/order; done
{"id":"28c939a6-...","orderId":"A1","log":"registered"}
{"id":"ff7de1a3-...","orderId":"A2","log":"registered"}
{"id":"d687f1ff-...","orderId":"A3","log":"registered"}
{"id":"fe59fbe9-...","orderId":"A4","log":"registered"}

ver=# select process_version, count(*) from process_instances group by 1;
1.0|4
"""

NOTIFY = """
# nowy model: po Ship dochodzi skrypt Notify, version nadal 1.0; przebudowa i restart
$ curl -s -X POST localhost:8080/order/28c939a6-.../paid
{"id":"28c939a6-...","orderId":"A1","log":"registered, shipped, notified"}     # HTTP 200
"""
NOTIFY_EN = NOTIFY.replace('# nowy model: po Ship dochodzi skrypt Notify, version nadal 1.0; przebudowa i restart', '# new model: a Notify script after Ship, version still 1.0; rebuild and restart')

RENAMED = """
# nowy model: zdarzenie Paid ma id="waitPay" zamiast "wait"
$ curl -s localhost:8080/order/ff7de1a3-...
{"id":"ff7de1a3-...","orderId":"A2","log":"registered"}                        # HTTP 200
$ curl -s -X POST localhost:8080/order/ff7de1a3-.../paid
{"message":"Unknown node id: [uuid=wait]"}                                     # HTTP 400
"""
RENAMED_EN = RENAMED.replace('# nowy model: zdarzenie Paid ma id="waitPay" zamiast "wait"', '# new model: the Paid event has id="waitPay" instead of "wait"')

VERSION = """
# ten sam model z Notify, ale drools:version="2.0"
$ curl -s localhost:8080/order
[]                                                                             # HTTP 200
$ curl -s localhost:8080/order/d687f1ff-...                                    # HTTP 404
$ curl -s -X POST localhost:8080/order/d687f1ff-.../paid                       # HTTP 412
$ curl -s -d '{"orderId":"B1"}' localhost:8080/order
{"id":"f0b036ca-...","orderId":"B1","log":"registered"}                        # HTTP 201

ver=# select process_version, count(*) from process_instances group by 1;
1.0|3
2.0|1
"""
VERSION_EN = VERSION.replace('# ten sam model z Notify, ale drools:version="2.0"', '# the same model with Notify, but drools:version="2.0"')

FALSE_OK = """
$ curl -s -X POST -d '{"targetProcessId":"order","targetProcessVersion":"2.0"}' \\
    localhost:8080/management/processes/order/migrate
{"message":"All instances migrated","numberOfProcessInstanceMigrated":1}

$ curl -s -X POST -d '{"targetProcessId":"order","targetProcessVersion":"2.0"}' \\
    localhost:8080/management/processes/order/instances/d687f1ff-.../migrate
{"processInstanceId":"d687f1ff-...","message":"d687f1ff-... instance migrated"}

ver=# select id, process_version from process_instances;
ff7de1a3-...|1.0
d687f1ff-...|1.0
fe59fbe9-...|1.0
f0b036ca-...|2.0
$ curl -s localhost:8080/order/d687f1ff-...                                    # HTTP 404
"""

POM = """
<dependency>
  <groupId>org.kie</groupId>
  <artifactId>kie-addons-quarkus-process-instance-migration</artifactId>
</dependency>
"""

MIG1 = """
# w usłudze dwa procesy: order 1.0 (zdarzenie "wait") i orderv2 1.0 (zdarzenie "waitPay")
$ curl -s -X POST -d '{"targetProcessId":"orderv2","targetProcessVersion":"1.0"}' \\
    localhost:8080/management/processes/order/instances/d687f1ff-.../migrate
{"processInstanceId":"d687f1ff-...","message":"d687f1ff-... instance migrated"}

ver=# select id, process_id, process_version from process_instances where id = 'd687f1ff-...';
d687f1ff-...|orderv2|1.0

$ curl -s -X POST localhost:8080/orderv2/d687f1ff-.../paid
{"message":"Unknown node id: [uuid=wait]"}                                     # HTTP 400
"""
MIG1_EN = MIG1.replace('# w usłudze dwa procesy: order 1.0 (zdarzenie "wait") i orderv2 1.0 (zdarzenie "waitPay")', '# two processes in the service: order 1.0 (event "wait") and orderv2 1.0 (event "waitPay")')

MPF_PATH = """
src/main/resources/META-INF/migration-plan/order_to_v2.mpf
"""

MPF = """
{
  "name": "order 1.0 to orderv2 1.0",
  "processMigrationPlan": {
    "sourceProcessDefinition": { "processId": "order", "processVersion": "1.0" },
    "targetProcessDefinition": { "processId": "orderv2", "processVersion": "1.0" },
    "nodeInstanceMigrationPlan": [
      { "sourceNodeId": "wait", "targetNodeId": "waitPay" }
    ]
  }
}
"""

MIG2 = """
$ curl -s -X POST -d '{"targetProcessId":"orderv2","targetProcessVersion":"1.0"}' \\
    localhost:8080/management/processes/order/instances/fe59fbe9-.../migrate
{"processInstanceId":"fe59fbe9-...","message":"fe59fbe9-... instance migrated"}
$ curl -s -X POST localhost:8080/orderv2/fe59fbe9-.../paid
{"id":"fe59fbe9-...","orderId":"A4","log":"registered, shipped"}               # HTTP 200

# A3, przeniesiona wcześniej bez planu
$ curl -s -X POST localhost:8080/orderv2/d687f1ff-.../paid
{"id":"d687f1ff-...","orderId":"A3","log":"registered, shipped"}               # HTTP 200

# wszystkie pozostałe instancje order 1.0 naraz
$ curl -s -X POST -d '{"targetProcessId":"orderv2","targetProcessVersion":"1.0"}' \\
    localhost:8080/management/processes/order/migrate
{"message":"All instances migrated","numberOfProcessInstanceMigrated":1}
"""
MIG2_EN = MIG2.replace('# A3, przeniesiona wcześniej bez planu', '# A3, moved earlier without a plan').replace('# wszystkie pozostałe instancje order 1.0 naraz', '# all remaining order 1.0 instances at once')
