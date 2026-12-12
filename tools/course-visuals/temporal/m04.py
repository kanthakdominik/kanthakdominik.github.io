from vis import *


def _hist(pl):
    t = (lambda a, b: a if pl else b)
    K, S, W = t('Klient', 'Client'), t('Serwer Temporal', 'Temporal server'), 'Worker'
    return seq([K, S, W], [
        (K, S, t('start checkout-A1 (zdarzenie 1)', 'start checkout-A1 (event 1)')),
        (S, W, t('zadanie workflow (2–3)', 'workflow task (2–3)')),
        (W, S, t('polecenie: zaplanuj Charge (4–5)', 'command: schedule Charge (4–5)'), True),
        (S, W, t('zadanie aktywności Charge (6)', 'activity task Charge (6)')),
        (W, S, t('wynik pay-anna-12900 (7)', 'result pay-anna-12900 (7)'), True),
        (S, W, t('zadanie workflow + wynik (8–9)', 'workflow task + result (8–9)')),
        (W, S, t('polecenie: zaplanuj SendReceipt (10–11)', 'command: schedule SendReceipt (10–11)'), True),
        (S, W, t('aktywność SendReceipt (12–13)', 'activity SendReceipt (12–13)')),
        (S, W, t('zadanie workflow (14–15)', 'workflow task (14–15)')),
        (W, S, t('polecenie: zakończ z wynikiem (16–17)', 'command: complete with result (16–17)'), True),
        (S, K, t('OrderResult', 'OrderResult'), True),
    ], t('Worker nigdy nie rozmawia z klientem. Każda strzałka do serwera dopisuje zdarzenia do historii, a każde zadanie dla workera powstaje z tej historii. Numery w nawiasach to identyfikatory zdarzeń z temporal workflow show.',
         'The worker never talks to the client. Every arrow to the server appends events to the history, and every task for the worker is built from that history. Numbers in brackets are event ids from temporal workflow show.'), colw=280)


VIS = [
    (5, 5, _hist(True), _hist(False)),
]
