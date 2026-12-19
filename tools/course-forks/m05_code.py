DRYRUN = """
$ mvn org.openrewrite.maven:rewrite-maven-plugin:6.28.1:dryRun \\
    -Drewrite.recipeArtifactCoordinates=org.operaton:migrate-camunda-recipe:1.0.1 \\
    -Drewrite.activeRecipes=org.operaton.rewrite.spring.MigrateSpringBootApplication
[WARNING] These recipes would move a file from
    src/main/resources/META-INF/services/org.camunda.spin.spi.DataFormatConfigurator to
    src/main/resources/META-INF/services/org.operaton.spin.spi.DataFormatConfigurator
[WARNING] These recipes would make changes to pom.xml:
    org.operaton.rewrite.ReplaceCamundaDependencies
      ChangeDependency: {oldGroupId=org.camunda.bpm.springboot,
        oldArtifactId=camunda-bpm-spring-boot-starter-rest,
        newGroupId=org.operaton.bpm.springboot,
        newArtifactId=operaton-bpm-spring-boot-starter-rest, newVersion=1.0.x}
    ...
real    0m21.189s

$ wc -l target/rewrite/rewrite.patch
220 target/rewrite/rewrite.patch
"""

RUN_LOG = """
$ mvn org.openrewrite.maven:rewrite-maven-plugin:6.28.1:run -Drewrite.recipeArtifactCoordinates=... -Drewrite.activeRecipes=...
[WARNING] File has been moved from .../org.camunda.spin.spi.DataFormatConfigurator
          to .../org.operaton.spin.spi.DataFormatConfigurator by: org.operaton.rewrite.RenameServiceLoader
[WARNING] Changes have been made to pom.xml by: org.operaton.rewrite.ReplaceCamundaDependencies
[WARNING] Changes have been made to src/main/java/shop/AuditPlugin.java by: ChangePackage {org.camunda.bpm -> org.operaton.bpm}
[WARNING] Changes have been made to src/main/java/shop/JsonConfigurator.java by: ChangePackage {org.camunda.spin -> org.operaton.spin}
[WARNING] Changes have been made to src/main/resources/application.yaml by:
          org.openrewrite.java.spring.ChangeSpringPropertyKey: {oldPropertyKey=camunda.bpm, newPropertyKey=operaton.bpm}
[WARNING] Changes have been made to src/test/resources/camunda.cfg.xml by: ChangePackage
[WARNING] Please review and commit the results.
[WARNING] Estimate time saved: 45m

$ git status --short
 M pom.xml
 M src/main/java/shop/AuditPlugin.java
 M src/main/java/shop/CheckStock.java
 M src/main/java/shop/JsonConfigurator.java
 M src/main/java/shop/OrderController.java
 M src/main/java/shop/ShipWorker.java
 D src/main/resources/META-INF/services/org.camunda.spin.spi.DataFormatConfigurator
 M src/main/resources/application.yaml
 M src/test/java/shop/OrderProcessTest.java
 M src/test/resources/camunda.cfg.xml
?? src/main/resources/META-INF/services/org.operaton.spin.spi.DataFormatConfigurator
"""

POM_DIFF = """
   <properties>
     <java.version>21</java.version>
     <camunda.version>7.24.0</camunda.version>      <!-- left behind, now unused -->
   </properties>
 ...
-        <groupId>org.camunda.bpm</groupId>
-        <artifactId>camunda-bom</artifactId>
-        <version>${camunda.version}</version>
+        <groupId>org.operaton.bpm</groupId>
+        <artifactId>operaton-bom</artifactId>
+        <version>1.0.3</version>
 ...
-      <groupId>org.camunda.bpm.springboot</groupId>
-      <artifactId>camunda-bpm-spring-boot-starter-rest</artifactId>
+      <groupId>org.operaton.bpm.springboot</groupId>
+      <artifactId>operaton-bpm-spring-boot-starter-rest</artifactId>
"""

JAVA_DIFF = """
--- a/src/main/java/shop/AuditPlugin.java
+++ b/src/main/java/shop/AuditPlugin.java
-import org.camunda.bpm.engine.impl.cfg.AbstractProcessEnginePlugin;
-import org.camunda.bpm.engine.impl.cfg.ProcessEngineConfigurationImpl;
-import org.camunda.bpm.engine.impl.history.handler.HistoryEventHandler;
+import org.operaton.bpm.engine.impl.cfg.AbstractProcessEnginePlugin;
+import org.operaton.bpm.engine.impl.cfg.ProcessEngineConfigurationImpl;
+import org.operaton.bpm.engine.impl.history.handler.HistoryEventHandler;

--- a/src/main/resources/application.yaml
+++ b/src/main/resources/application.yaml
-camunda.bpm:
+operaton.bpm:
   admin-user:
     id: demo
"""

TEST_ERR = """
$ mvn -q package             # after raising operaton-bom to 2.2.3 and Spring Boot to 4.1.4
[ERROR] src/test/java/shop/OrderProcessTest.java:[7,41]
        package org.operaton.bpm.engine.test.mock does not exist
[ERROR] src/test/java/shop/OrderProcessTest.java:[21,18] cannot find symbol
        symbol: variable Mocks
"""

TEST_ERR_1x = """
$ mvn -q package             # the same code with operaton-bom 1.1.5
[ERROR] OrderProcessTest.java:[5,36] package org.operaton.bpm.engine.test does not exist
[ERROR] OrderProcessTest.java:[6,43] package org.operaton.bpm.engine.test.junit5 does not exist
"""

MOCK_FIX = """
-import org.operaton.bpm.engine.test.mock.Mocks;
+import org.operaton.bpm.engine.impl.mock.Mocks;

<!-- camunda.cfg.xml -->
-<bean class="org.operaton.bpm.engine.test.mock.MockExpressionManager" />
+<bean class="org.operaton.bpm.engine.impl.mock.MockExpressionManager" />
"""

JUNIT_1x = """
<!-- Operaton 1.x: the JUnit 5 extension lives in the engine artifact with a classifier -->
<dependency>
  <groupId>org.operaton.bpm</groupId>
  <artifactId>operaton-engine</artifactId>
  <classifier>junit5</classifier>
  <scope>test</scope>
</dependency>
"""

PREFIX_EXP = """
# Operaton 2.2.3, empty database, application.yaml still with the old prefix:
#   camunda.bpm:
#     admin-user: { id: demo, password: demo }
$ java -jar target/orders-1.0.jar --spring.config.location=file:c7-application.yaml
... Started OrdersApp in 5.9 seconds          # no warning about unknown properties

$ psql -c "select count(*) from act_id_user"
 count
-------
     0                                        # the admin user was never created
"""

GREEN = """
$ mvn package
[INFO] Tests run: 2, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS

$ git diff --stat -- src
 9 files changed, 23 insertions(+), 24 deletions(-)
"""
