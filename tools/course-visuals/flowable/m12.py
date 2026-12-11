from vis import *


def _route(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 30, 160, 50, 'orders', t('temat Kafki', 'Kafka topic'), 'mute'),
        (20, 110, 160, 50, 'payments', t('temat Kafki', 'Kafka topic'), 'mute'),
        (20, 190, 160, 50, 'shipping', t('temat Kafki', 'Kafka topic'), 'mute'),
        (230, 30, 180, 50, 'ordersInbound', 'fixedValue orderPlaced'),
        (230, 110, 180, 50, 'paymentsInbound', 'jsonField type'),
        (230, 190, 180, 50, 'shippingOutbound', 'serializer json'),
        (460, 30, 170, 130, 'Event Registry', t('rozpoznanie i korelacja', 'recognition, correlation'), 'pri'),
        (690, 30, 150, 130, t('Proces', 'Process'), t('start, czekanie', 'start, wait'), 'acc'),
        (460, 190, 170, 50, 'send-event', t('zadanie serwisowe', 'service task')),
    ]
    lines = [
        ('M182 55H228', '', 0, 0),
        ('M182 135H228', '', 0, 0),
        ('M412 55H458', '', 0, 0),
        ('M412 135H458', '', 0, 0),
        ('M632 95H688', '', 0, 0),
        ('M765 162V215H632', '', 0, 0),
        ('M458 215H412', '', 0, 0),
        ('M228 215H182', '', 0, 0),
    ]
    return flow(860, 258, boxes, lines,
        t('Kanały przychodzące czytają tematy i rozpoznają zdarzenia, rejestr dopasowuje je do definicji procesu albo do czekających instancji, a zadanie send-event wysyła zdarzenie kanałem wychodzącym.',
          'Inbound channels read the topics and recognise events, the registry matches them to a process definition or to waiting instances, and the send-event task sends an event through the outbound channel.'))


def _resend(pl):
    t = (lambda a, b: a if pl else b)
    A, B, K = t('Wykonawca jobów', 'Job executor'), t('Baza silnika', 'Engine database'), 'Kafka: shipping'
    return seq([A, B, K], [
        (A, K, t('send-event: orderShipped ORD-RB', 'send-event: orderShipped ORD-RB'), False),
        (A, B, t('skrypt rzuca wyjątek, rollback', 'script throws, rollback'), True),
        (B, A, t('job wraca, retries − 1', 'job back, retries − 1'), True),
        (A, K, t('ponowienie: ta sama wiadomość drugi raz', 'retry: the same message again'), False),
        (A, B, t('znowu rollback', 'rollback again'), True),
    ], t('Wysyłka na Kafkę nie jest częścią transakcji bazy. Wycofanie transakcji zostawia wiadomość na temacie, a każde ponowienie joba wysyła ją znowu.',
         'Sending to Kafka is not part of the database transaction. A rollback leaves the message on the topic, and every job retry sends it again.'), colw=280)


def _term(pl):
    t = (lambda a, b: a if pl else b)
    return term('kafka', f"""
$ docker compose up -d  # {t('jeden węzeł, tryb KRaft', 'one node, KRaft mode')}
> Container kafka  Started
$ docker exec -i kafka /opt/kafka/bin/kafka-console-producer.sh \\
~     --bootstrap-server localhost:9092 --topic orders
~ {{"orderId":"ORD-12","customer":"ACME","total":99.5}}
$ docker exec -i kafka /opt/kafka/bin/kafka-console-producer.sh \\
~     --bootstrap-server localhost:9092 --topic payments
~ {{"type":"orderPaid","orderId":"ORD-12","amount":99.5}}
$ docker exec kafka /opt/kafka/bin/kafka-console-consumer.sh \\
~     --bootstrap-server localhost:9092 --topic shipping --from-beginning
> {{"orderId":"ORD-12","carrier":"DHL"}}
$ docker exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --list
~ __consumer_offsets
~ orders
~ payments
~ shipping
""", t('Cała droga zamówienia z konsoli: zamówienie startuje proces, płatność go budzi, a na temacie shipping pojawia się zdarzenie wysłane przez proces.',
       'The whole order route from the console: the order starts the process, the payment wakes it up, and the event sent by the process appears on the shipping topic.'))


VIS = [
    (1, 7, _route(True), _route(False)),
    (5, 6, _resend(True), _resend(False)),
    (6, 5, _term(True), _term(False)),
]
