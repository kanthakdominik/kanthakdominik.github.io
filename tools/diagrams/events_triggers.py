"""Diagrams for the Events chapter, part 2 (one page per trigger). Run: python3 tools/diagrams/events_triggers.py"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from bpmnlib import Diagram, N, SIZE

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'public', 'diagrams', 'bpmn')
GW = {'exclusiveGateway', 'parallelGateway', 'inclusiveGateway', 'eventBasedGateway'}


def route(nodes, flows):
    """Fill in simple orthogonal waypoints for flows given without wp."""
    by = {n['id']: n for n in nodes}

    def box(n):
        w, h = n.get('w') or SIZE[n['type']][0], n.get('h') or SIZE[n['type']][1]
        return n['x'], n['y'], w, h

    for f in flows:
        if 'wp' in f:
            continue
        s, t = by[f['src']], by[f['tgt']]
        sx, sy, sw, sh = box(s)
        tx, ty, tw, th = box(t)
        scx, scy, tcx, tcy = sx + sw / 2, sy + sh / 2, tx + tw / 2, ty + th / 2
        if abs(scy - tcy) < 1:
            wp = [(sx + sw, scy), (tx, tcy)]
        elif s['type'] == 'boundaryEvent' or s['type'] in GW:
            yy = sy + sh if tcy > scy else sy
            wp = [(scx, yy), (scx, tcy), (tx, tcy)]
        elif t['type'] in GW:
            yy = ty if scy < tcy else ty + th
            wp = [(sx + sw, scy), (tcx, scy), (tcx, yy)]
        else:
            mx = (sx + sw + tx) / 2
            wp = [(sx + sw, scy), (mx, scy), (mx, tcy), (tx, tcy)]
        f['wp'] = [(int(x), int(y)) for x, y in wp]


def D(did, nodes, flows, **kw):
    for n in nodes:
        if 'def_' in n:
            n['def'] = n.pop('def_')
    route(nodes, flows)
    return Diagram(did, nodes, flows, **kw)


def fl(*pairs):
    return [dict(id=f'F{i + 1}', src=a, tgt=b) for i, (a, b) in enumerate(pairs)]


YES, NO = N('yes', 'tak'), N('no', 'nie')

# ---------------------------------------------------------------- message
message = D(
    'MessageEvents',
    nodes=[
        dict(id='OrderReceived', type='startEvent', def_='message', name=N('Order received', 'Zamówienie otrzymane'), x=192, y=252),
        dict(id='CheckAvailability', type='task', name=N('Check availability', 'Sprawdź dostępność'), x=270, y=230),
        dict(id='ConfirmationSent', type='intermediateThrowEvent', def_='message', name=N('Confirmation sent', 'Potwierdzenie wysłane'), x=422, y=252),
        dict(id='PaymentReceived', type='intermediateCatchEvent', def_='message', name=N('Payment received', 'Płatność otrzymana'), x=532, y=252),
        dict(id='ShipOrder', type='task', name=N('Ship order', 'Wyślij zamówienie'), x=610, y=230),
        dict(id='NoticeSent', type='endEvent', def_='message', name=N('Shipping notice sent', 'Awizo wysłane'), x=762, y=252),
    ],
    flows=fl(('OrderReceived', 'CheckAvailability'), ('CheckAvailability', 'ConfirmationSent'),
             ('ConfirmationSent', 'PaymentReceived'), ('PaymentReceived', 'ShipOrder'), ('ShipOrder', 'NoticeSent')),
    pools=[
        dict(id='Customer', name=N('Customer', 'Klient'), bounds=(130, 40, 720, 70)),
        dict(id='Shop', name=N('Shop', 'Sklep'), bounds=(130, 170, 720, 190), process=True),
    ],
    msgflows=[
        dict(id='M1', src='Customer', tgt='OrderReceived', wp=[(210, 110), (210, 252)]),
        dict(id='M2', src='ConfirmationSent', tgt='Customer', wp=[(440, 252), (440, 110)]),
        dict(id='M3', src='Customer', tgt='PaymentReceived', wp=[(550, 110), (550, 252)]),
        dict(id='M4', src='NoticeSent', tgt='Customer', wp=[(780, 252), (780, 110)]),
    ],
)

# ---------------------------------------------------------------- timer
timer = D(
    'TimerEvents',
    nodes=[
        dict(id='EveryDay', type='startEvent', def_='timer', name=N('Every working day at 6:00', 'Każdy dzień roboczy o 6:00'), x=152, y=182),
        dict(id='ImportOrders', type='serviceTask', name=N('Import orders', 'Zaimportuj zamówienia'), x=230, y=160),
        dict(id='TwoHours', type='boundaryEvent', def_='timer', interrupting=False, attached='ImportOrders', name=N('2 hours', '2 godziny'), x=262, y=222, lbl=(286, 258, 50)),
        dict(id='NotifyOperator', type='task', name=N('Notify operator', 'Powiadom operatora'), x=330, y=300),
        dict(id='OperatorNotified', type='endEvent', name=N('Operator notified', 'Operator powiadomiony'), x=482, y=322),
        dict(id='SixPm', type='intermediateCatchEvent', def_='timer', name=N('18:00', 'Godzina 18:00'), x=392, y=182),
        dict(id='SendSummary', type='sendTask', name=N('Send daily summary', 'Wyślij podsumowanie dnia'), x=470, y=160),
        dict(id='SummarySent', type='endEvent', name=N('Summary sent', 'Podsumowanie wysłane'), x=622, y=182),
    ],
    flows=fl(('EveryDay', 'ImportOrders'), ('ImportOrders', 'SixPm'), ('SixPm', 'SendSummary'),
             ('SendSummary', 'SummarySent'), ('TwoHours', 'NotifyOperator'), ('NotifyOperator', 'OperatorNotified')),
)

# ---------------------------------------------------------------- error
err_flows = fl(('OrderConfirmed', 'ProcessPayment'), ('ProcessPayment', 'ShipOrder'), ('ShipOrder', 'OrderShipped'),
               ('PaymentFailed', 'AskOtherMethod'), ('AskOtherMethod', 'CustomerContacted'),
               ('InStart', 'ChargeCard'), ('ChargeCard', 'Accepted'), ('Accepted', 'PaymentDone'), ('Accepted', 'PaymentRefused'))
err_flows[7].update(name=YES, lbl=(540, 184, 30))
err_flows[8].update(name=NO, lbl=(511, 236, 20))
error = D(
    'ErrorEvents',
    nodes=[
        dict(id='OrderConfirmed', type='startEvent', name=N('Order confirmed', 'Zamówienie potwierdzone'), x=152, y=192),
        dict(id='ProcessPayment', type='subProcess', name=N('Process payment', 'Obsłuż płatność'), x=230, y=100, w=420, h=220),
        dict(id='InStart', type='startEvent', parent='ProcessPayment', x=262, y=182),
        dict(id='ChargeCard', type='serviceTask', parent='ProcessPayment', name=N('Charge card', 'Obciąż kartę'), x=330, y=160),
        dict(id='Accepted', type='exclusiveGateway', parent='ProcessPayment', name=N('Card accepted?', 'Karta przyjęta?'), x=480, y=175),
        dict(id='PaymentDone', type='endEvent', parent='ProcessPayment', name=N('Payment completed', 'Płatność zakończona'), x=582, y=182),
        dict(id='PaymentRefused', type='endEvent', def_='error', parent='ProcessPayment', name=N('Payment refused', 'Płatność odrzucona'), x=582, y=252),
        dict(id='PaymentFailed', type='boundaryEvent', def_='error', attached='ProcessPayment', name=N('Payment refused', 'Płatność odrzucona'), x=432, y=302, lbl=(456, 340, 90)),
        dict(id='AskOtherMethod', type='task', name=N('Ask for another payment method', 'Poproś o inną formę płatności'), x=520, y=370),
        dict(id='CustomerContacted', type='endEvent', name=N('Customer contacted', 'Klient powiadomiony'), x=672, y=392),
        dict(id='ShipOrder', type='task', name=N('Ship order', 'Wyślij zamówienie'), x=700, y=170),
        dict(id='OrderShipped', type='endEvent', name=N('Order shipped', 'Zamówienie wysłane'), x=852, y=192),
    ],
    flows=err_flows,
)

# ---------------------------------------------------------------- escalation
esc_flows = fl(('OrderConfirmed', 'PrepareDelivery'), ('PrepareDelivery', 'ShipOrder'), ('ShipOrder', 'OrderShipped'),
               ('DelayCaught', 'InformCustomer'), ('InformCustomer', 'CustomerInformed'),
               ('InStart', 'CheckStock'), ('CheckStock', 'Delay'), ('Delay', 'StockReady'), ('Delay', 'DelayReported'),
               ('DelayReported', 'OrderFromSupplier'), ('OrderFromSupplier', 'GoodsOrdered'))
esc_flows[7].update(name=NO, lbl=(520, 154, 20))
esc_flows[8].update(name=YES, lbl=(491, 206, 30))
escalation = D(
    'EscalationEvents',
    nodes=[
        dict(id='OrderConfirmed', type='startEvent', name=N('Order confirmed', 'Zamówienie potwierdzone'), x=152, y=187),
        dict(id='PrepareDelivery', type='subProcess', name=N('Prepare delivery', 'Przygotuj dostawę'), x=230, y=80, w=590, h=250),
        dict(id='InStart', type='startEvent', parent='PrepareDelivery', x=262, y=152),
        dict(id='CheckStock', type='task', parent='PrepareDelivery', name=N('Check stock', 'Sprawdź stan magazynu'), x=320, y=130),
        dict(id='Delay', type='exclusiveGateway', parent='PrepareDelivery', name=N('Delay expected?', 'Spodziewane opóźnienie?'), x=460, y=145, lbl=(420, 116, 130)),
        dict(id='StockReady', type='endEvent', parent='PrepareDelivery', name=N('Goods ready', 'Towar gotowy'), x=752, y=152),
        dict(id='DelayReported', type='intermediateThrowEvent', def_='escalation', parent='PrepareDelivery', name=N('Delay reported', 'Opóźnienie zgłoszone'), x=542, y=242),
        dict(id='OrderFromSupplier', type='task', parent='PrepareDelivery', name=N('Order from supplier', 'Zamów u dostawcy'), x=610, y=220),
        dict(id='GoodsOrdered', type='endEvent', parent='PrepareDelivery', name=N('Goods ordered', 'Towar zamówiony'), x=752, y=242),
        dict(id='DelayCaught', type='boundaryEvent', def_='escalation', interrupting=False, attached='PrepareDelivery', name=N('Delay reported', 'Opóźnienie zgłoszone'), x=312, y=312, lbl=(336, 346, 80)),
        dict(id='InformCustomer', type='sendTask', name=N('Inform customer about delay', 'Poinformuj klienta o opóźnieniu'), x=400, y=370),
        dict(id='CustomerInformed', type='endEvent', name=N('Customer informed', 'Klient poinformowany'), x=552, y=392),
        dict(id='ShipOrder', type='task', name=N('Ship order', 'Wyślij zamówienie'), x=870, y=165),
        dict(id='OrderShipped', type='endEvent', name=N('Order shipped', 'Zamówienie wysłane'), x=1022, y=187),
    ],
    flows=esc_flows,
)

# ---------------------------------------------------------------- compensation
comp_flows = fl(('TripOrdered', 'BookFlight'), ('BookFlight', 'BookHotel'), ('BookHotel', 'Charge'), ('Charge', 'Paid'),
                ('Paid', 'TripBooked'), ('Paid', 'BookingsUndone'))
comp_flows[4].update(name=YES, lbl=(740, 184, 30))
comp_flows[5].update(name=NO, lbl=(711, 236, 20))
compensation = D(
    'CompensationEvents',
    nodes=[
        dict(id='TripOrdered', type='startEvent', name=N('Trip ordered', 'Wycieczka zamówiona'), x=152, y=182),
        dict(id='BookFlight', type='serviceTask', name=N('Book flight', 'Zarezerwuj lot'), x=230, y=160),
        dict(id='FlightComp', type='boundaryEvent', def_='compensate', attached='BookFlight', x=262, y=222),
        dict(id='CancelFlight', type='serviceTask', compensation=True, name=N('Cancel flight', 'Anuluj lot'), x=230, y=300),
        dict(id='BookHotel', type='serviceTask', name=N('Book hotel', 'Zarezerwuj hotel'), x=380, y=160),
        dict(id='HotelComp', type='boundaryEvent', def_='compensate', attached='BookHotel', x=412, y=222),
        dict(id='CancelHotel', type='serviceTask', compensation=True, name=N('Cancel hotel', 'Anuluj hotel'), x=380, y=300),
        dict(id='Charge', type='serviceTask', name=N('Charge customer', 'Obciąż klienta'), x=530, y=160),
        dict(id='Paid', type='exclusiveGateway', name=N('Payment successful?', 'Płatność udana?'), x=680, y=175),
        dict(id='TripBooked', type='endEvent', name=N('Trip booked', 'Wycieczka zarezerwowana'), x=792, y=182),
        dict(id='BookingsUndone', type='endEvent', def_='compensate', name=N('Bookings undone', 'Rezerwacje wycofane'), x=792, y=282),
    ],
    flows=comp_flows,
    assocs=[
        dict(id='A1', src='FlightComp', tgt='CancelFlight', kind='comp', wp=[(280, 258), (280, 300)]),
        dict(id='A2', src='HotelComp', tgt='CancelHotel', kind='comp', wp=[(430, 258), (430, 300)]),
    ],
)

# ---------------------------------------------------------------- cancel
can_flows = fl(('TripOrdered', 'BookTrip'), ('BookTrip', 'SendTickets'), ('SendTickets', 'TripBooked'),
               ('TripCancelled', 'InformCustomer'), ('InformCustomer', 'BookingCancelled'),
               ('InStart', 'BookFlight'), ('BookFlight', 'Charge'), ('Charge', 'Charged'), ('Charged', 'Paid'), ('Charged', 'PaymentFailed'))
can_flows[8].update(name=YES, lbl=(680, 144, 30))
can_flows[9].update(name=NO, lbl=(651, 196, 20))
cancel = D(
    'CancelEvents',
    nodes=[
        dict(id='TripOrdered', type='startEvent', name=N('Trip ordered', 'Wycieczka zamówiona'), x=152, y=192),
        dict(id='BookTrip', type='transaction', name=N('Book trip', 'Zarezerwuj wycieczkę'), x=230, y=80, w=560, h=260),
        dict(id='InStart', type='startEvent', parent='BookTrip', x=262, y=142),
        dict(id='BookFlight', type='serviceTask', parent='BookTrip', name=N('Book flight', 'Zarezerwuj lot'), x=320, y=120),
        dict(id='FlightComp', type='boundaryEvent', def_='compensate', attached='BookFlight', parent='BookTrip', x=352, y=182),
        dict(id='CancelFlight', type='serviceTask', parent='BookTrip', compensation=True, name=N('Cancel flight', 'Anuluj lot'), x=320, y=250),
        dict(id='Charge', type='serviceTask', parent='BookTrip', name=N('Charge customer', 'Obciąż klienta'), x=470, y=120),
        dict(id='Charged', type='exclusiveGateway', parent='BookTrip', name=N('Charged?', 'Obciążono?'), x=620, y=135),
        dict(id='Paid', type='endEvent', parent='BookTrip', name=N('Paid', 'Opłacono'), x=722, y=142),
        dict(id='PaymentFailed', type='endEvent', def_='cancel', parent='BookTrip', name=N('Payment failed', 'Płatność nieudana'), x=722, y=232),
        dict(id='TripCancelled', type='boundaryEvent', def_='cancel', attached='BookTrip', name=N('Booking cancelled', 'Rezerwacja anulowana'), x=542, y=322, lbl=(566, 360, 90)),
        dict(id='InformCustomer', type='sendTask', name=N('Inform customer', 'Poinformuj klienta'), x=630, y=390),
        dict(id='BookingCancelled', type='endEvent', name=N('Trip not booked', 'Wycieczka niezarezerwowana'), x=782, y=412),
        dict(id='SendTickets', type='sendTask', name=N('Send tickets', 'Wyślij bilety'), x=840, y=170),
        dict(id='TripBooked', type='endEvent', name=N('Trip booked', 'Wycieczka zarezerwowana'), x=992, y=192),
    ],
    flows=can_flows,
    assocs=[dict(id='A1', src='FlightComp', tgt='CancelFlight', kind='comp', wp=[(370, 218), (370, 250)])],
)

# ---------------------------------------------------------------- signal
signal = D(
    'SignalEvents',
    nodes=[
        dict(id='OfferRequested', type='startEvent', name=N('Offer requested', 'Oferta zamówiona'), x=152, y=182),
        dict(id='PrepareOffer', type='task', name=N('Prepare offer', 'Przygotuj ofertę'), x=230, y=160),
        dict(id='SendOffer', type='sendTask', name=N('Send offer', 'Wyślij ofertę'), x=380, y=160),
        dict(id='CustomerReplied', type='intermediateCatchEvent', def_='message', name=N('Customer replied', 'Klient odpowiedział'), x=532, y=182),
        dict(id='ProcessReply', type='task', name=N('Process reply', 'Obsłuż odpowiedź'), x=610, y=160),
        dict(id='OfferClosed', type='endEvent', name=N('Offer closed', 'Oferta zamknięta'), x=762, y=182),
        dict(id='PriceUpdate', type='subProcess', triggered=True, name=N('Price list update', 'Zmiana cennika'), x=230, y=290, w=400, h=150),
        dict(id='PriceChanged', type='startEvent', def_='signal', interrupting=False, parent='PriceUpdate', name=N('Price list changed', 'Cennik zmieniony'), x=272, y=352),
        dict(id='Recalculate', type='task', parent='PriceUpdate', name=N('Recalculate offer', 'Przelicz ofertę'), x=350, y=330),
        dict(id='OfferUpdated', type='endEvent', parent='PriceUpdate', name=N('Offer updated', 'Oferta zaktualizowana'), x=522, y=352),
    ],
    flows=fl(('OfferRequested', 'PrepareOffer'), ('PrepareOffer', 'SendOffer'), ('SendOffer', 'CustomerReplied'),
             ('CustomerReplied', 'ProcessReply'), ('ProcessReply', 'OfferClosed'),
             ('PriceChanged', 'Recalculate'), ('Recalculate', 'OfferUpdated')),
)

# ---------------------------------------------------------------- link
link = D(
    'LinkEvents',
    nodes=[
        dict(id='OrderReceived', type='startEvent', name=N('Order received', 'Zamówienie otrzymane'), x=152, y=102),
        dict(id='CheckOrder', type='task', name=N('Check order', 'Sprawdź zamówienie'), x=230, y=80),
        dict(id='Reserve', type='task', name=N('Reserve goods', 'Zarezerwuj towar'), x=380, y=80),
        dict(id='ToPackingThrow', type='intermediateThrowEvent', def_='link', defname='Packing', name=N('To packing', 'Do pakowania'), x=532, y=102),
        dict(id='ToPackingCatch', type='intermediateCatchEvent', def_='link', defname='Packing', name=N('To packing', 'Do pakowania'), x=152, y=262),
        dict(id='Pack', type='task', name=N('Pack goods', 'Spakuj towar'), x=230, y=240),
        dict(id='Ship', type='task', name=N('Ship goods', 'Wyślij towar'), x=380, y=240),
        dict(id='OrderShipped', type='endEvent', name=N('Order shipped', 'Zamówienie wysłane'), x=532, y=262),
    ],
    flows=fl(('OrderReceived', 'CheckOrder'), ('CheckOrder', 'Reserve'), ('Reserve', 'ToPackingThrow'),
             ('ToPackingCatch', 'Pack'), ('Pack', 'Ship'), ('Ship', 'OrderShipped')),
)

# ---------------------------------------------------------------- conditional
conditional = D(
    'ConditionalEvents',
    nodes=[
        dict(id='StockLow', type='startEvent', def_='conditional', name=N('Stock below minimum', 'Stan poniżej minimum'), x=152, y=182),
        dict(id='PrepareOrder', type='userTask', name=N('Prepare purchase order', 'Przygotuj zamówienie'), x=230, y=160),
        dict(id='DemandDoubled', type='boundaryEvent', def_='conditional', interrupting=False, attached='PrepareOrder', name=N('Demand doubled', 'Popyt podwojony'), x=262, y=222, lbl=(286, 258, 60)),
        dict(id='Increase', type='task', name=N('Increase quantity', 'Zwiększ ilość'), x=340, y=300),
        dict(id='Increased', type='endEvent', name=N('Quantity increased', 'Ilość zwiększona'), x=492, y=322),
        dict(id='SendOrder', type='sendTask', name=N('Send order to supplier', 'Wyślij zamówienie do dostawcy'), x=380, y=160),
        dict(id='Delivered', type='intermediateCatchEvent', def_='message', name=N('Delivery received', 'Dostawa przyjęta'), x=532, y=182),
        dict(id='Replenished', type='endEvent', name=N('Stock replenished', 'Stan uzupełniony'), x=652, y=182),
    ],
    flows=fl(('StockLow', 'PrepareOrder'), ('PrepareOrder', 'SendOrder'), ('SendOrder', 'Delivered'),
             ('Delivered', 'Replenished'), ('DemandDoubled', 'Increase'), ('Increase', 'Increased')),
)

# ---------------------------------------------------------------- terminate
terminate = D(
    'TerminateEvents',
    nodes=[
        dict(id='ClaimRegistered', type='startEvent', name=N('Claim registered', 'Szkoda zgłoszona'), x=152, y=232),
        dict(id='ObtainDocument', type='subProcess', name=N('Obtain document', 'Zdobądź dokument'), x=230, y=100, w=560, h=300),
        dict(id='InStart', type='startEvent', parent='ObtainDocument', x=262, y=232),
        dict(id='Split', type='parallelGateway', parent='ObtainDocument', x=330, y=225),
        dict(id='SearchArchive', type='task', parent='ObtainDocument', name=N('Search the archive', 'Przeszukaj archiwum'), x=430, y=130),
        dict(id='FoundInArchive', type='endEvent', def_='terminate', parent='ObtainDocument', name=N('Found in archive', 'Znaleziony w archiwum'), x=702, y=152),
        dict(id='RequestCopy', type='sendTask', parent='ObtainDocument', name=N('Request copy from customer', 'Poproś klienta o kopię'), x=430, y=290),
        dict(id='CopyReceived', type='intermediateCatchEvent', def_='message', parent='ObtainDocument', name=N('Copy received', 'Kopia otrzymana'), x=602, y=312),
        dict(id='CopyObtained', type='endEvent', def_='terminate', parent='ObtainDocument', name=N('Copy obtained', 'Kopia zdobyta'), x=702, y=312),
        dict(id='Verify', type='task', name=N('Verify document', 'Zweryfikuj dokument'), x=840, y=210),
        dict(id='Verified', type='endEvent', name=N('Document verified', 'Dokument zweryfikowany'), x=992, y=232),
    ],
    flows=fl(('ClaimRegistered', 'ObtainDocument'), ('ObtainDocument', 'Verify'), ('Verify', 'Verified'),
             ('InStart', 'Split'), ('Split', 'SearchArchive'), ('SearchArchive', 'FoundInArchive'),
             ('Split', 'RequestCopy'), ('RequestCopy', 'CopyReceived'), ('CopyReceived', 'CopyObtained')),
)

for d, name in ((message, 'message-events'), (timer, 'timer-events'), (error, 'error-events'),
                (escalation, 'escalation-events'), (compensation, 'compensation-events'), (cancel, 'cancel-events'),
                (signal, 'signal-events'), (link, 'link-events'), (conditional, 'conditional-events'),
                (terminate, 'terminate-events')):
    d.write(OUT, name)
print('ok')
