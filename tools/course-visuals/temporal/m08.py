from vis import *


def _overlap(pl):
    t = (lambda a, b: a if pl else b)
    X = lambda s: 60 + s * 12
    sk = t('pominięte', 'skipped')
    boxes = [
        (X(0), 46, 300, 46, 'report-…13:07:00Z', t('trwa 25 s', 'runs 25 s'), 'acc'),
        (X(30), 46, 300, 46, 'report-…13:07:30Z', t('trwa 25 s', 'runs 25 s'), 'acc'),
        (X(60), 46, 180, 46, 'report-…13:08:00Z', '', 'acc'),
        (X(10) - 42, 108, 84, 32, sk, '', 'mute'),
        (X(20) - 42, 108, 84, 32, sk, '', 'mute'),
        (X(40) - 42, 108, 84, 32, sk, '', 'mute'),
        (X(50) - 42, 108, 84, 32, sk, '', 'mute'),
    ]
    lines = [('M60 168H960', '', 0, 0, 'noarrow')]
    for s in range(0, 75, 10):
        lines.append((f'M{X(s)} 162V174', f'{s} s', X(s), 192, 'noarrow'))
    return flow(980, 205, boxes, lines,
        t('Harmonogram co 10 sekund z polityką Skip, a workflow trwa 25 sekund. Uruchomienia przypadające na czas trwania poprzedniego są pomijane: po 45 sekundach opis harmonogramu pokazał SkippedOverlap: 2 i jedno działające wykonanie.',
          'A schedule every 10 seconds with the Skip policy, and a workflow that runs for 25 seconds. Actions that fall while the previous run is still going are skipped: after 45 seconds the schedule description showed SkippedOverlap: 2 and one running execution.'))


VIS = [
    (5, 1, _overlap(True), _overlap(False)),
]
