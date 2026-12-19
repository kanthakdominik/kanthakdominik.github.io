RECIPE_HEAD = """
# replace-camunda-with-cibseven.yml (repository cibseven/cibseven-migration), about 2,100 lines
type: specs.openrewrite.org/v1beta/recipe
name: org.cibseven.ReplaceCamundaWithCIBSeven
recipeList:
  - org.openrewrite.maven.RenamePropertyKey:
      oldKey: camunda.version
      newKey: cibseven.version
  - org.openrewrite.maven.ChangePropertyValue:
      key: cibseven.version
      newValue: 2.2.0
  - org.openrewrite.maven.ChangePropertyValue:
      key: spring.version
      newValue: 7.0.6
  - org.openrewrite.maven.ChangeManagedDependencyGroupIdAndArtifactId:
      oldGroupId: org.camunda.bpm
      oldArtifactId: camunda-bom
      newGroupId: org.cibseven.bpm
      newArtifactId: cibseven-bom
  ...
  - org.openrewrite.java.ChangePackage:
      oldPackageName: org.camunda
      newPackageName: org.cibseven
      recursive: true
  - org.openrewrite.text.FindAndReplace:
      find: org\\.camunda(?!\\.feel)
      replace: org.cibseven
      regex: true
      filePattern: '**/*.xml'
"""

RUN_CMD = """
# variant 1: the recipe file straight from the project's GitHub Pages
$ mvn -U org.openrewrite.maven:rewrite-maven-plugin:run \\
    -Drewrite.configLocation=https://cibseven.github.io/cibseven-migration/replace-camunda-with-cibseven.yml \\
    -Drewrite.activeRecipes=org.cibseven.ReplaceCamundaWithCIBSeven

# variant 2: a downloaded copy kept OUTSIDE the project
$ mvn -U org.openrewrite.maven:rewrite-maven-plugin:5.44.0:run \\
    -Drewrite.configLocation=/tmp/replace-camunda-with-cibseven.yml \\
    -Drewrite.activeRecipes=org.cibseven.ReplaceCamundaWithCIBSeven
"""

RUN_LOG = """
[WARNING] Failed to download org.camunda.bpm:camunda-bom:2.2.0 from shop:orders:1.0.
[WARNING] Changes have been made to pom.xml by:
    RenamePropertyKey: {oldKey=camunda.version, newKey=cibseven.version}
    ChangePropertyValue: {key=cibseven.version, newValue=2.2.0}
    ChangeManagedDependencyGroupIdAndArtifactId: {camunda-bom -> org.cibseven.bpm:cibseven-bom}
    ChangeDependencyGroupIdAndArtifactId: {camunda-bpm-spring-boot-starter-rest
        -> org.cibseven.bpm.springboot:cibseven-bpm-spring-boot-starter-rest-4}
    ChangeDependencyGroupIdAndArtifactId: {camunda-bpm-spring-boot-starter-webapp
        -> org.cibseven.bpm.springboot:cibseven-bpm-spring-boot-starter-webapp-4}
    ChangeDependencyGroupIdAndArtifactId: {camunda-bpm-junit5 -> org.cibseven.bpm:cibseven-bpm-junit5}
    ...
[WARNING] Changes have been made to src/main/java/shop/AuditPlugin.java by:
    ChangePackage: {oldPackageName=org.camunda, newPackageName=org.cibseven, recursive=true}
[WARNING] Changes have been made to src/test/resources/camunda.cfg.xml by:
    FindAndReplace: {find=org\\.camunda(?!\\.feel), replace=org.cibseven, regex=true, filePattern=**/*.xml}
[WARNING] Estimate time saved: 40m
[INFO] BUILD SUCCESS
real    0m25.297s

$ git status --short
 M pom.xml
 M src/main/java/shop/AuditPlugin.java
 M src/main/java/shop/CheckStock.java
 M src/main/java/shop/JsonConfigurator.java
 M src/main/java/shop/OrderController.java
 M src/main/java/shop/ShipWorker.java
 M src/test/java/shop/OrderProcessTest.java
 M src/test/resources/camunda.cfg.xml
"""

POM_MARKERS = """
   <properties>
     <java.version>21</java.version>
-    <camunda.version>7.24.0</camunda.version>
+    <cibseven.version>2.2.0</cibseven.version>
   </properties>
 ...
+      <!--~~(org.cibseven.bpm:camunda-bom:2.2.0 failed. Unable to download POM:
+org.cibseven.bpm:camunda-bom:2.2.0. Tried repositories:
+https://repo.maven.apache.org/maven2: HTTP 404)~~>--><dependency>
+        <groupId>org.cibseven.bpm</groupId>
+        <artifactId>cibseven-bom</artifactId>
+        <version>${cibseven.version}</version>
 ...
+    <!--~~(No version provided)~~>--><dependency>
+      <groupId>org.cibseven.bpm.springboot</groupId>
+      <artifactId>cibseven-bpm-spring-boot-starter-rest-4</artifactId>

$ grep -c "~~" pom.xml
9
"""

SELF_REWRITE = """
# the recipe file was copied INTO the project and referenced with ${project.basedir}
$ git diff --stat
 pom.xml                                  |  53 +--
 replace-camunda-with-cibseven.yml        | 746 +++++++++++++++----------------
 src/main/java/shop/AuditPlugin.java      |  10 +-
 ...
[WARNING] Changes have been made to replace-camunda-with-cibseven.yml by:
    FindAndReplace: {find=org\\.camunda(?!\\.feel), replace=org.cibseven, regex=true, filePattern=**/*.{yml,yaml}}
"""

SERVICES = """
$ ls src/main/resources/META-INF/services/
org.camunda.spin.spi.DataFormatConfigurator        # still the old interface name

$ cat src/main/java/shop/JsonConfigurator.java | grep implements
public class JsonConfigurator implements DataFormatConfigurator<JacksonJsonDataFormat>
#                                        ^ now org.cibseven.spin.spi.DataFormatConfigurator

$ java -jar target/orders-1.0.jar | grep -c "JSON configurator applied"
0
$ git mv src/main/resources/META-INF/services/org.camunda.spin.spi.DataFormatConfigurator \\
         src/main/resources/META-INF/services/org.cibseven.spin.spi.DataFormatConfigurator
$ java -jar target/orders-1.0.jar | grep "JSON configurator applied"
JSON configurator applied
"""

JWT = """
$ java -jar target/orders-1.0.jar          # CIB seven 2.2.0 with the webapp starter
Caused by: org.springframework.beans.factory.BeanCreationException:
  Error creating bean with name 'baseUserProvider': Invocation of init method failed
Caused by: java.lang.IllegalArgumentException:
  Secret must be at least 155 characters long and a base64 decodable string

# application.yaml
cibseven.webclient.authentication.jwtSecret: ${JWT_SECRET}

$ JWT_SECRET=$(head -c 160 /dev/urandom | base64 -w0) java -jar target/orders-1.0.jar
... Started OrdersApp in 7.244 seconds (process running for 7.702)
"""

SIZES = """
$ ls -l target/orders-1.0.jar        # the same application, four engines
 59.5 MB   Camunda 7.24.0
 69.5 MB   Operaton 2.2.3
117.9 MB   CIB seven 2.2.0
 98.3 MB   CIB seven 3.0.0
"""

GREEN = """
$ git diff --stat HEAD -- pom.xml src     # manual fixes on top of the "recipe output" commit
 pom.xml                                            | 21 ++++++-----
 ...> org.cibseven.spin.spi.DataFormatConfigurator} |  0
 src/main/resources/application.yaml                |  1 +
$ mvn package
[INFO] Tests run: 2, Failures: 0, Errors: 0, Skipped: 0
$ curl -s localhost:8080/engine-rest/version
{"version":"2.2.0"}
"""
