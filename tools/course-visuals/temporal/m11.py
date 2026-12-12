from vis import *


def _pin(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 80, 200, 64, t('Kolejka orders-dep', 'Queue orders-dep'), t('jedna dla obu wersji', 'one for both versions'), 'pri'),
        (330, 20, 270, 64, 'o-pin-1', t('przypięty do shop:1.0', 'pinned to shop:1.0'), ''),
        (330, 140, 270, 64, 'o-pin-2', t('przypięty do shop:2.0 (bieżąca)', 'pinned to shop:2.0 (current)'), ''),
        (700, 20, 240, 64, 'Worker build 1.0', 'charge → sleep → ship', 'acc'),
        (700, 140, 240, 64, 'Worker build 2.0', 'charge → fraudCheck → sleep → ship', 'acc'),
    ]
    lines = [
        ('M222 100L328 56', t('start przed zmianą', 'started before'), 260, 60, 'noarrow'),
        ('M222 124L328 168', t('start po zmianie', 'started after'), 260, 172, 'noarrow'),
        ('M602 52H698', '', 0, 0),
        ('M602 172H698', '', 0, 0),
    ]
    return flow(960, 225, boxes, lines,
        t('Obie wersje workerów nasłuchują na tej samej kolejce, ale serwer kieruje zadania według wersji, do której przypięte jest wykonanie. Workflow zaczęty na 1.0 dokończył się na 1.0 bez fraudCheck i bez łatki w kodzie, a nowy workflow od początku działał na 2.0.',
          'Both worker versions poll the same queue, but the server routes tasks according to the version each execution is pinned to. The workflow started on 1.0 finished on 1.0 without fraudCheck and without any patch in the code, while the new workflow ran on 2.0 from the start.'))


VIS = [
    (5, 1, _pin(True), _pin(False)),
]
