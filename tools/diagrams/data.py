"""Diagrams for the Data and artifacts chapter.
Run: python3 tools/diagrams/data.py"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from bpmnlib import N, D, fl

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'public', 'diagrams', 'bpmn')

data_objects = D(
    'DataObjects',
    nodes=[
        dict(id='Received', type='startEvent', def_='message', name=N('Application received', 'Wniosek otrzymany'), x=152, y=182),
        dict(id='Check', type='userTask', name=N('Check application', 'Sprawdź wniosek'), x=230, y=160),
        dict(id='Assess', type='userTask', name=N('Assess risk', 'Oceń ryzyko'), x=400, y=160),
        dict(id='Decide', type='businessRuleTask', name=N('Decide on loan', 'Zdecyduj o kredycie'), x=570, y=160),
        dict(id='Decided', type='endEvent', name=N('Decision made', 'Decyzja podjęta'), x=722, y=182),
        dict(id='App', type='dataObjectReference', name=N('Application', 'Wniosek'), x=222, y=290, lbl=(205, 346, 70)),
        dict(id='Docs', type='dataObjectReference', collection=True, name=N('Supporting documents', 'Załączniki'), x=302, y=290, lbl=(285, 346, 70)),
        dict(id='AppChecked', type='dataObjectReference', state=N('checked', 'sprawdzony'), name=N('Application [checked]', 'Wniosek [sprawdzony]'), x=347, y=40),
        dict(id='Score', type='dataObjectReference', name=N('Risk score', 'Ocena ryzyka'), x=532, y=290),
    ],
    flows=fl(('Received', 'Check'), ('Check', 'Assess'), ('Assess', 'Decide'), ('Decide', 'Decided')),
    assocs=[
        dict(id='A1', src='App', tgt='Check', kind='data-in', wp=[(240, 290), (240, 240)]),
        dict(id='A2', src='Docs', tgt='Check', kind='data-in', wp=[(320, 290), (320, 240)]),
        dict(id='A3', src='Check', tgt='AppChecked', kind='data-out', wp=[(300, 160), (300, 65), (347, 65)]),
        dict(id='A4', src='AppChecked', tgt='Assess', kind='data-in', wp=[(383, 65), (450, 65), (450, 160)]),
        dict(id='A5', src='Assess', tgt='Score', kind='data-out', wp=[(450, 240), (450, 315), (532, 315)]),
        dict(id='A6', src='Score', tgt='Decide', kind='data-in', wp=[(568, 315), (620, 315), (620, 240)]),
    ],
)

data_io = D(
    'DataIO',
    nodes=[
        dict(id='In', type='dataInput', name=N('Loan application', 'Wniosek kredytowy'), x=160, y=40),
        dict(id='Out', type='dataOutput', name=N('Loan decision', 'Decyzja kredytowa'), x=600, y=40),
        dict(id='Start', type='startEvent', name=N('Assessment requested', 'Ocena zlecona'), x=152, y=182),
        dict(id='Assess', type='userTask', name=N('Assess application', 'Oceń wniosek'), x=230, y=160),
        dict(id='Decide', type='businessRuleTask', name=N('Decide on loan', 'Zdecyduj o kredycie'), x=400, y=160),
        dict(id='Done', type='endEvent', name=N('Assessment completed', 'Ocena zakończona'), x=552, y=182),
        dict(id='Assessment', type='dataObjectReference', name=N('Assessment', 'Ocena'), x=322, y=290),
    ],
    flows=fl(('Start', 'Assess'), ('Assess', 'Decide'), ('Decide', 'Done')),
    assocs=[
        dict(id='A1', src='In', tgt='Assess', kind='data-in', wp=[(196, 65), (280, 65), (280, 160)]),
        dict(id='A2', src='Decide', tgt='Out', kind='data-out', wp=[(450, 160), (450, 65), (600, 65)]),
        dict(id='A3', src='Assess', tgt='Assessment', kind='data-out', wp=[(300, 240), (300, 315), (322, 315)]),
        dict(id='A4', src='Assessment', tgt='Decide', kind='data-in', wp=[(358, 315), (430, 315), (430, 240)]),
    ],
)

data_stores = D(
    'DataStores',
    nodes=[
        dict(id='Received', type='startEvent', def_='message', name=N('Order received', 'Zamówienie otrzymane'), x=152, y=182),
        dict(id='CheckCust', type='serviceTask', name=N('Check customer', 'Sprawdź klienta'), x=230, y=160),
        dict(id='Record', type='serviceTask', name=N('Record order', 'Zapisz zamówienie'), x=400, y=160),
        dict(id='Confirm', type='sendTask', name=N('Confirm order', 'Potwierdź zamówienie'), x=570, y=160),
        dict(id='Done', type='endEvent', name=N('Order confirmed', 'Zamówienie potwierdzone'), x=722, y=182),
        dict(id='Crm', type='dataStoreReference', name=N('CRM', 'CRM'), x=255, y=300),
        dict(id='OrderDb', type='dataStoreReference', name=N('Order database', 'Baza zamówień'), x=425, y=300),
        dict(id='Order', type='dataObjectReference', name=N('Order', 'Zamówienie'), x=462, y=40, lbl=(378, 52, 80)),
    ],
    flows=fl(('Received', 'CheckCust'), ('CheckCust', 'Record'), ('Record', 'Confirm'), ('Confirm', 'Done')),
    assocs=[
        dict(id='A1', src='Crm', tgt='CheckCust', kind='data-in', wp=[(280, 300), (280, 240)]),
        dict(id='A2', src='Record', tgt='OrderDb', kind='data-out', wp=[(450, 240), (450, 300)]),
        dict(id='A3', src='Order', tgt='Record', kind='data-in', wp=[(480, 90), (480, 160)]),
        dict(id='A4', src='Order', tgt='Confirm', kind='data-in', wp=[(498, 65), (620, 65), (620, 160)]),
    ],
)

data_assoc = D(
    'DataAssociations',
    nodes=[
        dict(id='Shipped', type='startEvent', name=N('Order shipped', 'Zamówienie wysłane'), x=192, y=232),
        dict(id='Prepare', type='serviceTask', name=N('Prepare invoice', 'Przygotuj fakturę'), x=270, y=210),
        dict(id='Send', type='sendTask', name=N('Send invoice', 'Wyślij fakturę'), x=440, y=210),
        dict(id='Paid', type='intermediateCatchEvent', def_='message', name=N('Payment received', 'Płatność otrzymana'), x=592, y=232),
        dict(id='Closed', type='endEvent', name=N('Order closed', 'Zamówienie zamknięte'), x=702, y=232),
        dict(id='Invoice', type='dataObjectReference', name=N('Invoice', 'Faktura'), x=392, y=320),
    ],
    flows=fl(('Shipped', 'Prepare'), ('Prepare', 'Send'), ('Send', 'Paid'), ('Paid', 'Closed')),
    assocs=[
        dict(id='A1', src='Prepare', tgt='Invoice', kind='data-out', wp=[(320, 290), (320, 345), (392, 345)]),
        dict(id='A2', src='Invoice', tgt='Send', kind='data-in', wp=[(428, 345), (490, 345), (490, 290)]),
    ],
    pools=[
        dict(id='Customer', name=N('Customer', 'Klient'), bounds=(130, 40, 700, 70)),
        dict(id='Company', name=N('Shop', 'Sklep'), bounds=(130, 150, 700, 260), process=True),
    ],
    msgflows=[
        dict(id='M1', src='Send', tgt='Customer', name=N('invoice', 'faktura'), wp=[(490, 210), (490, 110)], lbl=(496, 160, 60)),
        dict(id='M2', src='Customer', tgt='Paid', name=N('payment', 'płatność'), wp=[(610, 110), (610, 232)], lbl=(616, 160, 60)),
    ],
)

artifacts = D(
    'Artifacts',
    nodes=[
        dict(id='Start', type='startEvent', def_='message', name=N('Payment notified', 'Płatność zgłoszona'), x=152, y=182),
        dict(id='Receive', type='task', name=N('Record payment', 'Zarejestruj płatność'), x=230, y=160),
        dict(id='Check', type='task', name=N('Check payment', 'Sprawdź płatność'), x=380, y=160),
        dict(id='Receipt', type='task', name=N('Issue receipt', 'Wystaw pokwitowanie'), x=530, y=160),
        dict(id='Archive', type='task', name=N('Archive documents', 'Zarchiwizuj dokumenty'), x=680, y=160),
        dict(id='End', type='endEvent', name=N('Payment settled', 'Płatność rozliczona'), x=832, y=182),
    ],
    flows=fl(('Start', 'Receive'), ('Receive', 'Check'), ('Check', 'Receipt'), ('Receipt', 'Archive'), ('Archive', 'End')),
    annotations=[
        dict(id='Note1', text=N('Card and bank transfer only', 'Tylko karta i przelew'), x=400, y=40, w=160, h=40),
        dict(id='Note2', text=N('Kept for 5 years', 'Przechowywane 5 lat'), x=700, y=300, w=140, h=40),
    ],
    assocs=[
        dict(id='A1', src='Note1', tgt='Check', wp=[(430, 80), (430, 160)]),
        dict(id='A2', src='Note2', tgt='Archive', wp=[(730, 300), (730, 240)]),
    ],
    groups=[dict(id='PaymentGroup', name=N('Payment handling', 'Obsługa płatności'), x=210, y=130, w=440, h=140, lbl=(220, 248, 120))],
)

if __name__ == '__main__':
    for d, name in ((data_objects, 'data-objects'), (data_io, 'data-io'), (data_stores, 'data-stores'),
                    (data_assoc, 'data-associations'), (artifacts, 'artifacts')):
        d.write(OUT, name)
