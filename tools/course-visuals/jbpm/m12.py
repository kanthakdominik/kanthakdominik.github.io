from vis import *


def _chain(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 90, 140, 64, t('Zamówienie A', 'Order A'), '1500, PL, ' + t('nowy', 'new')),
        (220, 25, 170, 56, 'Large amount', 'score +40', 'acc'),
        (220, 160, 170, 56, 'New customer', 'score +30', 'acc'),
        (450, 90, 120, 64, 'score = 70', t('po każdym modify', 'after each modify')),
        (630, 25, 140, 56, 'High risk', 'risk = high', 'pri'),
        (630, 160, 140, 56, 'Low risk', t('warunek fałszywy', 'condition false'), 'mute'),
    ]
    lines = [
        ('M160 112L218 60', '', 0, 0),
        ('M160 132L218 185', '', 0, 0),
        ('M390 55L448 108', '', 0, 0),
        ('M390 188L448 136', '', 0, 0),
        ('M570 112L628 60', 'score >= 70', 548, 78),
        ('M570 132L628 185', '', 0, 0, 'dash'),
    ]
    return flow(790, 235, boxes, lines,
                cap=t('Łańcuch reguł dla zamówienia A. Dwie reguły dodają punkty, a każde modify każe silnikowi ponownie sprawdzić warunki na polu score. Large amount nie odpala się drugi raz, bo jej warunek dotyczy tylko kwoty.',
                      'The rule chain for order A. Two rules add points, and each modify makes the engine re-check the conditions on the score field. Large amount does not fire a second time, because its condition is about the amount only.'))


VIS = [
    (3, 1, _chain(True), _chain(False)),
]
