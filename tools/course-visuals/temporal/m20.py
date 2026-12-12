from vis import *


def _ha(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 40, 170, 60, t('Workery', 'Workers'), t('region A', 'region A'), ''),
        (20, 180, 170, 60, t('Workery', 'Workers'), t('region B', 'region B'), ''),
        (260, 110, 200, 60, t('Adres przestrzeni', 'Namespace endpoint'), 'ns.acct.tmprl.cloud', 'pri'),
        (540, 40, 190, 60, t('Region aktywny', 'Active region'), t('3 strefy dostępności', '3 availability zones'), 'acc'),
        (540, 180, 190, 60, t('Replika', 'Replica'), t('przejmuje przy awarii', 'takes over on outage'), 'mute'),
    ]
    lines = [
        ('M192 70L258 125', '', 0, 0),
        ('M192 210L258 155', '', 0, 0),
        ('M462 130L538 75', 'DNS', 500, 92),
        ('M462 150L538 205', '', 0, 0, 'dash'),
        ('M635 102V178', t('asynchronicznie', 'asynchronously'), 700, 145, 'dash'),
    ]
    return flow(750, 260, boxes, lines,
        t('Klienci i workery łączą się zawsze z adresem przestrzeni nazw. Replika dostaje stan asynchronicznie (RPO poniżej minuty), a przy awarii DNS kieruje ruch do niej (RTO 20 minut). Workery i ich zależności muszą przetrwać awarię regionu same.',
          'Clients and workers always connect to the namespace endpoint. The replica receives state asynchronously (RPO under a minute), and on an outage DNS routes traffic to it (RTO 20 minutes). Workers and their dependencies must survive a regional outage on their own.'))


VIS = [
    (5, 1, _ha(True), _ha(False)),
]
