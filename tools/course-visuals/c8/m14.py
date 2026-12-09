from vis import *


def _drd(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (300, 20, 190, 56, t('Decyzja kredytowa', 'Credit decision'), t('tabela, polityka First', 'table, hit policy First'), 'pri'),
        (120, 130, 170, 56, t('Klasa ryzyka', 'Risk class'), t('tabela, Unique', 'table, Unique')),
        (500, 130, 170, 56, t('Wysokość raty', 'Instalment'), t('wyrażenie literalne', 'literal expression')),
        (120, 240, 170, 56, t('Ocena punktowa', 'Credit score'), t('tabela, Collect (sum)', 'table, Collect (sum)')),
        (500, 240, 170, 50, t('Dane wniosku', 'Application data'), t('dane wejściowe', 'input data'), 'mute'),
        (-1, 0, 0, 0, '', ''),
    ][:-1]
    lines = [
        ('M205 130V100H360V78', '', 0, 0),
        ('M585 130V100H430V78', '', 0, 0),
        ('M205 240V188', '', 0, 0),
        ('M500 265H292', '', 0, 0, 'dash'),
        ('M585 240V188', '', 0, 0, 'dash'),
    ]
    ks = (f'<path class="bx" d="M720 30h150v44q-18 10-37 0t-38 0t-37 0t-38 0z" style="stroke-dasharray:5 4"/>'
          f'<text x="795" y="52" text-anchor="middle" font-weight="600">{t("Polityka kredytowa", "Credit policy")}</text>'
          f'<text class="mu" x="795" y="98" text-anchor="middle">{t("źródło wiedzy", "knowledge source")}</text>'
          '<path class="ln" d="M720 50H494" stroke-dasharray="2 4"/>')
    return flow(890, 310, boxes, lines,
        t('Mały DRD. Pełne strzałki to wymagania między decyzjami: wywołanie „Decyzji kredytowej” najpierw liczy ocenę punktową, klasę ryzyka i ratę. Linie przerywane i elementy z przerywaną ramką to dokumentacja, której silnik nie wykonuje.',
          'A small DRD. Solid arrows are requirements between decisions: evaluating "Credit decision" first computes the credit score, the risk class and the instalment. Dashed lines and dashed elements are documentation that the engine does not execute.'),
        extra=ks)


VIS = [
    (3, 2, _drd(True), _drd(False)),
]
