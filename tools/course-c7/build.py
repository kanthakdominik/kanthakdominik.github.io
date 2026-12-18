#!/usr/bin/env python3
"""Builds the Polish Camunda 7 course from the module files mNN.py.

Usage: python3 build.py <repo-root>

The Polish file public/pl/courses/camunda-7/index.html is both the output and the shell: its CSS and
JS stay as they are, and only the course data, SHORT and TRACKS are replaced. Each mNN.py defines
M = dict(n, t, short, track, intro, lessons=[(title, html)], quiz=[(q, [options], correct, expl)],
mins=[reading minutes per lesson], qmin=quiz minutes); meta.py defines TRACKS. Additions written in
mNN_more.py are appended by a hook at the end of mNN.py, which also adds their reading time to mins.
Then run en: build_en.py, visuals: ../course-visuals/apply_c7.py, look: scripts/course-chrome.py.
"""
import sys, os, re, json, html, glob, runpy

repo = sys.argv[1]
here = os.path.dirname(os.path.abspath(__file__))
dst = os.path.join(repo, 'public/pl/courses/camunda-7/index.html')
shell = open(dst, encoding='utf-8').read()
DATA_RE = r'(<script type="application/json" id="course-data">)(.*?)(</script>)'

mods = sorted((runpy.run_path(f)['M'] for f in glob.glob(os.path.join(here, 'm[0-9][0-9].py'))), key=lambda m: m['n'])
meta = runpy.run_path(os.path.join(here, 'meta.py'))


def plain(h):
    t = re.sub(r'<[^>]+>', ' ', h)
    return re.sub(r'\s+', ' ', html.unescape(t)).strip()


def minutes(h):
    return max(3, round(len(plain(h).split()) / 90 + h.count('<pre>') * 1.5))


data = {'title': 'Camunda 7 – kurs', 'modules': []}
for m in mods:
    mid = 'm%02d' % m['n']
    mins = m.get('mins') or [minutes(h) for _, h in m['lessons']]
    lessons = [{'id': f'{mid}-{i}', 't': t, 'h': h.strip(), 'min': mins[i - 1], 'txt': plain(h)}
               for i, (t, h) in enumerate(m['lessons'], 1)]
    quiz = [{'q': q, 'o': o, 'c': c, 'e': e} for (q, o, c, e) in m['quiz']]
    data['modules'].append({'id': mid, 'n': m['n'], 't': m['t'], 'track': m['track'], 'intro': m['intro'],
                            'lessons': lessons, 'quiz': quiz, 'qmin': m.get('qmin', max(3, len(quiz) // 2 + 1))})

blob = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
out = re.sub(DATA_RE, lambda mm: mm.group(1) + blob + mm.group(3), shell, count=1, flags=re.S)
out = re.sub(r'const SHORT=\[.*?\];', lambda _: 'const SHORT=' + json.dumps([m['short'] for m in mods], ensure_ascii=False, separators=(',', ':')) + ';', out, count=1)
out = re.sub(r'const TRACKS=\[.*?\]\];', lambda _: 'const TRACKS=' + json.dumps(meta['TRACKS'], ensure_ascii=False, separators=(',', ':')) + ';', out, count=1)
open(dst, 'w', encoding='utf-8').write(out)
n_l = sum(len(m['lessons']) for m in data['modules'])
tot = sum(l['min'] for m in data['modules'] for l in m['lessons']) + sum(m['qmin'] for m in data['modules'])
print(f"pl: modules={len(mods)} lessons={n_l} minutes={tot} bytes={len(out)} -> public/pl/courses/camunda-7/index.html")
