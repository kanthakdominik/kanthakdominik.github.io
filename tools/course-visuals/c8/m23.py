from vis import *


def _backup(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (10, 90, 150, 56, t('Wywołanie API', 'API call'), t('utwórz kopię o id 42', 'create backup id 42'), 'pri'),
        (230, 20, 230, 196, '', '', 'mute'),
        (250, 50, 190, 56, t('Brokery', 'Brokers'), t('log i stan partycji', 'partition log and state')),
        (250, 140, 190, 56, t('Magazyn drugorzędny', 'Secondary storage'), t('dane do wyszukiwania', 'search data')),
        (540, 50, 200, 56, t('Magazyn obiektowy', 'Object store'), t('S3, GCS, Azure Blob', 'S3, GCS, Azure Blob'), 'acc'),
        (540, 140, 200, 56, t('Repozytorium snapshotów', 'Snapshot repository'), t('snapshot 42', 'snapshot 42'), 'acc'),
        (230, 250, 510, 44, '', '', 'mute'),
    ]
    lines = [
        ('M160 118H195V78H248', '', 0, 0),
        ('M195 118V168H248', '', 0, 0),
        ('M440 78H538', t('kopia 42', 'backup 42'), 489, 70),
        ('M440 168H538', t('kopia 42', 'backup 42'), 489, 160),
    ]
    extra = (f'<text x="345" y="40" text-anchor="middle" font-weight="700">{t("Klaster orkiestracji", "Orchestration cluster")}</text>'
             f'<text class="mu" x="485" y="277" text-anchor="middle">{t("Poza klastrem: bazy Web Modelera, Management Identity, Keycloaka — własne kopie", "Outside the cluster: Web Modeler, Management Identity and Keycloak databases — their own backups")}</text>')
    return flow(760, 305, boxes, lines,
        t('Jedna kopia zapasowa to dwie części z tym samym identyfikatorem. Odtwarza się je razem; kopia brokerów bez pasującego snapshotu magazynu drugorzędnego (albo odwrotnie) nie daje spójnego stanu.',
          'One backup is two parts with the same id. They are restored together; a broker backup without the matching secondary storage snapshot (or the other way round) does not give a consistent state.'),
        extra=extra)


VIS = [
    (3, 2, _backup(True), _backup(False)),
]
