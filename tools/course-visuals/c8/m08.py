from vis import *


def _boundary(pl):
    t = (lambda a, b: a if pl else b)

    def extra(pos, cy):
        x, w = pos[1]
        bx, by = x + 110, cy + 35
        x2 = pos[2][0]
        return (f'<path class="ln" d="M{bx} {by + 13}V{by + 55}H{x2 - 2}" style="stroke:var(--ink)" marker-end="url(#bdA)"/>'
                f'<defs><marker id="bdA" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--ink)"/></marker></defs>'
                f'<rect x="{x2}" y="{by + 30}" width="140" height="52" rx="10" class="bx"/>'
                f'<text x="{x2 + 70}" y="{by + 61}" text-anchor="middle" font-weight="600" style="font-size:13.5px">{t("Przypomnij kierownikowi", "Remind the manager")}</text>'
                f'<text class="mu" x="{bx + 16}" y="{by + 28}">PT48H</text>')
    return bpmn([('start', t('Wniosek złożony', 'Application filed')),
                 ('task:user', t('Rozpatrz wniosek', 'Review application'), {'boundary': 'timer', 'nonint': True}),
                 ('task:service', t('Wyślij decyzję', 'Send decision')),
                 ('end', '')], h=230, extra=extra,
                cap=t('Nieprzerywający timer na zadaniu (przerywane okręgi): po 48 godzinach rusza dodatkowa ścieżka z przypomnieniem, a zadanie dalej czeka na decyzję. Timer przerywający (ciągłe okręgi) zamiast tego anulowałby zadanie.',
                      'A non-interrupting timer on the task (dashed circles): after 48 hours an extra path with a reminder starts, while the task keeps waiting for a decision. An interrupting timer (solid circles) would cancel the task instead.'))


def _compensation(pl):
    t = (lambda a, b: a if pl else b)
    names = [t('Zarezerwuj towar', 'Reserve stock'), t('Obciąż kartę', 'Charge card')]
    undo = [t('Anuluj rezerwację', 'Cancel reservation'), t('Zwróć płatność', 'Refund payment')]

    def extra(pos, cy):
        out = ['<defs><marker id="cpA" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--b, var(--mute))"/></marker></defs>']
        for i in range(2):
            x, w = pos[i + 1]
            bx, by = x + 40, cy + 35
            done = True
            out.append(f'<circle cx="{bx}" cy="{by}" r="13" class="bx" style="stroke-width:1.4"/><circle cx="{bx}" cy="{by}" r="10" class="bx" style="stroke-width:1.2"/>' + sym('comp', bx + 1, by))
            out.append(f'<path class="ln" d="M{bx} {by + 13}V{by + 40}" stroke-dasharray="2 3"/>')
            out.append(f'<rect x="{x}" y="{by + 40}" width="140" height="50" rx="10" class="{"bx2" if done else "bx"}" style="{"" if done else "stroke-dasharray:4 3"}"/>'
                       f'<text x="{x + 70}" y="{by + 70}" text-anchor="middle" style="font-size:13px" font-weight="600">{undo[i]}</text>')
        x0 = pos[2][0] + 140
        x1 = pos[1][0]
        out.append(f'<path d="M{pos[2][0]} {cy + 100}H{pos[1][0] + 140 + 4}" style="fill:none;stroke:var(--acc);stroke-width:2.2" marker-end="url(#cpA)"/>')
        out.append(f'<text x="{(pos[1][0] + 140 + pos[2][0]) / 2}" y="{cy + 145}" text-anchor="middle" class="mu">{t("kolejność cofania: od ostatniego", "undo order: from the last one")}</text>')
        return ''.join(out)
    return bpmn([('start', ''), ('task:service', names[0]), ('task:service', names[1]), ('gw:x', t('Kurier przyjął zlecenie?', 'Courier accepted?')),
                 ('compend', t('nie: cofnij zamówienie', 'no: undo the order'))], done=4, h=250, extra=extra,
                cap=t('Oba kroki się wykonały, ale kurier odmówił. Zdarzenie końcowe kompensacji uruchamia aktywności kompensujące zakończonych kroków w odwrotnej kolejności: najpierw zwrot płatności, potem anulowanie rezerwacji. Krok, który się nie wykonał, nie byłby kompensowany.',
                      'Both steps completed, but the courier refused. The compensation end event runs the compensation activities of the completed steps in reverse order: first the refund, then the cancelled reservation. A step that never ran would not be compensated.'))


VIS = [
    (2, 2, _boundary(True), _boundary(False)),
    (5, 2, _compensation(True), _compensation(False)),
]
