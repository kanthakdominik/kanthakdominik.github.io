from vis import *


def _jobs(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (20, 54, 200, 60, 'ACT_RU_TIMER_JOB', t('czeka na termin', 'waiting for a date')),
        (330, 54, 200, 60, 'ACT_RU_JOB', t('gotowy do wykonania', 'ready to run'), 'pri'),
        (640, 54, 200, 60, t('Wykonany', 'Done'), t('job usunięty, proces idzie dalej', 'job removed, process moves on'), 'acc'),
        (640, 190, 200, 60, 'ACT_RU_DEADLETTER_JOB', t('czeka na człowieka', 'waits for a person')),
        (20, 190, 200, 60, 'ACT_RU_SUSPENDED_JOB', t('instancja zawieszona', 'instance suspended'), 'mute'),
    ]
    lines = [
        ('M222 84H328', t('termin minął', 'date reached'), 275, 76),
        ('M532 84H638', t('sukces', 'success'), 585, 76),
        ('M430 52V26H120V52', t('błąd: retries − 1, opóźnienie', 'failure: retries − 1, delay'), 275, 18),
        ('M480 116V220H638', 'retries = 0', 560, 212),
        ('M222 220H380V116', t('zawieszenie i wznowienie', 'suspend and resume'), 300, 212, 'dash'),
    ]
    return flow(860, 265, boxes, lines,
        t('Droga jobu przez cztery tabele. Nieudany job wraca jako timer z mniejszym licznikiem prób, a po wyczerpaniu prób trafia do tabeli martwych jobów.',
          'A job\'s path through the four tables. A failed job goes back as a timer with a lower retry counter, and when the retries run out it lands in the dead letter table.'))


def _tx(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (10, 40, 300, 130, '', '', 'mute'),
        (370, 40, 480, 130, '', '', 'mute'),
        (30, 85, 110, 56, 'start', ''),
        (170, 85, 120, 56, 'prepare', 'prepared = true'),
        (400, 85, 190, 56, 'charge', 'flowable:async', 'pri'),
        (640, 85, 180, 56, t('koniec', 'end'), '', 'acc'),
    ]
    lines = [
        ('M142 113H168', '', 0, 0),
        ('M292 113H398', 'commit', 340, 105),
        ('M592 113H638', '', 0, 0),
        ('M160 30h0', t('Transakcja 1: wywołanie startProcessInstanceByKey', 'Transaction 1: the startProcessInstanceByKey call'), 160, 30, 'noarrow'),
        ('M610 30h0', t('Transakcja 2: job wykonywany przez async executor', 'Transaction 2: the job run by the async executor'), 610, 30, 'noarrow'),
        ('M485 172h0', t('błąd tutaj cofa tylko transakcję 2', 'an error here rolls back only transaction 2'), 495, 192, 'noarrow'),
    ]
    return flow(860, 205, boxes, lines,
        t('Znacznik async dzieli pracę na dwie transakcje. Start instancji i zmienna prepared są zapisane, zanim wywołanie płatności w ogóle się zacznie.',
          'The async marker splits the work into two transactions. The instance start and the prepared variable are stored before the payment call even begins.'))


def _excl(pl):
    t = (lambda a, b: a if pl else b)
    return term(t('Log z testu', 'Test log'), """# exclusive (default)
~ 11:39:03.064  a  start  task-5
~ 11:39:04.064  a  end
~ 11:39:12.074  b  start  task-7
~ 11:39:13.074  b  end
> process ended
# exclusive="false"
~ 11:39:13.144  qa start  task-8
~ 11:39:13.145  qb start  task-1
~ 11:39:14.145  qa end
~ 11:39:14.145  qb end
! FlowableOptimisticLockingException: ProcessInstance[7ce1…] was updated by another transaction concurrently
~ 11:39:32.082  qa start  task-2      """ + t('# ponowienie', '# retry') + """
~ 11:39:33.083  qa end
> process ended""", t('Gałęzie wyłączne idą po kolei. Niewyłączne ruszają razem, ale przy złączeniu jedna transakcja przegrywa, a jej krok wykonuje się drugi raz.',
                     'Exclusive branches run one after the other. Non-exclusive ones start together, but at the join one transaction loses and its step runs a second time.'))


VIS = [
    (4, 7, _jobs(True), _jobs(False)),
    (5, 3, _tx(True), _tx(False)),
    (6, 3, _excl(True), _excl(False)),
]
