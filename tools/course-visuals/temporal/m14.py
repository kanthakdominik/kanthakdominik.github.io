from vis import *


def _nexus(pl):
    t = (lambda a, b: a if pl else b)
    A = t('Workflow sklepu (default)', 'Shop workflow (default)')
    S = t('Serwer + endpoint', 'Server + endpoint')
    H = t('Handler (payments)', 'Handler (payments)')
    P = t('ChargeWorkflow (payments)', 'ChargeWorkflow (payments)')
    return seq([A, S, H, P], [
        (A, S, '10: NexusOperationScheduled'),
        (S, H, t('zadanie z payments-nexus', 'task from payments-nexus')),
        (H, P, t('start workflow charge-4001', 'start workflow charge-4001')),
        (H, S, t('token operacji', 'operation token'), True),
        (S, A, t('11: NexusOperationStarted', '11: NexusOperationStarted'), True),
        (P, S, t('workflow zakończony, callback', 'workflow closed, callback'), True),
        (S, A, '15: NexusOperationCompleted', True),
    ], t('Wywołujący zna tylko endpoint. Serwer kieruje operację na kolejkę w przestrzeni payments, handler uruchamia zwykły workflow i od razu oddaje token, a wynik wraca do historii sklepu przez wywołanie zwrotne, gdy workflow płatności się zakończy.',
         'The caller knows only the endpoint. The server routes the operation to a queue in the payments namespace, the handler starts an ordinary workflow and returns a token at once, and the result comes back into the shop history through a callback when the payments workflow closes.'), colw=240)


VIS = [
    (4, 9, _nexus(True), _nexus(False)),
]
