from vis import *


def _pull(pl):
    t = (lambda a, b: a if pl else b)
    eng = t('Silnik C7', 'C7 engine')
    db = 'ACT_RU_EXT_TASK'
    wk = t('Worker (dowolny język)', 'Worker (any language)')
    msgs = [
        (eng, db, t('token w zadaniu external: zapis, commit', 'token in the external task: insert, commit')),
        (wk, eng, 'POST /external-task/fetchAndLock'),
        (eng, wk, t('zadania + zmienne (z blokadą)', 'tasks + variables (locked)'), True),
        (wk, wk, t('praca (worker może też extendLock)', 'work (the worker may also extendLock)')),
        (wk, eng, 'POST /external-task/{id}/complete'),
        (eng, db, t('usuń zadanie, proces idzie dalej', 'delete the task, the process moves on')),
    ]
    return seq([wk, eng, db], msgs,
        t('Pull zamiast push: to worker pyta o pracę. Silnik tylko zapisuje zadanie i czeka; gdy worker milczy dłużej niż lockDuration, blokada wygasa i zadanie może pobrać inny worker.',
          'Pull instead of push: the worker asks for work. The engine only stores the task and waits; when the worker stays silent longer than lockDuration, the lock expires and another worker can fetch the task.'),
        colw=250, rowh=40)


VIS = [
    (1, -2, _pull(True), _pull(False)),
]
