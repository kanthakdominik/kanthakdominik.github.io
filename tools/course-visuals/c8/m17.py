from vis import *


def _agent(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (10, 30, 510, 210, '', '', 'mute'),
        (30, 60, 170, 60, 'AI Agent', t('prompt, pamięć, limity', 'prompt, memory, limits'), 'pri'),
        (30, 170, 110, 48, 'getOrder', t('zadanie serw.', 'service task')),
        (150, 170, 110, 48, 'refund', t('konektor', 'connector')),
        (270, 170, 110, 48, 'askCustomer', t('zadanie użytk.', 'user task')),
        (390, 170, 110, 48, 'escalate', 'call activity'),
        (640, 60, 150, 60, t('Model językowy', 'Language model'), t('np. Claude', 'e.g. Claude'), 'acc'),
    ]
    lines = [
        ('M200 80H638', t('① zadanie + opisy narzędzi', '① task + tool descriptions'), 420, 72),
        ('M638 104H202', t('② wywołaj getOrder(A-1001)', '② call getOrder(A-1001)'), 420, 122),
        ('M85 120V168', t('③ silnik wykonuje narzędzie jako BPMN', '③ the engine runs the tool as BPMN'), 280, 150, 'dash'),
    ]
    extra = (f'<text x="30" y="52" font-weight="700">{t("Podproces ad hoc", "Ad-hoc sub-process")}</text>'
             f'<text class="mu" x="640" y="150">{t("④ wynik wraca do rozmowy;", "④ the result goes back into")}</text>'
             f'<text class="mu" x="640" y="168">{t("pętla trwa aż do", "the conversation; the loop")}</text>'
             f'<text class="mu" x="640" y="186">{t("ostatecznej odpowiedzi", "runs until a final answer")}</text>')
    return flow(830, 255, boxes, lines,
        t('Pętla agenta w Camundzie. Narzędzia w podprocesie nie mają przepływów; o kolejności decyduje model, ale każde wywołanie jest zwykłym elementem BPMN z ponowieniami, incydentami i śladem w Operate.',
          'The agent loop in Camunda. The tools in the sub-process have no flows; the model decides the order, but every call is an ordinary BPMN element with retries, incidents and a trace in Operate.'),
        extra=extra)


VIS = [
    (2, 2, _agent(True), _agent(False)),
]
