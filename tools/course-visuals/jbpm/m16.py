from vis import *


def _map(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 20, 110, 50, 'order 1.0', '', 'mute'),
        (150, 20, 120, 50, 'Register', 'reg'),
        (300, 20, 140, 50, 'Paid', 'id = wait', 'acc'),
        (470, 20, 120, 50, 'Ship', 'ship'),
        (20, 175, 110, 50, 'orderv2 1.0', '', 'mute'),
        (150, 175, 120, 50, 'Register', 'reg'),
        (300, 175, 140, 50, 'Paid', 'id = waitPay', 'acc'),
        (470, 175, 120, 50, 'Ship', 'ship'),
        (620, 92, 170, 60, 'order_to_v2.mpf', 'wait → waitPay', 'pri'),
    ]
    lines = [
        ('M270 45H298', '', 0, 0), ('M440 45H468', '', 0, 0),
        ('M270 200H298', '', 0, 0), ('M440 200H468', '', 0, 0),
        ('M370 70V173', t('token instancji', 'instance token'), 445, 110, 'dash'),
        ('M618 122H372', '', 0, 0, 'dash noarrow'),
    ]
    return flow(810, 240, boxes, lines,
                cap=t('Migracja z planem. Endpoint migrate zmienia proces instancji na orderv2, a przy wczytaniu instancji plan przenosi token z węzła wait na waitPay. Bez planu token wskazywałby węzeł, którego w nowym modelu nie ma.',
                      'Migration with a plan. The migrate endpoint changes the instance process to orderv2, and when the instance is loaded the plan moves the token from node wait to waitPay. Without the plan the token would point at a node that does not exist in the new model.'))


VIS = [
    (4, 4, _map(True), _map(False)),
]
