#!/usr/bin/env python3
"""Puts the visuals from tools/course-visuals/c7/mNN.py into both Camunda 7 course files.

Usage: python3 apply_c7.py <repo-root>

VIS = [(lesson, block, pl_html, en_html)]: block > 0 inserts the visual after that top-level block,
block < 0 replaces block -block (for example an ASCII diagram in a <pre>) with the visual.
The Polish file is the hand-written source of truth, so the script is idempotent: inserted
figures carry data-ins and are removed before inserting again; a replaced block becomes a figure
with data-rep, which is one block like the <pre> it replaced, so positions stay the same.
Run it after tools/course-c7/build_en.py (which regenerates the English file from en/mNN.py)
and before scripts/course-chrome.py.
"""
import sys, os, re, json, runpy

repo = sys.argv[1]
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
from blocks import block_ends

DATA_RE = r'(<script type="application/json" id="course-data">)(.*?)(</script>)'
FILES = {'pl': 'public/pl/courses/camunda-7/index.html', 'en': 'public/courses/camunda-7/index.html'}


def strip_inserted(h):
    """Remove figures marked data-ins (balanced, figures may nest)."""
    while True:
        i = h.find('<figure data-ins="1"')
        if i < 0:
            return h
        depth, j = 0, i
        for m in re.finditer(r'<figure\b|</figure>', h[i:]):
            depth += 1 if m.group(0) != '</figure>' else -1
            if depth == 0:
                j = i + m.end()
                break
        start = i - 1 if i > 0 and h[i - 1] == '\n' else i
        h = h[:start] + h[j:]


def mark(html, attr):
    return html.replace('<figure ', f'<figure {attr}="1" ', 1).strip('\n')


def apply(lang):
    path = os.path.join(repo, FILES[lang])
    s = open(path, encoding='utf-8').read()
    data = json.loads(re.search(DATA_RE, s, re.S).group(2).replace('<\\/', '</'))
    for m in data['modules']:
        vf = os.path.join(here, 'c7', 'm%02d.py' % m['n'])
        for les in m['lessons']:
            les['h'] = strip_inserted(les['h'])
        if not os.path.exists(vf):
            continue
        by = {}
        for li, blk, pl, en in runpy.run_path(vf)['VIS']:
            by.setdefault(li, []).append((blk, pl if lang == 'pl' else en))
        for li, items in by.items():
            les = m['lessons'][li - 1]
            ends, lines = block_ends(les['h'])
            starts = [0] + [e + 1 for e in ends[:-1]]
            for blk, html in sorted(items, key=lambda x: -abs(x[0])):
                n = abs(blk)
                if n > len(ends):
                    sys.exit(f"C7 module {m['n']} lesson {li}: block {n} > {len(ends)}")
                if blk < 0:
                    lines[starts[n - 1]:ends[n - 1] + 1] = [mark(html, 'data-rep')]
                else:
                    lines[ends[n - 1] + 1:ends[n - 1] + 1] = [mark(html, 'data-ins')]
            les['h'] = '\n'.join(lines)
    blob = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
    s = re.sub(DATA_RE, lambda mm: mm.group(1) + blob + mm.group(3), s, count=1, flags=re.S)
    open(path, 'w', encoding='utf-8').write(s)


for lang in ('pl', 'en'):
    apply(lang)
print('C7 visuals applied')
