from vis import *


def _cluster(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 110, 170, 60, t('Klienci i workery', 'Clients and workers'), '', ''),
        (250, 110, 170, 60, 'frontend', ':7233', 'pri'),
        (480, 30, 200, 60, 'history ×2', t('16 shardów: 9 + 7', '16 shards: 9 + 7'), 'acc'),
        (480, 190, 200, 60, 'matching', t('kolejki zadań', 'task queues'), 'acc'),
        (250, 270, 170, 50, 'worker', t('workflow systemowe', 'system workflows'), ''),
        (760, 110, 180, 60, 'PostgreSQL', 'temporal + temporal_visibility', 'mute'),
    ]
    lines = [
        ('M192 140H248', '', 0, 0),
        ('M422 130L478 70', '', 0, 0),
        ('M422 150L478 210', '', 0, 0),
        ('M580 92V188', '', 0, 0, 'noarrow dash'),
        ('M682 60L758 125', '', 0, 0),
        ('M682 220L758 155', '', 0, 0),
        ('M335 172V268', '', 0, 0, 'noarrow dash'),
    ]
    return flow(960, 335, boxes, lines,
        t('Klaster z modułu: frontend przyjmuje wywołania i kieruje je do history (stan, timery) i matching (kolejki). Wszystkie usługi zapisują się w tej samej bazie, dzięki czemu znajdują się nawzajem bez konfiguracji adresów.',
          'The cluster from this module: frontend accepts calls and routes them to history (state, timers) and matching (queues). All services register in the same database, which is how they find each other without address configuration.'))


VIS = [
    (1, 3, _cluster(True), _cluster(False)),
]
