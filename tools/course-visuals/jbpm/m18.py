from vis import *


def _mon(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 70, 200, 80, 'payment-ops', t('kontener, limit 512 MB', 'container, 512 MB limit'), 'pri'),
        (300, 10, 170, 50, 'Kubernetes', '/q/health/live, /ready', 'mute'),
        (300, 85, 170, 50, 'Prometheus', t('co 5 s: /q/metrics', 'every 5 s: /q/metrics'), 'acc'),
        (300, 160, 170, 50, t('System logów', 'Log system'), 'JSON + processInstanceId', 'mute'),
        (550, 85, 170, 50, 'Grafana', t('dashboardy z budowania', 'dashboards from the build'), ''),
    ]
    lines = [
        ('M298 35H120V68', t('sondy', 'probes'), 210, 28, ''),
        ('M298 110H222', t('pobiera', 'scrapes'), 258, 103, ''),
        ('M222 135C260 135 260 185 298 185', t('stdout', 'stdout'), 258, 175, ''),
        ('M548 110H472', t('zapytania', 'queries'), 510, 103, ''),
    ]
    return flow(740, 225, boxes, lines,
                cap=t('Trzy sygnały z jednej usługi. Orkiestrator pyta o zdrowie, Prometheus sam pobiera metryki, a logi idą na standardowe wyjście kontenera. Dashboardy Grafany dodatek generuje podczas budowania usługi.',
                      'Three signals from one service. The orchestrator asks about health, Prometheus pulls the metrics itself, and logs go to the container standard output. The addon generates the Grafana dashboards while the service is built.'))


VIS = [
    (4, 2, _mon(True), _mon(False)),
]
