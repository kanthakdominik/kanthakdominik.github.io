from vis import *


def _worker(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 100, 180, 70, t('Kolejka zadań', 'Task queue'), t('na serwerze (matching)', 'on the server (matching)'), 'mute'),
        (270, 20, 380, 250, '', '', 'mute'),
        (290, 100, 150, 70, t('Pollery', 'Pollers'), t('długie zapytania', 'long polls'), 'pri'),
        (480, 100, 150, 70, t('Sloty', 'Slots'), t('domyślnie 200', 'default 200'), 'acc'),
        (480, 200, 150, 50, t('Twój kod', 'Your code'), t('workflow, aktywność', 'workflow, activity'), ''),
    ]
    lines = [
        ('M288 135H202', t('pobranie', 'fetch'), 234, 125, "dash"),
        ('M442 135H478', '', 0, 0),
        ('M555 172V198', '', 0, 0),
        ('M555 98C555 60 365 60 365 96', t('wolny slot?', 'free slot?'), 460, 58, "dash"),
    ]
    extra = f'<text x="288" y="44" text-anchor="start" class="mu">{t("Proces workera", "Worker process")}</text>'
    return flow(670, 290, boxes, lines,
        t('Poller pobiera zadanie z kolejki tylko wtedy, gdy jest wolny slot. Gdy sloty są pełne, pollery przestają pytać, a zadania czekają na serwerze i rośnie czas schedule-to-start.',
          'A poller fetches a task from the queue only when a slot is free. When the slots are full, pollers stop asking, tasks wait on the server and schedule-to-start time grows.'),
        extra=extra)


VIS = [
    (1, 1, _worker(True), _worker(False)),
]
