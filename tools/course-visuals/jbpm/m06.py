from vis import *


def _review(pl):
    t = (lambda a, b: a if pl else b)
    items = [
        ('start', ''),
        ('sub', 'Quality check'),
        ('call', 'Notify customer'),
        ('gw:e', ''),
        ('signal', 'pickedUp'),
        ('task:script', 'Mark shipped'),
        ('end', ''),
    ]

    def extra(pos, cy):
        gx, gs = pos[3]
        sx, _ = pos[4]
        tx, _ = pos[5]
        ex, _ = pos[6]
        y = cy + 75
        c = sx + 18
        return (f'<path d="M{gx + 22} {cy + 22}V{y}H{c - 20}" class="ln" style="stroke:var(--ink);stroke-width:1.6"/>'
                f'<circle cx="{c}" cy="{y}" r="18" class="bx" style="stroke-width:1.6"/><circle cx="{c}" cy="{y}" r="14.5" class="bx" style="stroke-width:1.2"/>'
                + sym('signal', c, y) +
                f'<text x="{c}" y="{y + 36}" text-anchor="middle" class="mu">cancelled</text>'
                f'<path d="M{c + 18} {y}H{ex + 18}V{cy + 20}" class="ln" style="stroke:var(--ink);stroke-width:1.6"/>')
    return bpmn(items, token=3, h=200, extra=extra,
                cap=t('Proces review. Podproces osadzony i aktywność wywołująca wykonują się w żądaniu startu, potem instancja czeka na bramce zdarzeniowej. Pierwszy sygnał, który przyjdzie, wybiera gałąź; drugi dostaje już 412.',
                      'The review process. The embedded subprocess and the call activity run within the start request, then the instance waits at the event-based gateway. The first signal to arrive picks the branch; the second one gets 412.'))


VIS = [
    (4, 1, _review(True), _review(False)),
]
