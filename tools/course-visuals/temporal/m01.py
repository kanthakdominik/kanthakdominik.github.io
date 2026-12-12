from vis import *


def _replay(pl):
    t = (lambda a, b: a if pl else b)
    A, S, B = 'Worker A', t('Serwer Temporal', 'Temporal server'), t('Worker B (po restarcie)', 'Worker B (after restart)')
    return seq([A, S, B], [
        (A, S, t('zaplanuj aktywność charge', 'schedule activity charge')),
        (S, A, t('zadanie aktywności, wynik do historii', 'activity task, result into history'), True),
        (A, S, t('zaplanuj ship, potem timer 3 dni', 'schedule ship, then a 3-day timer')),
        (A, A, t('awaria, restart, wdrożenie', 'crash, restart, deployment')),
        (S, B, t('po 3 dniach: zadanie workflow + cała historia', 'after 3 days: workflow task + the whole history'), True),
        (B, B, t('odtwarzanie', 'replay')),
        (B, S, t('zaplanuj askForReview', 'schedule askForReview')),
    ], t('Stan workflow żyje w historii na serwerze, a nie w pamięci workera. Inny worker odtwarza kod, biorąc wyniki charge i ship z historii, i kontynuuje od miejsca, w którym historia się kończy.',
         'Workflow state lives in the history on the server, not in worker memory. Another worker replays the code, taking the results of charge and ship from the history, and carries on where the history ends.'), colw=300)


VIS = [
    (2, 4, _replay(True), _replay(False)),
]
