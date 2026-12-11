from vis import *


def _family(pl):
    t = (lambda a, b: a if pl else b)
    xs = [25, 147, 269, 391, 513]
    names = [('BPMN', t('procesy', 'processes')), ('CMMN', t('sprawy', 'cases')), ('DMN', t('decyzje', 'decisions')),
             ('IDM', t('tożsamość', 'identity')), ('Event Registry', t('zdarzenia', 'events'))]
    boxes = [(10, 30, 640, 245, '', '', 'mute'),
             (250, 48, 180, 44, t('Silnik aplikacji', 'App engine'), t('nadrzędny', 'lead engine'), 'pri')]
    lines = []
    for x, (n, s) in zip(xs, names):
        boxes.append((x, 120, 110, 50, n, s, 'acc'))
        lines.append((f'M340 92V106H{x + 55}V118', '', 0, 0))
        lines.append((f'M{x + 55} 170V196', '', 0, 0, 'noarrow'))
    boxes += [(25, 198, 598, 56, t('Wspólne usługi', 'Shared services'),
               t('zadania · zmienne · joby · powiązania · subskrypcje zdarzeń · batch',
                 'tasks · variables · jobs · links · event subscriptions · batch')),
              (700, 110, 150, 70, 'Kafka · JMS · RabbitMQ', t('kanały', 'channels')),
              (700, 198, 150, 56, t('Baza danych', 'Database'), 'ACT_* · FLW_*')]
    lines += [('M623 145H698', '', 0, 0), ('M623 226H698', '', 0, 0)]
    extra = f'<text x="330" y="22" text-anchor="middle" font-weight="700">{t("Jedna aplikacja Javy · jedno źródło danych · jedna transakcja", "One Java application · one data source · one transaction")}</text>'
    return flow(860, 285, boxes, lines,
        t('Silnik aplikacji jest nadrzędny, a pozostałe silniki podpinają się do niego przez konfiguratory. Wszystkie korzystają ze wspólnych usług i jednej bazy, a Event Registry łączy je z brokerami wiadomości.',
          'The app engine is the lead, and the other engines attach to it through configurators. All of them use the shared services and one database, and the Event Registry connects them to message brokers.'),
        extra)


def _topologies(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (10, 34, 410, 140, '', '', 'mute'),
        (28, 78, 165, 60, t('Kod biznesowy', 'Business code'), t('delegaty, listenery', 'delegates, listeners')),
        (238, 78, 165, 60, t('Silnik Flowable', 'Flowable engine'), t('serwisy Java', 'Java services'), 'pri'),
        (140, 205, 150, 50, t('Baza danych', 'Database'), ''),
        (440, 34, 410, 140, '', '', 'mute'),
        (455, 78, 160, 60, t('Zewnętrzni workerzy', 'External workers'), t('dowolny język', 'any language')),
        (672, 78, 165, 60, 'flowable-rest', t('kontener Docker', 'Docker container'), 'pri'),
        (680, 205, 150, 50, t('Baza danych', 'Database'), ''),
    ]
    lines = [
        ('M193 108H236', '', 0, 0),
        ('M320 138V230H292', t('jedna transakcja', 'one transaction'), 395, 190),
        ('M615 100H670', 'HTTP', 642, 92),
        ('M670 118H617', '', 0, 0),
        ('M755 138V203', '', 0, 0),
    ]
    extra = (f'<text x="215" y="24" text-anchor="middle" font-weight="700">{t("Silnik osadzony", "Embedded engine")}</text>'
             f'<text x="645" y="24" text-anchor="middle" font-weight="700">{t("Serwer REST", "REST server")}</text>')
    return flow(860, 270, boxes, lines,
        t('Po lewej kod i silnik żyją w jednym procesie i dzielą transakcję. Po prawej silnik działa sam, a workerzy pobierają i kończą pracę przez HTTP, każdy krok we własnej transakcji.',
          'On the left, the code and the engine live in one process and share a transaction. On the right, the engine runs on its own, and workers fetch and complete work over HTTP, each step in its own transaction.'),
        extra)


VIS = [
    (1, 3, _family(True), _family(False)),
    (5, 4, _topologies(True), _topologies(False)),
]
