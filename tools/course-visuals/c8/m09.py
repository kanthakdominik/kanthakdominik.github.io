from vis import *


def _run(pl):
    t = (lambda a, b: a if pl else b)
    return term(t('terminal · aplikacja z workerem', 'terminal · worker application'), f"""$ ./mvnw spring-boot:run
~  :: Spring Boot ::  (v4.1.3)
… Started OrderApplication in 2.1 seconds
> CamundaClient: REST http://localhost:8080, {t('połączono', 'connected')}
> {t('Zarejestrowano workera', 'Registered worker')}: StockWorker#reserve, type=reserve-stock, maxJobsActive=32
… {t('aktywowano joba', 'activated job')} 2251799813685262 (reserve-stock), orderId=A-1001
> {t('Zakończono joba', 'Completed job')} 2251799813685262, variables={{reservationId=R-88}}""",
        t('Przykładowe, skrócone logi przy starcie aplikacji (dokładne brzmienie zależy od wersji i ustawień logowania). Worker podłącza się do klastra, odbiera czekającego joba i kończy go, a instancja w Operate idzie dalej.',
          'Sample, shortened logs at application start-up (the exact wording depends on the version and logging settings). The worker connects to the cluster, receives the waiting job and completes it, and the instance in Operate moves on.'))


VIS = [
    (3, 4, _run(True), _run(False)),
]
