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


if __name__ == '__main__':
    claim_weak().write(OUT, 'claim-agent-weak')
    claim_good().write(OUT, 'claim-agent-good')
    print('ok')
