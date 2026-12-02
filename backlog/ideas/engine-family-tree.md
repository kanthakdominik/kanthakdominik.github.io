---
status: published (knowledge/engines/ overview, 2026-12-02)
verified: partly (facts used on the site were checked; see its Sources list)
target: knowledge/engines (history section) or a blog post
source: Dominik's notes, based on an AI search overview (2026-12-02)
---

# Engine family tree: jBPM → Activiti → Camunda 7 / Flowable

> **UNVERIFIED.** These facts come from an AI-generated search overview. Check every date,
> version and name against primary sources (project repos, release notes, vendor announcements)
> before publishing anything. Rewrite in Dominik's own words; do not copy this text.

## Article idea

Explain why Activiti, Camunda 7 and Flowable look almost the same "under the hood", and why
someone who knows Flowable picks up Camunda 7 quickly (and the other way round), while
Camunda 8 is a different world.

## Raw notes to verify

- **jBPM (2003)**: the common ancestor, started by Tom Baeyens, later under JBoss / Red Hat.
  The original team developed it up to jBPM 4.
- **Activiti (2010)**: the jBPM creators (incl. Tom Baeyens, Joram Barrez) left Red Hat after
  disagreeing on the direction of jBPM 5 and joined Alfresco, writing a new engine for
  BPMN 2.0 from scratch. Red Hat continued its own, independent jBPM 5+.
- **Camunda 7 (2013)**: fork of Activiti 5. Camunda co-developed Activiti with Alfresco, then
  the visions diverged and Camunda went its own way. Names: Camunda BPM → Camunda Platform 7
  → Camunda 7. Java engine for BPMN 2.0, DMN 1.3, CMMN 1.1.
- **Flowable (2016)**: second big fork of Activiti (5/6). Key Activiti architects
  (incl. Joram Barrez, Tijs Rademakers) left Alfresco and founded Flowable.
- **Camunda 8 / Zeebe (2018 / 2022)**: not a fork. New distributed engine written from
  scratch, no relational database, no `ACT_*` tables.
- **Operaton, CIB seven (2024/2025)**: forks of Camunda 7, created after Camunda announced the
  end of the free Camunda 7 Community Edition.

### Shared heritage of Activiti / Camunda 7 / Flowable

- Database schema prefixes: `ACT_RU_*` (runtime), `ACT_HI_*` (history), `ACT_RE_*`
  (repository), `ACT_GE_*` (general).
- Concepts such as *execution*; Command pattern inside the engine.
- `ProcessEngineConfiguration`, and services like `RuntimeService`, `TaskService`,
  `RepositoryService`.

### Context worth checking

- Camunda 7 Community Edition end of life: claimed October 2025, last version 7.24.
- CMMN: Camunda reportedly stopped active development of CMMN in favour of flexible BPMN
  modelling (e.g. ad-hoc sub-processes).

### Tree (as claimed)

```
jBPM (1–4)
 └─ creators move to Alfresco → Activiti
      ├─ fork 2013 → Camunda 7 ─ forks 2024/25 → Operaton, CIB seven
      └─ fork 2016 → Flowable
Camunda 8 / Zeebe: written from scratch, not part of this tree
```

## To do before publishing

- [ ] Confirm each year (jBPM, Activiti, Camunda fork, Flowable, Zeebe, Operaton, CIB seven).
- [ ] Confirm which Activiti version each fork started from.
- [ ] Confirm C7 CE EOL date and last version.
- [ ] Confirm Camunda's CMMN statement and link it.
- [ ] Decide placement: engines overview "History" section, blog post, or both (EN + PL).
