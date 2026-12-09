from vis import *


def _modeler(pl):
    t = (lambda a, b: a if pl else b)
    d = bpmn([('start', ''), ('task:service', t('Obciąż kartę', 'Charge card'), {'hl': True}), ('end', '')], w=380, h=140)
    d = d.replace('<figure class="vis diag">', '<div class="diag" style="border-right:1px solid var(--line)">').replace('</figure>', '</div>')
    lab = 'font-size:12.5px;color:var(--mute);margin:10px 0 4px'
    fld = 'padding:6px 9px;border:1px solid var(--line);border-radius:6px;background:var(--code);font-size:13px;font-family:ui-monospace,Menlo,monospace'
    panel = (
        '<div style="padding:14px 16px;font-size:13.5px">'
        f'<b style="font-size:14.5px">{t("Obciąż kartę", "Charge card")}</b>'
        f'<div style="font-size:12.5px;color:var(--mute);margin-top:2px">{t("Szablon", "Template")}: {t("Obciąż kartę", "Charge card")} · v1 ✓</div>'
        f'<div style="margin-top:12px;padding-top:8px;border-top:1px solid var(--line);font-weight:600">{t("Dane wejściowe", "Input")}</div>'
        f'<div style="{lab}">{t("Numer zamówienia", "Order number")} *</div><div style="{fld}">= orderId</div>'
        f'<div style="margin-top:12px;padding-top:8px;border-top:1px solid var(--line);color:var(--mute);font-size:12.5px">{t("Typ joba, nagłówki i mapowania wyjścia są ukryte w szablonie.", "Job type, headers and output mappings are hidden in the template.")}</div>'
        '</div>')
    body = f'<div style="display:grid;grid-template-columns:1.25fr 1fr">{d}{panel}</div>'
    return win('order-process.bpmn · Camunda Modeler', body,
        t('Ten sam szablon z JSON-a powyżej, widziany oczami osoby modelującej: zamiast pełnego panelu właściwości jedno pole wymagane. Ptaszek przy wersji oznacza, że zadanie używa aktualnej wersji szablonu.',
          'The same template as in the JSON above, seen by the person modelling: one required field instead of the full properties panel. The tick next to the version means the task uses the current template version.'))


VIS = [
    (1, 3, _modeler(True), _modeler(False)),
]
