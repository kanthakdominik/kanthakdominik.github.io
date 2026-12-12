from vis import *


def _loop(pl):
    t = (lambda a, b: a if pl else b)
    W = t('Workflow agenta', 'Agent workflow')
    M = t('CallChatModel (aktywność)', 'CallChatModel (activity)')
    T = t('Narzędzia (aktywności)', 'Tools (activities)')
    H = t('Kierownik', 'Manager')
    return seq([W, M, T, H], [
        (W, M, t('5: pytanie klienta', '5: customer question')),
        (M, W, t('użyj checkOrder', 'use checkOrder'), True),
        (W, T, '11: CheckOrder(7001)'),
        (T, W, t('uszkodzone, 180 EUR', 'damaged, 180 EUR'), True),
        (W, M, t('17: rozmowa + wynik', '17: conversation + result')),
        (M, W, t('użyj askManager', 'use askManager'), True),
        (H, W, t('24: sygnał decide (po restarcie)', '24: signal decide (after restart)'), True),
        (W, M, t('29: rozmowa + zgoda', '29: conversation + approval')),
        (M, W, t('użyj refund', 'use refund'), True),
        (W, T, '35: Refund(7001, 180)'),
        (W, M, t('41: rozmowa + zwrot', '41: conversation + refund')),
        (M, W, t('odpowiedź tekstowa', 'text answer'), True),
    ], t('Pętla agenta z numerami zdarzeń z historii. Model tylko decyduje, a każdy krok jest aktywnością albo sygnałem zapisanym w historii, dlatego restart workera między zdarzeniami 23 i 24 niczego nie powtórzył.',
         'The agent loop with event numbers from the history. The model only decides, and every step is an activity or a signal stored in the history, which is why the worker restart between events 23 and 24 repeated nothing.'), colw=230)


VIS = [
    (3, 3, _loop(True), _loop(False)),
]
