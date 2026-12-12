from vis import *


def _app(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 20, 300, 272, '', '', 'mute'),
        (40, 36, 260, 62, 'OrderController', t('REST: start, sygnał, zapytanie', 'REST: start, signal, query'), ''),
        (40, 116, 260, 74, 'orders-worker', 'OrderWorkflowImpl, ShippingActivitiesImpl · 50 / 20', 'acc'),
        (40, 208, 260, 66, 'payments-worker', t('bean paymentActivities · 5 naraz', 'bean paymentActivities · 5 at once'), 'acc'),
        (680, 36, 260, 62, 'Temporal Server', 'localhost:7233', 'mute'),
        (680, 116, 260, 74, t('Kolejka orders', 'Queue orders'), t('zadania workflow i Ship', 'workflow tasks and Ship'), 'pri'),
        (680, 208, 260, 66, t('Kolejka payments', 'Queue payments'), t('Charge, limit 10/s', 'Charge, limit 10/s'), 'pri'),
    ]
    lines = [
        ('M302 67H678', t('WorkflowClient (gRPC)', 'WorkflowClient (gRPC)'), 490, 59),
        ('M302 153H678', t('pobiera zadania', 'polls tasks'), 490, 145, 'noarrow'),
        ('M302 241H678', t('pobiera zadania', 'polls tasks'), 490, 233, 'noarrow'),
    ]
    extra = f'<text class="mu" x="170" y="310" text-anchor="middle">{t("jedna aplikacja Spring Boot", "one Spring Boot application")}</text>'
    return flow(960, 322, boxes, lines,
        t('Jedna aplikacja zawiera kontroler, który jest tylko klientem, i dwa workery z YAML. Każdy worker pobiera zadania z własnej kolejki i ma własne limity, więc wolna bramka płatności nie zabiera miejsc zamówieniom. Workflow z kolejki orders zleca Charge na kolejkę payments przez setTaskQueue w opcjach aktywności.',
          'One application holds a controller, which is only a client, and two workers from YAML. Each worker polls its own queue and has its own limits, so a slow payment gateway does not take slots from orders. The workflow on the orders queue sends Charge to the payments queue through setTaskQueue in the activity options.'), extra=extra)


VIS = [
    (2, 2, _app(True), _app(False)),
]
