CENTRAL = """
$ curl -s https://repo1.maven.org/maven2/org/camunda/bpm/camunda-engine/maven-metadata.xml
    <release>7.24.0</release>
      ...
      <version>7.23.0</version>
      <version>7.24.0-alpha1</version>
      <version>7.24.0-alpha2</version>
      <version>7.24.0-alpha3</version>
      <version>7.24.0</version>
    <lastUpdated>20251014065747</lastUpdated>
"""

FORKS_CENTRAL = """
$ curl -s .../org/operaton/bpm/operaton-engine/maven-metadata.xml | grep version
      <version>1.1.5</version>
      ...
      <version>2.2.2</version>
      <version>2.2.3</version>
      <version>2.3.0-M1</version>

$ curl -s .../org/cibseven/bpm/cibseven-engine/maven-metadata.xml | grep version
      <version>1.1.0</version>
      <version>2.0.0</version>
      <version>2.1.0</version>
      <version>2.2.0</version>
      <version>3.0.0</version>
"""

SAME_DB = """
# the same PostgreSQL database, first used by Camunda 7.24.0, now by Operaton 1.1.5
$ curl -s localhost:8080/engine-rest/version
{"version":"1.1.5"}

$ curl -s "localhost:8080/engine-rest/process-definition?key=order"
order:1:c138581b-fbba-11f1-9d8d-02fc00000001   version 1   historyTimeToLive 180

$ psql -c "select version_ from act_ge_schema_log"
 version_
----------
 7.24.0

$ psql -c "select name_ from act_ge_property where name_ like '%installation.id'"
 camunda.installation.id
 operaton.installation.id
"""
