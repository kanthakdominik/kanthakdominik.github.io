from vis import *


def _shapes(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (15, 10, 175, 50, 'jBPM 7', '', 'mute'),
        (15, 75, 175, 55, 'KIE Server', 'kjar A, kjar B', 'pri'),
        (15, 145, 175, 45, 'Business Central', '', 'mute'),
        (210, 10, 175, 50, 'Apache KIE 10', '', 'mute'),
        (210, 75, 82, 55, t('usługa A', 'service A'), t('silnik', 'engine'), 'acc'),
        (303, 75, 82, 55, t('usługa B', 'service B'), t('silnik', 'engine'), 'acc'),
        (210, 145, 175, 45, 'Data Index', t('wspólny widok', 'shared view'), 'mute'),
        (405, 10, 175, 50, 'Camunda 7, Flowable', '', 'mute'),
        (405, 75, 175, 55, t('aplikacja', 'application'), t('silnik jako biblioteka', 'engine as a library'), 'acc'),
        (405, 145, 175, 45, t('baza + historia', 'DB + history'), '', 'mute'),
        (600, 10, 175, 50, 'Camunda 8', '', 'mute'),
        (600, 75, 175, 55, t('klaster Zeebe', 'Zeebe cluster'), t('partycje', 'partitions'), 'pri'),
        (600, 145, 175, 45, 'Operate, Tasklist', t('magazyn odczytu', 'read store'), 'mute'),
    ]
    lines = [
        ('M102 130V143', '', 0, 0, 'noarrow'),
        ('M251 130V143', '', 0, 0, 'dash'), ('M344 130V143', '', 0, 0, 'dash'),
        ('M492 130V143', '', 0, 0, 'noarrow'),
        ('M687 130V143', '', 0, 0, 'dash'),
    ]
    return flow(790, 200, boxes, lines,
                cap=t('Gdzie działa silnik. Niebieskie pola to centralne serwery i klastry, zielone to aplikacje, w których silnik działa w procesie aplikacji. Linie przerywane to zdarzenia wysyłane do osobnego magazynu historii.',
                      'Where the engine runs. Blue boxes are central servers and clusters, green ones are applications in which the engine runs inside the application process. Dashed lines are events sent to a separate history store.'))


VIS = [
    (2, 1, _shapes(True), _shapes(False)),
]
