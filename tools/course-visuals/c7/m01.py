from vis import *


def _library(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (10, 20, 560, 270, '', '', 'mute'),
        (30, 60, 520, 44, t('Twój kod: kontroler REST, listener Kafki, scheduler', 'Your code: REST controller, Kafka listener, scheduler'), ''),
        (50, 140, 480, 130, '', '', 'mute'),
        (70, 175, 140, 44, 'Services API', 'runtimeService…', 'pri'),
        (230, 175, 140, 44, 'Command Executor', t('BPMN → PVM', 'BPMN → PVM')),
        (390, 175, 120, 44, 'Job Executor', t('wątki w tle', 'in background')),
        (70, 228, 440, 30, t('Delegaty i listenery: ten sam wątek i transakcja', 'Delegates, listeners: same thread and transaction'), '', 'acc'),
        (660, 150, 140, 60, t('Relacyjna baza', 'Relational DB'), t('tabele ACT_*', 'ACT_* tables')),
    ]
    lines = [
        ('M140 104V173', 'startProcessInstanceByKey(…)', 250, 130),
        ('M530 200H658', 'MyBatis', 594, 192),
    ]
    extra = (f'<text x="30" y="44" font-weight="700">{t("Twoja aplikacja (jedna JVM)", "Your application (one JVM)")}</text>'
             f'<text x="512" y="162" text-anchor="end" font-weight="700">Process Engine</text>')
    return flow(820, 300, boxes, lines,
        t('Silnik C7 to biblioteka w Twojej JVM. Wywołanie API wykonuje proces w wątku wywołującego, a jedynym miejscem stanu jest baza: dlatego węzły są bezstanowe, a kod delegata dzieli transakcję z silnikiem.',
          'The C7 engine is a library in your JVM. An API call executes the process in the caller\'s thread, and the database is the only place holding state: that is why nodes are stateless and delegate code shares the transaction with the engine.'),
        extra=extra)


def _cockpit(pl):
    t = (lambda a, b: a if pl else b)
    d = bpmn([('start', ''), ('task:service', t('Sprawdź klienta', 'Check customer')), ('task:user', t('Zatwierdź', 'Approve')), ('end', '')],
             token=2, incident=1, chrome=True, w=560, h=130)
    side = [t('order-process · v3', 'order-process · v3'), 'invoice · v7', 'onboarding · v2']
    main = d + kv([(t('Działające instancje', 'Running instances'), '412'), (t('Incydenty', 'Incidents'), t('3 × failedJob na „Sprawdź klienta”', '3 × failedJob on "Check customer"')), (t('Operacje', 'Actions'), t('retry, modyfikacja, zawieszenie', 'retry, modification, suspension'))], '6px 0 0')
    return app('localhost:8080/camunda/app/cockpit', t('Definicje procesów', 'Process definitions'), side, main,
        t('Schematyczny widok definicji w Cockpicie: tokeny na diagramie pokazują, gdzie stoją instancje, a czerwony znacznik prowadzi do incydentów. Stąd operator ponawia joby i modyfikuje instancje.',
          'A schematic definition view in Cockpit: tokens on the diagram show where instances wait, and the red marker leads to incidents. This is where an operator retries jobs and modifies instances.'))


VIS = [
    (2, -2, _library(True), _library(False)),
    (4, 1, _cockpit(True), _cockpit(False)),
]
