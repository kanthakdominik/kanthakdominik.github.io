from vis import *


def _life(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (40, 50, 150, 60, 'Ready', t('czeka na przejęcie', 'waiting to be claimed')),
        (320, 50, 150, 60, 'Reserved', t('ma właściciela', 'has an owner'), 'acc'),
        (600, 50, 140, 60, 'Completed', t('wyniki w procesie', 'results in the process'), 'pri'),
        (200, 175, 400, 56, 'Obsolete / Error', t('skip → Obsolete, fail → Error; proces idzie dalej', 'skip → Obsolete, fail → Error; the process moves on'), 'mute'),
    ]
    lines = [
        ('M190 68H318', 'claim', 255, 60),
        ('M320 94H192', 'release, reassign', 255, 112),
        ('M470 80H598', 'complete', 535, 72),
        ('M115 110V203H198', 'skip, fail', 82, 160),
        ('M395 110V173', 'skip, fail', 440, 150),
        ('M85 50V22H145V48', 'reassign', 115, 15),
    ]
    return flow(760, 245, boxes, lines,
                cap=t('Domyślny cykl życia zadania w Apache KIE 10.2. Zadanie z kilkoma kandydatami zaczyna w stanie Ready, z jedną osobą w ActorId od razu w Reserved. Zakończyć można tylko zadanie przejęte.',
                      'The default task life cycle in Apache KIE 10.2. A task with several candidates starts in Ready, one with a single person in ActorId goes straight to Reserved. Only a claimed task can be completed.'))


VIS = [
    (3, 1, _life(True), _life(False)),
]
