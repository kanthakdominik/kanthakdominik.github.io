from vis import *


def _layers(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (10, 20, 420, 190, '', '', 'mute'),
        (30, 60, 120, 44, 'Zeebe', ''),
        (160, 60, 120, 44, 'Operate', ''),
        (290, 60, 120, 44, 'Tasklist', ''),
        (30, 130, 380, 60, t('Tożsamość i autoryzacje klastra', 'Cluster identity and authorizations'), t('użytkownicy, grupy, role, klienci, uprawnienia do procesów i zadań', 'users, groups, roles, clients, permissions on processes and tasks'), 'pri'),
        (490, 20, 300, 190, '', '', 'mute'),
        (510, 60, 260, 44, 'Hub (Web Modeler, Console)', ''),
        (510, 130, 120, 44, 'Optimize', ''),
        (650, 130, 120, 60, 'Management Identity', '', 'acc'),
        (250, 260, 300, 52, t('Dostawca OIDC', 'OIDC provider'), t('Keycloak, Entra ID, Okta…', 'Keycloak, Entra ID, Okta…')),
    ]
    lines = [
        ('M220 260V192', t('logowanie', 'sign-in'), 190, 236, 'dash'),
        ('M710 260V286H552', t('logowanie', 'sign-in'), 640, 302, 'dash'),
        ('M710 192V258', '', 0, 0, 'noarrow dash'),
    ]
    extra = (f'<text x="30" y="44" font-weight="700">{t("Klaster orkiestracji (camunda/camunda)", "Orchestration cluster (camunda/camunda)")}</text>'
             f'<text x="510" y="44" font-weight="700">{t("Komponenty zarządcze", "Management components")}</text>')
    return flow(800, 320, boxes, lines,
        t('Dwie warstwy tożsamości. To, kto może uruchomić proces albo zakończyć zadanie, rozstrzyga sam klaster; Management Identity decyduje tylko o dostępie do narzędzi zarządczych. Obie warstwy mogą logować przez tego samego dostawcę OIDC.',
          'Two identity layers. Who may start a process or complete a task is decided by the cluster itself; Management Identity only decides about access to the management tools. Both layers can sign in through the same OIDC provider.'),
        extra=extra)


VIS = [
    (1, 2, _layers(True), _layers(False)),
]
