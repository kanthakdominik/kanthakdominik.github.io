#!/usr/bin/env python3
"""Builds public/knowledge/camunda/camunda-8/course/index.html from the module files mNN.py
in this folder, using the Camunda 7 course file as the shell (CSS + JS).
Usage: python3 build.py <repo-root>"""
import sys, os, re, json, html, glob, runpy
repo = sys.argv[1]
here = os.path.dirname(os.path.abspath(__file__))
shell = open(os.path.join(repo, 'public/knowledge/camunda/camunda-7/course/index.html'), encoding='utf-8').read()

mods = []
for f in sorted(glob.glob(os.path.join(here, 'm[0-9][0-9].py'))):
    mods.append(runpy.run_path(f)['M'])
mods.sort(key=lambda m: m['n'])

def plain(h):
    t = re.sub(r'<[^>]+>', ' ', h)
    return re.sub(r'\s+', ' ', html.unescape(t)).strip()

data = {'title': 'Camunda 8 – kurs', 'modules': []}
for m in mods:
    mid = 'm%02d' % m['n']
    lessons = []
    for i, (t, h) in enumerate(m['lessons'], 1):
        txt = plain(h)
        words = len(txt.split())
        codes = h.count('<pre>')
        minutes = max(3, round(words / 90 + codes * 1.5))
        lessons.append({'id': f'{mid}-{i}', 't': t, 'h': h.strip(), 'min': minutes, 'txt': txt})
    quiz = [{'q': q, 'o': o, 'c': c, 'e': e} for (q, o, c, e) in m['quiz']]
    data['modules'].append({'id': mid, 'n': m['n'], 't': m['t'], 'track': m['track'], 'intro': m['intro'],
                            'lessons': lessons, 'quiz': quiz, 'qmin': max(3, len(quiz) // 2 + 1)})

blob = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
out = re.sub(r'(<script type="application/json" id="course-data">).*?(</script>)',
             lambda mm: mm.group(1) + blob + mm.group(2), shell, count=1, flags=re.S)

short = json.dumps([m['short'] for m in mods], ensure_ascii=False)
out = re.sub(r'const SHORT=\[.*?\];', lambda _: 'const SHORT=' + short + ';', out, count=1)
tracks = runpy.run_path(os.path.join(here, 'meta.py'))
out = re.sub(r'const TRACKS=\[.*?\]\];', lambda _: 'const TRACKS=' + json.dumps(tracks['TRACKS'], ensure_ascii=False) + ';', out, count=1)

rep = [
    ('c7course.v1', 'c8course.v1'),
    ('Kurs Camunda 7', 'Kurs Camunda 8'),
    ('Kurs C7', 'Kurs C8'),
    ('Camunda 7 od środka', 'Camunda 8 od podstaw do produkcji'),
    ('np. OptimisticLocking', 'np. job worker'),
    ('Kompletny kurs Camunda 7 – od architektury silnika po operacje, produkcję i migrację do C8:', tracks['LEAD']),
    ('Ramki <b>W Camunda 8</b> pokazują różnice na bieżąco, moduł 19 zbiera je w całość. Moduł 18 zbiera typowe problemy produkcyjne. ', tracks['FOOT']),
    ('.call.c8{background:var(--c8)}', '.call.c8,.call.c7{background:var(--c8)}'),
    ('.call.c8 .tag{background:var(--c8ink);color:var(--bg)}', '.call.c8 .tag,.call.c7 .tag{background:var(--c8ink);color:var(--bg)}'),
    ('<html lang="pl">', '<html lang="pl">'),
]
for a, b in rep:
    if a not in out:
        sys.exit('missing in shell: ' + a)
    out = out.replace(a, b)
out = out.replace('/* VOICE everyday learning', '/* Camunda 8 course (state: 8.10). Shell shared with the Camunda 7 course.\n   VOICE everyday learning', 1)

dst = os.path.join(repo, 'public/knowledge/camunda/camunda-8/course/index.html')
os.makedirs(os.path.dirname(dst), exist_ok=True)
open(dst, 'w', encoding='utf-8').write(out)
n_l = sum(len(m['lessons']) for m in data['modules'])
tot = sum(l['min'] for m in data['modules'] for l in m['lessons']) + sum(m['qmin'] for m in data['modules'])
print(f"modules={len(mods)} lessons={n_l} minutes={tot} bytes={len(out)}")
