from vis import *


def _timeline(pl):
    t = (lambda a, b: a if pl else b)
    X = lambda s: 70 + s * 80
    boxes = [
        (X(0) - 55, 20, 110, 46, t('Start', 'Start'), t('zadanie Ready', 'task Ready')),
        (X(2) - 65, 20, 130, 46, t('Przypomnienie 1', 'Reminder 1'), ''),
        (X(4) - 65, 20, 130, 46, t('Przypomnienie 2', 'Reminder 2'), ''),
        (X(6) - 65, 20, 130, 46, t('Przypomnienie 3', 'Reminder 3'), ''),
        (X(7) - 50, 168, 140, 50, t('Eskalacja', 'Escalation'), t('zadanie anulowane', 'task cancelled'), 'acc'),
        (X(4) - 75, 168, 150, 50, t('Przekazanie', 'Reassignment'), t('boss, Reserved', 'boss, Reserved'), 'pri'),
    ]
    lines = [('M30 115H700', '', 0, 0, 'noarrow')]
    for s in range(8):
        lines.append((f'M{X(s)} 109V121', '', 0, 0, 'noarrow'))
        lines.append((f'M{X(s)} 121V121', f'{s} s', X(s), 138, 'noarrow'))
    for s in (2, 4, 6):
        lines.append((f'M{X(s)} 109V68', '', 0, 0))
    lines.append((f'M{X(4)} 145V166', '', 0, 0))
    lines.append((f'M{X(7)} 145V166', '', 0, 0))
    return flow(760, 230, boxes, lines,
                cap=t('Przebieg faktury, której nikt nie opłacił. Nieprzerywający timer R/PT2S wysyła przypomnienia, termin zadania NotStartedReassign po 4 s przekazuje je szefowi, a przerywający timer PT7S kończy zadanie i zatrzymuje cykl przypomnień.',
                      'The run of an invoice nobody paid. The non-interrupting R/PT2S timer sends reminders, the NotStartedReassign task deadline hands the task to the boss after 4 s, and the interrupting PT7S timer ends the task and stops the reminder cycle.'))


VIS = [
    (1, 4, _timeline(True), _timeline(False)),
]
