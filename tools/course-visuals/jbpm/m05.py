from vis import *


def _shipping(pl):
    t = (lambda a, b: a if pl else b)
    items = [
        ('start', ''),
        ('task:service', 'Check stock'),
        ('task:service', 'Get quote'),
        ('task:service', 'Book carrier'),
        ('task:script', 'Log result'),
        ('end', ''),
    ]
    return bpmn(items, token=3, cap=t('Proces shipping. Pierwsze dwa zadania wykonują się w żądaniu startu (bean Javy i wywołanie REST), trzecie oddaje pracę handlerowi i czeka na wywołanie zwrotne przewoźnika, a skrypt kończy proces.',
                                      'The shipping process. The first two tasks run within the start request (a Java bean and a REST call), the third hands the work to a handler and waits for the carrier\'s callback, and a script finishes the process.'))


VIS = [
    (1, 2, _shipping(True), _shipping(False)),
]
