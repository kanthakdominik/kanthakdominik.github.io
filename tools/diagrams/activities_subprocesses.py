"""Diagrams for the Activities chapter, part 2 (sub-processes, call activity, loops, multi-instance).
Run: python3 tools/diagrams/activities_subprocesses.py"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from bpmnlib import N, D, fl

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'public', 'diagrams', 'bpmn')
YES, NO = N('yes', 'tak'), N('no', 'nie')

embedded = D(
    'EmbeddedSubprocess',
    nodes=[
        dict(id='Received', type='startEvent', name=N('Application received', 'Wniosek złożony'), x=152, y=212),
        dict(id='CheckApp', type='subProcess', name=N('Check application', 'Sprawdź wniosek'), x=230, y=110, w=440, h=240),
        dict(id='InStart', type='startEvent', parent='CheckApp', x=262, y=212),
        dict(id='CheckDocs', type='userTask', parent='CheckApp', name=N('Check documents', 'Sprawdź dokumenty'), x=330, y=190),
        dict(id='VerifyId', type='userTask', parent='CheckApp', name=N('Verify identity', 'Zweryfikuj tożsamość'), x=470, y=190),
        dict(id='InEnd', type='endEvent', parent='CheckApp', name=N('Application checked', 'Wniosek sprawdzony'), x=612, y=212),
        dict(id='TenDays', type='boundaryEvent', def_='timer', attached='CheckApp', name=N('10 days', '10 dni'), x=432, y=332, lbl=(456, 370, 50)),
        dict(id='Close', type='sendTask', name=N('Close incomplete application', 'Zamknij niekompletny wniosek'), x=520, y=390),
        dict(id='Closed', type='endEvent', name=N('Application closed', 'Wniosek zamknięty'), x=672, y=412),
        dict(id='Decide', type='userTask', name=N('Decide on application', 'Rozstrzygnij wniosek'), x=720, y=190),
        dict(id='Decided', type='endEvent', name=N('Decision made', 'Decyzja podjęta'), x=872, y=212),
    ],
    flows=fl(('Received', 'CheckApp'), ('CheckApp', 'Decide'), ('Decide', 'Decided'), ('TenDays', 'Close'), ('Close', 'Closed'),
             ('InStart', 'CheckDocs'), ('CheckDocs', 'VerifyId'), ('VerifyId', 'InEnd')),
)

event_sub = D(
    'EventSubprocess',
    nodes=[
        dict(id='Received', type='startEvent', def_='message', name=N('Order received', 'Zamówienie otrzymane'), x=192, y=102),
        dict(id='Prepare', type='task', name=N('Prepare order', 'Przygotuj zamówienie'), x=270, y=80),
        dict(id='Ship', type='task', name=N('Ship order', 'Wyślij zamówienie'), x=420, y=80),
        dict(id='Shipped', type='endEvent', name=N('Order shipped', 'Zamówienie wysłane'), x=572, y=102),
        dict(id='AddrSub', type='subProcess', triggered=True, name=N('Change of address', 'Zmiana adresu'), x=160, y=220, w=320, h=150),
        dict(id='AddrChanged', type='startEvent', def_='message', interrupting=False, parent='AddrSub', name=N('Address changed', 'Adres zmieniony'), x=192, y=282),
        dict(id='UpdateAddr', type='task', parent='AddrSub', name=N('Update address', 'Zaktualizuj adres'), x=270, y=260),
        dict(id='AddrUpdated', type='endEvent', parent='AddrSub', name=N('Address updated', 'Adres zaktualizowany'), x=402, y=282),
        dict(id='CancelSub', type='subProcess', triggered=True, name=N('Cancellation', 'Anulowanie'), x=510, y=220, w=320, h=150),
        dict(id='Cancelled', type='startEvent', def_='message', parent='CancelSub', name=N('Order cancelled', 'Zamówienie anulowane'), x=542, y=282),
        dict(id='Refund', type='serviceTask', parent='CancelSub', name=N('Refund payment', 'Zwróć płatność'), x=620, y=260),
        dict(id='Refunded', type='endEvent', parent='CancelSub', name=N('Payment refunded', 'Płatność zwrócona'), x=752, y=282),
    ],
    flows=fl(('Received', 'Prepare'), ('Prepare', 'Ship'), ('Ship', 'Shipped'),
             ('AddrChanged', 'UpdateAddr'), ('UpdateAddr', 'AddrUpdated'), ('Cancelled', 'Refund'), ('Refund', 'Refunded')),
)

adhoc = D(
    'AdHocSubprocess',
    nodes=[
        dict(id='Commissioned', type='startEvent', name=N('Article commissioned', 'Artykuł zamówiony'), x=152, y=212),
        dict(id='Write', type='adHocSubProcess', name=N('Write article', 'Napisz artykuł'), x=230, y=110, w=460, h=240),
        dict(id='Research', type='task', parent='Write', name=N('Research topic', 'Zbadaj temat'), x=260, y=150),
        dict(id='Interview', type='task', parent='Write', name=N('Interview expert', 'Porozmawiaj z ekspertem'), x=410, y=150),
        dict(id='Draft', type='task', parent='Write', name=N('Write draft', 'Napisz szkic'), x=560, y=150),
        dict(id='Images', type='task', parent='Write', name=N('Find illustrations', 'Znajdź ilustracje'), x=330, y=250),
        dict(id='Facts', type='task', parent='Write', name=N('Check facts', 'Sprawdź fakty'), x=490, y=250),
        dict(id='Publish', type='task', name=N('Publish article', 'Opublikuj artykuł'), x=740, y=190),
        dict(id='Published', type='endEvent', name=N('Article published', 'Artykuł opublikowany'), x=892, y=212),
    ],
    flows=fl(('Commissioned', 'Write'), ('Write', 'Publish'), ('Publish', 'Published')),
)

call = D(
    'CallActivity',
    nodes=[
        dict(id='Received', type='startEvent', def_='message', name=N('Order received', 'Zamówienie otrzymane'), x=152, y=182),
        dict(id='Check', type='userTask', name=N('Check order', 'Sprawdź zamówienie'), x=230, y=160),
        dict(id='Collect', type='callActivity', called='CollectPayment', name=N('Collect payment', 'Pobierz płatność'), x=380, y=160),
        dict(id='Failed', type='boundaryEvent', def_='error', attached='Collect', name=N('Payment failed', 'Płatność nieudana'), x=412, y=222, lbl=(436, 258, 80)),
        dict(id='CancelOrder', type='sendTask', name=N('Cancel order', 'Anuluj zamówienie'), x=520, y=300),
        dict(id='OrderCancelled', type='endEvent', name=N('Order cancelled', 'Zamówienie anulowane'), x=672, y=322),
        dict(id='ShipOrder', type='callActivity', called='ShipOrder', name=N('Ship order', 'Wyślij zamówienie'), x=550, y=160),
        dict(id='Completed', type='endEvent', name=N('Order completed', 'Zamówienie zrealizowane'), x=702, y=182),
    ],
    flows=fl(('Received', 'Check'), ('Check', 'Collect'), ('Collect', 'ShipOrder'), ('ShipOrder', 'Completed'),
             ('Failed', 'CancelOrder'), ('CancelOrder', 'OrderCancelled')),
)

loop_flows = fl(('S1', 'Revise1'), ('Revise1', 'E1'),
                ('S2', 'Merge'), ('Merge', 'Revise2'), ('Revise2', 'Accepted'), ('Accepted', 'E2'))
loop_flows.append(dict(id='F7', src='Accepted', tgt='Merge', name=NO, lbl=(501, 334, 20),
                       wp=[(495, 325), (495, 370), (255, 370), (255, 325)]))
loop_flows[5].update(name=YES, lbl=(530, 284, 30))
loops = D(
    'Loops',
    nodes=[
        dict(id='S1', type='startEvent', name=N('Draft ready', 'Szkic gotowy'), x=152, y=102),
        dict(id='Revise1', type='userTask', loop='standard', name=N('Revise draft', 'Popraw szkic'), x=320, y=80),
        dict(id='E1', type='endEvent', name=N('Draft accepted', 'Szkic przyjęty'), x=572, y=102),
        dict(id='S2', type='startEvent', name=N('Draft ready', 'Szkic gotowy'), x=152, y=282),
        dict(id='Merge', type='exclusiveGateway', x=230, y=275),
        dict(id='Revise2', type='userTask', name=N('Revise draft', 'Popraw szkic'), x=320, y=260),
        dict(id='Accepted', type='exclusiveGateway', name=N('Draft accepted?', 'Szkic przyjęty?'), x=470, y=275),
        dict(id='E2', type='endEvent', name=N('Draft accepted', 'Szkic przyjęty'), x=572, y=282),
    ],
    flows=loop_flows,
)

mi_flows = fl(('Needed', 'Obtain'), ('Obtain', 'Merge'), ('Merge', 'Compare'), ('Compare', 'Chosen'))
mi_flows.append(dict(id='F5', src='SevenDays', tgt='Merge', wp=[(310, 258), (310, 300), (375, 300), (375, 225)]))
multi = D(
    'MultiInstance',
    nodes=[
        dict(id='Needed', type='startEvent', name=N('Purchase needed', 'Potrzebny zakup'), x=152, y=182),
        dict(id='Obtain', type='subProcess', collapsed=True, loop='parallel', name=N('Obtain supplier quote', 'Pozyskaj wycenę dostawcy'), x=230, y=160, w=100, h=80),
        dict(id='SevenDays', type='boundaryEvent', def_='timer', attached='Obtain', name=N('7 days', '7 dni'), x=292, y=222, lbl=(316, 262, 40)),
        dict(id='Merge', type='exclusiveGateway', x=350, y=175),
        dict(id='Compare', type='userTask', name=N('Compare quotes', 'Porównaj wyceny'), x=440, y=160),
        dict(id='Chosen', type='endEvent', name=N('Supplier chosen', 'Dostawca wybrany'), x=592, y=182),
    ],
    flows=mi_flows,
)

for d, name in ((embedded, 'embedded-subprocess'), (event_sub, 'event-subprocess'), (adhoc, 'ad-hoc-subprocess'),
                (call, 'call-activity'), (loops, 'loops'), (multi, 'multi-instance')):
    d.write(OUT, name)
print('ok')
