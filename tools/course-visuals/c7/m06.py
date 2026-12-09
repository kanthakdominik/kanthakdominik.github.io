from vis import *


def _bracket(x1, x2, y, label, cls='acc'):
    col = 'var(--acc)' if cls == 'acc' else 'var(--fp)'
    return (f'<path d="M{x1} {y - 8}V{y}H{x2}V{y - 8}" style="fill:none;stroke:{col};stroke-width:2"/>'
            f'<text x="{(x1 + x2) / 2}" y="{y + 20}" text-anchor="middle" style="font-size:13px" font-weight="600">{label}</text>')


def _one_tx(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (10, 40, 110, 50, 'REST /start', '', 'pri'),
        (160, 40, 110, 50, 'Service A', 'JavaDelegate'),
        (300, 40, 110, 50, 'Service B', 'JavaDelegate'),
        (440, 40, 130, 50, 'User Task', 'wait state', 'acc'),
        (640, 40, 150, 50, 'commit', t('odpowiedź HTTP', 'HTTP response')),
    ]
    lines = [('M120 65H158', '', 0, 0), ('M270 65H298', '', 0, 0), ('M410 65H438', '', 0, 0), ('M570 65H638', '', 0, 0)]
    extra = _bracket(14, 566, 120, t('jedna transakcja, jeden wątek (wątek żądania)', 'one transaction, one thread (the request thread)'))
    return flow(800, 155, boxes, lines,
        t('Od wywołania do pierwszego wait state silnik pracuje w wątku wywołującego. Wyjątek w Service B wycofuje wszystko na lewo od niego, łącznie z utworzeniem instancji; to, co Service A wysłał poza bazę, zostaje.',
          'From the call to the first wait state the engine works in the caller\'s thread. An exception in Service B rolls back everything to its left, including the creation of the instance; whatever Service A sent outside the database stays sent.'),
        extra=extra)


def _two_tx(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (10, 40, 100, 50, 'A', ''),
        (150, 46, 100, 38, 'job', 'ACT_RU_JOB', 'mute'),
        (290, 40, 100, 50, 'B', 'asyncBefore', 'pri'),
        (430, 40, 100, 50, 'C', ''),
        (570, 40, 130, 50, 'User Task', 'wait state', 'acc'),
    ]
    lines = [('M110 65H148', '', 0, 0), ('M250 65H288', '', 0, 0), ('M390 65H428', '', 0, 0), ('M530 65H568', '', 0, 0)]
    extra = (_bracket(14, 246, 120, t('tx1: wątek żądania', 'tx1: request thread'), 'pri')
             + _bracket(290, 696, 120, t('tx2: wątek Job Executora, z ponowieniami', 'tx2: Job Executor thread, with retries')))
    return flow(720, 155, boxes, lines,
        t('asyncBefore na B dzieli wykonanie na dwie transakcje. Wywołujący dostaje odpowiedź po zapisaniu joba, a błąd w B albo C cofa tylko tx2 i zamienia się w ponowienie, a po wyczerpaniu prób w incydent.',
          'asyncBefore on B splits the execution into two transactions. The caller gets a response once the job is stored, and an error in B or C only rolls back tx2 and turns into a retry, and into an incident once the retries run out.'),
        extra=extra)


VIS = [
    (1, -2, _one_tx(True), _one_tx(False)),
    (2, -2, _two_tx(True), _two_tx(False)),
]
