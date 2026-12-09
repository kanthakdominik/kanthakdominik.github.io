from vis import *


def _sql(pl):
    t = (lambda a, b: a if pl else b)
    return term('psql · camunda', f"""$ SELECT ID_, RETRIES_, DUEDATE_, LOCK_OWNER_, LOCK_EXP_TIME_, SUSPENSION_STATE_
~     FROM ACT_RU_JOB WHERE PROCESS_DEF_KEY_ = 'order-process'
~     ORDER BY CREATE_TIME_ LIMIT 3;
~  id_        | retries_ | duedate_ | lock_owner_ | lock_exp_time_ | suspension_state_
~ ------------+----------+----------+-------------+----------------+------------------
!  4a1e…      |        3 |          |             |                |                 1
!  4b07…      |        3 |          |             |                |                 1
!  4b9c…      |        3 |          |             |                |                 1
$ SELECT count(*), min(CREATE_TIME_) FROM ACT_RU_JOB
~     WHERE LOCK_OWNER_ IS NULL AND RETRIES_ > 0;
!  1843 | 2026-12-09 02:14:07
… {t('nikt nie bierze jobów od 02:14: sprawdź, czy Job Executor gdziekolwiek działa', 'nobody has taken jobs since 02:14: check whether a Job Executor runs anywhere')}""",
        t('Przypadek z ostatniego wiersza tabeli: joby mają ponowienia, nie mają terminu ani blokady i nie są zawieszone, a mimo to stoją. Wiek najstarszego wolnego joba mówi więcej niż liczba incydentów, której tu nie ma.',
          'The case from the last row of the table: the jobs have retries, no due date, no lock and are not suspended, yet they do not move. The age of the oldest free job says more than the number of incidents, which is zero here.'))


VIS = [
    (3, 2, _sql(True), _sql(False)),
]
