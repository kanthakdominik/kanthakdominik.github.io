# CLAUDE.md

Context for anyone (human or Claude) working on this repository.

## Goal

This is Dominik Kanthak's public showcase site about **process automation: BPMN, DMN and
Camunda**. Dominik is a Camunda developer moving toward consulting, so the site should show
real, practical expertise: clear explanations, opinionated good practices, comparisons and
working examples.

- All content is **written from scratch in Dominik's own words**. Never copy or closely
  paraphrase Camunda docs, the BPMN spec, books or blog posts. Link to sources instead.
- Runnable code lives in **separate repos** (e.g. `camunda8-examples`) and is linked from the
  site. This repo holds only the site and small embedded assets (e.g. `.bpmn` files to view).
- The knowledge bases (EiT, Fizyka, Elektryka, FPGA) are a separate side project with no
  connection to this site: never link to them from here.

## Stack

- Astro + Starlight (`astro.config.mjs`), static output to `dist/`.
- Deploy: `.github/workflows/deploy.yml` builds on push to `main` and publishes to GitHub
  Pages (Pages source must be set to "GitHub Actions"). `check.yml` builds every PR.
- User site, served from the domain root: no `base` in the Astro config. Internal links are
  absolute from root (`/knowledge/bpmn/`, `/pl/knowledge/bpmn/`).

Commands: `npm install`, `npm run dev`, `npm run build`, `npm run preview`.

## Languages

- **English is the default** and lives at the root: `src/content/docs/<path>`.
- **Polish** mirrors it under `/pl/`: `src/content/docs/pl/<same path>`.
- URL paths and file names are **English in both languages** (`/pl/knowledge/camunda/migration/`,
  not `/pl/wiedza/...`). Only titles and content are translated.
- Every page should exist in both languages with the same path. If a translation is not ready,
  Starlight falls back to English, but add the PL page as soon as possible.
- Sidebar group labels are in `astro.config.mjs` with a `translations: { pl: ... }` entry.
- Use the standard technical terms that Polish practitioners use (job worker, connector,
  token, gateway / bramka). Keep product names unchanged.

## Backlog and ideas

`backlog/ideas/*.md` holds article ideas and raw notes. It is outside `src/`, so it is never
built or published. Each file has frontmatter with `status`, `verified` and `source`. Anything
with `verified: false` must be fact-checked against primary sources and rewritten in Dominik's
own words before it goes on the site. When a section thread starts, check this folder for
notes that belong to it.

## Structure

```
src/content/docs/
  index.mdx                     landing (splash): hero from frontmatter rendered by
                                src/components/overrides/Hero.astro, cards by HomeModules.astro
  knowledge/
    index.md                    knowledge overview
    bpmn/                       BPMN 2.0 as a standard, one subfolder per chapter (introduction/, then
                                fundamentals, events, activities, gateways, ...), glossary
    camunda/                    index, versions, comparison, decision-guide, interview-questions, cheat-sheets, glossary;
                                chapter folders platform/, adoption/, dmn/, feel/, migration/ (7 → 8);
                                camunda-7/ and camunda-8/ each = overview + one folder per chapter
                                (C8 described as of 8.10, whats-new/ per version). Courses in public/courses/.
                                Plan: Claude Doc "Sekcja Camunda: plan szkieletu".
    engines/                    bonita, flowable, jbpm, activiti, temporal, spiffworkflow, imixs-workflow, switching, comparison;
                                workflow-as-code/ (cadence, conductor, step-functions, durable-functions, restate, dapr-workflow, littlehorse), low-code/ (pega, appian, ibm-baw, power-automate, logic-apps, servicenow, bizagi, processmaker; sub-group labels and their
                                PL translations come from groupLabels in src/routeData.ts)
  knowledge/ai-in-processes/    module "AI in processes" (since 2026-12-20): index, determinism, patterns, protocols,
                                flowable, agents-as-code, other-engines, production, comparison
  knowledge/ai-at-work/         module "AI at work with processes": index, coding-assistants, modelling,
                                decisions-and-expressions, code, testing, migration, operations, discovery, pitfalls,
                                toolkit (written generally, not as a personal tool list). Plan: Claude Doc
                                "Moduł „AI w automatyzacji procesów”: szkielet tematów". camunda/camunda-8/ai-agents/
                                stays the detailed C8 reference; the AI modules link to it instead of repeating it.
  playground/                   index (overview), bpmn-viewer, dmn-viewer, decision-table-tester, feel,
                                token-simulation, token-quiz, spot-the-error, model-checker, timer-tester,
                                modeler
  pl/...                        Polish mirror of all of the above
src/components/BpmnViewer.astro bpmn-js NavigatedViewer, used from .mdx pages
public/diagrams/                .bpmn / .dmn files shown on pages (BPMN section: public/diagrams/bpmn/,
                                Polish-labelled variants end in -pl.bpmn)
public/courses/<name>/index.html standalone interactive course (PL in public/pl/courses/), served
                                as-is (e.g. /courses/camunda-7/)
```

Each section is meant to be developed in its own thread/PR. Keep changes scoped to one section.

## Conventions

- Frontmatter: `title`, `description` (one sentence, used for SEO), `sidebar.order`. Section
  `index.md` files use `sidebar.label: Overview` / `Przegląd` and order 0.
- Placeholder pages start with the "Work in progress" note and a "Planned scope" list. Remove
  both once the page has real content.
- Use `.md` by default; use `.mdx` only when the page needs components.
- Starlight components: `import { Aside, Card, CardGrid, LinkCard, Tabs, TabItem, Steps } from '@astrojs/starlight/components';`
  or the `:::note` / `:::tip` / `:::caution` directives in plain Markdown.
- BPMN diagrams: put the file in `public/diagrams/<name>.bpmn` and embed with
  `<BpmnViewer src="/diagrams/<name>.bpmn" title="..." />` (relative import of
  `src/components/BpmnViewer.astro`). Diagrams must include DI (layout); model them in
  Camunda Modeler or bpmn.io.
- Code snippets: Java/Spring for Camunda examples, with the language on the fence.

### Engine pages template

Every page in `knowledge/engines/` uses the same headings, in this order, so the comparison
page can be built from them:

1. At a glance / W skrócie
2. Architecture / Architektura
3. Modelling and standards support (BPMN, DMN, CMMN) / Modelowanie i wsparcie standardów
4. Running it: deployment and operations / Uruchomienie: wdrożenie i utrzymanie
5. Developer experience / Praca programisty
6. Licensing and ecosystem / Licencja i ekosystem
7. When to choose it / Kiedy go wybrać
8. Compared with Camunda / Porównanie z Camundą

Where a course exists for the engine (or its family), the page links it with `CourseLink`
(Dominik 2026-12-16): Flowable, Temporal, Camunda 7 and the fork migration course on the forks page, jBPM.
Architecture figures use `ArchDiagram` with boxes passed from the page. Low-code suites get shorter
pages written from the angle of someone comparing them with Camunda. Plan: Claude Doc
"Plan sekcji „Inne silniki”"; workflow-as-code pages go in `engines/workflow-as-code/`, suites in
`engines/low-code/`.

### Blog (on hold)

The blog was removed on 2026-12-17 (`/blog/` redirects to the home page). If it comes back, it
should be a practitioner's journal (project stories, release commentary, opinions), not more
reference content, and could use the `starlight-blog` plugin.

### Courses

Courses are self-contained, single-file HTML apps (lessons, quizzes, progress in
`localStorage`) and are **not** built by Starlight:

- Courses are their own module (since 2026-12-09, Dominik's decision): the landing page
  `src/content/docs/courses/index.mdx` (and `pl/courses/`) lets the reader pick a course with
  `src/components/CourseCards.astro`, the home page has a "Courses" module card, and the sidebar
  has a top-level "Courses" group. Knowledge-area pages do not link the course from the sidebar
  (only in prose). Course files: `public/courses/<name>/index.html` (EN) and
  `public/pl/courses/<name>/index.html` (PL), served at `/courses/<name>/`. Keep each one file;
  external dependencies are limited to CDN assets loaded over https. Old
  `/knowledge/camunda/camunda-N/course/` URLs redirect to `/courses/camunda-N/`; keep them.
- Look: after building or editing a course file, run `python3 scripts/course-chrome.py`. It puts the
  site header (DK logo, site name, course search, language link) and a sea-green course strip
  (back arrow to `/courses/`, course name, progress) around the course, applies the Fiord colours
  in light and dark, and follows the site's theme setting. It is idempotent. Courses use accent 1
  (sea green) as their colour; there is no switch between courses inside a course.
- A new course: a new file pair, an entry in `CourseCards.astro`, a link item in the sidebar
  group "Courses" in `astro.config.mjs`, then `scripts/course-chrome.py`.
- Each course's `localStorage` key must be unique (e.g. `c7course.v1`), since all courses
  share the site origin.
- Same authorship rule as the rest of the site: own material, not copied from Camunda Academy
  or docs. Practical exercises, if added later, go to a separate repo with runnable code and
  are linked from the course.
- Current courses, both in English and Polish:
  - Camunda 7 (20 modules), keys `c7course.en.v1` (EN) and `c7course.v1` (PL). Both files are generated
    (since 2026-12-18): edit `tools/course-c7/mNN.py` (Polish, with `mins` = reading minutes per lesson and
    `qmin`) and `tools/course-c7/en/mNN.py` (English) together, plus `meta.py` / `en/meta.py`, then run
    `python3 tools/course-c7/build.py .` (Polish; the Polish file is also the shell, so its CSS and JS are kept),
    `python3 tools/course-c7/build_en.py .` (English, takes lesson ids and reading times from the Polish file),
    then `python3 tools/course-visuals/apply_c7.py .`. Additions from real runs go in `mNN_more.py`
    (PL=[...], EN=[...], one entry per lesson), appended by a hook at the end of `mNN.py` / `en/mNN.py`.
    Shared constants (real program outputs) for a module live in `mNN_code.py` (from m13), loaded by `mNN_more.py`
    with runpy. Expansion finished 2026-12-18: all 20 modules, card "ok. 18,5 h" / "about 18.5 h"; facts were
    checked on Spring Boot 3.5 + camunda 7.24.0 with PostgreSQL. The official C7 Docker image is gone from Docker Hub
    (2026), so lab examples use the engine from Maven Central.
  - Camunda 8 (26 modules, as of 8.10), keys `c8course.en.v1` (EN) and `c8course.v1` (PL). Both files
    are generated: edit `tools/course-c8/mNN.py` (Polish) and `tools/course-c8/en/mNN.py` (English)
    together, plus `meta.py`, then run `python3 tools/course-c8/build.py . pl` and `... . en`; the Polish
    C7 course file is the shell and `build.py` translates its interface for English.
  - Flowable (21 modules, 121 lessons, as of Flowable OSS 8.0.0; finished 2026-12-11),
    keys `flcourse.en.v1` (EN) and `flcourse.v1` (PL). Same mechanism as Camunda 8: edit `tools/course-flowable/mNN.py`
    (Polish) and `tools/course-flowable/en/mNN.py` (English) together, plus `meta.py`, then run
    `python3 tools/course-flowable/build.py . pl` and `... . en`. Visuals go in `tools/course-visuals/flowable/mNN.py`.
    Frames comparing with Camunda use `class="call c7"` ("W Camunda 7" / "In Camunda 7"). Keep the lesson count on the card in
    `CourseCards.astro` in step with the build output.
  - Temporal (22 modules, 125 lessons, as of server 1.32.3 and Java SDK 1.42.0; finished 2026-12-12),
    keys `tmcourse.en.v1` (EN) and `tmcourse.v1` (PL). Same mechanism as Flowable: `tools/course-temporal/mNN.py`
    (+ `en/mNN.py`, shared code in `mNN_code.py`), visuals in `tools/course-visuals/temporal/mNN.py`. Frames comparing with
    BPMN engines use `class="call c7"` ("W BPMN" / "In BPMN"). Keep the lesson count on the card in step with the build output.
  - jBPM / Apache KIE (21 modules, 105 lessons, as of Apache KIE 10.2.0 on Quarkus 3.27.2; finished 2026-12-17),
    keys `jbcourse.en.v1` (EN) and `jbcourse.v1` (PL). Same mechanism as Temporal: `tools/course-jbpm/mNN.py`
    (+ `en/mNN.py`, shared code in `mNN_code.py`), visuals in `tools/course-visuals/jbpm/mNN.py`. Frames comparing with
    Camunda and Flowable use `class="call c7"` ("W Camundzie" / "In Camunda"). Keep the lesson count on the card in step with the build output.
  - Camunda 7 → Operaton / CIB seven (13 modules, 66 lessons, migration of a running Camunda 7.24 application to
    Operaton 2.2.3 or CIB seven 3.0.0; finished 2026-12-19), keys `fkcourse.en.v1` (EN) and `fkcourse.v1` (PL), served at
    `/courses/camunda-7-forks/`. Same mechanism as Temporal: `tools/course-forks/mNN.py` (+ `en/mNN.py`, real program
    outputs in `mNN_code.py`), `python3 tools/course-forks/build.py . pl` and `... . en`, visuals in
    `tools/course-visuals/forks/mNN.py`. Frames where the forks behave differently use `class="call c7"` with the tag
    "Operaton" / "CIB seven". Every fact was checked on Spring Boot apps and the Run distributions of both forks with PostgreSQL.
    Linked with `CourseLink` from `knowledge/engines/camunda-7-forks` and `knowledge/camunda/camunda-7/after-eol`.
  - After any of these builds, run `python3 scripts/course-chrome.py` again.
- Visuals in lessons (Dominik 2026-12-09: only where they help understand something complex, not in
  every lesson): helpers in `tools/course-visuals/vis.py` (terminal, container list, app window,
  flow diagram, sequence diagram, BPMN strip), one file per module with
  `VIS = [(lesson, block, pl_html, en_html)]`. C8: `tools/course-visuals/c8/mNN.py`, inserted by
  `tools/course-c8/build.py`. C7: `tools/course-visuals/c7/mNN.py`, applied to both C7 files by
  `python3 tools/course-visuals/apply_c7.py .` (after `build_en.py`, before `course-chrome.py`);
  a negative block number replaces that block (used to swap the old ASCII diagrams for drawings).
  The CSS for these blocks lives in `scripts/course-chrome.py`.

### Playground

Interactive tools run client-side only (no backend):

- BPMN viewer: bpmn-js. `BpmnViewer.astro` embeds a diagram on any page; the playground page uses
  `BpmnInspector.astro` (samples, own file by button or drag and drop, click an element to see its BPMN
  settings, `zeebe:`/`camunda:` settings and its XML cut from the original file, SVG download; tabs "Process
  inventory" and "Variables" built by `src/lib/bpmn-inventory.ts`: job types/delegates, user tasks, messages, errors,
  timers, calls, and a writes/reads map of variables, highlighted on the diagram; search box, minimap
  (`diagram-js-minimap`), PNG, full screen, "Copy link" = model deflated into `#bpmn=` and read back on load).
  Layout (Dominik 2026-12-10, after "chaotic, the variables table is unreadable"): the tool is wider than the
  text column (centred breakout, the page has no right panel); from 52rem of its own width diagram left + panel
  right at the same height (container query), narrower = stacked without inner scrolling; inventory and
  variables are cards (head + labelled rows), variables have a filter and short tags; the empty Element tab
  shows three numbered "how to use it" steps. One tool per page: the version diff lives on its own page
  `playground/bpmn-diff.mdx`, where `BpmnDiff.astro` compares two versions (`src/lib/bpmn-diff.ts`, by id, flattened attributes incl. engine settings,
  DI layout separately; two synced viewers). Sample pair `order-c8(-pl).bpmn` → `order-c8-v2(-pl).bpmn`.
  Samples for the playground live in `public/diagrams/playground/`.
- DMN viewer: dmn-js (done, `DmnViewer.astro`: samples, own file, a row of buttons for the DRD and every
  decision). Sample `public/diagrams/playground/order-pricing(-pl).dmn` (Unique and First tables, literal expression).
- FEEL playground: `feelin` (done, `FeelPlayground.astro`: expression and unary-test modes, JSON context,
  live result in FEEL notation with type and warnings, examples with notes passed from the page; types are
  recognised by shape, not class names, because the build minifies them).
- Token simulation: `bpmn-js-token-simulation` (done, `TokenSimulator.astro`: always in simulation mode, `pause` ids for preset pause points, UI strings in Polish when `<html lang>` is pl, loads when scrolled into view).
- Decision table tester: `DecisionTableTester.astro` (dmn file parsed with DOMParser, cells evaluated with
  feelin `unaryTest`; Unique, First, Any, Rule order, Collect with/without aggregation; links with
  `data-dt-pick` on the page fill in a scenario). Sample `public/diagrams/playground/hit-policies(-pl).dmn`.
- Token quiz: `TokenQuiz.astro` (questions with diagram, options and highlighted answer passed from the page).
- Spot the error: `SpotTheError.astro` (puzzles passed from the page: wrong and fixed diagram, error ids, explanation).
- Model checker: `ModelChecker.astro` = bpmnlint `recommended` (rules bundled statically in
  `src/lib/bpmnlint-rules.ts`) + Camunda 7 → 8 migration findings from `src/lib/migration-check.ts`
  (levels auto / review / redesign; texts for each rule key in the component, EN and PL; lint texts in `src/lib/lint-texts.ts`).
  Samples `public/diagrams/playground/c7-order(-pl).bpmn` and `c7-trip(-pl).bpmn`.
- Timer tester: `TimerTester.astro` + `src/lib/timer.ts` (ISO 8601 date / duration / repeating interval and
  six-field cron, computed in UTC without libraries; event type check per Camunda 8 rules; examples passed from the page).
- Modeler: `BpmnModeler.astro` (bpmn-js Modeler + `bpmn-js-token-simulation` toggle, live bpmnlint panel, draft in
  `localStorage` key `playground.modeler.v1`, open/drop a file, download .bpmn/.svg, full screen; no properties panel).
- Shared helpers: `src/lib/bpmn-pl.ts` (Polish strings for bpmn-js, its popup menus and the token simulation,
  `makeTranslate`), `src/lib/lint-texts.ts` (own EN/PL explanations of the bpmnlint rules).

Wrap each tool in a component under `src/components/` using a custom element plus a
`<script>` (as `BpmnViewer.astro` does) so it hydrates without a UI framework.
Controls use the shared classes from `src/styles/theme.css` (`.pg-bar`, `.pg-btn`, `.pg-btn--primary`,
`.pg-icon`, `.pg-group`, `.pg-select`, `.pg-input`): calm, rounded, card background, inline SVG icons
(stroke `currentColor`, 1.75). Do not style a tool's own buttons (no black boxy buttons, no grey toolbars:
Dominik found that look "like Windows 98"). Controls drawn on the white canvas (zoom, minimap, bpmn-js palette,
token simulation) are white cards with a soft shadow; theme.css styles the bpmn-js ones globally.
Every playground tool root also gets `.pg-wide` (theme.css): wider than the text column, centred on it, and a
size container named `pg`. Tools with a diagram and results use `@container pg (min-width: 52rem)` to put the
diagram on the left and the panel (findings, question, answer) on the right at the same height; narrower, they
stack without inner scroll boxes. Long names must wrap (no `white-space: nowrap` on names or chips). A select of
samples shows "Your file: name" after a file is opened. One tool per page.

## Page design and layout

These rules apply to **every section of the site** (BPMN, Camunda, engines, courses, playground),
not only to the BPMN chapters. Dominik's goal: pages must not read as one continuous block of
text. Keep the writing in full sentences and in depth, but give each page structure and
variety, while staying calm and restrained: no busy colours, no decorative charts, no
over-complicated diagrams, nothing that looks like a generic "AI layout".

### Colours: "Fiord"

Defined once in `src/styles/theme.css` (tokens `--fj-*`, light and dark). Primary: light sky blue
`#5BA8E6`; accent 1: sea green `#5EC2AF`; accent 2: soft violet `#9C9EEA`. Roles: primary for the
header bar, current sidebar item, links, inline code and `:::note`; accent 1 for the short rule
under `h2`, `:::tip` and the "better" side of comparisons; accent 2 for `:::caution` and the
"weaker" side. Do not introduce other colours; use the tokens in new components.

### Brand

Site title "Dominik Kanthak" with the DK monogram logo (`src/assets/logo-dk.svg`) and the suffix
"· Process Automation" / "· Automatyzacja procesów" added in CSS (`.site-title::after`). Home page
layout chosen by Dominik on 2026-12-08 (mock-up 2 with the DK logo).

### Reading modules

All sections of the site share one reading layout, configured per module in `src/data/modules.ts`
(applied by the route middleware `src/routeData.ts`): no right-hand "On this page" panel, a thin
reading-progress line under the header (`public/reading-progress.js`), a vertical gradient in the
sidebar and a light tint over the whole page background with soft patches that repeat. Every
module uses the **same mechanism, scheme and colours** (primary + accent 1), so the whole site
looks the same; `data-module` on `<html>` only names the module. A new section gets an entry in
the list.

Column width (Dominik 2026-12-11, "too much empty room on both sides"): every page with a sidebar
has a 62rem main column (`--sl-content-width` in theme.css) and slightly larger body text (17px)
from 72rem of viewport width, so lines stay readable. Components fill the column (no fixed
max-widths in px); playground tools still break out of it with `.pg-wide`. Course lessons use the
same 62rem column (`.wrap` in `scripts/course-chrome.py`).

### Three approaches, mixed where they fit

Do not put every element on every page. Pick what suits the content, and vary between pages.

- **A. At a glance + annotated diagram + comparison.** `AtAGlance` (symbol + about four key facts)
  right under the lead paragraph of an element or concept page; the same card on every page of
  that kind. `BpmnViewer markers={[...]}` puts numbered badges on diagram elements, and
  `DiagramLegend` under the diagram explains them in full sentences, instead of a long paragraph
  that walks through the example. `Compare` shows a weaker and a better way side by side
  (`kind="options"` for two valid alternatives with no verdict).
- **B. Steps, rule, engine tabs.** Starlight `<Steps>` where the text describes a sequence (what
  happens when a token arrives); each step is a bold lead sentence plus a full sentence. `Rule`
  for one sentence worth remembering, at most one or two per page. Engine behaviour in
  `<Tabs syncKey="engine">` with Camunda 8 / Camunda 7 / Specification, when the engines differ;
  when they behave the same, a single `:::note` is enough.
- **C. Overview pages.** The chapter bar above the title is automatic for chapters listed in
  `src/data/chapters.ts` (add new multi-chapter sections there). `ElementCards` with notation
  symbols lead to the pages of a chapter; a summary table collects what the pages explain.

Other forms are welcome where they show the content better, for example: a table of moments in a
token's life (complex gateway), an "allowed / not allowed" table with symbols (event-based
gateway), an equivalence table (implicit flows), a mistakes table "mistake / what happens / how to
avoid it", numbered points without a diagram (`DiagramLegend` works for those too). Invent new
ones when a page calls for it, keep them consistent with the tokens and components above, and add
a reusable component under `src/components/` once a form is used on more than one page.

### Components

`BpmnSymbol` (inline notation symbols: gateways, events with triggers, tasks, sub-processes,
data, flows; see the list at the top of the file), `AtAGlance`, `DiagramLegend`, `Compare`,
`Rule`, `ElementCards`, `Timeline` (dated milestones on tracks general / c7 / c8), `ArchDiagram` (generic architecture SVG: groups, boxes, arrows and numbered badges passed from the page), `CourseLink` (card pointing from a reference page to a course in /courses/), `C8Architecture` (own SVG of the 8.10 Self-Managed architecture with numbered badges), `ZeebeFlow` (animated step-by-step scenarios of records moving through gateway, partition leader, followers, exporter and storage; scenarios passed from the page), `InterviewQuestions` (collapsible question cards with level filter), `MigrationAssessment` (interactive self-assessment: questions with scored answers and hotspots, texts passed from the page), `BpmnViewer` (with `markers`),
`NotationFigure`, plus Starlight's
`Steps`, `Tabs`/`TabItem`, `Aside`, `Card`/`CardGrid`. A page that uses components is `.mdx`.
Symbols can be used inside Markdown tables in `.mdx` files.
