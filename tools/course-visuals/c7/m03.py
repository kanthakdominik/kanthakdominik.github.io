from vis import *


def _start(pl):
    t = (lambda a, b: a if pl else b)
    return term(t('terminal · start instancji przez REST', 'terminal · starting an instance over REST'), f"""$ curl -s -X POST \\
~     localhost:8080/engine-rest/process-definition/key/order-process/start \\
~     -H 'Content-Type: application/json' -d @start.json | jq
~ {{
>   "id": "8f1c2a4e-b5d1-11ef-9c2a-0242ac120003",
>   "definitionId": "order-process:3:5b7e0c11-b0f2-11ef-8a7d-0242ac120003",
>   "businessKey": "ORD-123",
~   "ended": false,
~   "suspended": false,
~   "variables": {{ "amount": {{ "type": "Integer", "value": 1500, "valueInfo": {{}} }}, ... }},
~   "links": [ {{ "method": "GET", "rel": "self", "href": ".../process-instance/8f1c2a4e-..." }} ]
~ }}""",
        t('Odpowiedź (skrócona) na żądanie z przykładu. definitionId zawiera klucz, wersję i id wdrożenia; ended: false oznacza, że instancja doszła do wait state i czeka. Zmienne wracają dzięki withVariablesInReturn.',
          'The (shortened) response to the request above. definitionId contains the key, the version and the deployment id; ended: false means the instance reached a wait state and is waiting. Variables come back because of withVariablesInReturn.'))


VIS = [
    (5, 2, _start(True), _start(False)),
]
