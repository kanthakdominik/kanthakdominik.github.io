from vis import *


def _buffer(pl):
    t = (lambda a, b: a if pl else b)
    return seq([t('System płatności', 'Payment system'), t('Zeebe (partycja)', 'Zeebe (partition)'), t('Instancja A-1001', 'Instance A-1001')], [
        (t('System płatności', 'Payment system'), t('Zeebe (partycja)', 'Zeebe (partition)'), 'publish payment-received, key A-1001, TTL 10 min'),
        (t('Zeebe (partycja)', 'Zeebe (partition)'), t('Zeebe (partycja)', 'Zeebe (partition)'), t('brak subskrypcji: buforuj', 'no subscription yet: buffer')),
        (t('Instancja A-1001', 'Instance A-1001'), t('Zeebe (partycja)', 'Zeebe (partition)'), t('token dociera do „Czekaj na płatność”', 'token reaches "Wait for payment"')),
        (t('Zeebe (partycja)', 'Zeebe (partition)'), t('Zeebe (partycja)', 'Zeebe (partition)'), t('nazwa i klucz pasują do bufora', 'name and key match the buffer')),
        (t('Zeebe (partycja)', 'Zeebe (partition)'), t('Instancja A-1001', 'Instance A-1001'), t('korelacja: zmienne komunikatu, token idzie dalej', 'correlated: message variables, token moves on'), True),
    ], t('Płatność przyszła szybciej, niż proces do niej dotarł. Dzięki TTL komunikat poczekał w buforze i został skorelowany w chwili otwarcia subskrypcji, bez błędu i bez ponawiania po stronie nadawcy.',
         'The payment arrived before the process got there. Thanks to the TTL the message waited in the buffer and was correlated the moment the subscription opened, with no error and no retry on the sender\'s side.'), colw=250)


VIS = [
    (2, 4, _buffer(True), _buffer(False)),
]
