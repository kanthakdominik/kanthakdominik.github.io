from vis import *


def _scopes(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 20, 300, 66, t('Instancja procesu', 'Process instance'), 'customer · status · seenRaw', 'pri'),
        (20, 120, 300, 56, t('Wykonanie podprocesu', 'Sub-process execution'), t('brak własnych zmiennych', 'no variables of its own')),
        (20, 210, 300, 66, t('Wykonanie w podprocesie', 'Execution inside the sub-process'), t('attempt (lokalna)', 'attempt (local)'), 'acc'),
        (520, 210, 320, 66, t('Kod delegata w zadaniu', 'Delegate code in the task'), 'setVariable · setVariableLocal · setTransientVariable'),
        (520, 40, 320, 56, t('Zmienna przejściowa raw', 'Transient variable raw'), t('tylko do końca transakcji, nie w bazie', 'only until the transaction ends, not in the database'), 'mute'),
    ]
    lines = [
        ('M170 120V88', '', 0, 0),
        ('M170 210V178', '', 0, 0),
        ('M518 236H322', 'setVariableLocal', 380, 228),
        ('M518 256H450V54H322', 'setVariable', 492, 150),
        ('M680 208V98', 'setTransientVariable', 745, 160, 'dash'),
    ]
    return flow(860, 290, boxes, lines,
        t('Drzewo wykonań z testu: setVariable wędruje w górę do instancji procesu, setVariableLocal zostaje na bieżącym wykonaniu, a zmienna przejściowa nie trafia do bazy wcale.',
          'The execution tree from the test: setVariable travels up to the process instance, setVariableLocal stays on the current execution, and a transient variable never reaches the database.'))


VIS = [
    (5, 2, _scopes(True), _scopes(False)),
]
