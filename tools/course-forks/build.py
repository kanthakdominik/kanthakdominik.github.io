#!/usr/bin/env python3
"""Builds the Camunda 7 → fork (Operaton, CIB seven) migration course from the module files mNN.py, using the Camunda 7 course file
as the shell (CSS + JS): public/pl/courses/camunda-7/index.html.

Usage: python3 build.py <repo-root> [pl|en]

  pl (default): sources in this folder, output public/pl/courses/camunda-7-forks/
  en:           sources in en/,         output public/courses/camunda-7-forks/

Each mNN.py defines M = dict(n, t, short, track, intro, lessons=[(title, html)],
quiz=[(question, [options], correct_index, explanation)]); meta.py defines TRACKS, LEAD, FOOT.
"""
import sys, os, re, json, html, glob, runpy

repo = sys.argv[1]
lang = sys.argv[2] if len(sys.argv) > 2 else 'pl'
here = os.path.dirname(os.path.abspath(__file__))
src = here if lang == 'pl' else os.path.join(here, lang)
shell = open(os.path.join(repo, 'public/pl/courses/camunda-7/index.html'), encoding='utf-8').read()

mods = []
for f in sorted(glob.glob(os.path.join(src, 'm[0-9][0-9].py'))):
    mods.append(runpy.run_path(f)['M'])

# Visuals (tools/course-visuals/forks/mNN.py): VIS = [(lesson, after_block, pl_html, en_html)], inserted
# after the given top-level block of a lesson (counted from 1; 0 = at the top). Shared by both languages.
sys.path.insert(0, os.path.join(os.path.dirname(here), 'course-visuals'))
from blocks import insert_visuals
for m in mods:
    vf = os.path.join(os.path.dirname(here), 'course-visuals', 'forks', 'm%02d.py' % m['n'])
    if os.path.exists(vf):
        insert_visuals(m, runpy.run_path(vf)['VIS'], lang)
mods.sort(key=lambda m: m['n'])
meta = runpy.run_path(os.path.join(src, 'meta.py'))


def plain(h):
    t = re.sub(r'<[^>]+>', ' ', h)
    return re.sub(r'\s+', ' ', html.unescape(t)).strip()


data = {'title': 'Camunda 7 → Operaton / CIB seven – kurs' if lang == 'pl' else 'Camunda 7 → Operaton / CIB seven – course', 'modules': []}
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
out = re.sub(r'const TRACKS=\[.*?\]\];', lambda _: 'const TRACKS=' + json.dumps(meta['TRACKS'], ensure_ascii=False) + ';', out, count=1)

# Shell (C7 course) -> fork migration course, Polish.
rep = [
    ('c7course.v1', 'fkcourse.v1'),
    ('Kurs Camunda 7', 'Camunda 7 → Operaton / CIB seven'),
    ('Kurs C7', 'Camunda 7 → Operaton / CIB seven'),
    ('Camunda 7 od środka', 'Camunda 7 → Operaton / CIB seven'),
    ('np. OptimisticLocking', 'np. recepta'),
    ('Kompletny kurs Camunda 7 – od architektury silnika po operacje, produkcję i migrację do C8:', meta['LEAD']),
    ('<a href="/courses/camunda-7/">English version</a>. ', ''),
    ('Ramki <b>W Camunda 8</b> pokazują różnice na bieżąco, moduł 19 zbiera je w całość. Moduł 18 zbiera typowe problemy produkcyjne. ', meta['FOOT']),
    ('.call.c8{background:var(--c8)}', '.call.c8,.call.c7{background:var(--c8)}'),
    ('.call.c8 .tag{background:var(--c8ink);color:var(--bg)}', '.call.c8 .tag,.call.c7 .tag{background:var(--c8ink);color:var(--bg)}'),
]

# Polish interface -> English interface (only for lang=en). Order matters where one string
# contains another.
ui_en = [
    ('fkcourse.v1', 'fkcourse.en.v1'),
    ('<html lang="pl">', '<html lang="en">'),
    ('Camunda 7 → Operaton / CIB seven', 'Camunda 7 → Operaton / CIB seven'),
    ('aria-label="Spis treści"', 'aria-label="Contents"'),
    ('title="Postęp kursu"', 'title="Course progress"'),
    ('placeholder="Szukaj w kursie, np. recepta"', 'placeholder="Search the course, e.g. recipe"'),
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
    ('"Dobrze.":"Nie tym razem."', '"Correct.":"Not this time."'),
    ('Zaliczenie: wszystkie odpowiedzi i co najmniej 70% poprawnych.', 'To pass: answer every question and get at least 70% right.'),
    ('Nie udało się wczytać treści kursu (${esc(e.message)}). Odśwież stronę.',
     'Could not load the course content (${esc(e.message)}). Reload the page.'),
]

for a, b in rep:
    if a not in out:
        sys.exit('missing in shell: ' + a)
    out = out.replace(a, b)
if lang == 'en':
    for a, b in ui_en:
        if a not in out:
            sys.exit('missing in shell (en): ' + a)
        out = out.replace(a, b)
    left = [w for w in ('Moduł', 'Lekcja', 'lekcji', 'zostało', 'Zacznij', 'Dobrze', 'Zaliczenie') if re.search(w, re.sub(
        r'<script type="application/json" id="course-data">.*?</script>', '', out, flags=re.S))]
    if left:
        sys.exit('Polish interface strings left: ' + ', '.join(left))
out = out.replace('/* VOICE everyday learning', '/* Camunda 7 → fork migration course (Operaton 2.2, CIB seven 3.0). Shell shared with the Camunda 7 course.\n   VOICE everyday learning', 1)

sub = 'public/courses/camunda-7-forks/index.html' if lang == 'en' else 'public/pl/courses/camunda-7-forks/index.html'
dst = os.path.join(repo, sub)
os.makedirs(os.path.dirname(dst), exist_ok=True)
open(dst, 'w', encoding='utf-8').write(out)
n_l = sum(len(m['lessons']) for m in data['modules'])
tot = sum(l['min'] for m in data['modules'] for l in m['lessons']) + sum(m['qmin'] for m in data['modules'])
print(f"{lang}: modules={len(mods)} lessons={n_l} minutes={tot} bytes={len(out)} -> {sub}")
