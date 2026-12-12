from vis import *


def _parts(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [(20, 20, 600, 250, '', '', 'mute')]
    rows = [('vip2, normal1, batch2', 1), ('vip1, normal3, batch4', 2), ('vip3, batch1, batch6', 3), ('normal2, batch3, batch5', 4)]
    for i, (txt, n) in enumerate(rows):
        boxes.append((40, 36 + i * 58, 560, 46, t(f'Partycja {n}', f'Partition {n}'), txt, 'pri'))
    boxes.append((720, 110, 220, 70, 'Worker', t('pyta losową partycję', 'polls a random partition'), 'acc'))
    lines = [(f'M602 {59 + i * 58}L718 145', '', 0, 0, 'noarrow dash') for i in range(4)]
    extra = f'<text class="mu" x="320" y="290" text-anchor="middle">{t("kolejka reports: priorytet porządkuje zadania wewnątrz każdej partycji", "queue reports: priority orders tasks within each partition")}</text>'
    return flow(960, 300, boxes, lines,
        t('Zadania trafiają do czterech partycji jednej kolejki. W każdej partycji najpilniejsze z jej zadań idzie pierwsze, ale worker bierze zadanie z tej partycji, którą akurat zapytał, więc wsadowe zadanie z jednej partycji może wyprzedzić pilne z innej. Przykładowy rozkład jest poglądowy.',
          'Tasks land in four partitions of one queue. In each partition its most urgent task goes first, but the worker takes a task from whichever partition it happened to poll, so a batch task in one partition can overtake an urgent one in another. The distribution shown is illustrative.'), extra=extra)


VIS = [
    (3, 5, _parts(True), _parts(False)),
]
