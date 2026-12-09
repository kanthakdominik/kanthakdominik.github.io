from vis import *


def _acquisition(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (10, 20, 560, 250, '', '', 'mute'),
        (30, 60, 240, 64, t('1. SELECT jobów', '1. SELECT jobs'), t('termin minął, bez blokady, RETRIES_ > 0, nie zawieszone', 'due, not locked, RETRIES_ > 0, not suspended')),
        (310, 60, 240, 64, t('2. UPDATE blokady', '2. UPDATE the lock'), t('LOCK_OWNER_ = A, LOCK_EXP_TIME_, kontrola REV_', 'LOCK_OWNER_ = A, LOCK_EXP_TIME_, REV_ check'), 'pri'),
        (310, 170, 240, 64, t('3. Pula wątków', '3. Thread pool'), t('wykonaj job: commit albo porażka', 'execute job: commit or failure'), 'acc'),
        (30, 170, 240, 64, t('nic nie znaleziono', 'nothing found'), t('śpij, odstęp rośnie do maxWait', 'sleep, back-off grows to maxWait')),
        (660, 110, 140, 64, 'ACT_RU_JOB', t('wspólna baza', 'shared database')),
    ]
    lines = [
        ('M270 92H308', '', 0, 0),
        ('M430 124V168', t('ID jobów', 'job ids'), 468, 150),
        ('M150 124V168', '', 0, 0, 'dash'),
        ('M550 92H600V130H658', t('blokada', 'lock'), 628, 122, 'dash'),
        ('M550 202H600V156H658', 'commit', 628, 176, 'dash'),
    ]
    extra = f'<text x="30" y="44" font-weight="700">{t("Job Executor na węźle A", "Job Executor on node A")}</text>'
    return flow(820, 285, boxes, lines,
        t('Cykl akwizycji. Węzły nie rozmawiają ze sobą: jedyną koordynacją jest blokada zapisana w bazie z kontrolą wersji, więc dwa węzły, które wybrały ten sam job, nie wykonają go oba; przegrany dostaje OptimisticLockingException i bierze inne.',
          'The acquisition cycle. Nodes do not talk to each other: the only coordination is a lock stored in the database with a version check, so two nodes that selected the same job will not both run it; the loser gets an OptimisticLockingException and takes others.'),
        extra=extra)


VIS = [
    (1, -5, _acquisition(True), _acquisition(False)),
]
