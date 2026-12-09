from vis import *


def _duplicate(pl):
    t = (lambda a, b: a if pl else b)
    actors = ['Worker A', 'Zeebe', 'Worker B', t('Bramka płatności', 'Payment gateway')]
    msgs = [
        ('Zeebe', 'Worker A', t('aktywuj job (timeout 5 min)', 'activate job (timeout 5 min)')),
        ('Worker A', t('Bramka płatności', 'Payment gateway'), t('obciąż 120 zł, klucz A-1001-charge', 'charge 120, key A-1001-charge')),
        ('Worker A', 'Worker A', t('awaria przed zakończeniem joba', 'crash before completing the job')),
        ('Zeebe', 'Zeebe', t('timeout minął, job znów dostępny', 'timeout passed, job available again')),
        ('Zeebe', 'Worker B', t('aktywuj ten sam job', 'activate the same job')),
        ('Worker B', t('Bramka płatności', 'Payment gateway'), t('obciąż 120 zł, klucz A-1001-charge', 'charge 120, key A-1001-charge')),
        (t('Bramka płatności', 'Payment gateway'), 'Worker B', t('już wykonane: zwracam pierwszy wynik', 'already done: returning the first result'), True),
        ('Worker B', 'Zeebe', t('zakończ job', 'complete job')),
    ]
    return seq(actors, msgs, t('Jeden z typowych scenariuszy powtórzenia. Bez klucza idempotencji klient zapłaciłby dwa razy; z kluczem drugie wywołanie tylko odczytuje wynik pierwszego.',
                               'One of the typical repetition scenarios. Without an idempotency key the customer would pay twice; with the key the second call only reads the result of the first.'),
               colw=200, rowh=40)


def _outbox(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (10, 20, 330, 150, '', '', 'mute'),
        (30, 70, 140, 60, t('Tabela zamówień', 'Orders table'), t('status = PAID', 'status = PAID')),
        (190, 70, 130, 60, 'outbox', t('„wyślij PaymentDone”', '“send PaymentDone”'), 'acc'),
        (420, 70, 150, 60, t('Przekaźnik', 'Relay'), t('czyta outbox co chwilę', 'polls the outbox'), 'pri'),
        (650, 70, 130, 60, 'Camunda', t('publikuj komunikat', 'publish message')),
    ]
    lines = [
        ('M320 100H418', t('odczyt', 'read'), 369, 92),
        ('M570 100H648', t('wysłanie', 'send'), 609, 92),
        ('M495 130V158H255V132', t('oznacz jako wysłane', 'mark as sent'), 435, 176, 'dash'),
    ]
    extra = f'<text x="30" y="44" font-weight="700">{t("Jedna lokalna transakcja bazy", "One local database transaction")}</text>'
    return flow(790, 190, boxes, lines,
        t('Transactional outbox: zmiana biznesowa i rekord do wysłania powstają razem albo wcale. Przekaźnik może wysłać rekord dwa razy, więc po stronie procesu korelacja powinna to znieść, na przykład przez stały messageId.',
          'Transactional outbox: the business change and the record to send are created together or not at all. The relay may send a record twice, so the process side should tolerate that, for example with a stable messageId.'),
        extra=extra)


VIS = [
    (1, 2, _duplicate(True), _duplicate(False)),
    (3, 4, _outbox(True), _outbox(False)),
]
