from vis import *


def _scopes(pl):
    t = (lambda a, b: a if pl else b)
    out = ['<svg viewBox="0 0 780 260" role="img">',
           '<defs><marker id="scA" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--acc)"/></marker></defs>']
    out.append(f'<rect class="bx3" x="20" y="20" width="520" height="220" rx="12"/><text x="40" y="46" font-weight="700">{t("Instancja procesu · zakres główny", "Process instance · root scope")}</text>')
    out.append('<text class="mu" x="40" y="68" style="font-family:IBM Plex Mono,monospace">orderId = "A-1001"   items = [ … ]</text>')
    out.append(f'<rect class="bx" x="50" y="88" width="460" height="132" rx="10"/><text x="70" y="112" font-weight="700">{t("Podproces „Wysyłka”", "Sub-process “Shipping”")}</text>')
    out.append('<text class="mu" x="70" y="134" style="font-family:IBM Plex Mono,monospace">carrier = "DPD"</text>')
    out.append(f'<rect class="bx2" x="80" y="150" width="400" height="56" rx="8"/><text x="100" y="173" font-weight="700">{t("Zadanie „Zamów kuriera” · zakres lokalny", "Task “Book courier” · local scope")}</text>')
    out.append(f'<text class="mu" x="100" y="194" style="font-family:IBM Plex Mono,monospace">{t("worker zwraca", "worker returns")}: trackingNo = "X9"</text>')
    out.append('<path d="M470 178H590V58H545" style="fill:none;stroke:var(--acc);stroke-width:2" marker-end="url(#scA)"/>')
    out.append(f'<text x="600" y="110" style="font-size:13px">{t("trackingNo nie istnieje", "trackingNo does not exist")}</text><text x="600" y="128" style="font-size:13px">{t("w żadnym zakresie, więc", "in any scope, so it")}</text><text x="600" y="146" style="font-size:13px">{t("„wędruje w górę” aż do", "“travels up” to the")}</text><text x="600" y="164" style="font-size:13px">{t("zakresu głównego", "root scope")}</text>')
    out.append('</svg>')
    return fig(''.join(out), t('Zadanie widzi zmienne swojego zakresu i wszystkich nadrzędnych. Nowa zmienna bez mapowań trafia aż do zakresu głównego, dlatego w dużych procesach warto ją kierować mapowaniem wyjściowym.',
                               'A task sees the variables of its own scope and of all parent scopes. A new variable without mappings ends up in the root scope, which is why larger processes direct it with an output mapping.'))


def _mappings(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (10, 40, 170, 90, t('Zakres procesu', 'Process scope'), 'order.id · order.total'),
        (230, 40, 150, 90, t('Mapowanie wejściowe', 'Input mapping'), '=order.id → orderId', 'pri'),
        (430, 40, 160, 90, t('Zmienne lokalne', 'Local variables'), t('orderId · amount · worker je widzi', 'orderId · amount · the worker sees them'), 'acc'),
        (430, 170, 160, 70, 'Worker', t('zwraca paymentId', 'returns paymentId')),
        (230, 170, 150, 70, t('Mapowanie wyjściowe', 'Output mapping'), '=paymentId → order.paymentId', 'pri'),
        (10, 170, 170, 70, t('Zakres procesu', 'Process scope'), t('order.paymentId uzupełnione', 'order.paymentId filled in')),
    ]
    lines = [
        ('M180 85H228', '', 0, 0), ('M380 85H428', '', 0, 0), ('M510 130V168', t('job', 'job'), 530, 152),
        ('M430 205H382', '', 0, 0), ('M230 205H182', '', 0, 0),
    ]
    return flow(600, 255, boxes, lines,
        t('Zadanie deklaruje, co czyta i co zwraca. Gdy ma choć jedno mapowanie wyjściowe, do procesu trafia tylko to, co ono wskazuje, a reszta wyniku workera zostaje w zakresie lokalnym i znika razem z nim.',
          'The task declares what it reads and what it returns. Once it has at least one output mapping, only what the mappings name reaches the process, and the rest of the worker\'s result stays in the local scope and disappears with it.'))


VIS = [
    (1, 3, _scopes(True), _scopes(False)),
    (2, 3, _mappings(True), _mappings(False)),
]
