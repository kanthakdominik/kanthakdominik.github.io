from vis import *


def _outbound(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (10, 60, 160, 64, 'Zeebe', t('job typu io.camunda:http-json:1', 'job of type io.camunda:http-json:1'), 'pri'),
        (290, 30, 240, 124, '', '', 'mute'),
        (310, 60, 200, 64, 'Connector runtime', t('aktywuje joba, rozwiązuje {{secrets.CRM_TOKEN}}', 'activates the job, resolves {{secrets.CRM_TOKEN}}'), 'acc'),
        (640, 60, 150, 64, 'CRM API', 'GET /customers/42'),
        (310, 180, 200, 44, t('Magazyn sekretów', 'Secret store'), t('zmienne środowiska, vault', 'env variables, vault')),
    ]
    lines = [
        ('M170 82H308', t('aktywacja', 'activate'), 230, 74),
        ('M510 82H638', 'HTTP', 585, 74),
        ('M638 104H512', '200 / 404 / 503', 585, 122, 'dash'),
        ('M308 104H172', t('wynik / błąd BPMN', 'result / BPMN error'), 230, 122, 'dash'),
        ('M410 180V126', '', 0, 0, 'dash'),
    ]
    extra = f'<text class="mu" x="410" y="22" text-anchor="middle">{t("osobna aplikacja, poza Twoim kodem", "a separate application, outside your code")}</text>'
    return flow(810, 240, boxes, lines,
        t('Droga jednego wywołania konektora REST. Dla Zeebe to zwykły job; środowisko konektorów robi to, co zrobiłby Twój worker, a token z sekretu nie trafia ani do modelu, ani do zmiennych procesu.',
          'The path of one REST connector call. To Zeebe it is an ordinary job; the connector runtime does what your worker would do, and the token from the secret never reaches the model or the process variables.'),
        extra=extra)


VIS = [
    (2, 1, _outbound(True), _outbound(False)),
]
