from vis import *


def _seq(pl):
    t = (lambda a, b: a if pl else b)
    A = t('Sprawa (CMMN)', 'Case (CMMN)')
    B = t('Proces payout (BPMN)', 'Process payout (BPMN)')
    U = t('Księgowy', 'Accountant')
    return seq([A, B, U], [
        (A, A, t('sentry sApproved spełniony', 'sentry sApproved satisfied')),
        (A, B, t('start, in: amount = 1200', 'start, in: amount = 1200')),
        (A, A, t('payout: active, sprawa czeka', 'payout: active, case waits')),
        (B, U, t('zadanie Confirm transfer', 'task Confirm transfer')),
        (U, B, 'complete', True),
        (B, B, 'paid = 1200'),
        (B, A, t('koniec, out: paidAmount = 1200', 'end, out: paidAmount = 1200'), True),
        (A, A, t('payout: completed', 'payout: completed')),
    ], t('Blokujące wywołanie procesu ze sprawy. Zmienne przechodzą tylko przez jawne mapowania flowable:in i flowable:out.',
         'A blocking process call from a case. Variables pass only through the explicit flowable:in and flowable:out mappings.'), colw=260)


def _layers(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 20, 820, 70, t('Sprawa CMMN: szkoda', 'CMMN case: claim'), t('etapy, kamienie milowe, działania specjalisty, reaktywacja', 'stages, milestones, specialist actions, reactivation'), 'pri'),
        (20, 140, 250, 64, t('Proces BPMN: wypłata', 'BPMN process: payout'), 'processTask'),
        (305, 140, 250, 64, t('Proces BPMN: korespondencja', 'BPMN process: letters'), 'processTask'),
        (590, 140, 250, 64, t('Decyzja DMN: rzeczoznawca?', 'DMN decision: assessor?'), 'decisionTask', 'acc'),
    ]
    lines = [
        ('M145 92V138', '', 0, 0),
        ('M430 92V138', '', 0, 0),
        ('M715 92V138', '', 0, 0),
    ]
    return flow(860, 220, boxes, lines,
        t('Układ, który sprawdza się najczęściej: sprawa prowadzi całość, powtarzalne fragmenty są procesami, a reguły tabelami decyzyjnymi.',
          'The arrangement that works most often: the case runs the whole thing, repeatable parts are processes, and rules are decision tables.'))


VIS = [
    (1, 7, _seq(True), _seq(False)),
    (6, 4, _layers(True), _layers(False)),
]
