from vis import *


def _cluster(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (10, 95, 130, 56, t('Klienci', 'Clients'), t('workery, aplikacje', 'workers, apps')),
        (190, 30, 470, 190, '', '', 'mute'),
        (210, 95, 110, 56, 'Gateway', 'REST · gRPC', 'pri'),
        (360, 55, 130, 40, 'Broker 1', '', 'acc'),
        (360, 105, 130, 40, 'Broker 2', '', 'acc'),
        (360, 155, 130, 40, 'Broker 3', '', 'acc'),
        (520, 95, 120, 56, t('Eksportery', 'Exporters'), t('czytają log', 'read the log')),
        (700, 95, 150, 56, 'Secondary storage', 'ES/OS · RDBMS'),
        (700, 200, 150, 56, 'Operate · Tasklist', t('Admin, wyszukiwanie', 'Admin, search API')),
    ]
    lines = [
        ('M140 123H208', t('żądania', 'requests'), 174, 110),
        ('M320 123H340V75H358', '', 0, 0),
        ('M340 123V175H358', '', 0, 0),
        ('M340 125H358', '', 0, 0),
        ('M490 123H518', '', 0, 0),
        ('M640 123H698', t('zapis', 'write'), 669, 110),
        ('M775 151V198', t('odczyt', 'read'), 802, 180),
    ]
    extra = f'<text x="425" y="24" text-anchor="middle" font-weight="700">Orchestration Cluster · camunda/camunda</text>'
    return flow(860, 270, boxes, lines,
        t('Klient rozmawia tylko z gateway. Brokery trzymają partycje i wykonują procesy, a eksportery przepisują rekordy do secondary storage, z którego czytają aplikacje webowe i zapytania wyszukujące.',
          'Clients only talk to the gateway. Brokers hold the partitions and run the processes, and exporters copy the records into secondary storage, which the web apps and search queries read.'),
        extra)


def _log(pl):
    t = (lambda a, b: a if pl else b)
    recs = [('CMD', t('utwórz instancję', 'create instance')), ('EVT', 'ELEMENT_ACTIVATED'), ('EVT', 'JOB CREATED'),
            ('CMD', t('zakończ joba', 'complete job')), ('EVT', 'JOB COMPLETED'), ('EVT', 'ELEMENT_COMPLETED')]
    out, x = [], 20
    for i, (k, lab) in enumerate(recs):
        cls = 'bx3' if k == 'CMD' else 'bx2'
        out.append(f'<rect class="{cls}" x="{x}" y="40" width="148" height="58" rx="6"/>'
                   f'<text class="mu" x="{x + 10}" y="58">#{i + 1} · {t("polecenie", "command") if k == "CMD" else t("zdarzenie", "event")}</text>'
                   f'<text x="{x + 74}" y="84" text-anchor="middle" style="font-size:11.5px" font-weight="600">{lab}</text>')
        x += 156
    out.append(f'<path class="ln" d="M20 118H{x - 10}" marker-end="url(#lgA)"/><text class="mu" x="{(x + 10) / 2}" y="138" text-anchor="middle">{t("rekordy są tylko dopisywane na końcu logu, nic się w nim nie nadpisuje", "records are only appended at the end of the log, nothing is overwritten")}</text>')
    out.append(f'<text x="20" y="26" font-weight="700">{t("Partycja 1 · log", "Partition 1 · log")}</text>')
    svg = (f'<svg viewBox="0 0 {x + 10} 150" role="img"><defs><marker id="lgA" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--mute)"/></marker></defs>'
           + ''.join(out) + '</svg>')
    return fig(svg, t('Fragment logu jednej partycji dla prostego procesu z jednym zadaniem serwisowym (nazwy rekordów uproszczone). Niebieskie to polecenia, zielone to zdarzenia, które powstały z ich przetworzenia.',
                      'A piece of one partition\'s log for a simple process with one service task (record names simplified). Blue records are commands, green ones are the events their processing produced.'))


def _replicas(pl):
    t = (lambda a, b: a if pl else b)
    out = []
    layout = {1: {1: 'L', 2: 'F', 3: 'F'}, 2: {1: 'F', 2: 'L', 3: 'F'}, 3: {1: 'F', 2: 'F', 3: 'L'}}
    for b in (1, 2, 3):
        x = 20 + (b - 1) * 250
        out.append(f'<rect class="bx" x="{x}" y="30" width="220" height="150" rx="10"/><text x="{x + 110}" y="54" text-anchor="middle" font-weight="700">Broker {b}</text>')
        for p in (1, 2, 3):
            role = layout[p][b]
            y = 66 + (p - 1) * 36
            cls = 'bx2' if role == 'L' else 'bx'
            out.append(f'<rect class="{cls}" x="{x + 16}" y="{y}" width="188" height="28" rx="6"/>'
                       f'<text x="{x + 30}" y="{y + 19}" style="font-size:13px">{t("Partycja", "Partition")} {p}</text>'
                       f'<text x="{x + 192}" y="{y + 19}" text-anchor="end" style="font-size:12.5px" font-weight="{"700" if role == "L" else "400"}" class="{"" if role == "L" else "mu"}">{t("lider", "leader") if role == "L" else t("kopia", "follower")}</text>')
    svg = '<svg viewBox="0 0 760 195" role="img">' + ''.join(out) + '</svg>'
    return fig(svg, t('Trzy brokery, trzy partycje, replikacja 3. Każda partycja ma lidera na innym brokerze, więc praca rozkłada się równo. Gdy broker 1 padnie, partycja 1 wybierze nowego lidera spośród kopii na brokerach 2 i 3.',
                      'Three brokers, three partitions, replication factor 3. Each partition has its leader on a different broker, so the work is spread evenly. If broker 1 fails, partition 1 elects a new leader from its followers on brokers 2 and 3.'))


VIS = [
    (1, 5, _cluster(True), _cluster(False)),
    (2, 1, _log(True), _log(False)),
    (3, 2, _replicas(True), _replicas(False)),
]
