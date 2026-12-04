"""Diagrams for the Patterns chapter.
Run: python3 tools/diagrams/patterns.py"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from bpmnlib import N, D, fl

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'public', 'diagrams', 'bpmn')
YES, NO = N('yes', 'tak'), N('no', 'nie')

bp_flows = fl(('Received', 'Split'), ('Split', 'Pick'), ('Split', 'Invoice'), ('Pick', 'Join'), ('Invoice', 'Join'),
              ('Join', 'Express'), ('Express', 'Courier'), ('Express', 'Post'), ('Courier', 'Merge'), ('Post', 'Merge'),
              ('Merge', 'Shipped'))
bp_flows[6].update(name=YES, lbl=(622, 140, 30), cond=True)
bp_flows[7].update(name=NO, lbl=(622, 250, 20))
basic = D(
    'BasicPatterns',
    nodes=[
        dict(id='Received', type='startEvent', def_='message', name=N('Order received', 'Zamówienie otrzymane'), x=152, y=182),
        dict(id='Split', type='parallelGateway', x=240, y=175),
        dict(id='Pick', type='task', name=N('Pick goods', 'Skompletuj towar'), x=340, y=80),
        dict(id='Invoice', type='task', name=N('Create invoice', 'Wystaw fakturę'), x=340, y=240),
        dict(id='Join', type='parallelGateway', x=500, y=175),
        dict(id='Express', type='exclusiveGateway', name=N('Express delivery?', 'Dostawa ekspresowa?'), x=590, y=175,
             default='F8', lbl=(528, 140, 80)),
        dict(id='Courier', type='task', name=N('Send by courier', 'Wyślij kurierem'), x=700, y=80),
        dict(id='Post', type='task', name=N('Send by post', 'Wyślij pocztą'), x=700, y=240),
        dict(id='Merge', type='exclusiveGateway', x=860, y=175),
        dict(id='Shipped', type='endEvent', name=N('Order shipped', 'Zamówienie wysłane'), x=962, y=182),
    ],
    flows=bp_flows,
)

cancel = D(
    'CancelRegion',
    nodes=[
        dict(id='Paid', type='startEvent', name=N('Order paid', 'Zamówienie opłacone'), x=152, y=182),
        dict(id='Fulfil', type='subProcess', name=N('Fulfil order', 'Zrealizuj zamówienie'), x=230, y=100, w=480, h=200),
        dict(id='IStart', type='startEvent', parent='Fulfil', x=262, y=182),
        dict(id='Pick', type='task', parent='Fulfil', name=N('Pick goods', 'Skompletuj towar'), x=320, y=160),
        dict(id='Pack', type='task', parent='Fulfil', name=N('Pack parcel', 'Zapakuj paczkę'), x=470, y=160),
        dict(id='IEnd', type='endEvent', parent='Fulfil', x=622, y=182),
        dict(id='Ship', type='task', name=N('Hand over to carrier', 'Przekaż przewoźnikowi'), x=780, y=160),
        dict(id='Shipped', type='endEvent', name=N('Order shipped', 'Zamówienie wysłane'), x=932, y=182),
        dict(id='Cancelled', type='boundaryEvent', def_='message', attached='Fulfil', name=N('Cancellation received', 'Anulowanie otrzymane'),
             x=452, y=282, lbl=(360, 322, 90)),
        dict(id='Refund', type='task', name=N('Refund payment', 'Zwróć płatność'), x=560, y=360),
        dict(id='Refunded', type='endEvent', name=N('Order cancelled', 'Zamówienie anulowane'), x=712, y=382),
    ],
    flows=fl(('Paid', 'Fulfil'), ('IStart', 'Pick'), ('Pick', 'Pack'), ('Pack', 'IEnd'), ('Fulfil', 'Ship'),
             ('Ship', 'Shipped'), ('Cancelled', 'Refund'), ('Refund', 'Refunded')),
)

deadlines = D(
    'Deadlines',
    nodes=[
        dict(id='Received', type='startEvent', name=N('Application received', 'Wniosek otrzymany'), x=152, y=182),
        dict(id='Review', type='userTask', name=N('Review application', 'Rozpatrz wniosek'), x=240, y=160),
        dict(id='Reviewed', type='endEvent', name=N('Application reviewed', 'Wniosek rozpatrzony'), x=552, y=182),
        dict(id='Remind', type='boundaryEvent', def_='timer', attached='Review', interrupting=False,
             name=N('2 days', '2 dni'), x=302, y=222, lbl=(330, 262, 40)),
        dict(id='Hard', type='boundaryEvent', def_='timer', attached='Review', name=N('5 days', '5 dni'),
             x=242, y=222, lbl=(196, 262, 40)),
        dict(id='SendReminder', type='sendTask', name=N('Send reminder', 'Wyślij przypomnienie'), x=400, y=270),
        dict(id='Reminded', type='endEvent', name=N('Reviewer reminded', 'Przypomnienie wysłane'), x=552, y=292),
        dict(id='Escalate', type='userTask', name=N('Reassign to team lead', 'Przekaż kierownikowi'), x=400, y=400),
        dict(id='Escalated', type='endEvent', name=N('Application escalated', 'Wniosek eskalowany'), x=552, y=422),
    ],
    flows=fl(('Received', 'Review'), ('Review', 'Reviewed'), ('Remind', 'SendReminder'), ('SendReminder', 'Reminded'),
             ('Hard', 'Escalate'), ('Escalate', 'Escalated')),
)

fe_flows = fl(('Submitted', 'First'), ('First', 'Ok1'), ('Ok1', 'Second'), ('Second', 'Ok2'), ('Ok2', 'Approved'),
              ('Ok1', 'Revise'), ('Ok2', 'Revise'), ('Revise', 'First'))
fe_flows[2].update(name=YES, lbl=(445, 180, 30), cond=True)
fe_flows[4].update(name=YES, lbl=(695, 180, 30), cond=True)
fe_flows[5].update(name=NO, lbl=(422, 300, 20), cond=True)
fe_flows[6].update(name=NO, lbl=(672, 300, 20), cond=True)
fe_flows[7]['wp'] = [(540, 410), (540, 450), (290, 450), (290, 240)]
four_eyes = D(
    'FourEyes',
    nodes=[
        dict(id='Submitted', type='startEvent', name=N('Payment requested', 'Płatność zlecona'), x=152, y=182),
        dict(id='First', type='userTask', name=N('First approval', 'Pierwsza akceptacja'), x=240, y=160),
        dict(id='Ok1', type='exclusiveGateway', name=N('Approved?', 'Zaakceptowano?'), x=390, y=175, lbl=(365, 146, 100)),
        dict(id='Second', type='userTask', name=N('Second approval', 'Druga akceptacja'), x=490, y=160),
        dict(id='Ok2', type='exclusiveGateway', name=N('Approved?', 'Zaakceptowano?'), x=640, y=175, lbl=(615, 146, 100)),
        dict(id='Approved', type='endEvent', name=N('Payment approved', 'Płatność zaakceptowana'), x=752, y=182),
        dict(id='Revise', type='userTask', name=N('Revise request', 'Popraw zlecenie'), x=490, y=330),
    ],
    flows=fe_flows,
)

rr_flows = fl(('Received', 'Request'), ('Request', 'Wait'), ('Wait', 'Report'), ('Wait', 'Timeout'), ('Report', 'Merge'),
              ('Timeout', 'Manual'), ('Manual', 'Merge'), ('Merge', 'Decide'), ('Decide', 'Decided'))
rr_flows[4]['wp'] = [(528, 200), (720, 200)]
request_reply = D(
    'RequestReply',
    nodes=[
        dict(id='Received', type='startEvent', def_='message', name=N('Loan application received', 'Wniosek kredytowy otrzymany'), x=152, y=182),
        dict(id='Request', type='sendTask', name=N('Request credit report', 'Zamów raport kredytowy'), x=240, y=160),
        dict(id='Wait', type='eventBasedGateway', x=390, y=175),
        dict(id='Report', type='intermediateCatchEvent', def_='message', name=N('Credit report received', 'Raport otrzymany'), x=492, y=182, lbl=(470, 150, 80)),
        dict(id='Timeout', type='intermediateCatchEvent', def_='timer', name=N('1 hour', '1 godzina'), x=492, y=292),
        dict(id='Manual', type='userTask', name=N('Check credit manually', 'Sprawdź zdolność ręcznie'), x=580, y=270),
        dict(id='Merge', type='exclusiveGateway', x=720, y=175),
        dict(id='Decide', type='userTask', name=N('Decide on application', 'Zdecyduj o wniosku'), x=820, y=160),
        dict(id='Decided', type='endEvent', name=N('Application decided', 'Decyzja podjęta'), x=972, y=182),
    ],
    flows=rr_flows,
)

exc = D(
    'PaymentExceptions',
    nodes=[
        dict(id='Confirmed', type='startEvent', name=N('Order confirmed', 'Zamówienie potwierdzone'), x=152, y=182),
        dict(id='Charge', type='serviceTask', name=N('Charge card', 'Obciąż kartę'), x=240, y=160),
        dict(id='Ship', type='task', name=N('Ship order', 'Wyślij zamówienie'), x=400, y=160),
        dict(id='Shipped', type='endEvent', name=N('Order shipped', 'Zamówienie wysłane'), x=552, y=182),
        dict(id='Declined', type='boundaryEvent', def_='error', attached='Charge', name=N('Card declined', 'Karta odrzucona'),
             x=272, y=222, lbl=(196, 262, 70)),
        dict(id='Contact', type='userTask', name=N('Ask customer for another card', 'Poproś klienta o inną kartę'), x=360, y=290),
        dict(id='Asked', type='endEvent', name=N('Customer asked', 'Klient poproszony'), x=552, y=312),
        dict(id='NoAnswer', type='boundaryEvent', def_='timer', attached='Contact', name=N('3 days', '3 dni'), x=392, y=352, lbl=(340, 392, 40)),
        dict(id='Cancel', type='task', name=N('Cancel order', 'Anuluj zamówienie'), x=480, y=420),
        dict(id='Cancelled', type='endEvent', name=N('Order cancelled', 'Zamówienie anulowane'), x=632, y=442),
    ],
    flows=fl(('Confirmed', 'Charge'), ('Charge', 'Ship'), ('Ship', 'Shipped'), ('Declined', 'Contact'), ('Contact', 'Asked'),
             ('NoAnswer', 'Cancel'), ('Cancel', 'Cancelled')),
    annotations=[dict(id='Note', text=N('Technical failures: retried, then an incident',
                                        'Awarie techniczne: ponowienia, potem incydent'), x=330, y=40, w=200, h=50)],
    assocs=[dict(id='A1', src='Note', tgt='Charge', wp=[(330, 65), (310, 65), (310, 160)])],
)

if __name__ == '__main__':
    for d, name in ((basic, 'basic-patterns'), (cancel, 'cancel-region'), (deadlines, 'deadlines'), (four_eyes, 'four-eyes'),
                    (request_reply, 'request-reply'), (exc, 'payment-exceptions')):
        d.write(OUT, name)
