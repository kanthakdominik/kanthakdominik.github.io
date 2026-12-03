"""Diagrams for the Participants and collaboration chapter.
Run: python3 tools/diagrams/collaboration.py"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from bpmnlib import N, D, fl

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'public', 'diagrams', 'bpmn')
YES, NO = N('yes', 'tak'), N('no', 'nie')

pools = D(
    'Pools',
    nodes=[
        dict(id='Received', type='startEvent', def_='message', name=N('Order received', 'Zamówienie otrzymane'), x=192, y=232),
        dict(id='Check', type='task', name=N('Check order', 'Sprawdź zamówienie'), x=270, y=210),
        dict(id='Confirm', type='sendTask', name=N('Confirm order', 'Potwierdź zamówienie'), x=420, y=210),
        dict(id='Ship', type='task', name=N('Ship goods', 'Wyślij towar'), x=570, y=210),
        dict(id='Notice', type='endEvent', def_='message', name=N('Shipping notice sent', 'Awizo wysłane'), x=722, y=232),
    ],
    flows=fl(('Received', 'Check'), ('Check', 'Confirm'), ('Confirm', 'Ship'), ('Ship', 'Notice')),
    pools=[
        dict(id='Customer', name=N('Customer', 'Klient'), bounds=(130, 40, 720, 70)),
        dict(id='Shop', name=N('Online shop', 'Sklep internetowy'), bounds=(130, 150, 720, 180), process=True),
    ],
    msgflows=[
        dict(id='M1', src='Customer', tgt='Received', name=N('order', 'zamówienie'), wp=[(210, 110), (210, 232)], lbl=(216, 122, 60)),
        dict(id='M2', src='Confirm', tgt='Customer', name=N('confirmation', 'potwierdzenie'), wp=[(470, 210), (470, 110)], lbl=(476, 122, 80)),
        dict(id='M3', src='Notice', tgt='Customer', name=N('shipping notice', 'awizo'), wp=[(740, 232), (740, 110)], lbl=(746, 122, 90)),
    ],
)

lane_flows = fl(('Reported', 'Register'), ('Register', 'Assess'), ('Assess', 'Justified'),
                ('Justified', 'Reject'), ('Reject', 'Rejected'), ('Justified', 'Pay'), ('Pay', 'Paid'))
lane_flows[3].update(name=NO, lbl=(622, 140, 30))
lane_flows[5].update(name=YES, lbl=(622, 320, 30))
lanes = D(
    'Lanes',
    nodes=[
        dict(id='Reported', type='startEvent', def_='message', name=N('Claim reported', 'Szkoda zgłoszona'), x=222, y=87, lane='LService'),
        dict(id='Register', type='task', name=N('Register claim', 'Zarejestruj szkodę'), x=290, y=65, lane='LService'),
        dict(id='Assess', type='userTask', name=N('Assess damage', 'Oceń szkodę'), x=440, y=195, lane='LAdjuster'),
        dict(id='Justified', type='exclusiveGateway', name=N('Claim justified?', 'Roszczenie zasadne?'), x=590, y=210, lane='LAdjuster', lbl=(645, 222, 80)),
        dict(id='Reject', type='sendTask', name=N('Send rejection', 'Wyślij odmowę'), x=700, y=65, lane='LService'),
        dict(id='Rejected', type='endEvent', name=N('Claim rejected', 'Szkoda odrzucona'), x=852, y=87, lane='LService'),
        dict(id='Pay', type='serviceTask', name=N('Pay out compensation', 'Wypłać odszkodowanie'), x=700, y=325, lane='LPayments'),
        dict(id='Paid', type='endEvent', name=N('Compensation paid', 'Odszkodowanie wypłacone'), x=852, y=347, lane='LPayments'),
    ],
    flows=lane_flows,
    pools=[dict(id='Insurer', name=N('Insurance company', 'Towarzystwo ubezpieczeniowe'), bounds=(130, 40, 830, 390), process=True)],
    lanes=[
        dict(id='LService', name=N('Customer service', 'Obsługa klienta'), bounds=(160, 40, 800, 130)),
        dict(id='LAdjuster', name=N('Claims adjuster', 'Likwidator szkód'), bounds=(160, 170, 800, 130)),
        dict(id='LPayments', name=N('Payment system', 'System płatności'), bounds=(160, 300, 800, 130)),
    ],
)

msg = D(
    'MessageFlow',
    nodes=[
        dict(id='Need', type='startEvent', pool='Customer', name=N('Product needed', 'Potrzebny produkt'), x=192, y=112),
        dict(id='Place', type='sendTask', pool='Customer', name=N('Place order', 'Złóż zamówienie'), x=260, y=90),
        dict(id='Confirmed', type='intermediateCatchEvent', def_='message', pool='Customer', name=N('Confirmation received', 'Potwierdzenie otrzymane'), x=552, y=112, lbl=(520, 84, 100)),
        dict(id='Placed', type='endEvent', pool='Customer', name=N('Order placed', 'Zamówienie złożone'), x=672, y=112),
        dict(id='Received', type='startEvent', def_='message', pool='Shop', name=N('Order received', 'Zamówienie otrzymane'), x=292, y=342, lbl=(222, 382, 90)),
        dict(id='Check', type='task', pool='Shop', name=N('Check order', 'Sprawdź zamówienie'), x=370, y=320),
        dict(id='SendConf', type='sendTask', pool='Shop', name=N('Send confirmation', 'Wyślij potwierdzenie'), x=520, y=320),
        dict(id='Accepted', type='endEvent', pool='Shop', name=N('Order accepted', 'Zamówienie przyjęte'), x=672, y=342),
    ],
    flows=fl(('Need', 'Place'), ('Place', 'Confirmed'), ('Confirmed', 'Placed'),
             ('Received', 'Check'), ('Check', 'SendConf'), ('SendConf', 'Accepted')),
    pools=[
        dict(id='Customer', name=N('Customer', 'Klient'), bounds=(130, 40, 640, 180), process=True),
        dict(id='Shop', name=N('Online shop', 'Sklep internetowy'), bounds=(130, 260, 640, 180), process=True),
    ],
    msgflows=[
        dict(id='M1', src='Place', tgt='Received', name=N('order', 'zamówienie'), wp=[(310, 170), (310, 342)], lbl=(316, 232, 60)),
        dict(id='M2', src='SendConf', tgt='Confirmed', name=N('confirmation', 'potwierdzenie'), wp=[(570, 320), (570, 148)], lbl=(576, 232, 80)),
    ],
)

collab_flows = fl(('Received', 'Stock'), ('Stock', 'InStock'), ('InStock', 'Merge'), ('InStock', 'OrderSup'),
                  ('OrderSup', 'Delivered'), ('Delivered', 'Merge'), ('Merge', 'Ship'), ('Ship', 'Notice'))
collab_flows[2].update(name=YES, lbl=(450, 232, 30))
collab_flows[3].update(name=NO, lbl=(422, 300, 20))
collab_flows[5]['wp'] = [(666, 370), (775, 370), (775, 275)]
collab = D(
    'CollaborationDiagram',
    nodes=[
        dict(id='Received', type='startEvent', def_='message', name=N('Order received', 'Zamówienie otrzymane'), x=182, y=232),
        dict(id='Stock', type='serviceTask', name=N('Check stock', 'Sprawdź stan magazynu'), x=250, y=210),
        dict(id='InStock', type='exclusiveGateway', name=N('In stock?', 'Towar dostępny?'), x=390, y=225),
        dict(id='OrderSup', type='sendTask', name=N('Order from supplier', 'Zamów u dostawcy'), x=480, y=330),
        dict(id='Delivered', type='intermediateCatchEvent', def_='message', name=N('Goods delivered', 'Towar dostarczony'), x=630, y=352, lbl=(672, 326, 90)),
        dict(id='Merge', type='exclusiveGateway', x=750, y=225),
        dict(id='Ship', type='task', name=N('Ship order', 'Wyślij zamówienie'), x=830, y=210),
        dict(id='Notice', type='endEvent', def_='message', name=N('Shipping notice sent', 'Awizo wysłane'), x=982, y=232),
    ],
    flows=collab_flows,
    pools=[
        dict(id='Customer', name=N('Customer', 'Klient'), bounds=(130, 40, 1000, 70)),
        dict(id='Shop', name=N('Online shop', 'Sklep internetowy'), bounds=(130, 150, 1000, 300), process=True),
        dict(id='Supplier', name=N('Supplier', 'Dostawca'), bounds=(130, 490, 1000, 70)),
    ],
    msgflows=[
        dict(id='M1', src='Customer', tgt='Received', name=N('order', 'zamówienie'), wp=[(200, 110), (200, 232)], lbl=(206, 160, 60)),
        dict(id='M2', src='OrderSup', tgt='Supplier', name=N('purchase order', 'zamówienie zakupu'), wp=[(530, 410), (530, 490)], lbl=(536, 440, 90)),
        dict(id='M3', src='Supplier', tgt='Delivered', name=N('delivery note', 'dowód dostawy'), wp=[(648, 490), (648, 388)], lbl=(654, 440, 80)),
        dict(id='M4', src='Notice', tgt='Customer', name=N('shipping notice', 'awizo'), wp=[(1000, 232), (1000, 110)], lbl=(1006, 160, 90)),
    ],
)

if __name__ == '__main__':
    for d, name in ((pools, 'pools'), (lanes, 'lanes'), (msg, 'message-flow'), (collab, 'collaboration-diagram')):
        d.write(OUT, name)
