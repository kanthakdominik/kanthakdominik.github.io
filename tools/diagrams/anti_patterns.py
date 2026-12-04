"""Diagrams for the Bad practices and anti-patterns chapter: each problem as a pair, wrong and right.
Run: python3 tools/diagrams/anti_patterns.py"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from bpmnlib import N, D, fl

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'public', 'diagrams', 'bpmn')
YES, NO = N('yes', 'tak'), N('no', 'nie')

# ---- flow mistakes

sync_fixed = D(
    'SyncFixed',
    nodes=[
        dict(id='Received', type='startEvent', def_='message', name=N('Order received', 'Zamówienie otrzymane'), x=152, y=182),
        dict(id='Split', type='parallelGateway', x=240, y=175),
        dict(id='Credit', type='serviceTask', name=N('Check credit', 'Sprawdź zdolność płatniczą'), x=360, y=80),
        dict(id='Stock', type='serviceTask', name=N('Check stock', 'Sprawdź stan magazynu'), x=360, y=240),
        dict(id='Merge', type='parallelGateway', x=530, y=175),
        dict(id='Ship', type='task', name=N('Ship order', 'Wyślij zamówienie'), x=650, y=160),
        dict(id='Shipped', type='endEvent', name=N('Order shipped', 'Zamówienie wysłane'), x=802, y=182),
    ],
    flows=fl(('Received', 'Split'), ('Split', 'Credit'), ('Split', 'Stock'), ('Credit', 'Merge'), ('Stock', 'Merge'),
             ('Merge', 'Ship'), ('Ship', 'Shipped')),
)

dl_flows = fl(('Received', 'Stock'), ('Stock', 'Warehouse'), ('Stock', 'Supplier'), ('Warehouse', 'Join'),
              ('Supplier', 'Join'), ('Join', 'SendInvoice'), ('SendInvoice', 'Done'))
dl_flows[1].update(name=YES, lbl=(272, 140, 30), cond=True)
dl_flows[2].update(name=NO, lbl=(272, 250, 20), cond=True)
deadlock_fixed = D(
    'DeadlockFixed',
    nodes=[
        dict(id='Received', type='startEvent', def_='message', name=N('Order received', 'Zamówienie otrzymane'), x=152, y=182),
        dict(id='Stock', type='exclusiveGateway', name=N('In stock?', 'Towar na stanie?'), x=240, y=175, lbl=(180, 146, 60)),
        dict(id='Warehouse', type='userTask', name=N('Ship from warehouse', 'Wyślij z magazynu'), x=380, y=80),
        dict(id='Supplier', type='userTask', name=N('Order from supplier', 'Zamów u dostawcy'), x=380, y=240),
        dict(id='Join', type='exclusiveGateway', x=560, y=175),
        dict(id='SendInvoice', type='sendTask', name=N('Send invoice', 'Wyślij fakturę'), x=680, y=160),
        dict(id='Done', type='endEvent', name=N('Order completed', 'Zamówienie zrealizowane'), x=832, y=182),
    ],
    flows=dl_flows,
)


def gateway_as_task(right):
    if right:
        nodes = [
            dict(id='Received', type='startEvent', def_='message', name=N('Order received', 'Zamówienie otrzymane'), x=152, y=182),
            dict(id='Check', type='businessRuleTask', name=N('Check credit limit', 'Sprawdź limit kredytowy'), x=230, y=160),
            dict(id='Gw', type='exclusiveGateway', name=N('Within limit?', 'W ramach limitu?'), x=380, y=175, lbl=(296, 146, 96)),
            dict(id='Ship', type='task', name=N('Ship order', 'Wyślij zamówienie'), x=490, y=80),
            dict(id='Reject', type='sendTask', name=N('Reject order', 'Odrzuć zamówienie'), x=490, y=240),
            dict(id='Shipped', type='endEvent', name=N('Order shipped', 'Zamówienie wysłane'), x=642, y=102),
            dict(id='Rejected', type='endEvent', name=N('Order rejected', 'Zamówienie odrzucone'), x=642, y=262),
        ]
        flows = fl(('Received', 'Check'), ('Check', 'Gw'), ('Gw', 'Ship'), ('Gw', 'Reject'), ('Ship', 'Shipped'), ('Reject', 'Rejected'))
        flows[2].update(name=YES, lbl=(412, 140, 30), cond=True)
        flows[3].update(name=NO, lbl=(412, 250, 20), cond=True)
    else:
        nodes = [
            dict(id='Received', type='startEvent', def_='message', name=N('Order received', 'Zamówienie otrzymane'), x=152, y=182),
            dict(id='Gw', type='exclusiveGateway', name=N('Check credit limit', 'Sprawdź limit kredytowy'), x=240, y=175, lbl=(150, 140, 100)),
            dict(id='Ship', type='task', name=N('Ship order', 'Wyślij zamówienie'), x=350, y=80),
            dict(id='Reject', type='sendTask', name=N('Reject order', 'Odrzuć zamówienie'), x=350, y=240),
            dict(id='Shipped', type='endEvent', name=N('Order shipped', 'Zamówienie wysłane'), x=502, y=102),
            dict(id='Rejected', type='endEvent', name=N('Order rejected', 'Zamówienie odrzucone'), x=502, y=262),
        ]
        flows = fl(('Received', 'Gw'), ('Gw', 'Ship'), ('Gw', 'Reject'), ('Ship', 'Shipped'), ('Reject', 'Rejected'))
        flows[1].update(name=N('OK', 'OK'), lbl=(272, 140, 30), cond=True)
        flows[2].update(name=N('not OK', 'nie OK'), lbl=(272, 250, 40), cond=True)
    return D('GatewayAsTask' + ('Right' if right else 'Wrong'), nodes=nodes, flows=flows)


# ---- event mistakes

def error_outcome(right):
    nodes = [
        dict(id='Received', type='startEvent', def_='message', name=N('Application received', 'Wniosek otrzymany'), x=152, y=182),
        dict(id='Assess', type='userTask', name=N('Assess application', 'Oceń wniosek'), x=230, y=160),
    ]
    if right:
        nodes += [
            dict(id='Gw', type='exclusiveGateway', name=N('Approved?', 'Zaakceptowano?'), x=380, y=175, lbl=(296, 146, 96)),
            dict(id='Contract', type='task', name=N('Prepare contract', 'Przygotuj umowę'), x=490, y=80),
            dict(id='Reject', type='sendTask', name=N('Send rejection', 'Wyślij odmowę'), x=490, y=240),
            dict(id='Done', type='endEvent', name=N('Application approved', 'Wniosek zaakceptowany'), x=642, y=102),
            dict(id='Rejected', type='endEvent', name=N('Application rejected', 'Wniosek odrzucony'), x=642, y=262),
        ]
        flows = fl(('Received', 'Assess'), ('Assess', 'Gw'), ('Gw', 'Contract'), ('Gw', 'Reject'), ('Contract', 'Done'), ('Reject', 'Rejected'))
        flows[2].update(name=YES, lbl=(412, 140, 30), cond=True)
        flows[3].update(name=NO, lbl=(412, 250, 20), cond=True)
    else:
        nodes += [
            dict(id='Contract', type='task', name=N('Prepare contract', 'Przygotuj umowę'), x=380, y=160),
            dict(id='Done', type='endEvent', name=N('Application approved', 'Wniosek zaakceptowany'), x=532, y=182),
            dict(id='Err', type='boundaryEvent', def_='error', attached='Assess', name=N('Application rejected', 'Wniosek odrzucony'),
                 x=262, y=222, lbl=(180, 262, 80)),
            dict(id='Reject', type='sendTask', name=N('Send rejection', 'Wyślij odmowę'), x=380, y=290),
            dict(id='Rejected', type='endEvent', name=N('Rejection sent', 'Odmowa wysłana'), x=532, y=312),
        ]
        flows = fl(('Received', 'Assess'), ('Assess', 'Contract'), ('Contract', 'Done'), ('Err', 'Reject'), ('Reject', 'Rejected'))
    return D('ErrorOutcome' + ('Right' if right else 'Wrong'), nodes=nodes, flows=flows)


def signal_message(right):
    d = 'message' if right else 'signal'
    return D(
        'SignalMessage' + ('Right' if right else 'Wrong'),
        nodes=[
            dict(id='Placed', type='startEvent', name=N('Order placed', 'Zamówienie złożone'), x=152, y=182),
            dict(id='Request', type='sendTask', name=N('Send payment request', 'Wyślij wezwanie do zapłaty'), x=230, y=160),
            dict(id='Paid', type='intermediateCatchEvent', def_=d, name=N('Payment received', 'Płatność otrzymana'), x=382, y=182),
            dict(id='Ship', type='task', name=N('Ship order', 'Wyślij zamówienie'), x=460, y=160),
            dict(id='Shipped', type='endEvent', name=N('Order shipped', 'Zamówienie wysłane'), x=612, y=182),
        ],
        flows=fl(('Placed', 'Request'), ('Request', 'Paid'), ('Paid', 'Ship'), ('Ship', 'Shipped')),
    )


def noise_events(right):
    if right:
        nodes = [
            dict(id='Received', type='startEvent', def_='message', name=N('Application received', 'Wniosek otrzymany'), x=152, y=182),
            dict(id='Load', type='serviceTask', name=N('Load customer data', 'Pobierz dane klienta'), x=230, y=160),
            dict(id='Check', type='userTask', name=N('Check application', 'Sprawdź wniosek'), x=380, y=160),
            dict(id='Record', type='serviceTask', name=N('Record decision', 'Zapisz decyzję'), x=530, y=160),
            dict(id='End', type='endEvent', name=N('Application decided', 'Wniosek rozpatrzony'), x=682, y=182),
        ]
        flows = fl(('Received', 'Load'), ('Load', 'Check'), ('Check', 'Record'), ('Record', 'End'))
    else:
        nodes = [
            dict(id='Received', type='startEvent', def_='message', name=N('Application received', 'Wniosek otrzymany'), x=152, y=182),
            dict(id='Load', type='serviceTask', name=N('Load customer data', 'Pobierz dane klienta'), x=230, y=160),
            dict(id='E1', type='intermediateThrowEvent', name=N('Data loaded', 'Dane pobrane'), x=382, y=182),
            dict(id='Check', type='userTask', name=N('Check application', 'Sprawdź wniosek'), x=460, y=160),
            dict(id='E2', type='intermediateThrowEvent', name=N('Step 2 done', 'Krok 2 gotowy'), x=612, y=182),
            dict(id='Record', type='serviceTask', name=N('Record decision', 'Zapisz decyzję'), x=690, y=160),
            dict(id='End', type='endEvent', name=N('End', 'Koniec'), x=842, y=182),
        ]
        flows = fl(('Received', 'Load'), ('Load', 'E1'), ('E1', 'Check'), ('Check', 'E2'), ('E2', 'Record'), ('Record', 'End'))
    return D('NoiseEvents' + ('Right' if right else 'Wrong'), nodes=nodes, flows=flows)


# ---- collaboration mistakes

one_pool = D(
    'OnePool',
    nodes=[
        dict(id='Need', type='startEvent', name=N('Product needed', 'Potrzebny produkt'), x=212, y=87, lane='LCustomer'),
        dict(id='Place', type='task', name=N('Place order', 'Złóż zamówienie'), x=290, y=65, lane='LCustomer'),
        dict(id='Check', type='task', name=N('Check order', 'Sprawdź zamówienie'), x=440, y=195, lane='LShop'),
        dict(id='Pack', type='task', name=N('Pack goods', 'Zapakuj towar'), x=590, y=195, lane='LShop'),
        dict(id='Deliver', type='task', name=N('Deliver parcel', 'Dostarcz paczkę'), x=740, y=325, lane='LCarrier'),
        dict(id='Receive', type='task', name=N('Receive parcel', 'Odbierz paczkę'), x=740, y=65, lane='LCustomer'),
        dict(id='Done', type='endEvent', name=N('Product received', 'Produkt otrzymany'), x=872, y=87, lane='LCustomer'),
    ],
    flows=fl(('Need', 'Place'), ('Place', 'Check'), ('Check', 'Pack'), ('Pack', 'Deliver'), ('Deliver', 'Receive'), ('Receive', 'Done')),
    pools=[dict(id='All', name=N('Order process', 'Proces zamówienia'), bounds=(130, 40, 800, 390), process=True)],
    lanes=[
        dict(id='LCustomer', name=N('Customer', 'Klient'), bounds=(160, 40, 770, 130)),
        dict(id='LShop', name=N('Online shop', 'Sklep internetowy'), bounds=(160, 170, 770, 130)),
        dict(id='LCarrier', name=N('Carrier', 'Przewoźnik'), bounds=(160, 300, 770, 130)),
    ],
)
one_pool.flows[4]['wp'] = [(790, 325), (790, 145)]

pools_fixed = D(
    'PoolsFixed',
    nodes=[
        dict(id='Received', type='startEvent', def_='message', name=N('Order received', 'Zamówienie otrzymane'), x=212, y=222),
        dict(id='Check', type='task', name=N('Check order', 'Sprawdź zamówienie'), x=290, y=200),
        dict(id='Pack', type='task', name=N('Pack goods', 'Zapakuj towar'), x=440, y=200),
        dict(id='Hand', type='sendTask', name=N('Order shipment', 'Zleć przesyłkę'), x=590, y=200),
        dict(id='Done', type='endEvent', name=N('Order dispatched', 'Zamówienie wysłane'), x=742, y=222),
    ],
    flows=fl(('Received', 'Check'), ('Check', 'Pack'), ('Pack', 'Hand'), ('Hand', 'Done')),
    pools=[
        dict(id='Customer', name=N('Customer', 'Klient'), bounds=(130, 40, 800, 70)),
        dict(id='Shop', name=N('Online shop', 'Sklep internetowy'), bounds=(130, 150, 800, 180), process=True),
        dict(id='Carrier', name=N('Carrier', 'Przewoźnik'), bounds=(130, 370, 800, 70)),
    ],
    msgflows=[
        dict(id='M1', src='Customer', tgt='Received', name=N('order', 'zamówienie'), wp=[(230, 110), (230, 222)], lbl=(236, 122, 60)),
        dict(id='M2', src='Hand', tgt='Carrier', name=N('shipping order', 'zlecenie przesyłki'), wp=[(640, 280), (640, 370)], lbl=(646, 332, 100)),
    ],
)


def lanes(right):
    if right:
        return D(
            'LanesRoles',
            nodes=[
                dict(id='Reported', type='startEvent', def_='message', name=N('Claim reported', 'Szkoda zgłoszona'), x=212, y=87, lane='L1'),
                dict(id='Register', type='task', name=N('Register claim', 'Zarejestruj szkodę'), x=290, y=65, lane='L1'),
                dict(id='Assess', type='userTask', name=N('Assess damage', 'Oceń szkodę'), x=440, y=195, lane='L2'),
                dict(id='Decide', type='userTask', name=N('Decide on claim', 'Zdecyduj o szkodzie'), x=590, y=195, lane='L2'),
                dict(id='Inform', type='sendTask', name=N('Inform customer', 'Poinformuj klienta'), x=740, y=65, lane='L1'),
                dict(id='Done', type='endEvent', name=N('Claim decided', 'Szkoda rozpatrzona'), x=872, y=87, lane='L1'),
            ],
            flows=fl(('Reported', 'Register'), ('Register', 'Assess'), ('Assess', 'Decide'), ('Decide', 'Inform'), ('Inform', 'Done')),
            pools=[dict(id='Insurer', name=N('Insurance company', 'Towarzystwo ubezpieczeniowe'), bounds=(130, 40, 800, 260), process=True)],
            lanes=[
                dict(id='L1', name=N('Customer service', 'Obsługa klienta'), bounds=(160, 40, 770, 130)),
                dict(id='L2', name=N('Claims adjuster', 'Likwidator szkód'), bounds=(160, 170, 770, 130)),
            ],
        )
    return D(
        'LanesPhases',
        nodes=[
            dict(id='Reported', type='startEvent', def_='message', name=N('Claim reported', 'Szkoda zgłoszona'), x=212, y=82, lane='L1'),
            dict(id='Register', type='task', name=N('Register claim', 'Zarejestruj szkodę'), x=290, y=60, lane='L1'),
            dict(id='Assess', type='userTask', name=N('Assess damage', 'Oceń szkodę'), x=440, y=180, lane='L2'),
            dict(id='Decide', type='userTask', name=N('Decide on claim', 'Zdecyduj o szkodzie'), x=590, y=300, lane='L3'),
            dict(id='Inform', type='sendTask', name=N('Inform customer', 'Poinformuj klienta'), x=740, y=300, lane='L3'),
            dict(id='Done', type='endEvent', name=N('Claim decided', 'Szkoda rozpatrzona'), x=872, y=322, lane='L3'),
        ],
        flows=fl(('Reported', 'Register'), ('Register', 'Assess'), ('Assess', 'Decide'), ('Decide', 'Inform'), ('Inform', 'Done')),
        pools=[dict(id='Insurer', name=N('Insurance company', 'Towarzystwo ubezpieczeniowe'), bounds=(130, 40, 800, 360), process=True)],
        lanes=[
            dict(id='L1', name=N('Phase 1: intake', 'Etap 1: przyjęcie'), bounds=(160, 40, 770, 120)),
            dict(id='L2', name=N('Phase 2: assessment', 'Etap 2: ocena'), bounds=(160, 160, 770, 120)),
            dict(id='L3', name=N('Phase 3: decision', 'Etap 3: decyzja'), bounds=(160, 280, 770, 120)),
        ],
    )


# ---- spaghetti

sp_flows = fl(('Received', 'Parse'), ('Parse', 'LoadCRM'), ('LoadCRM', 'Credit'), ('Credit', 'G1'), ('G1', 'Audit'),
              ('G1', 'Wait'), ('Wait', 'Credit'), ('Audit', 'Reserve'), ('Reserve', 'G2'), ('G2', 'Smtp'), ('Smtp', 'End1'),
              ('G2', 'LogErr'), ('LogErr', 'End2'))
sp_flows[4].update(name=YES, wp=[(675, 145), (675, 260)], lbl=(682, 190, 30))
sp_flows[5].update(name=NO, wp=[(700, 120), (757, 120)], lbl=(712, 100, 20))
sp_flows[6]['wp'] = [(775, 102), (775, 40), (560, 40), (560, 80)]
sp_flows[7]['wp'] = [(625, 300), (570, 300)]
sp_flows[8]['wp'] = [(470, 300), (420, 300)]
sp_flows[9].update(name=YES, wp=[(370, 300), (300, 300)], lbl=(330, 280, 30))
sp_flows[10]['wp'] = [(200, 300), (148, 300)]
sp_flows[11].update(name=NO, wp=[(395, 325), (395, 380)], lbl=(402, 340, 20))
sp_flows[12]['wp'] = [(445, 420), (522, 420)]
spaghetti = D(
    'Spaghetti',
    nodes=[
        dict(id='Received', type='startEvent', def_='message', name=N('Start', 'Start'), x=152, y=102),
        dict(id='Parse', type='scriptTask', name=N('Parse JSON payload', 'Parsuj JSON'), x=230, y=80),
        dict(id='LoadCRM', type='serviceTask', name=N('GET /crm/customer', 'GET /crm/customer'), x=370, y=80),
        dict(id='Credit', type='serviceTask', name=N('POST /credit/check', 'POST /credit/check'), x=510, y=80),
        dict(id='G1', type='exclusiveGateway', name=N('HTTP 200?', 'HTTP 200?'), x=650, y=95, lbl=(620, 60, 60)),
        dict(id='Wait', type='intermediateCatchEvent', def_='timer', name=N('Wait 5 s', 'Czekaj 5 s'), x=757, y=102, lbl=(800, 112, 60)),
        dict(id='Audit', type='serviceTask', name=N('Write audit log', 'Zapisz log audytowy'), x=625, y=260),
        dict(id='Reserve', type='serviceTask', name=N('Call ERP reserve', 'Wywołaj ERP reserve'), x=470, y=260),
        dict(id='G2', type='exclusiveGateway', name=N('ERP OK?', 'ERP OK?'), x=370, y=275, lbl=(375, 245, 50)),
        dict(id='Smtp', type='serviceTask', name=N('Send mail via SMTP', 'Wyślij mail przez SMTP'), x=200, y=260),
        dict(id='End1', type='endEvent', name=N('End', 'Koniec'), x=112, y=282),
        dict(id='LogErr', type='scriptTask', name=N('Log error', 'Zaloguj błąd'), x=345, y=380),
        dict(id='End2', type='endEvent', name=N('End 2', 'Koniec 2'), x=522, y=402),
    ],
    flows=sp_flows,
)

clean = D(
    'SpaghettiClean',
    nodes=[
        dict(id='Received', type='startEvent', def_='message', name=N('Order received', 'Zamówienie otrzymane'), x=152, y=182),
        dict(id='Credit', type='serviceTask', name=N('Check customer credit', 'Sprawdź zdolność klienta'), x=230, y=160),
        dict(id='Reserve', type='serviceTask', name=N('Reserve stock', 'Zarezerwuj towar'), x=380, y=160),
        dict(id='Confirm', type='sendTask', name=N('Confirm order', 'Potwierdź zamówienie'), x=530, y=160),
        dict(id='Done', type='endEvent', name=N('Order confirmed', 'Zamówienie potwierdzone'), x=682, y=182),
    ],
    flows=fl(('Received', 'Credit'), ('Credit', 'Reserve'), ('Reserve', 'Confirm'), ('Confirm', 'Done')),
    annotations=[dict(id='Note', text=N('Calls, mapping, logging and retries are handled in the service implementations',
                                        'Wywołania, mapowanie, logowanie i ponowienia są w implementacji usług'), x=330, y=40, w=260, h=50)],
    assocs=[dict(id='A1', src='Note', tgt='Reserve', wp=[(430, 90), (430, 160)])],
)

if __name__ == '__main__':
    for d, name in ((sync_fixed, 'missing-synchronisation-fixed'), (deadlock_fixed, 'parallel-deadlock-fixed'),
                    (gateway_as_task(False), 'gateway-as-task-wrong'), (gateway_as_task(True), 'gateway-as-task-right'),
                    (error_outcome(False), 'error-as-outcome-wrong'), (error_outcome(True), 'error-as-outcome-right'),
                    (signal_message(False), 'signal-for-message-wrong'), (signal_message(True), 'signal-for-message-right'),
                    (noise_events(False), 'noise-events-wrong'), (noise_events(True), 'noise-events-right'),
                    (one_pool, 'one-pool-wrong'), (pools_fixed, 'one-pool-right'),
                    (lanes(False), 'lanes-as-phases-wrong'), (lanes(True), 'lanes-as-phases-right'),
                    (spaghetti, 'spaghetti-wrong'), (clean, 'spaghetti-right')):
        d.write(OUT, name)
