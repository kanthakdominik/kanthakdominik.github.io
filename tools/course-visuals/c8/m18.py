from vis import *


def _migration(pl):
    t = (lambda a, b: a if pl else b)
    head = [t('Element w order v3', 'Element in order v3'), t('Element w order v4', 'Element in order v4'), t('Czekające instancje', 'Waiting instances')]
    rows = [
        [t('Sprawdź magazyn', 'Check stock'), t('Sprawdź magazyn', 'Check stock'), '12'],
        [t('Czekaj na płatność', 'Wait for payment'), t('Czekaj na płatność', 'Wait for payment'), '40'],
        [t('Ręczna weryfikacja', 'Manual review'), '@run ' + t('Weryfikacja zamówienia', 'Order review'), '7'],
        [t('Wyślij paczkę', 'Ship parcel'), t('Wyślij paczkę', 'Ship parcel'), '0'],
    ]
    return dock('localhost:8080/operate · ' + t('migracja instancji', 'instance migration'), head, rows,
        t('Mapowanie elementów przy migracji 59 instancji. Trzy wiersze Operate zaproponował sam, bo id się zgadzają; element, który w v4 zmienił id, zmapowano ręcznie. Przed uruchomieniem Operate pokazuje podsumowanie: ile instancji i z której wersji przejdzie.',
          'Element mapping when migrating 59 instances. Operate proposed three rows itself because the ids match; the element whose id changed in v4 was mapped by hand. Before starting, Operate shows a summary: how many instances move, and from which version.'))


VIS = [
    (3, 3, _migration(True), _migration(False)),
]
