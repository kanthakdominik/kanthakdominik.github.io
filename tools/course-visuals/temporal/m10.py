from vis import *


def _saga(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (40, 40, 200, 56, 'bookFlight', 'FL-T1', 'acc'),
        (320, 40, 200, 56, 'bookHotel', 'HT-T1', 'acc'),
        (600, 40, 200, 56, 'bookCar', t('NoCarAvailable', 'NoCarAvailable'), ''),
        (40, 160, 200, 56, 'cancelFlight', t('kompensacja 2', 'compensation 2'), 'pri'),
        (320, 160, 200, 56, 'cancelHotel', t('kompensacja 1', 'compensation 1'), 'pri'),
        (600, 160, 200, 56, t('błąd TripFailed', 'TripFailed error'), t('przyczyna: brak aut', 'cause: no cars'), 'mute'),
    ]
    lines = [
        ('M242 68H318', '', 0, 0),
        ('M522 68H598', '', 0, 0),
        ('M700 98V130H420V158', '', 0, 0),
        ('M318 188H242', '', 0, 0),
        ('M140 218V240H700V218', t('na koniec workflow rzuca błąd', 'finally the workflow throws'), 420, 256, ''),
    ]
    extra = '<path d="M772 46l14 14M786 46l-14 14" style="stroke:var(--bad);stroke-width:2.5"/>'
    return flow(840, 270, boxes, lines,
        t('Kompensacje są rejestrowane po każdym udanym kroku i wykonywane w odwrotnej kolejności. Krok, który się nie udał, nie ma kompensacji, bo nic nie zarezerwował.',
          'Compensations are registered after each successful step and run in reverse order. The failed step has no compensation, because it reserved nothing.'), extra=extra)


VIS = [
    (3, 3, _saga(True), _saga(False)),
]
