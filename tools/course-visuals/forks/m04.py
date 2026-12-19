from vis import *


def _paths(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 120, 150, 60, 'Camunda 7.24', 'Spring Boot 3.5', 'mute'),
        (250, 20, 170, 60, 'CIB seven 2.2', 'Spring Boot 3.5', 'acc'),
        (250, 120, 170, 60, 'Operaton 1.1.5', t('Spring Boot 3.5, bez wsparcia', 'Spring Boot 3.5, end of life'), ''),
        (510, 20, 170, 60, 'CIB seven 3.0', 'Spring Boot 4.1', 'pri'),
        (510, 120, 170, 60, 'Operaton 2.2', 'Spring Boot 4.1', 'pri'),
    ]
    lines = [
        ('M170 140L248 60', '', 0, 0),
        ('M170 150L248 150', '', 0, 0, 'dash'),
        ('M170 165C300 230 420 230 508 168', '', 0, 0),
        ('M420 50L508 50', '', 0, 0),
        ('M420 150L508 150', '', 0, 0, 'dash'),
    ]
    extra = (f'<text x="345" y="235" text-anchor="middle" class="mu">{t("jeden krok: fork + Spring Boot 4", "one step: fork + Spring Boot 4")}</text>')
    return flow(700, 250, boxes, lines,
        t('Trzy drogi z Camundy 7.24. Górna: CIB seven 2.2 bez zmiany Spring Boota, Spring Boot 4 później razem z CIB seven 3.0. Dolna: Operaton w jednym kroku razem ze Spring Bootem 4. Linie przerywane to droga przez Operaton 1.1.5, który działa, ale nie dostaje już poprawek, więc nadaje się tylko na krótki etap pośredni.',
          'Three paths from Camunda 7.24. Top: CIB seven 2.2 without changing Spring Boot, then Spring Boot 4 later together with CIB seven 3.0. Bottom: Operaton in one step together with Spring Boot 4. The dashed lines are the path through Operaton 1.1.5, which works but no longer gets fixes, so it only suits a short intermediate stage.'),
        extra=extra)


VIS = [
    (5, 1, _paths(True), _paths(False)),
]
