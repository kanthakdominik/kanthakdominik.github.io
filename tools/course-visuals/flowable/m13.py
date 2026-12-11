from vis import *


def _cycle(pl):
    t = (lambda a, b: a if pl else b)
    P, E, W = t('Instancja', 'Instance'), t('Silnik (REST)', 'Engine (REST)'), 'Worker'
    return seq([P, E, W], [
        (P, E, t('job external-worker, temat stock', 'external-worker job, topic stock'), False),
        (W, E, 'acquire/jobs: topic, workerId, lockDuration', False),
        (E, W, t('joby + wszystkie zmienne, blokada', 'jobs + all variables, lock'), True),
        (W, E, 'complete / bpmnError / fail', False),
        (E, P, t('job asynchroniczny przesuwa instancję', 'async job moves the instance on'), True),
    ], t('Silnik nie wywołuje workera. Worker sam pyta o joby z tematu, blokuje je, a wynik odsyła tym samym interfejsem. Instancja rusza dalej w osobnym jobie.',
         'The engine never calls the worker. The worker asks for jobs on a topic, locks them and sends the result back through the same API. The instance moves on in a separate job.'), colw=290)


def _net(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 40, 150, 56, t('Przeglądarka', 'Browser'), t('użytkownicy', 'users'), 'mute'),
        (230, 40, 190, 56, t('Twoja aplikacja', 'Your application'), t('kto widzi które zadanie', 'who sees which task'), 'acc'),
        (300, 120, 540, 150, '', '', 'mute'),
        (480, 150, 190, 56, 'flowable-rest', 'access-rest-api', 'pri'),
        (720, 150, 100, 56, t('Baza', 'Database'), 'PostgreSQL'),
        (330, 205, 130, 50, 'stock-worker', t('własne konto', 'own account')),
        (690, 215, 140, 45, 'actuator', t('tylko monitoring', 'monitoring only'), 'mute'),
    ]
    lines = [
        ('M172 68H228', 'HTTPS', 200, 60),
        ('M422 68H575V148', t('konto serwisowe', 'service account'), 500, 60),
        ('M462 230H560V208', '', 0, 0),
        ('M672 178H718', '', 0, 0),
        ('M570 140h0', t('Sieć wewnętrzna', 'Internal network'), 690, 138, 'noarrow'),
    ]
    return flow(860, 285, boxes, lines,
        t('Serwer REST żyje w sieci wewnętrznej. Użytkownicy rozmawiają z twoją aplikacją, która pilnuje dostępu do zadań, a workerzy łączą się na własnych kontach.',
          'The REST server lives in the internal network. Users talk to your application, which guards access to tasks, and workers connect with their own accounts.'))


VIS = [
    (3, 4, _cycle(True), _cycle(False)),
    (6, 10, _net(True), _net(False)),
]
