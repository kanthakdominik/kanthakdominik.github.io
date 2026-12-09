from vis import *


def _tasklist(pl):
    t = (lambda a, b: a if pl else b)
    lab = 'font-size:12.5px;color:var(--mute);margin:10px 0 4px'
    fld = 'padding:7px 10px;border:1px solid var(--line);border-radius:7px;background:var(--code);font-size:13.5px'
    btn = 'display:inline-block;padding:6px 14px;border-radius:7px;font-size:13px;font-weight:600'
    form = (
        '<div style="padding:16px 18px;font-size:14px">'
        f'<div style="display:flex;justify-content:space-between;align-items:center"><b style="font-size:15px">{t("Zatwierdź zwrot", "Approve refund")}</b>'
        f'<span style="font-size:12.5px;color:var(--mute)">{t("Przypisane do: ty", "Assigned to: you")} · Business ID R-2291</span></div>'
        f'<div style="{lab}">{t("Klient", "Customer")}</div><div style="{fld}">Anna Nowak · {t("klient od 2019", "customer since 2019")}</div>'
        f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px"><div><div style="{lab}">{t("Kwota zwrotu", "Refund amount")}</div><div style="{fld}">480,00 PLN</div></div>'
        f'<div><div style="{lab}">{t("Powód", "Reason")}</div><div style="{fld}">{t("towar uszkodzony", "damaged goods")}</div></div></div>'
        f'<div style="{lab}">{t("Decyzja", "Decision")} *</div>'
        f'<div style="display:flex;gap:18px;font-size:13.5px"><span>◉ {t("zatwierdź", "approve")}</span><span>○ {t("odrzuć", "reject")}</span></div>'
        f'<div style="{lab}">{t("Komentarz", "Comment")}</div><div style="{fld};color:var(--mute)">{t("zdjęcia potwierdzają uszkodzenie", "photos confirm the damage")}</div>'
        f'<div style="margin-top:14px;text-align:right"><span style="{btn};border:1px solid var(--line);margin-right:8px">{t("Zwolnij", "Unassign")}</span>'
        f'<span style="{btn};background:var(--acc);color:#fff">{t("Zakończ zadanie", "Complete task")}</span></div></div>')
    side = [t('Zatwierdź zwrot · R-2291', 'Approve refund · R-2291'), t('Zatwierdź zwrot · R-2288', 'Approve refund · R-2288'), t('Sprawdź dokumenty · K-118', 'Check documents · K-118'), t('Oddzwoń · R-2275', 'Call back · R-2275')]
    return app('localhost:8080/tasklist', t('Moje zadania', 'My tasks'), side, form,
        t('Typowy widok pracy w Tasklist: lista zadań z filtrem po lewej, formularz zadania po prawej. Pola tylko do odczytu pokazują to, co potrzebne do decyzji, a decyzja i komentarz trafiają do zmiennych procesu przy zakończeniu.',
          'A typical working view in Tasklist: the filtered task list on the left, the task form on the right. Read-only fields show what the decision needs, and the decision and comment go into process variables on completion.'))


VIS = [
    (4, 2, _tasklist(True), _tasklist(False)),
]
