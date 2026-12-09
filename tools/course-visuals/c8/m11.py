from vis import *


def _timeline(pl):
    t = (lambda a, b: a if pl else b)
    out = ['<svg viewBox="0 0 780 230" role="img">']
    X0, M = 60, 60
    rows = [(t('Bez odstępu', 'No backoff'), [(0, 'fail'), (0.35, 'fail'), (0.7, 'fail'), (1.05, 'inc')], t('incydent po sekundzie', 'incident after a second')),
            (t('Z odstępem 1, 5 i 15 min', 'Backoff of 1, 5 and 15 min'), [(0, 'fail'), (1, 'fail'), (6, 'ok')], t('po 6 min: sukces', 'after 6 min: success'))]
    for r, (label, ev, note) in enumerate(rows):
        y = 75 + r * 105
        out.append(f'<text x="20" y="{y - 46}" font-weight="700">{label}</text>')
        out.append(f'<rect x="{X0}" y="{y - 8}" width="{5 * M}" height="16" rx="4" style="fill:var(--bad);opacity:.13"/>')
        out.append(f'<path class="ln" d="M20 {y}H740"/>')
        out.append(f'<text class="mu" x="{X0 + 2.5 * M}" y="{y + 30}" text-anchor="middle">{t("usługa płatności niedostępna (5 min)", "payment service down (5 min)")}</text>')
        prev = None
        for m, k in ev:
            X = X0 + m * M
            if prev is not None and r == 1:
                out.append(f'<path d="M{prev + 8} {y - 12}Q{(prev + X) / 2} {y - 40} {X - 8} {y - 12}" style="fill:none;stroke:var(--fp);stroke-width:1.6" stroke-dasharray="4 3"/>')
                out.append(f'<text class="mu" x="{(prev + X) / 2}" y="{y - 30}" text-anchor="middle">{int(m - (prev - X0) / M)} min</text>')
            col = {'fail': 'var(--bad)', 'ok': 'var(--ok)', 'inc': 'var(--bad)'}[k]
            sym = {'fail': '×', 'ok': '✓', 'inc': '!'}[k]
            out.append(f'<circle cx="{X}" cy="{y}" r="9" style="fill:{col}"/><text x="{X}" y="{y + 4.5}" text-anchor="middle" style="fill:#fff;font-size:12px" font-weight="700">{sym}</text>')
            prev = X
        out.append(f'<text x="740" y="{y + 30}" text-anchor="end" style="font-size:13px" font-weight="600">{note}</text>')
    out.append('</svg>')
    return fig(''.join(out), t('Te same ponowienia przy pięciominutowej awarii. Bez odstępu zużywają się w ułamku sekundy; z rosnącym odstępem trzecia próba trafia już na działającą usługę.',
                               'The same retries during a five-minute outage. Without backoff they are used up in a fraction of a second; with a growing backoff the third attempt reaches a service that works again.'))


def _propagation(pl):
    t = (lambda a, b: a if pl else b)
    out = ['<svg viewBox="0 0 860 250" role="img"><defs><marker id="epA" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--bad)"/></marker></defs>']
    out.append(f'<rect class="bx3" x="20" y="20" width="560" height="215" rx="12"/><text x="40" y="44" font-weight="700">{t("Proces nadrzędny (call activity)", "Parent process (call activity)")}</text>')
    out.append(f'<rect class="bx" x="45" y="60" width="510" height="160" rx="10"/><text x="65" y="84" font-weight="700">{t("Proces „Płatność”", "Process “Payment”")}</text>')
    out.append(f'<rect class="bx" x="70" y="100" width="300" height="105" rx="10"/><text x="90" y="124" font-weight="700">{t("Podproces „Obciążenie”", "Sub-process “Charge”")}</text>')
    out.append(f'<rect class="bx2" x="95" y="140" width="150" height="50" rx="8"/><text x="170" y="170" text-anchor="middle" font-weight="600">{t("Obciąż kartę", "Charge card")}</text>')
    marks = [(245, 182, '1'), (370, 180, '2'), (470, 150, '3'), (555, 120, '4'), (580, 60, '5')]
    labels = [t('brzegowe na zadaniu', 'boundary on the task'), t('brzegowe na podprocesie', 'boundary on the sub-process'), t('podproces zdarzeniowy', 'event sub-process'), t('wyżej w procesie', 'further up'), t('proces nadrzędny', 'parent process')]
    out.append('<path d="M245 165C320 160 330 140 370 150S470 100 520 110S570 70 590 50" style="fill:none;stroke:var(--bad);stroke-width:2" stroke-dasharray="5 4" marker-end="url(#epA)"/>')
    for (x, y, n), lab in zip(marks, labels):
        out.append(f'<circle cx="{x}" cy="{y}" r="11" style="fill:var(--acc)"/><text x="{x}" y="{y + 4.5}" text-anchor="middle" style="fill:#fff;font-size:12px" font-weight="700">{n}</text>')
    for i, lab in enumerate(labels):
        out.append(f'<text x="610" y="{60 + i * 34}" style="font-size:13px"><tspan font-weight="700">{i + 1}.</tspan> {lab}</text>')
    out.append(f'<text x="610" y="{60 + 5 * 34}" style="font-size:13px;fill:var(--bad)" font-weight="700">{t("nic? incydent", "nothing? incident")}</text>')
    out.append('</svg>')
    return fig(''.join(out), t('Błąd CARD_DECLINED szuka przechwycenia od najbliższego miejsca na zewnątrz, aż do procesu, który wywołał bieżący. Pierwsze pasujące zdarzenie wygrywa.',
                               'The CARD_DECLINED error looks for a catch from the nearest place outwards, up to the process that called the current one. The first matching event wins.'))


def _incidents(pl):
    t = (lambda a, b: a if pl else b)
    d = bpmn([('start', ''), ('task:service', t('Aktualizuj CRM', 'Update CRM')), ('end', '')], done=1, incident=1, chrome=True, w=470, h=130)
    side = ['JOB_NO_RETRIES · 800', 'CONDITION_ERROR · 2', 'IO_MAPPING_ERROR · 1']
    main = d + kv([(t('Komunikat', 'Message'), 'Connection refused: crm.internal:443'), ('Retries', '0'), (t('Operacja', 'Action'), t('Ponów (zbiorczo, po naprawie)', 'Retry (in bulk, after the fix)'))], '6px 0 0')
    return app('localhost:8080/operate · ' + t('incydenty', 'incidents'), t('Incydenty według typu', 'Incidents by type'), side, main,
        t('Poranek po nocnej awarii CRM: 800 incydentów tego samego typu na tym samym zadaniu. Najpierw naprawa przyczyny, potem jedno ponowienie zbiorcze zamiast 800 kliknięć.',
          'The morning after a night-time CRM outage: 800 incidents of the same type on the same task. Fix the cause first, then one bulk retry instead of 800 clicks.'))


VIS = [
    (2, 2, _timeline(True), _timeline(False)),
    (3, 4, _propagation(True), _propagation(False)),
    (4, 4, _incidents(True), _incidents(False)),
]
