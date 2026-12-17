from vis import *


def _approval(pl):
    t = (lambda a, b: a if pl else b)
    items = [
        ('start', 'Order received'),
        ('task:script', 'Calculate discount'),
        ('task:user', 'Approve order'),
        ('gw:x', 'Approved?'),
        ('end', 'Approved'),
    ]
    return bpmn(items, cap=t('Proces approval: skrypt liczy rabat w tym samym żądaniu, które uruchamia instancję, a zadanie użytkownika jest pierwszym stanem oczekiwania. Z bramki druga ścieżka prowadzi do zdarzenia końcowego „Rejected”, pominiętego na rysunku.',
                             'The approval process: the script computes the discount in the same request that starts the instance, and the user task is the first wait state. From the gateway a second path leads to the end event "Rejected", left out of the drawing.'), token=2)


VIS = [
    (1, 1, _approval(True), _approval(False)),
]
