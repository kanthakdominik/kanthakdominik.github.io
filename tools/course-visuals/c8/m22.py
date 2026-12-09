from vis import *


def _pods(pl):
    t = (lambda a, b: a if pl else b)
    head = ['NAME', 'READY', 'STATUS', 'RESTARTS', 'AGE']
    rows = [
        ['`camunda-zeebe-0`', '1/1', '@run Running', '0', '6m'],
        ['`camunda-zeebe-1`', '1/1', '@run Running', '0', '6m'],
        ['`camunda-zeebe-2`', '1/1', '@run Running', '0', '6m'],
        ['`camunda-connectors-6c9f7b8d4-x2kqp`', '1/1', '@run Running', '0', '6m'],
    ]
    return dock('$ kubectl get pods -n camunda', head, rows,
        t('Kilka minut po helm install. Trzy pody camunda-zeebe to klaster orkiestracji (nazwa została ze starszych wersji, w środku działa jeden obraz camunda/camunda). Dokładna lista zależy od nazwy release i pliku values, na przykład od tego, czy w klastrze działają też baza, wyszukiwarka, Keycloak albo Optimize.',
          'A few minutes after helm install. The three camunda-zeebe pods are the orchestration cluster (the name is kept from older versions; inside runs the single camunda/camunda image). The exact list depends on the release name and the values file, for example on whether the database, search engine, Keycloak or Optimize also run in the cluster.'))


VIS = [
    (3, 5, _pods(True), _pods(False)),
]
