from vis import *


def _cells(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 30, 250, 50, t('Komórka', 'Cell'), '< 5'),
        (20, 100, 250, 50, t('Komórka', 'Cell'), '"PL"'),
        (20, 170, 250, 50, t('Komórka', 'Cell'), '${weight >= 5 && weight <= 30}'),
        (20, 240, 250, 50, t('Komórka', 'Cell'), '[5..30]'),
        (360, 30, 240, 50, 'JUEL', '#{weight < 5}', 'pri'),
        (360, 100, 240, 50, 'JUEL', '#{country == "PL"}', 'pri'),
        (360, 170, 240, 50, 'JUEL', t('wyrażenie bez zmian', 'expression as is'), 'pri'),
        (360, 240, 240, 50, 'JUEL', '#{weight == [5..30]}', 'mute'),
        (680, 30, 160, 50, t('działa', 'works'), '', 'acc'),
        (680, 100, 160, 50, t('działa', 'works'), '', 'acc'),
        (680, 170, 160, 50, t('działa', 'works'), '', 'acc'),
        (680, 240, 160, 50, t('błąd parsowania', 'parse error'), ''),
    ]
    lines = [(f'M272 {y}H358', t('+ wejście', '+ input') if y == 55 else '', 315, y - 8) for y in (55, 125, 195, 265)]
    lines += [(f'M602 {y}H678', '', 0, 0) for y in (55, 125, 195, 265)]
    return flow(860, 305, boxes, lines,
        t('Jak Flowable zamienia komórki wejściowe na wyrażenia JUEL. Konstrukcje FEEL, które nie pasują do schematu „wejście, operator, wartość”, kończą się błędem albo cichą pomyłką.',
          'How Flowable turns input cells into JUEL expressions. FEEL constructs that do not fit the "input, operator, value" pattern end in an error or a silent mistake.'))


def _drd(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 30, 820, 200, '', '', 'mute'),
        (60, 140, 160, 56, 'income', 'inputData', 'mute'),
        (330, 140, 180, 56, 'score', t('decyzja zamknięta', 'encapsulated decision')),
        (620, 60, 180, 56, 'risk', t('decyzja wyjściowa', 'output decision'), 'acc'),
    ]
    lines = [
        ('M130 50h0', t('Usługa decyzyjna loanCheck', 'Decision service loanCheck'), 160, 52, 'noarrow'),
        ('M222 168H328', '', 0, 0),
        ('M512 168H560V88H618', 'requiredDecision', 640, 150),
        
    ]
    return flow(860, 245, boxes, lines,
        t('Wywołujący podaje dochód i dostaje ryzyko. Punktacja jest liczona wewnątrz usługi i nie trafia do wyniku.',
          'The caller passes the income and gets the risk. The score is computed inside the service and does not appear in the result.'))


VIS = [
    (1, 4, _cells(True), _cells(False)),
    (3, 5, _drd(True), _drd(False)),
]
