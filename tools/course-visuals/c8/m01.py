from vis import *


def _lib_vs_platform(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        # Camunda 7: one JVM
        (20, 40, 300, 170, '', '', 'mute'),
        (40, 60, 120, 56, t('Kod biznesowy', 'Business code'), t('delegaty', 'delegates')),
        (180, 60, 120, 56, t('Silnik C7', 'C7 engine'), t('biblioteka', 'library'), 'pri'),
        (40, 140, 260, 50, t('Relacyjna baza: stan, historia, zapytania', 'Relational DB: state, history, queries'), ''),
        # Camunda 8
        (390, 40, 140, 56, t('Twoja aplikacja', 'Your application'), 'job worker'),
        (630, 40, 160, 56, 'Zeebe', t('log zdarzeń, partycje', 'event log, partitions'), 'acc'),
        (630, 150, 160, 56, 'Secondary storage', t('wyszukiwanie, Operate', 'search, Operate')),
        (390, 150, 140, 56, 'Operate · Tasklist', t('aplikacje webowe', 'web apps')),
    ]
    lines = [
        ('M160 88H178', '', 0, 0, 'noarrow'),
        ('M530 58H628', t('pobierz joba', 'activate job'), 579, 50),
        ('M628 80H532', t('wynik', 'result'), 579, 96),
        ('M710 96V148', t('eksport', 'export'), 740, 126),
        ('M628 178H532', t('odczyt', 'read'), 579, 170),
    ]
    extra = (f'<text x="170" y="28" text-anchor="middle" font-weight="700">Camunda 7 · {t("jeden proces JVM", "one JVM process")}</text>'
             f'<text x="590" y="28" text-anchor="middle" font-weight="700">Camunda 8 · {t("osobne systemy przez sieć", "separate systems over the network")}</text>'
             '<path class="ln" d="M360 20V220" stroke-dasharray="3 5" style="stroke-width:1"/>')
    return flow(800, 230, boxes, lines,
        t('Po lewej Camunda 7: kod i silnik dzielą proces JVM, transakcję i jedną bazę. Po prawej Camunda 8: aplikacja rozmawia z Zeebe przez sieć, a zapis (log) i odczyt (secondary storage) są rozdzielone.',
          'On the left, Camunda 7: code and engine share the JVM process, the transaction and one database. On the right, Camunda 8: the application talks to Zeebe over the network, and writing (the log) and reading (secondary storage) are separate.'),
        extra)


VIS = [
    (1, 2, _lib_vs_platform(True), _lib_vs_platform(False)),
]
