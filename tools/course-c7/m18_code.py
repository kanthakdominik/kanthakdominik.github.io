import html, re


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


def extra(h):
    if not h:
        return 0
    words = len(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).split())
    return round(words / 90 + h.count('<pre>') * 1.5)


PAR_MODEL = """
m18par:  start -> parallel fork -> crm, erp, dms (external tasks, one topic) -> parallel join -> end
m18parA: the same, join with camunda:asyncBefore="true"
test: 50 instances, fetchAndLock all 150 tasks (lock 10 min), then per instance
      three threads wait on a CyclicBarrier and call externalTaskService.complete at the same moment
"""

PAR_OUT = """
m18par:  ok=50  OLE=100 in 1072 ms; 8 s later: instances still running=50, external tasks still open=100, incidents=0
m18parA: ok=150 OLE=0   in 1390 ms; 8 s later: instances still running=0,  external tasks still open=0,   incidents=0
"""

JOB_OUT = """
select p.business_key_, j.retries_, j.duedate_ > now(), j.lock_owner_ is not null, j.suspension_state_, j.exception_msg_
from act_ru_job j join act_ru_execution p on p.id_ = j.process_instance_id_ and p.parent_id_ is null ...

job retry: retries=2 duedate in future=true  locked=false suspension_state=1 msg=ERP returned 503 for order R5534-retry
           (failedJobRetryTimeCycle R3/PT10M: first attempt failed, next one in 10 minutes)
job susp:  retries=3 duedate=null           locked=false suspension_state=2 msg=null
           (instance suspended before the job ran)
incidents for these two instances: 0 + 0
"""

UX_OUT = """
user task t -> i1 -> i2 -> i3 (each ${slowCall}: Thread.sleep(1000)) -> end
complete user task, asyncAfter=false -> complete() returned after 3032 ms
complete user task, asyncAfter=true  -> complete() returned after   18 ms
"""

GRP_OUT = """
candidateGroups="Accounting" in the model
taskCandidateGroup("accounting")          = 0
taskCandidateGroup("Accounting")          = 1
taskCandidateGroupIn(["accounting"])      = 0
"""
