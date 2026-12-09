from vis import *


def _mvn(pl):
    t = (lambda a, b: a if pl else b)
    return term(t('terminal · testy procesu', 'terminal · process tests'), f"""$ ./mvnw test -Dtest=OrderProcessTest
… [INFO] Running com.example.order.OrderProcessTest
… {t('Testcontainers: uruchamianie kontenera', 'Testcontainers: starting container')} camunda/camunda:8.10.x
> {t('kontener gotowy po 14 s (raz na klasę testową)', 'container ready after 14 s (once per test class)')}
> [INFO] highValueOrderWaitsForApproval ........ 1.4 s
> [INFO] lowValueOrderIsShippedDirectly ........ 0.6 s
> [INFO] cardDeclinedEndsInCancellation ......... 0.8 s
> [INFO] Tests run: 3, Failures: 0, Errors: 0, Skipped: 0
> [INFO] BUILD SUCCESS""",
        t('Przykładowy, skrócony przebieg. Najdłużej trwa start kontenera; same testy procesu zajmują ułamki sekund do sekund, bo workery są zastąpione mockami, a zegar przesuwa się bez czekania.',
          'A sample, shortened run. Starting the container takes the longest; the process tests themselves take fractions of a second to seconds, because workers are replaced by mocks and the clock moves without waiting.'))


VIS = [
    (2, 3, _mvn(True), _mvn(False)),
]
