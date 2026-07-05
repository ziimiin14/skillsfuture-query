# Development Plan — Mini Skill & Competency Graph System

A phased plan for the build, with milestones to align on progress. The sequence
below is the one this repository was actually built in; all tasks are complete
(`done`). The optional Part D bonus was scoped out (see [Notes](#notes)).

> Illustrated as a single day (**5 July 2026, 09:00–17:00**) on an hourly axis.
> What matters is the ordering and the milestone gates, not the absolute clock
> times.

```mermaid
gantt
    title Mini Skill & Competency Graph System — One-Day Development Plan (5 Jul 2026, 9am–5pm)
    dateFormat YYYY-MM-DD HH:mm
    axisFormat %H:%M
    todayMarker off

    section Phase 0 · Setup & Planning
    Env setup (uv, Neo4j, .env)        :done, p0a, 2026-07-05 09:00, 15m
    Dataset review & schema design     :done, p0b, 2026-07-05 09:15, 15m

    section Part A · Modelling & Ingestion
    Neo4j schema + id constraints      :done, a1, 2026-07-05 09:30, 30m
    Idempotent JSON loader + CLI       :done, a2, 2026-07-05 10:00, 45m
    Node/edge count verification       :done, a3, 2026-07-05 10:45, 15m
    M1 · Graph ingested & verified     :milestone, done, m1, 2026-07-05 11:00, 0m

    section Part B · Query Interface
    Learning path (topological sort)   :done, b1, 2026-07-05 11:00, 45m
    Gap analysis (ranking + courses)   :done, b2, 2026-07-05 11:45, 45m
    FastAPI endpoints + DTOs           :done, b3, 2026-07-05 12:30, 30m
    M2 · Part B queries live via API   :milestone, done, m2, 2026-07-05 13:00, 0m

    section Part C · LLM (text-to-Cypher)
    Schema context + node catalogue    :done, c1, 2026-07-05 13:00, 45m
    Gemini client + NL pipeline        :done, c2, 2026-07-05 13:45, 45m
    Read-only guard + self-correction  :done, c3, 2026-07-05 14:30, 45m
    Prompt tuning + live testing       :done, c4, 2026-07-05 15:15, 45m
    M3 · NL querying working           :milestone, done, m3, 2026-07-05 16:00, 0m

    section Wrap-up
    README + design doc                :done, w1, 2026-07-05 16:00, 45m
    Cleanup + demo walkthrough         :done, w2, 2026-07-05 16:45, 15m
    M4 · Submission-ready              :milestone, done, m4, 2026-07-05 17:00, 0m
```

## Milestones

| # | Milestone | Gate (definition of done) |
|---|-----------|---------------------------|
| **M1** | Graph ingested & verified | All 5 node labels + 5 relationship types loaded; actual counts match expected (8/12/52/18/30 nodes, 12/66/74/30/55 edges) |
| **M2** | Part B queries live via API | `/learning-path` and `/gap-analysis` return correct results for the 3 sample learner profiles, served over FastAPI with Swagger docs |
| **M3** | NL querying working | `/nl-query` answers the 5 sample questions via Gemini text-to-Cypher, with read-only safety guards |
| **M4** | Submission-ready | README (≤15-min setup), design doc, and demo walkthrough complete |

## Notes

- **Dependencies drive the order.** Part B builds on the ingested graph (M1); the
  Part C NL layer calls the same Part B graph services, so it comes last.
- **Parts A & B carry no LLM dependency** — they are pure graph logic, which is
  why they are front-loaded and gate M1/M2 before any Gemini work begins.
- **Part D (visualisation)** is the optional bonus and was intentionally scoped
  out to keep Parts A + B + C thorough, per the assignment's "quality over
  quantity" guidance. It slots in after M4 as a stretch item if time allows.
