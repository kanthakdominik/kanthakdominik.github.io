"""Diagrams for the Good practices chapter.
Run: python3 tools/diagrams/good_practices.py"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from bpmnlib import N, D, fl

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'public', 'diagrams', 'bpmn')
YES, NO = N('yes', 'tak'), N('no', 'nie')


def naming(good):
    nm = (lambda en, pl, bad_en, bad_pl: N(en, pl) if good else N(bad_en, bad_pl))
    flows = fl(('Start', 'Register'), ('Register', 'Assess'), ('Assess', 'Gw'), ('Gw', 'Refund'), ('Refund', 'Resolved'),
               ('Gw', 'Reject'), ('Reject', 'Rejected'))
    flows[3].update(name=YES if good else N('OK', 'OK'), lbl=(560, 180, 30), cond=True)
    if good:
        flows[5].update(name=NO, lbl=(542, 290, 20), cond=True)
    return D(
        'Naming' + ('Good' if good else 'Bad'),
        nodes=[
            dict(id='Start', type='startEvent', def_='message', name=nm('Complaint received', 'Reklamacja otrzymana', 'Start', 'Start'), x=152, y=182),
            dict(id='Register', type='task', name=nm('Register complaint', 'Zarejestruj reklamację', 'Complaint', 'Reklamacja'), x=230, y=160),
            dict(id='Assess', type='userTask', name=nm('Assess complaint', 'Oceń reklamację', 'Processing', 'Przetwarzanie'), x=380, y=160),
            dict(id='Gw', type='exclusiveGateway', name=nm('Complaint justified?', 'Reklamacja zasadna?', 'Check', 'Sprawdzenie'), x=510, y=175,
                 lbl=(490, 146, 90) if good else (510, 146, 50)),
            dict(id='Refund', type='task', name=nm('Refund customer', 'Zwróć pieniądze klientowi', 'Refund process', 'Proces zwrotu'), x=620, y=160),
            dict(id='Resolved', type='endEvent', name=nm('Complaint accepted', 'Reklamacja uznana', 'End', 'Koniec'), x=772, y=182),
            dict(id='Reject', type='sendTask', name=nm('Send rejection', 'Wyślij odmowę', 'Rejection letter', 'Pismo odmowne'), x=620, y=290),
            dict(id='Rejected', type='endEvent', name=nm('Complaint rejected', 'Reklamacja odrzucona', 'End 2', 'Koniec 2'), x=772, y=312),
        ],
        flows=flows,
    )


def layout_nodes(clean):
    if clean:
        P = dict(Received=(152, 182), Register=(230, 160), Assess=(380, 160), Complete=(530, 175), Justified=(640, 175),
                 Refund=(750, 160), Resolved=(902, 182), Reject=(750, 300), Rejected=(902, 322), Request=(505, 320), Info=(412, 342))
    else:
        P = dict(Received=(152, 382), Register=(240, 60), Assess=(560, 280), Complete=(380, 295), Justified=(420, 160),
                 Refund=(700, 140), Resolved=(862, 302), Reject=(40, 180), Rejected=(72, 32), Request=(240, 400), Info=(692, 422))
    L = dict(
        Received=('startEvent', 'message', N('Complaint received', 'Reklamacja otrzymana')),
        Register=('task', None, N('Register complaint', 'Zarejestruj reklamację')),
        Assess=('userTask', None, N('Assess complaint', 'Oceń reklamację')),
        Complete=('exclusiveGateway', None, N('Information complete?', 'Informacje kompletne?')),
        Justified=('exclusiveGateway', None, N('Complaint justified?', 'Reklamacja zasadna?')),
        Refund=('task', None, N('Refund customer', 'Zwróć pieniądze klientowi')),
        Resolved=('endEvent', None, N('Complaint accepted', 'Reklamacja uznana')),
        Reject=('sendTask', None, N('Send rejection', 'Wyślij odmowę')),
        Rejected=('endEvent', None, N('Complaint rejected', 'Reklamacja odrzucona')),
        Request=('sendTask', None, N('Request information', 'Poproś o informacje')),
        Info=('intermediateCatchEvent', 'message', N('Information received', 'Informacje otrzymane')),
    )
    nodes = []
    for k, (t, d, name) in L.items():
        n = dict(id=k, type=t, name=name, x=P[k][0], y=P[k][1])
        if d:
            n['def_'] = d
        nodes.append(n)
    by = {n['id']: n for n in nodes}
    if clean:
        by['Complete']['lbl'] = (505, 140, 80)
        by['Justified']['lbl'] = (630, 236, 80)
        by['Info']['lbl'] = (330, 378, 90)
    else:
        by['Complete']['lbl'] = (300, 345, 80)
        by['Justified']['lbl'] = (450, 135, 80)
    return nodes


def layout(clean):
    flows = fl(('Received', 'Register'), ('Register', 'Assess'), ('Assess', 'Complete'), ('Complete', 'Request'),
               ('Request', 'Info'), ('Info', 'Assess'), ('Complete', 'Justified'), ('Justified', 'Refund'),
               ('Refund', 'Resolved'), ('Justified', 'Reject'), ('Reject', 'Rejected'))
    if clean:
        flows[3].update(name=NO, wp=[(555, 225), (555, 320)], lbl=(562, 250, 20))
        flows[4]['wp'] = [(505, 360), (448, 360)]
        flows[5]['wp'] = [(430, 342), (430, 240)]
        flows[6].update(name=YES, lbl=(584, 180, 30))
        flows[7].update(name=YES, lbl=(694, 180, 30))
        flows[9].update(name=NO, lbl=(672, 300, 20))
    else:
        flows[0]['wp'] = [(170, 382), (170, 100), (240, 100)]
        flows[1]['wp'] = [(340, 100), (610, 100), (610, 280)]
        flows[2]['wp'] = [(560, 320), (430, 320)]
        flows[3].update(name=NO, wp=[(405, 345), (405, 440), (340, 440)], lbl=(410, 400, 20))
        flows[4]['wp'] = [(290, 480), (290, 520), (710, 520), (710, 458)]
        flows[5]['wp'] = [(728, 440), (780, 440), (780, 320), (660, 320)]
        flows[6].update(name=YES, wp=[(405, 295), (405, 185), (420, 185)], lbl=(380, 230, 20))
        flows[7].update(name=YES, wp=[(470, 185), (700, 185)], lbl=(520, 165, 30))
        flows[8]['wp'] = [(800, 180), (880, 180), (880, 302)]
        flows[9].update(name=NO, wp=[(445, 210), (445, 230), (140, 230)], lbl=(300, 210, 20))
        flows[10]['wp'] = [(90, 180), (90, 68)]
    return D('Layout' + ('Clean' if clean else 'Messy'), nodes=layout_nodes(clean), flows=flows)


decomposition = D(
    'Decomposition',
    nodes=[
        dict(id='Received', type='startEvent', def_='message', name=N('Order received', 'Zamówienie otrzymane'), x=152, y=182),
        dict(id='Check', type='subProcess', collapsed=True, name=N('Check order', 'Sprawdź zamówienie'), x=230, y=160, w=100, h=80),
        dict(id='Credit', type='callActivity', called='CreditCheck', name=N('Check credit', 'Sprawdź zdolność kredytową'), x=380, y=160),
        dict(id='Fulfil', type='subProcess', collapsed=True, name=N('Fulfil order', 'Zrealizuj zamówienie'), x=530, y=160, w=100, h=80),
        dict(id='Invoice', type='callActivity', called='Invoicing', name=N('Invoice customer', 'Wystaw fakturę klientowi'), x=680, y=160),
        dict(id='Done', type='endEvent', name=N('Order completed', 'Zamówienie zrealizowane'), x=832, y=182),
    ],
    flows=fl(('Received', 'Check'), ('Check', 'Credit'), ('Credit', 'Fulfil'), ('Fulfil', 'Invoice'), ('Invoice', 'Done')),
)

if __name__ == '__main__':
    naming(False).write(OUT, 'naming-before')
    naming(True).write(OUT, 'naming-after')
    layout(False).write(OUT, 'layout-before')
    layout(True).write(OUT, 'layout-after')
    decomposition.write(OUT, 'decomposition')
