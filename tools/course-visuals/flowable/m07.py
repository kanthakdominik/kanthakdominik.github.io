from vis import *


def _life(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 30, 170, 60, t('Czeka na kandydatów', 'Waiting for candidates'), 'candidate'),
        (300, 30, 170, 60, t('Przypisane', 'Assigned'), 'assignee', 'pri'),
        (660, 30, 180, 60, t('Zakończone', 'Completed'), 'ACT_HI_TASKINST', 'acc'),
        (300, 170, 170, 60, t('Delegowane', 'Delegated'), 'PENDING · owner'),
        (560, 170, 170, 60, t('Rozwiązane', 'Resolved'), 'RESOLVED'),
    ]
    lines = [
        ('M192 50H298', 'claim', 245, 42),
        ('M298 72H192', 'unclaim', 245, 88),
        ('M472 60H658', 'complete', 565, 52),
        ('M385 92V168', 'delegateTask', 440, 135),
        ('M472 200H558', 'resolveTask', 515, 192),
        ('M732 200H750V92', 'complete', 795, 150),
    ]
    return flow(860, 250, boxes, lines,
        t('Stany zadania użytkownika i metody TaskService, które je zmieniają. Stan nie jest jedną kolumną: wynika z pól assignee, owner i delegationState oraz z powiązań kandydatów.',
          'The states of a user task and the TaskService methods that change them. The state is not one column: it follows from the assignee, owner and delegationState fields and from the candidate links.'))


def _deleg(pl):
    t = (lambda a, b: a if pl else b)
    return seq(['Anna', 'Ewa' if pl else 'Eva', t('Silnik', 'Engine')], [
        ('Anna', t('Silnik', 'Engine'), 'delegateTask(eva)'),
        (t('Silnik', 'Engine'), 'Ewa' if pl else 'Eva', t('u Ewy: PENDING', 'with Eva: PENDING'), True),
        ('Ewa' if pl else 'Eva', t('Silnik', 'Engine'), t('complete → wyjątek', 'complete → exception'), True),
        ('Ewa' if pl else 'Eva', t('Silnik', 'Engine'), 'resolveTask(comment)'),
        (t('Silnik', 'Engine'), 'Anna', t('zadanie wraca do Anny: RESOLVED', 'task back with Anna: RESOLVED'), True),
        ('Anna', t('Silnik', 'Engine'), 'complete(decision)'),
    ], t('Delegowanie z testu: pomocnik nie może zakończyć zadania, tylko oddaje je właścicielowi przez resolveTask.',
         'Delegation from the test: the helper cannot complete the task, only give it back to the owner with resolveTask.'), colw=230)


VIS = [
    (1, 5, _life(True), _life(False)),
    (3, 4, _deleg(True), _deleg(False)),
]
