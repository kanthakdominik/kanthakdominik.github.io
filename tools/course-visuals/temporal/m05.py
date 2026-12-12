from vis import *


def _match(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 50, 260, 60, t('zaplanuj aktywność', 'schedule activity'), 'Fetch', 'acc'),
        (20, 140, 260, 60, t('uruchom timer', 'start timer'), '8 s', 'acc'),
        (360, 50, 260, 60, 'ActivityTaskScheduled (5)', 'Fetch', 'pri'),
        (360, 140, 260, 60, 'TimerStarted (11)', '8 s', 'pri'),
        (700, 50, 260, 60, t('zaplanuj aktywność', 'schedule activity'), 'Audit', ''),
        (700, 140, 260, 60, t('nie dochodzi tutaj', 'never gets here'), '', 'mute'),
    ]
    lines = [
        ('M150 30h0', t('Kod V1 (po restarcie)', 'Code V1 (after restart)'), 150, 34, 'noarrow'),
        ('M490 30h0', t('Historia zapisana przez V1', 'History written by V1'), 490, 34, 'noarrow'),
        ('M830 30h0', t('Kod V2 (wstawione Audit)', 'Code V2 (Audit inserted)'), 830, 34, 'noarrow'),
        ('M282 80H358', '=', 320, 72, 'noarrow'),
        ('M282 170H358', '=', 320, 162, 'noarrow'),
        ('M698 80H622', '≠', 660, 72, 'noarrow'),
    ]
    extra = f'<text x="830" y="232" text-anchor="middle" style="fill:var(--bad);font-weight:600">NonDeterministicException</text>' \
            f'<text x="150" y="232" text-anchor="middle" class="mu">{E(t("wyniki brane z historii", "results taken from history"))}</text>'
    return flow(980, 250, boxes, lines,
        t('Podczas odtwarzania SDK porównuje kolejne polecenia, które generuje kod, ze zdarzeniami w historii. Kod V1 daje te same polecenia w tej samej kolejności, więc dostaje zapisane wyniki i idzie dalej. Kod V2 już przy pierwszym poleceniu chce czegoś innego niż to, co się wydarzyło.',
          'During replay the SDK compares each command the code produces with the events in the history. Code V1 produces the same commands in the same order, so it receives the recorded results and moves on. Code V2 asks for something different from what happened at the very first command.'), extra=extra)


VIS = [
    (4, 3, _match(True), _match(False)),
]
