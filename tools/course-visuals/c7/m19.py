from vis import *


def _arch(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (10, 20, 300, 290, '', '', 'mute'),
        (30, 60, 260, 100, '', '', 'mute'),
        (50, 100, 220, 44, 'Process Engine', t('biblioteka', 'library'), 'pri'),
        (30, 230, 260, 56, t('Relacyjna baza', 'Relational DB'), t('stan i zapytania w jednym miejscu', 'state and queries in one place'), 'acc'),
        (350, 20, 470, 290, '', '', 'mute'),
        (370, 60, 140, 50, t('Twój worker', 'Your worker'), t('osobny proces', 'separate process')),
        (560, 60, 240, 50, 'Gateway', 'REST v2 / gRPC'),
        (560, 140, 240, 56, t('Brokery Zeebe', 'Zeebe brokers'), t('partycje, log (Raft)', 'partitions, log (Raft)'), 'pri'),
        (560, 240, 240, 50, t('Magazyn drugorzędny', 'Secondary storage'), 'ES / OS / RDBMS', 'acc'),
        (365, 240, 160, 50, 'Operate, Tasklist', t('wyszukiwanie', 'search')),
    ]
    lines = [
        ('M160 144V228', t('ta sama transakcja', 'same transaction'), 232, 196),
        ('M510 85H558', '', 0, 0),
        ('M680 110V138', '', 0, 0),
        ('M680 196V238', t('eksporter', 'exporter'), 724, 222, 'dash'),
        ('M558 265H527', '', 0, 0),
    ]
    extra = (f'<text x="30" y="44" font-weight="700">Camunda 7</text>'
             f'<text class="mu" x="40" y="82">{t("Twoja aplikacja (JVM)", "Your application (JVM)")}</text>'
             f'<text x="370" y="44" font-weight="700">Camunda 8</text>')
    return flow(830, 320, boxes, lines,
        t('Ta sama tabela na jednym obrazie. W C7 zapis i odczyt dzieją się w tej samej bazie i transakcji. W C8 stan żyje w logu brokerów, a to, co widzą Operate, Tasklist i API wyszukiwania, trafia do magazynu drugorzędnego przez eksporter, z małym opóźnieniem.',
          'The same table in one picture. In C7 writing and reading happen in the same database and transaction. In C8 the state lives in the brokers\' log, and what Operate, Tasklist and the search API see reaches the secondary storage through an exporter, with a small delay.'),
        extra=extra)


VIS = [
    (1, 1, _arch(True), _arch(False)),
]
