from vis import *


def _can(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 20, 940, 150, '', '', 'mute'),
        (50, 60, 240, 70, 'run 01a26a62', t('miesiące 1–3, 20 zdarzeń', 'months 1–3, 20 events'), 'acc'),
        (370, 60, 240, 70, 'run a8a9ba85', t('miesiące 4–6, 20 zdarzeń', 'months 4–6, 20 events'), 'acc'),
        (690, 60, 240, 70, t('run 3 (ostatni)', 'run 3 (last)'), t('miesiąc 7, sygnał cancel', 'month 7, cancel signal'), 'pri'),
    ]
    lines = [
        ('M490 42h0', t('jeden identyfikator workflow: sub-anna', 'one workflow id: sub-anna'), 490, 46, 'noarrow'),
        ('M292 95H368', '', 0, 0),
        ('M612 95H688', '', 0, 0),
        ('M330 150h0', 'Sub(month=3, billed=90)', 330, 156, 'noarrow'),
        ('M650 150h0', 'Sub(month=6, billed=180)', 650, 156, 'noarrow'),
    ]
    return flow(980, 190, boxes, lines,
        t('Każdy przebieg kończy się zdarzeniem WorkflowExecutionContinuedAsNew i przekazuje stan jako argument następnemu. Następny przebieg ma ten sam identyfikator workflow, nowy runId i pustą historię, więc historia żadnego przebiegu nie rośnie bez końca.',
          'Each run ends with a WorkflowExecutionContinuedAsNew event and hands its state to the next one as an argument. The next run has the same workflow id, a new runId and an empty history, so no run\'s history grows without limit.'))


VIS = [
    (4, 1, _can(True), _can(False)),
]
