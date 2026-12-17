from vis import *


def _map(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 95, 150, 64, t('Proces quote', 'Process quote'), 'tier, amount'),
        (225, 95, 160, 64, 'Price', 'namespace + model', 'acc'),
        (225, 205, 160, 50, 'Approval?', t('kierownik / automat', 'manager / automatic')),
        (480, 12, 315, 250, '', '', 'mute'),
        (495, 200, 120, 46, 'Tier', 'inputData', 'mute'),
        (660, 200, 120, 46, 'Amount', 'inputData', 'mute'),
        (495, 112, 120, 50, 'Discount', t('tabela FIRST', 'FIRST table'), 'pri'),
        (640, 28, 145, 50, 'Needs approval', 'FEEL', 'pri'),
    ]
    lines = [
        ('M170 127H223', '', 0, 0),
        ('M385 120H478', 'Tier, Amount', 432, 112),
        ('M493 145H387', 'Discount', 440, 162, 'dash'),
        ('M638 45H305V93', 'Needs approval', 420, 37, 'dash'),
        ('M305 159V203', '', 0, 0),
        ('M555 200V164', '', 0, 0),
        ('M700 200L610 162', '', 0, 0),
        ('M740 200V80', '', 0, 0),
        ('M595 112L650 80', '', 0, 0),
    ]
    return flow(810, 275, boxes, lines,
                cap=t('Zadanie reguł Price przekazuje zmienne procesu do wejść modelu Pricing pod nazwami elementów inputData, a wyniki decyzji Discount i Needs approval wracają do zmiennych discount i approval. Bramka za zadaniem wybiera trasę na podstawie approval.',
                      'The Price rule task passes process variables to the inputs of the Pricing model under the names of its inputData elements, and the results of Discount and Needs approval come back into the variables discount and approval. The gateway after the task picks the route from approval.'))


VIS = [
    (4, 1, _map(True), _map(False)),
]
