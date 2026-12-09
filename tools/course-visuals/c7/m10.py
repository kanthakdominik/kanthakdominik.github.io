from vis import *


def _race(pl):
    t = (lambda a, b: a if pl else b)
    eng = t('Silnik C7 (transakcja)', 'C7 engine (transaction)')
    x = t('System X', 'System X')
    k = t('Konsument odpowiedzi', 'Reply consumer')
    db = t('Baza', 'Database')
    msgs = [
        (eng, x, t('delegat wysyła zapytanie', 'the delegate sends the request')),
        (eng, eng, t('tworzy subskrypcję „Odpowiedź X” (jeszcze bez commita)', 'creates the "Reply X" subscription (not committed yet)')),
        (x, k, t('odpowiedź po 50 ms', 'reply after 50 ms')),
        (k, db, 'correlate("ReplyX")'),
        (db, k, t('brak subskrypcji', 'no subscription'), True),
        (eng, db, 'commit'),
        (eng, eng, t('subskrypcja widoczna, ale odpowiedź już przepadła', 'subscription visible, but the reply is already lost')),
    ]
    return seq([eng, x, k, db], msgs,
        t('Wyścig „wyślij, potem odbierz”. Subskrypcja istnieje dopiero po commicie transakcji, a szybka odpowiedź przychodzi wcześniej. correlate() rzuci wyjątek, correlateAll() zgubi komunikat bez śladu.',
          'The "send, then receive" race. The subscription exists only after the transaction commits, and a fast reply arrives earlier. correlate() throws an exception, correlateAll() loses the message without a trace.'),
        colw=200, rowh=40)


VIS = [
    (2, -4, _race(True), _race(False)),
]
