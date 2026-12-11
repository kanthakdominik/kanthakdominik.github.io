from vis import *


def _plan(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (10, 30, 840, 290, '', '', 'mute'),
        (240, 62, 320, 190, '', '', 'mute'),
        (20, 75, 140, 56, 'Review complaint', 'humanTask'),
        (255, 100, 140, 52, 'Request photos', t('ręcznie', 'manual')),
        (405, 100, 140, 52, 'Inspect product', t('wymagane', 'required')),
        (320, 180, 160, 52, 'Expert opinion', 'if amount > 1000'),
        (640, 75, 190, 56, 'Decision made', 'milestone', 'acc'),
        (20, 205, 140, 56, 'Call customer', t('ręcznie, powtarzane', 'manual, repeated')),
        (640, 205, 190, 56, 'Customer withdrew', 'userEventListener', 'pri'),
    ]
    lines = [
        ('M110 50h0', t('Plan sprawy: Complaint', 'Case plan: Complaint'), 110, 52, 'noarrow'),
        ('M400 84h0', t('Etap Investigation (autoComplete)', 'Stage Investigation (autoComplete)'), 400, 86, 'noarrow'),
        ('M162 103H238', 'complete', 200, 125),
        ('M562 103H638', 'complete', 600, 125),
        ('M735 263V318', t('occur → wyjście z planu', 'occur → exit the plan'), 735, 338),
    ]
    return flow(860, 350, boxes, lines,
        t('Plan reklamacji. Strzałki to sentry: zakończenie przeglądu otwiera etap, zakończenie etapu osiąga kamień milowy, a zdarzenie wycofania kończy całą sprawę.',
          'The complaint plan. The arrows are sentries: finishing the review opens the stage, finishing the stage reaches the milestone, and the withdrawal event ends the whole case.'))


def _states(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 60, 150, 56, 'available', t('czeka na sentry', 'waits for a sentry')),
        (250, 60, 150, 56, 'enabled', t('czeka na człowieka', 'waits for a person')),
        (480, 60, 150, 56, 'active', t('pracuje', 'working'), 'pri'),
        (690, 60, 150, 56, 'completed', '', 'acc'),
        (250, 190, 150, 56, 'disabled', t('nie będzie potrzebny', 'not needed'), 'mute'),
        (690, 190, 150, 56, 'terminated', t('przerwany', 'interrupted')),
    ]
    lines = [
        ('M172 88H248', t('sentry', 'sentry'), 210, 80),
        ('M402 88H478', 'start', 440, 80),
        ('M632 88H688', t('koniec', 'done'), 660, 80),
        ('M325 118V188', 'disable', 360, 155),
        ('M555 118V218H688', t('kryterium wyjścia', 'exit criterion'), 610, 210),
        ('M95 58V30H555V58', t('sentry, bez ręcznego uruchomienia', 'sentry, no manual activation'), 325, 22, 'dash'),
    ]
    return flow(860, 265, boxes, lines,
        t('Stany elementu planu. Element bez reguły ręcznego uruchomienia przechodzi z available od razu do active, z ręcznym uruchomieniem zatrzymuje się w enabled.',
          'The states of a plan item. An item without a manual activation rule goes from available straight to active; with manual activation it stops at enabled.'))


VIS = [
    (2, 4, _plan(True), _plan(False)),
    (2, 8, _states(True), _states(False)),
]
