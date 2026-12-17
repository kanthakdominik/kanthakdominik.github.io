from vis import *


def _flow(pl):
    t = (lambda a, b: a if pl else b)
    shop, k, svc, bank = t('Sklep', 'Shop'), 'Kafka', t('Usługa procesu', 'Process service'), t('Bank', 'Bank')
    msgs = [
        (shop, k, 'orders: {id: C-2}'),
        (k, svc, t('CloudEvent → nowa instancja', 'CloudEvent → new instance')),
        (svc, svc, t('czeka na payments', 'waits for payments')),
        (bank, k, 'payments: {orderId: C-2}'),
        (k, svc, t('orderId = order.id → C-2', 'orderId = order.id → C-2')),
        (svc, k, 'shipments (CloudEvent)'),
        (k, shop, t('zamówienie do wysyłki', 'order ready to ship'), True),
    ]
    return seq([shop, k, svc, bank], msgs,
               t('Proces zamówienia sterowany trzema tematami. Zamówienie tworzy instancję, płatność trafia do właściwej instancji dzięki korelacji po numerze zamówienia, a zdarzenie końcowe publikuje wysyłkę z rozszerzeniami Kogito.',
                 'The order process driven by three topics. The order creates an instance, the payment reaches the right instance through correlation by order number, and the end event publishes the shipment with Kogito extensions.'),
               colw=210, rowh=40)


VIS = [
    (4, 7, _flow(True), _flow(False)),
]
