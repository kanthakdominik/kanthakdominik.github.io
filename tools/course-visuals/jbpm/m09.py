from vis import *


def _saga(pl):
    t = (lambda a, b: a if pl else b)
    items = [
        ('start', ''),
        ('task:script', 'Book hotel', {'boundary': 'comp'}),
        ('task:script', 'Book flight', {'boundary': 'comp'}),
        ('task:service', 'Charge card', {'boundary': 'error'}),
        ('task:script', 'Confirm'),
        ('end', ''),
    ]

    def extra(pos, cy):
        (hx, _), (fx, _), (cx, _) = pos[1], pos[2], pos[3]
        y = cy + 95
        out = []
        for x, lab in ((hx, 'Cancel hotel'), (fx, 'Cancel flight')):
            out.append(f'<path d="M{x + 110} {cy + 48}V{y - 22}" class="ln" style="stroke:var(--mute);stroke-dasharray:4 3"/>')
            out.append(f'<rect x="{x + 45}" y="{y - 20}" width="130" height="44" rx="8" class="bx" style="stroke-dasharray:5 4"/>')
            out.append(f'<text x="{x + 110}" y="{y + 6}" text-anchor="middle" font-weight="600" style="font-size:12.5px">{lab}</text>')
        out.append(f'<path d="M{cx + 110} {cy + 48}V{y + 2}H{cx + 60}" class="ln" style="stroke:var(--ink)"/>')
        out.append(f'<circle cx="{cx + 42}" cy="{y + 2}" r="18" class="bx" style="stroke-width:1.6"/><circle cx="{cx + 42}" cy="{y + 2}" r="14.5" class="bx" style="stroke-width:1.2"/>')
        out.append(sym('comp', cx + 42, y + 2, True))
        return ''.join(out)
    return bpmn(items, h=220, extra=extra,
                cap=t('Saga rezerwacji podróży. Wyjątek z płatności łapie zdarzenie błędu, a zdarzenie rzucające kompensację uruchamia zadania cofające zakończonych kroków, w odwrotnej kolejności: najpierw lot, potem hotel.',
                      'The trip booking saga. An error event catches the payment exception, and a compensation throw event runs the undo tasks of the completed steps in reverse order: first the flight, then the hotel.'))


VIS = [
    (3, 1, _saga(True), _saga(False)),
]
