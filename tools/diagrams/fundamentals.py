"""Diagrams for the Fundamentals chapter. Run: python3 tools/diagrams/fundamentals.py"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from bpmnlib import Diagram, N

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'public', 'diagrams', 'bpmn')

# 1. Element families: one collaboration that uses every family once.
families = Diagram(
    'ElementFamilies',
    nodes=[
        dict(id='OrderReceived', type='startEvent', def_='message', name=N('Order received', 'Zamówienie otrzymane'), x=170, y=212, lane='LaneSales', lbl=(162, 252, 76)),
        dict(id='CheckOrder', type='task', name=N('Check order', 'Sprawdź zamówienie'), x=240, y=190, lane='LaneSales'),
        dict(id='OrderValid', type='exclusiveGateway', name=N('Order valid?', 'Zamówienie poprawne?'), x=390, y=205, lane='LaneSales'),
        dict(id='OrderRejected', type='endEvent', def_='message', name=N('Order rejected', 'Zamówienie odrzucone'), x=592, y=212, lane='LaneSales'),
        dict(id='PackGoods', type='task', name=N('Pack goods', 'Spakuj towar'), x=365, y=380, lane='LaneWarehouse'),
        dict(id='CourierPickup', type='intermediateCatchEvent', def_='timer', name=N('3 pm', 'Godzina 15:00'), x=512, y=402, lane='LaneWarehouse'),
        dict(id='HandOver', type='task', name=N('Hand over to courier', 'Przekaż kurierowi'), x=590, y=380, lane='LaneWarehouse'),
        dict(id='OrderShipped', type='endEvent', name=N('Order shipped', 'Zamówienie wysłane'), x=742, y=402, lane='LaneWarehouse'),
        dict(id='OrderData', type='dataObjectReference', name=N('Order', 'Zamówienie'), x=322, y=270, lbl=(300, 324, 80)),
        dict(id='WarehouseSystem', type='dataStoreReference', name=N('Warehouse system', 'System magazynowy'), x=230, y=395),
    ],
    flows=[
        dict(id='F1', src='OrderReceived', tgt='CheckOrder', wp=[(206, 230), (240, 230)]),
        dict(id='F2', src='CheckOrder', tgt='OrderValid', wp=[(340, 230), (390, 230)]),
        dict(id='F3', src='OrderValid', tgt='OrderRejected', name=N('no', 'nie'), wp=[(440, 230), (592, 230)], lbl=(452, 212, 24)),
        dict(id='F4', src='OrderValid', tgt='PackGoods', name=N('yes', 'tak'), wp=[(415, 255), (415, 380)], lbl=(422, 340, 24)),
        dict(id='F5', src='PackGoods', tgt='CourierPickup', wp=[(465, 420), (512, 420)]),
        dict(id='F6', src='CourierPickup', tgt='HandOver', wp=[(548, 420), (590, 420)]),
        dict(id='F7', src='HandOver', tgt='OrderShipped', wp=[(690, 420), (742, 420)]),
    ],
    msgflows=[
        dict(id='M1', src='Customer', tgt='OrderReceived', name=N('Order', 'Zamówienie'), wp=[(188, 100), (188, 212)], lbl=(196, 130, 80)),
        dict(id='M2', src='OrderRejected', tgt='Customer', name=N('Rejection', 'Odmowa'), wp=[(610, 212), (610, 100)], lbl=(618, 130, 80)),
    ],
    assocs=[
        dict(id='A1', src='CheckOrder', tgt='OrderData', kind='data-out', wp=[(340, 260), (340, 270)]),
        dict(id='A2', src='WarehouseSystem', tgt='PackGoods', kind='data-in', wp=[(280, 420), (365, 420)]),
        dict(id='A3', src='CourierPickup', tgt='Note', wp=[(541, 405), (700, 270)]),
    ],
    annotations=[dict(id='Note', text=N('The courier collects parcels once a day', 'Kurier odbiera paczki raz dziennie'), x=700, y=225, w=170, h=45)],
    groups=[dict(id='Shipping', name=N('Shipping', 'Wysyłka'), x=350, y=360, w=440, h=110, lbl=(700, 366, 80))],
    lanes=[
        dict(id='LaneSales', name=N('Sales', 'Sprzedaż'), bounds=(130, 160, 800, 180)),
        dict(id='LaneWarehouse', name=N('Warehouse', 'Magazyn'), bounds=(130, 340, 800, 160)),
    ],
    pools=[
        dict(id='Customer', name=N('Customer', 'Klient'), bounds=(100, 40, 830, 60)),
        dict(id='Shop', name=N('Online shop', 'Sklep internetowy'), bounds=(100, 160, 830, 340), process=True),
    ],
)

# 2. Sequence flow: conditional flow from an activity, default flows, conditions on a gateway.
seqflow = Diagram(
    'SequenceFlow',
    nodes=[
        dict(id='ClaimReceived', type='startEvent', name=N('Claim received', 'Zgłoszenie szkody otrzymane'), x=152, y=182),
        dict(id='AssessClaim', type='task', name=N('Assess claim', 'Oceń zgłoszenie'), x=230, y=160, default='F_Normal'),
        dict(id='AmountGw', type='exclusiveGateway', name=N('Amount?', 'Kwota szkody?'), x=380, y=175, default='F_Expert', below=True, lbl=(432, 228, 70)),
        dict(id='PayAuto', type='task', name=N('Pay automatically', 'Wypłać automatycznie'), x=500, y=80),
        dict(id='ExpertReview', type='task', name=N('Expert review', 'Ocena rzeczoznawcy'), x=500, y=240),
        dict(id='MergeGw', type='exclusiveGateway', x=640, y=175),
        dict(id='ClaimSettled', type='endEvent', name=N('Claim settled', 'Szkoda rozliczona'), x=742, y=182),
        dict(id='NotifyFraud', type='task', name=N('Notify fraud team', 'Powiadom dział ds. nadużyć'), x=330, y=340),
        dict(id='ClaimBlocked', type='endEvent', name=N('Claim blocked', 'Zgłoszenie wstrzymane'), x=482, y=362),
    ],
    flows=[
        dict(id='F1', src='ClaimReceived', tgt='AssessClaim', wp=[(188, 200), (230, 200)]),
        dict(id='F_Normal', src='AssessClaim', tgt='AmountGw', wp=[(330, 200), (380, 200)]),
        dict(id='F_Fraud', src='AssessClaim', tgt='NotifyFraud', cond=True, name=N('fraud suspected', 'podejrzenie nadużycia'), wp=[(280, 240), (280, 380), (330, 380)], lbl=(180, 300, 95)),
        dict(id='F_Small', src='AmountGw', tgt='PayAuto', cond=True, name=N('up to 1,000', 'do 1000 zł'), wp=[(405, 175), (405, 120), (500, 120)], lbl=(415, 100, 80)),
        dict(id='F_Expert', src='AmountGw', tgt='ExpertReview', wp=[(405, 225), (405, 280), (500, 280)]),
        dict(id='F2', src='PayAuto', tgt='MergeGw', wp=[(600, 120), (665, 120), (665, 175)]),
        dict(id='F3', src='ExpertReview', tgt='MergeGw', wp=[(600, 280), (665, 280), (665, 225)]),
        dict(id='F4', src='MergeGw', tgt='ClaimSettled', wp=[(690, 200), (742, 200)]),
        dict(id='F5', src='NotifyFraud', tgt='ClaimBlocked', wp=[(430, 380), (482, 380)]),
    ],
)

# 3. Tokens: parallel split and join.
tokens = Diagram(
    'Tokens',
    nodes=[
        dict(id='OrderPaid', type='startEvent', name=N('Order paid', 'Zamówienie opłacone'), x=152, y=182),
        dict(id='ConfirmOrder', type='task', name=N('Confirm order', 'Potwierdź zamówienie'), x=230, y=160),
        dict(id='Split', type='parallelGateway', x=380, y=175),
        dict(id='IssueInvoice', type='task', name=N('Issue invoice', 'Wystaw fakturę'), x=480, y=80),
        dict(id='PackGoods', type='task', name=N('Pack goods', 'Spakuj towar'), x=480, y=240),
        dict(id='Join', type='parallelGateway', x=630, y=175),
        dict(id='ShipOrder', type='task', name=N('Ship order', 'Wyślij zamówienie'), x=730, y=160),
        dict(id='OrderShipped', type='endEvent', name=N('Order shipped', 'Zamówienie wysłane'), x=882, y=182),
    ],
    flows=[
        dict(id='F1', src='OrderPaid', tgt='ConfirmOrder', wp=[(188, 200), (230, 200)]),
        dict(id='F2', src='ConfirmOrder', tgt='Split', wp=[(330, 200), (380, 200)]),
        dict(id='F3', src='Split', tgt='IssueInvoice', wp=[(405, 175), (405, 120), (480, 120)]),
        dict(id='F4', src='Split', tgt='PackGoods', wp=[(405, 225), (405, 280), (480, 280)]),
        dict(id='F5', src='IssueInvoice', tgt='Join', wp=[(580, 120), (655, 120), (655, 175)]),
        dict(id='F6', src='PackGoods', tgt='Join', wp=[(580, 280), (655, 280), (655, 225)]),
        dict(id='F7', src='Join', tgt='ShipOrder', wp=[(680, 200), (730, 200)]),
        dict(id='F8', src='ShipOrder', tgt='OrderShipped', wp=[(830, 200), (882, 200)]),
    ],
)

# 4. Reading a diagram: leave request.
leave = Diagram(
    'LeaveRequest',
    nodes=[
        dict(id='RequestSubmitted', type='startEvent', def_='message', name=N('Leave request submitted', 'Wniosek urlopowy złożony'), x=152, y=182),
        dict(id='ReviewRequest', type='userTask', name=N('Review leave request', 'Rozpatrz wniosek'), x=230, y=160),
        dict(id='NoDecision', type='boundaryEvent', def_='timer', name=N('2 days', '2 dni'), x=262, y=222, attached='ReviewRequest', interrupting=False, lbl=(200, 262, 56)),
        dict(id='SendReminder', type='sendTask', name=N('Remind manager', 'Przypomnij przełożonemu'), x=330, y=290),
        dict(id='ReminderSent', type='endEvent', name=N('Reminder sent', 'Przypomnienie wysłane'), x=482, y=312),
        dict(id='Approved', type='exclusiveGateway', name=N('Approved?', 'Zatwierdzony?'), x=380, y=175, below=True, lbl=(430, 228, 64)),
        dict(id='InformRejection', type='sendTask', name=N('Inform employee of rejection', 'Poinformuj pracownika o odmowie'), x=480, y=40),
        dict(id='LeaveRejected', type='endEvent', name=N('Leave rejected', 'Urlop odrzucony'), x=632, y=62),
        dict(id='Split', type='parallelGateway', x=480, y=175),
        dict(id='UpdateCalendar', type='serviceTask', name=N('Update leave calendar', 'Zaktualizuj kalendarz urlopów'), x=580, y=160),
        dict(id='NotifyTeam', type='sendTask', name=N('Notify team', 'Powiadom zespół'), x=580, y=260),
        dict(id='Join', type='parallelGateway', x=730, y=175),
        dict(id='LeaveApproved', type='endEvent', name=N('Leave approved', 'Urlop zatwierdzony'), x=812, y=182),
    ],
    flows=[
        dict(id='F1', src='RequestSubmitted', tgt='ReviewRequest', wp=[(188, 200), (230, 200)]),
        dict(id='F2', src='ReviewRequest', tgt='Approved', wp=[(330, 200), (380, 200)]),
        dict(id='F3', src='NoDecision', tgt='SendReminder', wp=[(280, 258), (280, 330), (330, 330)]),
        dict(id='F4', src='SendReminder', tgt='ReminderSent', wp=[(430, 330), (482, 330)]),
        dict(id='F_No', src='Approved', tgt='InformRejection', name=N('no', 'nie'), wp=[(405, 175), (405, 80), (480, 80)], lbl=(412, 130, 24)),
        dict(id='F5', src='InformRejection', tgt='LeaveRejected', wp=[(580, 80), (632, 80)]),
        dict(id='F_Yes', src='Approved', tgt='Split', name=N('yes', 'tak'), wp=[(430, 200), (480, 200)], lbl=(440, 182, 24)),
        dict(id='F6', src='Split', tgt='UpdateCalendar', wp=[(530, 200), (580, 200)]),
        dict(id='F7', src='Split', tgt='NotifyTeam', wp=[(505, 225), (505, 300), (580, 300)]),
        dict(id='F8', src='UpdateCalendar', tgt='Join', wp=[(680, 200), (730, 200)]),
        dict(id='F9', src='NotifyTeam', tgt='Join', wp=[(680, 300), (755, 300), (755, 225)]),
        dict(id='F10', src='Join', tgt='LeaveApproved', wp=[(780, 200), (812, 200)]),
    ],
)

for d in (families, seqflow, tokens, leave):
    for n in d.nodes:
        if 'def_' in n:
            n['def'] = {'message': 'message', 'timer': 'timer'}[n.pop('def_')]

families.write(OUT, 'element-families')
seqflow.write(OUT, 'sequence-flow')
tokens.write(OUT, 'tokens-parallel')
leave.write(OUT, 'leave-request')
print('ok')
