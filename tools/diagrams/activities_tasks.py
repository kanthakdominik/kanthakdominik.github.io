"""Diagrams for the Activities chapter, part 1 (overview and task types). Run: python3 tools/diagrams/activities_tasks.py"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from bpmnlib import N, D, fl

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'public', 'diagrams', 'bpmn')
YES, NO = N('yes', 'tak'), N('no', 'nie')

overview = D(
    'ActivitiesOverview',
    nodes=[
        dict(id='OrderReceived', type='startEvent', def_='message', name=N('Order received', 'Zamówienie otrzymane'), x=152, y=182),
        dict(id='CheckOrder', type='userTask', name=N('Check order', 'Sprawdź zamówienie'), x=230, y=160),
        dict(id='ShippingMethod', type='businessRuleTask', name=N('Determine shipping method', 'Ustal sposób wysyłki'), x=380, y=160),
        dict(id='ChargeCard', type='serviceTask', name=N('Charge card', 'Obciąż kartę'), x=530, y=160),
        dict(id='PickItems', type='subProcess', collapsed=True, loop='parallel', name=N('Pick item', 'Skompletuj pozycję'), x=680, y=160, w=100, h=80),
        dict(id='PackParcel', type='manualTask', name=N('Pack parcel', 'Zapakuj paczkę'), x=830, y=160),
        dict(id='ShipOrder', type='callActivity', called='ShipmentProcess', name=N('Ship order', 'Wyślij zamówienie'), x=980, y=160),
        dict(id='OrderCompleted', type='endEvent', name=N('Order completed', 'Zamówienie zrealizowane'), x=1132, y=182),
    ],
    flows=fl(('OrderReceived', 'CheckOrder'), ('CheckOrder', 'ShippingMethod'), ('ShippingMethod', 'ChargeCard'),
             ('ChargeCard', 'PickItems'), ('PickItems', 'PackParcel'), ('PackParcel', 'ShipOrder'), ('ShipOrder', 'OrderCompleted')),
)

um_flows = fl(('Submitted', 'Approve'), ('Approve', 'Approved'), ('Approved', 'File'), ('File', 'Settled'),
              ('Approved', 'Rejected'), ('ThreeDays', 'Remind'), ('Remind', 'Reminded'))
um_flows[2].update(name=YES, lbl=(440, 184, 30))
um_flows[4].update(name=NO, lbl=(411, 236, 20))
user_manual = D(
    'UserManualTask',
    nodes=[
        dict(id='Submitted', type='startEvent', name=N('Expense report submitted', 'Rozliczenie złożone'), x=152, y=182),
        dict(id='Approve', type='userTask', name=N('Approve expense report', 'Zatwierdź rozliczenie'), x=230, y=160),
        dict(id='ThreeDays', type='boundaryEvent', def_='timer', interrupting=False, attached='Approve', name=N('3 days', '3 dni'), x=262, y=222, lbl=(286, 258, 40)),
        dict(id='Remind', type='sendTask', name=N('Remind approver', 'Przypomnij zatwierdzającemu'), x=330, y=320),
        dict(id='Reminded', type='endEvent', name=N('Approver reminded', 'Przypomnienie wysłane'), x=482, y=342),
        dict(id='Approved', type='exclusiveGateway', name=N('Approved?', 'Zatwierdzone?'), x=380, y=175),
        dict(id='File', type='manualTask', name=N('File paper receipts', 'Odłóż papierowe rachunki'), x=490, y=160),
        dict(id='Settled', type='endEvent', name=N('Report settled', 'Rozliczenie zamknięte'), x=642, y=182),
        dict(id='Rejected', type='endEvent', name=N('Report rejected', 'Rozliczenie odrzucone'), x=522, y=252),
    ],
    flows=um_flows,
)

service = D(
    'ServiceTask',
    nodes=[
        dict(id='Confirmed', type='startEvent', name=N('Order confirmed', 'Zamówienie potwierdzone'), x=152, y=182),
        dict(id='Reserve', type='serviceTask', name=N('Reserve stock', 'Zarezerwuj towar'), x=230, y=160),
        dict(id='OutOfStock', type='boundaryEvent', def_='error', attached='Reserve', name=N('Out of stock', 'Brak towaru'), x=262, y=222, lbl=(286, 258, 70)),
        dict(id='Inform', type='sendTask', name=N('Inform customer', 'Poinformuj klienta'), x=360, y=300),
        dict(id='Cancelled', type='endEvent', name=N('Order cancelled', 'Zamówienie anulowane'), x=512, y=322),
        dict(id='Invoice', type='serviceTask', name=N('Create invoice', 'Wystaw fakturę'), x=400, y=160),
        dict(id='Created', type='endEvent', name=N('Invoice created', 'Faktura wystawiona'), x=552, y=182),
    ],
    flows=fl(('Confirmed', 'Reserve'), ('Reserve', 'Invoice'), ('Invoice', 'Created'), ('OutOfStock', 'Inform'), ('Inform', 'Cancelled')),
)

send_receive = D(
    'SendReceiveTask',
    nodes=[
        dict(id='Requested', type='startEvent', name=N('Quote needed', 'Potrzebna wycena'), x=152, y=182),
        dict(id='SendRequest', type='sendTask', name=N('Send request to supplier', 'Wyślij zapytanie do dostawcy'), x=230, y=160),
        dict(id='ReceiveQuote', type='receiveTask', name=N('Receive supplier quote', 'Odbierz wycenę dostawcy'), x=380, y=160),
        dict(id='FiveDays', type='boundaryEvent', def_='timer', attached='ReceiveQuote', name=N('5 days', '5 dni'), x=412, y=222, lbl=(436, 258, 40)),
        dict(id='Other', type='userTask', name=N('Choose another supplier', 'Wybierz innego dostawcę'), x=500, y=300),
        dict(id='OtherChosen', type='endEvent', name=N('Other supplier chosen', 'Inny dostawca wybrany'), x=652, y=322),
        dict(id='Evaluate', type='userTask', name=N('Evaluate quote', 'Oceń wycenę'), x=550, y=160),
        dict(id='Evaluated', type='endEvent', name=N('Quote evaluated', 'Wycena oceniona'), x=702, y=182),
    ],
    flows=fl(('Requested', 'SendRequest'), ('SendRequest', 'ReceiveQuote'), ('ReceiveQuote', 'Evaluate'),
             ('Evaluate', 'Evaluated'), ('FiveDays', 'Other'), ('Other', 'OtherChosen')),
)

br_flows = fl(('Received', 'Assess'), ('Assess', 'Risk'), ('Risk', 'PayOut'), ('PayOut', 'Paid'), ('Risk', 'Review'), ('Review', 'Reviewed'))
br_flows[2].update(name=N('low', 'niskie'), lbl=(440, 184, 40))
br_flows[4].update(name=N('high', 'wysokie'), lbl=(411, 246, 50))
business_rule = D(
    'BusinessRuleTask',
    nodes=[
        dict(id='Received', type='startEvent', def_='message', name=N('Claim received', 'Szkoda zgłoszona'), x=152, y=182),
        dict(id='Assess', type='businessRuleTask', name=N('Assess claim risk', 'Oceń ryzyko szkody'), x=230, y=160),
        dict(id='Risk', type='exclusiveGateway', name=N('Risk?', 'Ryzyko?'), x=380, y=175),
        dict(id='PayOut', type='serviceTask', name=N('Pay out automatically', 'Wypłać automatycznie'), x=490, y=160),
        dict(id='Paid', type='endEvent', name=N('Claim paid', 'Szkoda wypłacona'), x=642, y=182),
        dict(id='Review', type='userTask', name=N('Review claim', 'Rozpatrz szkodę'), x=490, y=270),
        dict(id='Reviewed', type='endEvent', name=N('Claim reviewed', 'Szkoda rozpatrzona'), x=642, y=292),
    ],
    flows=br_flows,
)

for d, name in ((overview, 'activities-overview'), (user_manual, 'user-manual-task'), (service, 'service-task'),
                (send_receive, 'send-receive-task'), (business_rule, 'business-rule-task')):
    d.write(OUT, name)
print('ok')
