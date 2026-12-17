from vis import *


def _race(pl):
    t = (lambda a, b: a if pl else b)
    a, db, b = t('Węzeł :8080', 'Node :8080'), 'PostgreSQL', t('Węzeł :8081', 'Node :8081')
    msgs = [
        (a, db, t('wczytaj instancję (version 1)', 'load instance (version 1)')),
        (b, db, t('wczytaj instancję (version 1)', 'load instance (version 1)')),
        (a, db, t('zapisz note, gdy version = 1 → 2', 'save note if version = 1 → 2')),
        (db, a, '200', True),
        (b, db, t('zapisz customer, gdy version = 1', 'save customer if version = 1')),
        (db, b, t('inna wersja → OptimisticLocking → 500', 'version differs → OptimisticLocking → 500'), True),
    ]
    return seq([a, db, b], msgs,
               t('Blokada optymistyczna przy dwóch węzłach. Bez niej drugi zapis nadpisałby cały blok stanu i zmiana note zniknęłaby po cichu. Z nią drugi węzeł dostaje konflikt i klient musi ponowić żądanie.',
                 'Optimistic locking with two nodes. Without it the second write would overwrite the whole state block and the note change would vanish silently. With it the second node gets a conflict and the client has to retry.'),
               colw=270, rowh=40)


VIS = [
    (4, 5, _race(True), _race(False)),
]
