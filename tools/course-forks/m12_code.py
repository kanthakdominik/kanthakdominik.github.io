# Real outputs from the module 12 lab (19.12.2026): Docker Hub images read through the registry API
# (no Docker in the lab), their layers unpacked and the Run distribution started with Java 21 on copies
# of the Camunda 7.24 database from module 4 (W-200, W-201, W-203).

TAGS = """
# registry-1.docker.io/v2/<repo>/tags/list, 19.12.2026 (abridged)
operaton/operaton:  ... 2.2.0  2.2.1  2.2.2  2.2.3  2.2.3-jdk17  2.2.3-jdk21  2.2.3-jdk25
                    2.2.4-SNAPSHOT  2.3.0-M1 ...
cibseven/cibseven:  ... 2.2.0  run-2.2.0  run4-2.2.0  tomcat-2.2.0  wildfly-2.2.0
                    3.0.0  run-3.0.0  java25-run-3.0.0  tomcat-3.0.0 ... latest
                    (no 2.2.1 to 2.2.6 and no 3.0.1: patches are not public)
"""

IMAGES = """
                     operaton/operaton:2.2.3          cibseven/cibseven:run-3.0.0
built                18.12.2026                       20.11.2026
compressed (amd64)   304.5 MB, 7 layers               494.2 MB, 8 layers
base / Java          Alpine, OpenJDK 17               Alpine, OpenJDK 21
user, directory      operaton (uid 1000), /operaton   camunda (uid 1000), /camunda
entry point          tini -- ./operaton.sh            tini -- ./cibseven.sh
ports                8080, 8000 (debug), 9404         8080, 8000 (debug), 9464
metrics agent        JMX Prometheus (JMX_PROMETHEUS)  OpenTelemetry 2.28.1 (OTEL_AGENT_ENABLED)
database             DB_URL, DB_USERNAME, DB_PASSWORD (both, as in the Camunda image)
largest parts        engine JAR + web apps 190 MB     run-core 138 MB, userlib-ai 217 MB
"""

PATCH_LIBS = """
$ diff <(libs of Run 2.2.2) <(libs of Run 2.2.3)      # BOOT-INF/lib, operaton-* left out
49 third-party JARs changed, among them:
spring-boot-*       4.1.3   -> 4.1.4
spring-*            7.0.11  -> 7.0.12
tomcat-embed-*      11.0.29 -> 11.0.30
jackson-*           3.1.8   -> 3.1.10
logback-*           1.6.8   -> 1.6.10
mybatis             3.5.19  -> 3.5.20
postgresql (userlib) 42.7.14 -> 42.7.15
"""

PATCH_RUN = """
# Run 2.2.2 --production on a copy of the C7 database: W-201 approve completed (204)
$ ./upgrade.sh          # stop 2.2.2, start 2.2.3 on the same database, wait for REST 200
stop 5.0 s, start to REST 200 9.3 s, total 14.3 s
$ curl -u demo:demo /engine-rest/version
{"version":"2.2.3"}
$ psql -c "select id_, version_ from act_ge_schema_log"
0|7.24.0                                 <- no script, no new entry
complete W-200 (approve)        204
fetchAndLock topic ship         W-200, W-203, W-201   <- tasks from C7, 2.2.2 and 2.2.3 alike
"""

RUN_DEFAULT = """
# Run without flags on a copy of the C7 database (3 running orders, 1 deployment)
Operaton 2.2.3                                CIB seven 3.0.0
Started OperatonApp in 10.2 s                 Started CamundaBpmRun in 16.6 s
deployments 1 -> 3 (invoice example)          deployments 1 -> 3 (invoice example)
running instances 3 -> 11                     running instances 3 -> 11
  invoice 6, ReviewInvoice 2, order 3
REST anonymous         200                    REST anonymous         200
                                              REST demo:wrong        200   (auth: pseudo)
tables 49                                     tables 49 -> 64 (mod_*, chat_*, notif_*), schema log 7.24.0
                                              "created with random jwtSecret" in configuration/userlib/
                                              AI Agent connector and MCP libraries enabled
"""

RUN_PROD = """
# The same with --production, on a fresh copy
Operaton 2.2.3                                CIB seven 3.0.0
Started in 6.6 s, RSS 542 MiB                 Started in 8.2 s, RSS 703 MiB
deployments 1 (no example)                    deployments 1 (no example)
REST anonymous 401, demo:demo 200             REST anonymous 401, demo:wrong 401, demo:demo 200
/operaton/app/cockpit 200                     /webapp/ 200, /camunda/app 404
/actuator/health {"groups":["liveness","readiness"],"status":"UP"}  (both)
                                              tables 64 (webclientExtensionsEnabled: true here too)
"""

SBOM = """
$ python3 -c 'json.load(open("sbom.cdx.json"))'      # in the root of Operaton Run 2.2.3
CycloneDX 1.7, 653 components, created 2026-12-18T10:08:29Z
"""
