# Real outputs from the module 13 lab (19.12.2026): the order application from module 4 (Spring Boot,
# embedded engine, Java delegate, Java-serialized variable, user task with a timer, external task)
# on PostgreSQL 16; orders-c7 (Camunda 7.24.0), orders-op2 (Operaton 2.2.3), orders-cib3 (CIB seven 3.0.0).

PHASE_A = """
$ ./phaseA.sh                      # Camunda 7.24, empty database m13, worker switched off
up after 7.42 s
2000 orders started in 9.736 s     # POST /orders/O-n, 8 in parallel
666 approve tasks completed in 4.097 s
running 1332
at approve 666                     # each with a P3D timer (jobs 666)
at ship 666                        # external tasks waiting for the worker
incidents 0
history instances 2000
finished 668                       # rejected: amount >= 1000
schema 7.24.0
db size 54 MB
"""

SWITCH_OP = """
$ ./phaseB.sh op m13
1 stop Camunda 7: 0.53 s
2 pg_dump: 0.31 s, 1.2M
3 database scripts: 0.05 s, schema log 7.24.0,7.25.0
4 fork up (REST 200): 6.53 s
5 the 666 waiting shipments done by the worker: 18.57 s after start
{"version":"2.2.3"}
6 the other 666 approve tasks (created on C7) completed on the fork: 4.17 s
7 200 new orders on the fork: 1.35 s
8 incidents 0, failed jobs 0
running 133                        # only the new orders waiting for approval
history instances 2200
finished 2067
shipped 1332                       # 666 + 666, all started on Camunda 7
definitions order v1               # no new version: the same model
"""

SWITCH_CIB = """
$ ./restore.sh m13cib              # the same state before the switch, from the dump
pg_restore into m13cib: 0.76 s
$ ./phaseB.sh cib m13cib
1 stop Camunda 7: 0.02 s
2 pg_dump: 0.27 s, 1.2M
3 database scripts: 0.19 s, schema log 7.24.0,2.1.0,2.2.0,3.0.0
4 fork up (REST 200): 10.44 s
5 the 666 waiting shipments done by the worker: 21.89 s after start
{"version":"3.0.0"}
6 the other 666 approve tasks (created on C7) completed on the fork: 3.91 s
7 200 new orders on the fork: 1.28 s
8 incidents 0, failed jobs 0
history instances 2200, finished 2067, shipped 1332, definitions order v1
tables 64                          # 49 + 15 from the extensions script
"""

ROLLBACK = """
$ ./rollback.sh                    # Camunda 7.24 back on m13, after the work done on Operaton
stop fork: 7.64 s                  # the worker's long poll (10 s) delays the shutdown
Camunda 7 up on the switched database: 8.51 s
approve tasks created on Operaton, completed on C7: 133
incidents 0, running 0, shipped 1465
ERROR lines in the log: 0
"""
