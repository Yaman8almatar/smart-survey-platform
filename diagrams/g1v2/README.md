# Graduation 1 diagrams, standard v2 (batch 2 2026-12-12, D-388, D-389; sequence update 2026-12-13, D-394; batch B8 2026-12-15, D-410)

```
Batch 2 was unzipped as diagrams/g1v2/ before TASK-84; TASK-84 drew the sequence diagrams (PR #130); the update
  of 13 Dec (TASK-84B) sets every activation bar, writes full paths and splits three overviews. Code read: b4510da.
Standard: claude/DIAGRAM-STANDARD-G1.md v2, APPROVED by the supervisor on 12 Dec 2026.
Page fit: printed font = drawn size x min(1, 453.5 / width pt, 666 / height pt) >= 7.95 pt.
  python tools/check_pages.py uc cls seq act erd state fig   ->  ALL PASS: 116 figures
  python tools/check_seq_rules.py seq          ->  RULES PASS: 88 diagrams
  python tools/check_activations.py seq        ->  ACTIVATIONS PASS: 88 diagrams
Activation bars (standard S6, D-267 (1)): written by tools/set_activations.py, checked by check_activations.py.
Batch B8 (15 Dec, from develop d55591f): 13 activity diagrams (act/INDEX.md), the Chen ERD, the two state
  machines and Figure 2.1. SHA256SUMS now lists every file of this folder.
Layout: `!pragma teoz true` in every sequence file where the figure fits with it (84 of 88; teoz draws a bar on
  through a ref box); the four others use the default layout.
```

| Folder | Figures | Use in the report |
|---|---|---|
| uc | uc-overview (16 use cases, square), uc-respondent, uc-provider, uc-admin | 4.7.1 |
| cls | cls-overview: the high-level class diagram, also page 1 of the low level (relationships) | analysis chapter; design chapter page 1 |
| cls | cls-classes: page 2 of the low level, the 12 classes with their main attributes and operations (abridged) | design chapter page 2 |
| cls | cls-d1 to cls-d4: every attribute and operation, by area | Appendix B.1.1 |
| seq | head.iuml (style, layer colours, legend), 88 design-level sequence diagrams, INDEX.md (frame, lifelines, code read) | 4.7.4 and Appendix B |
| act | 14 activity diagrams: UC-01 (3 parts), UC-04 (3 parts), UC-05, UC-10, UC-11 (2 parts), UC-14, FR-04 (2 parts), the analysis worker; INDEX.md (captions, code read) | 4.7.3 |
| erd | erd-overview: Chen ERD, 11 entity types and 17 relationship types (Elmasri and Navathe notation, E1 to E4); erd-overview.dot (layout by Graphviz dot) and erd_render.py (draws it) | 5.2.1 |
| state | state-survey (Survey.status), state-sentiment (SentimentAnalysisResult.status), head.iuml | Appendix B.2.2 |
| fig | fig2-1-process: Figure 2.1, development process (Kanban with Agile Modeling); fig2_1.py | 2.1 |
| seminar-UC-04 | the seminar case: description, sequence part 1, activity | Seminar 2 |
| tools | check_pages.py, check_seq_rules.py, check_activations.py, set_activations.py | page fit, standard rules, bars |

Tools that drew them: PlantUML 1.2025.8 (sequence, activity, state machine); Graphviz dot 2.43 for the
ERD layout, drawn by erd/erd_render.py (double lines for total participation, the cardinality next to each
diamond); a hand-placed SVG for Figure 2.1 (fig/fig2_1.py); a hand-placed SVG renderer for use case and class
figures (ucdraw.py, clsdraw.py, rendered with rsvg-convert at 300 dpi), whose check() reports lines through boxes,
overlapping labels, crossings and text that overflows its box. Mermaid was tried for the class diagrams on 12 Dec
and rejected: automatic layout crossed lines and overlapped labels, it has no association class, and it put the 12
classes in one row (D-389 (1)).
