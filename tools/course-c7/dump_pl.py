#!/usr/bin/env python3
"""Prints one module of the Polish Camunda 7 course (from the published HTML) in the mNN.py
format used for translations. Usage: python3 dump_pl.py <repo-root> <module-number>"""
import sys, re, json, os
repo, n = sys.argv[1], int(sys.argv[2])
src = os.path.join(repo, 'public/pl/knowledge/camunda/camunda-7/course/index.html')
if not os.path.exists(src):
    src = os.path.join(repo, 'public/knowledge/camunda/camunda-7/course/index.html')
s = open(src, encoding='utf-8').read()
d = json.loads(re.search(r'<script type="application/json" id="course-data">(.*?)</script>', s, re.S).group(1).replace('<\\/', '</'))
short = json.loads(re.search(r'const SHORT=(\[.*?\]);', s).group(1))
m = d['modules'][n - 1]
print('M = dict(')
print(f"n={m['n']}, t={json.dumps(m['t'], ensure_ascii=False)}, short={json.dumps(short[n-1], ensure_ascii=False)}, track={json.dumps(m['track'], ensure_ascii=False)},")
print(f"intro={json.dumps(m['intro'], ensure_ascii=False)},")
print('lessons=[')
for l in m['lessons']:
    print(f'({json.dumps(l["t"], ensure_ascii=False)}, r"""\n{l["h"]}\n"""),')
print('],\nquiz=[')
for q in m['quiz']:
    print(f"({json.dumps(q['q'], ensure_ascii=False)}, {json.dumps(q['o'], ensure_ascii=False)}, {q['c']}, {json.dumps(q['e'], ensure_ascii=False)}),")
print('],\n)')
