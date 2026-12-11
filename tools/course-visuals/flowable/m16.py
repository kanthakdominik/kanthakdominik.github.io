from vis import *


def _clean(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 50, 170, 60, 'bpmn-history-cleanup', t('timer, codziennie 01:00', 'timer, daily 01:00'), 'pri'),
        (250, 50, 190, 60, t('Partia', 'Batch'), 'historicProcessDelete'),
        (500, 50, 170, 60, t('Joby', 'Jobs'), t('po kawałku', 'piece by piece')),
        (720, 50, 120, 60, 'ACT_HI_*', t('mniej wierszy', 'fewer rows'), 'acc'),
        (250, 160, 420, 50, t('Zakończone dawniej niż history-cleaning-after', 'Finished longer ago than history-cleaning-after'), t('trwające instancje zostają', 'running instances stay'), 'mute'),
    ]
    lines = [
        ('M192 80H248', '', 0, 0),
        ('M442 80H498', '', 0, 0),
        ('M672 80H718', '', 0, 0),
        ('M345 158V112', t('wybór', 'selection'), 380, 140, 'dash'),
    ]
    return flow(860, 230, boxes, lines,
        t('Wbudowane czyszczenie historii: timer tworzy partię, a usuwanie wykonują zwykłe joby asynchroniczne.',
          'The built-in history cleanup: a timer creates a batch, and ordinary asynchronous jobs do the deleting.'))


VIS = [
    (5, 2, _clean(True), _clean(False)),
]
