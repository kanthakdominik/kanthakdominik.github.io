from vis import *


def _cutover(pl):
    t = (lambda a, b: a if pl else b)
    out = ['<svg viewBox="0 0 800 230" role="img">']
    lanes = [('Camunda 7', 70), ('Camunda 8', 150)]
    for name, y in lanes:
        out.append(f'<text x="16" y="{y + 5}" font-weight="700">{name}</text>')
        out.append(f'<path class="ln" d="M120 {y}H780" stroke-dasharray="3 5" style="stroke-width:1"/>')
    # C7 active, then stopped, read-only tail for skipped instances
    out.append('<rect x="120" y="60" width="130" height="20" rx="5" class="bx3"/>')
    out.append(f'<text x="185" y="74.5" text-anchor="middle" style="font-size:12.5px">{t("pracuje", "running")}</text>')
    out.append('<rect x="640" y="60" width="140" height="20" rx="5" class="bx" stroke-dasharray="4 3"/>')
    out.append(f'<text x="710" y="74.5" text-anchor="middle" class="mu" style="font-size:12.5px">{t("tylko pominięte", "skipped only")}</text>')
    # C8 running from step 3
    out.append('<rect x="370" y="140" width="410" height="20" rx="5" class="bx2"/>')
    out.append(f'<text x="575" y="154.5" text-anchor="middle" style="font-size:12.5px">{t("pracuje z workerami", "running with workers")}</text>')
    # migration arrow C7 -> C8
    out.append('<path class="ln" d="M310 82V138" style="stroke-width:1.6"/><path d="M305 132L310 140L315 132z" style="fill:var(--ink)"/>')
    out.append('<path class="ln" d="M470 82V138" stroke-dasharray="5 4"/><path d="M465 132L470 140L475 132z" style="fill:var(--mute)"/>')
    steps = [(250, 40, '1', t('zatrzymaj C7', 'stop C7')), (310, 110, '2', t('migracja instancji', 'migrate instances')),
             (370, 190, '3', t('start C8', 'start C8')), (470, 110, '4', t('historia', 'history')),
             (560, 190, '5', t('wdróż modele bez listenerów', 'redeploy without listeners')), (640, 40, '6', t('pominięte instancje', 'skipped instances'))]
    for x, y, n, lab in steps:
        anchor = 'start'
        out.append(f'<circle cx="{x}" cy="{y}" r="11" style="fill:var(--acc)"/><text x="{x}" y="{y + 4.5}" text-anchor="middle" style="fill:#fff;font-size:12px" font-weight="700">{n}</text>')
        out.append(f'<text x="{x + 17}" y="{y + 5}" text-anchor="{anchor}" style="font-size:13px">{lab}</text>')
    out.append('</svg>')
    return fig(''.join(out), t('Dzień przełączenia na dwóch torach. Między krokiem 1 a 3 żaden system nie przesuwa instancji: to jest okno serwisowe, które mierzy się na próbie. Historia może płynąć, gdy C8 już pracuje.',
                               'Cut-over day on two tracks. Between steps 1 and 3 neither system moves instances: that is the maintenance window you measure in a rehearsal. History can flow while C8 is already running.'))


VIS = [
    (5, 2, _cutover(True), _cutover(False)),
]
