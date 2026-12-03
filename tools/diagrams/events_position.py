"""Diagrams for the Events chapter, part 1 (events by position). Run: python3 tools/diagrams/events_position.py"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from bpmnlib import Diagram, N

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'public', 'diagrams', 'bpmn')

overview = Diagram(
    'EventsOverview',
    nodes=[
        dict(id='OrderPlaced', type='startEvent', def_='message', name=N('Order placed', 'Zamówienie złożone'), x=152, y=182),
        dict(id='RequestPayment', type='sendTask', name=N('Request payment', 'Poproś o płatność'), x=230, y=160),
        dict(id='PaymentReceived', type='intermediateCatchEvent', def_='message', name=N('Payment received', 'Płatność otrzymana'), x=382, y=182),
        dict(id='ShipOrder', type='task', name=N('Ship order', 'Wyślij zamówienie'), x=460, y=160),
        dict(id='AddressChanged', type='boundaryEvent', def_='message', interrupting=False, attached='ShipOrder', name=N('Address changed', 'Zmiana adresu'), x=492, y=142, lbl=(400, 120, 90)),
        dict(id='OutOfStock', type='boundaryEvent', def_='error', attached='ShipOrder', name=N('Out of stock', 'Brak towaru'), x=492, y=222, lbl=(420, 262, 80)),
        dict(id='UpdateAddress', type='task', name=N('Update address', 'Zaktualizuj adres'), x=580, y=40),
        dict(id='AddressUpdated', type='endEvent', name=N('Address updated', 'Adres zaktualizowany'), x=732, y=62),
        dict(id='InformCustomer', type='sendTask', name=N('Inform customer', 'Poinformuj klienta'), x=580, y=280),
        dict(id='OrderCancelled', type='endEvent', name=N('Order cancelled', 'Zamówienie anulowane'), x=732, y=302),
        dict(id='ShippingNotice', type='intermediateThrowEvent', def_='message', name=N('Shipping notice sent', 'Awizo wysłane'), x=622, y=182),
        dict(id='OrderCompleted', type='endEvent', name=N('Order completed', 'Zamówienie zrealizowane'), x=732, y=182),
    ],
    flows=[
        dict(id='F1', src='OrderPlaced', tgt='RequestPayment', wp=[(188, 200), (230, 200)]),
        dict(id='F2', src='RequestPayment', tgt='PaymentReceived', wp=[(330, 200), (382, 200)]),
        dict(id='F3', src='PaymentReceived', tgt='ShipOrder', wp=[(418, 200), (460, 200)]),
        dict(id='F4', src='ShipOrder', tgt='ShippingNotice', wp=[(560, 200), (622, 200)]),
        dict(id='F5', src='ShippingNotice', tgt='OrderCompleted', wp=[(658, 200), (732, 200)]),
        dict(id='F6', src='AddressChanged', tgt='UpdateAddress', wp=[(510, 142), (510, 80), (580, 80)]),
        dict(id='F7', src='UpdateAddress', tgt='AddressUpdated', wp=[(680, 80), (732, 80)]),
        dict(id='F8', src='OutOfStock', tgt='InformCustomer', wp=[(510, 258), (510, 320), (580, 320)]),
        dict(id='F9', src='InformCustomer', tgt='OrderCancelled', wp=[(680, 320), (732, 320)]),
    ],
)

start = Diagram(
    'StartEvents',
    nodes=[
        dict(id='MonthStart', type='startEvent', def_='timer', name=N('First day of the month', 'Pierwszy dzień miesiąca'), x=152, y=102),
        dict(id='ReportRequested', type='startEvent', name=N('Report requested', 'Raport zamówiony'), x=152, y=262),
        dict(id='Merge', type='exclusiveGateway', x=250, y=175),
        dict(id='PrepareReport', type='task', name=N('Prepare report', 'Przygotuj raport'), x=340, y=160),
        dict(id='SendReport', type='sendTask', name=N('Send report', 'Wyślij raport'), x=490, y=160),
        dict(id='ReportSent', type='endEvent', name=N('Report sent', 'Raport wysłany'), x=642, y=182),
    ],
    flows=[
        dict(id='F1', src='MonthStart', tgt='Merge', wp=[(188, 120), (275, 120), (275, 175)]),
        dict(id='F2', src='ReportRequested', tgt='Merge', wp=[(188, 280), (275, 280), (275, 225)]),
        dict(id='F3', src='Merge', tgt='PrepareReport', wp=[(300, 200), (340, 200)]),
        dict(id='F4', src='PrepareReport', tgt='SendReport', wp=[(440, 200), (490, 200)]),
        dict(id='F5', src='SendReport', tgt='ReportSent', wp=[(590, 200), (642, 200)]),
    ],
)

intermediate = Diagram(
    'IntermediateEvents',
    nodes=[
        dict(id='ApplicationAccepted', type='startEvent', name=N('Application accepted', 'Wniosek przyjęty'), x=152, y=182),
        dict(id='RequestDocuments', type='sendTask', name=N('Request documents', 'Poproś o dokumenty'), x=230, y=160),
        dict(id='DocumentsReceived', type='intermediateCatchEvent', def_='message', name=N('Documents received', 'Dokumenty otrzymane'), x=382, y=182),
        dict(id='SignContract', type='task', name=N('Sign contract', 'Podpisz umowę'), x=460, y=160),
        dict(id='ContractSigned', type='intermediateThrowEvent', name=N('Contract signed', 'Umowa podpisana'), x=612, y=182),
        dict(id='ConfirmationSent', type='intermediateThrowEvent', def_='message', name=N('Confirmation sent', 'Potwierdzenie wysłane'), x=722, y=182),
        dict(id='CoolingOff', type='intermediateCatchEvent', def_='timer', name=N('14 days passed', 'Minęło 14 dni'), x=832, y=182),
        dict(id='ActivateContract', type='task', name=N('Activate contract', 'Aktywuj umowę'), x=920, y=160),
        dict(id='ContractActive', type='endEvent', name=N('Contract active', 'Umowa aktywna'), x=1072, y=182),
    ],
    flows=[
        dict(id='F1', src='ApplicationAccepted', tgt='RequestDocuments', wp=[(188, 200), (230, 200)]),
        dict(id='F2', src='RequestDocuments', tgt='DocumentsReceived', wp=[(330, 200), (382, 200)]),
        dict(id='F3', src='DocumentsReceived', tgt='SignContract', wp=[(418, 200), (460, 200)]),
        dict(id='F4', src='SignContract', tgt='ContractSigned', wp=[(560, 200), (612, 200)]),
        dict(id='F5', src='ContractSigned', tgt='ConfirmationSent', wp=[(648, 200), (722, 200)]),
        dict(id='F6', src='ConfirmationSent', tgt='CoolingOff', wp=[(758, 200), (832, 200)]),
        dict(id='F7', src='CoolingOff', tgt='ActivateContract', wp=[(868, 200), (920, 200)]),
        dict(id='F8', src='ActivateContract', tgt='ContractActive', wp=[(1020, 200), (1072, 200)]),
    ],
)

boundary = Diagram(
    'BoundaryEvents',
    nodes=[
        dict(id='OfferRequested', type='startEvent', name=N('Offer requested', 'Prośba o ofertę'), x=152, y=182),
        dict(id='PrepareOffer', type='userTask', name=N('Prepare offer', 'Przygotuj ofertę'), x=230, y=160),
        dict(id='CustomerQuestion', type='boundaryEvent', def_='message', interrupting=False, attached='PrepareOffer', name=N('Customer question', 'Pytanie klienta'), x=262, y=142, lbl=(170, 118, 90)),
        dict(id='FiveDays', type='boundaryEvent', def_='timer', attached='PrepareOffer', name=N('5 days', '5 dni'), x=262, y=222, lbl=(200, 262, 56)),
        dict(id='AnswerQuestion', type='task', name=N('Answer question', 'Odpowiedz na pytanie'), x=330, y=40),
        dict(id='QuestionAnswered', type='endEvent', name=N('Question answered', 'Odpowiedź udzielona'), x=482, y=62),
        dict(id='SendOffer', type='sendTask', name=N('Send offer', 'Wyślij ofertę'), x=400, y=160),
        dict(id='OfferSent', type='endEvent', name=N('Offer sent', 'Oferta wysłana'), x=552, y=182),
        dict(id='Escalate', type='task', name=N('Escalate to sales manager', 'Przekaż kierownikowi sprzedaży'), x=330, y=290),
        dict(id='Escalated', type='endEvent', name=N('Offer escalated', 'Oferta przekazana wyżej'), x=482, y=312),
    ],
    flows=[
        dict(id='F1', src='OfferRequested', tgt='PrepareOffer', wp=[(188, 200), (230, 200)]),
        dict(id='F2', src='PrepareOffer', tgt='SendOffer', wp=[(330, 200), (400, 200)]),
        dict(id='F3', src='SendOffer', tgt='OfferSent', wp=[(500, 200), (552, 200)]),
        dict(id='F4', src='CustomerQuestion', tgt='AnswerQuestion', wp=[(280, 142), (280, 80), (330, 80)]),
        dict(id='F5', src='AnswerQuestion', tgt='QuestionAnswered', wp=[(430, 80), (482, 80)]),
        dict(id='F6', src='FiveDays', tgt='Escalate', wp=[(280, 258), (280, 330), (330, 330)]),
        dict(id='F7', src='Escalate', tgt='Escalated', wp=[(430, 330), (482, 330)]),
    ],
)

end = Diagram(
    'EndEvents',
    nodes=[
        dict(id='ComplaintReceived', type='startEvent', name=N('Complaint received', 'Reklamacja otrzymana'), x=152, y=332),
        dict(id='AssessComplaint', type='task', name=N('Assess complaint', 'Oceń reklamację'), x=230, y=310),
        dict(id='Decision', type='exclusiveGateway', name=N('Decision?', 'Decyzja?'), x=380, y=325, below=True, lbl=(432, 380, 60)),
        dict(id='Split', type='parallelGateway', x=480, y=165),
        dict(id='Refund', type='task', name=N('Refund payment', 'Zwróć płatność'), x=580, y=150),
        dict(id='RefundIssued', type='endEvent', name=N('Refund issued', 'Zwrot wykonany'), x=732, y=172),
        dict(id='Voucher', type='sendTask', name=N('Send voucher', 'Wyślij bon rabatowy'), x=580, y=30),
        dict(id='VoucherSent', type='endEvent', name=N('Voucher sent', 'Bon wysłany'), x=732, y=52),
        dict(id='RejectionSent', type='endEvent', def_='message', name=N('Rejection sent', 'Odmowa wysłana'), x=532, y=332),
        dict(id='CaseClosed', type='endEvent', def_='terminate', name=N('Case closed as fraud', 'Sprawa zamknięta jako nadużycie'), x=532, y=432),
    ],
    flows=[
        dict(id='F1', src='ComplaintReceived', tgt='AssessComplaint', wp=[(188, 350), (230, 350)]),
        dict(id='F2', src='AssessComplaint', tgt='Decision', wp=[(330, 350), (380, 350)]),
        dict(id='F_Acc', src='Decision', tgt='Split', name=N('accepted', 'uznana'), wp=[(405, 325), (405, 190), (480, 190)], lbl=(412, 250, 60)),
        dict(id='F3', src='Split', tgt='Refund', wp=[(530, 190), (580, 190)]),
        dict(id='F4', src='Refund', tgt='RefundIssued', wp=[(680, 190), (732, 190)]),
        dict(id='F5', src='Split', tgt='Voucher', wp=[(505, 165), (505, 70), (580, 70)]),
        dict(id='F6', src='Voucher', tgt='VoucherSent', wp=[(680, 70), (732, 70)]),
        dict(id='F_Rej', src='Decision', tgt='RejectionSent', name=N('rejected', 'odrzucona'), wp=[(430, 350), (532, 350)], lbl=(450, 332, 60)),
        dict(id='F_Fraud', src='Decision', tgt='CaseClosed', name=N('fraud', 'nadużycie'), wp=[(405, 375), (405, 450), (532, 450)], lbl=(420, 432, 60)),
    ],
)

for d in (overview, start, intermediate, boundary, end):
    for n in d.nodes:
        if 'def_' in n:
            n['def'] = n.pop('def_')

overview.write(OUT, 'events-overview')
start.write(OUT, 'start-events')
intermediate.write(OUT, 'intermediate-events')
boundary.write(OUT, 'boundary-events')
end.write(OUT, 'end-events')
print('ok')
