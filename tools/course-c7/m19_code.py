import html, re


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


def extra(h):
    if not h:
        return 0
    words = len(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).split())
    return round(words / 90 + h.count('<pre>') * 1.5)


START_OUT = """
both started at the same time on one machine (so they competed for CPU)
C7 lab, Spring Boot 3.5.8 + engine 7.24.0 + webapps, PostgreSQL in a container:
  "Started App in 13.23 seconds"            RSS 521 MiB     (alone: 5.6-10 s, module 1 and 12)
C8 camunda/camunda:8.10.13, one container (broker, gateway, Operate, Tasklist, Admin), H2 in memory:
  container start 08:41:16.4 -> "Tomcat started on port 9600" 08:41:50.6   = 34 s     749.6 MiB
"""

JUEL_JAVA = """
// C7: evaluate JUEL against a real execution with the engine's own ExpressionManager
cfg.getCommandExecutorTxRequired().execute(ctx -> {
  ExecutionEntity ex = ctx.getExecutionManager().findExecutionById(pi);
  return cfg.getExpressionManager().createExpression(expr).getValue(ex);
});
"""

FEEL_PY = """
# C8: the cluster's own FEEL engine
POST /v2/expression/evaluation  {"expression": "=" + e, "variables": V}
V = {"amountNum": 1500, "amountStr": "1500", "amountNull": null, "status": "ok", "items": ["a","b","c"], "b": "B"}
"""

EXPR_OUT = """
meaning               C7 JUEL (7.24.0)                    result                 C8 FEEL (8.10.13)          result
number > 1000         ${amountNum > 1000}                 true                   amountNum > 1000           true
text "1500" > 1000    ${amountStr > 1000}                 true  (converted)      amountStr > 1000           null + warning Can't compare '"1500"' with '1000'
null > 1000           ${amountNull > 1000}                false                  amountNull > 1000          null + warning Can't compare 'null' with '1000'
missing variable      ${missing > 1000}                   ERROR Unknown property missing > 1000             null + warnings No variable found with name 'missing'
case                  ${status == 'OK'}  (status="ok")    false                  status = "OK"              false
0.1 + 0.2             ${0.1 + 0.2}                        0.30000000000000004    0.1 + 0.2                  0.3
10 / 4                ${10 / 4}                           2.5 (Double)           10 / 4                     2.5
list size             ${items.size()}                     3                      count(items)               3
concatenation         ${'A'.concat(b)}                    AB                     "A" + b                    AB
null check            ${empty amountNull}                 true                   is defined(amountNull)     false
number + 1            ${amountNum + 1}                    1501 (Long)            amountNum + 1              1501
text "1500" + 1       ${amountStr + 1}                    1501 (Long)            amountStr + 1              null + warning Can't add '1' to '"1500"'
"""

BEHAV = """
behaviour, checked on both engines in the C7 and C8 courses
uncaught BpmnError                 C7: instance COMPLETED, no incident        C8: incident UNHANDLED_ERROR_EVENT
compensation of 3 steps            C7: undo3, undo2, undo1, one thread         C8: all handlers in parallel
job of a migrated instance         C7: runs the NEW version's delegate         C8: job keeps the OLD job type
message to a suspended instance    C7: MismatchingMessageCorrelationException  C8: publish with TTL waits, correlates after resume
message before the subscription    C7: exception, message lost                C8: buffered for the TTL
same business key twice            C7: two instances                          C8: 409 ALREADY_EXISTS with business id uniqueness on
completing a task twice            C7 REST: 500                               C8: 404
"""
