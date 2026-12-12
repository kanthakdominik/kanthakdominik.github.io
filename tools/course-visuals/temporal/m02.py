from vis import *


def _arch(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 20, 250, 250, '', '', 'mute'),
        (40, 60, 210, 56, t('Klient', 'Client'), t('start, sygnał, wynik', 'start, signal, result'), 'pri'),
        (40, 140, 210, 56, 'Worker 1', t('kod workflow i aktywności', 'workflow and activity code'), 'acc'),
        (40, 205, 210, 50, 'Worker 2', t('ta sama aplikacja', 'the same application'), 'acc'),
        (380, 20, 330, 250, '', '', 'mute'),
        (400, 60, 140, 56, 'Frontend', 'gRPC :7233', 'pri'),
        (560, 60, 130, 56, 'History', t('stan, timery', 'state, timers')),
        (400, 150, 140, 56, 'Matching', t('kolejki zadań', 'task queues')),
        (560, 150, 130, 56, 'Worker', t('wewnętrzna', 'internal'), 'mute'),
        (780, 60, 170, 56, 'Persistence', 'PostgreSQL / MySQL', ''),
        (780, 150, 170, 56, 'Visibility', t('SQL lub Elasticsearch', 'SQL or Elasticsearch'), ''),
    ]
    lines = [
        ('M145 40h0', t('Twoja aplikacja', 'Your application'), 145, 44, 'noarrow'),
        ('M545 40h0', t('Serwer Temporal', 'Temporal server'), 545, 44, 'noarrow'),
        ('M252 88H398', 'gRPC', 325, 80),
        ('M252 168H370V102H398', 'long poll', 310, 160),
        ('M542 88H558', '', 0, 0),
        ('M625 118V138H470V148', '', 0, 0),
        ('M692 88H778', '', 0, 0),
        ('M692 100L778 170', '', 0, 0),
    ]
    return flow(970, 290, boxes, lines,
        t('Klient i workery łączą się tylko z usługą Frontend. History zmienia stan wykonań i przekazuje zadania do Matching, skąd odbierają je workery. Serwer nigdy nie łączy się z Twoją aplikacją.',
          'The client and workers only connect to the Frontend service. History changes execution state and passes tasks to Matching, where workers pick them up. The server never connects to your application.'))


VIS = [
    (1, 2, _arch(True), _arch(False)),
]
