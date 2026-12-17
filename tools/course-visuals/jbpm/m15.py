from vis import *


def _detail(pl):
    t = (lambda a, b: a if pl else b)
    main = ('<div style="padding:4px 14px 10px"><b>Shop order · S-4</b></div>'
            + kv([('State', 'Active'), ('Business key', 'S-4'), ('Endpoint', 'http://localhost:8080'),
                  ('Variables', '{"amount": 250, "status": "registered", "orderId": "S-4", "customer": "ewa"}'),
                  ('Timeline', 'Start ✓ · Register ✓ · Paid ✓ · Ship ' + t('(aktywne)', '(active)')),
                  ('Jobs', 'e17a8d7 · Scheduled · ' + t('za godzinę', 'in an hour')),
                  ('Node Trigger', 'Register · Remind · Ship · Paid')]))
    return app('Management Console', 'shop @ localhost:8080',
               ['Process Instances', 'Process Definitions', 'Jobs', 'Tasks'], main,
               t('Szczegóły instancji S-4 w konsoli 10.2.0, przerysowane z prawdziwego ekranu. Wszystkie dane pochodzą z GraphQL usługi z modułu 14. Diagramu brak, bo usługa nie ma plików SVG z edytora KIE.',
                 'Details of instance S-4 in console 10.2.0, redrawn from the real screen. All data comes from the GraphQL of the service from module 14. There is no diagram, because the service has no SVG files from the KIE editor.'))


VIS = [
    (2, 2, _detail(True), _detail(False)),
]
