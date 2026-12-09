from vis import *


def _null_gateway(pl):
    t = (lambda a, b: a if pl else b)

    def extra(pos, cy):
        x, w = pos[2]
        gx, gy = x + 44, cy
        return (f'<path class="ln" d="M{gx} {gy}H{gx + 40}V{gy - 40}H{gx + 70}"/><text class="mu" x="{gx + 76}" y="{gy - 36}">= riskScore &gt; 70</text>'
                f'<path class="ln" d="M{gx} {gy}H{gx + 40}V{gy + 40}H{gx + 70}"/><text class="mu" x="{gx + 76}" y="{gy + 44}">= riskScore &lt;= 70</text>'
                f'<rect x="{x + 6}" y="{cy - 50}" width="32" height="22" rx="11" style="fill:var(--bad)"/><text x="{x + 22}" y="{cy - 34.5}" text-anchor="middle" style="fill:#fff;font-size:12.5px" font-weight="700">!</text>')
    d = bpmn([('start', ''), ('task:service', t('Oceń ryzyko', 'Assess risk')), ('gw:x', '')], done=2, chrome=True, w=620, h=150, extra=extra, left=True)
    side = t(['loan · L-17 · incydent', 'loan · L-18 · aktywna', 'loan · L-19 · aktywna'], ['loan · L-17 · incident', 'loan · L-18 · active', 'loan · L-19 · active'])
    main = d + kv([(t('Incydent', 'Incident'), 'CONDITION_ERROR'), (t('Element', 'Element'), t('bramka „Ryzyko?”', 'gateway "Risk?"')), (t('Zmienne', 'Variables'), t('riskScore: brak', 'riskScore: missing'))], '6px 0 0')
    return app('localhost:8080/operate', t('Instancje', 'Instances'), side, main,
        t('Worker nie ustawił riskScore, oba warunki dały null, a incydent wskazuje bramkę. Przyczyna leży jednak krok wcześniej, w workerze.',
          'The worker never set riskScore, both conditions evaluated to null, and the incident points at the gateway. The cause, however, is one step earlier, in the worker.'))


def _playground(pl):
    t = (lambda a, b: a if pl else b)
    body = ('<div style="display:grid;grid-template-columns:1fr 1fr;gap:0">'
            f'<div style="padding:14px;border-right:1px solid var(--line)"><div class="mu" style="font-size:12.5px;margin-bottom:6px;color:var(--mute)">{t("Kontekst (JSON)", "Context (JSON)")}</div>'
            '<div class="fx">{\n  "order": {\n    "items": [\n      {"sku": "A", "price": 120},\n      {"sku": "B", "price": 40}\n    ]\n  }\n}</div></div>'
            f'<div style="padding:14px"><div style="font-size:12.5px;margin-bottom:6px;color:var(--mute)">{t("Wyrażenie", "Expression")}</div>'
            '<div class="fx" style="margin-bottom:12px">sum(order.items[price &gt; 100].price)\n+ get or else(order.shipping, 0)</div>'
            f'<div style="font-size:12.5px;margin-bottom:6px;color:var(--mute)">{t("Wynik", "Result")}</div>'
            '<div class="fx" style="border:1px solid var(--acc);background:var(--accsoft)">120</div></div></div>')
    return win(t('Sprawdzanie wyrażenia FEEL', 'Evaluating a FEEL expression'), body,
        t('Tak wygląda praca z interaktywnym środowiskiem FEEL: kontekst z przykładowymi zmiennymi, wyrażenie i wynik. Pole shipping nie istnieje, więc get or else podstawia 0 zamiast null.',
          'This is what working with an interactive FEEL environment looks like: a context with sample variables, the expression and the result. The shipping field does not exist, so get or else substitutes 0 instead of null.'))


VIS = [
    (4, 3, _null_gateway(True), _null_gateway(False)),
    (5, 4, _playground(True), _playground(False)),
]
