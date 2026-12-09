from vis import *


def _tasklist(pl):
    t = (lambda a, b: a if pl else b)
    row = 'display:grid;grid-template-columns:1fr auto;gap:2px 10px;padding:10px 14px;border-bottom:1px solid var(--line);font-size:13.5px'
    mu = 'color:var(--mute);font-size:12.5px'
    tasks = [
        (t('Zatwierdź fakturę', 'Approve invoice'), 'invoice · INV-2024-117', t('termin: dziś', 'due: today'), t('amount: 12 400 · dostawca: Acme', 'amount: 12 400 · supplier: Acme')),
        (t('Zatwierdź fakturę', 'Approve invoice'), 'invoice · INV-2024-121', t('termin: jutro', 'due: tomorrow'), t('amount: 860 · dostawca: Delta', 'amount: 860 · supplier: Delta')),
        (t('Wyjaśnij rozbieżność', 'Clarify a mismatch'), 'invoice · INV-2024-098', t('po terminie', 'overdue'), t('amount: 3 050 · dostawca: Nordic', 'amount: 3 050 · supplier: Nordic')),
    ]
    items = ''.join(
        f'<div style="{row}{";background:var(--accsoft)" if i == 0 else ""}"><b>{n}</b><span style="{mu}{";color:var(--bad);font-weight:600" if "po" in d or "over" in d else ""}">{d}</span>'
        f'<span style="{mu}">{p}</span><span></span><span style="{mu};grid-column:1/3">{v}</span></div>'
        for i, (n, p, d, v) in enumerate(tasks))
    side = [t('Moje zadania (3)', 'My tasks (3)'), t('Księgowość (14)', 'Accounting (14)'), t('Po terminie (2)', 'Overdue (2)'), t('Wszystkie (31)', 'All (31)')]
    return app('localhost:8080/camunda/app/tasklist', t('Filtry', 'Filters'), side, f'<div>{items}</div>',
        t('Schematyczny Tasklist: po lewej filtry, każdy z licznikiem zadań, po prawej wynik wybranego filtru. Zmienne amount i dostawca na liście to zmienne, które filtr ma wyświetlać, a liczniki odświeżają się automatycznie.',
          'A schematic Tasklist: filters on the left, each with a task count, the result of the selected filter on the right. The amount and supplier values on the list are the variables the filter is set to display, and the counts refresh automatically.'))


VIS = [
    (3, 2, _tasklist(True), _tasklist(False)),
]
