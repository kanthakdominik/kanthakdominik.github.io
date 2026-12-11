from vis import *


def _mapping(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 10, 360, 210, '', '', 'mute'),
        (480, 10, 360, 210, '', '', 'mute'),
        (60, 50, 130, 50, 'check', t('instancja A', 'instance A'), 'pri'),
        (220, 50, 130, 50, 'pack', t('instancja B', 'instance B'), 'pri'),
        (500, 50, 100, 50, 'check', 'v2'),
        (615, 50, 100, 50, 'approve', t('nowe', 'new'), 'mute'),
        (730, 50, 100, 50, 'packParcel', t('+ timer', '+ timer'), 'acc'),
    ]
    lines = [
        ('M200 30h0', t('Wersja 1', 'Version 1'), 200, 34, 'noarrow'),
        ('M660 30h0', t('Wersja 2', 'Version 2'), 660, 34, 'noarrow'),
        ('M125 102V150H550V102', t('ten sam identyfikator', 'same id'), 330, 142),
        ('M285 102V190H780V102', t('mapowanie pack → packParcel', 'mapping pack → packParcel'), 530, 182),
    ]
    return flow(860, 235, boxes, lines,
        t('Instancja A przechodzi sama, bo zadanie ma ten sam identyfikator. Instancja B wymaga mapowania. Instancja B ominie nowe zadanie approve, bo migracja nie wykonuje pominiętych kroków.',
          'Instance A moves on its own because the task has the same id. Instance B needs a mapping. Instance B skips the new approve task, because migration does not run skipped steps.'))


VIS = [
    (2, 2, _mapping(True), _mapping(False)),
]
