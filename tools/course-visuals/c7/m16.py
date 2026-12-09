from vis import *


def _docker(pl):
    t = (lambda a, b: a if pl else b)
    return term(t('terminal · Camunda Run w Dockerze', 'terminal · Camunda Run in Docker'), f"""$ docker run -d --name camunda -p 8080:8080 \\
~     -e DB_DRIVER=org.postgresql.Driver \\
~     -e DB_URL=jdbc:postgresql://db:5432/camunda \\
~     -e DB_USERNAME=camunda -e DB_PASSWORD=*** -e WAIT_FOR=db:5432 \\
~     camunda/camunda-bpm-platform:run-7.24.0
… 3c1f0a9d2b7e…
$ docker ps --format 'table {{{{.Names}}}}\\t{{{{.Image}}}}\\t{{{{.Status}}}}'
~ NAMES     IMAGE                                      STATUS
> camunda   camunda/camunda-bpm-platform:run-7.24.0    Up 2 minutes
> db        postgres:16                                Up 3 minutes
$ curl -s localhost:8080/engine-rest/engine  # {t('prosty test gotowości', 'a simple readiness check')}
> [{{"name":"default"}}]""",
        t('Run z zewnętrzną bazą PostgreSQL. Bez zmiennych DB_* obraz startuje z bazą H2 w kontenerze, która znika razem z nim. WAIT_FOR wstrzymuje start, dopóki baza nie przyjmuje połączeń.',
          'Run with an external PostgreSQL database. Without the DB_* variables the image starts with an H2 database inside the container, which disappears with it. WAIT_FOR holds the start until the database accepts connections.'))


def _cluster(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (220, 10, 340, 50, 'Ingress', t('sticky sessions dla /camunda', 'sticky sessions for /camunda')),
        (60, 110, 190, 64, 'Pod A', t('silnik + Job Executor', 'engine + Job Executor'), 'pri'),
        (295, 110, 190, 64, 'Pod B', t('silnik + Job Executor', 'engine + Job Executor'), 'pri'),
        (530, 110, 190, 64, 'Pod C', t('silnik + Job Executor', 'engine + Job Executor'), 'pri'),
        (270, 230, 240, 56, 'PostgreSQL', t('jedyny stan klastra', 'the only cluster state'), 'acc'),
    ]
    lines = [
        ('M300 60V80H155V108', '', 0, 0), ('M390 60V108', '', 0, 0), ('M480 60V80H625V108', '', 0, 0),
        ('M155 174V256H268', '', 0, 0), ('M390 174V228', '', 0, 0), ('M625 174V256H512', '', 0, 0),
    ]
    return flow(780, 300, boxes, lines,
        t('Węzły C7 nie wiedzą o sobie nawzajem. Łączy je tylko wspólna baza, więc pod można dodać albo usunąć w każdej chwili; sufitem skalowania jest baza, a nie liczba podów.',
          'C7 nodes do not know about each other. Only the shared database connects them, so a pod can be added or removed at any time; the scaling ceiling is the database, not the number of pods.'))


VIS = [
    (1, 4, _docker(True), _docker(False)),
    (3, -2, _cluster(True), _cluster(False)),
]
