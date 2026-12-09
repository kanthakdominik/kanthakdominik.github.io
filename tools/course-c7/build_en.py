#!/usr/bin/env python3
"""Builds the English Camunda 7 course from the Polish one.

Usage: python3 build_en.py <repo-root>

The Polish course (public/pl/knowledge/camunda/camunda-7/course/index.html) is the source of
truth for the shell (CSS + JS), the lesson ids and the reading times. The English text comes from
en/mNN.py, which use the same format as the Camunda 8 course sources:
M = dict(n, t, short, track, intro, lessons=[(title, html)], quiz=[(q, [options], correct, expl)]),
plus en/meta.py with TRACKS, LEAD and FOOT. Output: public/knowledge/camunda/camunda-7/course/.
To print a Polish module in that format: python3 dump_pl.py <repo-root> <n>.
"""
import sys, os, re, json, html, glob, runpy

repo = sys.argv[1]
here = os.path.dirname(os.path.abspath(__file__))
src_path = os.path.join(repo, 'public/pl/knowledge/camunda/camunda-7/course/index.html')
s = open(src_path, encoding='utf-8').read()
DATA_RE = r'(<script type="application/json" id="course-data">)(.*?)(</script>)'
data = json.loads(re.search(DATA_RE, s, re.S).group(2).replace('<\\/', '</'))

mods = [runpy.run_path(f)['M'] for f in sorted(glob.glob(os.path.join(here, 'en', 'm[0-9][0-9].py')))]
mods.sort(key=lambda m: m['n'])
meta = runpy.run_path(os.path.join(here, 'en', 'meta.py'))
if len(mods) != len(data['modules']):
    sys.exit(f'expected {len(data["modules"])} modules, found {len(mods)}')


def plain(h):
    t = re.sub(r'<[^>]+>', ' ', h)
    return re.sub(r'\s+', ' ', html.unescape(t)).strip()


data['title'] = 'Camunda 7 – course'
for pm, em in zip(data['modules'], mods):
    if pm['n'] != em['n'] or len(pm['lessons']) != len(em['lessons']) or len(pm['quiz']) != len(em['quiz']):
        sys.exit(f'module {pm["n"]}: lesson or quiz count differs from the Polish version')
    pm['t'], pm['track'], pm['intro'] = em['t'], em['track'], em['intro']
    for pl, (t, h) in zip(pm['lessons'], em['lessons']):
        pl['t'], pl['h'], pl['txt'] = t, h.strip(), plain(h)
    for pq, (q, o, c, e) in zip(pm['quiz'], em['quiz']):
        if pq['c'] != c or len(pq['o']) != len(o):
            sys.exit(f'module {pm["n"]}: quiz answer differs from the Polish version: {q}')
        pq.update(q=q, o=o, c=c, e=e)

blob = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
out = re.sub(DATA_RE, lambda mm: mm.group(1) + blob + mm.group(3), s, count=1, flags=re.S)
out = re.sub(r'const SHORT=\[.*?\];', lambda _: 'const SHORT=' + json.dumps([m['short'] for m in mods], ensure_ascii=False) + ';', out, count=1)
out = re.sub(r'const TRACKS=\[.*?\]\];', lambda _: 'const TRACKS=' + json.dumps(meta['TRACKS'], ensure_ascii=False) + ';', out, count=1)

# Polish interface -> English. Order matters where one string contains another.
ui = [
    ('c7course.v1', 'c7course.en.v1'),
    ('<html lang="pl">', '<html lang="en">'),
    ('Kurs Camunda 7', 'Camunda 7 course'),
    (' · Kurs C7', ' · Camunda 7 course'),
    ('Camunda 7 od środka', 'Camunda 7 from the inside'),
    ('Kompletny kurs Camunda 7 – od architektury silnika po operacje, produkcję i migrację do C8:', meta['LEAD']),
    ('Ramki <b>W Camunda 8</b> pokazują różnice na bieżąco, moduł 19 zbiera je w całość. Moduł 18 zbiera typowe problemy produkcyjne. <a href="/knowledge/camunda/camunda-7/course/">English version</a>. ', meta['FOOT']),
    ('aria-label="Spis treści"', 'aria-label="Contents"'),
    ('title="Postęp kursu"', 'title="Course progress"'),
    ('placeholder="Szukaj w kursie, np. OptimisticLocking"', 'placeholder="Search the course, e.g. OptimisticLocking"'),
    ('aria-label="Szukaj w kursie"', 'aria-label="Search the course"'),
    ('aria-label="Spis modułów"', 'aria-label="Modules"'),
    ('Ładowanie kursu…', 'Loading the course…'),
    ('<span class="left"> · zostało ${fmt(t.left)}</span>', '<span class="left"> · ${fmt(t.left)} left</span>'),
    ('Mapa kursu jako proces BPMN', 'Course map as a BPMN process'),
    ('Mapa kursu', 'Course map'),
    ('Quiz modułu (${m.quiz.length} pytań)', 'Module quiz (${m.quiz.length} questions)'),
    ('aria-label="Moduł ${m.n}: ', 'aria-label="Module ${m.n}: '),
    ('"Kontynuuj":"Zacznij"', '"Continue":"Start"'),
    ('Kurs ukończony', 'Course completed'),
    ('modułów, ${t.ln} lekcji, quiz po każdym module. Postęp zapisuje się w tej przeglądarce.',
     'modules, ${t.ln} lessons, a quiz after each module. Your progress is saved in this browser.'),
    ('lekcji przerobionych', 'lessons done'),
    ('quizów zaliczonych (≥70%)', 'quizzes passed (≥70%)'),
    ('nauki zostało z ${fmt(t.all)}', 'left of ${fmt(t.all)}'),
    ('moduł do zrobienia', 'module to do'),
    ('postęp w module', 'module in progress'),
    ('moduł ukończony', 'module completed'),
    ('tu jesteś', 'you are here'),
    ('Wyzeruj postęp', 'Reset progress'),
    ('Na pewno? Kliknij ponownie', 'Sure? Click again'),
    ('Skopiowano', 'Copied'),
    ('Zaznacz ręcznie', 'Select manually'),
    ('Kopiuj', 'Copy'),
    ('← Wstecz', '← Back'),
    ('Dalej: ${esc(next.title)}', 'Next: ${esc(next.title)}'),
    ('<span>Moduł ${String(m.n)', '<span>Module ${String(m.n)'),
    ('Lekcja ${idx+1} z ${m.lessons.length}', 'Lesson ${idx+1} of ${m.lessons.length}'),
    ('ok. ${l.min} min', 'about ${l.min} min'),
    ('"✓ Przerobiona":"Oznacz jako przerobioną"', '"✓ Done":"Mark as done"'),
    (' poprawnie · odpowiedziano ', ' correct · answered '),
    ('" · zaliczony":" · do powtórki (próg 70%)"', '" · passed":" · review needed (pass mark 70%)"'),
    ('Od nowa', 'Start over'),
    ('<small>Moduł ${h.it.m.n}', '<small>Module ${h.it.m.n}'),
    ('Brak wyników dla „${esc(q)}”', 'No results for “${esc(q)}”'),
    ('Nie udało się wczytać treści kursu (${esc(e.message)}). Odśwież stronę.',
     'Could not load the course content (${esc(e.message)}). Reload the page.'),
]
for a, b in ui:
    if a not in out:
        sys.exit('missing in the Polish file: ' + a)
    out = out.replace(a, b)
rest = re.sub(DATA_RE, '', out, flags=re.S)
left = [w for w in ('Moduł', 'Lekcja', 'lekcji', 'zostało', 'Zacznij', 'Kurs ') if w in rest]
if left:
    sys.exit('Polish interface strings left: ' + ', '.join(left))

dst = os.path.join(repo, 'public/knowledge/camunda/camunda-7/course/index.html')
os.makedirs(os.path.dirname(dst), exist_ok=True)
open(dst, 'w', encoding='utf-8').write(out)
print(f'en: modules={len(mods)} lessons={sum(len(m["lessons"]) for m in mods)} bytes={len(out)} -> {dst}')
