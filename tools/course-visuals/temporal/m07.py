from vis import *


def _msgs(pl):
    t = (lambda a, b: a if pl else b)
    K, S, W = t('Klient', 'Client'), t('Serwer Temporal', 'Temporal server'), 'Worker'
    return seq([K, S, W], [
        (K, S, t('sygnał approve', 'signal approve')),
        (S, K, t('OK od razu, zdarzenie w historii', 'OK at once, event in history'), True),
        (S, W, t('zadanie workflow: handler sygnału', 'workflow task: signal handler')),
        (K, S, t('zapytanie status', 'query status')),
        (S, W, t('zapytanie, bez zapisu w historii', 'query, nothing written to history')),
        (W, S, t('stan', 'state'), True),
        (S, K, t('stan', 'state'), True),
        (K, S, t('update changeAmount(450)', 'update changeAmount(450)')),
        (S, W, t('walidator, potem handler', 'validator, then handler')),
        (W, S, t('Accepted + Completed do historii', 'Accepted + Completed into history'), True),
        (S, K, '450', True),
    ], t('Sygnał jest jednokierunkowy: klient dostaje potwierdzenie zapisu, a nie wynik. Zapytanie i update czekają na odpowiedź workera, ale tylko update zmienia stan i zostawia ślad w historii.',
         'A signal is one-way: the client gets confirmation that it was recorded, not a result. A query and an update both wait for the worker to answer, but only the update changes state and leaves a trace in the history.'), colw=290)


VIS = [
    (1, 3, _msgs(True), _msgs(False)),
]
