from vis import *


def _versions(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 40, 180, 50, t('Zmiana', 'Change'), 'invoice.bpmn20.xml', 'acc'),
        (300, 20, 250, 90, '', '', 'mute'),
        (315, 45, 105, 50, 'invoice v2', t('zmieniony', 'changed'), 'pri'),
        (430, 45, 105, 50, 'refund v2', t('bez zmian', 'unchanged')),
        (300, 140, 250, 90, '', '', 'mute'),
        (315, 165, 105, 50, 'invoice v2', t('zmieniony', 'changed'), 'pri'),
        (430, 165, 105, 50, 'refund v1', t('zostaje', 'stays'), 'mute'),
        (620, 40, 220, 50, t('domyślnie', 'default'), t('jedno wdrożenie, wszystko', 'one deployment, everything')),
        (620, 160, 220, 50, 'single-resource', t('wdrożenie na plik', 'one deployment per file'), 'acc'),
    ]
    lines = [
        ('M202 65H298', '', 0, 0),
        ('M110 92V190H298', '', 0, 0),
        ('M552 65H618', '', 0, 0, 'noarrow'),
        ('M552 190H618', '', 0, 0, 'noarrow'),
    ]
    return flow(860, 245, boxes, lines,
        t('Ta sama zmiana jednego pliku w dwóch trybach wdrażania. Domyślnie nową wersję dostaje każdy proces z katalogu, w trybie single-resource tylko ten zmieniony.',
          'The same change to one file in two deployment modes. By default every process in the folder gets a new version; in single-resource mode only the changed one.'))


def _app(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 90, 190, 60, 'orders.zip', 'orders.app + 2 ' + t('modele', 'models'), 'mute'),
        (280, 90, 200, 60, t('Wdrożenie aplikacji', 'App deployment'), 'ordersApp v1', 'pri'),
        (570, 20, 260, 60, t('Wdrożenie BPMN', 'BPMN deployment'), 'appOrder v1 · parent = app'),
        (570, 160, 260, 60, t('Wdrożenie CMMN', 'CMMN deployment'), 'appComplaint v1 · parent = app'),
    ]
    lines = [
        ('M212 120H278', '', 0, 0),
        ('M482 110H525V50H568', '', 0, 0),
        ('M482 130H525V190H568', '', 0, 0),
    ]
    return flow(860, 240, boxes, lines,
        t('Archiwum aplikacji daje jedno wdrożenie w silniku aplikacji i wdrożenia podrzędne w silnikach, do których należą modele.',
          'An app archive gives one deployment in the app engine and child deployments in the engines the models belong to.'))


VIS = [
    (3, 2, _versions(True), _versions(False)),
    (4, 5, _app(True), _app(False)),
]
