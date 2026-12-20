"""Diagrams for the "AI in processes" module.
Run: python3 tools/diagrams/ai_processes.py"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from bpmnlib import N, D, fl

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'public', 'diagrams', 'ai')
os.makedirs(OUT, exist_ok=True)
YES, NO = N('yes', 'tak'), N('no', 'nie')


def claim_weak():
    nodes = [
        dict(id='Start', type='startEvent', def_='message', name=N('Claim received', 'Szkoda zgłoszona'), x=152, y=212),
        dict(id='Agent', type='adHocSubProcess', name=N('Handle claim (AI agent)', 'Obsłuż szkodę (agent AI)'), x=240, y=80, w=520, h=300),
        dict(id='Policy', type='serviceTask', parent='Agent', name=N('Read policy', 'Odczytaj polisę'), x=280, y=130),
        dict(id='Ask', type='userTask', parent='Agent', name=N('Ask customer', 'Zapytaj klienta'), x=420, y=130),
        dict(id='Fraud', type='serviceTask', parent='Agent', name=N('Get fraud score', 'Pobierz ocenę oszustwa'), x=560, y=130),
        dict(id='Pay', type='serviceTask', parent='Agent', name=N('Pay out', 'Wypłać odszkodowanie'), x=350, y=260),
        dict(id='Reject', type='sendTask', parent='Agent', name=N('Send rejection', 'Wyślij odmowę'), x=500, y=260),
        dict(id='End', type='endEvent', name=N('Claim closed', 'Szkoda zamknięta'), x=822, y=212),
    ]
    return D('AiClaimWeak', nodes, fl(('Start', 'Agent'), ('Agent', 'End')))


def claim_good():
    nodes = [
        dict(id='Start', type='startEvent', def_='message', name=N('Claim received', 'Szkoda zgłoszona'), x=152, y=222),
        dict(id='Agent', type='adHocSubProcess', name=N('Assess claim (AI agent)', 'Oceń szkodę (agent AI)'), x=230, y=90, w=470, h=300),
        dict(id='Policy', type='serviceTask', parent='Agent', name=N('Read policy', 'Odczytaj polisę'), x=260, y=150),
        dict(id='Ask', type='userTask', parent='Agent', name=N('Ask customer', 'Zapytaj klienta'), x=400, y=150),
        dict(id='Fraud', type='serviceTask', parent='Agent', name=N('Get fraud score', 'Pobierz ocenę oszustwa'), x=540, y=150),
        dict(id='Docs', type='serviceTask', parent='Agent', name=N('Read documents', 'Odczytaj dokumenty'), x=400, y=280),
        dict(id='Limit', type='businessRuleTask', name=N('Apply payout rules', 'Zastosuj reguły wypłat'), x=760, y=200),
        dict(id='Gw', type='exclusiveGateway', name=N('Decision?', 'Decyzja?'), x=915, y=215, lbl=(862, 268, 70)),
        dict(id='Pay', type='serviceTask', name=N('Pay out', 'Wypłać odszkodowanie'), x=1210, y=100),
        dict(id='Approve', type='userTask', name=N('Approve payout', 'Zatwierdź wypłatę'), x=1030, y=200),
        dict(id='Reject', type='sendTask', name=N('Send rejection', 'Wyślij odmowę'), x=1030, y=330),
        dict(id='Paid', type='endEvent', name=N('Claim paid', 'Szkoda wypłacona'), x=1372, y=122),
        dict(id='Rejected', type='endEvent', name=N('Claim rejected', 'Szkoda odrzucona'), x=1192, y=352),
        dict(id='Gw2', type='exclusiveGateway', name=N('Approved?', 'Zatwierdzona?'), x=1165, y=215, lbl=(1222, 194, 90)),
    ]
    flows = fl(('Start', 'Agent'), ('Agent', 'Limit'), ('Limit', 'Gw'), ('Gw', 'Pay'), ('Gw', 'Approve'), ('Gw', 'Reject'),
               ('Pay', 'Paid'), ('Reject', 'Rejected'), ('Approve', 'Gw2'), ('Gw2', 'Pay'), ('Gw2', 'Reject'))
    flows[3].update(name=N('pay, under limit', 'wypłata do limitu'), lbl=(960, 118, 110), cond=True)
    flows[4].update(name=N('pay, over limit', 'wypłata ponad limit'), lbl=(950, 245, 80), cond=True)
    flows[5].update(name=N('reject', 'odmowa'), lbl=(945, 345, 60), cond=True)
    flows[9].update(name=YES, lbl=(1160, 178, 25), cond=True)
    flows[10].update(name=NO, lbl=(1197, 272, 30), cond=True, wp=[(1190, 265), (1190, 300), (1080, 300), (1080, 330)])
    flows[3]['wp'] = [(940, 215), (940, 140), (1210, 140)]
    flows[9]['wp'] = [(1190, 215), (1190, 160), (1210, 160)]
    return D('AiClaimGood', nodes, flows)


def gated_tools():
    nodes = [
        dict(id='Start', type='startEvent', name=N('Request received', 'Wniosek otrzymany'), x=152, y=202),
        dict(id='Agent', type='serviceTask', name=N('AI agent decides next step', 'Agent AI wybiera następny krok'), x=230, y=180),
        dict(id='Gw', type='exclusiveGateway', name=N('Tool calls?', 'Wywołania narzędzi?'), x=385, y=195, lbl=(360, 166, 100)),
        dict(id='Gw2', type='exclusiveGateway', name=N('Irreversible tool?', 'Narzędzie nieodwracalne?'), x=505, y=195, lbl=(485, 150, 90)),
        dict(id='Approve', type='userTask', name=N('Approve tool call', 'Zatwierdź wywołanie'), x=590, y=290),
        dict(id='Join', type='exclusiveGateway', x=735, y=195),
        dict(id='Tools', type='adHocSubProcess', collapsed=True, name=N('Run tools', 'Wykonaj narzędzia'), x=830, y=180, w=100, h=80),
        dict(id='Done', type='endEvent', name=N('Answer ready', 'Odpowiedź gotowa'), x=392, y=362),
    ]
    flows = fl(('Start', 'Agent'), ('Agent', 'Gw'), ('Gw', 'Gw2'), ('Gw', 'Done'), ('Gw2', 'Join'), ('Gw2', 'Approve'),
               ('Approve', 'Join'), ('Join', 'Tools'), ('Tools', 'Agent'))
    flows[2].update(name=YES, lbl=(440, 225, 25), cond=True)
    flows[3].update(name=NO, lbl=(415, 300, 25), cond=True, wp=[(410, 245), (410, 362)])
    flows[4].update(name=NO, lbl=(600, 200, 25), cond=True)
    flows[5].update(name=YES, lbl=(515, 300, 25), cond=True)
    flows[8]['wp'] = [(880, 180), (880, 120), (280, 120), (280, 180)]
    flows[6]['wp'] = [(690, 330), (760, 330), (760, 245)]
    return D('AiGatedTools', nodes, flows)


def guardrail_sandwich():
    nodes = [
        dict(id='Start', type='startEvent', def_='message', name=N('Question received', 'Pytanie otrzymane'), x=152, y=202),
        dict(id='Redact', type='serviceTask', name=N('Check and mask input', 'Sprawdź i zamaskuj dane'), x=230, y=180),
        dict(id='Agent', type='adHocSubProcess', collapsed=True, name=N('Draft answer (AI agent)', 'Przygotuj odpowiedź (agent AI)'), x=380, y=180, w=100, h=80),
        dict(id='Timer', type='boundaryEvent', def_='timer', attached='Agent', name=N('10 min', '10 min'), x=412, y=242, lbl=(445, 275, 40)),
        dict(id='Review', type='businessRuleTask', name=N('Check answer', 'Sprawdź odpowiedź'), x=530, y=180),
        dict(id='Gw', type='exclusiveGateway', name=N('Answer acceptable?', 'Odpowiedź do przyjęcia?'), x=685, y=195, lbl=(650, 166, 120)),
        dict(id='Send', type='sendTask', name=N('Send answer', 'Wyślij odpowiedź'), x=930, y=180),
        dict(id='Human', type='userTask', name=N('Answer by a person', 'Odpowiedź przez człowieka'), x=780, y=320),
        dict(id='End', type='endEvent', name=N('Answered', 'Odpowiedziano'), x=1082, y=202),
    ]
    flows = fl(('Start', 'Redact'), ('Redact', 'Agent'), ('Agent', 'Review'), ('Review', 'Gw'), ('Gw', 'Send'), ('Gw', 'Human'),
               ('Human', 'Send'), ('Send', 'End'), ('Timer', 'Human'))
    flows[4].update(name=YES, lbl=(760, 200, 25), cond=True)
    flows[5].update(name=NO, lbl=(715, 300, 25), cond=True)
    flows[6]['wp'] = [(880, 360), (980, 360), (980, 260)]
    flows[8]['wp'] = [(430, 278), (430, 370), (780, 370)]
    return D('AiGuardrails', nodes, flows)


def router():
    nodes = [
        dict(id='Start', type='startEvent', def_='message', name=N('E-mail received', 'E-mail otrzymany'), x=152, y=222),
        dict(id='Classify', type='serviceTask', name=N('Classify request (AI)', 'Sklasyfikuj zgłoszenie (AI)'), x=230, y=200),
        dict(id='Gw', type='exclusiveGateway', name=N('Category and confidence', 'Kategoria i pewność'), x=385, y=215, lbl=(300, 292, 110)),
        dict(id='Invoice', type='callActivity', name=N('Invoice question', 'Pytanie o fakturę'), x=580, y=80),
        dict(id='Complaint', type='callActivity', name=N('Complaint', 'Reklamacja'), x=580, y=200),
        dict(id='Triage', type='userTask', name=N('Triage manually', 'Przydziel ręcznie'), x=580, y=320),
        dict(id='End1', type='endEvent', x=732, y=102), dict(id='End2', type='endEvent', x=732, y=222), dict(id='End3', type='endEvent', x=732, y=342),
    ]
    flows = fl(('Start', 'Classify'), ('Classify', 'Gw'), ('Gw', 'Invoice'), ('Gw', 'Complaint'), ('Gw', 'Triage'),
               ('Invoice', 'End1'), ('Complaint', 'End2'), ('Triage', 'End3'))
    flows[2].update(name=N('invoice, sure', 'faktura, pewne'), lbl=(440, 95, 110), cond=True)
    flows[3].update(name=N('complaint, sure', 'reklamacja, pewne'), lbl=(450, 200, 110), cond=True)
    flows[4].update(name=N('unsure or other', 'niepewne lub inne'), lbl=(440, 340, 110), cond=True)
    return D('AiRouter', nodes, flows)


if __name__ == '__main__':
    claim_weak().write(OUT, 'claim-agent-weak')
    claim_good().write(OUT, 'claim-agent-good')
    gated_tools().write(OUT, 'gated-tools')
    guardrail_sandwich().write(OUT, 'guardrail-sandwich')
    router().write(OUT, 'ai-router')
    print('ok')
