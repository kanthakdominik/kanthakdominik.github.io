SCHEMA_CHECK = """
$ psql -c "select id_, version_, timestamp_ from act_ge_schema_log order by id_"
 id_ | version_ |         timestamp_
-----+----------+----------------------------
 0   | 7.24.0   | 2026-12-19 14:44:54.335139
"""

OP_DIFF = """
--- a/pom.xml          (Operaton 1.1.5 on Spring Boot 3.5, already migrated)
+++ b/pom.xml          (Operaton 2.2.3 on Spring Boot 4.1)
   <parent>
     <groupId>org.springframework.boot</groupId>
     <artifactId>spring-boot-starter-parent</artifactId>
-    <version>3.5.8</version>
+    <version>4.1.4</version>
   </parent>
 ...
       <groupId>org.operaton.bpm</groupId>
       <artifactId>operaton-bom</artifactId>
-      <version>1.1.5</version>
+      <version>2.2.3</version>
"""

OP_RUN = """
$ mvn -q package          # compiles, both tests pass
$ java -jar target/orders-1.0.jar
JSON configurator applied
... Started OrdersApp in 5.35 seconds (process running for 5.85)

$ curl -s localhost:8080/engine-rest/version
{"version":"2.2.3"}

$ mvn dependency:tree -Dincludes=com.fasterxml.jackson.datatype
\\- operaton-bpm-spring-boot-starter:jar:2.2.3
   \\- org.springframework.boot:spring-boot-jackson2:jar:4.1.4
      \\- com.fasterxml.jackson.datatype:jackson-datatype-jdk8:jar:2.21.9
+- com.fasterxml.jackson.datatype:jackson-datatype-jsr310:jar:2.21.9
"""

CIB_ERR = """
$ java -jar target/orders-1.0.jar          # CIB seven 3.0.0, Spring Boot 4.1.4
... Application run failed
Caused by: org.cibseven.spin.json.SpinJsonDataFormatException: SPIN/JACKSON-JSON-01018
  The JSON data format needs com.jayway.jsonpath:json-path 3.0.0 or later (Jackson 3 support),
  but an older json-path is on the classpath. Spring Boot 4.1 manages json-path 2.10.0:
  import the cibseven-bom before spring-boot-dependencies or set the json-path.version property.
Caused by: java.lang.NoClassDefFoundError: com/jayway/jsonpath/spi/json/Jackson3JsonProvider
"""

CIB_POM = """
   <properties>
     <java.version>21</java.version>
-    <cibseven.version>2.2.0</cibseven.version>
+    <cibseven.version>3.0.0</cibseven.version>
+    <json-path.version>3.0.0</json-path.version>
   </properties>
"""

CIB_JACKSON2 = """
// CIB seven 2.2 (Jackson 2): the mapper is mutable
public void configure(JacksonJsonDataFormat format) {
  format.getObjectMapper().registerModule(new JavaTimeModule());
}
"""

CIB_JACKSON3 = """
// CIB seven 3.0 (Jackson 3, package tools.jackson): the mapper is immutable and is rebuilt;
// java.time support is built into Jackson 3, so JavaTimeModule is no longer needed
import tools.jackson.databind.SerializationFeature;

public void configure(JacksonJsonDataFormat format) {
  format.setObjectMapper(format.getObjectMapper().rebuild()
      .disable(SerializationFeature.FAIL_ON_EMPTY_BEANS)
      .build());
}
"""

CIB_RUN = """
$ java -jar target/orders-1.0.jar
... Started OrdersApp in 7.42 seconds (process running for 7.988)
$ curl -s localhost:8080/engine-rest/version
{"version":"3.0.0"}
$ curl -s -o /dev/null -w "%{http_code}" localhost:8080/camunda/app/cockpit/default/
404
$ curl -s -o /dev/null -w "%{http_code}" localhost:8080/webapp/
200
"""

SB4_FAIL = """
# CIB seven recipe output: -4 starters (Spring Boot 4) in a Spring Boot 3.5.8 project
$ mvn -q package          # compiles without a single warning
$ java -jar target/orders-1.0.jar
Caused by: java.lang.NoClassDefFoundError:
  org/springframework/boot/web/context/servlet/ApplicationServletEnvironment
"""
