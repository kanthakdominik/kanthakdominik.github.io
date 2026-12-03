"""Diagrams for the Gateways chapter.
Run: python3 tools/diagrams/gateways.py"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from bpmnlib import N, D

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'public', 'diagrams', 'bpmn')


def F(fid, src, tgt, **kw):
    return dict(id=fid, src=src, tgt=tgt, **kw)


exclusive = D(
    'ExclusiveGateway',
    nodes=[
        dict(id='Received', type='startEvent', name=N('Claim received', 'Szkoda zgłoszona'), x=152, y=182),
        dict(id='Assess', type='userTask', name=N('Assess claim', 'Oceń szkodę'), x=230, y=160),
        dict(id='Amount', type='exclusiveGateway', name=N('Claim amount?', 'Kwota szkody?'), x=420, y=175, default='F_Expert', lbl=(336, 146, 80)),
        dict(id='PayOut', type='serviceTask', name=N('Pay out automatically', 'Wypłać automatycznie'), x=580, y=40),
        dict(id='Adjuster', type='userTask', name=N('Review by adjuster', 'Weryfikacja likwidatora'), x=580, y=160),
        dict(id='Expert', type='userTask', name=N('Refer to expert', 'Przekaż rzeczoznawcy'), x=580, y=280),
        dict(id='Merge', type='exclusiveGateway', x=740, y=175),
        dict(id='Notify', type='sendTask', name=N('Notify customer', 'Powiadom klienta'), x=840, y=160),
        dict(id='Done', type='endEvent', name=N('Claim settled', 'Szkoda rozliczona'), x=992, y=182),
    ],
    flows=[
        F('F1', 'Received', 'Assess'), F('F2', 'Assess', 'Amount'),
        F('F_Pay', 'Amount', 'PayOut', name=N('up to 1,000', 'do 1000'), cond=True, lbl=(455, 62, 110)),
        F('F_Adj', 'Amount', 'Adjuster', name=N('1,000 to 10,000', 'od 1000 do 10 000'), cond=True, lbl=(474, 182, 104)),
        F('F_Expert', 'Amount', 'Expert', name=N('otherwise', 'w pozostałych przypadkach'), lbl=(455, 334, 120)),
        F('F3', 'PayOut', 'Merge'), F('F4', 'Adjuster', 'Merge'), F('F5', 'Expert', 'Merge'),
        F('F6', 'Merge', 'Notify'), F('F7', 'Notify', 'Done'),
    ],
)

parallel = D(
    'ParallelGateway',
    nodes=[
        dict(id='Received', type='startEvent', def_='message', name=N('Order received', 'Zamówienie otrzymane'), x=152, y=182),
        dict(id='Split', type='parallelGateway', x=240, y=175),
        dict(id='Pick', type='userTask', name=N('Pick goods', 'Skompletuj towar'), x=360, y=40),
        dict(id='Invoice', type='serviceTask', name=N('Issue invoice', 'Wystaw fakturę'), x=360, y=160),
        dict(id='Courier', type='serviceTask', name=N('Book courier', 'Zamów kuriera'), x=360, y=280),
        dict(id='Join', type='parallelGateway', x=530, y=175),
        dict(id='Ship', type='userTask', name=N('Hand over parcel', 'Przekaż paczkę'), x=630, y=160),
        dict(id='Shipped', type='endEvent', name=N('Order shipped', 'Zamówienie wysłane'), x=782, y=182),
    ],
    flows=[F('F1', 'Received', 'Split'), F('F2', 'Split', 'Pick'), F('F3', 'Split', 'Invoice'), F('F4', 'Split', 'Courier'),
           F('F5', 'Pick', 'Join'), F('F6', 'Invoice', 'Join'), F('F7', 'Courier', 'Join'), F('F8', 'Join', 'Ship'), F('F9', 'Ship', 'Shipped')],
)

deadlock = D(
    'ParallelDeadlock',
    nodes=[
        dict(id='Received', type='startEvent', def_='message', name=N('Order received', 'Zamówienie otrzymane'), x=152, y=182),
        dict(id='Stock', type='exclusiveGateway', name=N('In stock?', 'Towar na stanie?'), x=240, y=175, lbl=(180, 146, 60)),
        dict(id='Warehouse', type='userTask', name=N('Ship from warehouse', 'Wyślij z magazynu'), x=380, y=80),
        dict(id='Supplier', type='userTask', name=N('Order from supplier', 'Zamów u dostawcy'), x=380, y=240),
        dict(id='Join', type='parallelGateway', name=N('waits forever', 'czeka bez końca'), x=560, y=175, lbl=(612, 150, 70)),
        dict(id='SendInvoice', type='sendTask', name=N('Send invoice', 'Wyślij fakturę'), x=680, y=160),
        dict(id='Done', type='endEvent', name=N('Order completed', 'Zamówienie zrealizowane'), x=832, y=182),
    ],
    flows=[
        F('F1', 'Received', 'Stock'),
        F('F2', 'Stock', 'Warehouse', name=N('yes', 'tak'), cond=True, lbl=(280, 102, 40)),
        F('F3', 'Stock', 'Supplier', name=N('no', 'nie'), cond=True, lbl=(280, 262, 40)),
        F('F4', 'Warehouse', 'Join'), F('F5', 'Supplier', 'Join'), F('F6', 'Join', 'SendInvoice'), F('F7', 'SendInvoice', 'Done'),
    ],
)

inclusive = D(
    'InclusiveGateway',
    nodes=[
        dict(id='Received', type='startEvent', name=N('Trip requested', 'Wyjazd zgłoszony'), x=152, y=182),
        dict(id='Plan', type='userTask', name=N('Plan trip', 'Zaplanuj wyjazd'), x=230, y=160),
        dict(id='What', type='inclusiveGateway', name=N('What to book?', 'Co zarezerwować?'), x=420, y=175, default='F_Hotel', lbl=(336, 146, 80)),
        dict(id='Flight', type='serviceTask', name=N('Book flight', 'Zarezerwuj lot'), x=580, y=40),
        dict(id='Hotel', type='serviceTask', name=N('Book hotel', 'Zarezerwuj hotel'), x=580, y=160),
        dict(id='Car', type='serviceTask', name=N('Rent car', 'Wynajmij samochód'), x=580, y=280),
        dict(id='Join', type='inclusiveGateway', x=740, y=175),
        dict(id='Send', type='sendTask', name=N('Send itinerary', 'Wyślij plan podróży'), x=840, y=160),
        dict(id='Done', type='endEvent', name=N('Trip booked', 'Wyjazd zarezerwowany'), x=992, y=182),
    ],
    flows=[
        F('F1', 'Received', 'Plan'), F('F2', 'Plan', 'What'),
        F('F_Flight', 'What', 'Flight', name=N('flight needed', 'potrzebny lot'), cond=True, lbl=(455, 62, 110)),
        F('F_Hotel', 'What', 'Hotel', name=N('hotel (default)', 'hotel (domyślnie)'), lbl=(474, 182, 104)),
        F('F_Car', 'What', 'Car', name=N('car needed', 'potrzebny samochód'), cond=True, lbl=(455, 334, 120)),
        F('F3', 'Flight', 'Join'), F('F4', 'Hotel', 'Join'), F('F5', 'Car', 'Join'),
        F('F6', 'Join', 'Send'), F('F7', 'Send', 'Done'),
    ],
)

event_based = D(
    'EventBasedGateway',
    nodes=[
        dict(id='Requested', type='startEvent', name=N('Quote requested', 'Oferta zamówiona'), x=152, y=182),
        dict(id='SendQuote', type='sendTask', name=N('Send quote', 'Wyślij ofertę'), x=230, y=160),
        dict(id='Wait', type='eventBasedGateway', x=380, y=175),
        dict(id='Accepted', type='intermediateCatchEvent', def_='message', name=N('Quote accepted', 'Oferta przyjęta'), x=482, y=62),
        dict(id='Rejected', type='intermediateCatchEvent', def_='message', name=N('Quote rejected', 'Oferta odrzucona'), x=482, y=182),
        dict(id='Days30', type='intermediateCatchEvent', def_='timer', name=N('30 days', '30 dni'), x=482, y=302),
        dict(id='Contract', type='userTask', name=N('Prepare contract', 'Przygotuj umowę'), x=580, y=40),
        dict(id='Won', type='endEvent', name=N('Deal won', 'Sprzedaż zawarta'), x=732, y=62),
        dict(id='Lost', type='endEvent', name=N('Deal lost', 'Sprzedaż utracona'), x=732, y=182),
        dict(id='Remind', type='sendTask', name=N('Close quote', 'Zamknij ofertę'), x=580, y=280),
        dict(id='Expired', type='endEvent', name=N('Quote expired', 'Oferta wygasła'), x=732, y=302),
    ],
    flows=[F('F1', 'Requested', 'SendQuote'), F('F2', 'SendQuote', 'Wait'),
           F('F3', 'Wait', 'Accepted'), F('F4', 'Wait', 'Rejected'), F('F5', 'Wait', 'Days30'),
           F('F6', 'Accepted', 'Contract'), F('F7', 'Contract', 'Won'), F('F8', 'Rejected', 'Lost'),
           F('F9', 'Days30', 'Remind'), F('F10', 'Remind', 'Expired')],
)

complex_gw = D(
    'ComplexGateway',
    nodes=[
        dict(id='Submitted', type='startEvent', name=N('Paper submitted', 'Artykuł zgłoszony'), x=152, y=182),
        dict(id='Split', type='parallelGateway', x=240, y=175),
        dict(id='R1', type='userTask', name=N('Review 1', 'Recenzja 1'), x=360, y=40),
        dict(id='R2', type='userTask', name=N('Review 2', 'Recenzja 2'), x=360, y=160),
        dict(id='R3', type='userTask', name=N('Review 3', 'Recenzja 3'), x=360, y=280),
        dict(id='Join', type='complexGateway', name=N('2 of 3 reviews', '2 z 3 recenzji'), x=530, y=175, lbl=(582, 148, 80)),
        dict(id='Decide', type='userTask', name=N('Decide on paper', 'Zdecyduj o artykule'), x=680, y=160),
        dict(id='Decided', type='endEvent', name=N('Decision made', 'Decyzja podjęta'), x=832, y=182),
    ],
    flows=[F('F1', 'Submitted', 'Split'), F('F2', 'Split', 'R1'), F('F3', 'Split', 'R2'), F('F4', 'Split', 'R3'),
           F('F5', 'R1', 'Join'), F('F6', 'R2', 'Join'), F('F7', 'R3', 'Join'), F('F8', 'Join', 'Decide'), F('F9', 'Decide', 'Decided')],
)

implicit = D(
    'ImplicitFlows',
    nodes=[
        dict(id='Received', type='startEvent', def_='message', name=N('Order received', 'Zamówienie otrzymane'), x=152, y=182),
        dict(id='Register', type='task', name=N('Register order', 'Zarejestruj zamówienie'), x=230, y=160),
        dict(id='Confirm', type='sendTask', name=N('Send confirmation', 'Wyślij potwierdzenie'), x=400, y=40),
        dict(id='Confirmed', type='endEvent', name=N('Confirmation sent', 'Potwierdzenie wysłane'), x=552, y=62),
        dict(id='Reserve', type='task', name=N('Reserve stock', 'Zarezerwuj towar'), x=400, y=160),
        dict(id='Pack', type='task', name=N('Pack order', 'Spakuj zamówienie'), x=560, y=160, default='F_Std'),
        dict(id='Standard', type='task', name=N('Book standard courier', 'Zamów zwykłego kuriera'), x=720, y=160),
        dict(id='Express', type='task', name=N('Book express courier', 'Zamów kuriera ekspresowego'), x=720, y=280),
        dict(id='Ship', type='task', name=N('Hand over parcel', 'Przekaż paczkę'), x=880, y=160),
        dict(id='Shipped', type='endEvent', name=N('Order shipped', 'Zamówienie wysłane'), x=1032, y=182),
    ],
    flows=[
        F('F1', 'Received', 'Register'),
        F('F2', 'Register', 'Confirm', wp=[(280, 160), (280, 80), (400, 80)]),
        F('F3', 'Register', 'Reserve'), F('F4', 'Confirm', 'Confirmed'), F('F5', 'Reserve', 'Pack'),
        F('F_Std', 'Pack', 'Standard'),
        F('F_Exp', 'Pack', 'Express', name=N('express', 'ekspres'), cond=True, wp=[(610, 240), (610, 320), (720, 320)], lbl=(628, 300, 70)),
        F('F6', 'Standard', 'Ship'),
        F('F7', 'Express', 'Ship', wp=[(820, 320), (930, 320), (930, 240)]),
        F('F8', 'Ship', 'Shipped'),
    ],
)

if __name__ == '__main__':
    for d, name in ((exclusive, 'exclusive-gateway'), (parallel, 'parallel-gateway'), (deadlock, 'parallel-deadlock'),
                    (inclusive, 'inclusive-gateway'), (event_based, 'event-based-gateway'), (complex_gw, 'complex-gateway'),
                    (implicit, 'implicit-flows')):
        d.write(OUT, name)
