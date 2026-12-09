from vis import *


def _lifecycle(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (10, 110, 140, 52, t('Utworzony', 'Created'), t('token w zadaniu', 'token in the task')),
        (220, 110, 150, 52, t('Aktywowany', 'Activated'), t('u workera, do timeoutu', 'with a worker until timeout'), 'pri'),
        (520, 50, 150, 52, t('Nieudany', 'Failed'), t('retries − 1, odstęp', 'retries − 1, backoff')),
        (520, 120, 150, 52, t('Zakończony', 'Completed'), t('token idzie dalej', 'token moves on'), 'acc'),
        (520, 190, 150, 52, t('Błąd BPMN', 'BPMN error'), t('ścieżka w modelu', 'path in the model')),
        (760, 50, 140, 52, t('Incydent', 'Incident'), 'retries = 0'),
    ]
    lines = [
        ('M150 136H218', '', 0, 0),
        ('M370 136H410V76H518', 'fail', 465, 70),
        ('M370 146H518', 'complete', 465, 140),
        ('M370 156H410V216H518', 'throw error', 465, 210),
        ('M670 76H758', 'retries = 0', 714, 70),
        ('M595 50V24H295V108', t('retries > 0: ponownie do workerów', 'retries > 0: back to the workers'), 445, 17, 'dash'),
        ('M295 162V196H80V164', t('timeout minął', 'timeout passed'), 188, 214, 'dash'),
    ]
    return flow(910, 255, boxes, lines,
        t('Stany joba. Przerywane strzałki to drogi powrotne: po niepowodzeniu z pozostałymi ponowieniami i po upływie timeoutu job znów może dostać dowolny worker, stąd dostarczenie co najmniej raz.',
          'The states of a job. Dashed arrows are the ways back: after a failure with retries left, and after the timeout passes, any worker can get the job again, hence at-least-once delivery.'))


VIS = [
    (1, 2, _lifecycle(True), _lifecycle(False)),
]
