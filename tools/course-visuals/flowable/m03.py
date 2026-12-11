from vis import *


def _up(pl):
    t = (lambda a, b: a if pl else b)
    return term('flowable-local', f"""
$ docker compose up -d  # {t('baza i serwer REST', 'database and REST server')}
> Container flowable-local-postgres-1  Healthy
> Container flowable-local-flowable-rest-1  Started
$ docker compose logs flowable-rest | grep Started
Started FlowableRestApplication in 6.197 seconds
$ curl -u rest-admin:test localhost:8080/flowable-rest/service/management/engine
> {{"name":"default","version":"8.0.0","resourceUrl":null,"exception":null}}
""", t('Serwer startuje po kilku sekundach od zdrowej bazy. Zapytanie o silnik to najprostszy sposób, żeby sprawdzić, że działa i w jakiej wersji.',
       'The server starts a few seconds after the database is healthy. Asking for the engine is the simplest way to check that it works and which version it is.'))


def _dock(pl):
    t = (lambda a, b: a if pl else b)
    return dock(t('Kontenery projektu flowable-local', 'Containers of the flowable-local project'),
                [t('Nazwa', 'Name'), t('Obraz', 'Image'), 'Status', t('Port', 'Port')],
                [['flowable-rest-1', 'flowable/flowable-rest:8.0.0', '@run Up', '8080:8080'],
                 ['postgres-1', 'postgres:17-alpine', '@run Up (healthy)', '5432:5432']],
                t('Dwa kontenery: serwer REST z silnikami Flowable i PostgreSQL z bazami flowable i orders.',
                  'Two containers: the REST server with the Flowable engines, and PostgreSQL with the flowable and orders databases.'))


def _rest(pl):
    t = (lambda a, b: a if pl else b)
    return term('flowable-local', f"""
$ B=localhost:8080/flowable-rest/service
$ curl -u rest-admin:test -F file=@hello.bpmn20.xml $B/repository/deployments  # 1
> 201 Created · {t('definicja', 'definition')} hello:1
$ curl -u rest-admin:test -H 'Content-Type: application/json' \\
~     -d '{{"processDefinitionKey":"hello","businessKey":"ORD-1001",
~          "variables":[{{"name":"amount","value":120}}]}}' $B/runtime/process-instances  # 2
> 201 Created · "businessKey":"ORD-1001","ended":false
$ curl -u rest-admin:test "$B/runtime/tasks?processInstanceId=$PI"  # 3
> "total":1 · "name":"Approve the order","assignee":null
$ curl -u rest-admin:test -d '{{"action":"complete"}}' \\
~     -H 'Content-Type: application/json' $B/runtime/tasks/$TASK  # 4
> 200 OK
$ curl -u rest-admin:test $B/history/historic-process-instances/$PI  # 5
> "endActivityId":"end","durationInMillis":421
""", t('Cały cykl życia instancji w pięciu wywołaniach. Odpowiedzi są skrócone do najważniejszych pól; numery odpowiadają krokom z listy powyżej.',
       'The whole life cycle of an instance in five calls. Responses are shortened to the key fields; the numbers match the steps in the list above.'))


VIS = [
    (2, 6, _up(True), _up(False)),
    (2, 6, _dock(True), _dock(False)),
    (3, 5, _rest(True), _rest(False)),
]
