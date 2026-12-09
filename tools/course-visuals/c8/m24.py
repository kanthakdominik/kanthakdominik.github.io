from vis import *


def _partitions(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (10, 105, 180, 64, t('Nowe instancje', 'New instances'), t('po kolei: P1, P2, P3…', 'in turn: P1, P2, P3…')),
        (320, 20, 220, 60, t('Partycja 1', 'Partition 1'), t('instancje A-1, A-4', 'instances A-1, A-4'), 'pri'),
        (320, 107, 220, 60, t('Partycja 2', 'Partition 2'), t('instancje A-2, A-5', 'instances A-2, A-5'), 'pri'),
        (320, 194, 220, 60, t('Partycja 3', 'Partition 3'), t('instancja A-3, subskrypcja „A-1”', 'instance A-3, subscription “A-1”'), 'pri'),
        (660, 105, 180, 64, t('Wiadomości', 'Messages'), t('hash(klucz) mod 3', 'hash(key) mod 3'), 'acc'),
    ]
    lines = [
        ('M190 137H240', '', 0, 0, 'noarrow'),
        ('M240 50V224', '', 0, 0, 'noarrow'),
        ('M240 50H318', '', 0, 0),
        ('M240 137H318', '', 0, 0),
        ('M240 224H318', '', 0, 0),
        ('M658 137H542', t('klucz „A-2”', 'key “A-2”'), 600, 129, 'dash'),
        ('M600 137V224H542', t('klucz „A-1”', 'key “A-1”'), 600, 244, 'dash'),
    ]
    return flow(850, 262, boxes, lines,
        t('Instancje rozkładają się po partycjach po kolei, a wiadomości według skrótu klucza korelacji. Wiadomość dla instancji A-1 może więc trafić na inną partycję niż sama instancja; tam czeka subskrypcja, która łączy jedno z drugim.',
          'Instances are spread across partitions in turn, messages by the hash of the correlation key. A message for instance A-1 can therefore land on a different partition than the instance itself; the subscription waiting there links the two.'))


VIS = [
    (2, 2, _partitions(True), _partitions(False)),
]
