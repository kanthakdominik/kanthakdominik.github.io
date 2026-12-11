from vis import *


def _error(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 85, 150, 56, t('Błąd BPMN', 'BPMN error'), t('nikt go nie łapie', 'nobody catches it'), ''),
        (260, 20, 220, 56, 'Flowable / Camunda 7', t('wyjątek do wywołującego', 'exception to the caller'), 'pri'),
        (560, 20, 240, 56, t('Cofnięta transakcja', 'Rolled back transaction'), t('jakby kroku nie było', 'as if the step never ran'), 'pri'),
        (260, 150, 220, 56, 'Camunda 8', t('krok już w dzienniku', 'step already in the log'), 'acc'),
        (560, 150, 240, 56, t('Incydent w Operate', 'Incident in Operate'), t('instancja czeka na operatora', 'instance waits for an operator'), 'acc'),
    ]
    lines = [
        ('M172 105L258 52', '', 0, 0),
        ('M172 121L258 174', '', 0, 0),
        ('M482 48H558', '', 0, 0),
        ('M482 178H558', '', 0, 0),
    ]
    return flow(820, 220, boxes, lines,
        t('Ten sam model, dwa skutki. We Flowable i Camundzie 7 nieobsłużony błąd cofa transakcję, a w Camundzie 8 zatrzymuje instancję incydentem.',
          'The same model, two outcomes. In Flowable and Camunda 7 an unhandled error rolls back the transaction; in Camunda 8 it stops the instance with an incident.'))


VIS = [
    (5, 5, _error(True), _error(False)),
]
