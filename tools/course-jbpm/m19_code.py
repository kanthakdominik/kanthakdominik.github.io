import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


OPEN = """
# no security extension, no credentials
$ curl -s -o /dev/null -w "%{http_code}\\n" -X POST -H 'Content-Type: application/json' \\
    localhost:8080/payment -d '{"amount":5000}'
201

# whoever you claim to be in the query string
$ curl -s "localhost:8080/usertasks/instance?user=x&group=ops"
# -> 1 task, status Ready

$ curl -s -X POST -H 'Content-Type: application/json' \\
    "localhost:8080/usertasks/instance/$T/transition?user=olek&group=ops" -d '{"transitionId":"claim"}'
# -> status Reserved, actualOwner olek

$ curl -s -o /dev/null -w "complete %{http_code}\\n" -X POST -H 'Content-Type: application/json' \\
    "localhost:8080/usertasks/instance/$T/transition?user=olek&group=ops" \\
    -d '{"transitionId":"complete","data":{"decision":"approved"}}'
complete 200
"""

REALM = """
{
  "realm": "kogito",
  "enabled": true,
  "roles": { "realm": [ { "name": "clerk" }, { "name": "ops" }, { "name": "admin" } ] },
  "clients": [
    { "clientId": "kogito-app", "publicClient": false, "secret": "secret",
      "directAccessGrantsEnabled": true, "redirectUris": ["*"], "webOrigins": ["*"] }
  ],
  "users": [
    { "username": "anna", "credentials": [ { "type": "password", "value": "anna" } ], "realmRoles": ["clerk"] },
    { "username": "olek", "credentials": [ { "type": "password", "value": "olek" } ], "realmRoles": ["ops"] },
    { "username": "admin", "credentials": [ { "type": "password", "value": "admin" } ], "realmRoles": ["admin"] }
  ]
}
"""

KC_RUN = """
$ docker run -d --name kkc -p 8281:8080 \\
    -e KC_BOOTSTRAP_ADMIN_USERNAME=kcadmin -e KC_BOOTSTRAP_ADMIN_PASSWORD=kcadmin \\
    -v $PWD/keycloak:/opt/keycloak/data/import \\
    keycloak/keycloak:26.4 start-dev --import-realm
... Keycloak 26.4.7 on JVM (powered by Quarkus 3.27.1) started in 11.328s. Listening on: http://0.0.0.0:8080
"""

POM_OIDC = """
<dependency>
  <groupId>io.quarkus</groupId>
  <artifactId>quarkus-oidc</artifactId>
</dependency>
"""

PROPS_OIDC = """
quarkus.oidc.auth-server-url=http://localhost:8281/realms/kogito
quarkus.oidc.client-id=kogito-app
quarkus.oidc.credentials.secret=secret
quarkus.oidc.application-type=service

quarkus.http.auth.permission.all.paths=/*
quarkus.http.auth.permission.all.policy=authenticated
quarkus.http.auth.permission.probes.paths=/q/health/*
quarkus.http.auth.permission.probes.policy=permit
"""

TOK = """
#!/bin/sh
# tok.sh: gets an access token for user $1 (password = user name in the course realm)
curl -s -X POST localhost:8281/realms/kogito/protocol/openid-connect/token \\
  -d grant_type=password -d client_id=kogito-app -d client_secret=secret \\
  -d username=$1 -d password=$1 | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])'
"""

TOKEN_CLAIMS = """
{'iss': 'http://localhost:8281/realms/kogito', 'preferred_username': 'anna',
 'realm_access': {'roles': ['clerk']}, 'azp': 'kogito-app', 'exp': 1797496812, 'iat': 1797496512}
"""

OIDC_RUN = """
$ ANNA=$(./tok.sh anna)
anon start 401
health anon 200
garbage token 401
$ curl -s -H "Authorization: Bearer $ANNA" -X POST -H 'Content-Type: application/json' \\
    localhost:8080/payment -d '{"amount":5000}'
{"id":"4e3ecb67-a5e4-4201-8d63-fbe800cc775a","amount":5000.0,"decision":null,"paid":false,"status":null}
"""

IMPOSTOR = """
# OIDC on, kogito.security.auth.enabled not set (default false)
$ curl -s -H "Authorization: Bearer $ANNA" "localhost:8080/usertasks/instance"
[]
$ curl -s -H "Authorization: Bearer $ANNA" "localhost:8080/usertasks/instance?user=olek&group=ops"
# -> 1 task
anna claim as olek: Reserved olek
anna complete as olek 200
"""

PROPS_AUTH = """
kogito.security.auth.enabled=true
"""

AUTH_ON = """
# kogito.security.auth.enabled=true
$ curl -s -H "Authorization: Bearer $ANNA" "localhost:8080/usertasks/instance?user=olek&group=ops"
[]
$ curl -s -H "Authorization: Bearer $OLEK" "localhost:8080/usertasks/instance"
# -> 1 task (role ops from the token = group ops of the task)

$ curl -s -H "Authorization: Bearer $ANNA" -X POST -H 'Content-Type: application/json' \\
    "localhost:8080/usertasks/instance/$T/transition?user=olek&group=ops" -d '{"transitionId":"claim"}'
{"message":"user anna with roles [clerk] not authorized to perform an operation on user task dc718468-02b9-4404-8923-9dd1bfa191bc"}
anna GET task 200

$ curl -s -H "Authorization: Bearer $OLEK" -X POST -H 'Content-Type: application/json' \\
    "localhost:8080/usertasks/instance/$T/transition" -d '{"transitionId":"claim"}'
# -> status Reserved, actualOwner olek
"""

OLD_API = """
$ curl -s -H "Authorization: Bearer $ANNA" "localhost:8080/payment/$I/tasks?user=olek&group=ops"
[]
$ curl -s -H "Authorization: Bearer $ANNA" -X POST -H 'Content-Type: application/json' \\
    "localhost:8080/payment/$I/ManualCheck/$W?user=olek&group=ops" -d '{"decision":"approved"}'
{"message":"this work item 9bb84b1c-5458-4939-8d74-b6ac4c54676d is not allows by this owner null or ops"}
"""

STILL_OPEN = """
anna DELETE instance 200
anna management abort 200
$ curl -s -H "Authorization: Bearer $OLEK" localhost:8080/payment
[{"id":"7fe3a590-055d-4f0f-bdc1-70dd97941579","amount":4200.0,"decision":null,"paid":false,"status":null}]
"""

PROPS_ROLES = """
kogito.security.auth.impersonation.allowed-for-roles=admin

quarkus.http.auth.policy.admin-only.roles-allowed=admin
quarkus.http.auth.permission.management.paths=/management/*
quarkus.http.auth.permission.management.policy=admin-only
quarkus.http.auth.permission.abort.paths=/payment/*
quarkus.http.auth.permission.abort.methods=DELETE
quarkus.http.auth.permission.abort.policy=admin-only
"""

METHOD_TRAP = """
$ curl -s -i -H "Authorization: Bearer $ANNA" -X POST -H 'Content-Type: application/json' \\
    localhost:8080/payment -d '{"amount":7000}' | head -1
HTTP/1.1 403 Forbidden
$ curl -s -i -H "Authorization: Bearer $ANNA" localhost:8080/payment | head -1
HTTP/1.1 403 Forbidden
"""

PROPS_FIX = """
quarkus.http.auth.permission.payment.paths=/payment/*
quarkus.http.auth.permission.payment.methods=GET,POST,PUT,PATCH
quarkus.http.auth.permission.payment.policy=authenticated
"""

ROLES_RUN = """
anna started 3fea6b0e-ab12-463a-be9a-2497d95b2122
anna DELETE 403
anna management 403
admin management 200   ["payment"]
admin own list: 0
admin impersonating olek: 1
admin claim as olek: Reserved olek
anna impersonation: []   (200)
admin DELETE 200
"""
