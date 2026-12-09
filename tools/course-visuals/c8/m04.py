from vis import *


def _versions(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 30, 190, 64, 'order · v1', t('wdrożona 3 marca', 'deployed 3 March')),
        (20, 140, 190, 64, 'order · v2', t('wdrożona 10 marca', 'deployed 10 March'), 'acc'),
        (300, 30, 210, 64, t('Instancje sprzed 10 marca', 'Instances started before 10 March'), t('zostają na v1 do końca', 'stay on v1 until they end')),
        (300, 140, 210, 64, t('Nowe instancje', 'New instances'), t('startują na najnowszej, v2', 'start on the latest, v2')),
        (600, 85, 180, 64, t('Migracja instancji', 'Instance migration'), t('opcjonalnie, v1 → v2', 'optional, v1 → v2'), 'pri'),
    ]
    lines = [
        ('M210 62H298', '', 0, 0),
        ('M210 172H298', '', 0, 0),
        ('M510 62H560V105H598', '', 0, 0, 'dash'),
        ('M598 128H560V172H512', '', 0, 0, 'dash'),
        ('M115 94V138', t('nowe wdrożenie', 'new deployment'), 175, 121),
    ]
    return flow(800, 225, boxes, lines,
        t('Wdrożenie zmienionego modelu tworzy wersję v2, ale nie rusza instancji w toku. Przeniesienie ich na nową wersję to osobna, świadoma decyzja (moduł 18).',
          'Deploying a changed model creates version v2 but leaves running instances alone. Moving them to the new version is a separate, deliberate decision (module 18).'))


VIS = [
    (5, 1, _versions(True), _versions(False)),
]
