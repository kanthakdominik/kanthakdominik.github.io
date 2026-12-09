from vis import *


def _search(pl):
    t = (lambda a, b: a if pl else b)
    return term(t('terminal · wyszukiwanie instancji', 'terminal · searching instances'), f"""$ curl -s -X POST localhost:8080/v2/process-instances/search \\
~     -H 'Content-Type: application/json' \\
~     -d '{{"filter":{{"processDefinitionId":"order","hasIncident":true}},
~         "page":{{"limit":2}}}}' | jq
~ {{
~   "items": [
~     {{ "processInstanceKey": "2251799813690417", "processDefinitionId": "order",
~       "state": "ACTIVE", "hasIncident": true, "startDate": "2026-12-09T07:12:44.120Z" }},
~     {{ "processInstanceKey": "2251799813690502", ... }}
~   ],
~   "page": {{
>     "totalItems": 37, "hasMoreTotalItems": false,
>     "startCursor": "WzE3MzM...", "endCursor": "WzE3MzM..."
~   }}
~ }}
… {t('następna strona: ten sam filtr i', 'next page: the same filter and')} "page": {{"limit": 2, "after": "<endCursor>"}}""",
        t('Odpowiedź wyszukiwania (skrócona). Klucze są napisami, bo nie mieszczą się bezpiecznie w liczbach JavaScriptu; endCursor przekazany w polu after zwraca następną stronę.',
          'A search response (shortened). Keys are strings because they do not fit safely into JavaScript numbers; endCursor passed in the after field returns the next page.'))


VIS = [
    (2, 3, _search(True), _search(False)),
]
