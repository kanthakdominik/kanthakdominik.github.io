from vis import *


def _strategies(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 40, 170, 56, t('Test', 'Test'), 'startProcessInstance…', 'acc'),
        (250, 20, 250, 96, '', '', 'mute'),
        (265, 40, 220, 56, t('Wykonawca wyłączony', 'Executor off'), 'moveTimer… + executeJob', 'pri'),
        (250, 150, 250, 96, '', '', 'mute'),
        (265, 170, 220, 56, t('Wykonawca włączony', 'Executor on'), t('zegar +49 h, JobTestHelper', 'clock +49 h, JobTestHelper')),
        (580, 40, 260, 56, t('szybko i deterministycznie', 'fast and deterministic'), t('logika ścieżek', 'path logic'), 'acc'),
        (580, 170, 260, 56, t('jak w produkcji', 'as in production'), t('wątki, transakcje, ponowienia', 'threads, transactions, retries')),
    ]
    lines = [
        ('M192 68H263', '', 0, 0),
        ('M105 98V198H263', '', 0, 0),
        ('M487 68H578', '', 0, 0),
        ('M487 198H578', '', 0, 0),
    ]
    return flow(860, 260, boxes, lines,
        t('Dwie strategie dla timerów i jobów asynchronicznych. Większość testów ścieżek używa górnej, kilka testów integracyjnych dolnej.',
          'Two strategies for timers and asynchronous jobs. Most path tests use the upper one, a few integration tests the lower one.'))


def _adapter(pl):
    t = (lambda a, b: a if pl else b)
    A, R, P = t('Test', 'Test'), 'Event Registry', t('Instancja', 'Instance')
    return seq([A, R, P], [
        (A, R, 'testAdapter.send(orderPaid ORD-99)', False),
        (R, A, t('brak pasującej subskrypcji', 'no matching subscription'), True),
        (A, R, 'testAdapter.send(orderPaid ORD-20)', False),
        (R, P, t('korelacja orderId, paidAmount = 49.9', 'correlation orderId, paidAmount = 49.9'), False),
    ], t('Adapter testowy zastępuje Kafkę. Reszta drogi zdarzenia, od odczytu JSON do korelacji, działa tak samo jak w produkcji.',
         'The test adapter replaces Kafka. The rest of the event path, from reading the JSON to correlation, works as in production.'), colw=290)


VIS = [
    (5, 3, _strategies(True), _strategies(False)),
    (6, 7, _adapter(True), _adapter(False)),
]
