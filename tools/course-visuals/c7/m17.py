from vis import *


def _saga(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (10, 20, 790, 250, '', '', 'mute'),
        (40, 60, 150, 54, t('Rezerwuj hotel', 'Book hotel'), ''),
        (240, 60, 150, 54, t('Rezerwuj lot', 'Book flight'), ''),
        (440, 60, 150, 54, t('Obciąż kartę', 'Charge card'), ''),
        (40, 180, 150, 50, t('Anuluj hotel', 'Cancel hotel'), t('handler kompensacji', 'compensation handler'), 'acc'),
        (240, 180, 150, 50, t('Anuluj lot', 'Cancel flight'), t('handler kompensacji', 'compensation handler'), 'acc'),
        (620, 140, 165, 54, 'throw compensation', t('zdarzenie pośrednie', 'intermediate event'), 'pri'),
    ]
    lines = [
        ('M190 87H238', '', 0, 0), ('M390 87H438', '', 0, 0),
        ('M140 127V178', '', 0, 0, 'dash'), ('M340 127V178', '', 0, 0, 'dash'),
        ('M560 127V167H618', 'PAYMENT_FAILED', 495, 171),
        ('M700 194V240H232', t('kompensacja w odwrotnej kolejności: najpierw lot, potem hotel', 'compensation in reverse order: flight first, then hotel'), 470, 258, 'dash'),
    ]
    circ = ''.join(f'<circle cx="{x}" cy="114" r="12" class="bx" style="stroke-width:1.4"/><text x="{x}" y="118.5" text-anchor="middle" style="font-size:11px" class="mu">{s}</text>'
                   for x, s in [(140, '«'), (340, '«'), (560, '⚡')])
    extra = f'<text x="30" y="44" font-weight="700">{t("Podróż (podproces)", "Trip (sub-process)")}</text>' + circ
    return flow(810, 280, boxes, lines,
        t('SAGA w jednym podprocesie. Odmowa płatności to błąd BPMN złapany na zadaniu; zdarzenie kompensacji uruchamia handlery tylko tych kroków, które się zakończyły, od ostatniego do pierwszego.',
          'A SAGA in one sub-process. A declined payment is a BPMN error caught on the task; the compensation event runs the handlers only of the steps that completed, from the last to the first.'),
        extra=extra)


VIS = [
    (5, -2, _saga(True), _saga(False)),
]
