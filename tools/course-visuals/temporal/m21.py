from vis import *


def _order(pl):
    t = (lambda a, b: a if pl else b)
    items = [
        ('start', ''),
        ('task:service', t('Rezerwuj towar', 'Reserve stock')),
        ('gw:x', t('Kwota > 1000?', 'Total > 1000?')),
        ('task:user', t('Akceptacja kierownika', 'Manager approval'), {'boundary': 'timer'}),
        ('gw:+', ''),
        ('task:service', t('Wysyłka i faktura', 'Ship and invoice')),
        ('end', ''),
    ]
    return bpmn(items, cap=t('Ten sam proces narysowany w BPMN: każdy element ma odpowiednik w kodzie poniżej (komentarze w kodzie to nazwy elementów). Ścieżkę małych zamówień z bramki prosto do wysyłki oraz ścieżki eskalacji, odrzucenia i kompensacji pominęliśmy na rysunku dla czytelności.',
                             'The same process drawn in BPMN: every element has a counterpart in the code below (the comments in the code are the element names). The path for small orders from the gateway straight to shipping, and the escalation, rejection and compensation paths, are left out of the drawing for readability.'))


VIS = [
    (2, 1, _order(True), _order(False)),
]
