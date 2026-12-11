from vis import *


def _cluster(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 20, 160, 54, t('Użytkownicy', 'Users'), t('przeglądarka, REST', 'browser, REST'), 'mute'),
        (230, 10, 170, 54, t('Węzeł API 1', 'API node 1'), 'executor: off', 'pri'),
        (230, 82, 170, 54, t('Węzeł API 2', 'API node 2'), 'executor: off', 'pri'),
        (520, 46, 170, 70, 'PostgreSQL', t('procesy, joby, blokady', 'processes, jobs, locks'), ''),
        (810, 10, 170, 54, t('Węzeł roboczy 1', 'Worker node 1'), 'executor: on', 'acc'),
        (810, 82, 170, 54, t('Węzeł roboczy 2', 'Worker node 2'), 'executor: on', 'acc'),
    ]
    lines = [
        ('M180 47H228', '', 0, 0),
        ('M180 47L228 109', '', 0, 0),
        ('M400 37L518 70', t('start, zadania', 'start, tasks'), 460, 34),
        ('M400 109L518 92', t('zapis jobów', 'job writes'), 460, 128),
        ('M808 37L692 70', t('pobranie + blokada', 'acquire + lock'), 750, 34),
        ('M808 109L692 92', t('wykonanie', 'execution'), 750, 128),
    ]
    return flow(1000, 150, boxes, lines,
        t('Węzły API obsługują użytkowników i tylko zapisują joby. Węzły robocze pobierają je z bazy z blokadą i wykonują. Jedyne, co łączy węzły, to wspólna baza.',
          'API nodes serve users and only write jobs. Worker nodes acquire them from the database with a lock and run them. The only thing the nodes share is the database.'))


VIS = [
    (2, 2, _cluster(True), _cluster(False)),
]
