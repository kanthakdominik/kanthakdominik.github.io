from vis import *


def _layouts(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 30, 300, 250, '', '', 'mute'),
        (40, 60, 120, 56, t('Usługa A', 'Service A'), t('silnik + procesy', 'engine + processes'), 'pri'),
        (180, 60, 120, 56, t('Usługa B', 'Service B'), t('silnik + procesy', 'engine + processes'), 'pri'),
        (110, 140, 120, 40, 'Kafka', t('zdarzenia', 'events'), ''),
        (40, 210, 120, 50, 'Data Index', 'GraphQL', 'acc'),
        (180, 210, 120, 50, 'Jobs Service', t('timery', 'timers'), 'acc'),
        (360, 30, 300, 250, '', '', 'mute'),
        (390, 60, 240, 120, '', '', 'pri'),
        (410, 100, 95, 44, 'Data Index', t('dodatek', 'add-on'), 'acc'),
        (515, 100, 95, 44, 'Jobs', t('dodatek', 'add-on'), 'acc'),
        (450, 215, 120, 45, 'PostgreSQL', t('jedna baza', 'one database'), ''),
    ]
    lines = [
        ('M100 118L150 138', '', 0, 0),
        ('M240 118L190 138', '', 0, 0),
        ('M150 182L100 208', '', 0, 0),
        ('M280 208L280 118', '', 0, 0, 'dash'),
        ('M510 182V213', '', 0, 0),
    ]
    extra = (f'<text x="36" y="50" class="mu">{t("Układ rozproszony", "Distributed layout")}</text>'
             f'<text x="376" y="50" class="mu">{t("Układ kompaktowy", "Compact layout")}</text>'
             f'<text x="510" y="82" text-anchor="middle" font-weight="600">{t("Usługa procesowa", "Process service")}</text>')
    return flow(680, 300, boxes, lines,
        t('Po lewej każda usługa procesowa publikuje zdarzenia, z których jeden Data Index buduje widok wszystkich instancji, a Jobs Service wywołuje usługi z powrotem (linia przerywana), gdy timer nadejdzie. Po prawej oba elementy są dodatkami w jednej usłudze, która korzysta z jednej bazy.',
          'On the left each process service publishes events, from which a single Data Index builds a view of all instances, and Jobs Service calls services back (dashed line) when a timer fires. On the right both are add-ons in one service that uses one database.'),
        extra=extra)


VIS = [
    (4, 2, _layouts(True), _layouts(False)),
]
