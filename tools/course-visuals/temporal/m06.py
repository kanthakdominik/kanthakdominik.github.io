from vis import *


def _timeline(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 80, 110, 50, t('Zaplanowana', 'Scheduled'), '', 'pri'),
        (250, 80, 190, 50, t('Próba 1', 'Attempt 1'), t('wyjątek', 'exception'), 'acc'),
        (470, 80, 120, 50, t('Przerwa', 'Backoff'), 'initialInterval', 'mute'),
        (620, 80, 190, 50, t('Próba 2', 'Attempt 2'), t('heartbeat co kilka s', 'heartbeat every few s'), 'acc'),
        (840, 80, 120, 50, t('Wynik', 'Result'), '', 'pri'),
    ]
    lines = [
        ('M132 105H248', '', 0, 0),
        ('M442 105H468', '', 0, 0),
        ('M592 105H618', '', 0, 0),
        ('M812 105H838', '', 0, 0),
        ('M130 60H250M130 54V66M250 54V66', 'scheduleToStart', 190, 48, 'noarrow'),
        ('M250 40H440M250 34V46M440 34V46', 'startToClose', 345, 28, 'noarrow'),
        ('M620 40H810M620 34V46M810 34V46', 'startToClose', 715, 28, 'noarrow'),
        ('M620 150H700M620 144V156M700 144V156', 'heartbeatTimeout', 660, 172, 'noarrow'),
        ('M20 200H960M20 194V206M960 194V206', t('scheduleToClose: wszystkie próby i przerwy razem', 'scheduleToClose: all attempts and backoffs together'), 490, 222, 'noarrow'),
    ]
    return flow(980, 240, boxes, lines,
        t('scheduleToStart mierzy czekanie w kolejce, startToClose jedną próbę, heartbeatTimeout odstęp między sygnałami życia w trakcie próby, a scheduleToClose całość od zaplanowania do wyniku, z ponowieniami. Przekroczenie startToClose albo heartbeatTimeout kończy tylko bieżącą próbę, a scheduleToStart i scheduleToClose kończą całą aktywność bez ponowień.',
          'scheduleToStart measures waiting in the queue, startToClose a single attempt, heartbeatTimeout the gap between signs of life during an attempt, and scheduleToClose the whole span from scheduling to result, retries included. Exceeding startToClose or heartbeatTimeout ends only the current attempt, while scheduleToStart and scheduleToClose end the whole activity without retries.'))


VIS = [
    (1, 1, _timeline(True), _timeline(False)),
]
