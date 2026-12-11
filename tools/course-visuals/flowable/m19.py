from vis import *


def _agents(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 20, 420, 200, '', '', 'mute'),
        (40, 50, 170, 60, t('Agent orkiestrujący', 'Orchestrator agent'), t('proponuje kroki', 'suggests steps'), 'acc'),
        (250, 50, 170, 60, t('Zadanie człowieka', 'Human task'), t('akceptacja wypłaty', 'payout approval'), 'pri'),
        (40, 140, 170, 60, 'AI Agent Task', t('agent dokumentów', 'document agent'), 'acc'),
        (250, 140, 170, 60, 'AI Agent Task', t('agent utility', 'utility agent'), 'acc'),
        (520, 40, 170, 60, 'Guardrail', t('zaliczony / niezaliczony', 'pass / fail'), 'mute'),
        (520, 140, 170, 60, t('Model językowy', 'Language model'), t('dowolny dostawca', 'any provider'), ''),
        (770, 90, 150, 60, 'Hub', t('wymiany agentów', 'agent exchanges'), 'pri'),
    ]
    lines = [
        ('M230 30h0', t('Sprawa CMMN', 'CMMN case'), 230, 36, 'noarrow'),
        ('M212 80H248', '', 0, 0),
        ('M442 120H518V72', '', 0, 0),
        ('M605 102V138', t('przed i po', 'before and after'), 650, 124),
        ('M692 170H730V120H768', '', 0, 0),
    ]
    return flow(940, 235, boxes, lines,
        t('Agenci działają wewnątrz sprawy. Wywołanie modelu przechodzi przez guardrail, a każda wymiana trafia do śladu w Hub. Krok, którego nie da się cofnąć, zostaje zadaniem człowieka.',
          'Agents work inside the case. The model call passes through a guardrail, and every exchange ends up in the trace in Hub. A step that cannot be undone stays a human task.'))


VIS = [
    (3, 3, _agents(True), _agents(False)),
]
