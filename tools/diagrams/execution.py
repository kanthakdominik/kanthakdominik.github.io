"""Diagrams for the Execution semantics chapter.
Run: python3 tools/diagrams/execution.py"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from bpmnlib import N, D, fl

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'public', 'diagrams', 'bpmn')
YES, NO = N('yes', 'tak'), N('no', 'nie')

tg_flows = fl(('Approved', 'Split'), ('Split', 'Flight'), ('Split', 'Hotel'), ('Hotel', 'Avail'),
              ('Avail', 'Merge'), ('Avail', 'Alt'), ('Alt', 'Merge'), ('Flight', 'Join'), ('Merge', 'Join'),
              ('Join', 'Send'), ('Send', 'Sent'))
tg_flows[4].update(name=YES, lbl=(560, 240, 30), cond=True)
tg_flows[5].update(name=NO, lbl=(522, 300, 20), cond=True)
tg_flows[6]['wp'] = [(650, 370), (685, 370), (685, 285)]
tg_flows[8]['wp'] = [(710, 260), (810, 260), (810, 225)]
token_game = D(
    'TokenGame',
    nodes=[
        dict(id='Approved', type='startEvent', name=N('Trip approved', 'Wyjazd zatwierdzony'), x=152, y=182),
        dict(id='Split', type='parallelGateway', x=230, y=175),
        dict(id='Flight', type='serviceTask', name=N('Book flight', 'Zarezerwuj lot'), x=330, y=60),
        dict(id='Hotel', type='serviceTask', name=N('Book hotel', 'Zarezerwuj hotel'), x=330, y=220),
        dict(id='Avail', type='exclusiveGateway', name=N('Room available?', 'Pokój dostępny?'), x=490, y=235, lbl=(450, 206, 80)),
        dict(id='Alt', type='userTask', name=N('Find alternative', 'Znajdź alternatywę'), x=550, y=330),
        dict(id='Merge', type='exclusiveGateway', x=660, y=235),
        dict(id='Join', type='parallelGateway', x=785, y=175),
        dict(id='Send', type='sendTask', name=N('Send itinerary', 'Wyślij plan podróży'), x=880, y=160),
        dict(id='Sent', type='endEvent', name=N('Itinerary sent', 'Plan wysłany'), x=1032, y=182),
    ],
    flows=tg_flows,
)

instances = D(
    'InstanceLifecycle',
    nodes=[
        dict(id='Web', type='startEvent', def_='message', name=N('Web order', 'Zamówienie internetowe'), x=152, y=112),
        dict(id='Phone', type='startEvent', def_='message', name=N('Phone order', 'Zamówienie telefoniczne'), x=152, y=262),
        dict(id='Process', type='task', name=N('Process order', 'Przetwórz zamówienie'), x=250, y=160),
        dict(id='Split', type='parallelGateway', x=400, y=175),
        dict(id='Ship', type='task', name=N('Ship order', 'Wyślij zamówienie'), x=500, y=80),
        dict(id='Shipped', type='endEvent', name=N('Order shipped', 'Zamówienie wysłane'), x=652, y=102),
        dict(id='Survey', type='sendTask', name=N('Send survey', 'Wyślij ankietę'), x=500, y=240),
        dict(id='Surveyed', type='endEvent', name=N('Survey sent', 'Ankieta wysłana'), x=652, y=262),
    ],
    flows=fl(('Web', 'Process'), ('Phone', 'Process'), ('Process', 'Split'), ('Split', 'Ship'), ('Ship', 'Shipped'),
             ('Split', 'Survey'), ('Survey', 'Surveyed')),
)

sc_flows = fl(('Received', 'Payment'), ('Payment', 'Ship'), ('Ship', 'Shipped'), ('Declined', 'AskOther'), ('AskOther', 'Asked'),
              ('OStart', 'Charge'), ('Charge', 'OEnd'),
              ('IStart', 'Call'), ('Call', 'Ok'), ('Ok', 'IEnd'), ('Ok', 'IErr'))
sc_flows[9].update(name=YES, lbl=(600, 182, 30), cond=True)
sc_flows[10].update(name=NO, lbl=(578, 236, 20), cond=True)
scopes = D(
    'ScopesPropagation',
    nodes=[
        dict(id='Received', type='startEvent', name=N('Order confirmed', 'Zamówienie potwierdzone'), x=152, y=182),
        dict(id='Payment', type='subProcess', name=N('Handle payment', 'Obsłuż płatność'), x=230, y=50, w=600, h=300),
        dict(id='OStart', type='startEvent', parent='Payment', x=262, y=182),
        dict(id='Charge', type='subProcess', parent='Payment', name=N('Charge card', 'Obciąż kartę'), x=320, y=90, w=400, h=220),
        dict(id='IStart', type='startEvent', parent='Charge', x=352, y=182),
        dict(id='Call', type='serviceTask', parent='Charge', name=N('Call payment provider', 'Wywołaj operatora płatności'), x=410, y=160),
        dict(id='Ok', type='exclusiveGateway', parent='Charge', name=N('Accepted?', 'Zaakceptowano?'), x=545, y=175),
        dict(id='IEnd', type='endEvent', parent='Charge', name=N('Card charged', 'Karta obciążona'), x=652, y=182, lbl=(630, 150, 90)),
        dict(id='IErr', type='endEvent', def_='error', parent='Charge', name=N('Card declined', 'Karta odrzucona'), x=652, y=252),
        dict(id='OEnd', type='endEvent', parent='Payment', name=N('Payment done', 'Płatność wykonana'), x=762, y=182),
        dict(id='Declined', type='boundaryEvent', def_='error', attached='Payment', name=N('Card declined', 'Karta odrzucona'), x=512, y=332, lbl=(536, 370, 80)),
        dict(id='AskOther', type='sendTask', name=N('Ask for another payment method', 'Poproś o inną metodę płatności'), x=620, y=410),
        dict(id='Asked', type='endEvent', name=N('Customer contacted', 'Klient powiadomiony'), x=772, y=432),
        dict(id='Ship', type='task', name=N('Ship order', 'Wyślij zamówienie'), x=880, y=160),
        dict(id='Shipped', type='endEvent', name=N('Order shipped', 'Zamówienie wysłane'), x=1032, y=182),
    ],
    flows=sc_flows,
)

nosync = D(
    'MissingSync',
    nodes=[
        dict(id='Received', type='startEvent', def_='message', name=N('Order received', 'Zamówienie otrzymane'), x=152, y=182),
        dict(id='Split', type='parallelGateway', x=240, y=175),
        dict(id='Credit', type='serviceTask', name=N('Check credit', 'Sprawdź zdolność płatniczą'), x=360, y=80),
        dict(id='Stock', type='serviceTask', name=N('Check stock', 'Sprawdź stan magazynu'), x=360, y=240),
        dict(id='Merge', type='exclusiveGateway', name=N('runs twice', 'przepuszcza dwa razy'), x=530, y=175, lbl=(582, 150, 80)),
        dict(id='Ship', type='task', name=N('Ship order', 'Wyślij zamówienie'), x=650, y=160),
        dict(id='Shipped', type='endEvent', name=N('Order shipped', 'Zamówienie wysłane'), x=802, y=182),
    ],
    flows=fl(('Received', 'Split'), ('Split', 'Credit'), ('Split', 'Stock'), ('Credit', 'Merge'), ('Stock', 'Merge'),
             ('Merge', 'Ship'), ('Ship', 'Shipped')),
)

if __name__ == '__main__':
    for d, name in ((token_game, 'token-game'), (instances, 'instance-lifecycle'), (scopes, 'scopes-propagation'),
                    (nosync, 'missing-synchronisation')):
        d.write(OUT, name)
